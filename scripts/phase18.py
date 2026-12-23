"""Check published Linux boot assumptions, BusyBox settings and GIC declarations offline."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

from phase16 import DTS, HEADERS
from phase17 import ROOT, RELEASES, DRIVER

BUSY = "busybox-1.34.1/"
LINUX_OPTIONS = ("BLK_DEV_INITRD INITRAMFS_SOURCE BLK_DEV_RAM RD_GZIP RD_BZIP2 RD_LZMA "
                 "RD_XZ RD_LZO RD_LZ4 BINFMT_ELF ARCH_NIKON_XXX ARM_GIC_V3 MAILBOX "
                 "REMOTEPROC").split()
BUSY_OPTIONS = "INIT LINUXRC FEATURE_USE_INITTAB INSTALL_APPLET_SYMLINKS STATIC SH_IS_ASH".split()
TOKENS = (b"n2318", b"nikon_ipcu", b"soc/nikon/ipcu.h", b"arch_irq_sgi_set_handler",
          b"arch_irq_sgi_call", b"nikon,xxx-ipcu")
BOOT_NAMES = {"init", "inittab", "rcS", "initramfs", "initrd", "rootfs"}


def config(data, keys):
    lines = set(data.splitlines())
    for key in keys:
        option = "CONFIG_" + key
        value = next((s.split("=", 1)[1] for s in lines if s.startswith(option + "=")), None)
        if value is None:
            value = "off" if "# " + option + " is not set" in lines else "unspecified"
        print(option, value)


def inventory(package, folder, target):
    raw = package.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest not in RELEASES:
        raise SystemExit("Unrecognized GPL release")
    label, model, expected = RELEASES[digest]
    if target != (label == "Z50II"):
        raise SystemExit("Supply the Z50II release first and only once")
    print(label, digest, flush=True)
    seen, hits = Counter(), Counter()
    selected = set(HEADERS + DTS + [".config", DRIVER]) if target else set()
    bb = {}
    prefix = model + "_archives/"
    with tarfile.open(fileobj=BytesIO(raw), mode="r|xz") as outer:
        for item in outer:
            if not item.isfile():
                continue
            name = item.name.removeprefix(prefix)
            if not target and name != "busybox-1.34.1.tar.xz":
                continue
            member = outer.extractfile(item).read()
            kernel = name == "linux-src-4.14.tar.xz"
            if kernel and sha256(member).hexdigest() != expected:
                raise ValueError("Linux digest mismatch")
            with tarfile.open(fileobj=BytesIO(member), mode="r|xz") as tree:
                for entry in tree:
                    if not entry.isfile():
                        continue
                    seen[name] += 1
                    data = tree.extractfile(entry).read()
                    if name == "busybox-1.34.1.tar.xz":
                        key = entry.name.removeprefix(BUSY * 2)
                        if key in (".config", "init/init.c"):
                            bb[key] = data
                    if not target:
                        continue
                    if kernel and entry.name.startswith(ROOT):
                        key = entry.name[len(ROOT):]
                        if key in selected:
                            dest = folder / key
                            dest.parent.mkdir(exist_ok=True, parents=True)
                            dest.write_bytes(data)
                            selected.remove(key)
                    if entry.name.split("/")[-1] in BOOT_NAMES:
                        print("Name match", entry.name)
                    lower = data.lower()
                    for token in TOKENS:
                        if token in lower:
                            hits[("Linux" if kernel else "other", token)] += 1
    if selected or (target and len(seen) != 12):
        raise ValueError("Incomplete package")
    if target:
        print("Source archives", len(seen), "regular files", sum(seen.values()))
        for token in TOKENS:
            print(token.decode(), "Linux", hits["Linux", token], "other", hits["other", token])
        config((folder / ".config").read_text(), LINUX_OPTIONS)
    for key, data in sorted(bb.items()):
        print("BusyBox", key, sha256(data).hexdigest())
    if len(bb) != 2:
        raise ValueError("Incomplete BusyBox archive")
    settings = bb[".config"].decode()
    config(settings, BUSY_OPTIONS)
    return dict(re.findall(r"^(CONFIG_\w+)=(.*)$", settings, re.M))


def interrupt_summary(folder):
    def run(*args, stdin=None):
        return subprocess.run(args, input=stdin, cwd=folder, check=True,
                              stdout=subprocess.PIPE).stdout

    driver = (folder / DRIVER).read_bytes()
    channels = int(re.search(rb"^#define\s+CH_MAX\s+\((\d+)\)", driver, re.M)[1])
    for name in DTS:
        cpp = run("clang", "-E", "-nostdinc", "-undef", "-D__DTS__",
                  "-x", "assembler-with-cpp", "-I", "include", name)
        run("dtc", "-q", "-I", "dts", "-O", "dtb", "-o", "candidate.dtb", "-", stdin=cpp)

        def fdt(*args):
            return run("fdtget", *args[:1], "candidate.dtb", *args[1:]).decode().split()

        root = fdt("-l", "/")
        gic, = ["/" + x for x in root if x.startswith("interrupt-controller@")]
        if fdt("-tu", gic, "#interrupt-cells") != ["3"]:
            raise ValueError("Unexpected interrupt format")
        print(Path(name).name, "rdinit=/sbin/init", "rdinit=/sbin/init" in fdt("-ts", "/chosen", "bootargs"))
        spi, ppi, mailbox = [], [], 0
        for node in root:
            path = "/" + node
            props = fdt("-p", path)
            if "status" in props and fdt("-ts", path, "status") not in (["okay"], ["ok"]):
                continue
            if "interrupts" not in props:
                continue
            if fdt("-tu", path, "interrupt-parent") != fdt("-tu", gic, "phandle"):
                raise ValueError("Interrupt parent is not the GIC")
            values = list(map(int, fdt("-tu", path, "interrupts")))
            if len(values) % 3:
                raise ValueError("Incomplete interrupt tuple")
            for kind, number, flags in zip(values[0::3], values[1::3], values[2::3]):
                if kind not in (0, 1):
                    raise ValueError("Unknown interrupt class")
                (spi if kind == 0 else ppi).append((number, flags))
                if node.startswith("ipcu@") and kind == 0:
                    mailbox += 1
        print("Root SPI entries", len(spi), "unique", len({n for n, _ in spi}),
              "level high", sum((f & 15) == 4 for _, f in spi), "PPI entries", len(ppi))
        print("IPCU SPI entries", mailbox, "driver expects", 2 * channels, "when present")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("controls", type=Path, nargs="*")
    args = parser.parse_args()
    Path("extracted").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="extracted") as tmp:
        reference = inventory(args.target, Path(tmp), True)
        print("Explicit BusyBox settings", len(reference))
        interrupt_summary(Path(tmp))
        for path in args.controls:
            control = inventory(path, Path(tmp), False)
            changed = [k for k in sorted(reference.keys() | control.keys())
                       if reference.get(k) != control.get(k)]
            print("Explicit BusyBox settings", len(control), "changed keys", changed)
