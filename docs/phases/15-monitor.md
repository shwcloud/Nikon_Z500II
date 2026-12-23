# Phase 15 · CineScope file monitor and ProRes recorder

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md) · [Color assumptions](05-color.md)

## Try the monitor

From the project root, use Python 3.10 or newer with FFmpeg and ffprobe on PATH. FFmpeg needs the prores_ks encoder and the lut3d filter. The demonstration generates a four-second moving test pattern with stereo audio.

```sh
python3 -B scripts/phase15.py --open
```

The [server](../../scripts/phase15.py) listens on a random loopback port and prints a URL. Open that URL in Chrome if the browser does not start. Keep the terminal running. Press Ctrl+C there to stop the server and discard the preview cache. Exports remain in a fresh take directory under `extracted/fase15-exports/`.

## Operate the Portuguese interface

| Control | Action |
|---|---|
| Space, arrows and M | Play or pause, step one frame, toggle preview audio |
| False Color (F), Zebra (Z) | Inspect the source luma before the display transform. Hover over the viewer to read the 10-bit code. |
| Waveform and RGB Parade | Inspect the reduced source image. The graphs remain independent of the display LUT. |
| LUT de visualização | Choose untreated log, a Rec.709 approximation with preview exposure adjustment, or import a 3D .cube file for the selected log profile. |
| Gravação | Keep the input curve or apply the experimental REDWideGamutRGB / Log3G10 transform. |
| I and O | Set inclusive in and out frames. The reset arrow restores the entire clip. The time display counts nominal, non-drop frames. |
| Exportar ProRes HQ | Encode the selected frames from the original file. Cancel stops the job and discards the partial movie. |
| Gravar trecho (R) | Mark a start while playing. Press R again or reach the last frame to export the intervening source frames. Pausing during recording also ends the take. |
| Copiar caminho | Copy the completed output path. |

The demo exercises the controls. Its input is synthetic and has no camera color calibration. The viewer processes local files. It cannot capture a live sensor or HDMI input.

## Use your own N-Log clips

Use trusted constant-rate MOV or MP4 clips with 16:9 video up to UHD 60p, 10-bit planar 4:2:0 or 4:2:2, a declared range and BT.709 transport matrix. Audio is optional. When present it must be aligned stereo at 48 kHz. Use clips whose N-Log provenance you know. The transport tags alone cannot identify N-Log. Keep the originals, manifest and all renders outside version control.

Pass a trusted SHA-256 manifest and one or more clip paths. Manifest entries use the checksum, two spaces and a filename resolved from the current working directory. If you create a manifest yourself, verify the source independently before accepting its digest.

```sh
python3 -B scripts/phase15.py --open --manifest "$MANIFEST" "$CLIP_A" "$CLIP_B"
```

The monitor verifies the digests before and after preparing the proxies and exporting. Each temporary preview frame uses 995,328 bytes plus separate audio. Allow about 1.8 GB per minute at 30 fps for preview data, plus space for exports. The first page opens after all previews are prepared. The server exposes clip previews to local browser sessions, so use a trusted computer.

## What is recorded?

The [browser](../../studio/app.js) reads 768 × 432 10-bit preview planes. Downsampling can hide a small peak. The display tools use the full-range normalized preview. Imported LUTs are evaluated in the browser with trilinear interpolation. The built-in viewing approximation uses the assumed N-Log source regardless of export profile. The exposure control affects that approximation alone.

The encoder receives only the clip index, frame boundaries and output color choice. It reopens the original and writes ProRes 422 HQ at the original resolution and rate, with video-range YUV and 24-bit stereo PCM when audio is present. Selecting the original curve preserves the transfer function, with normal resampling and codec loss. A 4:2:2 export cannot recover detail absent from 4:2:0 footage.

The optional Log3G10 path assumes N-Log with BT.2020 primaries, uses the Phase 05 matrix and a generated 65³ table with tetrahedral interpolation. The transport matrix is BT.709. Primaries and transfer tags are left unspecified. Assign the intended gamut and log curve manually when grading. This experimental conversion is separate from RAW recording.

## Results and reproduction

The private lab used three UHD inputs at 30000/1001 fps. Six short output files passed stream and sample checks. The PCM bytes matched the selected source intervals. A 30-frame Log3G10 take matched a second export byte for byte with False Color, zebra and a custom LUT enabled. The viewer reported about 30 fps during short local runs. Neither this timing nor the export demonstrates sustained external capture.

The [unit tests](../../scripts/test_phase15.py) need only Python. For the optional [browser test](../../scripts/check_studio.cjs), start the synthetic demo above, supply its printed URL and use a local Chrome installation with Node.js and Playwright available. The test writes a two-frame take.

```sh
python3 -B scripts/test_phase15.py -v
node scripts/check_studio.cjs "$DEMO_URL"
```

## Open task

Measure how often a single bright patch disappears in the reduced source plane. Generate a clip with a moving bright square at several sizes. Compare the waveform peak with the full-resolution luma maximum and a peak-preserving reduction. Report false alarms, missed peaks and playback cost separately. Keep the recording path unchanged.
