"""Compare verified Nikon GPL source disclosures. No vendor programs are run."""
import argparse
import filecmp
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import combinations
from pathlib import Path
import re
import subprocess as sp
import tarfile
import zipfile

from phase16 import DTS, HEADERS, ROOT
import tempfile


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


RELEASES = {
    "Z50II-1.11": ("Z50_2", "6f35e2f21389c1d509d3a2347618c84da44fa742e8628afce125b41d40181b6e",
                   "5bbe2c14c079fe907f9fa0872c058e4f8184ed68d53a9f211fea0884c363d4b9"),
    "Z6III-2.00": ("Z6_3", "fbc0011d9e3e4807520c7ee25fe810d76e6b8c0bbd53009f0f964f73fa31c3e6",
                   "9787cd6f88e5a869c0cd515eac7c093b56ef7a27ec7ca50aef7259901ae95d92"),
    "ZR-2.00": ("ZR", "876ec9b7baf279fabf2e2fbd9f1d6bdb53da250e096949703d5d1c94973f518d",
                "b52b42cebe93f154ddc080aa1be3bae519c45c6537286f8c60f0f2bd0d0785e4"),
}
LINUX = "linux-src-4.14.tar.xz"
WATCH = (".config", "arch/arm64/kernel/smp.c", "drivers/soc/nikon/ipcu.c", "drivers/uio/uio_pdrv_genirq.c",
         "drivers/tty/serial/nkj_uart.c", "drivers/irqchip/irq-gic-v3.c", "drivers/spi/spi-nikon.c",
         "drivers/mmc/host/sdhci-nikon.c", "drivers/usb/host/xhci-sc2007.c")
TERMS = (b"/dev/nikon_ipcu", b"arch_irq_sgi_set_handler", b"ipcu_set_ch", b"nikon_ipcu",
         b"r3d ne", b"redcode", b"log3g10", b"redwidegamutrgb", b"false color", b"n-log", b"rwglog3g10", b"false_color", b"falsecolor")
BSP = re.compile(r"nikon|nkj_uart|xhci-sc2007|Kconfig\.IPISGI|arch/arm64/kernel/smp\.c|drivers/uio/uio_pdrv_genirq\.c", re.I)
BOARD_TERMS = (b"threadx", b"toppers", b"rtos", b"itron", b"vxworks", b"t-kernel", b"expeed", b"bayer", b"hevc")


def compile_tree(folder, name):
    def tool(*cmd, data=None):
        return sp.check_output(cmd, cwd=folder, input=data)
    code = tool("clang", "-E", "-nostdinc", "-undef", "-D__DTS__", "-x", "assembler-with-cpp",
                "-I", "include", name)
    dtb = tool("dtc", "-q", "-s", "-I", "dts", "-O", "dtb", "-", data=code)
    text = tool("dtc", "-q", "-s", "-I", "dtb", "-O", "dts", "-", data=dtb)
    print("DTB", Path(name).stem, sha256(dtb).hexdigest())
    return text.splitlines()


def pair(current, prior):
    target = RELEASES["ZR-2.00"][1]
    require(digest(current) == digest(prior) == target, "ZR hash mismatch")
    require(filecmp.cmp(current, prior, shallow=False), "ZR archive contents differ")
    print("ZR 1.11 and 2.00 identical", current.stat().st_size, "bytes", target)


