/* Runs the added fixes of The Last Guardian natively (text4.bin from fix4.py). */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
static unsigned char*B; static float mypow(float a,float b){return powf(a,b);}
static void hook(long a,void*f){ unsigned char c[12]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0}; memcpy(c+2,&f,8); memcpy(B+a,c,12); }
#define CL "rax","rbx","rcx","rdx","rsi","rdi","r8","r9","r10","r11","r12","r13","xmm0","xmm1","xmm2","xmm3","xmm4","xmm5","xmm6","xmm7","memory","cc"
unsigned char FR[0x400] __attribute__((aligned(64)));
static float height(float k,float dt,int*keep){ float r,a0=5,a4=7; void*f=B+0xeb89e1; *(float*)(FR+0xd0)=dt; *(float*)(FR+0xb0)=3;
 __asm__ volatile("vmovss %3,%%xmm1\n vmovss %4,%%xmm0\n vmovss %5,%%xmm4\n mov %6,%%rbx\n mov %%rsp,%%r12\n lea FR(%%rip),%%rsp\n call *%%rbx\n mov %%r12,%%rsp\n vmovss %%xmm1,%0\n vmovss %%xmm0,%1\n vmovss %%xmm4,%2\n":"=m"(r),"+m"(a0),"+m"(a4):"m"(k),"m"(a0),"m"(a4),"m"(f):CL); *keep=a0==5&&a4==7; return r; }
unsigned char SB[0x2000] __attribute__((aligned(64)));
static void frame(void*f,void*rbpv,void*r13v,unsigned*eax,unsigned*ecx,unsigned*edx){ unsigned a=*eax,c=*ecx,d=*edx; void*args[3]={f,rbpv,r13v};
 __asm__ volatile("lea %3,%%r12\n mov %0,%%eax\n mov %1,%%ecx\n mov %2,%%edx\n push %%rbp\n mov 16(%%r12),%%r13\n mov 8(%%r12),%%rbp\n call *(%%r12)\n pop %%rbp\n mov %%eax,%%ebx\n mov %%ebx,%0\n mov %%ecx,%1\n mov %%edx,%2\n":"+m"(a),"+m"(c),"+m"(d):"m"(args):CL); *eax=a;*ecx=c;*edx=d; }
int main(){ B=mmap(0,0x5c00000,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); FILE*f=fopen("text4.bin","rb"); if(!f||!fread(B,1,0x1800000,f))return 1; hook(0x14bf558,mypow); hook(0x14bf4a8,memcpy);
 float R[]={30,48,60,75,90,110,120}; int ok=1;
 for(int i=0;i<7;i++){ double dt=1/R[i]; int keep; float k=height(.4f,dt,&keep),k1=height(1,dt,&keep); double left=1; for(int j=0;j<(int)R[i];j++)left*=1-k; double want=pow(.6,30); ok&=keep&&fabs(log(left)/log(want)-1)<1e-3;
  unsigned char*rbp=SB+0x1000; *(float*)(rbp-0x514)=dt; *(float*)(rbp-0x534)=9; float s=.02f,m=.05f; unsigned a,c,d=0; memcpy(&a,&m,4); memcpy(&c,&s,4); frame(B+0xeb8ac1,rbp,0,&a,&c,&d); float sc; memcpy(&sc,&c,4); ok&=fabs(sc*R[i]/(s*30)-1)<1e-5;
  static unsigned char O[0x5680] __attribute__((aligned(64))); memset(O,0,sizeof O); int raw=0,first4=-1,last=0; for(int j=0;j<(int)R[i]*2;j++){ raw++; *(int*)(O+0x38c8)=raw; *(float*)(O+0x5670)=dt; for(int q=0;q<6;q++)*(int*)(O+0x2dc0+q*0x1f0)=raw; unsigned x=0,y=0,z=0; frame(B+0xeb8b81,rbp,O,&x,&y,&z); int v=*(int*)(O+0x38c8); if(v>4&&first4<0)first4=j; if(v!=*(int*)(O+0x2dc0+0x1f0*5))ok=0; last=v; } ok&=abs(last-60)<=1;
  static unsigned char E[0x1000],PO[0x100]; memset(PO,0,sizeof PO); *(void**)(B+0x59a1b40)=E; *(float*)(E+0x19c)=dt; *(void**)(rbp-0x298)=PO; int posts=0; for(int j=0;j<(int)R[i]*10;j++){ unsigned x=0,y=0,z=1; frame(B+0xeb8cf1,rbp,0,&x,&y,&z); z=1; frame(B+0xeb8db1,rbp,0,&x,&y,&z); posts+=z; ++*(int*)(PO+0x7c); } ok&=abs(posts-300)<=1;
  printf("%3g FPS: pull per picture %.4f, after 1 s same as 30: %s | dome per second x%.3f | hold >4 after %3.0f ms, count after 2 s %d | soldier pushes per 10 s %d\n",R[i],k,fabs(log(left)/log(want)-1)<1e-3?"yes":"NO",sc*R[i]/(s*30),1e3*(first4+1)*dt,last,posts); }
 puts(ok?"OK":"FAILED"); return !ok; }
