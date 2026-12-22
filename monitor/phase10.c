/* Guest for z50ii-lab-mov only. Input contains packet lengths, never images. */
#include <stdint.h>
#define DEVICE ((volatile uint32_t *)0x10001000UL)
#define REPORT ((volatile uint32_t *)0x40000000UL)
#define INPUT ((const uint32_t *)0x41000000UL)
#define POS ((uint32_t *)0x42000000UL)
#define GROUP ((uint32_t *)0x43000000UL)

__asm__(".text\n"
        "mov x9, #0x40800000\n"
        "mov sp, x9\n");

static inline __attribute__((noreturn)) void finish(unsigned code) {
    __asm__ volatile("dsb sy" ::: "memory");
    REPORT[0]=code;
    for (;;) __asm__ volatile("wfi");
}

void run(void) {
    unsigned count=INPUT[0], negative=INPUT[1], chunks=0;
    if (!count || count>4096 || negative>1) finish(1);
    DEVICE[0]=count;
    if (negative) {
        DEVICE[1]=0;           /* zero size */
        DEVICE[1]=UINT32_MAX;  /* arithmetic overflow */
        DEVICE[0]=count;       /* repeated setup */
        if (DEVICE[3]!=3 || DEVICE[0] || DEVICE[1]!=8) finish(2);
    }
    for (unsigned i=0;i<count;++i) {
        POS[i]=DEVICE[1];
        DEVICE[1]=INPUT[2+i];
        if (DEVICE[0]!=i+1 || DEVICE[9]!=(i+1)*1001) finish(3);
        if (DEVICE[2]) {
            if (chunks>=274 || DEVICE[4]!=chunks) finish(4);
            unsigned end=DEVICE[1];
            if (negative && !chunks) {
                DEVICE[1]=123;       /* full completion slot */
                DEVICE[2]=chunks+1;  /* wrong acknowledgment */
                if (DEVICE[3]!=5 || !DEVICE[2] || DEVICE[1]!=end) finish(5);
            }
            uint32_t *row=GROUP+6*chunks;
            row[0]=i+2-DEVICE[5];
            row[1]=DEVICE[5];
            row[2]=DEVICE[6];
            row[3]=DEVICE[7];
            row[4]=DEVICE[8];
            row[5]=end;
            DEVICE[2]=chunks++;
        }
    }
    if (negative) DEVICE[1]=123; /* push after the last sample */
    if (DEVICE[2] || DEVICE[3]!=(negative ? 6u : 0u) || DEVICE[4]!=chunks) finish(6);
    REPORT[1]=chunks;
    REPORT[2]=DEVICE[1];
    REPORT[3]=DEVICE[3];
    REPORT[4]=DEVICE[9];
    finish(10);
}
