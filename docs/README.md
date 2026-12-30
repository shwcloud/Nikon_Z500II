# Nikon Z50 II research guide

[Project home](../README.md) · [All phase reports](PHASES.md) · [Contribute](../CONTRIBUTING.md) · [Privacy](PRIVACY.md)

## Current work · Phase 26

**Can the original C1.03 menu run in QEMU without personal camera settings?** We can build the emulator on Apple Silicon and Ubuntu ARM64. The strict machine stops before guest execution when it asks for EX. The original menu has yet to run in our lab.

| Choose a task | Start here | What counts as a result |
| --- | --- | --- |
| Understand the boot requirements | [Boot inputs and evidence](phases/26-inputs.md) | Distinguish fixed programs, personal data and virtual storage. |
| Test without a camera or QEMU | [Generate synthetic settings](phases/26-m2-settings.md) | Match the synthetic file length and SHA-256. |
| Reproduce a host build | [Apple Silicon](Z502-MAC.md) or [Ubuntu ARM64](Z502-UBUNTU.md) | Identify the exact revision and first startup diagnostic. |
| Compare the two emulator projects | [BCLWC reset and five-core results](phases/26b-bclwc-reset.md) | Separate diagnostic programs from stock firmware. |
| Work with an existing native menu setup | [M2 controlled comparison](phases/26-m2-settings.md) | Keep NAND fixed and report which interactive checkpoints pass with generated settings. |

## Earlier work

- [Phases 1–26](PHASES.md) link each research question to its method and limitations.
- [Virtual boards and CPU startup](QEMU.md) explain the diagnostic guests.
- [Color processing](COLOR.md) covers the experimental transforms.
- [CineScope](phases/15-monitor.md) covers monitoring and exporting existing clips.
- [Browser simulator](../README.md#1-try-the-simulator) demonstrates controls and exposure tools.

For a useful report, include the source revision, host platform, guest machine, input category and first unexpected result. Keep private logs, images and device identifiers local.
