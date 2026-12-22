# Phase 12 · Keep exposure tools independent of the viewing LUT

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

When the operator changes the display look, do the warning colors and waveform keep describing the same input frame?

## What runs in the browser

The [chart generator](../../simulator/charts.js) supplies a ramp and color bars. The [interface](../../simulator/app.js) derives exposure information from synthetic 10-bit luma before applying the preview LUT. The SIM indicator illustrates a queue. It has no connection to QEMU telemetry.

A separate ARM64 lab experiment processed 120 frames across two clips per run. Two runs matched the [Phase 08](08-timing.md) RGB10 and display outputs. The lab also checked the display palette pixel by pixel. Those frames are excluded from the public demo. The browser controls model a possible workflow. They do not demonstrate a Nikon menu integration or a calibrated color pipeline.

## Repeat the display check

1. Open [the simulator](../../simulator/index.html) locally and pause on the ramp.
2. Press **1** for False Color. Use **D** to show the waveform.
3. Press **2** twice, checking the warning colors and waveform after each press. Both should remain stable.
4. Turn off False Color and toggle **2** again. Confirm the viewing transform can change the underlying picture. This control catches a disconnected LUT switch.

The [automated check](../../scripts/check_simulator.cjs) needs Node.js, Playwright and Chrome. It compares the image canvas with False Color enabled across LUT and profile changes. It also checks waveform visibility, playback, a preset reload and simulated touch.

```sh
node scripts/check_simulator.cjs
```

## Open task

Compare the waveform canvas pixels before and after the LUT switch on the same paused frame. Exercise both charts. Include a control where changing the input changes the waveform, so an empty canvas cannot pass. Keep the test offline and compare pixels in memory without adding screenshots.
