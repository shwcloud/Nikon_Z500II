# Contributing to Nikon Z50 II research

[Project overview](README.md) · [Research reports](docs/PHASES.md) · [Open a research report](https://github.com/shwcloud/Nikon_Z500II/issues/new?template=research-report.md)

**Current priority** · [Reproduce the Linux startup and interrupt checks](docs/phases/18-init.md#reproduce-the-source-checks) with Nikon's GPL sources. The [open task](docs/phases/18-init.md#open-task) asks for independently documented evidence of which board and services ship. Include the release and a public source link. Keep all camera files private.

## Earlier desktop checks

You can help with a laptop and Python 3.10 or newer. The first checks run offline using generated inputs. Keep the camera disconnected. No firmware, recordings, emulator or Python packages are needed for these checks.

## First ten minutes

1. Clone the public repository. If you intend to submit code, fork it on GitHub first and use your fork's clone URL in the first command.
2. Run the baseline from the repository root.

```sh
git clone https://github.com/shwcloud/Nikon_Z500II.git
cd Nikon_Z500II
git rev-parse --short HEAD
python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
```

Expect **43 tests** on this baseline. Seven check video calculations, six cover the handoff fixtures, ten cover startup formats and timing, seven cover desktop profiles, six cover profile differences and chroma patterns, and seven cover the file monitor. Passing them does not start QEMU or verify camera support. For an independent reproduction, report the revision, Python version, test name and result. A failing case with a small example is especially useful.

3. Try one narrow check.

```sh
python3 -B scripts/test_video.py VideoChecks.test_pcm_tail -v
```

Read [Phase 10](docs/phases/10-mov.md). For nine video frames, 48 kHz audio at 30000/1001 fps gives 14,414.4 stereo sample frames. Rounding down to a multiple of eight gives 14,408. That value was observed in two clips. For seven frames the same reasoning gives 11,208. That value is a prediction for this camera. Keep the distinction in any new tests.

## Choose a first contribution

Each link leads to a report with the original question, method, findings, limits and an open task. Search [existing issues](https://github.com/shwcloud/Nikon_Z500II/issues) for the phase number before starting.

| Experience | Task and starting file | How to demonstrate success |
|---|---|---|
| First test | [Phase 01](docs/phases/01-inventory.md) · [File checks](scripts/test_phase13.py) | A same-length edit to a temporary file fails verification before startup. |
| Python | [Phase 09](docs/phases/09-peaks.md) · [Highlight calculation](scripts/test_video.py) | A pair of unequal green samples exposes the rounding decision at both bit depths. |
| Python | [Phase 11](docs/phases/11-reset.md) · [Audio duration](scripts/test_video.py) | Prove the sample gap stays within bounds for every length from 1 to 4,096 frames. |
| Browser testing | [Phase 12](docs/phases/12-interface.md) · [Offline browser test](scripts/check_simulator.cjs) | The waveform stays stable across LUT changes and responds to a different input. |
| Color science | [Phase 05](docs/phases/05-color.md) · [Host DCTL test](scripts/check_color.c) | Independent chromatic vectors catch a red/blue swap. Include the assumptions and tolerance. |
| Queues and timing | [Phase 08](docs/phases/08-timing.md) · [Virtual producer](monitor/z50ii_timed.c) | A deterministic example reproduces a dropped frame with no wall-clock dependence. |
| QEMU | [Phase 13](docs/phases/13-boot.md) · [Handoff driver](scripts/phase13_boot.py) | Mocked responses cover delayed completion and timeout while preserving the wrong-signal test. |
| Monitoring | [Phase 15](docs/phases/15-monitor.md) · [Viewer](studio/app.js) | Compare preview peaks with a full-resolution reference and report missed warnings. |
| Video | [Phase 14C](docs/phases/14c-video.md) · [Chroma test](scripts/phase14c_prores.py) | Compare stripe widths using synthetic frames and measure decoded row differences. |
| Metadata | [Phase 14B](docs/phases/14b-profiles.md) · [Profile tests](scripts/test_phase14b.py) | Compare declaration and range records separately across application releases. |
| QEMU | [Phase 14](docs/phases/14-startup.md) · [Generic virt driver](scripts/phase14_virt.py) | Change the ELF entry while keeping the segment base fixed. Check both paused and running controls. |

For a documentation contribution, follow one report from a clean clone and identify the first step you cannot reproduce. Include the missing prerequisite or suggest replacement text. The [QEMU guide](docs/QEMU.md) lists the separate requirements for virtual board experiments.

## Report evidence

Use English for public reports and pull requests. Give each result a scope, such as a Python calculation, browser, generic ARM64 guest, specific virtual board or published observation. Distinguish what you personally reproduced from an earlier report, a hypothesis and an open question. A file offset is relative to a file or payload. Label its origin and units. A virtual address belongs to the stated virtual machine.

Use the [issue template](.github/ISSUE_TEMPLATE/research-report.md) for results, including negative results. Here is an example of the level of detail needed for a synthetic check.

> Phase 03, Python arithmetic. At threshold 1003 I expected code 1002 to remain below the cutoff. With both values rounded to 8 bits, 1002 and 1003 both become 250. The first triggering input is 1001. This is a quantization effect. The camera's internal monitor precision remains unknown.

## Send a change

1. In your fork, create a topic branch, for example `git switch -c codex/phase09-green-rounding`.
2. Make one focused change. For a bug fix, add a small failing example first. Rerun the full Python suite and any relevant [optional checks](README.md#2-run-the-tests). Explain any skipped checks.
3. Update the affected report with the command, expected and observed values, and limitations. Preserve earlier observations when a hypothesis changes.
4. Read the [privacy checklist](docs/PRIVACY.md). Keep firmware, recordings, proprietary LUTs, credentials, serial numbers, local paths and raw logs out of submissions. Use generated fixtures and short, reviewed text excerpts. Do not connect to a camera or distribute installable images for these tasks.
5. Stage only intended files. Review `git diff --cached` and run `git diff --cached --check`. Commit to your branch, push to your fork and open a pull request against `shwcloud/Nikon_Z500II:main`. Link the issue if one exists.
