# Phase 10 · Reconstruct video and audio packet positions

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Can packet lengths and a short grouping rule predict the media payload layout in the three Z50 II recordings we examined?

## Observations

The three clips reported version 01.10, video at 30000/1001 frames per second and stereo 24-bit PCM at 48 kHz. The first video packet started eight bytes into the media payload, excluding the box header. A full group held 15 video packets followed by 24,024 stereo sample frames. Each stereo sample frame occupies six bytes.

| Video frames | Groups | Video frames in last group | Final stereo sample frames | Payload bytes |
|---:|---:|---:|---:|---:|
| 264 | 18 | 9 | 14,408 | 140,304,417 |
| 279 | 19 | 9 | 14,408 | 14,346,197 |
| 828 | 56 | 3 | 4,800 | 650,583,647 |

The [virtual device](../../monitor/z50ii_movie.c) and [guest](../../monitor/phase10.c) calculated positions in RAM using only packet lengths. The host checked all 1,371 video packet offsets against FFprobe and all 93 groups against the container tables. Audio and video bytes stayed on the host. The test did not encode HEVC or write to a card.

## Reproduce the hypothesis

For a group of n video frames, predict `8 × floor(1001 × n / 5)` stereo sample frames. This rounds the ideal duration down to a multiple of eight samples. Only short groups of three and nine were observed. Predictions for other short groups remain unconfirmed on the camera.

```sh
python3 -B scripts/test_video.py VideoChecks.test_pcm_tail VideoChecks.test_packet_layout -v
```

The [synthetic example](../../scripts/test_video.py) uses 15 ten-byte packets followed by packets of 7, 11 and 13 bytes. The first audio block begins at byte 158. The next video group starts at 144,302. The exclusive end is 173,133. These offsets are relative to the payload.

## Open task

Independently construct a byte array with distinct video and audio markers. Check the predicted boundaries against actual marker positions for 1, 14, 15, 16 and 30 packets of varying size. Assert that the eight leading bytes remain untouched and the exclusive end equals the array length. Label new short groups as predictions.
