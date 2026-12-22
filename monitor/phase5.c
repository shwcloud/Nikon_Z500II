/* Synthetic nikon-z63 guest. All memory belongs to the emulator.
 * Full-range N-Log RGB10 -> scene-linear Rec.2020 -> RWG -> Log3G10.
 * The host supplies sampled curves, matrix coefficients and meter data.
 * The framebuffer and RGB10 result are independent. */
#include <stdint.h>
enum { W=640, H=360, N=W*H, FP=26 };
#define REG(off) (*(volatile uint32_t *)(0x15480000UL + (off)))
typedef struct {
    int64_t boundaries[1023];
    int32_t linear[1024], matrix[3][3];
    uint8_t palette[8][3];
    uint32_t enabled;
    uint16_t rgb[N][3], meter[N];
} Input;

__asm__(".text\n"
        "mov x9, #0xa00000000\n"
        "add sp, x9, #0x800, lsl #12\n");

static inline unsigned encode(const Input *p, int64_t value)
{
    unsigned low=0, high=1023;
    while (low < high) {
        unsigned mid = (low + high) / 2;
        if (value >= p->boundaries[mid]) low = mid+1;
        else high = mid;
    }
    return low;
}

void run(void)
{
    const Input *p = (const Input *)0xa01000000ULL;
    uint16_t (*out)[3] = (uint16_t (*)[3])0xa11000000ULL;
    uint8_t (*lcd)[4] = (uint8_t (*)[4])0xa11200000ULL;
    uint16_t *wave = (uint16_t *)0xa11300000ULL;
    for (unsigned i=0; i<64*W; i++) wave[i]=0;
    for (unsigned i=0; i<N; i++) {
        int32_t r=p->linear[p->rgb[i][0]], g=p->linear[p->rgb[i][1]], b=p->linear[p->rgb[i][2]];
        unsigned y=p->meter[i], x=i%W;
        unsigned k=(y>=52)+(y>=205)+(y>=410)+(y>=614)+(y>=768)+(y>=921)+(y>=1003);
        wave[(63-(y>>4))*W+x]++;
        for (unsigned c=0; c<3; c++) {
            const int32_t *m=p->matrix[c];
            int64_t value=(int64_t)r*m[0]+(int64_t)g*m[1]+(int64_t)b*m[2];
            unsigned code=encode(p,(value+(1LL<<(FP-1)))>>FP);
            out[i][c]=code;
            unsigned v=(code*255+511)/1023;
            if (p->enabled) {
                if (x>=W/2) v=p->palette[k][c];
                if (y>=921 && ((x+i/W)&7)<4) v=255;
            }
            lcd[i][c]=v;
        }
        lcd[i][3]=255;
    }
    if (p->enabled) {
        for (unsigned i=0; i<64*W; i++) {
            unsigned t=wave[i], j=N-64*W+i;
            unsigned level=t>10 ? 255 : 75+t*18;
            lcd[j][0]=t ? level/3 : 10;
            lcd[j][1]=t ? level : (i/W%16==0 ? 51 : 19);
            lcd[j][2]=t ? level*4/5 : 26;
        }
    }
    __asm__ volatile("dsb sy" ::: "memory");
    REG(0x132c)=W; REG(0x1328)=H;
    REG(0x2200)=0;
    REG(0x2204)=REG(0x2400)=W|(H<<16);
    REG(0x2440)=(uint32_t)(uintptr_t)lcd;
    REG(0x2444)=(uintptr_t)lcd>>32;
    REG(0x2580)=W*4;
    REG(0x2640)=1; REG(0x2684)=1; REG(0x1200)=1;
    for (;;) __asm__ volatile("wfi");
}
