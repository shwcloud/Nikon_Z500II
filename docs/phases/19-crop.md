# Phase 19 · Nikon crop metadata and the recorded UHD picture

[All reports](../PHASES.md) · [Recording reader](../../scripts/phase19.py) · [Boot inventory](../../scripts/phase19_boot.py)

**Three original Z50 II C1.10 recordings carry the same nominal 5600 × 3144 crop.** All 1,371 decoded pictures are 3840 × 2160. We can distinguish the geometry described by Nikon metadata from the image carried by HEVC. The exact sensor readout, resampling algorithm and processor responsible remain unknown. No camera or emulator was used.

## Reading the evidence

We followed the path `moov/udta/NCDT/NCTG` in three existing, private QuickTime recordings. Each contains one tag 0x0200001B consisting of seven unsigned 16-bit values in big-endian order. A second parser independently verified the bytes.

| Field | Observed value | Interpretation |
|---|---|---|
| Crop mode | 9 | DX movie, nominal 16 by 9 mode |
| Reference dimensions | 5600 × 3728 | Coordinate system in the metadata |
| Crop dimensions | 5600 × 3144 | Full reference width and a centered vertical crop |
| Origin | x = 0, y = 292 | Leaves 292 rows at the bottom as well |
| Electronic VR, tag 0x1013 | 1 | Interpreted as enabled |
| Frame width, height and rate | 3840 × 2160 at 30000/1001 | Recorded UHD 30p mode |

Tag semantics follow the third-party [ExifTool Nikon module](https://github.com/exiftool/exiftool/blob/master/lib/Image/ExifTool/Nikon.pm). Look for the NCTG table, CropHiSpeed conversion and ElectronicVR. The numeric fields are direct observations. They do not establish the dimensions of a physical buffer or the effective stabilized field of view. The samples all carry the same VR value, so they cannot isolate its effect.

Nikon [documents 5.6K oversampling](https://www.nikon.com/company/news/2024/1107_imaging_01/) for DX UHD 30p, 25p and 24p. The observed width agrees with that description. The [published still-image sizes](https://onlinemanual.nikonimglib.com/z50II/en/15-08.html) are a different quantity. The reference rectangle should not be substituted for a still photo's output size.

**A small discrepancy matters.** The nominal crop has aspect ratio 700/393. Dividing by the UHD aspect of 16/9 gives 525/524, about 0.191% wider. The tag alone cannot justify a single uniform scaling ratio or distinguish active margins, stabilization, rounding or a later crop.

## What the video contains

The Nikon output dimensions, QuickTime track header and hvc1 visual sample entry agree. We found no clap or pasp child in the three sample entries and no tapt child in the corresponding tracks. See Apple's [pixel aspect ratio](https://developer.apple.com/documentation/quicktime-file-format/pixel_aspect_ratio) and [aperture documentation](https://developer.apple.com/library/archive/technotes/tn2162/_index.html).

FFmpeg trace_headers reported one sequence parameter set per file. Each signaled 3840 × 2160 with conformance_window_flag, default_display_window_flag and aspect_ratio_info_present_flag all zero. FFprobe decoded 279, 828 and 264 pictures respectively, all UHD 10-bit 4:2:0. There is no larger 5.6K picture hidden by those display windows in these video tracks. This narrows the investigation to processing before or during encoding. It cannot locate a dedicated scaler or recover Bayer data.

## A testable memory constraint

If a full uncompressed raster with one sample per nominal site existed, it would have 17,606,400 sites. Even at eight bits per site it would exceed the 16,773,120-byte [pt1 shared reservation](16-native.md#2-candidate-memory-map) by 833,280 bytes. With tightly packed ten-bit samples it would take 22,008,000 bytes. These calculations exclude a single complete uncompressed raster in that reservation under the stated assumptions. They do not exclude tiles, streaming, pointers, compression or a separate allocation. The production tree remains unconfirmed.

## Startup filesystem follow-up

We traced the empty INITRAMFS_SOURCE setting in Nikon's GPL Linux configuration through `usr/Makefile` lines 29–32 to `scripts/gen_initramfs_list.sh` lines 50–59. The default list supplies only two directories and the console node. The init entries there are commented out. It cannot by itself supply the /sbin/init requested in all three [source trees](18-init.md).

The extended inventory examined 72,484 regular files and 53 links across 12 source archives. The only exact startup path suffixes matched two BusyBox boot floppy examples. No link name or destination matched the startup basename pattern. No regular file matched the image filename patterns or started with a newc or CRC CPIO signature. The exact board selector strings used by the reader returned no hits. This search does not recursively inspect embedded data, packed updates or renamed images. A production root filesystem, startup service list and IPCU client remain unidentified. Original firmware has not booted in QEMU.

## Repeat offline

Keep existing recordings outside this repository. Do not upload them. For an original, unedited Z50 II hvc1 file, set CLIP to its local path. The quick check uses Python 3.10+ only. The full check also requires FFprobe and FFmpeg with trace_headers and decodes every picture. The third command independently checks [Nikon's Z50 II GPL release](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.11.html) using the Phase 16 digest.

```sh
python3 -B scripts/phase19.py "$CLIP"
python3 -B scripts/phase19.py --full "$CLIP"
python3 -B scripts/phase19_boot.py ~/Downloads/Z50_2_v1.11-GPL_sources.tar.xz
```

The recording reader supports the bounded, 32-bit atom layout seen here, with ftyp followed by moov, a single video track and one hvc1 description. An unsupported layout is inconclusive. It prints selected geometry and timing fields and suppresses raw FFmpeg output. The GPL check requires no clip. Tested on Python 3.12.9 and FFmpeg 9.0.2.

## Open task

Use existing recordings to compare DX UHD 30p files with electronic VR off and on, holding the lens, framing and capture settings fixed where possible. Compare UHD 50p or 60p separately. [Nikon fixes electronic VR off at those rates](https://onlinemanual.nikonimglib.com/z50II/en/09-04-22.html), and [the image area changes](https://onlinemanual.nikonimglib.com/z50II/en/19-02.html). A change of rate alone cannot isolate stabilization. Report only the mode, firmware revision, numeric crop tuple, VR tag and decoded geometry. No recordings, filenames, identifiers or raw logs. An independent published board or production filesystem record remains the priority for boot research.
