/* SPDX-License-Identifier: GPL-2.0-or-later
 * Keep the timed fixture intact. Add a separate test machine with an
 * event-driven movie layout device. No sensor, card or firmware access.
 */
#include "z50ii_timed.c"

typedef struct {
    MemoryRegion io;
    uint32_t frames, group, sequence, start, audio, samples, end;
    uint32_t limit, errors, ticks;
    bool pending;
} Movie;

static uint64_t movie_read(void *opaque, hwaddr addr, unsigned size)
{
    Movie *m = opaque;
    switch (addr) {
    case 0: return m->frames;
    case 4: return m->end;
    case 8: return m->pending;
    case 12: return m->errors;
    case 16: return m->sequence;
    case 20: return m->group;
    case 24: return m->start;
    case 28: return m->audio;
    case 32: return m->samples;
    case 36: return m->ticks;
    default: return 0;
    }
}

static void movie_write(void *opaque, hwaddr addr, uint64_t val, unsigned size)
{
    Movie *m = opaque;
    if (addr == 0 && !m->limit && val && val <= 4096) {
        m->limit = val;
        m->start = m->end = 8; /* measured prefix inside mdat */
    } else if (addr == 4 && !m->pending && m->frames < m->limit &&
               val && val + m->end + 24024ULL * 6 <= UINT32_MAX) {
        m->frames++;
        m->group++;
        m->ticks += 1001;
        m->end += val;
        if (m->group == 15 || m->frames == m->limit) {
            /* Local hypothesis: truncate a partial group to eight PCM samples. */
            m->samples = (m->group * 1001 / 5) * 8;
            m->audio = m->end;
            m->end += m->samples * 6;
            m->pending = true;
        }
    } else if (addr == 8 && m->pending && val == m->sequence) {
        m->sequence++;
        m->start = m->end;
        m->group = 0;
        m->pending = false;
    } else {
        m->errors++;
    }
}

static const MemoryRegionOps movie_ops = {
    .read = movie_read,
    .write = movie_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 4, .max_access_size = 4 },
};

static void movie_init(MachineState *ms)
{
    Movie *m = g_new0(Movie, 1);
    timed_init(ms);
    memory_region_init_io(&m->io, OBJECT(ms), &movie_ops, m, "movie-layout", 0x1000);
    memory_region_add_subregion(get_system_memory(), 0x10001000, &m->io);
}

static void movie_class_init(MachineClass *mc)
{
    timed_class_init(mc);
    mc->desc = "Z50 II lab v3 (synthetic movie layout)";
    mc->init = movie_init;
}

DEFINE_MACHINE_AARCH64("z50ii-lab-mov", movie_class_init)