def read(label, archive, folder):
    model, expected, kernel = RELEASES[label]
    require(digest(archive) == expected, "unexpected package "+label)
    print("Release", label, expected, flush=True)
    folder.mkdir()
    files, links, kept = {}, {}, set(DTS + HEADERS)
    components, matches = {}, Counter()
    board = 0

    def record(key, data):
        nonlocal board
        component, path = key
        files[key] = sha256(data).digest()
        rel = path.removeprefix(ROOT)
        raw = data.lower()
        for token in TERMS:
            matches[token] += int(token in raw)
        if component != LINUX:
            return
        if path == ROOT + rel and rel in kept:
            p = folder / rel
            p.parent.mkdir(exist_ok=True, parents=True)
            with p.open("xb") as out:
                out.write(data)
            kept.remove(rel)
        if b"false color" in raw and rel.startswith("drivers/staging/media/atomisp/"):
            matches[b"atomisp"] += 1
        if BSP.search(rel) or b"config_arch_nikon_xxx" in raw:
            board += 1
            for token in BOARD_TERMS + (b"false color", b"n-log"):
                matches[b"board "+token] += int(token in raw)

    with tarfile.open(archive, "r|xz") as outer:
        for item in outer:
            if not item.isfile():
                continue
            name = Path(item.name).name
            require(name not in components and item.name == model+"_archives/"+name, "component")
            body = outer.extractfile(item).read()
            components[name] = sha256(body).hexdigest()
            if name == LINUX:
                require(components[name] == kernel, "nested kernel")
            if name.endswith(".zip"):
                with zipfile.ZipFile(BytesIO(body)) as extra:
                    for entry in extra.infolist():
                        if entry.is_dir():
                            continue
                        key = (name, entry.filename)
                        require(key not in files and key not in links, "duplicate ZIP path")
                        data = extra.read(entry)
                        if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                            links[key] = (b"2", data.decode())
                        else:
                            record(key, data)
                continue
            with tarfile.open(fileobj=BytesIO(body), mode="r|xz") as tar:
                for f in tar:
                    key = (name, f.name)
                    require(key not in files and key not in links, "duplicate path")
                    if f.issym() or f.islnk():
                        links[key] = (f.type, f.linkname)
                    if not f.isfile():
                        continue
                    record(key, tar.extractfile(f).read())
    require(not kept and digest(archive) == expected, "incomplete or changed inputs")
    print("Components", len(components), "regular", len(files), "links", len(links),
          "Linux regular", sum(k[0] == LINUX for k in files), "board subset", board)
    for name, h in sorted(components.items()):
        print("Archive", name, h)
    for k in WATCH:
        print("Linux", k, files[LINUX, ROOT+k].hex())
    for title, terms, prefix in [("All literal counts", TERMS, b""), ("Board literal counts", BOARD_TERMS, b"board ")]:
        print(title, *[t.decode()+"="+str(matches[prefix+t]) for t in terms], sep=" | ")
    print("False color in atomisp", matches[b"atomisp"], "board false color", matches[b"board false color"],
          "board n-log", matches[b"board n-log"])
    trees = {k: compile_tree(folder, k) for k in DTS}
    return files, links, trees


def difference(a, b):
    common = a.keys() & b.keys()
    changed = sorted(k for k in common if a[k] != b[k])
    return len(common)-len(changed), changed, sorted(a.keys()-common), sorted(b.keys()-common)


def properties(lines):
    """Index canonical dtc output, retaining node renames as explicit differences."""
    nodes, result = [], {}
    for row in lines:
        line = row.decode().strip()
        if not line or line == "/dts-v1/;":
            continue
        if line.endswith(" {"):
            node = line[:-2]
            # These three nodes are unique in pt1. Reject any ambiguous pairing.
            key = re.sub(r"^(memory@|spi@0x|rtc0x)[0-9a-fA-F]+$", r"\1*", node)
            nodes.append("" if node == "/" else key)
            label = "/".join(nodes) + "/[name]"
            require(label not in result, "ambiguous node")
            result[label] = node
        elif line == "};":
            require(nodes, "unmatched closing brace")
            nodes.pop()
        else:
            require(nodes and line.endswith(";"), "unexpected dtc output")
            name, _, value = line[:-1].partition(" = ")
            label = "/".join(nodes + [name])
            require(label not in result, "duplicate property")
            result[label] = value
    require(not nodes and "/[name]" in result, "incomplete tree")
    return result


def compare(left, right):
    for what, x, y in [("All regular", left[0], right[0]), ("Linux regular",
                        {k:v for k,v in left[0].items() if k[0] == LINUX},
                        {k:v for k,v in right[0].items() if k[0] == LINUX}),
                       ("Links", left[1], right[1])]:
        same, delta, only_a, only_b = difference(x, y)
        print(what, "identical", same, "changed", len(delta), "left-only", len(only_a), "right-only", len(only_b))
        if what == "Linux regular":
            for k in delta:
                print("Changed Linux", k[1].removeprefix(ROOT))
        if what == "All regular":
            for title, group in [("Changed", delta), ("Left-only", only_a), ("Right-only", only_b)]:
                print(title, *sorted(Counter(k[0] for k in group).items()))
    for name in DTS:
        a, b = properties(left[2][name]), properties(right[2][name])
        _, delta, removed, added = difference(a, b)
        print("Active", Path(name).stem, "changed", len(delta), "removed", len(removed), "added", len(added))
        for key in sorted(delta + removed + added):
            print(key, a.get(key, "(absent)"), "->", b.get(key, "(absent)"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("archives", nargs=3, type=Path, help="Z50II 1.11, Z6III 2.00, ZR 2.00")
    ap.add_argument("prior", type=Path, help="ZR 1.11")
    args = ap.parse_args()
    pair(args.archives[-1], args.prior)
    with tempfile.TemporaryDirectory() as tmp:
        results = {label: read(label, file, Path(tmp)/label)
                   for label, file in zip(RELEASES, args.archives, strict=True)}
        for a, b in combinations(results, 2):
            print("Compare", a, b)
            compare(results[a], results[b])
