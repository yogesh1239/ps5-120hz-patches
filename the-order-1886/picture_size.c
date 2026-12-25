/* Calls the game's own picture size calculation natively. rt <eboot> */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#define B 0x10000000UL
int main(int c,char**v){ static unsigned char*d; FILE*f=fopen(v[1],"rb"); fseek(f,0,2); long z=ftell(f); rewind(f); d=malloc(z); if(fread(d,1,z,f)!=z)return 1;
 int n=*(uint16_t*)(d+0x18); unsigned char*e=d+0x20+n*32; uint64_t po=*(uint64_t*)(e+0x20);
 if(mmap((void*)B,0x1800000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0)!=(void*)B)return 2;
 for(int i=0;i<n;i++){uint64_t*s=(uint64_t*)(d+0x20+i*32); if(!(s[0]&0x800))continue; unsigned char*p=e+po+(s[0]>>20&0xfff)*56; if(*(uint32_t*)p!=1)continue; memcpy((void*)(B+*(uint64_t*)(p+16)),d+s[1],*(uint64_t*)(p+32));}
 unsigned char*st=mmap(0,4096,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 for(uint64_t a=0x1669000;a<0x166b928;a+=8)if(!*(uint64_t*)(B+a))*(uint64_t*)(B+a)=(uint64_t)st;
 int S[][4]={{1920,1080,0,0},{3840,2160,0,0},{2560,1440,0,0},{1920,800,1,0},{3840,1600,1,0},{3840,2160,1,0},{2560,1440,1,0},{1920,1080,1,0},{3840,1600,2,0},{3840,2160,2,0},{2560,1440,2,0}};
 uint32_t F[]={0xf2e00a,0xfac00c,0xfac00a}; const char*N[]={"screen","8 byte","4 byte"};
 for(int neo=0;neo<2;neo++){ unsigned char m[]={0xb8,neo,0,0,0,0xc3,0,0}; memcpy(st,m,8);
  for(int i=0;i<11;i++){ uint32_t t=0,rt[16]={0},x=F[S[i][2]]; ((int(*)(void*,int,uint32_t,int))(B+0x593a0))(&t,S[i][2]?10:1,x,1);
   uint64_t r=((uint64_t(*)(void*,int,int,int,uint32_t,uint32_t,long,long,void*,void*))(B+0xfe10))(rt,S[i][0],S[i][1],1,x,t,0,0,0,0);
   int p=((rt[1]&0x7ff)+1)*8; uint32_t s=rt[2]&0x3fffff; printf("neo %d %dx%d %s tile %u size %lx align %lx pitch %d slice %x rows %d\n",neo,S[i][0],S[i][1],N[S[i][2]],t,r&0xffffffff,r>>32,p,s,p?(s+1)*64/p:0);}}
 return 0;}
