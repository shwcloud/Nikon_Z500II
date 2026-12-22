/* Combined Bayer metering in the timed z50ii-lab v2 fixture. */
#include <stdint.h>
enum { W=640, H=360, N=W*H };
#define PORT ((volatile uint32_t *)0x10000000UL)
#define REPORT ((volatile uint32_t *)0x40000000UL)
#define CONFIG ((const uint32_t *)0x40100000UL)
#define SOURCE ((const uint8_t *)0x41000000UL)
#ifndef RING
#define RING ((uint8_t *)0x48000000UL)
#endif
#define PEAK ((uint16_t *)0x50000000UL)
#define LCD ((uint8_t *)0x58000000UL)

__asm__(".text\n"
        "mov x9, #0x40800000\n"
        "mov sp, x9\n");

static inline __attribute__((noreturn)) void finish(unsigned code) {
    __asm__ volatile("dsb sy" ::: "memory");
    REPORT[0]=code;
    for (;;) __asm__ volatile("wfi");
}

/* The first 32-bit word starts on a four-byte boundary. Only fetch another
 * word when the packed pair straddles the boundary. */
static inline unsigned pair(const uint32_t *row, unsigned pos, unsigned bits) {
    unsigned i=pos>>5, shift=pos&31;
    unsigned v=row[i]>>shift;
    if (shift>32-2*bits) v |= row[i+1]<<(32-shift);
    return v;
}

static inline __attribute__((always_inline)) void reduce(const uint8_t *raw,
        uint16_t *peak, uint8_t *lcd, unsigned bits, const uint16_t *scale) {
    unsigned stride=(3840*bits/8+16)/4, mask=(1u<<bits)-1;
    const uint8_t *palette=(const uint8_t *)(CONFIG+4);
    for (unsigned y=0; y<H; ++y) {
        const uint32_t *base=(const uint32_t *)raw + 6*y*stride;
        for (unsigned x=0; x<W; ++x) {
            unsigned hi=0;
            for (unsigned dy=0; dy<3; ++dy) {
                const uint32_t *row=base+2*dy*stride;
                for (unsigned dx=0; dx<3; ++dx) {
                    unsigned pos=(3*x+dx)*2*bits;
                    unsigned a=pair(row,pos,bits), b=pair(row+stride,pos,bits);
                    unsigned g=(((a>>bits)&mask)+(b&mask)+1)>>1;
                    unsigned v=218*scale[a&mask]+732*scale[g]+74*scale[(b>>bits)&mask];
                    if (v>hi) hi=v;
                }
            }
            /* Rounding the largest weighted sum gives the largest rounded luma. */
            unsigned code=(hi+512)>>10, i=y*W+x;
            unsigned z=(code>=52)+(code>=205)+(code>=410)+(code>=614)+
                       (code>=768)+(code>=921)+(code>=1003);
            peak[i]=code;
            for (unsigned c=0; c<3; ++c) lcd[3*i+c]=palette[3*z+c];
        }
    }
}

void run(void) {
    unsigned bits=CONFIG[0], copy=CONFIG[1], divisor=CONFIG[2], count=CONFIG[3];
    if ((bits!=12 && bits!=14) || copy>1 || !count || count>60 ||
        !divisor || divisor>8) finish(1);
    uint16_t scale[16384];
    unsigned mask=(1u<<bits)-1, bytes=(3840*bits/8+16)*2160;
    for (unsigned v=0; v<=mask; ++v) scale[v]=(v*1023+mask/2)/mask;
    /* Commit the benchmark output pages before starting the clock. */
    for (unsigned i=0; i<3*bytes*copy; i+=4096) ((volatile uint8_t *)RING)[i]=0;
    for (unsigned i=0; i<3*N*count; i+=4096) ((volatile uint8_t *)LCD)[i]=0;
    for (unsigned i=0; i<N*count; i+=2048) ((volatile uint16_t *)PEAK)[i]=0;
    unsigned done=0;
    PORT[1]=divisor;
    PORT[0]=count;
    for (;;) {
        unsigned generated=PORT[0], f=PORT[6];
        if (f==UINT32_MAX) {
            if (generated==count) break;
            continue;
        }
        if (f>=count || done>=count) finish(2);
        unsigned start=PORT[5];
        const uint8_t *input=SOURCE+(f%6)*bytes;
        if (copy) {
            uint64_t *dst=(uint64_t *)(RING+(done%3)*bytes);
            for (unsigned i=0; i<bytes/8; ++i) dst[i]=((const uint64_t *)input)[i];
            input=(const uint8_t *)dst;
        }
        __asm__ volatile("dsb sy" ::: "memory");
        REPORT[200+done]=PORT[5];
        if (bits==12) reduce(input,PEAK+N*done,LCD+3*N*done,12,scale);
        else reduce(input,PEAK+N*done,LCD+3*N*done,14,scale);
        __asm__ volatile("dsb sy" ::: "memory");
        PORT[2]=f;
        REPORT[8+3*done]=f;
        REPORT[9+3*done]=start;
        REPORT[10+3*done]=PORT[5];
        ++done;
    }
    for (unsigned i=0; i<6; ++i) REPORT[1+i]=PORT[i];
    if (PORT[4] || PORT[1]!=done || PORT[2]!=done) finish(3);
    finish(8);
}
