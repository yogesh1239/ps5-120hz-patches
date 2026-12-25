"""Read-only checks of generated timing code, game imports and profile composition."""
from hashlib import sha256
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET

game=Path(sys.argv[1]).read_bytes()
assert sha256(game).hexdigest()=='151e6d48a98c045241ebe6abb8404f0c8d7932ca11d0c3886099f63f04146299'
def code(addr,length):
    off=addr-0x400000+0xbbf0
    return game[off:off+length]

def target(data,addr,length):
    return addr+length+struct.unpack_from('<i',data,length-4)[0]

# Check both uses of the previous timestamp and the store of their difference.
assert code(0x84e024,8).hex()=='e8c781fa004889c1'
assert target(code(0x84e024,5),0x84e024,5)==0x17f61f0
for a,op,dest in [(0x84e02c,'482b0d',0x1f585e8),(0x84e03f,'48890d',0x1f585c8),(0x84e046,'488905',0x1f585e8)]:
    assert code(a,3).hex()==op and target(code(a,7),a,7)==dest
# Import relocation 203 resolves to sceKernelGetProcessTime (microseconds).
stub=code(0x17f61f0,11)
slot=target(stub,0x17f61f0,6)-0x400000
index=struct.unpack_from('<I',stub,7)[0]
dyn=0x188eda0
where,info,_=struct.unpack_from('<QQQ',game,dyn+0x8f70+index*24)
assert slot==where
sym=struct.unpack_from('<I',game,dyn+0x3e58+(info>>32)*24)[0]
assert game[dyn+24+sym:dyn+35+sym]==b'4J2sUJmuHZQ'

root=ET.parse(Path(__file__).with_name('CUSA03694.xml'))
assert [e.text for e in root.iter('ID')]==['CUSA03694']
mods=list(root.iter('Metadata'))
assert len(mods)==23 and all(m.get('AppVer')=='01.11' for m in mods)
assert [i for i,m in enumerate(mods) if m.get('NeoRequires')=='120hz']==[6,7]
assert mods[4].get('Author')=='illusion' and mods[4].get('Name')=='60 FPS'
def values(m):
    return {int(l.get('Address'),16):bytes.fromhex(l.get('Value')) for l in m.iter('Line')}
fixed,var=map(values,mods[6:8])
assert set(var)-set(fixed)=={0x18ab5c0,0x861023}
assert set(fixed)-set(var)=={0x861024}
assert [k for k in fixed if k in var and fixed[k]!=var[k]]==[0x50bd90]
assert fixed[0x50bd90][:49]==var[0x50bd90][:49] and fixed[0x50bd90][57:]==var[0x50bd90][57:]
base=0x18ab5c0
helper=var[base]
assert not any(code(base,len(helper)))
for data,addr,dest in [(var[0x50bd90][49:],0x50bdc1,base),(var[0x861023],0x861023,base+32),
                       (helper[21:],base+21,0x50bdc9),(helper[39:],base+39,0x861028)]:
    assert data[0]==0xe9 and target(data,addr,5)==dest
assert target(helper[48:],base+48,7)==0x1f585c8
for m in mods[5:8]:
    assert values(mods[12]).items()<=values(m).items()
print('PASS: frame clock, timestamp, profiles, GNF guard, variable timing branches and return sites')
