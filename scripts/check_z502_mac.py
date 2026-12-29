"""Exercise the real QEMU machine object before its mandatory Nikon image checks."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import tempfile

from build_z502_mac import ROOT, EMU, TARGETS, OVERLAY, check, digest

BOARD = "nikon-z502-c103"
ARGS = ["-S", "-accel", "tcg", "-nodefaults", "-no-user-config", "-display", "none",
        "-monitor", "none", "-serial", "none", "-nic", "none", "-qmp", "stdio"]


def qmp(binary, work, model, commands, arguments=None):
    requests = ["qmp_capabilities", *commands, "quit"]
    data = "".join(json.dumps({"execute": name, "id": i,
                                "arguments": (arguments or {}).get(name, {})}) + "\n"
                   for i, name in enumerate(requests))
    result = sp.run([binary, *ARGS, *model], cwd=work, text=True, input=data,
                            capture_output=True, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-500:] or f"QEMU exit {result.returncode}")
    replies = {}
    for line in result.stdout.splitlines():
        msg = json.loads(line)
        if "error" in msg:
            raise RuntimeError(str(msg["error"]))
        if "id" in msg:
            replies[requests[msg["id"]]] = msg["return"]
    if set(replies) != set(requests):
        raise RuntimeError("Incomplete QMP transaction")
    return replies


def preconfig(binary, work):
    expected = {"type": BOARD + "-machine", "mcu-spi-peer": "1:0+4:1",
                "mcu-peer": False, "image-in-dram": False, "gfx-skip-unmodelled": False}
    commands = [("qmp_capabilities", {}), ("query-status", {})]
    commands += [("qom-get", {"path": "/machine", "property": k}) for k in [*expected, "smp"]]
    commands.append(("quit", {}))
    data = "".join(json.dumps(dict(execute=cmd, arguments=args, id=args.get("property", cmd)))
                   + "\n" for cmd, args in commands)
    model = ["-machine", BOARD, "-smp", "4,maxcpus=5"]
    proc = sp.run([binary, *ARGS, *model, "--preconfig"], input=data, cwd=work,
                  text=True, capture_output=True, check=True, timeout=15)
    results = {m["id"]: m["return"] for m in map(json.loads, proc.stdout.splitlines())
               if "return" in m}
    check(len(results) == len(commands), "Incomplete preconfig response")
    check(results["query-status"]["running"] is False, "Unexpected guest execution")
    for name, value in expected.items():
        check(results[name] == value, f"Unexpected QOM value for {name}")
    smp = results["smp"]
    check((smp["cpus"], smp["maxcpus"]) == (4, 5), "Unexpected SMP configuration")
    print("Selected", results["type"], "in preconfig, requested CPUs 4, maximum 5")
    print("SPI", results["mcu-spi-peer"], "| mcu-peer, image-in-dram, gfx-skip-unmodelled off")
    # Run normal initialization separately. Fail on any other error, hang or fallback.
    attempt = sp.run([binary, *ARGS, *model], input="", cwd=work, text=True,
                     capture_output=True, timeout=15)
    message = f"{BOARD} requires mcu-image (524288 bytes)"
    check(attempt.returncode == 1 and attempt.stderr.strip().endswith(message),
          f"Unexpected startup result {attempt.returncode} {attempt.stderr[-400:]}")
    print("BOOT BLOCKED |", message)


def verify_build(root):
    pins = [line.split(maxsplit=1) for line in (root / "binaries.sha256").read_text().splitlines()]
    paths = [root / "build" / name for name in TARGETS]
    check(pins == [[digest(p), str(p.relative_to(ROOT))] for p in paths],
          "Build digest mismatch")
    return paths


def run(root, repo):
    check(EMU in root.parents, "Use a build under emulator/")
    binary, img, plugin = verify_build(root)
    for exe in (binary, img):
        version = sp.check_output([exe, "--version"], text=True).splitlines()[0]
        check("version 10.2.4" in version, "Unexpected QEMU version")
        print(version)
    check("cocoa" in sp.check_output([binary, "-display", "help"], text=True).splitlines(),
          "Cocoa not built")
    print("Cocoa available |", plugin.name, "built")
    with tempfile.TemporaryDirectory(dir=root) as work:
        info = qmp(binary, work, ["-machine", "none"], ["query-machines", "qom-list-properties"],
                   {"qom-list-properties": {"typename": BOARD + "-machine"}})
        board, = [x for x in info["query-machines"] if x["name"] == BOARD]
        check(board["cpu-max"] == 5 and board["default-cpu-type"] == "cortex-a53-arm-cpu",
              "Unexpected machine class")
        fields = {x["name"] for x in info["qom-list-properties"]}
        wanted = {"mcu-menu", "mcu-navigation", "mcu-keys", "touch", "scanout-live",
                  "scanout-dump", "mcu-image", "loader", "snor-user"}
        check(wanted <= fields, f"Missing {sorted(wanted - fields)}")
        print("QOM", ", ".join(sorted(wanted)))
        preconfig(binary, work)
    verify_build(root)
    if repo:
        git = ["git", "--no-replace-objects", "-C", repo]
        check(sp.check_output([*git, "rev-parse", "HEAD"], text=True).strip() == OVERLAY
              and not sp.check_output([*git, "status", "--porcelain"]), "Check upstream source")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            for name in ("matrix", "touch", "shutter_lens"):
                source = repo / "tests" / (name + "_z502_contract.c")
                out = Path(tmp) / name
                sp.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", source, "-o", out],
                       check=True, timeout=30)
                print(sp.check_output([out], text=True, timeout=10).strip() or "PASS shutter and lens")
    print("PASS host checks only | no Nikon firmware or menus executed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("repo", nargs="?", type=Path, help="Also run the pinned host C tests")
    args = parser.parse_args()
    run(args.root.resolve(strict=True), args.repo)
