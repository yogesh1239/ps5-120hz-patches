from pathlib import Path
import sys,struct,xml.etree.ElementTree as ET,json
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64
from unicorn.x86_const import *
src,out=map(Path,sys.argv[1:])
from source_layout import read_game
code,_,delta=read_game(src)
root=ET.parse(out/'PPSA04609.xml')
b=bytearray(code)
for line in root.findall('Metadata')[-1].iter('Line'):
    mask=bytes.fromhex(line.get('Address'))
    assert code.count(mask)==1
    start=code.index(mask)+int(line.get('Offset'),0)
    value=bytes.fromhex(line.get('Value'))
    assert start==0x24f66d9 and len(value)==31
    b[start:start+len(value)]=value
assert b[0x10545d5:0x10545e5]==code[0x10545d5:0x10545e5]
assert struct.unpack_from('<f',b,0x3b9305c+delta)==struct.unpack('<f',struct.pack('<f',1/60))
u=Uc(UC_ARCH_X86,UC_MODE_64)
u.mem_map(0x10000,0x2000)
u.mem_map(0x24f6000,4096)
u.mem_write(0x24f6000,bytes(b[0x24f6000:0x24f7000]))
for scale in (.5,.6,.7,.9,1.0):
    u.reg_write(UC_X86_REG_RAX,0x10000)
    u.reg_write(UC_X86_REG_RBP,0x11000)
    u.reg_write(UC_X86_REG_R10,1)
    u.mem_write(0x10000,bytes(range(64)))
    u.mem_write(0x10fd0,struct.pack('<f',scale))
    u.emu_start(0x24f66d3,0x24f671b,count=15)
    assert u.reg_read(UC_X86_REG_RIP)==0x24f671b and u.reg_read(UC_X86_REG_R10)==0
    assert u.mem_read(0x10000,28)==bytes(range(28))
    assert u.mem_read(0x1001c,8)==struct.pack('<ff',1260/2160,1620/2160)
    assert u.mem_read(0x10030,4)==struct.pack('<f',scale)
    assert u.mem_read(0x10fd8,4)==bytes(range(48,52))
print('Dynamic bounds, native adaptive branch and stock timing passed')
b=bytearray(code)
for group in root.findall('Metadata')[:-1]:
    for line in group.iter('Line'):
        mask=bytes.fromhex(line.get('Address'))
        assert b.count(mask)==1
        p=b.index(mask)+int(line.get('Offset'),0)
        v=bytes.fromhex(line.get('Value'))
        b[p:p+len(v)]=v
data=json.loads((src/'sce_sys/param.json').read_bytes())
data['attribute3']|=64
assert data==json.loads((out/'param.json').read_bytes())
pointer=0x10545dd+struct.unpack_from('<i',b,0x10545d9)[0]
assert pointer==0x3b921bc and b[pointer+delta:pointer+delta+4]==struct.pack('<f',1/120)
u=Uc(UC_ARCH_X86,UC_MODE_64)
u.mem_map(0x10000,0x2000)
for page in [0x24f6000,0x2b30000,0x2b2f000]:
    u.mem_map(page,4096)
    u.mem_write(page,bytes(b[page:page+4096]))
for scale in [.7,.8,.9,1.0]:
    u.reg_write(UC_X86_REG_RAX,0x10000)
    u.reg_write(UC_X86_REG_RBP,0x11000)
    u.mem_write(0x10000,b'\xff'*64)
    u.mem_write(0x10030,struct.pack('<f',scale))
    u.emu_start(0x24f66d3,0x24f6826,count=30)
    assert u.mem_read(0x10fd8,4)==struct.pack('<f',scale)
    assert u.mem_read(0x10fd0,4)==u.mem_read(0x10030,4)==struct.pack('<f',2/3)
    assert u.mem_read(0x1002c,4)==bytes(4) and u.mem_read(0x10034,1)==bytes(1)
for ok in (0,1):
    u.reg_write(UC_X86_REG_RBX,0x10000)
    u.reg_write(UC_X86_REG_EAX,ok)
    u.reg_write(UC_X86_REG_R15,0)
    u.emu_start(0x2b30d09,0x2b30d35,count=30)
    assert struct.unpack('<4I',u.mem_read(0x10000,16))==(3840,2160,120000 if ok else 60000,1000)
    for denominator in (1,1000):
        u.reg_write(UC_X86_REG_R12,denominator)
        u.reg_write(UC_X86_REG_R15,0x10000)
        u.reg_write(UC_X86_REG_EDX,0)
        u.emu_start(0x2b2ff25,0x2b2ff4c,count=30)
        assert u.reg_read(UC_X86_REG_ESI)==15
        u.reg_write(UC_X86_REG_EAX,1-ok)
        u.emu_start(0x2b2ff51,0x2b2ff82,count=20)
        assert u.reg_read(UC_X86_REG_R14)/u.reg_read(UC_X86_REG_R12)==(120 if ok else 60)
print('XML masks, metadata, timer, scale and simulated output checks passed')
