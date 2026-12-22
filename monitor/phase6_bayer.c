/* Synthetic RGGB measurement for QEMU nikon-z63 only. No firmware or sensor.
 * Each row is packed low bits first with 16 extra bytes for stride tests.
 * Mode 0 keeps linear RGB. Modes 1 and 2 test 10-bit 4:2:2 with identical
 * weights and no transfer curve, either directly or through 8-bit RGB. */
#include <stdint.h>
enum { W=640, H=360, N=W*H };
#define REG(off) (*(volatile uint32_t *)(0x15480000UL+(off)))

__asm__(".text\n"
        "mov x9, #0xa00000000\n"
        "add sp, x9, #0x800, lsl #12\n");

static inline unsigned sample(const volatile uint8_t *line, unsigned x, unsigned bits) {
    unsigned bit=x*bits;
    const volatile uint8_t *p=line+(bit>>3);
    unsigned v=p[0]|(p[1]<<8)|(p[2]<<16);
    return (v>>(bit&7))&((1u<<bits)-1);
}
static inline unsigned convert(unsigned v, unsigned max, unsigned mode) {
    if (mode==2) return (((v*255+max/2)/max)*1023+127)/255;
    return (v*1023+max/2)/max;
}
static inline unsigned clamp(int x) {
    return x<0 ? 0 : x>1023 ? 1023 : (unsigned)x;
}

void run(void) {
    const uint32_t *in=(const uint32_t *)0xa01000000ULL;
    const uint8_t *raw=(const uint8_t *)(in+2);
    uint16_t *out=(uint16_t *)0xa11000000ULL;
    uint8_t *lcd=(uint8_t *)0xa11200000ULL;
    unsigned bits=in[0], mode=in[1];
    if ((bits!=12 && bits!=14) || mode>2)
        for (;;) __asm__ volatile("wfi");
    unsigned max=(1u<<bits)-1, stride=2*W*bits/8+16;
    for (unsigned y=0; y<H; ++y) {
        const uint8_t *top=raw+2*y*stride, *bottom=top+stride;
        int u=0, v=0;
        for (unsigned x=0; x<W; ++x) {
            unsigned i=y*W+x;
            unsigned r=sample(top,2*x,bits), b=sample(bottom,2*x+1,bits);
            unsigned g=(sample(top,2*x+1,bits)+sample(bottom,2*x,bits)+1)/2;
            if (!mode) {
                out[3*i]=r; out[3*i+1]=g; out[3*i+2]=b;
            }
            int a=convert(r,max,mode), d=convert(g,max,mode), e=convert(b,max,mode);
            if (mode) {
                out[2*i]=(218*a+732*d+74*e+512)>>10;
                u+=-117*a-395*d+512*e;
                v+=512*a-465*d-47*e;
                if (x&1) {
                    out[2*i-1]=clamp(512+((u+1024)>>11));
                    out[2*i+1]=clamp(512+((v+1024)>>11));
                    u=v=0;
                }
            }
            lcd[4*i]=(a*255+511)/1023;
            lcd[4*i+1]=(d*255+511)/1023;
            lcd[4*i+2]=(e*255+511)/1023;
            lcd[4*i+3]=255;
        }
    }
    __asm__ volatile("dsb sy" ::: "memory");
    REG(0x132c)=W; REG(0x1328)=H; REG(0x2200)=0;
    REG(0x2204)=REG(0x2400)=W|(H<<16);
    REG(0x2440)=(uint32_t)(uintptr_t)lcd; REG(0x2444)=(uintptr_t)lcd>>32;
    REG(0x2580)=4*W; REG(0x2640)=1; REG(0x2684)=1; REG(0x1200)=1;
    for (;;) __asm__ volatile("wfi");
}
