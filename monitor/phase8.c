/* Freestanding guest for the timed z50ii-lab build only. */
#include <stdint.h>
enum { W=640, H=360, N=W*H };
enum { CENTER, PEAK, PLANE, LOG_OFF, LOG_ON };
#define PORT ((volatile uint32_t *)0x10000000UL)
#define REPORT ((volatile uint32_t *)0x40000000UL)
#define SOURCE ((const uint8_t *)0x41000000UL)
#define SAVED ((uint8_t *)0x48000000UL)
#define LCD ((uint8_t *)0x58000000UL)

typedef struct {
    uint32_t mode, bits, count, divisor, delay, reserved;
    int64_t edges[1023];
    int32_t linear[1024], matrix[3][3];
    uint8_t palette[8][3];
#ifdef INDEXED_LOG
    uint16_t first[26*256];
#endif
} Settings;
#define CFG ((const Settings *)0x40100000UL)

__asm__(".text\n"
        "mov x9, #0x40800000\n"
        "mov sp, x9\n");

static inline __attribute__((noreturn)) void finish(unsigned code) {
    __asm__ volatile("dsb sy" ::: "memory");
    REPORT[0] = code;
    for (;;) __asm__ volatile("wfi");
}

static inline unsigned sample(const volatile uint8_t *line, unsigned x, unsigned bits) {
    unsigned bit = x*bits;
    const volatile uint8_t *p = line + (bit>>3);
    unsigned v = p[0] | (p[1]<<8) | (p[2]<<16);
    return (v>>(bit&7)) & ((1u<<bits)-1);
}

static inline unsigned meter(const uint8_t *raw, unsigned x, unsigned y,
                             unsigned bits, unsigned stride) {
    const uint8_t *top = raw+2*y*stride, *bottom = top+stride;
    unsigned max = (1u<<bits)-1;
    unsigned green = (sample(top,2*x+1,bits)+sample(bottom,2*x,bits)+1)/2;
    unsigned r = (sample(top,2*x,bits)*1023+max/2)/max;
    unsigned g = (green*1023+max/2)/max;
    unsigned b = (sample(bottom,2*x+1,bits)*1023+max/2)/max;
    return (218*r+732*g+74*b+512)>>10;
}

static inline void paint(uint8_t *pixel, unsigned y) {
    unsigned zone = (y>=52)+(y>=205)+(y>=410)+(y>=614)+(y>=768)+(y>=921)+(y>=1003);
    for (unsigned c=0; c<3; ++c) pixel[c]=CFG->palette[zone][c];
}

static inline void convert(const uint16_t *rgb, uint16_t *out) {
    int32_t r=CFG->linear[rgb[0]], g=CFG->linear[rgb[1]], b=CFG->linear[rgb[2]];
    for (unsigned c=0; c<3; ++c) {
        const int32_t *m=CFG->matrix[c];
        int64_t value=((int64_t)r*m[0]+(int64_t)g*m[1]+(int64_t)b*m[2]+(1LL<<25))>>26;
#ifdef INDEXED_LOG
        /* Bucket by exponent and the top nine bits of biased Q26. The table
         * gives the code at the lower edge, then exact thresholds resolve ties. */
        uint64_t u=(uint64_t)(value+(1LL<<20));
        if (u<256 || u>=(1ULL<<34)) finish(4);
        unsigned shift=55-__builtin_clzll(u);
        unsigned lo=CFG->first[shift*256+(u>>shift)-256];
        while (lo<1023 && value>=CFG->edges[lo]) ++lo;
#else
        unsigned lo=0, hi=1023;
        while (lo<hi) {
            unsigned mid=(lo+hi)/2;
            if (value>=CFG->edges[mid]) lo=mid+1;
            else hi=mid;
        }
#endif
        out[c]=lo;
    }
}

void run(void) {
    unsigned mode=CFG->mode, bits=CFG->bits, count=CFG->count;
    if (mode>LOG_ON || (bits!=12 && bits!=14) || !count ||
        count>(mode>=LOG_OFF ? 60u : 18u) || !CFG->divisor || CFG->divisor>8 ||
        CFG->delay>1000000) finish(1);
    unsigned stride=3840*bits/8+16, bytes=2160*stride;
    unsigned done=0;
    PORT[1]=CFG->divisor;
    PORT[0]=count;
    while (PORT[5]<CFG->delay) { }
    for (;;) {
        unsigned generated=PORT[0], f=PORT[6];
        if (f==UINT32_MAX) {
            if (generated==count) break;
            continue;
        }
        if (f>=count || done>=count) finish(2);
        unsigned start=PORT[5];
        uint8_t *lcd=LCD+3*N*done;
        if (mode>=LOG_OFF) {
            const uint16_t *data=(const uint16_t *)SOURCE+4*N*f;
            uint16_t *out=(uint16_t *)SAVED+3*N*done;
            for (unsigned i=0; i<N; ++i) {
                convert(data+3*i,out+3*i);
                if (mode==LOG_ON) paint(lcd+3*i,data[3*N+i]);
            }
        } else {
            const uint16_t *plane=(const uint16_t *)SOURCE+9*N*(f%6);
            uint8_t *copy=SAVED+bytes*done;
            if (mode!=PLANE) {
                const uint64_t *src=(const uint64_t *)(SOURCE+bytes*(f%6));
                for (unsigned i=0; i<bytes/8; ++i) ((uint64_t *)copy)[i]=src[i];
            }
            for (unsigned y=0; y<H; ++y) {
                for (unsigned x=0; x<W; ++x) {
                    unsigned peak=0;
                    if (mode==CENTER) {
                        peak=meter(copy,3*x+1,3*y+1,bits,stride);
                    } else {
                        for (unsigned dy=0; dy<3; ++dy) {
                            for (unsigned dx=0; dx<3; ++dx) {
                                unsigned xx=3*x+dx, yy=3*y+dy;
                                unsigned v = mode==PLANE ? plane[yy*3*W+xx] :
                                             meter(copy,xx,yy,bits,stride);
                                if (v>peak) peak=v;
                            }
                        }
                    }
                    paint(lcd+3*(y*W+x),peak);
                }
            }
        }
        __asm__ volatile("dsb sy" ::: "memory");
        PORT[2]=f;
        REPORT[8+3*done]=f;
        REPORT[9+3*done]=start;
        REPORT[10+3*done]=PORT[5];
        ++done;
    }
    for (unsigned i=0; i<6; ++i) REPORT[i+1]=PORT[i];
    if (PORT[4] || done!=PORT[1] || done!=PORT[2]) finish(3);
    finish(8);
}
