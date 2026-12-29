# Phase 24 · What the IPCU driver actually registered

[All reports](../PHASES.md) · [Board tests](23-boards.md) · [Dependency controls](25-controls.md)

**Observation.** On pt1, selecting channels 0 through 7 registered eight receive interrupts. Closing the descriptors removed those registrations. No messages crossed the IPCU during this test.

| Condition | Result |
| --- | --- |
| base and pt0 | No IPCU device node |
| pt1 before channel selection | Device and driver present, no receive interrupt registered |
| pt1 with eight selected channels | Interrupt controller IDs 47 through 54 appeared |
| pt1 with the device disabled | No node or binding, test init still ran |

We repeated five cases twice. The virtual device recorded zero register reads and writes. Checking interrupt identifiers proved more useful than filtering the guest interrupt list by driver name. A registered interrupt by itself proves neither delivery nor a working peer.

Two builds reproduced eleven kernel modules. Device matching identified SDHCI, USB and SPI candidates. A wireless SDIO child is described in the source, so that host cannot be assigned to the recording card on this evidence alone. No production sensor interface or recording service was identified.

## Open task

From the [GPL release](16-native.md#repeat-the-source-analysis), compare include/uapi/linux/soc/nikon/ipcu.h with drivers/soc/nikon/ipcu.c. Identify what happens during driver registration, channel selection and close. Report a source reference for each state and distinguish an interrupt request from a message transfer. No hardware experiment is needed.
