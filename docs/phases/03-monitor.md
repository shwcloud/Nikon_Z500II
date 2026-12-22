# Phase 03 · Measure exposure on ARM64

[All reports](../PHASES.md) · [QEMU setup](../QEMU.md#2-validate-the-arm64-exposure-monitor)

## Question

Can we compute a display mask and waveform without changing the 10-bit input? The [guest](../../monitor/virt.c) reads a 640 × 360 plane of little-endian 16-bit words. It assigns bits 0–2 of the output mask to the exposure zone and bit 3 to the zebra flag.

## Lab observations

The original test sampled position (3, 3) in every zero-based 6 × 6 block of 264 UHD frames. This produced 60,825,600 samples. Two QEMU builds matched independent NumPy calculations. The checks included a before-and-after comparison of the input, output guard regions and a disabled-monitor run with the output initially filled with a nonzero value.

Each waveform bin covers four columns and eight code values. A 160 × 128 histogram should contain 230,400 counts per frame in total. A single bin can receive at most 1,440 samples.

A separate rounding test converted both the input and thresholds to eight bits. The 921 threshold still started at 921. The 1003 threshold began accepting 1001 and 1002 as well. Across that particular clip, 707,220 samples changed exposure zones. The percentage depends on the scene.

## Reproduce

```sh
python3 -B scripts/test_video.py VideoChecks.test_thresholds -v
python3 -B scripts/virt_monitor.py
```

The first command checks the rounding boundaries with standard Python. The second runs generated planes through QEMU, with Clang and NumPy. See the [palette](../COLOR.md) and [host checks](../../scripts/virt_monitor.py).

## Open task

Add constant planes at each palette boundary and its immediate neighbors. Check both zone membership and total waveform counts, including the all-zero and all-1023 cases. Keep the disabled-display expectation at zero. A synthetic success establishes arithmetic correctness only.
