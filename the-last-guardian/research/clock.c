/* Runs The Last Guardian's own frame clock (0xd16480) with simulated frame times, original and with the one-byte change.
   gcc -O1 -o clock clock.c -lm && ./clock      needs text.bin (program offset 0) from img.py */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
static unsigned char *B; static double lastavg,lastend;
static double wave(int i,double t,double lo,double hi){ return 1/((lo+hi)/2+(hi-lo)/2*sin(t*.8)); }
static void run(const char*nm,double lo,double hi,int mode){
 for(int p=0;p<2;p++){ B[0xd16656]=p?0x8e:0xba;
  static unsigned char E[0x1000],H[0x1000]; memset(E,0,sizeof E); memset(H,0,sizeof H);
  *(void**)(B+0x59a1b40)=E; *(void**)(E+0xb0)=H; *(float*)(E+0x188)=.05f; *(float*)(E+0x1b0)=*(float*)(E+0x1b4)=*(float*)(E+0x1b8)=1; *(float*)(H+0x3a8)=1/30.f;
  double real=0,game=0,t=0,mn=9,mx=0,sq=0,catchup=0; int n=0; srand(1);
  for(int i=0;i<24000;i++){ double d= mode==0?1/lo : mode==1? 1/(lo+(hi-lo)*rand()/RAND_MAX) : mode==2? wave(i,t,lo,hi) : (i<12000?1/hi:1/lo); t+=d;
   ((void(*)(void*,float,float))(B+0xd16480))(E,(float)d,(float)d); double q=*(float*)(E+0x19c);
   if(mode==3){ if(i>=12000&&i<12000+(int)(2*lo)) catchup+=q/d/(int)(2*lo); }
   if(i<2000)continue; real+=d; game+=q; double s=q/d; mn=fmin(mn,s); mx=fmax(mx,s); sq+=(s-1)*(s-1); n++; }
  if(mode==3) printf("%-24s %-9s speed in the 2 s after the drop %6.1f %%\n",nm,p?"changed":"original",100*catchup);
  else printf("%-24s %-9s average %6.2f %%  single %3.0f..%3.0f %%  unevenness %4.1f %%  clock behind %6.1f ms\n",nm,p?"changed":"original",100*game/real,100*mn,100*mx,100*sqrt(sq/n),1e3**(float*)(E+0x1a4));
  lastavg=game/real; if(p&&mode!=3&&fabs(lastavg-1)>.002){puts("FAIL");exit(1);} } }
int main(){ B=mmap(0,0x5c00000,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); FILE*f=fopen("text.bin","rb"); if(!f||!fread(B,1,0x1800000,f))return 1;
 double F[]={30,40,48,55,59.94,65,75,85,90,95,100,105,110,114,116,117,118,119,119.88}; for(unsigned i=0;i<sizeof F/8;i++){char s[32];sprintf(s,"%g FPS",F[i]);run(s,F[i],F[i],0);}
 run("48-60 random",48,60,1); run("70-110 random",70,110,1); run("60-118 wave",60,118,2); run("long 118, then 60",60,118,3); run("long 118, then 90",90,118,3); puts("OK"); }
