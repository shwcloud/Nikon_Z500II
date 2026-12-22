# Phase 09 · Preserve small highlights in a reduced preview

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Can a single bright cell anywhere in a 6 × 6 Bayer block trigger a warning in a 640 × 360 preview of a UHD image?

## Reference calculation

For each of nine RGGB cells, average the greens with odd sums rounded up. Scale R, G and B to 0–1023 with nearest-integer rounding. Compute `(218R + 732G + 74B + 512) >> 10` and keep the largest of the nine results. This can expand a tiny highlight to a whole preview pixel. It is a monitoring rule, not a sensor clipping measurement.

```sh
python3 -B scripts/test_video.py VideoChecks.test_peak -v
```

The [Python example](../../scripts/test_video.py) moves a white cell through all nine positions at both bit depths. It also checks pure red, green and blue codes of 218, 731 and 74. This checks the arithmetic separately from guest execution.

## Timing observations

The lab compared the [original guest](../../monitor/phase9.c) with a [destination shifted by 64 KiB](../../monitor/phase9_shift.c) in virtual memory. Each row combines three 60-frame runs. Each run repeated six synthetic UHD mosaics ten times over 2.002 seconds.

| Bits | Destination | Delivered of 180 | Late | Worst latency in ms |
|---|---|---:|---:|---:|
| 12 | Original | 177 | 45 | 132.18 |
| 12 | Shifted | 180 | 0 | 28.15 |
| 14 | Original | 176 | 53 | 150.35 |
| 14 | Shifted | 180 | 0 | 33.07 |

All 82,944,000 preview maxima across the two shifted runs of 180 frames each matched the reference. The slowest shifted 14-bit delivery left about 0.30 ms before the deadline. The reason for the timing difference remains open. These results are specific to the virtual setup.

## Open task

Extend the public test with unequal green samples. Find an odd sum where rounding down would change the final code, calculate the expected result independently and test both green orders. Include invalid samples below zero and above the maximum. A useful regression fails if the average silently changes to truncation.
