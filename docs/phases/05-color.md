# Phase 05 · Test the Log3G10 transform

[All reports](../PHASES.md) · [Color guide](../COLOR.md)

## Question

Can a fixed-point ARM implementation and a floating-point reference agree while the exposure overlay stays independent of the recorded RGB values?

## Inputs and assumptions

The camera metadata identified N-Log. The HEVC track signaled full range and a BT.709 transport matrix. We used the matrix to reconstruct RGB and treated N-Log with BT.2020 primaries as a working input interpretation. These are separate decisions. An independent camera calibration remains open.

The [ARM guest](../../monitor/phase5.c) used lookup tables to linearize RGB10 and map the transformed result to Log3G10. The [DCTL](../../plugins/Linear2020_to_RWG_Log3G10.dctl) starts **after** linearization. It expects linear Rec.2020 RGB. Applying it directly to encoded N-Log changes the meaning of the input.

## Recorded results

- The ARM test included 1,024 neutral values, generated colors and three frames. The largest difference from the floating-point reference was 0.500084 of one 10-bit code value, including rounding.
- A 65 × 65 × 65 lookup table matched the same formula to within 0.000078 of one code value at its vertices.
- In four paired controls, RGB10 output was identical with the display enabled and disabled. The monitor used a separate 8-bit surface.

## Public check

Use a C99 compiler in a POSIX shell. The [test shim](../../scripts/check_color.c) includes the actual DCTL and implements its small set of host types. It evaluates six neutral inputs, including the curve breakpoint and 18% gray.

```sh
work=$(mktemp -d)
cc -std=c99 scripts/check_color.c -lm -o "$work/check-color"
"$work/check-color"
```

Expect a pass for 18 channel comparisons with an absolute tolerance of 0.000001 in normalized output units. This is a CPU math check. It does not run Resolve or reproduce the private clip measurements.

## Open task

Add independent expected values for saturated red, green and blue, plus mixed colors. A swapped pair of input channels can pass a neutral-only test. Demonstrate that your new vectors catch that mistake. Document the reference, numeric scale and tolerance.
