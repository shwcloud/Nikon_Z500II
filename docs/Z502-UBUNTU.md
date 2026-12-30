# Build and test WonderLantern M7 on Ubuntu ARM64

[Research guide](README.md) · [Boot requirements](phases/26-inputs.md) · [Apple Silicon](Z502-MAC.md)

**Measured on Ubuntu 24.04.5 LTS aarch64.** A VM on Apple Silicon used HVF, six virtual CPUs and 8 GiB RAM. Inside Ubuntu, QEMU 10.2.4 used TCG for the test guest. A generic Cortex-A53 program read the generated settings marker. The strict Z50 II machine stopped at the missing 524,288-byte MCU image before guest execution.

## 1. Prepare a clean workspace

Use a dedicated Ubuntu ARM64 account with an unused `~/m7/bin` path. Work from the repository root. The public scripts use an ordinary temporary build directory and do not provision a VM. The original lab build used a 4 GiB RAM-backed workspace. Keep several GiB free for temporary files. No camera or firmware is required.

The lab used build-essential, python3-venv, python3-packaging, ninja-build, pkg-config, libglib2.0-dev, zlib1g-dev, libfdt-dev, libpixman-1-dev, libjpeg-dev, libx264-dev, libx265-dev, git and ca-certificates. Have these and GNU binutils available before starting the offline build.

| Local Git checkout | Required revision |
| --- | --- |
| `emulator/qemu-10.2.4` | [QEMU 10.2.4](https://gitlab.com/qemu-project/qemu/-/commit/3e0bcba1ca7d6607ca49a988d165f052a3a53323) |
| `research/zf-qemu` | [Zf reference e673d38](https://github.com/WonderLantern/zf-qemu/tree/e673d381eda58ac24cfd9c774175d1ca833c9423) |
| `emulator/z502-m7-src` | [WonderLantern M7 784ca8b](https://github.com/WonderLantern/Z50II-QEMU/tree/784ca8b570028558398794c575c9869258a76d17) |

Use the prepared QEMU 10.2.4 release directories for keycodemapdb, berkeley-softfloat-3 and berkeley-testfloat-3 under the QEMU checkout's subprojects directory. Their [content digests](../scripts/build_z502_mac.py) are checked before export. Review the [upstream builder](https://github.com/WonderLantern/Z50II-QEMU/blob/784ca8b570028558398794c575c9869258a76d17/tools/build.py) before using the [export script](../scripts/z502_ubuntu_sources.py).

## 2. Export and compile

Start with no existing sources.tar.gz in emulator/ubuntu-m2. The exporter applies the 21 upstream patches to a temporary tree and refuses to overwrite an existing archive. The checksum below records the local export for the next step.

```sh
python3 -B scripts/z502_ubuntu_sources.py
(cd emulator/ubuntu-m2 && sha256sum sources.tar.gz > sources.sha256)
JOBS=6 bash scripts/z502_ubuntu_build.sh
```

The [build script](../scripts/z502_ubuntu_build.sh) prints the temporary directory and leaves it available for inspection. With GCC 13.3, vector insertion in nikon-he-forward.inc line 32 triggered a stringop-overflow warning. The build keeps that warning visible and removes its fatal status for C++ only. The cause is unresolved. These checks do not establish HE encoder correctness.

## 3. Check the result

```sh
timeout 30 python3 -B scripts/z502_ubuntu_smoke.py
```

The [smoke test](../scripts/z502_ubuntu_smoke.py) expects both version checks, three control tests and the generic ENDM marker read to succeed. It then verifies the expected missing EX diagnostic on the strict machine. A successful test run ends with a BLOCKED line. A different failure is an error.

The lab results repeated after a VM power cycle. The public wrapper uses a fresh temporary directory instead of the private VM layout. We verified the public workflow with an export prepared on macOS and a clean temporary account directory on Ubuntu ARM64. For this split workflow, transfer only the reviewed source archive, its checksum and the public scripts to the same relative locations in the Ubuntu checkout. The Ubuntu build and smoke test reproduced the results above. Report the first difference with compiler, QEMU and host versions. Follow the [privacy guide](PRIVACY.md).
