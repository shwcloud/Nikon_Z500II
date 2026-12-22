/* SPDX-License-Identifier: GPL-2.0-or-later
 * Self-resetting video fixture, not a model of the Nikon boot ROM.
 */
#include "z50ii_movie.c"
#include "system/reset.h"
#include "qapi/error.h"

typedef struct {
    CPUState *cpu;
    Stream source;
    Movie mux;
    MemoryRegion status;
    uint32_t epoch;
} AVLab;

static void av_reset(void *opaque)
{
    AVLab *s = opaque;
    cpu_reset(s->cpu);
    timer_del(s->source.timer);
    /* Leave the QEMU objects and RAM intact. Reset peripheral state only. */
    memset(&s->source.start, 0, sizeof(Stream) - offsetof(Stream, start));
    memset(&s->mux.frames, 0, sizeof(Movie) - offsetof(Movie, frames));
    s->epoch++;
}

static uint64_t av_read(void *opaque, hwaddr addr, unsigned size)
{
    AVLab *s = opaque;
    switch (addr) {
    case 0: return s->epoch;
    case 4: return timer_pending(s->source.timer);
    case 8: return s->mux.limit;
    case 12: return s->source.count;
    default: return 0;
    }
}

static const MemoryRegionOps av_ops = {
    .read = av_read,
    .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 4, .max_access_size = 4 },
};

static void av_init(MachineState *ms)
{
    AVLab *s = g_new0(AVLab, 1);
    MemoryRegion *sys = get_system_memory();
    Object *cpu = object_new(ms->cpu_type);
    if (ms->ram_size != 512 * MiB) {
        error_report("z50ii-lab-av requires 512 MiB");
        exit(EXIT_FAILURE);
    }
    memory_region_add_subregion(sys, 0x40000000, ms->ram);
    s->source.timer = timer_new_ns(QEMU_CLOCK_VIRTUAL, produce, &s->source);
    memory_region_init_io(&s->source.port, OBJECT(ms), &timed_ops, &s->source,
                          "av-queue", 0x1000);
    memory_region_init_io(&s->mux.io, OBJECT(ms), &movie_ops, &s->mux,
                          "av-layout", 0x1000);
    memory_region_init_io(&s->status, OBJECT(ms), &av_ops, s, "av-epoch", 0x1000);
    memory_region_add_subregion(sys, 0x10000000, &s->source.port);
    memory_region_add_subregion(sys, 0x10001000, &s->mux.io);
    memory_region_add_subregion(sys, 0x10002000, &s->status);
    object_property_set_uint(cpu, "rvbar", 0x40200000, &error_fatal);
    qdev_realize(DEVICE(cpu), NULL, &error_fatal);
    s->cpu = CPU(cpu);
    qemu_register_reset(av_reset, s);
}

static void av_class_init(MachineClass *mc)
{
    timed_class_init(mc);
    mc->desc = "Z50 II lab v4 (synthetic reset and A/V)";
    mc->init = av_init;
}

DEFINE_MACHINE_AARCH64("z50ii-lab-av", av_class_init)
