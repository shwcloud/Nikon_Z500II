# Phase 26 · Can the original Z50 II C1.03 menus start with synthetic settings?

[Research guide](../README.md) · [Boot requirements](26-inputs.md) · [Ubuntu ARM64](../Z502-UBUNTU.md)

**Experimental QEMU input only. Never flash it or put it on a camera card.** We have verified the generated layout on the paused generic M7 parent machine on macOS. We have yet to demonstrate an interactive menu with this profile.

## Generate a fresh settings file

From the root of this repository, use Python 3.8 or later. The [generator](../../scripts/z502_m2_settings.py) uses only the standard library and requires no camera, firmware, network or installation.

```sh
mkdir -p extracted/m2-lab
python3 -IB scripts/z502_m2_settings.py extracted/m2-lab
```

The command creates a unique subdirectory and prints the path to `settings-only.bin`, its length and SHA-256. Check both before use.

| Property | Expected value |
| --- | --- |
| Bytes | 40,370,176 |
| SHA-256 of generated data | `7175a25b700036bcb42b5829ece00967976e3c6cf47d4c6b1050aa6f39b62907` |

The file uses ten ENDM markers and a CAPSEQ value of 1 from the [BCLWC C1.03 layout](https://github.com/BCLWC/z50ii-qemu/blob/3a2568f7435806156978c9f89cf74a53975faa41/z50ii-tools/snor_user_build_z50ii.py). All other bytes are zero. The file contains no Linux payload, serial number, user settings or calibration data. It supplies only the experimental SNOR_USER region. EG, EX, LOADER and an appropriate NAND environment remain separate inputs.

## Controlled test for a lab with a working M2 setup

[WonderLantern reported](https://github.com/WonderLantern/Z50II-QEMU/issues/1#issuecomment-8218772826) that its interactive menu runs used a provisioned virtual NAND. Keep that part of the experiment constant. Use only locally authorized inputs. No files need to change hands.

1. **Control A.** Reproduce the [stock menu test](https://github.com/WonderLantern/Z50II-QEMU/blob/784ca8b570028558398794c575c9869258a76d17/tests/m2_menu_regression.py) on your usual setup. Use disposable media and keep the stock checks intact. If the control fails, report the comparison as inconclusive.
2. **Trial B.** In a separate offline QEMU run, use a fresh copy of the same prepared virtual NAND seed. Keep the same QEMU revision, C1.03 EG, EX, LOADER, LI, battery, sensor, input settings and timeouts. Supply a disposable copy of the generated file as the machine's `snor-user` input. This trial should use no per-camera NOR or private settings. Keep the original files and configuration untouched.
3. **Distinguish host rejection from guest behavior.** The [upstream stock verifier](https://github.com/WonderLantern/Z50II-QEMU/blob/784ca8b570028558398794c575c9869258a76d17/tests/smoke_z502.py#L41-L57) expects the owner's exact SNOR region. If your setup cannot launch a separate synthetic trial, record “blocked before boot”. This does not establish whether the guest needs private data.
4. **Check interaction.** On both runs observe the ordered EG/EX SPI exchange, first 720 × 480 LCD frame, shooting HUD, MENU key and [seven tabs](https://github.com/WonderLantern/Z50II-QEMU/blob/784ca8b570028558398794c575c9869258a76d17/tests/m2_menu_regression.py#L123-L138). A static frame alone cannot confirm navigation. Record different language or defaults separately if reference images differ.

## Share only a short result

Use pass, fail, unknown or blocked. Keep binaries, raw logs, paths, images, device hashes and identifying data private.

| Milestone | Control A | Trial B |
| --- | --- | --- |
| Guest started | | |
| Bidirectional handshake | | |
| First LCD frame | | |
| Shooting HUD | | |
| MENU key changes the display | | |
| All seven tabs respond | | |

Include the QEMU revision and first failing stage if known. A successful B would show that this menu sequence can run without a private settings image under these conditions. A failure after a passing A would narrow the problem to the changed region. It would leave the specific missing data unresolved. Neither run tests whether a blank NAND or a substitute Linux will work.
