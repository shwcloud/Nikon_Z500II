# Phase 06 · Separate bit depth from codec support

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Where can precision disappear, and what can a recorded file prove about the camera that produced it?

### Synthetic Bayer control

The [guest](../../monitor/phase6_bayer.c) reads packed RGGB, low bits first, with 16 extra bytes per row. An exhaustive neutral ramp compared scaling directly to ten bits with first reducing to eight bits and expanding again.

| Input | Direct output levels | Via eight bits | Input codes with a different result |
|---|---:|---:|---:|
| 12-bit | 1,024 | 256 | 3,072 of 4,096 |
| 14-bit | 1,024 | 256 | 12,288 of 16,384 |

Reproduce those counts with `python3 -B scripts/test_video.py VideoChecks.test_neutral_ramps -v`. The public test covers the scaling arithmetic. It does not unpack a real sensor stream.

### File observations

| Source | Identifier | Encoded dimensions | Packets checked | Video rate in decimal MB/s |
|---|---|---|---:|---:|
| Z8 Ver.01.00 | NRAW | 4140 × 2330 | 588 | 216.91 |
| ZR Ver.01.01 | NR3D | 3996 × 2248 | 159 | 80.80 |

These measurements came from container and packet inspection. They establish neither decoded Bayer fidelity nor a recording capability on the Z50 II.

A separate host transcode used the same 120 UHD frames for both ProRes profiles. Standard averaged 75.55 MB/s and HQ averaged 113.14 MB/s. Luma PSNR was 56.41 dB and 60.47 dB respectively. The host resampled 4:2:0 to 4:2:2. Resampling cannot recover chroma detail absent from the source.

## Open task

Write a generated packed-row fixture with alternating zero and maximum samples, both bit depths and nonzero padding. Confirm that unpacking returns the exact samples and that changing only the padding leaves the image unchanged. Include a row whose samples cross a 32-bit boundary.
