"""Test fixes from Astra's fourth answer (The Last Guardian 1.03): checks original bytes, padding, overlaps; writes text4.bin with everything applied."""
import re
from extra import *
A=open("astra4.txt").read(); i=A.index("Each whitespace-separated"); tb=A[A.index("```text",i)+7:]; tb=tb[:tb.index("```")]
slots={}
for r in tb.strip().split("\n"):
    p=r.split(); s=int(p[0])
    for t in p[1:]:
        if t!="-": slots[s]=t
        s+=1
base=0xeb89e1; sa=lambda s:base+16*s
for s,t in slots.items(): assert len(t)<=30 and rd(sa(s)-1,16)==b"\xc3"+b"\x90"*15,s
F4={"height":[],"input":[],"soldier":[],"dome":[],"limit":[]}
for k,a,b in(("height","## 1.","## 2."),("input","## 2.","## 3."),("soldier","## 3.","## 4."),("dome","## 4.","## Exact"),("limit","## 7.","For a dedicated")):
    for off,o,n in re.findall(r"^([0-9A-F]{6}) ([0-9A-F]+)\s+-> ([0-9A-F]+)$",A[A.index(a):A.index(b)],re.M):
        x=int(off,16); assert len(o)==len(n) and rd(x,len(o)//2)==bytes.fromhex(o),off; F4[k].append((x,n))
rng={"height":(0,12),"dome":(14,18),"input":(20,45),"soldier":(46,63),"limit":(64,72)}
for k,(a,b) in rng.items(): F4[k]+=[(sa(s),t) for s,t in slots.items() if a<=s<=b]
assert sum(len([1 for s in slots if a<=s<=b]) for a,b in rng.values())==len(slots)
allp=[(a,n) for v in F4.values() for a,n in v]+[(a,n) for v in P.values() for a,n in v]+[(a,n) for a,o,n in SAFE]
allp.sort(); assert all(a+len(n)//2<=b for (a,n),(b,_) in zip(allp,allp[1:])),"overlap"
print("OK fix4",{k:len(v) for k,v in F4.items()})
if __name__=="__main__":
    t=bytearray(open("text.bin","rb").read())
    for a,n in allp: t[a:a+len(n)//2]=bytes.fromhex(n)
    open("text4.bin","wb").write(t)
    starts={sa(s) for s in slots}
    import struct
    for k,(lo,hi) in rng.items():
        print("\n###",k)
        for a,n in F4[k]:
            c=bytes.fromhex(n); L=list(md.disasm(c,a)); print(f"-- {a:x}"+("" if sum(i.size for i in L)==len(c) else " (data/partial)"))
            for i in L:
                e=""; m=re.search(r"\[rip ([+-]) (0x[0-9a-f]+)\]",i.op_str)
                if m:
                    v=i.address+i.size+int(m[2],16)*(1 if m[1]=="+" else -1); e=f" ; {v:x}"
                    if v<TX[2]: e+=" = %g"%struct.unpack("<f",rd(v,4))[0]
                if i.mnemonic!="nop": print(f"  {i.address:x} {i.mnemonic} {i.op_str}{e}")
