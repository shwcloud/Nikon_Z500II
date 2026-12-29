# Phase 23 · Three candidate device trees and the Nikon serial console

[All reports](../PHASES.md) · [Generic Linux boot](22-virt.md) · [IPCU tests](24-ipcu.md)

We ran the baseline Linux kernel with the three device trees reconstructed from the GPL release. The [experimental machine source](../../monitor/phase23_board.c) uses an emulated NKJ serial port. It enters the kernel directly with a prepared interrupt controller and simplified clocks. It does not reproduce the camera reset sequence.

| Tree | Guest RAM | Default serial output | Enabled serial console |
| --- | ---: | --- | --- |
| base | 120 MiB | PID 1 visible | Interactive shell |
| pt0 | 120 MiB | Silent | Interactive shell |
| pt1 | 212 MiB | Silent | Interactive shell |

The test ran eleven cases three times. The console-enabled sessions ran a shell arithmetic check, observed receive and transmit interrupts and powered down through the lab shutdown device. The test copies of pt0 and pt1 required a console property change. Rejecting an early clock read on base produced neither serial output nor the shutdown marker within three seconds.

Only pt1 registered the IPCU device in this experiment. Selecting the production tree still requires independent evidence. All three could run our test userspace.

## Open task

Compare the [board model](../../monitor/phase23_board.c) with the [GPL inventory](16-native.md#repeat-the-source-analysis). Classify one clock, UART or interrupt assumption as specified by the source, chosen for the lab or still unknown. Include the exact source revision and a test that could disprove your classification. The board file is for source review and requires the separate reference QEMU source tree.
