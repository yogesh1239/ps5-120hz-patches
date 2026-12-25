// cc -O2 test_timing.c timing.s -Wl,-z,noexecstack -o /tmp/test_gr2 && /tmp/test_gr2
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <math.h>
uint64_t frame_us;
extern float scale(void);
extern int micros(void);
__asm__(".text\n.global resume_scale,resume_micros\nresume_scale: ret\n"
        "resume_micros: mov %esi,%eax\n ret\n");
int main(void) {
    const unsigned samples[]={0, 4100, 8333, 10000, 11111, 16667, 20833, 33333, 1500000, 8333};
    for (unsigned i=0;i<sizeof(samples)/sizeof(*samples);++i) {
        frame_us=samples[i];
        unsigned expected=!frame_us?16667:frame_us<8333?8333:frame_us>33333?33333:frame_us;
        int usec=micros();
        float dt=scale()/30.f;
        assert(usec==expected && fabs(dt-expected/1e6)<1e-8);
        printf("%u us -> %d us, %.7f seconds\n",samples[i],usec,dt);
    }
    double game=0, clock=0;
    for (int i=0; i<60000; ++i) {
        frame_us=samples[2+i%5];
        game+=scale()/30.f;
        clock+=frame_us/1e6;
    }
    assert(fabs(game-clock)<0.0001);
    printf("60000 variable frames, accumulated error %.3f ms\n",(game-clock)*1000);
}
