# QEMU experiments

[Home](../README.md) · [Research phases](PHASES.md)

For the current Z50 II C1.03 investigation, read the [boot requirements](phases/26-inputs.md), then choose [Ubuntu ARM64](Z502-UBUNTU.md) or [Apple Silicon](Z502-MAC.md). The GPL Linux experiments and synthetic handoff tests use separate machines.

The three experiments below and the linked Phase 14 test run without camera files. The first checks a generic virtual machine. The second runs the exposure monitor. The third uses model-specific research builds to test the handoff between two synthetic programs.

For the [Phase 14 loading and reset experiment](phases/14-startup.md), use the generic virt machine with fdtget. The driver tests both paused and running configurations independently of the two reference boards.

## 1. Check the generic virtual machine

Use Python 3, QEMU for AArch64 and qemu-img. Run the commands from the repository root.

```sh
qemu-system-aarch64 --version
qemu-img --version
python3 -B scripts/test_qemu_trace.py
```

The script creates a temporary virtual disk for a snapshot. The emulated Cortex-A53 writes the letter A to a virtual serial port. The script checks the serial write, the instruction trace and the program counter after restoring the snapshot.

Look for `UART=A` and `Snapshot restored PC=0x40200000`. This address belongs to the QEMU `virt` test.

If the virtual machine fails to start, check whether your build supports the `virt` machine and TCG acceleration. If only the trace check fails, check whether the build provides the `memory_region_ops_write` event and whether the trace format has changed.

## 2. Validate the ARM64 exposure monitor

This test also needs NumPy and a Clang build that supports the `aarch64-none-elf` target. The virtual CPU runs the C code. Python checks the output on the host.

```sh
clang --version
python3 -c "import numpy; print(numpy.__version__)"
python3 -B scripts/virt_monitor.py
```

The script performs five checks.

1. Compile [virt.c](../monitor/virt.c) and verify the code section of the ARM64 object file.
2. Generate four 640 × 360 planes covering all 1,024 luma codes.
3. Load the program and data into virtual memory, start the guest and wait for its response over the virtual serial port.
4. Check each False Color and zebra mask value at thresholds 0, 921 and 1023. Compare the waveform counts with an independent calculation in Python.
5. Repeat with the display disabled. Verify that the guest rejects an invalid threshold and a sample outside the 10-bit range. Check that the input data and memory guards remain intact.

A successful run prints a line beginning with `OK: 1024`. If the script rejects pending relocations, the compiler produced an object file that differs from the expected layout. Keep the check in place and record the compiler version.

## 3. Test the handoff between CPU cores

This optional experiment requires the research machines listed below. Standard QEMU builds lack these machine types. We used the following third-party revisions with QEMU 10.2.4. Their source trees and executables are distributed separately.

| Machine | Reference project | Revision studied |
|---|---|---|
| nikon-z63 | [WonderLantern/z63-qemu](https://github.com/WonderLantern/z63-qemu) | `25871258722c5cc4888e1c15bc51d98869ba30fc` |
| nikon-zf | [WonderLantern/zf-qemu](https://github.com/WonderLantern/zf-qemu) | `e673d381eda58ac24cfd9c774175d1ca833c9423` |

### Prepare the test

Use a trusted local build for the machine you want to test, plus `dtc` and `fdtget`. Verify the origin of the executable before running it. Record its SHA-256 digest when you build it and keep the reference digest separately to detect later changes. Use `-machine help` to check which machine types the executable supports.

Set the shell variables for the model you plan to test. Run the corresponding command from the repository root.

| Variable | Value |
|---|---|
| `QEMU_Z63` or `QEMU_ZF` | Path to the matching AArch64 QEMU executable |
| `SHA_Z63` or `SHA_ZF` | Expected SHA-256 digest of that executable |
| `ZF_BOARD` | For the Zf only, path to the original `hw/arm/nikon-z63.c` in the integrated Zf source tree. The script verifies the file before reading the model’s static header. |

```sh
python3 -B scripts/phase13_boot.py --help

python3 -B scripts/phase13_boot.py --model nikon-z63 \
  --qemu "$QEMU_Z63" --sha256 "$SHA_Z63" --expect-el 1

python3 -B scripts/phase13_boot.py --model nikon-zf \
  --qemu "$QEMU_ZF" --sha256 "$SHA_ZF" --zf-board "$ZF_BOARD" --expect-el 1
```

### Interpret the readings

CPU0 writes a signal to virtual RAM. CPU3 receives the device tree address in X0 and should start with X1 through X3 set to zero. The test program saves the current exception level (`CurrentEL`) in X4, the first word of the device tree in X5 and a completion marker in X6. The test also checks that CPU3 stays idle during the observation window when CPU0 sends a different signal. It uses temporary files with networking and block devices disabled.

The original QEMU monitor reported EL1h after startup, but the instruction running on CPU3 read `0xC`, which corresponds to EL3. To reproduce that specific discrepancy on the original builds, use `--expect-el 3`. With this setting, a passing result means the test observed the expected discrepancy.

### Compare the proposed change

The contract for `arm_emulate_firmware_reset` makes the caller responsible for rebuilding the translation flags. [phase13_build.py](../scripts/phase13_build.py) prints a proposed revision of the board source to standard output. Run the following example from a disposable copy of the repository. Choose a fresh output filename and review the difference.

```sh
python3 -B scripts/phase13_build.py "$ZF_BOARD" > nikon-z63-proposed.c
diff -u "$ZF_BOARD" nikon-z63-proposed.c
```

The proposal calls `arm_rebuild_hflags` after the transition when TCG is active. To compare the readings, build a separate working tree with the change using the reference project's build instructions. Record the new executable's digest and update the matching executable and hash variables. For the Zf, keep `ZF_BOARD` pointing to the original reference source used to read the header.

Repeat the test with `--expect-el 1`. In both modified builds, X4 changed to `0x4`, matching the EL1h state reported by the monitor.

Across four builds, the 24 scenarios produced 16 expected rejections, four waits and four starts. The second stage is a short synthetic program accompanied by a gzip marker. Neither Linux nor Nikon firmware ran in these tests. The results do not establish the Z50 II memory map.

## 4. Find the source files

| Files in [monitor](../monitor/) | Purpose |
|---|---|
| `virt.c` and `parade.c` | Exposure measurement and RGB channel analysis |
| `phase5.c`, `phase6_bayer.c` and `z63_scanout.c` | Color, Bayer and display experiments on the reference machine |
| `z50ii_lab.c` and `phase7.c` | Functional test board and guest program |
| `z50ii_timed.c`, `phase8*.c` and `phase9*.c` | Timed queue, color conversion and peak detection |
| `z50ii_movie.c`, `z50ii_av.c`, `phase10.c` and `phase11.c` | Packet layout, audio and reset experiments |

The generic monitor test compiles `virt.c`. The other files document experiments that use specific boards and test setups. The public release omits private video processing scripts and has no universal build procedure for these boards. Treat all test addresses as specific to their virtual machines.
