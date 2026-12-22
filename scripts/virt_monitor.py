"""Reference monitor for QEMU virt with TCG. Runs without firmware or disk images."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess as sp
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CUTS = [0, 52, 205, 410, 614, 768, 921, 1003]


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


WIDTH, HEIGHT = 640, 360
DISPLAY = np.dtype([("mask", "u1", (HEIGHT, WIDTH)), ("wave", "<u2", (128, WIDTH // 4))])
THRESHOLD = 921
GUARD = bytes(range(64))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compile_guest(folder, source="virt.c", entry=(0xd2a81009, 0x9100013f)):
    obj = folder / "virt.o"
    sp.run(["clang", "-target", "aarch64-none-elf", "-std=c11", "-Wall", "-Wextra", "-Werror",
            "-O2", "-ffreestanding", "-fno-stack-protector", "-mgeneral-regs-only",
            "-c", ROOT / "monitor" / source, "-o", obj], check=True)
    # A single self-contained ELF64 .text section, with no linker or runtime.
    data = obj.read_bytes()
    require(data[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", data, 16) == (1, 183),
            "Esperado objeto ELF64 AArch64")
    offset, = struct.unpack_from("<Q", data, 40)
    size, count, names = struct.unpack_from("<HHH", data, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, offset + n*size) for n in range(count)]
    start, length = sections[names][4:6]
    table = data[start:start+length]
    text, = [s for s in sections if table[s[0]:].split(b"\0", 1)[0] == b".text"]
    require(not any(s[1] in (4, 9) and s[5] for s in sections), "Relocações pendentes")
    code = data[text[4]:text[4]+text[5]]
    require(code.startswith(struct.pack("<II", *entry)), "Entrada inesperada")
    guest = folder / "virt.bin"
    guest.write_bytes(code)
    return guest


def execute(qemu, guest, planes, threshold=THRESHOLD, enabled=1, reject=False):
    """Load, run until UART status, freeze, and read both regions through QMP."""
    require(planes.dtype == "<u2" and planes.shape[1:] == (HEIGHT, WIDTH), "Plano inválido")
    payload = struct.pack("<III", len(planes), threshold, enabled) + planes.tobytes()
    return exchange(qemu, guest, payload, len(planes), DISPLAY, reject)


def exchange(qemu, guest, payload, frames, layout, reject=False):
    """Shared virt test fixture. Only input and output layouts depend on the guest."""
    output_bytes = frames * layout.itemsize
    require(len(payload) < 0x8000000 and output_bytes < 0x6000000, "Excede a RAM do ensaio")
    with tempfile.TemporaryDirectory(dir=guest.parent) as tmp:
        folder = Path(tmp)
        source, serial = folder / "planes.bin", folder / "uart"
        source.write_bytes(payload)
        # A skipped write must not pass just because guest RAM starts zeroed.
        initial = folder / "screen"
        with initial.open("xb") as f:
            f.write(GUARD)
            for _ in range(frames):
                f.write(b"\xa5" * layout.itemsize)
            f.write(GUARD)
        inputs = {p: sha(p) for p in (source, guest, initial)}
        args = [qemu, "-machine", "virt", "-cpu", "cortex-a53", "-accel", "tcg",
                "-m", "256M", "-nodefaults", "-display", "none", "-nic", "none",
                "-serial", f"file:{serial}", "-qmp", "stdio",
                "-device", f"loader,file={guest},addr=0x40200000,force-raw=on,cpu-num=0",
                "-device", f"loader,file={source},addr=0x41000000,force-raw=on",
                "-device", f"loader,file={initial},addr={0x49000000-len(GUARD)},force-raw=on"]
        dump_in, dump_out = folder / "in", folder / "out"
        commands = [{"execute": "qmp_capabilities"}, {"execute": "stop"}]
        for addr, size, path in ((0x41000000, len(payload), dump_in),
                                 (0x49000000-len(GUARD), output_bytes+2*len(GUARD), dump_out)):
            commands.append({"execute": "pmemsave", "arguments": {
                "val": addr, "size": size, "filename": str(path)}})
        commands.append({"execute": "quit"})
        with sp.Popen(args, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as proc:
            try:
                deadline = time.monotonic() + 45
                while not (serial.exists() and serial.stat().st_size):
                    if proc.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("Sem retorno da UART virt")
                    time.sleep(0.01)
                replies, _ = proc.communicate("".join(json.dumps(c)+"\n" for c in commands), timeout=20)
            finally:
                if proc.poll() is None:
                    proc.kill()
        require(proc.returncode == 0 and '"error"' not in replies, replies)
        require(serial.read_bytes() == (b"E" if reject else b"K"), "Estado UART inesperado")
        require(inputs == {p: sha(p) for p in inputs} and sha(dump_in) == inputs[source],
                "A entrada em RAM ou no disco mudou")
        result = dump_out.read_bytes()
        require(len(result) == output_bytes + 2*len(GUARD) and result.startswith(GUARD)
                and result.endswith(GUARD), "Guarda sobrescrita ou tamanho inválido")
        return np.frombuffer(result, layout, count=frames, offset=len(GUARD))


def verify(planes, display, threshold=THRESHOLD):
    palette = np.searchsorted(CUTS, np.arange(1024), side="right") - 1
    columns = np.arange(WIDTH, dtype=np.int32) // 4
    for i, (plane, frame) in enumerate(zip(planes, display, strict=True)):
        expect = palette[plane] | ((plane >= threshold).astype(int) * 8)
        require(np.array_equal(frame["mask"], expect), f"Máscara divergente no quadro {i}")
        bins = (plane // 8) * (WIDTH // 4) + columns
        wave = np.bincount(bins.ravel(), minlength=128*WIDTH//4)
        require(np.array_equal(frame["wave"].ravel(), wave), f"Waveform divergente no quadro {i}")



def main():
    qemu = 'qemu-system-aarch64'
    # Every code occurs many times, including the seven transition points.
    planes = (np.arange(4*HEIGHT*WIDTH).reshape(4,HEIGHT,WIDTH)%1024).astype('<u2')
    with tempfile.TemporaryDirectory() as work:
        guest = compile_guest(Path(work))
        for level in (0, THRESHOLD, 1023):
            verify(planes,execute(qemu,guest,planes,threshold=level),threshold=level)
        off = execute(qemu,guest,planes,enabled=0)
        require(not off['mask'].any() and not off['wave'].any(),'Visor desligado divergente')
        execute(qemu,guest,planes,threshold=1024,reject=True)
        planes[0,0,0] = 1024
        execute(qemu,guest,planes,reject=True)
    print('OK: 1024 códigos, três limiares, visor desligado, duas recusas e guardas de RAM.')


if __name__=='__main__':
    main()
