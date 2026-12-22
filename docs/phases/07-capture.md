# Phase 07 · Keep the preview separate from the captured data

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Can the consumer copy a complete mosaic before releasing the source slot and still compute an independent preview?

## Design and observations

The [synthetic board](../../monitor/z50ii_lab.c) uses three slots, a Cortex-A53 under TCG and 512 MiB of virtual RAM. The [guest](../../monitor/phase7.c) copies the packed frame, releases its slot and averages the two greens on the copy for the preview. A fourth request waits when all slots are occupied.

The original experiment ran 456 frame passes, including repeats, in 22 processes. Input, outputs and logical frame order matched the reference. The producer could wait for capacity. This leaves open what happens when a sensor continues delivering frames during a stall.

| UHD packed input | Copy plus 4:2:2 without display | Copy plus 4:2:2 and 1080p False Color | Copy plus 640 × 360 False Color only |
|---|---:|---:|---:|
| 12-bit | 43.16 ms | 73.79 ms | 17.25 ms |
| 14-bit | 44.88 ms | 75.33 ms | 18.31 ms |

These are mean times on the test host. The last column omits 4:2:2 generation, so its difference from the middle column cannot be attributed to preview resolution alone.

## Reproduce the memory budget

```sh
python3 -B scripts/test_video.py VideoChecks.test_buffer_size -v
```

For a width of 3840, the row stride in bytes is `3840 × bits / 8 + 16`. Three 2160-row mosaics plus two 640 × 360 RGB24 surfaces require 38,810,880 bytes at 12 bits or 45,031,680 bytes at 14 bits. This budget excludes other allocations and gives no estimate of available camera RAM.

## Open task

Build a generated three-slot test. Fill the queue, try a fourth request, retire one frame and retry. Assert that the three live frame IDs remain distinct, the oldest frame keeps its original contents until release and a duplicate release is rejected. Compare the waiting policy with [Phase 08](08-timing.md).
