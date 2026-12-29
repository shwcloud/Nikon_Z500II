# Phase 22 · Linux reaches userspace on QEMU virt

[All reports](../PHASES.md) · [Build feasibility](21-kernel.md) · [Candidate boards](23-boards.md)

**Result.** Linux 4.14.313-ts-aarch64 built from the [Nikon Z50 II GPL release](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.11.html) ran a test init process on QEMU 10.2.4. The machine was generic ARM64 virt with a single virtual Cortex-A53. QEMU supplied the device tree. The lab supplied the initramfs.

## Build and controls

Two builds of each variant matched byte for byte within that variant. Both images were 6,101,000 bytes. The console variant enabled the PL011 serial driver, its console and early console support. The baseline retained the published configuration.

| Experiment | Observed behavior |
| --- | --- |
| Baseline configuration | Shutdown and reboot controls worked |
| Console variant, GICv3 at reset, 512 MiB | Stopped progressing after the Linux banner |
| Console variant, GICv2, 512 MiB | Test PID 1 and clean poweroff |
| Console variant, prepared virtual GICv3, 120, 212 and 512 MiB | Test PID 1 reached userspace at all three sizes |

The test process checked the release, architecture and running configuration. Reaching PID 1 establishes that the kernel can run this lab userspace. The production bootloader, camera services, video pipeline and menus were absent.

## Open task

Review the [published source inventory](16-native.md#repeat-the-source-analysis) for the interrupt controller and console choices. If you independently build a kernel, document the toolchain, configuration changes, virtual machine and shutdown marker. Separate serial silence from a demonstrated boot failure. Keep images and full logs private.
