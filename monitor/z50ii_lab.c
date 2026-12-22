/* SPDX-License-Identifier: GPL-2.0-or-later
 * Synthetic functional fixture only. No Nikon register or boot protocol.
 * PTS are logical ticks, independent of host time and QEMU's virtual clock.
 */
#include "qemu/osdep.h"
#include "qapi/error.h"
#include "qemu/error-report.h"
#include "qemu/units.h"
#include "hw/arm/machines-qom.h"
#include "hw/core/cpu.h"
#include "target/arm/cpu-qom.h"
#include "system/address-spaces.h"

enum { SLOTS = 3 };
typedef struct {
    MemoryRegion port;
    unsigned width, bits, sent, retired, stalls, errors;
    uint8_t *ram;
} Lab;

static uint64_t lab_read(void *opaque, hwaddr addr, unsigned size)
{
    Lab *lab = opaque;
    switch (addr) {
    case 0: return lab->bits;
    case 4: return lab->sent;
    case 8: return lab->retired;
    case 12: return lab->stalls;
    case 16: return lab->errors;
    case 20: return lab->retired * 1001;
    case 24: return 30000;
    case 28: return 3840;
    case 32: return 2160;
    case 36: return lab->width;
    default: return 0;
    }
}

static void lab_write(void *opaque, hwaddr addr, uint64_t val, unsigned size)
{
    Lab *lab = opaque;
    unsigned length;

    if (addr == 36 && (val == 1280 || val == 3840) && !lab->sent) {
        lab->width = val;
    } else if (addr == 0 && (val == 12 || val == 14) && !lab->sent) {
        lab->bits = val;
    } else if (addr == 4 && lab->bits && val == lab->sent && lab->width
               && val < (lab->width == 1280 ? 60 : 6)) {
        if (lab->sent - lab->retired == SLOTS) {
            lab->stalls++;
            return;
        }
        /* Fixed windows within the private 512 MiB RAM. No guest pointers. */
        length = (lab->width * lab->bits / 8 + 16) * (lab->width * 9 / 16);
        memcpy(lab->ram + 128 * MiB + (val % SLOTS) * 16 * MiB,
               lab->ram + 16 * MiB + val * length, length);
        lab->sent++;
    } else if (addr == 8 && val == lab->retired && val < lab->sent) {
        lab->retired++;
    } else {
        lab->errors++;
    }
}

static const MemoryRegionOps lab_ops = {
    .read = lab_read,
    .write = lab_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 4, .max_access_size = 4 },
};

static void lab_init(MachineState *ms)
{
    Lab *lab = g_new0(Lab, 1);
    MemoryRegion *sys = get_system_memory();

    if (ms->ram_size != 512 * MiB) {
        error_report("z50ii-lab requires 512 MiB");
        exit(EXIT_FAILURE);
    }
    memory_region_add_subregion(sys, 0x40000000, ms->ram);
    lab->ram = memory_region_get_ram_ptr(ms->ram);
    memory_region_init_io(&lab->port, OBJECT(ms), &lab_ops, lab,
                          "synthetic-rggb", 0x1000);
    memory_region_add_subregion(sys, 0x10000000, &lab->port);
    cpu_create(ms->cpu_type);
}

static void lab_class_init(MachineClass *mc)
{
    mc->desc = "Z50 II video lab (synthetic RGGB, logical 30000/1001)";
    mc->init = lab_init;
    mc->default_cpu_type = ARM_CPU_TYPE_NAME("cortex-a53");
    mc->max_cpus = 1;
    mc->default_ram_size = 512 * MiB;
    mc->default_ram_id = "z50ii-lab.ram";
}

DEFINE_MACHINE_AARCH64("z50ii-lab", lab_class_init)
