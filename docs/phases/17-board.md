# Phase 17 · Which board description distinguishes the Z50 II?

[All reports](../PHASES.md) · [Phase 16 memory ranges](16-native.md) · [Contribution guide](../../CONTRIBUTING.md)

**pt1 is the leading source candidate.** It is the only one of three board descriptions with an active configuration difference between the Z50 II and all three control releases. A build can include unused variants and a loader can change a tree. We still lack a record of the production selection and a bootable original system. No camera access, QEMU run or vendor code execution took place.

## Reproduce the comparison

Download Nikon's GPL archives for [Z50 II 1.11](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.11.html), [Z6 III 1.00](https://imaging.nikon.com/imaging/oss/en/download/Z6_3_v1.00.html), [Z6 III 2.00](https://imaging.nikon.com/imaging/oss/en/download/Z6_3_v2.00.html) and [Z5 II 1.00](https://imaging.nikon.com/imaging/oss/en/download/Z5_2_v1.00.html). Keep them outside the repository. The three Z50 II GPL releases checked in Phase 16 are byte-identical and count as one observation.

Use Python 3.10+ from the repository root. The [inventory reader](../../scripts/phase17.py) verifies both the download and the nested Linux archive against pinned SHA-256 values. It compares regular files by path and content, ignoring archive order, dates, modes and links. The [tree comparison](../../scripts/phase17_dts.py) uses clang and dtc on PATH. It preprocesses the three trees per archive, compiles each into a temporary device tree blob, then compares sorted text decoded from those blobs. It reads only the selected trees and headers into a temporary folder under extracted. Neither script downloads anything.

```sh
set -- ~/Downloads/Z50_2_v1.11-GPL_sources.tar.xz \
       ~/Downloads/Z6_3_v1.00-GPL_sources.tar.xz \
       ~/Downloads/Z6_3_v2.00-GPL_sources.tar.xz \
       ~/Downloads/Z5_2_v1.00-GPL_sources.tar.xz
python3 -B scripts/phase17.py "$@"
python3 -B scripts/phase17_dts.py "$@"
```

The Z50 II package must come first. One control is sufficient for a partial reproduction. Results below used Python 3.12.9, Apple clang 21.0.0 and dtc 1.8.1. Compiled bytes may vary with tooling. Compare property names and within-run equality before comparing blob hashes across tool versions.

## Model comparison

Each Linux archive contains the same 61,674 regular file paths. The supplied kernel configuration, base tree, pt0 tree and IPCU driver are identical in all four archives.

| Control vs Z50 II | Identical files | Different files | Active device tree changes |
|---|---:|---:|---|
| Z6 III 1.00 | 61,670 | 4 | pt1 only, two SPI properties |
| Z6 III 2.00 | 61,669 | 5 | pt1 only, same two properties |
| Z5 II 1.00 | 61,669 | 5 | pt1 only, same two properties |

Three differences per comparison are generated build command records. We exclude their contents from the report. The fifth file in the last two comparisons is the generic SD host driver. The source difference also occurs between versions of the Z6 III, so it cannot distinguish the Z50 II on its own.

The two properties are **cs_pdr_addr** and **cs_pdr_bit** in `arch/arm64/boot/dts/nikon-xxx_pt1.dts` at lines 159–160. The Nikon SPI driver reads them at `drivers/spi/spi-nikon.c` lines 594–595. All three control pt1 files share one digest. The Z50 II pt1 digest differs. This survives device tree compilation and rules out comments as the explanation. We found no differences in the RAM ranges of like-named trees across models.

| Source file | SHA-256 |
|---|---|
| Z50 II pt1 | `69cc9f34b9cc2ae2fff3f53b3188e0adcc5b1a6ae28276088ee439bf7abe5fd8` |
| All three controls, pt1 | `45c4db8f48379e83a3c5f1e0211e29823024a242f3bc289eeb96961fbe552fda` |

The 212 MiB Linux region and separate 16,773,120-byte shared reservation in pt1 remain conditional. No production memory size or video buffer location follows from the SPI difference.

## What an original boot would need

These observations come from the supplied source configuration. Line references are relative to the Z50 II Linux source root.

1. **Device tree and arguments.** `arch/arm64/kernel/head.S` lines 136–143 preserves the four entry arguments. `arch/arm64/kernel/setup.c` lines 180–218 scans the tree and can replace its command line with a nonempty string supplied via x1. The kernel parses early parameters afterward at lines 283–285.
2. **Initial RAM disk.** `drivers/of/fdt.c` lines 943–961 reads the two chosen-node initrd bounds. `arch/arm64/mm/init.c` lines 65–80 also accepts the location and size from the early command line. The three source trees contain neither the bounds nor that argument. The presence of rdinit and keepinitrd does not identify an archive. Search of the Linux package found zero regular files with the image or compiled tree names listed in the inventory reader. A renamed file would fall outside this test.
3. **Interrupt state.** In `drivers/irqchip/irq-gic-v3.c` lines 402–438 and 1105–1106, the Nikon branch leaves global distributor initialization empty while retaining per-CPU initialization. In `drivers/irqchip/irq-gic-common.c` lines 70–84, a mismatched shared peripheral interrupt configuration returns an error. This suggests an earlier stage or another component prepares at least some shared state. The source cannot identify that component or its runtime values.

## Communication and video

- The pt1 board declares an IPCU device. Its driver in `drivers/soc/nikon/ipcu.c` defines eight channels, eight mailboxes and nine 32-bit data words per message (lines 33–35, 94, 126–129, 201–204 and 250–256). The driver queues messages. **36 bytes is a per-message limit**, with no measurement of throughput or queue depth. A full UHD frame cannot be the payload of a single message. Commands and buffer references are plausible, with no identified message schema.
- The interrupt path is separate. `arch/arm64/kernel/smp.c` lines 809–850 and 953–958 provides a callback and dispatch for software-generated notifications. The GIC driver at lines 715–729 explicitly accommodates processors outside the Linux CPU set. The source search found both handler registration and call symbol names only in smp.c. This leaves the actual client, peer OS and runtime use unknown.
- No message has been linked to Bayer processing, encoder input, a display plane or a menu action. The published sources establish interfaces and constraints. They do not establish a sensor-to-screen path.

## Open task

Find a public Z50 II build selection record or a published startup trace tied to a firmware version. Check whether the shared reservation size and IPCU device agree with pt1. A different production selection would overturn the current ranking. For boot research, distinguish early command-line evidence from device tree evidence and identify which component prepares shared interrupts. Report a public source link, revision, observations and counterevidence. Keep firmware, private logs, identifiers and vendor source files out of contributions.
