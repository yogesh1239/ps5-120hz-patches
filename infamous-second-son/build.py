"""Generate CUSA00004 entries for the verified EU executable."""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
import struct
here=Path(__file__).resolve().parent
d=Path('iss-build/game/uroot/eboot.bin').read_bytes()
assert sha256(d).hexdigest()=='2d1ca79630d7bbe6fa29575f59aa7996d43071d74ac8e4f7d40137967d9039ab'
def read(pc,size):
 start=pc-0x400000+0x6f30
 return d[start:start+size]
root=ET.parse('tools/neoenabler-14.00/source/xml/inFAMOUSSecondSon_CUSA00004.xml').getroot()
title=root.find('TitleID')
for item in list(title):
 if item.text!='CUSA00004':title.remove(item)
assert title.findtext('ID')=='CUSA00004'
expected=['c7430c800c0000','c7431008070000','c7831c0fdf00800c0000','c783200fdf0008070000','48bf4006000008070000','48be2003000084030000','c7832c0fdf0020030000','bac2010000','ba84030000','b8800c0000','ba08070000']
occupied=set()
def check(pc,orig,new):
 assert read(pc,len(orig))==orig and len(orig)==len(new)
 r=set(range(pc,pc+len(orig)))
 assert not r&occupied
 occupied.update(r)
for l,orig in zip(root.iter('Line'),expected,strict=True):
 check(int(l.get('Address'),16),bytes.fromhex(orig),bytes.fromhex(l.get('Value')))
def entry(name,note,author,**attrs):
 m=ET.SubElement(root,'Metadata',Title=root.find('Metadata').get('Title'),Name=name,Note=note,Author=author,PatchVer='1.0',AppVer='01.07',AppElf='eboot.bin',**attrs)
 return ET.SubElement(m,'PatchList')
def add(lines,pc,orig,new):
 check(pc,orig,new)
 ET.SubElement(lines,'Line',Type='bytes',Address=hex(pc),Value=new.hex())
# An unchanged width instruction keeps a nonempty PatchList for Illusion.
# NeoEnabler reads the 120hz flag. This does not force engine speed.
lines=entry('120 Hz output (experimental)','Use Unlimited in game. Display mode only. Actual FPS depends on game timing and load.','PS5-Workspace',NeoRequires='120hz')
width=bytes.fromhex('bb000f0000')
add(lines,0x5f0d38,width,width)
for name,sites in [('motion blur',[(0x593843,'0f858a040000'),(0x594c44,'0f83fc020000')]),('depth of field',[(0x8551b2,'0f8501060000')]),('depth blur',[(0x59333b,'0f8427030000')])]:
 lines=entry('Disable '+name,'EU 1.07. Optional. '+('Also bypasses a second post-processing pass.' if name=='motion blur' else ''),'junminlee2004')
 for pc,h in sites:
  orig=bytes.fromhex(h)
  disp=struct.unpack('<i',orig[2:])[0]
  add(lines,pc,orig,b'\xe9'+struct.pack('<i',disp+1)+b'\x90')
ET.indent(root)
out=ET.tostring(root,encoding='utf-8',xml_declaration=True)
(here/'CUSA00004.xml').write_bytes(out)
print(sha256(out).hexdigest())
