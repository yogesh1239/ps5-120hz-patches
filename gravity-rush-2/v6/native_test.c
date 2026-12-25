// Synthetic inputs for local PS5 hook code. No game binary is executed.
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef float vector __attribute__((vector_size(16)));
extern vector rotate(vector);
extern float eye(float);
extern int budget(void);
extern float frame;
typedef struct { void *joints,*constants; float *channels; void *unused; uint32_t *flags; void *more; } Output;
extern void face(float,const uint8_t*,const uint8_t*,Output*);
int calls;
void sample(float t,const uint8_t* a,const uint8_t* s,Output* o){
    ++calls;
    for(int i=0;i<4;i++) o->channels[i]=i+t;
}
static void check(float x,float y){assert(fabsf(x-y)<0.00001f);}
int main(void){
    for(int fps=30;fps<=120;fps++){
        frame=30.0f/fps;
        float k=powf(0.9f,frame);
        vector r=rotate((vector){1,2,3,4});
        check(r[0],1);check(r[1],k*2);check(r[2],(1-k)*3);check(r[3],k*4);
        check(eye(0.2f),0.2f*frame/(0.8f+0.2f*frame));
        assert(budget()==(int)(33330.0f*frame));
    }
    uint8_t a[32]={0},s[128]={0};
    float hz=30;
    memcpy(a+8,&hz,4);
    s[0x12]=4;s[0x24]=4;
    uint32_t names[]={1,0xff184ed0,0x704d8642,2};
    memcpy(s+0x28,names,sizeof names);
    float x[4];
    Output out={.channels=x};
    face(.05f,a,s,&out);
    assert(calls==2);
    check(x[0],.05f);check(x[1],1+1.f/30);check(x[2],2+1.f/30);check(x[3],3.05f);
    face(.1f,a,s,&out);assert(calls==3);
    puts("PASS: 91 frame rates, rotation lanes, camera follow, job budget and face channels");
}
