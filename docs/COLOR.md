# Exposure and color

[Home](../README.md) · [DCTL source](../plugins/Linear2020_to_RWG_Log3G10.dctl)

## Read the exposure display

The simulator generates test values from 0 to 1023. It assigns a false color to each sample before applying any preview curve. Pause playback to compare settings on the same frame. When zebra is active, the stripes appear over the false-color display.

| Minimum code value | Color | Minimum code value | Color |
|---|---|---|---|
| 0 | Violet | 614 | Gray |
| 52 | Dark blue | 768 | Yellow |
| 205 | Blue | 921 | Orange |
| 410 | Turquoise | 1003 | Red |

The zebra threshold is the nearest integer to `1023 × percentage / 100`. The waveform groups signal levels by horizontal position. The Y readout shows the percentage of samples at or above the indicated threshold. That percentage alone cannot tell you whether the sensor has clipped.

## Load a custom preview LUT

Open the LUT control in the monitoring panel and choose a local 3D `.cube` file. The simulator accepts a domain of 0 to 1, 2 to 65 points per axis and a file size of up to 20 MiB. It uses trilinear interpolation on the 8-bit preview. The browser can store the table with your settings. Use only files you have permission to use.

## Test the DCTL on a copy

1. Check that your color grading application supports DCTL. Keep an untreated copy of the sequence for comparison.
2. Convert the input to **scene-linear RGB with Rec.2020 primaries, a D65 white point and 18% gray at 0.18**. If you start with N-Log footage, apply the appropriate input transform first.
3. Apply [Linear2020_to_RWG_Log3G10.dctl](../plugins/Linear2020_to_RWG_Log3G10.dctl) in a separate processing stage. It applies an RGB matrix followed by the Log3G10 curve. The expected output is REDWideGamutRGB encoded with Log3G10.
4. For a Rec.709 display, apply a compatible output transform afterward. Check whether your color management settings already apply one to avoid a double transform.
5. Compare a grayscale and a color chart under controlled lighting. Inspect neutral patches and highlights. Preserve the source and record the test conditions before evaluating the result.

The DCTL assumes a linearized input. RAW decoding, exposure correction and spectral characterization of the sensor are outside its scope. The browser uses separate illustrative curves in [charts.js](../simulator/charts.js) for menu testing. These curves are unofficial.
