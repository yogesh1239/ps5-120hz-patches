"""Usage: python build.py GAME_FOLDER/eboot.bin   Writes PPSA02225.xml next to this file."""
from pathlib import Path
import struct, sys
import xml.etree.ElementTree as ET
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

SITE = 0x7370B7   # mov esi, 1 (output mode) before sceVideoOutConfigureOutput
START = 0x7370A9

d = Path(sys.argv[1]).read_bytes()
e = 0x20 + 32 * struct.unpack_from('<H', d, 24)[0]
assert d[e:e+4] == b'\x7fELF', 'not a decrypted PS5 eboot.bin'
seg = next(s for s in struct.iter_unpack('<4Q', d[32:e]) if s[0] & 0x800)
code = d[seg[1]:seg[1]+seg[2]]

mask = code[START:START+32]
assert code.count(mask) == 1 and d.count(mask) == 1, 'signature must be unique'
assert code[SITE:SITE+5] == bytes.fromhex('be01000000')

patched = bytearray(code)
patched[SITE+1] = 0x0F
ins = [(i.mnemonic, i.op_str) for i in Cs(CS_ARCH_X86, CS_MODE_64).disasm(bytes(patched[SITE:SITE+21]), SITE)]
assert ins[0] == ('mov', 'esi, 0xf') and ins[-1] == ('call', '0x1128e70'), ins
assert sum(a != b for a, b in zip(code, patched)) == 1

root = ET.Element('Patch')
ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA02225'
meta = ET.SubElement(root, 'Metadata', Title="Ghost of Tsushima Director's Cut",
    Name='Unlocked frame rate (120 Hz output)',
    Note='Experimental. Needs a 120 Hz display. Restart the game after switching.',
    Author='PS5-Workspace', PatchVer='0.1', AppVer='02.024.000', AppElf='eboot.bin', isEnabled='false')
ET.SubElement(ET.SubElement(meta, 'PatchList'), 'Line', Type='mask',
    Address=mask.hex(' '), Offset=hex(SITE + 1 - START), Value='0f')
ET.indent(root)
out = Path(__file__).with_name('PPSA02225.xml')
out.write_bytes(ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n')

line = ET.parse(out).find('.//Line')
at = code.index(bytes.fromhex(line.get('Address'))) + int(line.get('Offset'), 0)
assert at == SITE + 1 and code[at] == 1
print('OK: 1 byte at', hex(at))
