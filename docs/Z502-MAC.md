# Build and check the Z50 II QEMU machine on Apple Silicon

[Phase 26 results](phases/26-qemu.md) · [Other QEMU experiments](QEMU.md) · [Privacy](PRIVACY.md) · [Current M2 test](phases/26-m2-settings.md)

This is a host build and a firmware-free stop test. It runs QEMU headlessly with guest CPUs paused and no camera, disk, firmware or network adapter. A successful test ends at a missing input. The test never boots Nikon firmware.

## Prerequisites

Use an arm64 Mac, Python 3.12, Apple Clang with C++17 support, Git, Make, Ninja, pkg-config, GLib, zlib, libfdt, pixman, libjpeg, x264 and x265. The tested Homebrew dtc prefix is `/opt/homebrew/opt/dtc`. Ninja must be on PATH. The builder uses an isolated build directory and QEMU's local Python wheels. It does not install system software.

Prepare the following trusted Git sources outside the public repository. Set QEMU_SRC, ZF_SRC and Z502_SRC to their absolute paths. The two base revisions must be available as Git objects. Use a clean checkout of the exact Z50 II revision. Read the [upstream builder](https://github.com/WonderLantern/Z50II-QEMU/blob/c89f817327674e82630fdfe5bec6d3cd8200945f/tools/build.py) before running it. Our wrapper uses its source export and board integration functions.

| Variable | Source | Revision |
| --- | --- | --- |
| QEMU_SRC | [QEMU](https://gitlab.com/qemu-project/qemu) | `3e0bcba1ca7d6607ca49a988d165f052a3a53323` |
| ZF_SRC | [WonderLantern/zf-qemu](https://github.com/WonderLantern/zf-qemu) | `e673d381eda58ac24cfd9c774175d1ca833c9423` |
| Z502_SRC | [WonderLantern/Z50II-QEMU](https://github.com/WonderLantern/Z50II-QEMU) | `c89f817327674e82630fdfe5bec6d3cd8200945f` |

QEMU must also have three local directories beneath `subprojects/`. The tested setup used the prepared directories bundled in the QEMU 10.2.4 release with a matching QEMU Git checkout. The [builder](../scripts/build_z502_mac.py) verifies their content digests. A plain Git clone alone is insufficient. The wrapper can alternatively use three local Git checkouts containing the revisions in the corresponding QEMU wrap files. This second layout follows the upstream exporter and has not been independently tested here.

| Directory | Git revision for the alternate layout |
| --- | --- |
| keycodemapdb | `f5772a62ec52591ff6870b7e8ef32482371f22c6` |
| berkeley-softfloat-3 | `b64af41c3276f97f0e181920400ee056b9c88037` |
| berkeley-testfloat-3 | `e7af9751d9f9fd3b47911f51a5cfd08af256a9ab` |

## Build offline

From the root of this repository, run the following with the three variables set. The pinned overlay applies 18 patches to a new QEMU source copy. The Mac targets include the Cocoa display backend, qemu-img and the instruction counter bundle. Original source trees stay untouched.

```sh
python3.12 -IB scripts/build_z502_mac.py "${Z502_SRC:?}" \
  --qemu "${QEMU_SRC:?}" --zf "${ZF_SRC:?}"
```

The first output line names an ignored directory under emulator/. It contains configure.log, build.log, binaries.sha256 and the build products. Keep it private. The builder automatically runs the checks. To repeat them, set BUILD_DIR to that printed directory.

```sh
python3.12 -B scripts/check_z502_mac.py "${BUILD_DIR:?}" "${Z502_SRC:?}"
```

The optional second argument enables the upstream C tests. Use only your own trusted build. The manifest detects changes after compilation and cannot establish trust in a binary supplied by someone else.

## Interpret the result

- **Machine registration.** QMP must find nikon-z502-c103 with the Cortex-A53 default and a maximum of five CPUs. The requested topology is four CPUs with room for the body MCU.
- **Preconfiguration.** QEMU must report the exact machine type and a paused state. This verifies object properties before device initialization.
- **Expected stop.** A separate QEMU process must exit with code 1 and the exact missing MCU diagnostic in [Phase 26](phases/26-qemu.md#where-c103-stops). The check itself returns zero only after all requested tests pass. An unrelated failure or a successful guest launch fails this check.
- **Host contracts.** The matrix, touch and shutter/lens tests exercise device logic in standalone C programs. No physical input or native display output is tested.

For a report include only the revision, tool versions, architecture and short diagnostic. Remove local paths. Do not upload build trees or raw logs.
