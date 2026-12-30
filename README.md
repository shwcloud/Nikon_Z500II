# Nikon Z50 II · Firmware and video research

**Phase 26 · Can the original C1.03 menus run without private camera settings?**

We built WonderLantern QEMU 10.2.4 on Apple Silicon and Ubuntu ARM64. Both hosts reach the same first prerequisite, the EX body controller image. **We have not opened the original menus locally.** A separate A53 diagnostic read our generated settings successfully.

[Documentation](docs/README.md) · [All research phases](docs/PHASES.md) · [Contribute](CONTRIBUTING.md) · [Privacy](docs/PRIVACY.md)

| Goal | Where to start |
| --- | --- |
| Understand the current blocker | [C1.03 programs, settings and Linux](docs/phases/26-inputs.md) |
| Run a check with Python alone | [Generate synthetic settings](docs/phases/26-m2-settings.md) or [run the unit tests](#2-run-the-tests) |
| Build QEMU | [Ubuntu ARM64](docs/Z502-UBUNTU.md) or [Apple Silicon](docs/Z502-MAC.md) |
| Compare earlier board experiments | [Mac machine selection](docs/phases/26-qemu.md) and [BCLWC five-core diagnostics](docs/phases/26b-bclwc-reset.md) |
| Explore exposure and color | [CineScope](docs/phases/15-monitor.md) and the [browser simulator](#1-try-the-simulator) |

This independent project studies monitoring, exposure and video. It provides no camera update. Keep the camera disconnected during testing.

## Help with the research

Start with the [contribution guide](CONTRIBUTING.md) or browse the [phase index](docs/PHASES.md). The unit tests use generated data. The native M2 comparison requires a lab with its own verified inputs.

- **Current priority** · [Compare the native menu with original and generated settings while keeping virtual NAND fixed](docs/phases/26-m2-settings.md).
- **Python** · [Check how small highlights survive preview scaling](docs/phases/09-peaks.md) or [test audio drift](docs/phases/11-reset.md).
- **Color and display** · [Validate the DCTL on a CPU](docs/phases/05-color.md) or [test waveform independence](docs/phases/12-interface.md).
- **External recording** · [Compare six Nikon video menus and test ProRes 422 HQ with synthetic 4:2:2](docs/phases/14c-video.md).
- **Camera profiles** · [Compare the RAW tone fields in two desktop tables](docs/phases/14b-profiles.md) using synthetic examples.
- **Emulation** · [Compare loading and reset in QEMU](docs/phases/14-startup.md) or [review what ran on the Z6 III and Zf virtual boards](docs/phases/13-boot.md) and the evidence still needed for the Z50 II.

[Report a reproduction or discrepancy](https://github.com/shwcloud/Nikon_Z500II/issues/new?template=research-report.md). Include the phase, revision, commands and expected and observed results.

## Earlier desktop tools · CineScope

With Python 3.10+, FFmpeg and ffprobe available, run the generated demo from the repository root.

```sh
python3 -B scripts/phase15.py --open
```

Use **F** for False Color, **Z** for zebra and **I / O** to select a range. Click **Exportar ProRes HQ** to save the clean video. The [Phase 15 guide](docs/phases/15-monitor.md) covers your own clips, display LUTs, waveform, RGB Parade, experimental Log3G10 and the limits of file-based recording.

## 1. Try the simulator

On GitHub, select **Code → Download ZIP** and extract the archive. Alternatively, clone the repository with Git.

```sh
git clone https://github.com/shwcloud/Nikon_Z500II.git
cd Nikon_Z500II
```

1. Open [simulator/index.html](simulator/index.html) from your local copy in Chrome. Keep the JavaScript and CSS files in the same folder. The browser generates the test patterns offline.
2. Use the selector below the LCD to choose color bars or a grayscale ramp. Start playback, then pause on a frame. The simulator interface is in Brazilian Portuguese.
3. Turn on **False Color** and **Waveform**, then press **Fn2** to toggle the preview lookup table (LUT). On a paused frame, the exposure colors and waveform should stay the same because both use the signal before the LUT.
4. Turn off False Color. Open **Zebra** and choose a preset or set a custom threshold with the slider. At 90%, stripes start at code value 921 out of 1023.
5. The two buttons at the bottom of the settings panel save a preset on the left and restore a preset or the defaults on the right. If the browser blocks local storage, changes last only for the current session.

| Control | Keyboard shortcut | Action |
|---|---|---|
| Fn1 | 1 | Toggle False Color |
| Fn2 | 2 | Toggle the preview LUT |
| DISP | D | Cycle through waveform, clean view and status indicators |
| i or MENU | I or M | Open or close the on-screen menu |
| Directional pad and OK | Arrow keys, Enter and Esc | Navigate, confirm and go back |
| LCD or EVF | V | Switch between the rear display and an enlarged viewfinder |
| Playback | Space with the page in focus | Play or pause the test pattern |

The menu also includes framing guides and anamorphic desqueeze. The SIM indicator illustrates a three-slot queue. The browser uses illustrative tone curves and runs independently of QEMU. It does not read camera data or record video.

## 2. Run the tests

From the repository root, run the 53 unit tests with Python 3.10 or later. Ten cover Phase 26, including the synthetic settings layout and overwrite protection. The others cover video, timing, startup, profiles and the file monitor. No camera, compiler or emulator is required.

```sh
python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
```

The following checks run independently. Choose the ones that match your local tools.

| Check | Additional requirements | Command or instructions |
|---|---|---|
| DCTL neutral values on the host | C99 compiler and math library | [Run the color check](docs/phases/05-color.md#public-check) |
| Display, shortcuts, settings and simulated touch | Node.js, Playwright available to Node, Chrome | `node scripts/check_simulator.cjs` |
| ARM64 execution, serial output and snapshot restore | QEMU for AArch64 with TCG, qemu-img | `python3 -B scripts/test_qemu_trace.py` |
| False Color, zebra and waveform on ARM64 | QEMU for AArch64, Clang targeting AArch64, NumPy | `python3 -B scripts/virt_monitor.py` |
| UHD chroma preservation | FFmpeg with prores_ks, ffprobe | `python3 -B scripts/phase14c_prores.py` |
| Program loading and reset | QEMU for AArch64 with TCG, fdtget | [Phase 14 controls](docs/phases/14-startup.md#reproduce-the-controls) |
| Second-stage startup on CPU3 | Model-specific Z6 III or Zf build, dtc and fdtget | [Advanced QEMU guide](docs/QEMU.md#3-test-the-handoff-between-cpu-cores) |

## 3. Interpret the results

| Feature | What we tested | What remains open |
|---|---|---|
| False Color and zebra | Compared each mask value with an independent Python calculation | Whether the Z50 II exposes an equivalent input plane |
| N-Log and Log3G10 | Tested an experimental color transform and synthetic previews | Camera-specific sensor characterization |
| HEVC and PCM | Encoded video on the host and assembled audio and video in virtual memory | Sustained recording inside the camera |
| ProRes, N-RAW and RED RAW | Studied sample files and formats | Internal recording support for these formats |
| Nikon boot process | Booted GPL Linux in the lab and tested C1.03 machine selection independently | Original camera firmware and native menus on our build |

The public repository includes selected source files and reproducible tests. Some experiments in [monitor](monitor/) depend on specific virtual boards. Check the [source guide](docs/QEMU.md#4-find-the-source-files) before compiling them.

Keep the camera disconnected during testing. Keep firmware, recordings, proprietary LUTs, calibration data and personal logs out of the repository. Product names identify the equipment and formats under study. This project is independent of the manufacturers.
