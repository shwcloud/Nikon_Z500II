"""Compare Nikon GPL source releases offline. Never execute vendor files."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import tarfile

# Map the outer SHA-256 to a product label, nested archive path and nested digest.
RELEASES = {
    "6f35e2f21389c1d509d3a2347618c84da44fa742e8628afce125b41d40181b6e":
        ("Z50II", "Z50_2", "5bbe2c14c079fe907f9fa0872c058e4f8184ed68d53a9f211fea0884c363d4b9"),
    "9a859c872e758c579c3e9576595af58c429c8b1faf73e15630f21524fba8f5c9":
        ("Z6III-1.00", "Z6_3", "76b9dca0545b6df7d42c4f81958b018f1d96fe67ae3568572f8b719c012c27a1"),
    "fbc0011d9e3e4807520c7ee25fe810d76e6b8c0bbd53009f0f964f73fa31c3e6":
        ("Z6III-2.00", "Z6_3", "9787cd6f88e5a869c0cd515eac7c093b56ef7a27ec7ca50aef7259901ae95d92"),
    "7c734bf8ee49b18dd59fdb184139895eb6e05b44dbd48ad5eadd73c155e591b6":
        ("Z5II-1.00", "Z5_2", "d6354d3d3941cca6c00d6cce4b88fb65ec60333884567dfe2ce6811ca774524e"),
}
ROOT = "linux-src-4.14/linux-4.14/"
DTS = "arch/arm64/boot/dts/nikon-xxx"
DRIVER = "drivers/soc/nikon/ipcu.c"
KEEP = {DTS + s + ".dts" for s in ("", "_pt0", "_pt1")} | {DRIVER, ".config"}
TOKENS = ("arch_irq_sgi_set_handler", "arch_irq_sgi_call", "soc/nikon/ipcu.h",
          "nikon,xxx-ipcu", "cs_pdr_addr", "cs_pdr_bit")


def read_kernel(path):
    raw = path.read_bytes()
    key = sha256(raw).hexdigest()
    if key not in RELEASES:
        raise SystemExit("Unrecognized GPL release")
    label, model, expected = RELEASES[key]
    with tarfile.open(fileobj=BytesIO(raw), mode="r|xz") as outer:
        for item in outer:
            if item.isfile() and item.name == model + "_archives/linux-src-4.14.tar.xz":
                linux = outer.extractfile(item).read()
                if sha256(linux).hexdigest() != expected:
                    raise SystemExit("Unexpected kernel archive")
                print(label, key, expected, flush=True)
                return label, linux
    raise SystemExit("No Linux archive in release")


def inventory(path, target):
    label, linux = read_kernel(path)
    if target != (label == "Z50II"):
        raise SystemExit("Supply one Z50II package first, then other models")
    files, kept = {}, {}
    hits = {k: [] for k in TOKENS}
    with tarfile.open(fileobj=BytesIO(linux), mode="r|xz") as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            name = entry.name.removeprefix(ROOT)
            if name in files:
                raise ValueError("Duplicate regular file")
            data = archive.extractfile(entry).read()
            files[name] = sha256(data).digest()
            if name in KEEP:
                kept[name] = data
            if target:
                for token in TOKENS:
                    if token.encode() in data:
                        hits[token].append(name)
    print("Regular files", len(files))
    for name in sorted(KEEP):
        print(name, files[name].hex() if name in files else "absent")
    if target:
        for key, paths in hits.items():
            print("Literal", key, *sorted(paths))
        for key in ("CH_MAX", "MAILBOX_MAX", "DATA_ARRAY_MAX"):
            match = re.search(rb"^#define\s+" + key.encode() + rb"\s+\((\d+)\)",
                              kept[DRIVER], re.M)
            if not match:
                raise ValueError("Driver definition missing")
            print(key, int(match[1]))
        boot = [k for k in files if Path(k).name in
                {"Image", "Image.gz", "Image.xz", "vmlinuz", "vmlinux", "zImage"}
                or k.endswith((".dtb", ".dtbo"))]
        print("Boot image or tree filename matches", len(boot))
    return files, kept


def compare(target, other):
    a, left = target
    b, right = other
    same = a.keys() & b.keys()
    changed = sorted(k for k in same if a[k] != b[k])
    print("Identical", len(same) - len(changed), "changed", len(changed),
          "target only", len(a.keys() - same), "control only", len(b.keys() - same))
    for name in changed:
        if name.startswith("arch/arm64/boot/dts/nikon") or len(changed) <= 12:
            print("Changed", name)
        if name.startswith(DTS) and name in left and name in right:
            x, y = left[name].splitlines(), right[name].splitlines()
            if len(x) == len(y):
                for n, (line, alt) in enumerate(zip(x, y), 1):
                    if line != alt:
                        match = re.match(rb"\s*([a-z0-9_]+)\s*=", line)
                        print("Changed line", n, match[1].decode() if match else "other")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("controls", type=Path, nargs="+")
    args = parser.parse_args()
    target = inventory(args.target, True)
    for path in args.controls:
        compare(target, inventory(path, False))


if __name__ == "__main__":
    main()
