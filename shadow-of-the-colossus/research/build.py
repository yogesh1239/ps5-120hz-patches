import sys; sys.path.insert(0,'.')
from img import *
from keystone import *
ks=Ks(KS_ARCH_X86,KS_MODE_64)
A,END=0x25cd7c,0x25cdf8
def asm(lines,a):
    out=b""
    for l in lines:
        m=l.split("@")
        if len(m)==2:                     # rip-relative: "op ...@target"
            z=bytes(ks.asm(m[0].replace("REL","0x11111111"),a+len(out))[0]); i=z.index(b"\x11"*4); z=z[:i]+struct.pack("<i",int(m[1],16)-(a+len(out)+len(z)))+z[i+4:]
        else: z=bytes(ks.asm(l,a+len(out))[0])
        out+=z
    return out
block=asm(["lea rax,[rip+REL]@2eecd10","mov rax,[rax+0x60]","vminss xmm2,xmm2,dword ptr [rax]",
 "mov eax,0x3b888889","vmovd xmm3,eax","vmaxss xmm2,xmm2,xmm3","vmovss dword ptr [rbx+0x28],xmm2",   # limits: 1/240 s and the game's own maximum
 "mov eax,0x3d088889","vmovd xmm3,eax","vminss xmm4,xmm2,xmm3","vmovss dword ptr [rip+REL],xmm4@2eee7b0", # physics step: at most 1/30 s
 "mov dword ptr [rbx+0x30],0",f"jmp {END:#x}"],A)
assert len(block)<=END-A,len(block)
P=[(0x25af1f,bytes.fromhex("31f6")),(0x25cd7a,b"\x90\x90"+block)]
if __name__=="__main__":
    assert rd(0x25af1f,2).hex()=="89de" and rd(0x25cd7a,2).hex()=="747c"
    # nobody may jump into the middle of the replaced block
    fn=0x25ccc0; inside=[]
    d32=D+P_ if False else None
    t=D+np.arange(len(D))+4; h=np.nonzero((t>A)&(t<END))[0]
    for x in h:
        x=int(x)
        if text[x-1] in(0xe8,0xe9) or (text[x-2]==0x0f and 0x80<=text[x-1]<=0x8f): inside.append(hex(x-1))
    print("far jumps into the block:",inside)
    print(len(block),"of",END-A,"bytes"); 
    for i in Cs(CS_ARCH_X86,CS_MODE_64).disasm(block,A): print(hex(i.address),i.mnemonic,i.op_str)
    for a,v in P: print("XML",hex(a+0x400000),v.hex())
