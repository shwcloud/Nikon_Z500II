# Nikon Z50 II · Firmware and video research

**Current work** · [Phase 17 compares Nikon's Z50 II, Z6 III and Z5 II Linux sources](docs/phases/17-board.md). Only the pt1 board description differs in two active SPI properties across the comparisons. We still need evidence of the production choice. The original Z50 II firmware has yet to boot in QEMU. Simulator development remains paused.

The next priority is an independent source for the production boot sequence, memory layout and communication between processors. We are also tracking the sensor pipeline, video buffers, display compositor and menu handlers. The [source comparison](scripts/phase17.py) runs offline without connecting to a camera. This project provides no firmware update.

[Research reports](docs/PHASES.md) · [How to contribute](CONTRIBUTING.md) · [QEMU experiments](docs/QEMU.md) · [Privacy](docs/PRIVACY.md) · [Earlier simulator](#1-try-the-simulator)

## Help with the research

Start with the [contribution guide](CONTRIBUTING.md) or browse the [17 phases and two follow-up studies](docs/PHASES.md). Each report ends with a task and a way to check the result. No camera or firmware is needed.

- **Current priority** · [Check the pt1 candidate against independent production evidence](docs/phases/17-board.md#open-task).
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

From the repository root, run the 43 unit tests with Python 3.10 or later. Seven check video calculations, six check the handoff fixtures, ten check startup formats and timing, seven check desktop profiles, six check profile differences and chroma patterns, and seven check the file monitor. No camera, compiler or emulator is required.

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
| Nikon boot process | Ran two synthetic stages on reference boards | Booting the original Z50 II firmware |

The public repository includes selected source files and reproducible tests. Some experiments in [monitor](monitor/) depend on specific virtual boards. Check the [source guide](docs/QEMU.md#4-find-the-source-files) before compiling them.

Keep the camera disconnected during testing. Keep firmware, recordings, proprietary LUTs, calibration data and personal logs out of the repository. Product names identify the equipment and formats under study. This project is independent of the manufacturers.
