/* Runs the patched game code on the PC at the addresses it has in the game, at 12 frame rates. Started by test.py. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
typedef uint8_t u8;
#define F(a) (*(float*)(uintptr_t)(a))
static void load(const char*fn){ int fd=open(fn,O_RDONLY); size_t n=lseek(fd,0,SEEK_END);
  u8*p=mmap((void*)0x400000,n,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_FIXED_NOREPLACE,fd,0); if(p!=(u8*)0x400000){perror("map");exit(2);} }
/* run code at `at` with rbx,rbp,rdi and xmm0,xmm1 set; the test copy has a RET at the stop address */
float gocall(uintptr_t,void*,void*,void*,void*,float,float);
asm(".text\ngocall:\n push %rbx\n push %rbp\n push %r12\n push %r13\n push %r14\n push %r15\n sub $8,%rsp\n"
 "mov %rdi,%rax\n mov %rsi,%rbx\n mov %rdx,%rbp\n mov %rcx,%rdi\n mov %r8,%r13\n xor %ecx,%ecx\n call *%rax\n"
 "add $8,%rsp\n pop %r15\n pop %r14\n pop %r13\n pop %r12\n pop %rbp\n pop %rbx\n ret\n");
#define go(at,rbx,rbp,rdi,r13,x0,x1,o) gocall(at,(void*)(rbx),(void*)(rbp),(void*)(rdi),(void*)(r13),x0,x1)
int bad=0; static void chk(const char*n,double g,double w,double tol){ if(!(fabs(g-w)<=tol*fmax(fabs(w),1e-3))){printf("  FAIL %s got %.7g want %.7g\n",n,g,w);bad++;} }
static u8 pacer[0x400] __attribute__((aligned(16))),frame[0x400] __attribute__((aligned(16))),obj[0x4000] __attribute__((aligned(16)));
#define FR (frame+0x300)
int main(int c,char**v){ setvbuf(stdout,0,_IONBF,0); int any=!strcmp(v[1],"any"); load(v[2]);
  uintptr_t stops[]={0x2418e6b,0x1972a84,0xae4628,0x1914c55,0x1914c7f,0x21b27c5,0x1d084fd}; for(int i=0;i<7;i++)*(u8*)stops[i]=0xc3;
  mprotect((void*)0x400000,0x54dc000-0x400000,PROT_READ|PROT_EXEC);
  float fps[]={20,30,37,45,60,72.5,90,100,119.88,120,144,240};
  printf("%-6s %8s %9s | seconds for a full fade | damping left after 1 s (orig %.5g) | menu turn per s (orig 45) | fade timer | camera 0.1 after 1 s (orig %.4f)\n",v[1],"FPS","step",pow(.8,30),1-pow(.9,30));
  for(int i=0;i<12;i++){ float meas=1/fps[i]; F(pacer+0x18)= any?1/120.f: !strcmp(v[1],"90")?1/90.f: !strcmp(v[1],"uncap")?0:1/60.f; F(pacer+0x264)=meas;
    go(0x2418e3d,pacer,FR,0,0,0,0,0); float dt=F(FR-0x38), live=F(0x575a908);
    chk("live==step",live,dt,0); chk("step",dt,fmin(fmax(meas,F(pacer+0x18)),1/30.f),1e-6);
    double f=30.0*dt;
    if(any){ float*t=(float*)0x5ad3800; double w[16]={pow(.8,f),pow(1.2,f),pow(.65,f),1,f,-dt,1.5*dt,-1.5*dt,1/dt,1/dt,1/dt,1/dt,dt,-3*dt,3*dt,45*dt}; for(int k=0;k<16;k++){char n[9];sprintf(n,"t%d",k);chk(n,t[k],w[k],2e-6);}
      F(FR-0x30)=9; go(0x1972a7d,0,FR,0,0,0,0,0); chk("freecam",F(FR-0x30),dt,0);
      memset(obj,0,sizeof obj); *(uint64_t*)(obj+0x20)=0x1122334455667788; F(obj+0x60)=1/120.f; go(0xae4621,0,FR,obj,0,0,0,0); chk("ragdoll",F(obj+0x60),dt,0); }
    int n=(int)lround(1/dt);
    /* whole game function: fade up by 1.5/s */ memset(obj,0,sizeof obj); int k=0; while(F(obj+0x28)<1&&k<10000){go(0x1d324f0,0,FR,obj,0,0,0,0);k++;} double fade=k*dt;
    float z=1; for(int j=0;j<n;j++) z=go(0x1914c4d,0,FR,0,obj,z,0,0); double damp=z;
    /* menu: stick fully right for 1 s */ memset(obj,0,sizeof obj); double turn=0; for(int j=0;j<n;j++){F(obj+0x888)=0; turn+=go(0x21b27b0,obj,FR,0,0,1,0,0);} 
    memset(obj,0,sizeof obj); *(void**)(obj+0x35f8)=obj+0x100; F(obj+0x100+0xc8)=0.5f; k=0; do{go(0x16dc830,0,FR,obj,0,0,0,0);k++;}while(F(obj+0x100+0xc8)<0.5f&&k<10000&&F(obj+0x100+0xc8)>0); double timer=k*dt;
    double cam=0; if(strcmp(v[1],"uncap")){ float s=go(0x54914de,0,FR,0,0,0.1f,0,0); double r=1; for(int j=0;j<n;j++) r*=1-s; cam=1-r; }
    printf("%-6s %8.2f %9.6f | %6.3f | %9.5g | %7.2f | %6.3f | %.4f\n",v[1],fps[i],dt,fade,damp,turn,timer,cam);
    if(any){ chk("fade",fade,1/1.5,dt/0.66+.01); chk("damp",damp,pow(.8,n*f),2e-3); chk("turn",turn,45.*n*dt,1e-4); chk("camera",cam,1-pow(.9,n*f),2e-3);} }
  printf("%s: %d errors\n",v[1],bad); return bad!=0; }
