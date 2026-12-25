"""Makes the 4K entries independent of the PS5's random memory layout and adds 16:9 versions.
Usage: build_4k.py <in.xml> <out.xml>   (in = output of fix_fixed_addresses.py plus our small entries)
The game asks for its graphics pool and the next area without a preferred address. We pass one, 4 GB above the
author's layout, and move all fixed numbers of the mod by the same 4 GB. 16:9 also gets larger pictures."""
import re,sys,struct
import xml.etree.ElementTree as ET
G=1<<32; POOL=0x244e00000+G; CAVE=0x19ba000
H1,H2=0x19b9f88,0x19b9f98
# Author's pool: 0x244e00000..0x28dc00000. At its end: work window, third picture (ends 0x28d800000), small shader 0x28d805000.
d4=lambda v:struct.pack("<I",v); d8=lambda v:struct.pack("<Q",v)
def lines(xml,name):
    b=re.search(r'<Metadata [^>]*Name="%s"[^>]*>.*?</Metadata>'%re.escape(name),xml,re.S)[0]
    return {int(a,16):bytearray.fromhex(v.replace("0x","")) for a,v in re.findall(r'Address="([^"]*)" Value="([^"]*)"',b)}
def build(P,wide,qhd=False):
    c=P[CAVE]
    def sub(a,old,new,buf=c,base=CAVE):
        o=a-base; assert buf[o:o+len(old)]==old and len(old)==len(new),(hex(a),bytes(buf[o:o+len(old)]).hex()); buf[o:o+len(old)]=new
    grow=0xef00000 if wide else 0                       # growth of the picture block
    size=0x59e00000 if wide else 0x48e00000             # graphics pool
    third=POOL+(0x57d00000 if wide else 0x46a20000)
    window=POOL+(0x52800000 if wide else 0x43400000)
    area4=POOL+size
    small=third+0x1fe5000                               # small shader, behind the third picture, inside the pool
    hdr=0x269dd0000+G+(0x27400000-0x1d000000 if wide else 0)  # first picture of block B
    for a,v in((H1,POOL),(H2,area4)): P[a]=bytearray(b"\x48\xb8"+d8(v)+b"\x48\x89\x45\xc0\xc3")
    for a,h in((0x698d23,H1),(0x698f1b,H2)): P[a]=bytearray(b"\xe8"+struct.pack("<i",h-a-5)+b"\x0f\x1f\x00")
    up=(G)>>8
    for a,v in((0x19ba7b4,0x2459520),(0x19ba914,0x245952e),(0x19baa04,0x245952b),(0x19bb647,0x2459517)): sub(a,d4(v),d4(v+up))
    sub(0x19ba760,d4(0x2877c7a),d4(0x2877c7a+up+(grow>>8)))
    for a in(0x19bb9ac,0x19bb9c0): sub(a,d4(0x269dd00),d4(hdr>>8))
    sub(0x19bb9d4,d4(0x28d8050),d4(small>>8)); sub(0x19bbbaa,d8(0x28d805000),d8(small))
    sub(0x19bb95d,d8(0x288200000),d8(window))
    i=bytes(c).index(bytes.fromhex("ff0388be0000dd698203 89be".replace(" ","")))  # s8/s9 of the small shader
    c[i+4:i+8]=d4(hdr&0xffffffff); assert hdr>>32==3; c[i+8]=0x83
    # sceVideoOutRegisterBuffers helper: keep the stack at 16 bytes, or Patch Manager's 120 Hz hook crashes (2026-12-24 20:12 UTC)
    call=struct.pack("<i",0x12f4460-(0x19bbf04+5))
    sub(0x19bbf00,bytes(c[0x19bbf00-CAVE:0x19bbf0c-CAVE])+bytes(8),b"\x48\x83\xec\x08\xe8"+call+b"\x48\x83\xc4\x08\x85\xc0\x78\x01\xc3\x0f\x0b"); assert bytes(c[0x19bbf00-CAVE+20:0x19bbf20-CAVE])==bytes(12)
    if 0x19b9ed0 in P:
        t=P[0x19b9ed0]
        for a in(0x19b9ee8,0x19b9f3f): sub(a,d8(0x28b820000),d8(third),t,0x19b9ed0)
        assert 0x19b9ed0+len(t)<=H1
    if wide:
        for a in(0x698d0c,0x698d34,0x698d6a,0x6997cd): sub(a,d4(0x48e00000),d4(size),P[a],a)
        for a in(0x10a5e8a,0x10a5ea9): sub(a,d4(0x18800000),d4(0x21200000),P[a],a)
        sub(0x10a5e95,d4(0x1d000000),d4(0x27400000),P[0x10a5e95],0x10a5e95)
        for a in(0x10a5eb9,0x10a5ed2,0x10a5eeb,0x10a5f81): sub(a,d4(0xbc00000),d4(0xfe00000),P[a],a)
        for a in(0x10a5f04,0x10a5f1d,0x10a5f36,0x10a5f4f,0x10a5f68): sub(a,d4(0x4800000),d4(0x6200000),P[a],a)
        sub(0x10a6031,d4(0x2a400000),d4(0x2a400000+grow),P[0x10a6031],0x10a6031)
        sub(0xc39c59,b"\xbe"+d4(0x640),b"\xbe"+d4(0x870),P[0xc39c59],0xc39c59)
        P[0x84ce8c]=bytearray(d4(0x3fe38e39))            # 2.4 -> 16:9
        sub(0x19bbf43,d4(0xbc00000),d4(0xfe00000))
        sub(0x19bb93f,d4(0x2ee0000),d4(0x3f00000)); sub(0x19bb948,d4(0x3518000),d4(0x48c0000)); sub(0x19bb955,d4(0x3e00000),d4(0x5500000))
        sub(0x19bb9b8,d4(0x63f80),d4(0x88000)); sub(0x19bba08,d4(200),d4(270))  # 8x8 blocks per column
        assert 0x27400000+0xfe00000+0x2100000==0x2a400000+grow and window+0x5500000<=third and small+0x1000<=area4
    if not wide: assert (window,third,small,hdr)==(0x288200000+G,0x28b820000+G,0x28d805000+G,0x269dd0000+G)  # all author's numbers moved by exactly 4 GB
    if qhd:                                             # 2560x1440 in the memory layout of 4K 16:9; sizes from picture_size.c
        sub(0xc96b47,d4(3840),d4(2560),P[0xc96b47],0xc96b47); sub(0xc96b51,d4(2160),d4(1440),P[0xc96b51],0xc96b51)
        sub(0xc39c54,b"\xbf"+d4(3840),b"\xbf"+d4(2560),P[0xc39c54],0xc39c54); sub(0xc39c59,b"\xbe"+d4(2160),b"\xbe"+d4(1440),P[0xc39c59],0xc39c59)
        sub(0x19ba06f,d4(3840*2176//64-1),d4(2560*1472//64-1))
        sub(0x19bb93f,d4(0x3f00000),d4(0x1c80000)); sub(0x19bb948,d4(0x48c0000),d4(0x20b0000)); sub(0x19bb955,d4(0x5500000),d4(0x2640000))
        sub(0x19bba04,d4(480),d4(320)); sub(0x19bba08,d4(270),d4(180))
        k=bytes(c).index(bytes.fromhex("bc0c0c16")) if bytes.fromhex("bc0c0c16") in c else bytes(c).index(d4(0x160c0cbc)); sub(CAVE+k,d4(0x160c0cbc),d4(0x160c0ca8))  # 60 -> 40 blocks of 64 pixels per row
    return P
def main(src,dst):
    s=open(src,encoding="utf-8",newline="").read(); nl="\r\n" if "\r\n" in s else "\n"; new=""
    for n in("Native 4K (PS4 Pro mode)","Native 4K (PS4 Pro mode, 60fps)"):
        m=re.search(r'([ \t]*)(<Metadata [^>]*Name="%s"[^>]*>)(.*?)</Metadata>'%re.escape(n),s,re.S)
        body=lambda P:"".join('      <Line Type="bytes" Address="0x%x" Value="%s" />%s'%(a,v.hex(),nl) for a,v in P.items())
        pack=lambda tag,P:m[1]+tag+nl+"    <PatchList>"+nl+body(P)+"    </PatchList>"+nl+m[1]+"</Metadata>"
        w=m[2].replace("Native 4K (","Native 4K 16:9 ("); w=re.sub(r'Note="[^"]*"','Note="No black bars, 3840x2160. Test version. Turn off all other 16:9, 4K and 60 FPS entries."',w)
        w=w.replace('NeoRequires="pro"','NeoRequires="pro,8gib,120hz"' if "60fps" in n else 'NeoRequires="pro,8gib"'); assert "8gib" in w  # 120hz = 120 Hz output + VRR; the game limits itself near 60
        new+=pack(w,build(lines(s,n),True))+nl
        new+=pack(w.replace("Native 4K 16:9 (","1440p 16:9 (").replace("3840x2160","2560x1440"),build(lines(s,n),True,True))+nl
        s=s.replace(m[0],pack(m[2],build(lines(s,n),False)))
    assert "16:9 (PS4" not in s; s=s.replace("</Patch>",new+"</Patch>"); ET.fromstring(s.encode())
    open(dst,"w",encoding="utf-8",newline="").write(s)
if __name__=="__main__": main(*sys.argv[1:])
