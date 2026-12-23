"""Inventory boot files and board references across the pinned Nikon GPL sources."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import re
import tarfile

from phase16 import PACKAGE

BOOT = re.compile(r"^(?:init|linuxrc|inittab|rcS|initrd|initramfs|rootfs)(?:\..*)?$")
ARCHIVE = re.compile(r"\.(?:cpio|squashfs|ubifs|cramfs|ext[234]|img)(?:\.(?:gz|bz2|xz|lz4))?$")
SOURCES = ("usr/Makefile", "scripts/gen_initramfs_list.sh")
LINUX_ROOT = "linux-src-4.14/linux-4.14/"
TOKENS = (b"nikon-xxx_pt1", b"nikon-xxx_pt0", b"nikon-xxx.dtb", b"z50_2", b"n2318",
          b"/dev/nikon_ipcu", b"cs_pdr_bit", b"cs_pdr_addr")


def scan(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PACKAGE:
        raise SystemExit("Unrecognized Z50II GPL release")
    print("GPL", PACKAGE)
    counts, hits = Counter(), Counter()
    with tarfile.open(fileobj=BytesIO(raw), mode="r|xz") as outer:
        for item in outer:
            if not item.isfile():
                continue
            counts["archives"] += 1
            with tarfile.open(fileobj=outer.extractfile(item), mode="r|xz") as tree:
                for entry in tree:
                    p = PurePosixPath(entry.name)
                    if entry.issym() or entry.islnk():
                        counts["links"] += 1
                        if BOOT.match(p.name) or BOOT.match(PurePosixPath(entry.linkname).name):
                            counts["links with boot-like names or destinations"] += 1
                        continue
                    if not entry.isfile():
                        continue
                    counts["regular"] += 1
                    if ARCHIVE.search(p.name) or (BOOT.match(p.name) and
                            p.name.endswith((".gz", ".bz2", ".xz", ".lz4"))):
                        print("Image-like name", p.name)
                        counts["image names"] += 1
                    if entry.name.endswith(("/sbin/init", "/bin/busybox", "/etc/inittab",
                                            "/etc/init.d/rcS", "/linuxrc")):
                        counts["startup paths"] += 1
                        print("Startup path suffix", entry.name)
                    data = tree.extractfile(entry).read()
                    if data.startswith((b"070701", b"070702")):
                        counts["newc or crc prefix"] += 1
                    if entry.name in (LINUX_ROOT + name for name in SOURCES):
                        print("Source", p.name, sha256(data).hexdigest())
                    lower = data.lower()
                    for token in TOKENS:
                        if token in lower:
                            hits[token] += 1
    for k in ("archives", "regular", "links", "links with boot-like names or destinations",
              "startup paths", "image names", "newc or crc prefix"):
        print(k, counts[k])
    for token in TOKENS:
        print(token.decode(), hits[token])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    scan(parser.parse_args().archive)
