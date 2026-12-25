"""Offline GR2port to PS5 XML build. Only writes local v6 output."""
import argparse, hashlib, struct, subprocess, tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from prepare import prepare

here=Path(__file__).resolve().parent
revision='6d0a82bbefc007507bd032991d4ba2b784b99ad5'
name='Variable 120 FPS v6 (GR2port, experimental)'
BASE=0x400000
END=0x1a5c518
STUB=0x1a5c600
FACE=0x1a5f000
LIMIT=0x1a60000

def require(ok,reason):
    if not ok: raise ValueError(reason)

def pinned(p,digest):
    b=p.read_bytes()
    require(hashlib.sha256(b).hexdigest()==digest,str(p))
    return b

def writes(m):
    out={}
    for l in m.iter('Line'):
        a=int(l.get('Address'),16)
        t,v=l.get('Type'),l.get('Value')
        b=bytes.fromhex(v) if t=='bytes' else int(v,0).to_bytes(int(t[5:])//8,'little')
        require(0<len(b)<=256 and not out.keys() & set(range(a,a+len(b))),hex(a))
        out.update(enumerate(b,a))
    return out

def build(game,repo,xbyak,tmp):
    def run(*args):return subprocess.check_output(args,cwd=tmp)
    require(run('git','-C',repo,'rev-parse','HEAD').decode().strip()==revision,'upstream revision')
    require(not run('git','-C',repo,'diff','HEAD','--','src/graphics/gr2port'),'modified upstream')
    src=ET.fromstring(pinned(repo/'src/resources/patches/GravityDaze2-Orbis.xml',
        '3ccc6614ce8af0be50c88a304f367d720100a1dddb51947ec281cadf55d1acd7'))
    m,=[x for x in src.iter('Metadata') if x.get('Name')=='120fps v6.0 test (READ NOTES)']
    buf=pinned(game,'151e6d48a98c045241ebe6abb8404f0c8d7932ca11d0c3886099f63f04146299')
    require(struct.unpack_from('<II6Q',buf,0x1a0)==(1,5,0x4000,0,0,END-BASE,END-BASE,0x4000),'RX segment')
    require((END+0x3fff)&~0x3fff==LIMIT,'page alignment')
    original=pinned(here.parent/'CUSA03694.xml','76706aeeb5968ea115f44a1fbb7d64c9b795545aae4b1f444e5f5393293c69db')
    mods=ET.fromstring(original).findall('Metadata')
    data=writes(m)
    image=bytearray(buf[0xbbf0:0xbbf0+END-BASE])
    for a,v in data.items():
        require(BASE<=a<LIMIT or 0x1b08000<=a<0x1c86548,hex(a))
        if a<END:image[a-BASE]=v
    require(len(data)==36725 and len(list(m.iter('Line')))==1394,'unexpected v6')
    (tmp/'text').write_bytes(image)
    prepare(repo,tmp)
    run('g++','-std=c++23','-I',tmp,'-I',xbyak,here/'emit.cpp','-o','generate')
    def emit(delta):
        listing=run('./generate','text','stubs',str(delta))
        return listing,(tmp/'stubs').read_bytes()
    sites,stubs=emit(0)
    require((sites,stubs)==emit(0x4000),'address-dependent output')
    require(STUB+len(stubs)<=FACE,'hook size')
    run('cc','-c','-O2','-ffreestanding','-fno-stack-protector','-fno-asynchronous-unwind-tables',
        '-fno-strict-aliasing','-fPIC','-mavx','-mno-avx2',here/'face.c','-o','face.o')
    (tmp/'face.ld').write_text('SECTIONS { . = 0x1a5f000; .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.note*) *(.comment*) } }')
    run('ld','-T','face.ld','-e','face','--defsym=sample=0x7a24d0','face.o','-o','face.elf')
    require('0000000001a5f000 T face' in run('nm','face.elf').decode(),'face entry')
    run('objcopy','-j','.text','-O','binary','face.elf','face.bin')
    face=(tmp/'face.bin').read_bytes()
    require(FACE+len(face)<=0x1a5ff00,'face code size')
    def put(a,b,replace=False):
        clash=set(range(a,a+len(b)))&data.keys()
        require(len(clash)==(len(b) if replace else 0),f'collision at {a:#x}')
        data.update(enumerate(b,a))
    put(STUB,stubs)
    put(FACE,face)
    angles={0x8fe722:'c5f859054e78f400',0x904977:'c5f0590d8919f400',
            0x905110:'c5f0590d6012f400',0x156f1ec:'c5d0592d245c3300'}
    count=0
    for line in sites.decode().splitlines():
        if line.startswith('#'): continue
        a,n,dest=map(lambda s:int(s,16),line.split())
        require(STUB<=dest<STUB+len(stubs),line)
        if a in angles:
            require(image[a-BASE+8:a-BASE+16].hex()==angles[a],line)
        put(a,b'\xe9'+struct.pack('<i',dest-a-5)+b'\x90'*(n-5),a in (0x1773471,0x17734b6))
        count+=1
    require(count==107,'hook count')
    require(image[0x8be47e-BASE:0x8be483-BASE].hex()=='e8bd9ff300','lunar')
    put(0x8be47e,bytes.fromhex('0f1f440000'))
    require(image[0x14eeaa1-BASE:0x14eeaa6-BASE].hex()=='e82a3a2bff','face')
    put(0x14eeaa1,b'\xe8'+struct.pack('<i',FACE-0x14eeaa6))
    for i,mod in enumerate(mods):
        prev=writes(mod)
        if i==12:require(prev.items()<=data.items(),'GNF guard')
        elif i not in range(4,8):require(data.keys().isdisjoint(prev),mod.get('Name'))
    new=ET.Element('Metadata',Title=mods[0].get('Title'),Name=name,NeoRequires='120hz',
        Note='One FPS entry only. Disable v5 and standalone GNF. Test 1440p first. No stability guarantee.',
        Author='Junmin Lee, GR2port contributors, local PS5 adaptation',PatchVer='6.0',AppVer='01.11',AppElf='eboot.bin')
    dest=ET.SubElement(new,'PatchList')
    # Install code before its callers. Never cross a 16 KiB page in a single write.
    for start in sorted(data,key=lambda a:(a<END,a)):
        if start-1 in data and start%0x4000:continue
        a=start
        while a in data and (a==start or a%0x4000):
            b=bytearray()
            while len(b)<128 and a in data and (a==start or a%0x4000):
                b.append(data[a]);a+=1
            ET.SubElement(dest,'Line',Type='bytes',Address=f'0x{a-len(b):08x}',Value=b.hex())
    require(writes(new)==data,'roundtrip')
    ET.indent(new,level=1)
    output=original.rstrip().removesuffix(b'</Patch>')+b'  '+ET.tostring(new)+b'\n</Patch>\n'
    require(len(ET.fromstring(output).findall('Metadata'))==24,'profile count')
    (here/'sites.txt').write_bytes(sites)
    (here/'CUSA03694.xml').write_bytes(output)
    print('v6',len(data),'bytes,',len(dest),'writes,',len(output),'XML bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('game',type=Path)
    parser.add_argument('repo',type=Path)
    parser.add_argument('xbyak',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as t:build(args.game.resolve(),args.repo.resolve(),args.xbyak.resolve(),Path(t))
