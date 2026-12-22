# Phase 13 · Verify the handoff between virtual CPU cores

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md) · [QEMU instructions](../QEMU.md#3-test-the-handoff-between-cpu-cores)

**The original Z50 II firmware has yet to boot in QEMU.** This experiment runs two small programs written for the test on virtual Z6 III and Zf reference boards. Neither program starts Linux.

## Question

When the emulator reports that CPU3 has entered exception level 1 (EL1), what does an instruction on CPU3 actually read?

## Protocol and evidence

The [test driver](../../scripts/phase13_boot.py) generates the programs and inputs. CPU0 writes a signal to virtual RAM. A matching signal lets CPU3 enter the second stage. A different signal should leave CPU3 waiting throughout the observation window.

| Check | Expected observation after a successful handoff |
|---|---|
| X0 and X1–X3 | Device tree address followed by three zero values |
| X4 | Value read by the guest from CurrentEL, with the level in bits 3 and 2 |
| X5 | First device tree word read as little-endian, `0xedfe0dd0` |
| X6 | Completion marker `0x13` |

The QEMU monitor and the guest initially disagreed. The [proposed board change](../../scripts/phase13_build.py) rebuilds the translation flags after the level change under TCG. The comparison used QEMU 10.2.4 reference builds.

| Virtual machines | Monitor state on successful start | Guest X4 | Interpretation |
|---|---|---|---|
| Z6 III and Zf, original | NS EL1h | 0xC | Guest read EL3 |
| Z6 III and Zf, revised | NS EL1h | 0x4 | Guest read EL1 |

Five scenarios per Z6 III build and seven per Zf build gave 24 cases across four builds. We observed 16 expected rejections, four waits and four starts. The discrepancy concerns this guest reading during the handoff. It does not establish the privilege level of an entire operating system.

## What a contributor can repeat

```sh
python3 -B -m unittest discover -s scripts -p 'test_phase13.py' -v
```

The [six Python tests](../../scripts/test_phase13.py) check inputs and validation without running QEMU. To repeat the full experiment, follow the [reference build instructions](../QEMU.md#3-test-the-handoff-between-cpu-cores). Record the board, build variant, expected level, monitor reading and guest X4 separately. A pass with `--expect-el 3` reproduces the discrepancy.

## What remains unknown on the Z50 II

Neither packaged update contained the 12 exact header markers checked in the lab. A missing literal marker leaves the internal format unresolved. We still need model-specific evidence for the initial executable image, reset state, memory map and peripherals. Keep virtual board addresses out of claims about physical hardware.

## Open task

The positive path in `exercise()` currently waits 250 ms before inspecting CPU3. Propose a bounded wait for the completion marker using QEMU's monitor protocol. Test immediate, delayed and stalled mock responses without an emulator. Require a clear timeout, retain the final register checks and preserve the full observation window for the wrong-signal case.
