from pathlib import Path
import hashlib,struct,xml.etree.ElementTree as ET
d=Path('iss-build/game/uroot/eboot.bin').read_bytes()
assert hashlib.sha256(d).hexdigest()=='2d1ca79630d7bbe6fa29575f59aa7996d43071d74ac8e4f7d40137967d9039ab'
def read(a,n):
 o=a-0x400000+0x6f30
 return d[o:o+n]
def call(pc,target):
 assert read(pc,5)==b'\xe8'+struct.pack('<i',target-pc-5)
# Validate the output-mode import and its two ModeSetAny callers.
for pc,nid in [(0xd84b30,b'N1bEoJ4SRw4'),(0xd84b70,b'pjkDsgxli6c')]:
 assert read(pc,2)==b'\xff\x25'
 slot=pc+6+struct.unpack('<i',read(pc+2,4))[0]-0x400000
 b=0xe10560
 sym,=[info>>32 for addr,info,add in struct.iter_unpack('<QQq',d[b+0x4d08:b+0x7828]) if addr==slot]
 assert d.startswith(nid+b'#',b+24+struct.unpack_from('<I',d,b+0x2128+24*sym)[0])
for pc in [0x5efdd0,0x5f0ff5]:call(pc,0xd84b70)
for pc in [0x51f670,0x5f2779]:
 assert read(pc,8).hex()=='c744240801000000'
 call(pc+8,0xa3b7d0)
base=Path('iss-build/pre-vsync.xml').read_bytes()
assert hashlib.sha256(base).hexdigest()=='09a4fb53177919217910f2f5c6aba7a4731a7070075723f34c9e4d2e80507408'
old=b'<Line Type="bytes" Address="0x5f0d38" Value="bb000f0000" />'
assert base.count(old)==1
lines=[]
for pc in (0x5efdf1,0x5f1017):
 call(pc,0xd84b30)
 for l in ET.fromstring(base).iter('Line'):
  a=int(l.get('Address'),16)
  assert a>=pc+5 or a+len(bytes.fromhex(l.get('Value').removeprefix('0x')))<=pc
 # Preserve the existing mode. Neither caller uses the return value.
 lines.append(f'<Line Type="bytes" Address="{pc:#x}" Value="0f1f440000" />'.encode())
out=base.replace(old,b'\n      '.join(lines))
assert len(ET.fromstring(out).findall('Metadata'))==6
Path(__file__).with_name('CUSA00004.xml').write_bytes(out)
print(hashlib.sha256(out).hexdigest())
