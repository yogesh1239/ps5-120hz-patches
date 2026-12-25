"""Read-only disassembly helper for The Last Guardian 1.03 (program offsets; XML patch address = offset + 0x400000)."""
import struct,re
from capstone import *
import numpy as np
b=open("/tmp/claude-1000/s/358867749858/scratchpad/tlg/eboot.bin","rb").read()
assert b[:4]==b"\x7fELF"
po=struct.unpack_from("<Q",b,32)[0]; pn=struct.unpack_from("<H",b,56)[0]
PH=[struct.unpack_from("<IIQQQQQQ",b,po+56*i) for i in range(pn)]
SEG=[(p[3],p[2],p[5],p[6],p[1]) for p in PH if p[0] in(1,0x61000010)]
def rd(a,n):
    for v,o,z,m,f in SEG:
        if v<=a<v+z: return b[o+a-v:o+a-v+min(n,v+z-a)]
    return b""
md=Cs(CS_ARCH_X86,CS_MODE_64); md.skipdata=True
def dis(a,n):
    for i in md.disasm(rd(a,n),a):
        t=""; m=re.search(r"rip ([+-]) (0x[0-9a-f]+)",i.op_str)
        if m:
            x=i.address+i.size+(1 if m[1]=="+" else -1)*int(m[2],16); q=rd(x,60); s=q.split(b"\0")[0]
            t=f"  ; {x:x}"+(f' "{s.decode()}"' if len(s)>3 and all(32<=c<127 for c in s) else (f" f={struct.unpack('<f',q[:4])[0]:.6g}" if len(q)>=4 else ""))
        print(f"{i.address:x} {i.mnemonic} {i.op_str}{t}")
def addr(off):
    for v,o,z,m,f in SEG:
        if o<=off<o+z: return v+off-o
TX=max((s for s in SEG if s[4]&1),key=lambda s:s[2])
T=np.frombuffer(rd(TX[0],TX[2]),dtype=np.uint8).astype(np.int64)
D=T[:-3]|T[1:-2]<<8|T[2:-1]<<16|T[3:]<<24; D=np.where(D>=1<<31,D-(1<<32),D); PP=np.arange(len(D))+4+TX[0]
def refs(a,extra=(0,1,4)): return sorted({int(x)+TX[0] for e in extra for x in np.nonzero(D+PP+e==a)[0]})
def find(s):
    r=[]; i=b.find(s)
    while i>=0: r.append(addr(i)); i=b.find(s,i+1)
    return r
