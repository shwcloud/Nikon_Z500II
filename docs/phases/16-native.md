# Phase 16 · Z50 II Linux startup, memory and display evidence

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md) · [Source reader](../../scripts/phase16.py)

**The original Z50 II firmware has not booted in QEMU.** Nikon publishes three ARM64 board descriptions in the Z50 II source releases. Each identifies itself as `Nikon XXX`. We have no evidence selecting one for a production camera. We paused simulator work and examined the published source, two original update packages, three original recordings and the camera manual. No camera was connected.

## Repeat the source analysis

1. Obtain the GPL sources from Nikon for [Z50 II 1.00](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.00.html), [Z50 II 1.10](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.10.html) or [Z50 II 1.11](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.11.html). Keep the archive outside the repository. No camera update file is needed.
2. From the repository root, use Python 3.10+ with clang, dtc and fdtget on PATH. The reader checks both digests, scans the Linux archive, preprocesses three device trees and reads their compiled properties. Temporary files live under the ignored extracted directory. It runs no vendor scripts and starts no emulator.

```sh
python3 -B scripts/phase16.py ~/Downloads/Z50_2_v1.11-GPL_sources.tar.xz
```

3. Repeat with either of the other releases. All three downloads were byte-identical at 123,830,816 bytes. The two **firmware updates** checked separately (1.10 and 1.11) have different digests. Only the GPL archives match. Tested with Python 3.12.9, Apple clang 21.0.0 and dtc 1.8.1.

| Object | SHA-256 |
|---|---|
| Each GPL download | `6f35e2f21389c1d509d3a2347618c84da44fa742e8628afce125b41d40181b6e` |
| Nested linux-src-4.14.tar.xz | `5bbe2c14c079fe907f9fa0872c058e4f8184ed68d53a9f211fea0884c363d4b9` |

## 1. Boot boundary

Paths below are relative to the kernel source root. The Makefile identifies Linux 4.14.313-ts-aarch64. The supplied `.config` enables ARM64, ARCH_NIKON_XXX, GICv3 and initrd support. It gives an empty INITRAMFS_SOURCE. All three trees expose one Cortex-A53 node with hardware identifier 3, an ARMv8 timer and GICv3. This describes the Linux view. Total CPU count, initial processor state and reset vector remain unknown.

- Compare `Documentation/arm64/booting.txt` lines 151–154 with `arch/arm64/kernel/setup.c` lines 203–218 and 346–352. The standard handoff passes the device tree through x0. Nikon's conditional path accepts an optional command line via x1. A nonempty string can replace the default arguments. Zero remains valid. This is a Linux entry convention, separate from chip reset.
- All three trees refer to an initrd and /sbin/init. None supplies initrd bounds in the chosen node. The Linux archive contains no regular file named Image or vmlinux and no compiled .dtb. The DTBs made by the reader describe the source candidates only. Building a replacement kernel would leave the original startup sequence unverified.
- The three trees carry the same console argument. The base tree enables the Nikon serial console property. Both pt variants disable it. The driver checks the property in `drivers/tty/serial/nkj_uart.c` at line 760. A silent console alone cannot determine whether Linux started.

## 2. Candidate memory map

Look under `arch/arm64/boot/dts/nikon-xxx*.dts`. The reader combines two 32-bit address cells and two size cells per memory range. Ends are exclusive. These are candidate Linux ranges only. The shared areas are separate reserved regions marked no-map.

| Variant | Linux RAM [start, end) | MiB | share_mem [start, end) |
|---|---|---:|---|
| base | [0x807800000, 0x80F000000) | 120 | [0x80F002000, 0x80F7FF000) |
| pt0 | [0xA07800000, 0xA0F000000) | 120 | [0xA0F002000, 0xA0F7FF000) |
| pt1 | [0xA07800000, 0xA14C00000) | 212 | [0xA14C00000, 0xA15BFF000) |

Base and pt0 have an additional 8 KiB OS_COM reservation between RAM and share_mem. Only pt1 declares a Nikon IPCU node matched by `drivers/soc/nikon/ipcu.c` line 410. All three include a UIO peripheral window. Neither label identifies a video payload. The [earlier reference experiments](13-boot.md) used a Linux base compatible with both pt variants and a shared address inside pt1. Those addresses came from other models and cannot select a Z50 II variant.

