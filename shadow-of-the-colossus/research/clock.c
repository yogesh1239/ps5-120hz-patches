/* Runs the game's own frame clock (0x25ccc0) with simulated frame times, before and after the patch. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
#include "p.h"
static unsigned char *B; static double now; static float mx=0.1f,tol=0.5f; static int mu=1; static unsigned char fl=1;
static double timer(void*x){return now;}
static void load(const char*f,size_t at){FILE*h=fopen(f,"rb");size_t n=fread(B+at,1,0x1800000,h);(void)n;fclose(h);}
static void run(const char*nm,double lo,double hi,int n,int flag){
 double r=0,s[2][3]={{0}}; 
 for(int p=0;p<2;p++){ load("text.bin",0); if(p)for(unsigned i=0;i<sizeof P/sizeof*P;i++)memcpy(B+P[i].a,P[i].b,P[i].n);
  unsigned char j[12]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0}; void*t=timer; memcpy(j+2,&t,8); memcpy(B+0x324e0,j,12);
  *(void**)(B+0x2eecd10+0x60)=&mx; *(void**)(B+0x2eecde8+0x60)=&tol; fl=flag;
  static unsigned char g[256],e[0x4000]; memset(g,0,256); *(void**)(g+8)=e; *(void**)(e+0x28c8)=&fl; *(void**)(e+0x2990)=&mu; now=1; *(double*)(g+0x18)=now;
  srand(1); r=0; for(int i=0;i<=n;i++){ double f=1/(lo+(hi-lo)*rand()/RAND_MAX); now+=f; *(float*)(B+0x2eee7b0)=1/59.94f; *(float*)(g+0x2c)=0;
   ((void(*)(void*,int))(B+0x25ccc0))(g,0); if(!i)continue; double d=*(float*)(g+0x28); r+=f; s[p][0]+=d; s[p][1]+=*(float*)(B+0x2eee7b0); s[p][2]=fmax(s[p][2],fabs(d-f)); } }
 printf("%-22s original: game %6.2f%% physics %6.2f%% off by %5.2f ms | patched: game %6.2f%% physics %6.2f%% off by %.4f ms\n",nm,100*s[0][0]/r,100*s[0][1]/r,1e3*s[0][2],100*s[1][0]/r,100*s[1][1]/r,1e3*s[1][2]);
 if(fabs(s[1][0]/r-1)>.001||(lo>=30.01&&fabs(s[1][1]/r-1)>.001)){puts("FAIL");exit(1);} }
int main(){ B=mmap(0,0x3960000,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); load("text.bin",0); load("ro.bin",0x1604000);
 run("60 FPS",60,60,3600,1); run("75 FPS",75,75,4500,1); run("90 FPS",90,90,5400,1); run("120 FPS",120,120,7200,1); run("40 to 120, changing",40,120,6000,1); run("same, fixed step off",40,120,6000,0); run("20 FPS",20,20,1200,1); puts("OK"); }
