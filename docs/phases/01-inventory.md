# Phase 01 · Identify the inputs

[All reports](../PHASES.md) · [Contribution guide](../../CONTRIBUTING.md)

## Question

Can someone tell which camera, revision and kind of evidence a result refers to? A camera model alone is ambiguous. The project includes Z50 II update packages, files recorded by a Z50 II, programs written for virtual boards and observations from other models.

## Lab record

We kept originals read-only, checked each update against a local SHA-256 manifest before comparing it and kept derived data separate. The inventory grew during the project.

| Camera | Update revisions in the comparison | Role |
|---|---|---|
| Z50 II | C1.10 and C1.11 | Target revisions, each 107,828,357 bytes |
| Z5 II | C1.20 | Cross-model comparison |
| Z6 III | C2.00 and C2.01 | Two revisions of a reference model |
| ZR | C2.00 | Cross-model comparison |

The Zf appears separately as a virtual reference machine. The video observations in later reports come from recordings identifying the Z50 II as Ver.01.10. A recording version and an update package version refer to different artifacts.

## What you can check

No camera files are required to check version handling. Start with the [boot test](../../scripts/phase13_boot.py) and its `verify` function. Use a temporary file containing invented text, record its SHA-256, verify it, then change a single byte while keeping the same length and run verification again. The second check should raise `ValueError`.

## Open task

Add a unit test for that same-size change and another for a missing file. Assert that the failure occurs before an emulator process could start. Submit only the generated test code and the result. A matching digest identifies bytes relative to a trusted reference. It cannot establish the origin of that reference.
