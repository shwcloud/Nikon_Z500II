# Phase 26 · What the Z50 II boot needs

[Research guide](../README.md) · [Mac](../Z502-MAC.md) · [Ubuntu](../Z502-UBUNTU.md) · [M2 experiment](26-m2-settings.md)

## Local observations

The [strict machine](https://github.com/WonderLantern/Z50II-QEMU/blob/784ca8b570028558398794c575c9869258a76d17/qemu/hw/arm/nikon-z502-inputs.h#L18-L32) checks these files in order. Our two hosts stopped at the first check. The other requirements below come from the source and [C1.03 manifest](https://github.com/WonderLantern/Z50II-QEMU/blob/784ca8b570028558398794c575c9869258a76d17/config/firmware-c103.json).

| Input | Bytes | Purpose and evidence |
| --- | ---: | --- |
| EX | 524,288 | Body controller program for the Cortex-M4. Its standalone source remains unconfirmed. |
| LOADER | 1,441,792 | Startup region. A Z6 III file with the same name has a different digest. |
| SNOR_USER | 40,370,176 | Settings and calibration. Our generated file has the expected length. Whether the original software accepts it remains open. |
| EG | 80,017,781 | Main RTOS program. The [BCLWC reference](https://github.com/BCLWC/z50ii-qemu/blob/3a2568f7435806156978c9f89cf74a53975faa41/SHA256SUMS) agrees on its digest. |

The [Nikon C1.03 open-source release](https://imaging.nikon.com/imaging/oss/en/download/Z50_2_v1.03.html) contained 12 source archives. We checked 72,484 regular members and skipped 53 links. No complete file matched the expected name or size of EG, EX or LOADER. This check excludes deeper nested archives. The update package alone cannot serve as the four individual machine inputs.

## Linux and the display

On the generic parent machine we loaded a rebuilt Linux into virtual RAM. CPU3 waited for an RTOS signal under the synchronized configuration. The immediate-start diagnostic reached BusyBox without an LCD frame. These are separate milestones.

[WonderLantern reported](https://github.com/WonderLantern/Z50II-QEMU/issues/1#issuecomment-8218772826) that all its successful M2 runs used a prepared NAND copy containing the Linux component LI. CPU3 stayed parked in its unprovisioned baseline. The team had yet to isolate a specific Linux event that enables the menu. The stock console is disabled, so serial silence alone cannot establish a boot failure.

## Evidence still needed

The [provenance question](https://github.com/WonderLantern/Z50II-QEMU/issues/1#issuecomment-8219003524) asks about authorized access to the three fixed components. The [M2 request](https://github.com/WonderLantern/Z50II-QEMU/issues/1#issuecomment-8219356530) asks an equipped lab to vary only the settings. The strongest useful result is a responsive MENU key followed by repeatable navigation across seven tabs. A successful settings comparison would still leave the need for a prepared NAND unresolved.

Share only public references and aggregate results. See the [privacy checklist](../PRIVACY.md).
