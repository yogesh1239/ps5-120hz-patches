"""python3 -I build_xml.py mem.bin -> PPSA33286.xml, with a test. Needs an x86-64 PC with AVX; no extra packages.
mem.bin: the main program of the running game (tools/frame-timer/dump.py), addresses from 0. Silent Hill: Townfall 02.003.000."""
import ctypes, mmap, struct, sys
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).with_name('PPSA33286.xml')
raw = open(sys.argv[1], 'rb').read()
RATE, JE, PERF = 0xf040, 0xf06f, 0x4710787          # highest frame rate; its jump to "60"; Performance mode: mov edi, 60
FUNC, AT, END = 0x2f70a60, 0x2f70b70, 0x2f70bba     # reads all r.DynamicRes settings; the part for the time budget
REFS = dict(min=0x951e520, max=0x951e538, throttle=0x951e550, quant=0x951e658, budget=0x951e568, over=0x951e5b0, change=0x951e628, headroom=0x951e598, blend=0x951e610)
assert raw[JE - 2:JE + 4] == bytes.fromhex('84c974068b05') and raw[PERF:PERF + 5] == bytes.fromhex('bf3c000000')
assert raw[AT - 6:AT] == bytes.fromhex('c4c17a100486') and raw[AT:AT + 7] == b'\x4c\x8b\x35' + struct.pack('<i', REFS['over'] - AT - 7)

# Budget below 20 ms: * 2/3 (16.6 -> 11.1), else unchanged. Dropped: r.DynamicRes.OverBudgetGPUHeadRoomPercentage, 0 in this game.
f = lambda x: struct.pack('<f', x)
c = b'\xb8' + f(20.0) + b'\xc5\xf9\x6e\xc8' + b'\xc5\xf8\x2f\xc1' + b'\x73\x0d'       # mov eax, 20.0; vmovd xmm1, eax; vcomiss xmm0, xmm1; jae +13
c += b'\xb8' + f(2 / 3) + b'\xc5\xf9\x6e\xc8' + b'\xc5\xfa\x59\xc1'                    # mov eax, 2/3; vmovd xmm1, eax; vmulss xmm0, xmm0, xmm1
c += b'\xc5\xfa\x11\x43\x14'                                                           # vmovss [rbx+0x14], xmm0
c += b'\x4c\x8b\x35' + struct.pack('<i', REFS['change'] - (AT + len(c) + 7))           # mov r14, [change threshold], as before
c += b'\xeb' + bytes([END - (AT + len(c) + 2)]); c += b'\xcc' * (END - AT - len(c))    # jmp END

ENTRIES = [
    ('Unlocked frame rate (120 Hz output)', 'Experimental. For Performance mode. Quality mode loses its 30 fps limit too. Needs a 120 Hz screen, best with VRR. Restart the game after switching.',
     [(JE, b'\x90\x90'), (PERF, bytes.fromhex('bf78000000'))]),
    ('Lower automatic resolution (aims at about 94 instead of 62)', 'Use it together with the unlocked frame rate. The picture gets softer in heavy scenes. Restart the game after switching.', [(AT, c)]),
]
root = ET.Element('Patch'); ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA33286'
for name, note, changes in ENTRIES:
    m = ET.SubElement(root, 'Metadata', Title='SILENT HILL: Townfall', Name=name, Note=note, Author='PS5-Workspace', PatchVer='0.1', AppVer='02.003.000', AppElf='eboot.bin', isEnabled='false')
    lines = ET.SubElement(m, 'PatchList')
    for at, new in changes:
        mask = raw[at - 16:at + 16]; assert raw.count(mask) == 1, hex(at)
        ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset='0x10', Value=new.hex())
ET.indent(root); ET.ElementTree(root).write(OUT, encoding='utf-8', xml_declaration=True)

# test: apply the file as Patch Manager does, then run the game's own functions, before and after
new = bytearray(raw)
for l in ET.parse(OUT).iter('Line'):
    k = bytes.fromhex(l.get('Address')); assert new.count(k) == 1
    p = new.index(k) + int(l.get('Offset'), 16); v = bytes.fromhex(l.get('Value')); new[p:p + len(v)] = v
