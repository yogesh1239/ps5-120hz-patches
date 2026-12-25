/* Slow motion of The Last Guardian through the game's own clock: usage slow <text.bin> */
#define _GNU_SOURCE
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
static unsigned char*B,E[0x1000],H[0x1000];
int main(int c,char**v){ B=mmap(0,0x5c00000,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); FILE*f=fopen(v[1],"rb"); if(!f||!fread(B,1,0x1800000,f))return 1; *(void**)(B+0x59a1b40)=E;
 double S[]={.1,.15},F[]={30,60,90,110}; for(int s=0;s<2;s++)for(int k=0;k<4;k++){ memset(E,0,sizeof E); memset(H,0,sizeof H); *(void**)(E+0xb0)=H; *(float*)(E+0x188)=.05f; *(float*)(E+0x1b0)=*(float*)(E+0x1b4)=1; *(float*)(E+0x1b8)=S[s]; *(float*)(H+0x3a8)=1/30.f;
  double g=0; int z=0,n=0,run=0,mr=0; for(int i=0;i<3000;i++){ float d=1/F[k]; ((void(*)(void*,float,float))(B+0xd16480))(E,d,d); if(i<600)continue; float q=*(float*)(H+0x39c); g+=q; n++; if(q<=0){z++; if(++run>mr)mr=run;} else run=0; }
  printf("speed %.2f at %3g FPS: game speed %6.2f %% of wanted, pictures without any movement %5.1f %%, longest pause %d pictures\n",S[s],F[k],100*g/(n/F[k])/S[s],100.*z/n,mr); } }
