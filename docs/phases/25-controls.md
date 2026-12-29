# Phase 25 · Shared memory controls and video color labels

[All reports](../PHASES.md) · [Channel registration](24-ipcu.md) · [Current QEMU work](26-qemu.md)

## Are the memory declarations needed for registration?

Two runs covered ten cases each. The three candidate boards reached the test init process with and without reserved-memory declarations on the guest copies. On pt1, all eight receive interrupts registered and were released in four configurations. We retained both declarations, removed the reserved-memory declaration, removed the userspace I/O declaration, then removed both.

Registration worked in all four cases. No production peer was present. This result leaves the requirements for actual data transfer and video buffers open.

## Can generic color fields identify N-Log?

We compared the camera Picture Control field, MOV color atom and HEVC sequence information in six Z50 II C1.10 clips. The first-slice count matched the sample count in each file.

| Camera label | Clips | Pictures | Luma depth | MOV and HEVC primaries, transfer, matrix |
| --- | ---: | ---: | ---: | --- |
| N-LOG | 3 | 1,371 | 10 bits | 1, 1, 1 |
| VIVID | 3 | 276 | 8 bits | 1, 1, 1 |

Both groups also signaled full range. The identical triplets cannot distinguish the two profiles in this sample. Bit depth and profile varied together, so these examples cannot establish a general bit-depth rule.

## Open task

Review the [earlier metadata work](19-crop.md) or build synthetic metadata cases where the container and camera labels disagree. A reader should retain both observations and expose ambiguity. Share field names, counts and interpretation only. Keep recordings and camera-specific metadata private.
