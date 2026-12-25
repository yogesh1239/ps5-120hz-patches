"""Extra test fixes for The Last Guardian 1.03 from Astra's third answer: checks the original bytes (CRC32), overlaps and the new code."""
import re,zlib,sys
from safe import *
T3=open("astra3.txt").read(); sec=lambda a,b:T3[T3.index(a):T3.index(b)]
P={"particle":[],"helmet":[],"bat":[],"uv":[]}
m=re.search(r"OLD (\w+)\nNEW (\w+)",sec("### A.","### B.")); assert rd(0xa0eb62,28).hex().upper()==m[1]; P["particle"].append((0xa0eb62,m[2]))
for k,a,b in(("helmet","### B.","### C."),("bat","### C.","### D."),("uv","### D.","## 4.")):
    for off,n,crc,new in re.findall(r"^([0-9A-F]{6}) (\d+) ([0-9a-f]{8})\s+([0-9A-F]+)$",sec(a,b),re.M):
        a0,n=int(off,16),int(n); assert len(new)==2*n,(off,len(new)//2,n); assert zlib.crc32(rd(a0,n))==int(crc,16),off; P[k].append((a0,new))
R=sorted((a,a+len(n)//2,k) for k,v in P.items() for a,n in v)+[(a,a+len(n)//2,"safe") for a,o,n in SAFE]; R.sort()
assert all(x[1]<=y[0] for x,y in zip(R,R[1:])),"overlap"
print("OK",{k:len(v) for k,v in P.items()})
if __name__=="__main__":
    for k,v in P.items():
        for a,n in v:
            c=bytes.fromhex(n); L=list(md.disasm(c,a)); done=sum(i.size for i in L); print(f"\n### {k} {a:x} bytes {len(c)} decoded {done}"); assert done==len(c)
            if k!="uv": print("\n".join(f"  {i.address:x} {i.mnemonic} {i.op_str}" for i in L if i.mnemonic!="nop"))
