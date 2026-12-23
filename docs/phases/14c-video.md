# Phase 14C · Which recording modes can we substantiate?

[All reports](../PHASES.md) · [Desktop profile audit](14b-profiles.md) · [Contribution guide](../../CONTRIBUTING.md)

**The strongest supported path to ProRes 422 HQ is external recording.** Nikon documents a 10-bit 4:2:2 HDMI signal on the Z50 II. Its [internal video menu](https://onlinemanual.nikonimglib.com/z50II/en/19-01.html) lists three choices, H.265 at 10 or 8 bits in MOV and H.264 at 8 bits in MP4. The 10-bit option supports SDR, HLG and N-Log. The internal files use 4:2:0. The desktop RAW field names do not demonstrate internal RAW recording.

## What changed between the two local profiles?

We compared distinct names in two tables from NX Tether 2.6.1.3000. The labels below describe static sections in the application. Differences are set comparisons, without an assumption about which section a camera selects.

| Table | Shared by 1.0 and 2.0 | Only in 2.0 | Only in 1.0 |
|---|---:|---:|---:|
| Declarations | 148 | 82 | 1 |
| Range records | 72 | 51 | 0 |

The 2.0 declaration set adds fields for live view size, zoom, movie Picture Control and a 12-bit N-RAW tone control. The 1.0-only declaration is VideoSelfTimer. The 2.0 range table adds the H.265 and ProRes RAW HQ tone fields. In 2.0 the N-RAW declaration has no matching range record. The ProRes RAW HQ range record has no matching declaration. Only one other declaration refers to the N-RAW field, compared with five for H.265.

Nikon lists the Z50 II in its [NX Tether compatibility table](https://nikonimglib.com/nx_tether/onlinehelp/en/05_tether_profile_camera_compatibility_versions_27.html) with application version 2.2.0 or later and Tether Profile version 7 or later. The [2.6.1 release notes](https://downloadcenter.nikonimglib.com/en/download/sw/278.html) identify live view support for the Z50 II. These sources do not map the internal labels 1.0 and 2.0 to the public Tether Profile numbers or to camera firmware. Nikon's [C1.10 and C1.11 notes](https://downloadcenter.nikonimglib.com/en/download/fw/605.html) announce no new RAW or ProRes recording mode.

## Can the application list predict the camera menu?

The [comparison script](../../scripts/phase14c_compare.py) pairs 17 application sections by model and label. This table uses label 2.0 for all six cameras. Each camera link leads to Nikon's video file type table. The menu count includes separate bit-depth choices. It excludes tone variants, proxy files and frame rates. The script stores these manual counts as a fixed research observation, with no network requests.

| Nikon menu | Distinct desktop values | Same ordered list as Z50 II | Menu choices | Additional formats beyond the three Z50 II choices |
|---|---:|---|---:|---|
| [Z50 II](https://onlinemanual.nikonimglib.com/z50II/en/19-01.html) | 6 | Reference | 3 | None |
| [Z5 II](https://onlinemanual.nikonimglib.com/z5II/en/video_file_types_44.html) | 6 | Yes | 4 | N-RAW |
| [Z6 III](https://onlinemanual.nikonimglib.com/z6III/en/video_file_types_42.html) | 6 | Yes | 6 | N-RAW, ProRes RAW HQ, ProRes 422 HQ |
| [Z8](https://onlinemanual.nikonimglib.com/z8/en/video_file_types_40.html) | 6 | Yes | 6 | N-RAW, ProRes RAW HQ, ProRes 422 HQ |
| [Zf](https://onlinemanual.nikonimglib.com/zf/en/video_file_types_39.html) | 3 | No | 3 | None |
| [ZR](https://onlinemanual.nikonimglib.com/zr/en/19-01.html) | 7 | No | 7 | N-RAW, R3D NE, ProRes RAW HQ, ProRes 422 HQ |

The same ordered list corresponds to menus of three, four and six choices. The Z5 II provides a second counterexample. Its desktop profile has a ProRes RAW HQ range entry even though the camera menu omits that format. These observations rule out treating desktop lists as a direct inventory of recording modes. The reason for the extra entries remains open.

## External video and monitoring

- [Nikon's HDMI table](https://onlinemanual.nikonimglib.com/z50II/en/23-03.html) describes 10-bit 4:2:2 output to a compatible recorder with H.265 10-bit selected. The selected tone mode applies to HDMI. For a future UHD test, 2160/30p is the first automatic output choice at the 4K 30p setting. Do not infer 2160/60p output from the 4K 60p camera setting.
- [Atomos lists the Z50 II](https://www.atomos.com/compatible-cameras/z50-ii/) with N-Log and 10-bit 4:2:2 video output and explicitly marks ProRes RAW recording unavailable. Its [Ninja specifications](https://www.atomos.com/tech-specs/ninja/) include ProRes HQ and False Color. These are recorder functions. We have not tested a physical pairing.
- The [Phase 05 transform](05-color.md) can test Log3G10 processing on the host after linearization. It does not create a sensor RAW stream or a native camera menu. The [Phase 12 simulator](12-interface.md) remains separate from live capture.

## Reproduce a host-side check

The [six unit tests](../../scripts/test_phase14c.py) use generated examples. The optional [video experiment](../../scripts/phase14c_prores.py) requires FFmpeg with prores_ks and ffprobe. It creates temporary files, accepts no input footage and requires no camera.

```sh
python3 -B scripts/test_phase14c.py -v
python3 -B scripts/phase14c_prores.py
```

The script generates two eight-frame UHD sequences at 30000/1001 fps. Both use a luma ramp and planar 10-bit 4:2:2. The direct input alternates chroma values 416 and 608 on neighboring rows, reverses the pattern for the other chroma plane and flips the pattern each frame. The control averages each row pair before encoding. This is one deliberately destructive filter, not a model of Nikon's processing.

FFmpeg 9.0.2 produced ProRes 422 HQ in both cases. After decoding, the test measures the odd-row mean minus the even-row mean in a centered 64 × 32 crop, correcting for each plane's expected sign. The tolerance is eight code values.

| Input | Expected difference | Observed min–max over 16 plane/frame samples |
|---|---:|---:|
| Direct | 192 | 192–192 |
| Averaged first | 0 | 0–0 |

This verifies one pattern through a software encoder. A 4:2:2 file label alone cannot establish how much chroma detail reached the encoder. The test measures neither HDMI capture, sustained throughput, sensor fidelity nor losslessness.

To keep both generated clips, add `--keep` followed by an unused directory name. To reproduce the separate desktop comparison, use the [local resource requirements](14b-profiles.md) and run `python3 -B scripts/phase14c_compare.py "$NX_TETHER_RESOURCES"`. No manufacturer configuration files are distributed.

## Open task

Extend the generated video test with two-row and four-row chroma stripes. Define the expected signed difference for each stripe width before running the encoder. Show that the two-row control suppresses alternating single lines while preserving aligned wider stripes. Report encoder version, pixel format, crop and maximum error. Keep the test independent of camera hardware.
