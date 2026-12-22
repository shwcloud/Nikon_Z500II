# Phase 08 · What happens when the sensor cannot wait?

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Can the preview keep up when the producer offers a frame every 1001/30000 seconds, even while the consumer is busy?

## Experiment

The [timed virtual board](../../monitor/z50ii_timed.c) has three slots. When all are occupied, it drops the incoming frame. This differs from the waiting producer in [Phase 07](07-capture.md). We compared [guest processing](../../monitor/phase8.c) with a [faster path](../../monitor/phase8_fast.c) that consumes a precomputed 10-bit luma plane (Y10).

Each run offered 18 synthetic frames. We counted missed highlight warnings at code 1003 on delivered frames only.

| Input and reduction | Delivered | Median ms | Late deliveries | Missed warnings |
|---|---:|---:|---:|---:|
| 12-bit center | 18 | 11.19 | 7 | 19,332 |
| 12-bit block maximum | 15 | 33.33 | 15 | 0 |
| Y10 peaks prepared from 12-bit | 18 | 11.86 | 0 | 0 |
| 14-bit center | 17 | 11.92 | 8 | 18,258 |
| 14-bit block maximum | 14 | 35.42 | 14 | 0 |
| Y10 peaks prepared from 14-bit | 18 | 12.16 | 0 | 0 |

The 14-bit maximum missed no warnings on the 14 frames it processed. Four whole frames went unobserved. Precomputing peaks moves work upstream and assumes a plane whose availability on the camera is unknown.

In a separate Log3G10 experiment with the display enabled, binary lookup delivered 51 and 54 of 60 frames on two clips. Indexed lookup delivered all 60 on both clips, with or without the display. When comparing complete sequences, the two methods produced identical RGB10 and display data. One display-off run had two late frames. Host timing and these limited inputs cannot predict camera performance.

## Open task

Write a deterministic Python test for the queue without sleeping or running QEMU. Use 30,000 ticks per second. Offer IDs 0 through 4 at ticks 0, 1001, 2002, 3003 and 4004. Release the oldest frame at tick 3500.

Expect accepted IDs `[0, 1, 2, 4]`, dropped ID `[3]` and pending IDs `[1, 2, 4]`. Report drops separately from late deliveries. Add a second case that states which event wins when release and arrival share a tick.
