/* SPDX-License-Identifier: GPL-2.0-or-later
 * z50ii-lab v2. A timed queue of descriptors for immutable test frames.
 * No hardware DMA, Nikon registers, firmware or sensor timing model.
 */
#include "qemu/osdep.h"
#include "qemu/error-report.h"
#include "qemu/units.h"
#include "qemu/timer.h"
#include "hw/arm/machines-qom.h"
#include "hw/core/cpu.h"
#include "target/arm/cpu-qom.h"
#include "system/address-spaces.h"

enum { DEPTH = 3 };
typedef struct {
    MemoryRegion port;
    QEMUTimer *timer;
    int64_t start;
    uint32_t ids[DEPTH], count, divisor, generated, accepted, retired, peak, errors;
} Stream;

static int64_t due(Stream *s)
{
    return s->start + (int64_t)s->generated * s->divisor * 1001 * 1000000000 / 30000;
}

static void produce(void *opaque)
{
    Stream *s = opaque;
    /* Preserve nominal deadlines even if the callback itself arrives late. */
    int64_t now = qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);
    while (s->generated < s->count && due(s) <= now) {
        if (s->accepted - s->retired < DEPTH) {
            s->ids[s->accepted++ % DEPTH] = s->generated;
            s->peak = MAX(s->peak, s->accepted - s->retired);
        }
        s->generated++; /* Drop the newest on overflow. Never overwrite a live ID. */
    }
    if (s->generated < s->count) {
        timer_mod_ns(s->timer, due(s));
    }
}

static uint64_t timed_read(void *opaque, hwaddr addr, unsigned size)
{
    Stream *s = opaque;
    switch (addr) {
    case 0: return s->generated;
    case 4: return s->accepted;
    case 8: return s->retired;
    case 12: return s->peak;
    case 16: return s->errors;
    case 20: return (qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) - s->start) / 1000;
    case 24: return s->accepted == s->retired ? UINT32_MAX : s->ids[s->retired % DEPTH];
    default: return 0;
    }
}

static void timed_write(void *opaque, hwaddr addr, uint64_t val, unsigned size)
{
    Stream *s = opaque;
    if (addr == 4 && !s->count && val >= 1 && val <= 8) {
        s->divisor = val;
    } else if (addr == 0 && !s->count && s->divisor && val > 0 && val <= 60) {
        s->count = val;
        s->start = qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);
        timer_mod_ns(s->timer, s->start);
    } else if (addr == 8 && s->retired < s->accepted &&
               s->ids[s->retired % DEPTH] == val) {
        s->retired++;
    } else {
        s->errors++;
    }
}

static const MemoryRegionOps timed_ops = {
    .read = timed_read,
    .write = timed_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 4, .max_access_size = 4 },
};

static void timed_init(MachineState *ms)
{
    Stream *s = g_new0(Stream, 1);
    MemoryRegion *sys = get_system_memory();
    if (ms->ram_size != 512 * MiB) {
        error_report("z50ii-lab requires 512 MiB");
        exit(EXIT_FAILURE);
    }
    memory_region_add_subregion(sys, 0x40000000, ms->ram);
    s->timer = timer_new_ns(QEMU_CLOCK_VIRTUAL, produce, s);
    memory_region_init_io(&s->port, OBJECT(ms), &timed_ops, s, "timed-queue", 0x1000);
    memory_region_add_subregion(sys, 0x10000000, &s->port);
    cpu_create(ms->cpu_type);
}

static void timed_class_init(MachineClass *mc)
{
    mc->desc = "Z50 II video lab v2 (timed descriptors, synthetic)";
    mc->init = timed_init;
    mc->default_cpu_type = ARM_CPU_TYPE_NAME("cortex-a53");
    mc->max_cpus = 1;
    mc->default_ram_size = 512 * MiB;
    mc->default_ram_id = "z50ii-lab.ram";
}

DEFINE_MACHINE_AARCH64("z50ii-lab", timed_class_init)
