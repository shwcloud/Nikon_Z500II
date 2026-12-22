"""Verify host-side instruction and MMIO tracing on QEMU's synthetic virt board."""

import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import time


def command(qemu, name, **arguments):
    request = {"execute": name, "arguments": arguments}
    qemu.stdin.write(json.dumps(request) + "\n")
    qemu.stdin.flush()
    for line in qemu.stdout:
        reply = json.loads(line)
        if "return" in reply:
            return reply["return"]
        if "error" in reply:
            raise RuntimeError(reply["error"])
    raise RuntimeError("QMP closed unexpectedly")


def run(directory):
    # AArch64: mov x0,#0x09000000; mov w1,#65; str w1,[x0]; wfi; b .-4
    # Device and RAM addresses are specific to QEMU virt.
    sample = directory / "uart.bin"
    sample.write_bytes(struct.pack("<5I", 0xD2A12000, 0x52800821,
                                   0xB9000001, 0xD503207F, 0x17FFFFFF))
    serial = directory / "serial"
    trace = directory / "trace"
    disk = directory / "snapshot.qcow2"
    subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", str(disk), "1M"], check=True)
    args = ["qemu-system-aarch64", "-machine", "virt", "-accel", "tcg",
            "-cpu", "cortex-a53", "-nodefaults", "-display", "none",
            "-nic", "none", "-serial", f"file:{serial}", "-qmp", "stdio", "-S",
            "-drive", f"file={disk},format=qcow2,if=virtio",
            "-device", f"loader,file={sample},addr=0x40200000,cpu-num=0,force-raw=on",
            "-d", "in_asm,guest_errors", "-D", str(trace),
            "-trace", "enable=memory_region_ops_write"]
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as qemu:
        try:
            if "QMP" not in json.loads(qemu.stdout.readline()):
                raise RuntimeError("Missing QMP greeting")
            command(qemu, "qmp_capabilities")
            def monitor(line):
                return command(qemu, "human-monitor-command", **{"command-line": line})

            def pc():
                registers = monitor("info registers")
                return int(re.search(r"PC=([0-9a-fA-F]+)", registers).group(1), 16)

            initial_pc = pc()
            if monitor("savevm before-uart").strip():
                raise RuntimeError("Could not save virtual machine snapshot")
            command(qemu, "cont")
            for _ in range(200):
                if serial.exists() and serial.read_bytes() == b"A":
                    break
                time.sleep(0.01)
            command(qemu, "stop")
            if pc() == initial_pc:
                raise RuntimeError("Guest PC did not advance")
            if monitor("loadvm before-uart").strip() or pc() != initial_pc:
                raise RuntimeError("Snapshot did not restore guest PC")
            command(qemu, "quit")
            qemu.wait(timeout=5)
        finally:
            if qemu.poll() is None:
                qemu.kill()
    log = trace.read_text()
    event = next((line for line in log.splitlines() if "memory_region_ops_write" in line
                  and "addr 0x9000000 value 0x41 size 4 name 'pl011'" in line), None)
    if serial.read_bytes() != b"A" or "str " not in log or not event:
        raise RuntimeError("Missing UART byte, disassembly, or MMIO write event")
    print("UART=A")
    print(event)
    print(f"Snapshot restored PC={initial_pc:#x}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        run(Path(temp))
