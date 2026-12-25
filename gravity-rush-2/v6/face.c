// SPDX-License-Identifier: GPL-2.0-or-later
// Adapted from GR2port FacePictures::SampleAtKeys (6d0a82b).
// The temporary channels are per invocation, with no dependency on PC TLS.
#include <stdint.h>
typedef struct {
    void *joints, *constants;
    float *channels;
    void *unused;
    uint32_t *flags;
    void *more;
} Output;
extern void sample(float, const uint8_t*, const uint8_t*, Output*);
void face(float t,const uint8_t* anim,const uint8_t* skeleton,Output* out){
    sample(t,anim,skeleton,out);
    float rate=*(const float*)(anim+8);
    float keys=t*rate;
    unsigned count=*(const uint16_t*)(skeleton+0x12);
    if(!out->channels || !(rate>0) || !(keys>0) || count>512)return;
    float key=__builtin_floorf(keys+0.005f);
    if(key==keys)return;
    const uint8_t* offsets=skeleton+0x24;
    const uint32_t* names=(const uint32_t*)(offsets+*(const uint32_t*)offsets);
    unsigned ids[2], n=0;
    for(unsigned i=0;i<count && n<2;i++)
        if(names[i]==0xff184ed0 || names[i]==0x704d8642)ids[n++]=i;
    if(!n)return;
    _Alignas(32) float channels[512];
    Output at=*out;
    at.joints=0; at.channels=channels;
    for(unsigned i=0;i<n;i++)channels[ids[i]]=out->channels[ids[i]];
    sample(key/rate,anim,skeleton,&at);
    for(unsigned i=0;i<n;i++)out->channels[ids[i]]=channels[ids[i]];
}
