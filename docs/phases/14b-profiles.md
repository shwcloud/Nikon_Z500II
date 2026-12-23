# Phase 14B · What desktop camera profiles tell us about the Z50 II

[All reports](../PHASES.md) · [Startup experiment](14-startup.md) · [Contribution guide](../../CONTRIBUTING.md)

**The desktop profiles confirm the model label. They leave the boot process and internal RAW recording unresolved.** The two tables we checked disagree on which RAW tone controls appear for this model.

## Which camera and version?

The local Nikon Transfer 2 build 2.22.0.3000 maps `Z50_2` to Z50II in its camera name table. That key also appears in the [three recording observations](10-mov.md) and the local NX Tether build 2.6.1.3000. We found two profile labels, 1.0 and 2.0, in the latter application. We have no evidence mapping either label to camera firmware C1.10 or C1.11.

## Compare two tables independently

For each model and profile label we counted distinct field names in the application's declaration table (D) and range table (R). The four format columns concern **tone controls**. D+R means the name occurs in both tables. A dash means neither table lists that name for the selected profile.

| Profile | Names D/R | H.265 | N-RAW 12-bit | ProRes | ProRes RAW HQ | Distinct file type values |
|---|---:|---|---|---|---|---:|
| Z50 II 1.0 | 149/72 | D | — | — | — | Unlisted |
| Z50 II 2.0 | 230/123 | D+R | D | — | R | 6 |
| Z5 II 2.0 | 239/123 | D+R | D+R | — | R | 6 |
| Z6 III 2.0 | 241/123 | D+R | D+R | D+R | D+R | 6 |
| Z8 2.0 | 231/121 | D+R | D+R | D+R | D+R | 6 |
| Zf 2.0 | 227/122 | D+R | — | — | — | 3 |
| ZR 2.0 | 249/128 | D+R | D+R | D+R | D+R | 7 |

For Z50 II 2.0, five other declarations refer to the H.265 tone field. Only the movie sensitivity declaration refers to the N-RAW tone field. The ProRes RAW HQ field occurs only in the range table. The ordered file type list is identical across the 2.0 entries for Z50 II, Z5 II, Z6 III and Z8, despite their differing tone controls.

Shared application defaults could explain some of these patterns. This remains a hypothesis. A listed value cannot establish a working encoder, menu option or sensor data path. Omissions cannot rule out camera features either.

## Did we find a boot reference?

The only startup-related name match in each target profile referred to an image operation containing the word DRAM. It supplied no address or memory size. We also reviewed the local histories of the Z6 III and Zf emulation projects, covering 10 and 4 commits respectively. The search covered 156 and 200 distinct text file versions within those projects, including previously inspected material. The only candidate numeric model match was a line number in a historical diff. We still need model-specific evidence for the image, reset state and memory map described in [Phase 14](14-startup.md).

## Reproduce the comparison

Run the [seven synthetic tests](../../scripts/test_phase14b.py) with Python 3.10 or later. They check table membership, indirect references, duplicate and incomplete records, model isolation, version boundaries and value order.

```sh
python3 -B scripts/test_phase14b.py -v
```

If you already have a matching installation, the optional [table reader](../../scripts/phase14b_profiles.py) accepts a local directory containing both MaidLayer.config and RangeValue.config. It reads the text without launching the application or communicating with a camera. The example below assumes that you have set the directory variable.

```sh
python3 -B scripts/phase14b_profiles.py "$NX_TETHER_RESOURCES"
```

Results are specific to the desktop build and table layout. A missing comparison profile or parse failure should be reported separately from an absent field. Keep application resources, full configuration rows, paths and device identifiers private.

[Phase 14C](14c-video.md) compares the application lists with six camera manuals and tests an external software encoder.

## Open task

Independently repeat the comparison on a different desktop release. Report the application build, internal profile label and the four D/R pairs. Check whether the N-RAW and ProRes RAW HQ fields still appear in opposite tables. If a public reference links a profile label to a camera revision, cite the exact section and identify which model it covers. Keep firmware and camera recordings out of the report.
