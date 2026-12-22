// QEMU virt only. Three RGB planes per frame, 10 bits in LE16 words.
// The row pitch includes padding. Output is separate from the input.
#include <stdint.h>
#define W 640
#define H 360
#define COLS (W / 4)
#define BINS 128

typedef struct {
    uint32_t frames, pitch_words, enabled;
    uint16_t data[];
} Input;

typedef struct {
    uint16_t rgb[3][BINS][COLS];
} Parade;

static inline void finish(unsigned code)
{
    __asm__ volatile("dsb sy" ::: "memory");
    *(volatile uint32_t *)0x09000000 = code;
    for (;;) __asm__ volatile("wfi");
}

__asm__(".text\n"
        "mov x9, #0x40800000\n"
        "mov sp, x9\n");

void run(void)
{
    const Input *in = (const Input *)0x41000000;
    Parade *out = (Parade *)0x49000000;
    unsigned pitch = in->pitch_words;
    // 88 frames at maximum pitch occupy 124,692,480 bytes before header.
    if (pitch < W || pitch > 656 || !in->frames || in->frames > 88 || in->enabled > 1)
        finish('E');
    for (unsigned f = 0; f < in->frames; ++f) {
        for (unsigned c = 0; c < 3; ++c) {
            for (unsigned b = 0; b < BINS; ++b)
                for (unsigned col = 0; col < COLS; ++col)
                    out[f].rgb[c][b][col] = 0;
            if (!in->enabled) continue;
            for (unsigned y = 0; y < H; ++y) {
                const uint16_t *row = in->data + ((3 * f + c) * H + y) * pitch;
                for (unsigned x = 0; x < W; ++x) {
                    unsigned v = row[x];
                    if (v > 1023) finish('E');
                    out[f].rgb[c][v / 8][x / 4]++;
                }
            }
        }
    }
    finish('K');
}
