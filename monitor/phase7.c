/* Freestanding guest for z50ii-lab. All addresses belong to this fixture. */
#include <stdint.h>

#define PORT ((volatile uint32_t *)0x10000000UL)
#define STATUS ((volatile uint32_t *)0x40000000UL)
#define CONFIG ((const uint32_t *)0x40100000UL)

__asm__(".text\n"
        "mov x9, #0x40800000\n"
        "mov sp, x9\n");

static inline unsigned sample(const volatile uint8_t *line, unsigned x, unsigned bits) {
    unsigned bit = x*bits;
    const volatile uint8_t *p = line + (bit >> 3);
    unsigned v = p[0] | (p[1]<<8) | (p[2]<<16);
    return (v >> (bit&7)) & ((1u<<bits)-1);
}

static inline unsigned clamp(int x) {
    return x < 0 ? 0 : x > 1023 ? 1023 : (unsigned)x;
}

static inline unsigned zone(unsigned y) {
    return (y>=52)+(y>=205)+(y>=410)+(y>=614)+(y>=768)+(y>=921)+(y>=1003);
}

static inline __attribute__((noreturn)) void finish(unsigned code) {
    __asm__ volatile("dsb sy" ::: "memory");
    STATUS[0] = code;
    for (;;) __asm__ volatile("wfi");
}

void run(void) {
    unsigned bits = CONFIG[0], frames = CONFIG[1], monitor = CONFIG[2];
    unsigned scale = CONFIG[3];
    const uint8_t *palette = (const uint8_t *)(CONFIG+4);
    if (scale!=1 && scale!=3) finish(1);
    unsigned W = 640*scale, H = 360*scale, N = W*H;
    if ((bits!=12 && bits!=14) || frames<4 || frames>(scale==1 ? 60 : 6) || monitor>3 || (monitor==3 && scale!=3))
        finish(1);
    unsigned stride = 2*W*bits/8+16, bytes = 2*H*stride, max = (1u<<bits)-1;
    PORT[9] = 2*W;
    PORT[0] = bits;
    if (PORT[9]!=2*W || PORT[0]!=bits || PORT[6]!=30000 || PORT[7]!=3840 || PORT[8]!=2160)
        finish(2);
    for (unsigned i=0; i<4; ++i) PORT[1] = i;  /* fourth must stall */
    if (PORT[1]!=3 || PORT[3]!=1) finish(3);

    for (unsigned f=0; f<frames; ++f) {
        if (PORT[2]!=f || PORT[1]<=f || PORT[5]!=f*1001) finish(4);
        const volatile uint64_t *slot = (const volatile uint64_t *)
            (0x48000000UL + (f%3)*0x1000000UL);
        uint64_t *saved = (uint64_t *)(0x4b000000UL + f*bytes);
        for (unsigned i=0; i<bytes/8; ++i) saved[i] = slot[i];
        /* Release the slot before any color processing. */
        __asm__ volatile("dsb sy" ::: "memory");
        PORT[2] = f;
        if (f+3 < frames) PORT[1] = f+3;
        STATUS[f+1] = PORT[5];
        uint16_t *out = (uint16_t *)0x52000000UL + f*2*N;
        /* Mode 3 samples the central cell of each 3x3 group for the LCD.
         * The saved Bayer plane stays full resolution. No 4:2:2 in this mode. */
        unsigned step = monitor==3 ? 3 : 1;
        uint8_t *lcd = (uint8_t *)0x56000000UL + f*3*(N/(step*step));
        unsigned pixel = 0;
        for (unsigned y=step/2; y<H; y+=step) {
            const uint8_t *top = (const uint8_t *)saved + 2*y*stride;
            const uint8_t *bottom = top + stride;
            int u=0, v=0;
            for (unsigned x=step/2; x<W; x+=step) {
                unsigned i = pixel++;
                unsigned g0 = sample(top,2*x+1,bits), g1 = sample(bottom,2*x,bits);
                int r = (sample(top,2*x,bits)*1023+max/2)/max;
                int g = (((g0+g1+1)/2)*1023+max/2)/max;
                int b = (sample(bottom,2*x+1,bits)*1023+max/2)/max;
                unsigned luma = (218*r+732*g+74*b+512)>>10;
                if (monitor!=3) {
                    out[2*i] = luma;
                    u += -117*r-395*g+512*b;
                    v += 512*r-465*g-47*b;
                    if (x&1) {
                        out[2*i-1] = clamp(512+((u+1024)>>11));
                        out[2*i+1] = clamp(512+((v+1024)>>11));
                        u=v=0;
                    }
                }
                if (monitor==1) {
                    lcd[3*i] = (r*255+511)/1023;
                    lcd[3*i+1] = (g*255+511)/1023;
                    lcd[3*i+2] = (b*255+511)/1023;
                } else if (monitor>=2) {
                    unsigned j = 3*zone(luma);
                    for (unsigned k=0; k<3; ++k) lcd[3*i+k] = palette[j+k];
                }
            }
        }
    }
    if (PORT[4] || PORT[3]!=1 || PORT[1]!=frames || PORT[2]!=frames) finish(5);
    finish(7);
}
