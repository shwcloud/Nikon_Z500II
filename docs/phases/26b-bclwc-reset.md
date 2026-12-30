# Phase 26B · BCLWC M4 reset order, warm reset, populated NAND, and unified 5-core check

[Research index](../PHASES.md) · [Phase 26 C1.03 overview](26-qemu.md) · [Current M2 test](26-m2-settings.md)

**Reordering the Z50 II (`ex2295`) M4 reset registration prevents duplicate startup and early SPI/DMA stalls.** This note summarizes offline diagnostics run on macOS arm64 (QEMU `10.2.4`) against BCLWC `3a2568f` and WonderLantern `c89f817` using standalone diagnostic guests and open GPL Linux `4.14.313-ts-aarch64` / BusyBox only. No Nikon `EG`, `EX`, `LOADER`, production `LI`, unit backups or camera hardware were used.

## 1. Root cause of duplicate M4 start and early SPI/DMA stall

In `hw/arm/nikon-z63-stm32.h`, `qemu_register_reset(z63_stm32_reset, m)` ran **before** `armv7m_load_kernel(...)`, whose generic reset clears `cs->halted`. For `m->key_z50ii`, moving that registration after `armv7m_load_kernel(...)` keeps the Cortex-M4 halted until CPU3 release while leaving other variants unchanged.

Across five diagnostic cold-boot cases transferring 128 16-bit words (`0x6500..0x657f`) over `SIO0 -> SPI1 -> DMA2 -> GPIOF -> DMA2 -> SPI4 -> SIO1`:

| Case | `DMA2_S0` (`CR` / `NDTR`) | `SPI1` (`CR1` / `CR2`) | M4 SRAM `0x20002000..0x200020ff` | Armed before M4 release? | Outcome |
| --- | --- | --- | --- | --- | --- |
| `upstream-early` (`3a2568f`) | `0x401` / `2` | `0x44` / `0x1` | `0x6500..0x657f` (128/128; `cur_m` stayed `0x20002002`) | Yes | Stall (`R03=2`, no Linux) |
| `spi-early` (un-armed DMA guard) | `0x401` / `2` | `0x44` / `0x1` | `0x6500..0x657f` (128/128; `cur_m` stayed `0x20002002`) | Yes | Stall (`R03=2`, no Linux) |
| `wake-reset-early` (resets DMA/SPI/NVIC/SysTick in `z63_wake_mcu_on_cpu` only) | `0x401` / `2` | `0x44` / `0x1` | `0x6501..0x657f, 0x0000` (`0x6500` dropped) | Yes | Stall (`R03=2`, no Linux) |
| `reordered` (reset order moved after `armv7m_load_kernel`) | `0x400` / `0` | `0x44` / `0x1` | Complete transfer + `SPI4` reply | No | **PASS** (1 M4 entry; Linux PID 1 up) |
| `upstream-late` (`3a2568f`, `1/32` s delay before `0x6500`) | `0x400` / `0` | `0x44` / `0x1` | Complete transfer + `SPI4` reply | Yes | PASS by timing only |

The `wake-reset-early` ablation confirms that clearing peripherals only inside `z63_wake_mcu_on_cpu` cannot recover from a premature M4 start because word `0x6500` is already consumed on the wire.

## 2. Warm reset (`SCB->AIRCR.SYSRESETREQ`)

On the reordered build with `m->key_z50ii` active, triggering `SCB->AIRCR = 0x05fa0004` stayed MCU-local (A53 stayed up; `released Z50II MCU` stayed `1`):

- **Post-frame:** on re-entry, `DMA2_S0` reset to `0x0`/`0x0`, while `SPI1` (`0x44`/`0x1`) and `SPI4` (`0x44`/`0x2`) stayed stale. A subsequent 256-byte frame (`0x7100..0x717f`, `MENU` pressed) passed.
- **Mid-transfer (`NDTR=254` before reset):** `DMA2_S0` reset to `0x0`/`0x0`, while `SPI1` (`0x44`/`0x1`) stayed stale. Sending a fresh 128-word frame (`0x7100..0x717f`, `MENU` pressed) passed. `SPIx enabled` did not re-log on reboot because `CR1.SPE` stayed set.

## 3. Unified 5-core boot and populated NAND cross-check

- **Unified cold boot (`1.67 s`):** on a single combined build (reset-order fix + SPI queue guard + RGBA stencil fix + 8-channel IPCU peer moved to CPU1), CPU0 read page 0 from a populated Cadence HPNFC NAND (`0x17800000`), copied open GPL Linux/DTB/initramfs from synthetic `SNOR_USER`, configured GICv3 UART + IPCU routing, and completed the 256-byte `SPI1`/`DMA2`/`GPIOF`/`DMA2`/`SPI4` exchange (`MENU` pressed) with a single M4 release; CPU3 booted `4.14.313-ts-aarch64` PID 1 and completed `3 × 8` IPCU mailbox batches against CPU1 (`IRQ=[3 3 3 3 3 3 3 3]`); CPU2 stayed parked. All three RGBA stencil checks passed against the combined board source. SDHCI (`0x17830000`) is absent in BCLWC `nikon-z63.c` and stays on the separate `pt1` lab board.
- **Populated NAND cross-check:** programming an open 3,636-page (`57/1024` blocks, `main + 24 B spare`) fixture through BCLWC's HPNFC controller matched byte-for-byte on DMA readback in both a fresh BCLWC process and WonderLantern's parent `nikon-z63` machine (`init` reported `57/1024` blocks). WonderLantern's `nikon-z502-c103` subclass still stopped at `requires mcu-image (524288 bytes)`.

## Limits and open task

Original Nikon menus, firmware execution, `EX` (`ex2295`) warm-reset behavior and whether `EX` checks `CR.EN=0` before reprogramming DMA remain untested here. Anyone with an authorized stock `EG`/`EX` pair can test the reset-order patch locally and report only pass/fail counts and whether `released Z50II MCU` occurs once, keeping all camera files private.
