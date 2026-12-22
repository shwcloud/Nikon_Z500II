# Research phases

[Home](../README.md) · [QEMU experiments](QEMU.md)

The project began with exposure monitoring and expanded to include video processing and virtual CPU startup. This summary separates results from camera footage, which is outside the public distribution, from tests you can repeat with synthetic inputs.

| Phase | Method | Result and limitations |
|---|---|---|
| 1. Inventory | Grouped files by camera model and version and checked their SHA-256 hashes before analysis. | The inventory distinguishes revisions that could otherwise be mistaken for the same file. |
| 2. Package structure | Compared byte ranges across update packages. | Internal region names remain hypotheses. Matching bytes alone cannot establish a function or turn a file offset into a memory address. |
| 3. Exposure monitor | Processed 10-bit luma on ARM64 and calculated display masks separately. | The generic virtual board reproduces False Color and waveform data. [Repeat the test](QEMU.md#2-validate-the-arm64-exposure-monitor). |
| 4. Video pipeline | Compared files, metadata and components of the reference emulators. | The evidence for color, Bayer processing and recording leaves the corresponding Z50 II firmware functions unidentified. |
| 5. Color | Tested an assumed N-Log input transform and converted linear RGB to REDWideGamutRGB with Log3G10. | The [DCTL](COLOR.md) takes linearized input on the host. Camera calibration still requires measurements. |
| 6. RAW and ProRes | Tested synthetic Bayer samples and studied video file structures. | Converting recorded footage leaves access to unprocessed sensor data unverified. |
| 7. Virtual board | Separated input, queue and output in virtual RAM. | The z50ii-lab board uses synthetic registers to test a proposed data flow. |
| 8. Timing | Fed a three-slot queue and compared color output with the monitor on and off. | The test detects dropped frames. Host timing cannot establish EXPEED 7 throughput. |
| 9. Peak detection | Compared a center sample with the maximum value in each block when reducing resolution. | The maximum preserves isolated highlight warnings but can enlarge the highlighted area. |
| 10. MOV layout | Calculated audio and video packet positions and compared them with the container tables. | The experiment reproduced the data layout in memory. Video encoding took place separately. |
| 11. Reset and audio | Tested a virtual reset and assembled HEVC video with PCM audio. | The host encoded the video. The guest assembled the data in virtual RAM. |
| 12. Interface | Separated profile, exposure, framing and playback controls. | The public simulator generates its patterns locally in the browser, independently of QEMU. |
| 13. Startup | Compared the exception level requested by QEMU with the value the virtual CPU read. | A change to two reference builds brought both readings into agreement at EL1. The Z50 II firmware has yet to boot. |

## Open questions

We searched the Z50 II C1.10 and C1.11 update packages for 12 literal markers, including ELF, ARM64 Image, FDT and NISI headers. Neither package contained any of those exact byte sequences. The finding applies to the packaged files. It does not establish which systems run inside the camera.

The next milestone is independent evidence for the Z50 II boot image, reset state and memory map. Until then, results from the Z6 III and Zf reference machines apply only to those virtual boards.

To contribute, provide a test with generated inputs, tool versions, the expected result and the observed result. Review the [privacy checklist](PRIVACY.md) before sharing anything.
