"""Build CUSA03694 test profiles from the US 1.11 executable and pinned GR2fork XML."""
from pathlib import Path
from hashlib import sha256
import sys, struct, subprocess, tempfile, itertools
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
def checked(path, digest):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected input: {path}")
    return data

game = checked(sys.argv[1], '151e6d48a98c045241ebe6abb8404f0c8d7932ca11d0c3886099f63f04146299')
jun = ET.fromstring(checked(sys.argv[2], 'bae17a069cf21c3691c2ed9732e1226a393b813c853934d60aef7e780702f43b')).findall('Metadata')
root = ET.parse(here/'../../tools/neoenabler-14.00/source/xml/GravityRush2_CUSA03694.xml').getroot()
root.find('TitleID').clear()
ET.SubElement(root.find('TitleID'),'ID').text = 'CUSA03694'
def original(a, size):
    for va,offset,length in [(0x400000,0xbbf0,0x165c518),(0x1a60000,0x1668650,0xa6678),(0x1b08000,0x170f8d0,0x17e548)]:
        if va <= a and a+size <= va+length:
            return game[offset+a-va:offset+a-va+size]
    raise ValueError(hex(a))

def helper():
    with tempfile.TemporaryDirectory() as t:
        def run(*args):
            subprocess.run(args,cwd=t,check=True)
        run('as','--64',here/'timing.s','-o','t.o')
        run('ld','-Ttext=0x18ab5c0','-e','scale','--defsym=resume_scale=0x50bdc9',
            '--defsym=resume_micros=0x861028','--defsym=frame_us=0x1f585c8','t.o','-o','t')
        run('objcopy','-O','binary','-j','.text','t','t.bin')
        return Path(t,'t.bin').read_bytes()

def entries(m):
    for l in m.iter('Line'):
        v=l.get('Value')
        if l.get('Type')=='bytes64':
            v=struct.pack('<Q',int(v,0))
        elif l.get('Type')=='bytes32':
            v=struct.pack('<I',int(v,0))
        else:
            assert l.get('Type')=='bytes'
            v=bytes.fromhex(v)
        yield int(l.get('Address'),16),v

def add(index,name,note,high=False,dynamic=False):
    src=jun[index]
    m=ET.SubElement(root,'Metadata',Title=root.find('Metadata').get('Title'),Name=name,
        Author=src.get('Author')+(' + local timing adaptation' if dynamic else ''),
        Note='Experimental. '+note,PatchVer=src.get('PatchVer'),AppVer='01.11',AppElf='eboot.bin')
    if high:
        m.set('NeoRequires','120hz')
    dest=ET.SubElement(m,'PatchList')
    data=dict(entries(src))
    if dynamic:
        def jump(a,b):
            return b'\xe9'+struct.pack('<i',b-a-5)
        code=helper()
        assert len(code)<=256 and not any(original(0x18ab5c0,len(code)))
        assert original(0x84e03f,7).hex()=='48890d82a57001'
        assert original(0x861023,5).hex()=='be32820000'
        body=bytearray(data[0x50bd90])
        assert body[49:57].hex()=='c5fa10051bfdffff'
        body[49:57]=jump(0x50bdc1,0x18ab5c0)+b'\x90'*3
        data[0x50bd90]=body
        del data[0x861024]
        data[0x861023]=jump(0x861023,0x18ab5e0)
        data[0x18ab5c0]=code
    for a,b in sorted(data.items()):
        ET.SubElement(dest,'Line',Type='bytes',Address=f'0x{a:08x}',Value=b.hex())

for idx,hz in [(5,60),(7,120)]:
    add(idx,f'Fixed {hz} FPS (Junmin Lee v5)',f'Use only one FPS entry. Slows below {hz} FPS. '+('Requires 120 Hz.' if hz==120 else 'Keep 120 Hz off.'),hz==120)
add(7,'Variable FPS up to 120 (VRR test)','Use alone at stock resolution first. Some timers still assume 120 FPS.',True,True)
for i in [0,1,2,3,11,*range(49,59)]:
    note=jun[i].get('Note','')
    if i==11: note='Standalone at 30 FPS only. Already in v5 profiles.'
    add(i,jun[i].get('Name'),note[:300])

mods=root.findall('Metadata')
groups=[]
for i,m in enumerate(mods):
    occupied=set()
    for a,b in entries(m):
        assert 0<len(b)<=256 and len(original(a,len(b)))==len(b)
        r=range(a,a+len(b))
        assert occupied.isdisjoint(r), (m.get('Name'),hex(a))
        occupied.update(r)
    groups.append(occupied)
for i,j in itertools.combinations(range(len(groups)),2):
    if groups[i]&groups[j] and not (j<4 or 4<=i<j<8 or 5<=i<8 and j==12 or 13<=i<j<=15):
        raise ValueError((mods[i].get('Name'),mods[j].get('Name'),hex(min(groups[i]&groups[j]))))
ET.indent(root)
ET.ElementTree(root).write(here/'CUSA03694.xml',encoding='utf-8',xml_declaration=True)
print(len(mods),'entries passed address and overlap checks')