**Selection check.** Among 61,674 regular Linux files, none contained any of the eight case-insensitive strings listed in NEEDLES in the reader. The filenames themselves contain variant suffixes. This check examines file contents. A separate lab check covered 10,810 files in the eleven other source archives with the same eight strings and found no matches. The kernel DTS Makefile lists no explicit Nikon selection. An external build rule or runtime selection is still possible.

**Update check.** We searched both original updates for eleven exact ASCII strings and eight distinct big-endian address/size pairs from the table and OS_COM. The strings were `Nikon XXX`, `nikon,xxx`, both pt filename stems, `nikon,nkj-uart`, `nikon,xxx-ipcu`, `nikon,uio`, `share_mem`, the kernel release string, `rdinit=/sbin/init` and `socionext,sc2007-xhci`. No exact matches appeared. This observation applies only to the packaged bytes.

## 3. Sensor processing

Nikon's [frame size and rate table](https://onlinemanual.nikonimglib.com/z50II/en/19-02.html) documents a roughly 1.5× crop relative to normal DX video at UHD 50p and 60p. This gives a mode distinction to look for in a sensor configuration table. It does not establish where cropping occurs. The supplied kernel configuration disables MEDIA_SUPPORT, DRM and FB. The published trees identify no Bayer readout, demosaic stage or ISP output. A separate processor or proprietary software remains a hypothesis.

## 4. Video buffers

The initial HEVC sequence parameter sets from three private Z50 II 1.10 recordings agreed. FFmpeg trace_headers reported 3840 × 2160, chroma_format_idc 1, both bit-depth increments 2, one temporal layer, sps_max_dec_pic_buffering_minus1[0] 1 and sps_max_num_reorder_pics[0] 0. These describe 10-bit 4:2:0 and a maximum required decoded picture buffer of two pictures with zero reordering per [ITU-T H.265](https://www.itu.int/rec/dologin_pub.asp?id=T-REC-H.265-202407-S%21%21PDF-E&lang=e&type=items#page=95). The encoder's physical queue depth remains unknown.

| One uncompressed, tightly packed UHD frame | Minimum bytes | Fits within a single share_mem region |
|---|---:|---|
| 10-bit 4:2:0 at 15 bits/pixel | 15,552,000 | Only pt1 by size |
| 10-bit 4:2:2 at 20 bits/pixel | 20,736,000 | None |

Even the largest candidate region is 3,962,880 bytes short for a full uncompressed 4:2:2 frame. Padding would increase the requirement. This excludes one proposed layout. Other memory, tiles, compressed surfaces, pointers and lower-resolution previews remain possible. No video buffer address, pitch or producer has been identified.

## 5. LCD and EVF composition

Nikon documents [g11 View assist](https://onlinemanual.nikonimglib.com/z50II/en/09-05-90.html) as a contrast change for N-Log viewing that leaves recorded colors unchanged. [g17](https://onlinemanual.nikonimglib.com/z50II/en/09-05-96.html) offers four monitor display configurations. [g18](https://onlinemanual.nikonimglib.com/z50II/en/09-05-97.html) offers three viewfinder configurations and omits touch controls. These are display choices, with no evidence for a corresponding number of hardware planes or compositors.

## 6. Native menu relationships

- [g12](https://onlinemanual.nikonimglib.com/z50II/en/09-05-91.html) defines zebra tones and patterns. In manual focus, active focus peaking takes priority over zebra.
- [g13](https://onlinemanual.nikonimglib.com/z50II/en/09-05-92.html) restricts the tones a control assigned to pattern tone range can cycle through.
- [g15](https://onlinemanual.nikonimglib.com/z50II/en/09-05-94.html) chooses histogram or waveform. The brightness indicator is selected separately through the display settings above.

These dependencies can help validate a future menu table. No native menu IDs, handlers, overlay code or settings storage have been located.

## Open task

Find a publicly attributable Z50 II build rule, shipping device tree identification or published boot record tied to a firmware version. Report the source URL, revision and at least two independent distinguishing properties, such as the exact reserved ranges and IPCU presence. Explain how you ruled out the other trees or whether the device uses a fourth one. Do not infer the answer from the Z6 III or Zf. Share findings and source references only. Keep private recordings, firmware, raw logs and identifiers out of issues.
