} // anonymous namespace
// Original GR2port constants and entry signatures are read from turn_blends.cpp.
// The power function returns the fraction taken. Reconstruct the four lanes in
// place in the saved vector registers without calling the port's C++ callbacks.
void Install(VAddr base,Xbyak::CodeGenerator& c,size_t capacity){
    using namespace Xbyak::util;
    Xbyak::Label ratio;
    for(auto& b:Blends){
        auto patch=[&](const Hooks::Entry& e,int mode){
            const void* stub=c.getCurr();
            Hooks::SaveRegisters(c);
            c.mov(eax,std::bit_cast<u32>(b.part));c.vmovd(xmm0,eax);
            Hooks::power(c,base,true);
            c.vmovss(xmm1,dword[rip+Hooks::one]);
            c.vsubss(xmm2,xmm1,xmm0);
            c.vshufps(xmm2,xmm2,xmm2,0);
            if(mode==0){
                c.vshufps(xmm0,xmm0,xmm0,0);
                c.vblendps(xmm2,xmm2,xmm1,1);
                c.vblendps(xmm2,xmm2,xmm0,4);
                c.vmulps(xmm2,xmm2,ptr[rsp+b.angle*32]);
                c.vmovaps(ptr[rsp+b.scaled*32],xmm2);
                c.vbroadcastss(xmm1,dword[rip+ratio]);
                c.vmulps(xmm1,xmm1,xmm2);
                c.vmovaps(ptr[rsp+b.angle*32],xmm1);
            }else{
                if(mode==2)c.vshufps(xmm2,xmm0,xmm0,0);
                c.vmovaps(ptr[rsp+b.plain*32],xmm2);
            }
            Hooks::RestoreRegisters(c);
            c.jmp(Hooks::Code(base,e.address+(mode?e.size:AnglesBytes)));
            Hooks::Replace(base,e,c,capacity,stub);
        };
        patch(b.angles,0);patch(b.kept,1);patch(b.taken,2);
    }
    c.L(ratio);c.dd(std::bit_cast<u32>(0.63661975f));
}
}
