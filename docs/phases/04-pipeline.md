# Phase 04 · Trace the display and recording paths

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Which parts of a proposed video pipeline have direct evidence, and which are still assumptions? We separated observations from Z50 II files, comparison code from other models and synthetic display experiments.

| Investigation | Observation | Remaining uncertainty |
|---|---|---|
| Readable components | Examined four candidate regions in each Z50 II revision. | No verified executable entry for the target. |
| Bayer before YUV | A Zf reference routine produced 32,256 checked bytes for generated 10- and 12-bit RGGB inputs. | No confirmed Z50 II sensor interface. |
| Continuous 4:2:2 | The source HEVC was 4:2:0. The continuous 4:2:2 example came from a host transcode. | The source cannot establish the existence of a native 10-bit 4:2:2 buffer. |
| Recording | One Z50 II file had 18 video/PCM groups after an eight-byte prefix in the media payload. | See [Phase 10](10-mov.md) for the expanded sample. |
| Display | A virtual Z6 III display combined an NV12 input with an independent overlay. | The Z50 II compositor and its input format remain unknown. |

## Failure and retest

The first sequential display run missed a publication after image 246. The shared output kept only the newest frame. We alternated two overlay areas, waited for read confirmation and held each image for at least three cycles. All 264 RGB outputs then matched their references in order before compression. The 212,898,048 input bytes remained intact in virtual RAM.

The longer hold deliberately slowed the test. This run establishes ordering under those conditions. It does not establish real-time display performance.

## Open task

Read [z63_scanout.c](../../monitor/z63_scanout.c). Build a small host-only producer and consumer model with a one-slot output and monotonically increasing frame IDs. Demonstrate a dropped ID with a slow consumer, then show an acknowledgment policy that preserves order. Include a timeout test for a stalled reader. The original sequence and its host controller are outside this distribution.
