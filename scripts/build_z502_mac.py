"""Build the pinned Z50 II QEMU overlay offline, in a fresh directory on Apple Silicon."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import platform
import runpy
import shutil
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EMU = ROOT / "emulator"
QEMU = EMU / "qemu-10.2.4"
ZF = ROOT / "research/zf-qemu"
NINJA = shutil.which("ninja")
OVERLAY = "c89f817327674e82630fdfe5bec6d3cd8200945f"
BUILDER = "8041cac75f7def4a290616fff3068b17f845b6be31d4811d795b7b964afaaf71"
SUBPROJECTS = {
    "keycodemapdb": "001e186480cf0a424614f28d02a9ed0e056ea09b3ed87be9b9039b85ed9d6575",
    "berkeley-softfloat-3": "47f977b20a6e668a3523b47c6becf19022c8d079cc5d9cb473c39545ceb0033b",
    "berkeley-testfloat-3": "1a139db7f2d93e531edc52120827f321d148540da3846111899d58c7e5b2b487",
}
TARGETS = ("qemu-system-aarch64", "qemu-img", "tests/tcg/plugins/libinsn.dylib")
FLAGS = (
    "--target-list=aarch64-softmmu", "--disable-download", "--enable-plugins",
    "--without-default-features", "--enable-tcg", "--enable-tools", "--enable-fdt=system",
    "--enable-pixman", "--enable-cocoa", "--disable-debug-info", "--disable-docs",
    "--disable-werror", "--disable-pvg", "--extra-cflags=-I/opt/homebrew/opt/dtc/include",
    "--extra-ldflags=-L/opt/homebrew/opt/dtc/lib",
)


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def tree_digest(parent):
    h = sha256()
    for p in sorted(parent.rglob("*")):
        check(not p.is_symlink(), f"Unexpected link under {parent.name}")
        if p.is_file():
            h.update(p.relative_to(parent).as_posix().encode() + b"\0" + bytes.fromhex(digest(p)))
    return h.hexdigest()


def prepare(repo, root):
    # Use the reviewed source-export functions only. Keep the upstream checkout untouched.
    git = ["git", "--no-replace-objects", "-C", str(repo)]
    check(sp.check_output([*git, "rev-parse", "HEAD"], text=True).strip() == OVERLAY,
          "Unexpected Z50II-QEMU revision")
    check(not sp.check_output([*git, "status", "--porcelain"]), "Overlay checkout changed")
    builder = repo / "tools/build.py"
    check(digest(builder) == BUILDER, "Unreviewed upstream build script")
    check(NINJA is not None, "Put a trusted Ninja executable on PATH")
    upstream = runpy.run_path(str(builder))
    src = root / "src"
    # git apply must operate on the exported tree, outside our project's index.
    os.environ["GIT_CEILING_DIRECTORIES"] = str(root)
    # The official Git checkout may have the three subprojects as separate
    # checkouts. A release source bundle instead has already prepared trees.
    git_deps = all((QEMU / "subprojects" / name / ".git").exists() for name in SUBPROJECTS)
    if git_deps:
        upstream["prepare"](argparse.Namespace(source=QEMU, zf=ZF, subprojects=None), src)
    else:
        upstream["prepare_sources"](QEMU, ZF, src)
    upstream["sync_board"](src)
    check("nikon-z502-c103.c" in (src / "hw/arm/meson.build").read_text(), "Board missing")
    for name, expected in ([] if git_deps else SUBPROJECTS.items()):
        source = QEMU / "subprojects" / name
        check(tree_digest(source) == expected, f"Unexpected bundled subproject {name}")
        shutil.copytree(source, src / "subprojects" / name)
    print("Prepared", len(upstream["PATCHES"]), "QEMU source patches", flush=True)


def build(repo):
    EMU.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=EMU, prefix="z502-mac-"))
    print("Workspace", root.relative_to(ROOT), flush=True)
    prepare(repo, root)
    obj = root / "build"
    obj.mkdir()
    env = dict(os.environ,
               PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    for label, cmd in (("configure", [root / "src/configure", *FLAGS, "--python=" + sys.executable]),
                       ("build", [NINJA, "-j6", *TARGETS])):
        log = root / (label + ".log")
        print("Running", label, flush=True)
        with log.open("xb") as out:
            result = sp.run(cmd, cwd=obj, env=env, stdout=out, stderr=sp.STDOUT)
        check(result.returncode == 0, f"{label} failed. See {log}")
    with (root / "binaries.sha256").open("x") as out:
        for name in TARGETS:
            path = obj / name
            print(digest(path), path.relative_to(ROOT), sep="  ", file=out)
    sp.run([sys.executable, "-B", ROOT / "scripts/check_z502_mac.py",
            root.relative_to(ROOT), repo], cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="Local pinned Z50II-QEMU checkout")
    parser.add_argument("--qemu", type=Path, default=QEMU, help="Local QEMU Git checkout")
    parser.add_argument("--zf", type=Path, default=ZF, help="Local zf-qemu Git checkout")
    options = parser.parse_args()
    QEMU = options.qemu.resolve(strict=True)
    ZF = options.zf.resolve(strict=True)
    check((sys.platform, platform.machine()) == ("darwin", "arm64"), "Requires Apple Silicon")
    check(sys.version_info >= (3, 12), "Use Python 3.12 or newer")
    build(options.repo.resolve(strict=True))
