/* Start at the synthetic reset vector. All memory is disposable guest RAM. */
#include <stdint.h>
#define QUEUE ((volatile uint32_t *)0x10000000UL)
#define MOV ((volatile uint32_t *)0x10001000UL)
#define BOOT ((volatile uint32_t *)0x10002000UL)
#define RESULT ((volatile uint32_t *)0x40000000UL)
#define INPUT ((const uint32_t *)0x41000000UL)
#define OUTPUT ((volatile uint8_t *)0x48000000UL)
#define LIMIT (64u*1024u*1024u)
__asm__(".text\n"
        "mov x9, #0x40800000\n"
        "mov sp, x9\n");

static inline __attribute__((noreturn)) void finish(unsigned code) {
    __asm__ volatile("dsb sy" ::: "memory");
    RESULT[0]=code;
    for (;;) __asm__ volatile("wfi");
}

void run(void) {
    uint64_t el;
    __asm__ volatile("mrs %0, CurrentEL":"=r"(el));
    unsigned epoch=BOOT[0];
    RESULT[0]=0;
    RESULT[1]=epoch;
    RESULT[2]=el>>2;
    if (!epoch || BOOT[1] || BOOT[2] || BOOT[3] || QUEUE[0] || QUEUE[1] ||
        QUEUE[2] || QUEUE[3] || QUEUE[4] || QUEUE[6]!=UINT32_MAX) finish(1);
    for (unsigned j=0; j<10; ++j) if (MOV[j]) finish(2);
    unsigned count=INPUT[0], video=INPUT[1], audio=INPUT[2];
    if (count<16 || count>60 || video>LIMIT || audio>LIMIT ||
        video+audio+8>LIMIT) finish(3);
    const volatile uint8_t *src=(const volatile uint8_t *)(INPUT+3+count);
    const volatile uint8_t *pcm=src+video;
    unsigned v=0, a=0, cursor=8, group=0;
    for (unsigned k=0; k<8; ++k) OUTPUT[k]=0;
    MOV[0]=count;
    if (epoch==1) {
        /* Force simultaneous pending state with timer armed, then await reset. */
        QUEUE[1]=8;
        QUEUE[0]=60;
        while (!QUEUE[0]) { }
        for (unsigned j=0; j<15; ++j) MOV[1]=INPUT[3+j];
        RESULT[3]=MOV[2];
        RESULT[4]=QUEUE[1];
        RESULT[5]=BOOT[1];
        if (!MOV[2] || !BOOT[1] || !QUEUE[1]) finish(4);
        finish(101);
    }
    QUEUE[1]=1;
    QUEUE[0]=count;
    for (unsigned i=0; i<count; ++i) {
        while (QUEUE[6]==UINT32_MAX) {
            if (QUEUE[0]==count && QUEUE[6]==UINT32_MAX) finish(5);
        }
        if (QUEUE[6]!=i || MOV[1]!=cursor) finish(6);
        unsigned size=INPUT[3+i];
        if (!size || size>video-v) finish(7);
        MOV[1]=size;
        if (MOV[0]!=i+1 || MOV[3]) finish(8);
        for (unsigned j=0; j<size; ++j) OUTPUT[cursor++]=src[v++];
        if (MOV[2]) {
            unsigned samples=MOV[8], bytes=6*samples;
            if (MOV[7]!=cursor || bytes>audio-a || MOV[4]!=group || group>=4) finish(9);
            unsigned k=16+4*group;
            RESULT[k]=MOV[5]; RESULT[k+1]=MOV[6];
            RESULT[k+2]=samples; RESULT[k+3]=MOV[7];
            for (unsigned j=0; j<bytes; ++j) OUTPUT[cursor++]=pcm[a++];
            MOV[2]=group++;
        }
        QUEUE[2]=i;
    }
    if (MOV[1]!=cursor || MOV[2] || MOV[3] || MOV[4]!=group || v!=video ||
        a!=audio || QUEUE[2]!=count || QUEUE[4] || BOOT[1]) finish(10);
    RESULT[3]=cursor; RESULT[4]=group; RESULT[5]=MOV[9];
    RESULT[6]=QUEUE[2]; RESULT[7]=QUEUE[3];
    finish(111);
}
