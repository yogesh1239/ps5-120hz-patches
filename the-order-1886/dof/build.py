"""Append a reversible depth-of-field switch to the existing US 1.02 profile."""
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

# The enabled path calls the renderer labelled "Depth of Field".
pc=0x10a49d0
assert read(pc,10).hex()=='498dbea08900004c89ee'
assert relative(pc+10,'e8')==0x10ccee0
assert read(relative(0x10ccf17,'488d35'),15)==b'Depth of Field\0'
# The disabled pass is registered at object offset 0xaf18.
assert read(0x10a29f0,7).hex()=='4d8da718af0000'
assert read(relative(0x10a2b8a,'488d15'),24)==b'Depth of Field Disabled\0'
dest=0x10a49e1
assert read(dest,15).hex()=='498dbe18af0000ba080000004c89ee'
assert relative(dest+15,'e8')==0x1149a40
# Replace the whole first LEA with a short jump and a five-byte NOP.
patch=bytes([0xeb,dest-pc-2])+bytes.fromhex('0f1f440000')
base=(here.parent/'CUSA00785.xml').read_bytes()
root=ET.fromstring(base)
assert root.findtext('TitleID/ID')=='CUSA00785'
assert not any('depth of field' in m.get('Name').lower() for m in root.iter('Metadata'))
for line in root.iter('Line'):
    start=int(line.get('Address'),16)
    size=len(bytes.fromhex(line.get('Value').removeprefix('0x')))
    assert start+size<=pc or start>=0x10a49f5,hex(start)
assert base.rstrip().endswith(b'</Patch>')
out=base[:base.rindex(b'</Patch>')]+f'''  <Metadata Title="The Order 1886" Name="Disable depth of field" Note="Uses the built-in disabled pass. Tested statically on CUSA00785 01.02." Author="PS5-Workspace" PatchVer="1.0" AppVer="01.02" AppElf="eboot.bin">
    <PatchList>
      <Line Type="bytes" Address="{pc:#x}" Value="{patch.hex()}" />
    </PatchList>
  </Metadata>
</Patch>
'''.encode()
assert len(ET.fromstring(out).findall('Metadata'))==len(root.findall('Metadata'))+1
(here/'CUSA00785.xml').write_bytes(out)
print('OK',patch.hex(),hashlib.sha256(out).hexdigest())
