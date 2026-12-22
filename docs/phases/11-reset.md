# Phase 11 · Restart a virtual capture and check audio duration

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Can a fresh run and a second run after reset produce the same payload, and how far apart do the final audio and video timestamps fall?

## Lab observations

Resetting only the [virtual device](../../monitor/z50ii_av.c) left the CPU program counter at `0x40200294` in one test. Resetting the CPU as well returned execution to the synthetic reset vector at `0x40200000`. The tests covered a pending timer before output writes and a completed run followed by another in the same process. Both addresses belong to the Cortex-A53 virtual board with 512 MiB of RAM.

The host converted the images to 640 × 360 YUV 4:2:0, then used x265 in lossless mode to encode Main 10 HEVC. The comparison starts after the conversion to YUV. The [guest](../../monitor/phase11.c) assembled the packets and PCM in virtual memory. Decoding the resulting media reproduced the 108 reference frames and 172,968 stereo sample frames across both cases.

| Video frames | Last group | Stereo sample frames | Video duration minus audio | Payload bytes |
|---:|---:|---:|---:|---:|
| 52 | 7 | 83,280 | 66.67 µs | 2,014,373 |
| 56 | 11 | 89,688 | 33.33 µs | 8,649,720 |

The last groups use the [Phase 10 prediction](10-mov.md). These two short virtual examples establish neither long-run recording reliability nor a camera reset procedure.

## Reproduce the duration check

```sh
python3 -B scripts/test_video.py VideoChecks.test_av_duration -v
```

The [test](../../scripts/test_video.py) computes video duration as `frames × 1001 / 30000` seconds and audio duration as `samples / 48000` seconds using exact fractions. It needs no media and does not exercise reset.

## Open task

Extend the duration check to 1 through 4,096 video frames. Compare the sum of group lengths with an independent whole-stream calculation. Require a gap of at least zero and strictly less than eight stereo sample periods. Expect zero for each multiple of 15. Report the first failing length and both exact durations if the rule breaks.
