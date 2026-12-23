# Phase 18 · Linux startup files, interrupt requirements and image processing

[All reports](../PHASES.md) · [Board comparison](17-board.md) · [Offline reader](../../scripts/phase18.py)

**The pt1 tree satisfies the published IPCU driver's interrupt count.** This is a consistency check within Nikon's sources. Production board selection, the original startup image, the IPCU peer and the locations of the video buffers are still unknown. We ran no firmware, emulator or simulator and made no camera connection.

## Reproduce the source checks

Use the Nikon GPL downloads linked in [Phase 17](17-board.md#reproduce-the-comparison). Keep them outside the repository. From the project root with Python 3.10+, clang, dtc and fdtget available, run the following command. The three controls are optional.

```sh
python3 -B scripts/phase18.py \
  ~/Downloads/Z50_2_v1.11-GPL_sources.tar.xz \
  ~/Downloads/Z6_3_v1.00-GPL_sources.tar.xz \
  ~/Downloads/Z6_3_v2.00-GPL_sources.tar.xz \
  ~/Downloads/Z5_2_v1.00-GPL_sources.tar.xz
```

The reader recognizes the release digests pinned in Phase 17. It scans regular files in the twelve Z50 II source archives, reads the Linux and BusyBox settings and compiles only device trees. For controls it compares BusyBox sources and settings. Tests used Python 3.12.9, Apple clang 21.0.0 and dtc 1.8.1.

## 1. What the first Linux process would require

All three trees specify `rdinit=/sbin/init`. The kernel supports an external initial archive but its configuration leaves INITRAMFS_SOURCE empty and disables BLK_DEV_RAM. The following source paths explain why the distinction matters.

| Location in the supplied source | What it establishes |
|---|---|
| Linux `usr/Makefile` lines 31–32 | An empty built-in source setting selects the default input. |
| Linux `init/initramfs.c` lines 253–263 and 612–654 | The selected branch unpacks an external archive into the initial filesystem. It expects newc CPIO headers. The legacy block RAM disk fallback is excluded. |
| Linux `.config` lines 162–169 and 834 | The enabled compressed input options are gzip and bzip2. An uncompressed newc archive is also possible. Actual packaging is unknown. |
| Linux `init/main.c` lines 343–353, 1017–1041 and 1094–1100 | The kernel checks for the early init path, can prepare a different root if it is absent and later tries to start userspace. |
| BusyBox `init/init.c` lines 122–123, 155–156 and 670–681 | The init applet is intended for sbin. With inittab enabled it reads the service table. Its default startup action uses rcS when the table cannot be opened. |

BusyBox 1.34.1 enables init, inittab and symbolic applet links. The static build option is off. BusyBox is a plausible provider of the requested program. No installed link, runtime library set, production service table or actual process was observed. The kernel accepts initial archive information from either the runtime device tree or early command line, as documented in [Phase 17](17-board.md#what-an-original-boot-would-need).

Of 72,484 regular files, four basenames matched the reader's exact list of startup names. Three were examples and one was a BusyBox test fixture. None establishes the production filesystem. BusyBox init source hashes matched across all four releases. Of 650 explicit configuration assignments, only the installation prefix differed for the two Z6 III controls. The Z5 II assignments matched the Z50 II. Local path values are deliberately omitted.

## 2. Interrupts and the IPCU peer

The reader checks enabled direct children of each compiled root with an interrupts property. It verifies their parent and three-cell format before counting. SPI in this table means a shared peripheral interrupt in the ARM interrupt controller. The serial peripheral bus examined in Phase 17 is a different use of the acronym.

| Tree | Unique shared interrupts | Level-high shared entries | Private peripheral entries | IPCU entries |
|---|---:|---:|---:|---:|
| base | 7 | 7 | 5 | 0 |
| pt0 | 7 | 7 | 5 | 0 |
| pt1 | 24 | 24 | 5 | 16 |

The IPCU driver in `drivers/soc/nikon/ipcu.c` lines 33, 83 and 372–378 requires twice the channel count at probe time. The 16 entries in pt1 match eight channels. This says nothing about how many interrupts are active. The extra 17 shared entries relative to pt0 comprise 16 for IPCU and one for the serial peripheral controller. In the Nikon path, `drivers/irqchip/irq-gic-common.c` lines 70–84 rejects mismatched shared interrupt trigger types. Runtime routing, enablement and the earlier initializer remain unknown.

The eleven non-kernel source archives contain none of the five IPCU and software interrupt strings checked by the reader. No client, message format, operating system on other cores or link to the display pipeline was established.

## 3. Independent checks

- The [EU declaration](https://imaging.nikon.com/imaging/support/pdf/DoC_N2318.pdf) associates N2318 with this product. The case-insensitive ASCII label did not occur in any of the 72,484 source files or either original 1.10 and 1.11 update in the lab. Exact string checks cannot exclude other representations.
- Nikon's [Z50 II 1.11 license notices](https://imaging.nikon.com/imaging/support/pdf/Z50_2_v1.11-OSS_licenses.pdf) list BusyBox and Linux on pages 17 and 109 and STM32CubeF4xx HAL and CMSIS on pages 128–129. The latter notices also appear in [Z6 III 2.00](https://imaging.nikon.com/imaging/support/pdf/Z6_3_v2.00-OSS_licenses.pdf) on pages 256 and 258. These notices establish software attribution only. They cannot identify a fitted controller, an IPCU endpoint or an imaging task.
- Nikon's [Z50 II release](https://www.nikon.com/company/news/2024/1107_imaging_01/) attributes 5.6K oversampling for DX UHD 30p, 25p and 24p to EXPEED 7. The three private recordings have 3840 × 2160 HEVC 10-bit 4:2:0 streams at 30000/1001 fps, consistent with [Nikon's 30p mode](https://onlinemanual.nikonimglib.com/z50II/en/19-02.html). Encoded dimensions and rates do not measure the sensor readout. Nikon [describes both software and dedicated circuitry](https://www.nikon.com/company/technology/technology_fields/software_and_systems/image_processing_engine/) as implementation options. The division of work in this camera remains unresolved.

## Open task

Look for a publicly attributable Z50 II production build manifest or startup record with a version and board identifier. Distinguish the installed init provider from generic BusyBox examples. Check whether the deployed board lists IPCU, which component prepares the interrupt controller and whether any named service links a message to an imaging function. Report public references, observations and contradictions only. Do not post private logs, firmware, recordings or proprietary service files.
