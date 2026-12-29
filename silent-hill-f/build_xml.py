"""python3 -I build_xml.py mem.bin -> PPSA21159.xml, with a test. Needs an x86-64 PC with AVX; no extra packages.
mem.bin: the main program of the running game (tools/frame-timer/dump.py), addresses from 0. Silent Hill f 01.003.000."""
import ctypes, mmap, struct, sys
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).with_name('PPSA21159.xml')
raw = open(sys.argv[1], 'rb').read()
FUNC, AT, END = 0x28ddc80, 0x28ddd90, 0x28dddda     # reads all r.DynamicRes settings; the part for the time budget
REFS = dict(min=0x7d5b9f8, max=0x7d5ba10, throttle=0x7d5ba28, quant=0x7d5bb30, budget=0x7d5ba40, over=0x7d5ba70, change=0x7d5bae8, headroom=0x7d5ba58, blend=0x7d5bad0)
assert raw[AT - 6:AT] == bytes.fromhex('c4c17a100486')          # vmovss xmm0, [r14+rax*4]: budget in ms

# The game writes the budget itself: 16.7 in normal play, 41.7 in some scenes. So the value is changed where it is used:
# below 20 ms: * 2/3 (16.7 -> 11.1), else unchanged. Dropped: r.DynamicRes.OverBudgetGPUHeadRoomPercentage, 0 in this game.
f = lambda x: struct.pack('<f', x)
c = b'\xb8' + f(20.0) + b'\xc5\xf9\x6e\xc8'                      # mov eax, 20.0; vmovd xmm1, eax
c += b'\xc5\xf8\x2f\xc1' + b'\x73\x0d'                            # vcomiss xmm0, xmm1; jae +13
c += b'\xb8' + f(2 / 3) + b'\xc5\xf9\x6e\xc8' + b'\xc5\xfa\x59\xc1'   # mov eax, 2/3; vmovd xmm1, eax; vmulss xmm0, xmm0, xmm1
c += b'\xc5\xfa\x11\x43\x14'                                      # vmovss [rbx+0x14], xmm0
c += b'\x4c\x8b\x35' + struct.pack('<i', REFS['change'] - (AT + len(c) + 7))  # mov r14, [change threshold], as before
c += b'\xeb' + bytes([END - (AT + len(c) + 2)])                    # jmp END
c += b'\xcc' * (END - AT - len(c))

mask = raw[AT - 16:AT + 16]; assert raw.count(mask) == 1
root = ET.Element('Patch'); ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA21159'
m = ET.SubElement(root, 'Metadata', Title='SILENT HILL f', Name='Lower automatic resolution (aims at about 100 instead of 67)',
                  Note='For the 120 fps version of the game, best with VRR. The picture gets softer in heavy scenes. Scenes that the game slows down itself keep their target. Restart the game after switching.',
                  Author='PS5-Workspace', PatchVer='0.1', AppVer='01.003.000', AppElf='eboot.bin', isEnabled='false')
ET.SubElement(ET.SubElement(m, 'PatchList'), 'Line', Type='mask', Address=mask.hex(' '), Offset='0x10', Value=c.hex())
ET.indent(root); ET.ElementTree(root).write(OUT, encoding='utf-8', xml_declaration=True)

# test: apply the file as Patch Manager does, then run the game's own function, before and after
new = bytearray(raw)
for l in ET.parse(OUT).iter('Line'):
    k = bytes.fromhex(l.get('Address')); assert new.count(k) == 1
    p = new.index(k) + int(l.get('Offset'), 16); v = bytes.fromhex(l.get('Value')); new[p:p + len(v)] = v
diff = [i for i in range(FUNC - 0x1000, END + 0x1000) if raw[i] != new[i]]
assert new[:FUNC] == raw[:FUNC] and new[END:] == raw[END:] and AT <= diff[0] and diff[-1] < END

def load(image):
    b = mmap.mmap(-1, (len(image) + 0xfff) & ~0xfff, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    b[:len(image)] = bytes(image); return b, ctypes.addressof(ctypes.c_char.from_buffer(b))

def run(loaded, budget, thread):
    b, base = loaded
    b[0xaa070:0xaa073] = b'\xb0' + bytes([thread]) + b'\xc3'     # "which copy of the settings": mov al, thread; ret
    b[0xa6ea0:0xa6ea3] = b'\xb0\x00\xc3'
    vals = dict(min=40., max=100., throttle=0., quant=0, budget=budget, over=0., change=2., headroom=10., blend=.9); keep = []
    for n, a in REFS.items():
        t = ctypes.c_int if n == 'quant' else ctypes.c_float
        cell = (t * 2)(vals[n], vals[n]) if n != 'budget' else (t * 2)(*((budget, 999.) if thread else (999., budget)))
        keep.append(cell); b[a:a + 8] = struct.pack('<Q', ctypes.addressof(cell))
    out = ctypes.create_string_buffer(0x40)
    ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(base + FUNC)(ctypes.addressof(out))
    return out.raw

A, B = load(raw), load(new)
for thread in (1, 0):
    for budget, want in ((16.7, 16.7 * 2 / 3), (41.7, 41.7), (33.3, 33.3), (20.0, 20.0), (0.0, 0.0)):
        old_, new_ = run(A, budget, thread), run(B, budget, thread); got = [struct.unpack_from('<f', x, 0x14)[0] for x in (old_, new_)]
        assert abs(got[0] - budget) < 1e-4 and abs(got[1] - want) < 1e-4, (budget, got)
        assert old_[:0x14] == new_[:0x14] and old_[0x18:] == new_[0x18:]     # every other setting is the same
        print(f'budget {budget}: game {got[0]:.1f} ms, patched {got[1]:.1f} ms')
print('changed bytes:', len(diff), '- OK')
