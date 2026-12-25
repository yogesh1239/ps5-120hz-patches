import struct,bisect
from capstone import *
b=open("/mnt/games3/PS4 Roms/CUSA08809/eboot.bin","rb").read()
SEG=[(0,0xb590,0x1593978),(0x1594000,0x159f290,0x6d190),(0x1604000,0x16182c0,0x17d3100)]
def rd(a,n):
    for v,o,z in SEG:
        if v<=a<v+z: return b[o+a-v:o+a-v+min(n,v+z-a)]
    return b""
md=Cs(CS_ARCH_X86,CS_MODE_64); md.skipdata=True
def dis(a,n):
    for i in md.disasm(rd(a,n),a): 
        t=""
        import re
        m=re.search(r"rip ([+-]) (0x[0-9a-f]+)",i.op_str)
        if m:
            x=i.address+i.size+(1 if m[1]=="+" else -1)*int(m[2],16); q=rd(x,60); s=q.split(b"\0")[0]
            t=f"  ; {x:x}"+(f' "{s.decode()}"' if len(s)>3 and all(32<=c<127 for c in s) else (f" f={struct.unpack('<f',q[:4])[0]:.6g}" if len(q)>=4 else ""))
        print(f"{i.address:x} {i.mnemonic} {i.op_str}{t}")
def addr(off):
    for v,o,z in SEG:
        if o<=off<o+z: return v+off-o
text=rd(0,0x1593978)
import numpy as np
T=np.frombuffer(text,dtype=np.uint8).astype(np.int64)
D=T[:-3]|T[1:-2]<<8|T[2:-1]<<16|T[3:]<<24; D=np.where(D>=1<<31,D-(1<<32),D)
P=np.arange(len(D))+4
def refs(a,extra=(0,)): return [int(x) for e in extra for x in np.nonzero(D+P+e==a)[0]]
R=rd(0x1604000,0x17d3100)
def find(s):
    r=[]; i=b.find(s)
    while i>=0: r.append(addr(i)); i=b.find(s,i+1)
    return r
rela=None