rest = bytearray(new)
for a, b in ((JE, JE + 2), (PERF, PERF + 5), (AT, END)): rest[a:b] = raw[a:b]
assert rest == raw                                          # nothing else changed

keep = []
def cell(t, *v): x = (t * len(v))(*v); keep.append(x); return ctypes.addressof(x)
def load(image):
    b = mmap.mmap(-1, (len(image) + 0xfff) & ~0xfff, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    b[:len(image)] = bytes(image); return b, ctypes.addressof(ctypes.c_char.from_buffer(b))
def ptr(b, a, v): b[a:a + 8] = struct.pack('<Q', v)
def code(b, a, s): b[a:a + len(s)] = s

def display(loaded, screen, asked):
    """highest frame rate, and the sync interval the game sets when it asks for a frame rate"""
    b, base = loaded; Q = ctypes.c_uint64
    code(b, 0x1000, b'\x31\xc0\xc3')                        # rhi.EnableConsole120Fps is off; also stands in for "set the setting"
    obj = cell(Q, cell(Q, *[base + 0x1000] * 64), 0); got = (ctypes.c_int * 1)(-1)
    b[0x930b330] = 1; ptr(b, 0x930b328, obj); b[0x92dc058:0x92dc05c] = struct.pack('<i', screen)
    ptr(b, 0x9131f08, cell(Q, 0x1234)); b[0x93bd590] = 1; ptr(b, 0x93bd588, obj); b[0x93bd580] = 1; ptr(b, 0x93bd578, 0)
    code(b, 0x6ba80, b'\x48\xb8' + struct.pack('<Q', ctypes.addressof(got)) + bytes.fromhex('8910 48c70700000000 48c7470800000000 c3'))  # note the number, empty text
    rate = ctypes.CFUNCTYPE(ctypes.c_int)(base + RATE)(); ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int)(base + 0x512580)(asked)
    return rate, got[0]

def budget(loaded, ms, thread):
    b, base = loaded; code(b, 0xbc3a0, b'\xb0' + bytes([thread]) + b'\xc3'); code(b, 0xb9090, b'\xb0\x00\xc3')
    vals = dict(min=45., max=90., throttle=0., quant=0, over=0., change=2., headroom=3.5, blend=.9)
    for n, a in REFS.items():
        ptr(b, a, cell(ctypes.c_float, *((ms, 999.) if thread else (999., ms))) if n == 'budget' else cell(ctypes.c_int if n == 'quant' else ctypes.c_float, vals[n], vals[n]))
    out = ctypes.create_string_buffer(0x40); ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(base + FUNC)(ctypes.addressof(out)); return out.raw

A, B = load(raw), load(new); asks = lambda image: image[PERF + 1]
for screen, old_, new_ in ((120, (60, 1), (120, 1)), (60, (60, 1), (60, -1))):       # -1: refused, the interval stays 1
    got = display(A, screen, asks(raw)), display(B, screen, asks(new)); print(f'{screen} Hz screen, Performance: (highest rate, sync interval) {got[0]} -> {got[1]}'); assert got == (old_, new_)
assert display(B, 120, 30) == (120, -1)                                              # Quality: 30 is refused at 120 Hz, no limit
for thread in (1, 0):
    for ms, want in ((16.6, 16.6 * 2 / 3), (41.7, 41.7), (33.3, 33.3), (0.0, 0.0)):
        o, n = budget(A, ms, thread), budget(B, ms, thread); got = [struct.unpack_from('<f', x, 0x14)[0] for x in (o, n)]
        assert abs(got[0] - ms) < 1e-4 and abs(got[1] - want) < 1e-4 and o[:0x14] == n[:0x14] and o[0x18:] == n[0x18:], (ms, got)
        if thread: print(f'resolution target {got[0]:.1f} -> {got[1]:.1f} ms')
print('OK')
