# Research phases

[Home](../README.md) · [Contribution guide](../CONTRIBUTING.md) · [QEMU experiments](QEMU.md)

Start with the [research guide](README.md) for the current question, [required inputs](phases/26-inputs.md) and [M2 experiment](phases/26-m2-settings.md). The timeline below preserves earlier results and their original scope.

**Reading the evidence** · Lab observations summarize earlier experiments. Earlier public examples use generated inputs and test the specific claims named in each report. A passing arithmetic check leaves the original lab run and camera behavior unverified. The [source guide](QEMU.md#4-find-the-source-files) identifies the board-specific code.

| Phase | Method | Result and limitations |
|---|---|---|
| [1. Inventory](phases/01-inventory.md) | Grouped files by camera model and version and checked their SHA-256 hashes before analysis. | The inventory distinguishes revisions that could otherwise be mistaken for the same file. |
| [2. Package structure](phases/02-layout.md) | Compared byte ranges across update packages. | Internal region names remain hypotheses. Matching bytes alone cannot establish a function or turn a file offset into a memory address. |
| [3. Exposure monitor](phases/03-monitor.md) | Processed 10-bit luma on ARM64 and calculated display masks separately. | The generic virtual board reproduces False Color and waveform data. [Repeat the test](QEMU.md#2-validate-the-arm64-exposure-monitor). |
| [4. Video pipeline](phases/04-pipeline.md) | Compared files, metadata and components of the reference emulators. | The evidence for color, Bayer processing and recording leaves the corresponding Z50 II firmware functions unidentified. |
| [5. Color](phases/05-color.md) | Tested an assumed N-Log input transform and converted linear RGB to REDWideGamutRGB with Log3G10. | The [DCTL](COLOR.md) takes linearized input on the host. Camera calibration still requires measurements. |
| [6. RAW and ProRes](phases/06-formats.md) | Tested synthetic Bayer samples and studied video file structures. | Converting recorded footage leaves access to unprocessed sensor data unverified. |
| [7. Virtual board](phases/07-capture.md) | Separated input, queue and output in virtual RAM. | The z50ii-lab board uses synthetic registers to test a proposed data flow. |
| [8. Timing](phases/08-timing.md) | Fed a three-slot queue and compared color output with the monitor on and off. | The test detects dropped frames. Host timing cannot establish EXPEED 7 throughput. |
| [9. Peak detection](phases/09-peaks.md) | Compared a center sample with the maximum value in each block when reducing resolution. | The maximum preserves isolated highlight warnings but can enlarge the highlighted area. |
| [10. MOV layout](phases/10-mov.md) | Calculated audio and video packet positions and compared them with the container tables. | The experiment reproduced the data layout in memory. Video encoding took place separately. |
| [11. Reset and audio](phases/11-reset.md) | Tested a virtual reset and assembled HEVC video with PCM audio. | The host encoded the video. The guest assembled the data in virtual RAM. |
| [12. Interface](phases/12-interface.md) | Separated profile, exposure, framing and playback controls. | The public simulator generates its patterns locally in the browser, independently of QEMU. |
| [13. Startup](phases/13-boot.md) | Compared the exception level requested by QEMU with the value the virtual CPU read. | A change to two reference builds brought both readings into agreement at EL1. The Z50 II firmware has yet to boot. |
| [14. Loading and reset](phases/14-startup.md) | Screened six packages and compared identical test instructions with and without CPU selection in QEMU virt. | The loaded bytes matched while the initial PC differed. The camera reset vector remains unknown. |
| [14B. Desktop profiles](phases/14b-profiles.md) | Compared two NX Tether tables and reviewed historical emulator sources. | The model name is confirmed. The RAW tone fields disagree and no target boot description emerged. |
| [14C. Recording formats](phases/14c-video.md) | Compared six Nikon manuals with 17 desktop sections and encoded generated 4:2:2 frames. | Identical lists correspond to different menus. The ProRes result is a host test. |
| [15. CineScope monitor](phases/15-monitor.md) | Compared ProRes exports and source audio with different preview settings. | Source-based export kept display overlays out of the file. Live HDMI capture remains untested. |
| [16. Original Z50 II](phases/16-native.md) | Examined three GPL releases, two updates, three HEVC sequence headers and Nikon menu documentation. | Three Linux memory layouts remain candidates. No single share_mem region fits a full uncompressed UHD 10-bit 4:2:2 frame. |
| [17. Board comparison](phases/17-board.md) | Compared 61,674 regular files per kernel archive and compiled twelve device trees. | Two SPI properties distinguish pt1. Production selection, initial RAM disk and shared interrupt state remain unverified. |
| [18. Linux startup files](phases/18-init.md) | Checked 72,484 regular files, four BusyBox configurations, interrupt declarations and Nikon license notices. | pt1 provides 16 IPCU interrupts. The deployed init provider, board selection and peer remain unknown. |
| [19. Movie crop and startup files](phases/19-crop.md) | Read geometry tags and HEVC headers, decoded 1,371 pictures and checked the default Linux startup list. | All three clips describe a nominal 5600 × 3144 crop and record UHD. The default Linux archive lacks /sbin/init. |
| [20. Electronic and lens VR](phases/20-vr.md) | Decoded 276 frames and compared matched detail in three UHD 24p recordings. | Electronic VR increased scale by about 1.25× with unchanged nominal crop tags. Motion inputs differed. |
| [21. Linux build feasibility](phases/21-kernel.md) | Compared configurations, compiled ten objects and checked paused memory maps. | The first Mac build stopped before producing a kernel. |
| [22. Linux on virt](phases/22-virt.md) | Built two kernel variants twice and tested serial and interrupt controller configurations. | A test init ran on a generic virtual board. |
| [23. Three candidate boards](phases/23-boards.md) | Tested the NKJ console on base, pt0 and pt1. | All three reached a shell with console changes. Production selection remains open. |
| [24. IPCU](phases/24-ipcu.md) | Compared device registration, channel selection and close. | Eight receive interrupts registered without a message transfer. |
| [25. Dependency controls and color](phases/25-controls.md) | Varied memory declarations and compared color labels across six clips. | Channel registration survived the changes. Generic color fields did not distinguish the profiles. |
| [26. Z50 II on Apple Silicon](phases/26-qemu.md) | Integrated the upstream C1.03 model, checked host devices and isolated the lab menu. | Board initialization stops at the missing MCU image before guest execution. |
| [26B. BCLWC reset and integration](phases/26b-bclwc-reset.md) | Isolated early SPI/DMA stall in five cold-boot cases, checked M4 warm reset, unified 5-core boot and populated HPNFC NAND cross-read. | Diagnostic guests and GPL Linux only; stock `EG`/`EX` handshake and menus remain untested. |
| [26. M7 on Ubuntu ARM64](Z502-UBUNTU.md) | Built QEMU 10.2.4 and executed an A53 diagnostic. | The generic parent read ENDM. Strict startup stopped at EX. |
| [26. Input provenance](phases/26-inputs.md) | Compared component identities and checked the Nikon source release. | No verified public set of EG, EX and LOADER was identified. |
| [26. M2 settings](phases/26-m2-settings.md) | Generated settings with no Linux payload. | The controlled native comparison remains open. |

## Open questions

We searched the Z50 II C1.10 and C1.11 update packages for 12 literal markers, including ELF, ARM64 Image, FDT and NISI headers. Neither package contained any of those exact byte sequences. The finding applies to the packaged files. It does not establish which systems run inside the camera.

Can the upstream native menu tests be reproduced without private per-camera data? The [Phase 26 investigation](phases/26-qemu.md#where-c103-stops) describes the separate requirements of the C1.03 machine. Results on Z6 III and Zf boards apply only to those models.

For the current phase, include source provenance, revision, distinguishing properties and any remaining ambiguity. Review the [privacy checklist](PRIVACY.md) before sharing anything.
