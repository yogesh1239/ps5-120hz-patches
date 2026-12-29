"""Makes PPSA26344.xml from the program as it is in memory (or a decrypted eboot.bin image with addresses from 0) and checks it.
This copy of Ghost of Yotei 02.002.000 has four display calls replaced by nops, so the game never learns the screen's VRR
range and greys out its VRR section. The patch puts the calls back.
Usage: python3 build.py mem.bin   (needs capstone)"""
import struct, sys
import xml.etree.ElementTree as ET
import capstone
raw = open(sys.argv[1], 'rb').read()
INIT, STATUS = 0x17e68b0, 0x17e68f0          # import stubs that nothing calls any more: enable(), getStatus(handle, *status)
FIX = {0xdde555: INIT, 0xdde5fb: STATUS, 0xddf8f9: STATUS, 0xde05d3: STATUS}
AROUND = 12
root = ET.Element('Patch'); ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA26344'
m = ET.SubElement(root, 'Metadata', Title='Ghost of Yotei', Name='VRR and Uncapped options selectable', Note='Puts back four display calls that are missing in this copy of the game. Needs a 120 Hz VRR screen. Restart the game after switching.',
                  Author='PS5-Workspace', PatchVer='0.1', AppVer='02.002.000', AppElf='eboot.bin', isEnabled='false')
lines = ET.SubElement(m, 'PatchList'); new = bytearray(raw)
for at, to in FIX.items():
    assert raw[at:at + 5] == b'\x90' * 5 and raw[to:to + 2] == b'\xff\x25', hex(at)
    call = b'\xe8' + struct.pack('<i', to - at - 5); mask = raw[at - AROUND:at + 5 + AROUND]
    assert raw.count(mask) == 1, hex(at)
    ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset=hex(AROUND), Value=call.hex())
    new[at:at + 5] = call
# check: apply the file as Patch Manager does (search, then write at the offset, one line after the other)
ET.indent(root); ET.ElementTree(root).write('PPSA26344.xml', encoding='utf-8', xml_declaration=True)
test = bytearray(raw)
for l in ET.parse('PPSA26344.xml').iter('Line'):
    mask = bytes.fromhex(l.get('Address')); assert test.count(mask) == 1
    p = test.index(mask) + int(l.get('Offset'), 16); v = bytes.fromhex(l.get('Value')); test[p:p + len(v)] = v
assert test == new
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
for at, to in FIX.items():
    i = next(cs.disasm(bytes(test[at:at + 5]), at)); assert i.mnemonic == 'call' and int(i.op_str, 16) == to
    if to == STATUS: assert any(x in raw[at - 80:at] for x in (b'\x89\xc7', b'\x8b\x7b\x30', b'\x8b\x7f\x30')) and any(x in raw[at - 80:at] for x in (b'\x48\x8d\x75', b'\x48\x8d\xb5'))   # handle and buffer are set
print('OK: 4 calls,', sum(a != b for a, b in zip(raw, new)), 'bytes')
