"""Build independent post-processing switches for US 1.02. Requires capstone."""
from pathlib import Path
import hashlib,struct,sys
import xml.etree.ElementTree as ET

here=Path(__file__).resolve().parent
game=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(game).hexdigest()=='88feb1604e2ca60160b492da7ad23c1f6fa20f6be0aec59b23c708de7c50e112'
def read(addr,n):
    start=0xb5b0+addr-0x400000
    return game[start:start+n]
def relative(pc,op):
    prefix=bytes.fromhex(op)
    assert read(pc,len(prefix))==prefix
    return pc+len(prefix)+4+struct.unpack('<i',read(pc+len(prefix),4))[0]

from capstone import Cs, CS_ARCH_X86, CS_MODE_64
md=Cs(CS_ARCH_X86,CS_MODE_64)
base=(here.parent/'dof/CUSA00785.xml').read_bytes()
assert hashlib.sha256(base).hexdigest()=='28d203856672a0f255c94a780f3a4dd0a4ba282b1d9420cbfd9e69d0ac2471cc'
old=ET.fromstring(base)
ranges=[]
for line in old.iter('Line'):
    a=int(line.get('Address'),16)
    ranges.append((a,a+len(bytes.fromhex(line.get('Value').removeprefix('0x')))))
extra=ET.Element('Patch')
def effect(name,note):
    m=ET.SubElement(extra,'Metadata',Title='The Order 1886',Name='Disable '+name,Note=note,
        Author='PS5-Workspace',PatchVer='1.0',AppVer='01.02',AppElf='eboot.bin')
    return ET.SubElement(m,'PatchList')

def change(pc,expected,new):
    size=len(expected)
    assert read(pc,size)==expected and len(new)==size,hex(pc)
    assert all(pc+size<=a or pc>=b for a,b in ranges),hex(pc)
    assert next(md.disasm(expected,pc)).size==size
    assert sum(i.size for i in md.disasm(new,pc))==size
    ranges.append((pc,pc+size))
    ET.SubElement(lines,'Line',Type='bytes',Address=hex(pc),Value=new.hex())

def scalar(pc,field,xmm=0,one=False):
    oldload=bytes.fromhex(['c5fa1086','c5fa108e'][xmm])+struct.pack('<I',field)
    if one:
        literal=0x183eb04
        assert not xmm and read(literal,4)==struct.pack('<f',1)
        new=bytes.fromhex('c5fa1005')+struct.pack('<i',literal-pc-8)
    else:
        new=bytes.fromhex(['c5f857c0','c5f057c9'][xmm]+'0f1f4000')
    change(pc,oldload,new)

def skip(pc,original,branch,target):
    assert relative(pc+18,branch)==target
    change(pc,bytes.fromhex(original),b'\xe9'+struct.pack('<i',target-pc-5)+bytes.fromhex('0f1f00'))

lines=effect('film grain','Zero grain alpha in both profiles.')
scalar(0xc1e6dc,0x224,1)
scalar(0xc1e715,0x360)
lines=effect('chromatic aberration','Zero RGB shifts including the fallback profile.')
for pc,original,new in [
    (0xc1de57,'8b86c4030000','b80000000090'),
    (0xc1de63,'488b86bc030000','b8000000009090'),
    (0xc1dec1,'8b8e74030000','b90000000090'),
    (0xc1deca,'488b8e6c030000','b9000000009090'),
    (0xc1def7,'8b5108','31d290'),
    (0xc1defd,'488b09','31c990')]:
    change(pc,bytes.fromhex(original),bytes.fromhex(new))
lines=effect('vignette','Restore neutral vignette parameters in both profiles.')
scalar(0xc1e5f7,0x408,one=True)
scalar(0xc1e607,0x40c,1)
scalar(0xc1e620,0x350,one=True)
scalar(0xc1e630,0x354)
lines=effect('lens distortion','Zero distortion strength.')
scalar(0xc1e66d,0x3f0)
scalar(0xc1e686,0x348)
scalar(0xc1e6a2,0x3f0)
lines=effect('bloom','Use the existing bloom bypass and zero strength.')
scalar(0xc1e1ab,0xc4)
scalar(0xc1e1f4,0x2d8)
skip(0x10a4a23,'c5f82e83c4000000','0f83',0x10a4b5c)
lines=effect('lens flares','Use the existing flare clear path and zero strength.')
scalar(0xc1e511,0x214)
scalar(0xc1e53a,0x338,1)
skip(0x10a4b70,'c5f82e8014020000','0f84',0x10a4c0f)
lines=effect('lens dirt','Zero lens dirt intensity in both profiles.')
scalar(0xc1e566,0x218,1)
scalar(0xc1e5a3,0x33c)
ET.indent(extra)
out=base[:base.rindex(b'</Patch>')]+ET.tostring(extra).split(b'\n',1)[1]+b'\n'
assert len(ET.fromstring(out).findall('Metadata'))==18
(here/'CUSA00785.xml').write_bytes(out)
print(hashlib.sha256(out).hexdigest())
