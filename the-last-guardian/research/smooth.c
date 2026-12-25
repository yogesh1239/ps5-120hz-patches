/* Native test: clock and physics step split of the "smooth" entry (text2.bin = patched program). */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
static unsigned char*B,E[0x1000],H[0x1000];
static void split(float dt,int*A,int*C,float*d1,float*h){ unsigned a,c; float x1,x3; void*f1=B+0xf84c4f,*f2=B+0xf84c98;
 __asm__ volatile("vmovss %4,%%xmm0\n mov %5,%%r12\n mov %6,%%r13\n sub $128,%%rsp\n call *%%r12\n call *%%r13\n add $128,%%rsp\n mov %%ebx,%0\n mov %%r15d,%1\n vmovss %%xmm1,%2\n vmovss %%xmm3,%3\n":"=m"(a),"=m"(c),"=m"(x1),"=m"(x3):"m"(dt),"m"(f1),"m"(f2):"rax","rbx","rcx","rdx","r12","r13","r15","xmm0","xmm1","xmm2","xmm3","memory","cc");
 *A=a; *C=c+a; *d1=x1; *h=x3; }
int main(){ B=mmap(0,0x5c00000,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); FILE*f=fopen("text2.bin","rb"); if(!f||!fread(B,1,0x1800000,f))return 1; B[0xf84c83]=0xc3; B[0xf84cb0]=0xc3;
 *(void**)(B+0x59a1b40)=E; double F[][3]={{30,30,0},{48,48,0},{65,65,0},{75,75,0},{85,85,0},{100,100,0},{110,110,0},{118,118,0},{119.88,119.88,0},{48,60,1},{70,110,1},{60,118,2}};
 for(unsigned k=0;k<sizeof F/sizeof*F;k++){ memset(E,0,sizeof E); memset(H,0,sizeof H); *(void**)(E+0xb0)=H; *(float*)(E+0x188)=.05f; *(float*)(E+0x1b0)=*(float*)(E+0x1b4)=*(float*)(E+0x1b8)=1; *(float*)(H+0x3a8)=1/30.f;
  double t=0,real=0,g=0,ph=0,sq=0,mn=9,mx=0,hmn=9,hmx=0; int n=0; srand(1);
  for(int i=0;i<24000;i++){ double lo=F[k][0],hi=F[k][1],d=F[k][2]==0?1/lo:F[k][2]==1?1/(lo+(hi-lo)*rand()/RAND_MAX):1/((lo+hi)/2+(hi-lo)/2*sin(t*.8)); t+=d;
   ((void(*)(void*,float,float))(B+0xd16480))(E,(float)d,(float)d); float q=*(float*)(H+0x39c); if(q!=*(float*)(E+0x19c)){puts("clock fields differ");return 1;}
   int A,C; float d1,h; split(q,&A,&C,&d1,&h); float d2=C*h; if(A+C<2||A<C||A-C>1||fabs(d1+d2-q)>1e-7){printf("bad split %d %d %g %g\n",A,C,q,d1+d2);return 1;}
   if(i<2000)continue; real+=d; g+=q; ph+=d1+d2; double s=q/d; sq+=(s-1)*(s-1); mn=fmin(mn,s); mx=fmax(mx,s); hmn=fmin(hmn,h); hmx=fmax(hmx,h); n++; }
  printf("%5g-%-6g kind %g: game %6.2f %% physics %6.2f %% | single %3.0f..%3.0f %% unevenness %4.1f %% | solver step %.2f..%.2f ms\n",F[k][0],F[k][1],F[k][2],100*g/real,100*ph/real,100*mn,100*mx,100*sqrt(sq/n),1e3*hmn,1e3*hmx); if(fabs(g/real-1)>.002)return 1; }
 puts("OK"); }
