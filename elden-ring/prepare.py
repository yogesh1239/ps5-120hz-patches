from pathlib import Path
import sys,struct,xml.etree.ElementTree as ET
from source_layout import read_game
src,out=map(Path,sys.argv[1:])
code,param,_=read_game(src)
root=ET.fromstring('<Patch><TitleID><ID>PPSA04609</ID></TitleID></Patch>')
def toggle(name,note,*lines):
    group=ET.SubElement(root,'Metadata',Title='ELDEN RING',Name=name,Note=note,Author='PS5-Workspace',PatchVer='0.1',AppVer='01.018.001',AppElf='eboot.bin',isEnabled='false')
    patch=ET.SubElement(group,'PatchList')
    for addr,original,value in lines:
        mask=code[addr-8:addr+max(16,len(value))]
        if code.count(mask)!=1 or not mask[8:].startswith(bytes.fromhex(original)) or len(value)!=len(bytes.fromhex(original)):
            raise ValueError(hex(addr))
        ET.SubElement(patch,'Line',Type='mask',Address=mask.hex(' '),Offset='0x8',Value=value.hex())

toggle('Fixed 1440p render target','Experimental. Two-thirds scale on a 3840 x 2160 canvas. Use frame rate mode with RT off.',
       (0x24f66d9,'8b4dd08948308038000f84b7000000',b'\xb9'+struct.pack('<f',2/3)+bytes.fromhex('894830e9')+struct.pack('<i',0x24f679f-0x24f66e6)+b'\x66\x90'))
toggle('Raise 60 FPS target to 120','Experimental. Uses the native 120 FPS timer for the two 60 FPS presets. Leaves VSync unchanged.',
       (0x10545d9,'7feab302',struct.pack('<i',0x3b921bc-0x10545dd)))
toggle('Request 120 Hz output','Optional. Try if the display reports 60 Hz with 120 Hz enabled in param.json. Restart the game.',
       (0x2b30d28,'0f44c2',bytes.fromhex('0f1f00')),
       (0x2b2ff25,'448b7008',bytes.fromhex('456bf478')))
# Store both bounds, retain the incoming scale and select the native adaptive
# path via a short jump to 0x24f671b. No changes to frame timers.
toggle('Dynamic 1260p to 1620p','Disable fixed 1440p. Leave the FPS override off for stock timing. Assumes a 4K canvas.',
       (0x24f66d9,'8b4dd08948308038000f84b7000000448a50014584d2742a488d15f852b002',
        bytes.fromhex('48ba')+struct.pack('<ff',7/12,3/4)+bytes.fromhex('4889501c8b4dd08948304531d2eb29660f1f440000')))
ET.indent(root)
out.mkdir(exist_ok=True)
with (out/'PPSA04609.xml').open('xb') as f:
    ET.ElementTree(root).write(f,encoding='utf-8',xml_declaration=True)
with (out/'param.json').open('xb') as f:
    f.write(param.replace(b'"attribute3": 4096',b'"attribute3": 4160'))
