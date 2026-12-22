/* Freestanding test for QEMU virt only. All buffers live in synthetic RAM.
 * Input: header + Y'10 in little-endian 16-bit words, no row padding.
 * Output per frame: one byte per sample (zone 0..7, zebra flag bit 3)
 * followed by 128 rows of 160 density counters, low codes first. */
#include <stdint.h>

#define WIDTH 640
#define HEIGHT 360
#define PIXELS (WIDTH * HEIGHT)
#define COLS (WIDTH / 4)
#define BINS 128

typedef struct {
    uint32_t frames, threshold, enabled;
    uint16_t samples[];
} Input;

typedef struct {
    uint8_t mask[PIXELS];
    uint16_t density[BINS][COLS];
} Display;

static inline unsigned zone(unsigned y)
{
    return (y >= 52) + (y >= 205) + (y >= 410) + (y >= 614)
         + (y >= 768) + (y >= 921) + (y >= 1003);
}

static inline void finish(unsigned status)
{
    __asm__ volatile("dsb sy" ::: "memory");
    *(volatile uint32_t *)0x09000000 = status; /* virt PL011 */
    for (;;) __asm__ volatile("wfi");
}

// Entry first, then the only C function. No runtime, heap or external calls.
__asm__(".text\n"
        "mov x9, #0x40800000\n"
        "mov sp, x9\n");

void run(void)
{
    const Input *in = (const Input *)0x41000000;
    Display *out = (Display *)0x49000000;
    if (!in->frames || in->frames > 265 || in->threshold > 1023 || in->enabled > 1)
        finish('E');
    for (unsigned f = 0; f < in->frames; ++f) {
        for (unsigned y = 0; y < BINS; ++y)
            for (unsigned x = 0; x < COLS; ++x)
                out[f].density[y][x] = 0;
        for (unsigned i = 0; i < PIXELS; ++i) {
            unsigned y = in->samples[f * PIXELS + i];
            if (y > 1023) finish('E');
            out[f].mask[i] = in->enabled ? zone(y) | ((y >= in->threshold) << 3) : 0;
            if (in->enabled) out[f].density[y / 8][(i % WIDTH) / 4]++;
        }
    }
    finish('K');
}
