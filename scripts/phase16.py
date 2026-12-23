"""Read a pinned Nikon Z50II GPL release offline. No kernel build or execution."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

PACKAGE = "6f35e2f21389c1d509d3a2347618c84da44fa742e8628afce125b41d40181b6e"
KERNEL = "5bbe2c14c079fe907f9fa0872c058e4f8184ed68d53a9f211fea0884c363d4b9"
LINUX = "Z50_2_archives/linux-src-4.14.tar.xz"
ROOT = "linux-src-4.14/linux-4.14/"
DTS = ["arch/arm64/boot/dts/nikon-xxx" + s + ".dts" for s in ("", "_pt0", "_pt1")]
HEADERS = ["include/dt-bindings/" + s + ".h" for s in (
    "clock/nikon-xxx", "interrupt-controller/arm-gic", "interrupt-controller/irq")]
NEEDLES = ("nikon-xxx_pt", "nikon-xxx.dtb", "nikon-xxx.dts", "z50_2", "z50ii",
           "z 50ii", "z50 ii", "expeed")
CONFIG = ("ARM64 ARCH_NIKON_XXX ARM64_RANDOMIZE_TEXT_OFFSET BLK_DEV_INITRD "
          "INITRAMFS_SOURCE ARM_GIC_V3 IPISGI SERIAL_NKJ UIO UIO_PDRV_GENIRQ "
          "MMC_SDHCI_NIKON_XXX SPI_NIKON_XXX MEDIA_SUPPORT DRM FB").split()


def verify(path, digest):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(2**20), b""):
            sha.update(chunk)
    if sha.hexdigest() != digest:
        raise SystemExit("Unexpected SHA-256 for " + path.name)
    print(digest)


def unpack(package, work):
    verify(package, PACKAGE)
    kernel = work / "kernel.tar.xz"
    with tarfile.open(package, "r|xz") as archive:
        for entry in archive:
            if entry.name == LINUX and entry.isfile():
                kernel.write_bytes(archive.extractfile(entry).read())
                break
        else:
            raise ValueError("Missing Linux sources")
    verify(kernel, KERNEL)
    keep = set(DTS + HEADERS + [".config", "Makefile", "arch/arm64/kernel/setup.c"])
    hits = {k: 0 for k in NEEDLES}
    regular = 0
    images = []
    with tarfile.open(kernel, "r|xz") as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            regular += 1
            if entry.name.endswith(("/Image", "/vmlinux", ".dtb")):
                images.append(entry.name)
            data = archive.extractfile(entry).read()
            name = entry.name.removeprefix(ROOT)
            if name in keep and entry.name == ROOT + name:
                target = work / name
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(data)
                keep.remove(name)
            lower = data.lower()
            for k in hits:
                hits[k] += k.encode() in lower
    if keep:
        raise ValueError(sorted(keep))
    print("Regular Linux files", regular, "Image/vmlinux/*.dtb", len(images))
    print("Case-insensitive content matches by file", hits)
    version = re.findall(
        r"^(?:VERSION|PATCHLEVEL|SUBLEVEL|EXTRAVERSION) = (\S+)",
        (work / "Makefile").read_text(), re.M)
    print("Release", ".".join(version[:3]) + version[3])
    for line in (work / ".config").read_text().splitlines():
        if re.split("[ =]", line.removeprefix("# ").removeprefix("CONFIG_"))[0] in CONFIG:
            print(line)
    setup = (work / "arch/arm64/kernel/setup.c").read_text().splitlines()
    for n, line in enumerate(setup, 1):
        if "if (boot_args[1])" in line or "strlcpy(boot_command_line, x1_cmdline" in line:
            print("Review ARM64 setup.c line", n)


def inspect(work, source):
    def run(*args, data=None):
        return subprocess.run(args, cwd=work, check=True, input=data,
                              stdout=subprocess.PIPE).stdout

    blob = Path(source).stem + ".dtb"
    dts = run("clang", "-E", "-nostdinc", "-undef", "-D__DTS__",
              "-x", "assembler-with-cpp", "-I", "include", source)
    run("dtc", "-q", "-I", "dts", "-O", "dtb", "-o", blob, "-", data=dts)

    def get(node, prop, kind="s"):
        return run("fdtget", "-t", kind, blob, node, prop).decode().strip()

    def children(node):
        return run("fdtget", "-l", blob, node).decode().splitlines()

    print()
    print(source, get("/", "model"), get("/", "compatible"))
    print("Root nodes", *children("/"))
    print("Chosen properties", *run("fdtget", "-p", blob, "/chosen").decode().split())
    print("Boot arguments", get("/chosen", "bootargs"))
    for cpu in children("/cpus"):
        if cpu.startswith("cpu@"):
            print(cpu, get("/cpus/" + cpu, "compatible"), get("/cpus/" + cpu, "reg", "x"))
    for node in children("/"):
        if node.startswith(("serial@", "interrupt-controller@", "ipcu@", "peri_pmc@")):
            path = "/" + node
            fields = [node, get(path, "compatible"), get(path, "reg", "x")]
            if node.startswith("serial@"):
                fields.append(get(path, "console"))
            print(*fields)
    for parent in ("/", "/reserved-memory"):
        if [get(parent, p, "u") for p in ("#address-cells", "#size-cells")] != ["2", "2"]:
            raise ValueError("Unexpected cell width")
        for node in children(parent):
            if parent == "/" and not node.startswith("memory@"):
                continue
            path = parent.rstrip("/") + "/" + node
            hi, lo, sh, sl = (int(s, 16) for s in get(path, "reg", "x").split())
            base, size = (hi << 32) + lo, (sh << 32) + sl
            props = run("fdtget", "-p", blob, path).split()
            if node == "share_mem":
                for label, bits in (("420", 15), ("422", 20)):
                    frame = 3840 * 2160 * bits // 8
                    print(f"share_mem minus packed UHD 10-bit {label} in bytes {size-frame:+d}")
            print(f"{path} [{base:#x}, {base+size:#x}) {size} bytes",
                  "no-map" if b"no-map" in props else "RAM")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    Path("extracted").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="extracted") as temp:
        work = Path(temp).resolve()
        unpack(args.archive, work)
        for name in DTS:
            inspect(work, name)


if __name__ == "__main__":
    main()
