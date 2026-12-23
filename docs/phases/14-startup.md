# Phase 14 · Separate program loading from CPU reset

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md) · [Previous handoff experiment](13-boot.md)

**The original Z50 II firmware has yet to boot.** The new experiment shows why a successful start in QEMU can depend on a loader option. We can place identical instructions at the same virtual board RAM location and observe two different initial program counters (PCs).

## Did either update provide a usable starting point?

We checked six update packages against local SHA-256 manifests before and after reading them. Both Z50 II packages were 107,828,357 bytes long. A two-byte prefix by itself produced thousands of false leads.

| Update | MZ occurrences | Full PE signatures | ELF, FDT or ARM64 Image signatures |
|---|---:|---:|---:|
| Z50 II C1.10 | 1,730 | 0 | 0 |
| Z50 II C1.11 | 1,730 | 0 | 0 |
| Z5 II C1.20 | 1,660 | 0 | 0 |
| Z6 III C2.00 | 1,774 | 0 | 0 |
| Z6 III C2.01 | 1,785 | 0 | 0 |
| ZR C2.00 | 1,770 | 0 | 0 |

The [format checks](../../scripts/phase14_formats.py) search at every byte alignment. They screen selected ARM ELF executables, ARM PE files with an MZ stub, version 17 device trees and ARM64 Image headers with explicit lengths. No candidate passed. These checks have limited format coverage. They cannot rule out a different representation or establish what actually runs on the camera.

We also searched both Z50 II revisions for 11 literal terms associated with hardware descriptions, including the ACPI root pointer signature, device tree properties, GICv3 and PL011. None appeared. A separate name search across 225 selected files in the two reference projects found no explicit Z50 II designation in the spellings tested. We have no verified target memory map, CPU reset state or peripheral sequence. The counts above are lab observations. The tests below use generated data only.

## What determines the initial PC in the control?

The [driver](../../scripts/phase14_virt.py) uses QEMU's generic Arm virt machine, TCG and a Cortex-A53. It checks the generated device tree against the requested RAM size, CPU, interrupt controller and UART. The tree and the machine come from the same emulator. This is a consistency check.

A generated ELF contains a 28-byte segment. The first instruction loops. The intended entry lies four bytes later, at file offset 4,100. At that entry the program reads CurrentEL, writes one byte to a virtual serial port, sets X6 to 14 and loops. The driver uses three fresh processes for each configuration.

| Control | RAM check | Initial PC | Execution |
|---|---|---|---|
| No loader | No test segment requested | 0 | Remains paused |
| ELF loaded without selecting a CPU | All 28 bytes match | 0 | Remains paused |
| Same ELF with CPU 0 selected | All 28 bytes match | Entry from ELF | Runs twice, including one reset |

The generic loader sets the PC when a CPU is selected. In the third control the PC returns to the selected entry after a virtual system reset. A trace of that PC alone cannot establish the physical camera's reset vector.

| virt setting | RAM | Loader-selected PC | Guest CurrentEL | Serial after both passes |
|---|---:|---:|---:|---|
| secure off | 128 MiB | 0x40200004 | 0x4 (EL1) | AA |
| secure on | 128 MiB | 0x40200004 | 0xC (EL3) | AA |
| secure on | 256 MiB | 0x40400004 | 0xC (EL3) | BB |

The first two rows use byte-identical ELFs. The third changes both RAM size and test program to exercise a second location. Two builds of QEMU 10.2.4 and one of 11.1.4 passed. Across 27 test processes, 18 stayed paused and nine ran twice, giving 18 synthetic executions. All addresses in this table belong to virt.

## Reproduce the controls

For ten fixture tests, run the following command from the repository root using Python 3.10 or later. The tests include truncated files, an unaligned header, a misleading prefix, a delayed completion and a stalled response.

```sh
python3 -B scripts/test_phase14.py -v
```

For the virtual experiment, put qemu-system-aarch64 with TCG and fdtget on your PATH. The driver creates temporary fixtures and accepts no firmware input. It uses no network interface or disk in the guest.

```sh
python3 -B scripts/phase14_virt.py
```

Expect three lines confirming 28 bytes in RAM with PC zero, six cycle lines and a final PASS. Each execution checks both the final PC and registers. Report your QEMU version and the first failed expectation if results differ.

The [Phase 14B follow-up](14b-profiles.md) checks desktop model metadata and the local histories of both emulator projects.

## Open task

Add a fourth **synthetic** control using the same 128 MiB configuration. Keep the segment base fixed and move the ELF entry by inserting a second guard instruction. Verify the full segment in RAM, the new entry PC with CPU selection, zero PC without selection, and identical serial output after reset. Include a negative case where the declared entry falls beyond the file-backed segment.

For work on the actual Z50 II, the most useful contribution is a verifiable, model-specific reference identifying the starting image, its load location, reset state or an initial RAM range. Describe which fact it establishes and how to check it independently. Keep firmware, dumps, private logs and device identifiers out of the issue. The project has yet to build a validated Z50 II board.
