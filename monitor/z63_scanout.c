/* Offline nikon-z63 simulation only. Test addresses in QEMU's private DRAM.
 * NV12 pictures and a separate Y10 exposure meter, both supplied by host.
 * No camera firmware, storage, interrupts, or boot services. */
#include <stdint.h>

enum { W = 640, H = 360, N = W * H };
#define RAM 0xa01000000ULL
#define REG(offset) (*(volatile uint32_t *)(0x15480000UL + (offset)))

typedef struct {
    uint8_t nv12[N + N / 2];
    uint16_t meter[N];
    uint8_t palette[8][3];
    uint32_t split, count;
} Picture;

static inline unsigned zone(unsigned y)
{
    return (y >= 52) + (y >= 205) + (y >= 410) + (y >= 614)
         + (y >= 768) + (y >= 921) + (y >= 1003);
}

static inline void address(unsigned offset, uintptr_t ptr)
{
    REG(offset) = (uint32_t)ptr;
    REG(offset + 4) = ptr >> 32;
}

__asm__(".text\n"
        "mov x9, #0xa00000000\n"
        "add sp, x9, #0x800, lsl #12\n");

static inline void present(const Picture *p, unsigned bank)
{
    uint8_t *pairs = (uint8_t *)(RAM + 0x10000000 + bank * 0x100000);
    uint8_t *alpha = pairs + 2 * N;
    for (unsigned i = 0; i < N; i += 2) {
        const uint8_t *a = p->palette[zone(p->meter[i])];
        const uint8_t *b = p->palette[zone(p->meter[i + 1])];
        pairs[2 * i] = a[0];
        pairs[2 * i + 1] = b[0];
        pairs[2 * i + 2] = (a[1] + b[1] + 1) >> 1;
        pairs[2 * i + 3] = (a[2] + b[2] + 1) >> 1;
        alpha[i] = alpha[i + 1] = (i % W < p->split) ? 0 : 255;
    }
    __asm__ volatile("dsb sy" ::: "memory");
    /* Only switch the video and overlay addresses after the previous fetch. */
    while (REG(0x2684)) {}
    REG(0x132c) = W;
    REG(0x1328) = H;
    REG(0x200) = 4;  /* NV12 direct input */
    REG(0x208) = W | (H << 16);
    address(0x210, (uintptr_t)p);
    address(0x230, (uintptr_t)p + N);
    REG(0x250) = REG(0x254) = W;
    REG(0x100) = 1;
    REG(0x2200) = 6; /* Y0 Y1 U V and separate alpha */
    REG(0x2204) = REG(0x2400) = W | (H << 16);
    address(0x2440, (uintptr_t)pairs);
    address(0x2500, (uintptr_t)alpha);
    REG(0x2580) = 2 * W;
    REG(0x25c0) = W;
    REG(0x2864) = 0x005a0040;
    REG(0x2868) = 0x00d2ea40;
    REG(0x286c) = 0x00007140;
    REG(0x2640) = 1;
    REG(0x2684) = 1;
    REG(0x1200) = 1;
}

void run(void)
{
    const Picture *pictures = (const Picture *)RAM;
    unsigned count = pictures->count;
    if (count <= 264) {
        for (unsigned i = 0; i < count; ++i) {
            present(&pictures[i], i & 1);
            /* The live output holds only its latest publication. Give the
             * host three refresh periods before advancing to a new image. */
            for (unsigned repeat = 0; repeat < 2 && count > 1; ++repeat) {
                while (REG(0x2684)) {}
                REG(0x2684) = 1;
            }
        }
    }
    for (;;) __asm__ volatile("wfi");
}
