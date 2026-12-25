// SPDX-License-Identifier: GPL-2.0-or-later
// Offline adapter for the pinned GR2port Xbyak emitters. No game code runs here.
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstring>
#include <fstream>
#include <iostream>
#include <vector>
#include <xbyak/xbyak.h>
using u8=uint8_t; using u32=uint32_t; using u64=uint64_t; using s32=int32_t;
using VAddr=uintptr_t;
#define LOG_ERROR(_,msg,...) throw std::runtime_error(msg)
#define LOG_INFO(...)
#define PS4_SYSV_ABI
namespace Gr2Port {
namespace Hooks {
using namespace Xbyak::util;
using Gen=Xbyak::CodeGenerator;
constexpr size_t MaxStubBytes=192, SavedVectorBytes=32;
constexpr VAddr CodeBase=0x400000;
struct Entry {u64 address; u8 size; std::array<u8,11> bytes;};
enum class Result { Hooked };
const u8* Code(VAddr base,VAddr addr){return reinterpret_cast<const u8*>(base+addr-CodeBase);}
bool Holds(VAddr base,const Entry& e){
    if(e.size<5||e.size>11||e.address<CodeBase||e.address+e.size>0x1a5c518||
       memcmp(Code(base,e.address),e.bytes.data(),e.size)){
        std::cerr<<"Signature mismatch at "<<std::hex<<e.address<<"\n";return false;
    }
    return true;
}
Result Replace(VAddr base,const Entry& e,Gen&,size_t,const void* to){
    if(!Holds(base,e))throw std::runtime_error("unexpected bytes");
    auto dest=reinterpret_cast<uintptr_t>(to)-base+CodeBase;
    if(dest<0x1a5c600||dest>=0x1a5ff00)throw std::runtime_error("external target");
    std::cout<<std::hex<<e.address<<" "<<unsigned(e.size)<<" "<<dest<<"\n";
    return Result::Hooked;
}
Xbyak::Label save,restore,one;
// Preserve the game's red zone. The two calls share a saved register frame.
// rbp + 88 = incoming return PC (flags, nine caller registers and rbp).
void shared(Gen& c){
    const std::array<Xbyak::Reg64,9> regs{rax,rcx,rdx,rsi,rdi,r8,r9,r10,r11};
    c.L(save); c.pushfq();
    for(auto r:regs)c.push(r);
    c.push(rbp); c.mov(rbp,rsp); c.sub(rsp,512); c.and_(rsp,~u32{31});
    for(int i=0;i<16;i++) c.vmovdqu(ptr[rsp+i*32],Xbyak::Ymm(i));
    c.jmp(ptr[rbp+88]);
    c.L(restore);
    c.pop(rax); c.mov(qword[rbp+88],rax);
    for(int i=0;i<16;i++) c.vmovdqu(Xbyak::Ymm(i),ptr[rsp+i*32]);
    c.mov(rsp,rbp);c.pop(rbp);
    for(auto i=regs.rbegin();i!=regs.rend();i++)c.pop(*i);
    c.popfq();c.ret();
    c.L(one);c.dd(0x3f800000);
}
void SaveRegisters(Gen& c){c.lea(rsp,ptr[rsp-128]);c.call(save);}
void RestoreRegisters(Gen& c){c.call(restore);c.lea(rsp,ptr[rsp+128]);}
// Game powf instead of a host callback. Register frame is aligned before call.
void power(Gen& c,VAddr base,bool taken){
    if(taken){c.vmovss(xmm1,dword[rip+one]);c.vsubss(xmm0,xmm1,xmm0);}
    c.vmovss(xmm1,dword[rip+Code(base,0x1f7c600)]);
    c.call(Code(base,0x17f8440));
    if(taken){c.vmovss(xmm1,dword[rip+one]);c.vsubss(xmm0,xmm1,xmm0);}
}
void share(Gen& c,VAddr base){
    c.vmovss(xmm1,dword[rip+Code(base,0x1f7c600)]);
    c.vmovss(xmm2,dword[rip+one]);c.vsubss(xmm2,xmm2,xmm0);
    c.vmulss(xmm0,xmm0,xmm1);c.vaddss(xmm2,xmm2,xmm0);c.vdivss(xmm0,xmm1,xmm2);
}
}
}
#include "upstream.inc"
int main(int argc,char**argv){
    using namespace Gr2Port;
    std::vector<u8> image(0x2000000+std::stoul(argv[3]));
    u8* p=image.data()+std::stoul(argv[3]);
    std::ifstream in(argv[1],std::ios::binary);
    if(!in.read(reinterpret_cast<char*>(p+0x400000),0x165c518))return 1;
    VAddr base=reinterpret_cast<VAddr>(p+0x400000);
    constexpr size_t capacity=0x1a5f000-0x1a5c600;
    Xbyak::CodeGenerator c(capacity,p+0x1a5c600);
    Hooks::shared(c);
#include "install.inc"
    c.ready();
    std::ofstream(argv[2],std::ios::binary).write(reinterpret_cast<const char*>(c.getCode()),c.getSize());
    std::cerr<<c.getSize()<<" bytes\n";
}
