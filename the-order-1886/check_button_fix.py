"""Finds the button-mash branch in The Order: 1886 1.02 (SELF or ELF) and prints it. usage: order_qte.py eboot"""
import re,sys,struct
from capstone import *
b=open(sys.argv[1],"rb").read(); segs=[]
if b[:4]!=b"\x7fELF":
    ns=struct.unpack_from("<H",b,0x18)[0]; S=[struct.unpack_from("<QQQQ",b,0x20+32*i) for i in range(ns)]; e=0x20+32*ns; assert b[e:e+4]==b"\x7fELF"
    for i in range(struct.unpack_from("<H",b,e+56)[0]):
        p=struct.unpack_from("<IIQQQQQQ",b,e+struct.unpack_from("<Q",b,e+32)[0]+56*i)
        if p[0] in(1,0x61000010):
            for fl,o,c,d in S:
                if fl&0x800 and (fl>>20)&0xfff==i: segs.append((o,p[3],p[5]))
f2v=lambda o:next(v+o-f for f,v,n in segs if f<=o<f+n); v2f=lambda a:next(f+a-v for f,v,n in segs if v<=a<v+n)
h=[m.start() for m in re.finditer(rb"\xc5\xfa\x10\x0d....\x76\x08\xc5\xfa\x59\x0d....\xc5\xfa\x11\x4d",b,re.S)]; assert len(h)==1,h
va=f2v(h[0]); print("segments",[(hex(a),hex(v),hex(n)) for a,v,n in segs]); print("branch at",hex(va+8),"patch address",hex(va+8+0x400000),"byte",b[h[0]+8:h[0]+10].hex())
f60=v2f(0x4507c4); print("60 FPS byte place 0x4507c4:",b[f60-6:f60+4].hex())
c=Cs(CS_ARCH_X86,CS_MODE_64)
for s in range(0x90,0xb0):
    L=list(c.disasm(b[h[0]-s:h[0]+0x90],va-s))
    if any(i.address==va for i in L): break
for i in L:
    e=""; m=re.search(r"rip \+ (0x[0-9a-f]+)",i.op_str)
    if m:
        try: e=" ; %g"%struct.unpack_from("<f",b,v2f(i.address+i.size+int(m[1],16)))[0]
        except StopIteration: pass
    print(f"{i.address:x} {i.mnemonic} {i.op_str}{e}")
