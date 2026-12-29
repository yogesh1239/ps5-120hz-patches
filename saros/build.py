"""python build.py mem.bin -> PPSA07631.xml, with a test. mem.bin: the main program of the running game (tools/frame-timer/dump.py), addresses from 0.
Needs capstone and unicorn. Saros 01.005.002, Unreal Engine 5."""
import struct, sys
import xml.etree.ElementTree as ET
import capstone, unicorn
from unicorn.x86_const import *
raw = open(sys.argv[1], 'rb').read()
RATE, CVAR = 0x90e87d4, 0x9110de8        # int: highest rate the screen accepts (60 or 120); pointer to rhi.EnableConsole120Fps
GETTER, JE = 0x10a9d4c, 0x10a9de2        # returns 60, or RATE if the setting is on
ADD, ONE = 0x4732fbb, 0x705fa78            # target = r.DynamicRes.FrameTimeBudget * (1.0 - over-budget headroom, which is 0 in this game)
TWO3 = next(i for i in range(0x7050000, 0x7100000, 4) if raw[i:i + 4] == struct.pack('<f', 2 / 3))
rip = lambda at, to: struct.pack('<i', to - at - 8)
assert raw[ADD:ADD + 8] == bytes.fromhex("c5fa5805") + rip(ADD, ONE) and raw[JE:JE + 2] == b'\x74\x06'
ENTRIES = [
    ('Unlocked frame rate (120 Hz output)', 'Experimental. Needs a 120 Hz screen, best with VRR. Restart the game after switching.', [(JE, b'\x90\x90')]),
    ('Lower automatic resolution (aims at 90 instead of 60)', 'Use it together with the unlocked frame rate. The picture gets softer in heavy scenes. Restart the game after switching.',
     [(ADD + 4, rip(ADD, TWO3))]),            # 16.67 ms * 1.0 -> 16.67 ms * 2/3 = 11.1 ms
]
root = ET.Element('Patch'); ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA07631'
for name, note, changes in ENTRIES:
    m = ET.SubElement(root, 'Metadata', Title='Saros', Name=name, Note=note, Author='PS5-Workspace', PatchVer='0.2', AppVer='01.005.002', AppElf='eboot.bin', isEnabled='false')
    lines = ET.SubElement(m, 'PatchList')
    for at, new in changes:
        mask = raw[at - 16:at + 16]; assert raw.count(mask) == 1, hex(at)
        ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset='0x10', Value=new.hex())
ET.indent(root); ET.ElementTree(root).write('PPSA07631.xml', encoding='utf-8', xml_declaration=True)

# test: apply the file as Patch Manager does, then run the changed code
new = bytearray(raw)
for l in ET.parse('PPSA07631.xml').iter('Line'):
    mask = bytes.fromhex(l.get('Address')); assert new.count(mask) == 1
    p = new.index(mask) + int(l.get('Offset'), 16); v = bytes.fromhex(l.get('Value')); new[p:p + len(v)] = v
print('changed bytes:', sum(a != b for a, b in zip(raw, new)))
def rate(image, supported, setting):
    u = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_64); size = (len(image) + 0xfff) & ~0xfff
    u.mem_map(0, size); u.mem_write(0, bytes(image)); H = 0x20000000; u.mem_map(H, 0x20000)
    put = lambda a, *q: u.mem_write(a, struct.pack('<%dQ' % len(q), *q))
    put(H + 0x100, H + 0x1000); put(H + 0x1000 + 0xb0, 0x92c68a)     # setting object; its "is it on" function = the plain one
    u.mem_write(H + 0x158, struct.pack('<i', setting)); put(CVAR, H + 0x100); u.mem_write(RATE, struct.pack('<i', supported))
    put(0x8f1b1a0, H + 0x2000); put(H + 0x10000, H + 0x10000)        # stack guard; thread block
    u.reg_write(UC_X86_REG_FS_BASE, H + 0x10000); u.reg_write(UC_X86_REG_RSP, H + 0x8000); put(H + 0x8000, 0x10)
    u.emu_start(GETTER, 0x10, count=500); assert u.reg_read(UC_X86_REG_RIP) == 0x10
    return u.reg_read(UC_X86_REG_EAX)
old_ = {(s, c): rate(raw, s, c) for s in (60, 120) for c in (0, 1)}; new_ = {(s, c): rate(new, s, c) for s in (60, 120) for c in (0, 1)}
assert old_ == {(60, 0): 60, (60, 1): 60, (120, 0): 60, (120, 1): 120} and new_ == {(60, 0): 60, (60, 1): 60, (120, 0): 120, (120, 1): 120}
i = next(capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64).disasm(bytes(new[ADD:ADD + 8]), ADD)); assert i.mnemonic == 'vaddss'
to = ADD + 8 + int.from_bytes(new[ADD + 4:ADD + 8], 'little', signed=True)
print('OK: rate with a 120 Hz screen 60 -> 120, with a 60 Hz screen stays 60; resolution target %.1f ms' % (16.6667 * struct.unpack_from('<f', new, to)[0]))
