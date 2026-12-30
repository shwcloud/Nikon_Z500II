# Phase 26 · Z50 II C1.03 in QEMU on Apple Silicon

[Research index](../PHASES.md) · [Build instructions](../Z502-MAC.md) · [Help reproduce this](#open-task) · [Current M2 test](26-m2-settings.md)

**The Mac build registers the WonderLantern Z50 II machine. Local startup stops at its first required firmware image.** We have not seen an original Nikon menu in our own run.

## Three separate results

| Environment | What happened | Evidence boundary |
| --- | --- | --- |
| Our pt1 Linux lab | A guest test application drew a menu and responded to keys. | The application and its display transport are lab code. |
| Our build of WonderLantern C1.03 | QMP selected the correct machine, reported the expected controls and confirmed the requested CPU configuration. Normal initialization stopped before guest execution. | The Mac test needs no firmware. It cannot verify the camera UI. |
| WonderLantern's M2-3g report | The authors report two passing rounds, each with three cold boots and seven menu pages, plus touch and viewfinder checks. | [Upstream results](https://github.com/WonderLantern/Z50II-QEMU/blob/c89f817327674e82630fdfe5bec6d3cd8200945f/docs/evidence/M2-3g-scanout-outputs-close.md). Independent reproduction remains open. |

## Who drew the lab menu?

The [pt1 display and SD model](../../monitor/z50ii_loopback.c) extends the [Phase 23 Linux board](23-boards.md). Its mailbox loops test messages back into the guest. The lab uses a 960 × 540 screen, an emulated SD host and a disposable FAT16 card. In one run the test application submitted 43 frames. An independent reader compared 518,400 pixels of the saved bitmap with the QEMU display.

Two control boots used the earlier shell without the renderer. The kernel and QEMU executable were unchanged. The guest reached a shell and exposed the IPCU node. We captured the screen before key input and after Menu, Down, Enter and Escape. All five captures matched within each run and no frame was submitted. The controls also omitted the custom init, SD module and display overlay. They do not isolate every variable.

The two C files document the lab models. They depend on a separate reference QEMU tree and guest tooling. They are not part of the C1.03 build below.

## Where C1.03 stops

The [public builder](../../scripts/build_z502_mac.py) produced arm64 QEMU 10.2.4 with Cocoa support. The [host check](../../scripts/check_z502_mac.py) confirmed machine identity, requested CPU topology and the presence of Menu, navigation, touch and display properties. The upstream button matrix, touch and shutter/lens C tests passed. With no media attached, normal initialization returned code 1 with this diagnostic.

```text
nikon-z502-c103 requires mcu-image (524288 bytes)
```

The [board initializer](https://github.com/WonderLantern/Z50II-QEMU/blob/c89f817327674e82630fdfe5bec6d3cd8200945f/qemu/hw/arm/nikon-z502-inputs.h) expects separate images for the body microcontroller, loader, camera state and main firmware. The Nikon C1.03 updater is a package. Our read-only identity comparisons found no direct match for a stock module in the candidate ranges tested. We did not pass the updater to QEMU. Package layout assumptions remain provisional.

The [upstream configuration](https://github.com/WonderLantern/Z50II-QEMU/blob/c89f817327674e82630fdfe5bec6d3cd8200945f/config/local.example.json) references a pre-existing MCU image and a complete backup from a physical C1.03 body. The [project retrospective](https://github.com/WonderLantern/Z50II-QEMU/blob/c89f817327674e82630fdfe5bec6d3cd8200945f/docs/LESSONS-FROM-C102.md) distinguishes it from incomplete earlier data. We found no public account that establishes the original acquisition method for both. The [menu test](https://github.com/WonderLantern/Z50II-QEMU/blob/c89f817327674e82630fdfe5bec6d3cd8200945f/tests/m2_menu_regression.py) also expects a prepared virtual NAND with stock Linux. Never submit calibration data, device backups or their fingerprints.

## Video research in parallel

Nikon's [ZR release notes](https://downloadcenter.nikonimglib.com/en/download/fw/611.html) describe Log3G10 in 10-bit H.265 MOV. That capability is separate from RAW recording and a monitoring LUT. The ZR 1.11 and 2.00 GPL downloads we compared were byte-identical. They do not locate the implementation. Across 61,674 regular files in each Linux archive, the Z50 II 1.11 differed from the Z6 III 2.00 in five files and from the ZR 2.00 in five. The Z6 III and ZR differed in one. These comparisons concern published Linux sources only. No camera-side False Color or RAW recording has been demonstrated here.

To repeat the [source comparison](../../scripts/phase26_compare.py), obtain the four GPL archives separately from Nikon for [Z50 II 1.11](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.11.html), [Z6 III 2.00](https://imaging.nikon.com/imaging/oss/en/download/Z6_3_v2.00.html), [ZR 2.00](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html) and [ZR 1.11](https://imaging.nikon.com/imaging/oss/en/download/ZR_v1.11.html). Keep them outside this repository. Use Python 3.10+, clang and dtc. Set GPL to their directory. The script checks release hashes and processes temporary copies of the device trees.

```sh
python3 -B scripts/phase26_compare.py "$GPL/Z50_2_v1.11-GPL_sources.tar.xz" \
  "$GPL/Z6_3_v2.00-GPL_sources.tar.xz" "$GPL/ZR_v2.00-GPL_sources.tar.xz" \
  "$GPL/ZR_v1.11-GPL_sources.tar.xz"
```

## Open task

1. Repeat the [firmware-free Mac build](../Z502-MAC.md). Report the public commit, host architecture, tool versions, machine name and first diagnostic.
2. Check whether an upstream test configuration has reproduced native menus without private camera state. Cite a public source, the exact revision and the observed menu transitions.
3. For an independent result, distinguish host checks, guest startup and actual LCD output. A repeatable menu claim needs a stock cold boot, a visible selection change and a return to the previous screen.

Use the [research report template](https://github.com/shwcloud/Nikon_Z500II/issues/new?template=research-report.md). Share a short redacted result. Keep all camera data private.
