# Phase 02 · Compare update layouts

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

How much can we infer from the positions of matching and changing bytes? We compared the two verified Z50 II updates at equal file offsets, then compared runs aligned to the start of each candidate region. Later checks refined the proposed boundaries.

## Observations

These are decimal, zero-based **file offsets** in C1.10 and C1.11. The end is exclusive. Region names are working labels. No row identifies a physical address or a confirmed function.

| Candidate | Start | End | Bytes | Different positions |
|---|---:|---:|---:|---:|
| EX | 784 | 525,074 | 524,290 | 0 |
| TP | 525,074 | 570,108 | 45,034 | 0 |
| EG | 570,108 | 80,448,627 | 79,878,519 | 82 |
| LI | 80,448,627 | 107,828,341 | 27,379,714 | 4 |

The proposed regions cover 107,827,557 bytes. Adding the 784-byte prefix and 16-byte suffix gives 107,828,357 bytes. The 86 differences in the table cover only these four ranges.

A separate comparison counted matching runs of at least 64 bytes inside candidate EG. Z50 II C1.11 and Z5 II C1.20 shared 10,283,342 bytes in such runs at equal file offsets. Aligning to the candidate region starts reduced the count to zero. Alignment is a major confounder when comparing models.

## Reproduce the accounting

Run this Python snippet from any directory. It checks the published numbers without reading an update.

```python
edges = [784, 525074, 570108, 80448627, 107828341]
lengths = [end - start for start, end in zip(edges, edges[1:])]
assert lengths == [524290, 45034, 79878519, 27379714]
assert sum(lengths) + edges[0] + 16 == 107828357
```

## Open task

Create a synthetic interval test that rejects a gap, overlap, reversed range and an end past the file length, including cases where two errors cancel in the total. Report which invariant catches each error. Do not infer memory layout or hardware compatibility from this table.
