"""Compare compiled active properties of Nikon's three DTS candidates offline."""
from hashlib import sha256
from pathlib import Path
import subprocess
import argparse
from io import BytesIO
import tarfile
import tempfile

from phase16 import HEADERS, DTS
from phase17 import read_kernel, ROOT


def compile_trees(archive, target=False):
    label, linux = read_kernel(archive)
    if target != (label == "Z50II"):
        raise SystemExit("Supply one Z50II package first, then other models")
    with tempfile.TemporaryDirectory(dir="extracted") as tmp:
        folder = Path(tmp)
        keep = set(HEADERS + DTS)
        with tarfile.open(fileobj=BytesIO(linux), mode="r|xz") as tar:
            for entry in tar:
                name = entry.name.removeprefix(ROOT)
                if name in keep and entry.name == ROOT + name and entry.isfile():
                    (folder / name).parent.mkdir(parents=True, exist_ok=True)
                    (folder / name).write_bytes(tar.extractfile(entry).read())
                    keep.remove(name)
                    if not keep:
                        break
        if keep:
            raise ValueError(keep)
        trees = {}
        for name in DTS:
            def run(*args, data=None):
                return subprocess.run(args, input=data, stdout=subprocess.PIPE,
                                      check=True, cwd=tmp).stdout

            cpp = run("clang", "-E", "-nostdinc", "-undef", "-D__DTS__",
                      "-x", "assembler-with-cpp", "-I", "include", name)
            dtb = run("dtc", "-q", "-s", "-I", "dts", "-O", "dtb", "-", data=cpp)
            trees[name] = run("dtc", "-q", "-s", "-I", "dtb", "-O", "dts", "-", data=dtb)
            print(Path(name).name, sha256(dtb).hexdigest())
    return trees


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("controls", type=Path, nargs="+")
    args = parser.parse_args()
    Path("extracted").mkdir(exist_ok=True)
    reference = compile_trees(args.target, target=True)
    for control in args.controls:
        current = compile_trees(control)
        for name in DTS:
            a, b = reference[name].splitlines(), current[name].splitlines()
            if a == b:
                print(Path(name).name, "identical active trees")
            elif len(a) == len(b):
                fields = [x.strip().split(b" = ")[0].decode() for x, y in zip(a, b) if x != y]
                print(Path(name).name, "differing lines", len(fields), fields[:12])
            else:
                print(Path(name).name, "different structure", len(a), len(b))
