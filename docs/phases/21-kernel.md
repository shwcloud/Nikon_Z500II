# Phase 21 · Building the published Z50 II Linux sources

[All reports](../PHASES.md) · [Earlier inventory](16-native.md) · [Next experiment](22-virt.md)

**Question.** Can the published ARM64 configuration produce a kernel and device trees on an Apple Silicon host?

The Z50 II GPL bundles labeled 1.00, 1.10 and 1.11 were identical in our sample. We treated them as one independent source. The shipped configuration and board defconfig carried different kernel labels. After processing them with the same configuration tools, the resulting configurations matched.

## What worked

We built ten ARM64 objects with Clang and compiled the base, pt0 and pt1 device trees. We queried the memory maps of paused QEMU 10.2.4 reference machines. The pt0 and pt1 RAM ranges fit the experimental Z6 III model. Its devices did not cover the pt1 interprocessor communication unit (IPCU). Matching RAM coverage does not identify a production board.

The macOS build stopped before producing a kernel image. Host utilities expected Linux ELF headers and the vDSO assembly also failed. The source tree contains case-sensitive filename pairs. Keep the kernel build on a case-sensitive Linux filesystem. [Phase 22](22-virt.md) used a disposable Linux guest.

## Open task

Use the [public GPL inventory](16-native.md#repeat-the-source-analysis) and [tree comparison](17-board.md) to check the three device trees independently. Report the source release, compiler and device tree compiler versions, RAM sizes and any mismatches. A useful counterexample would be a fourth tree selected by a documented build rule. No camera access is needed.
