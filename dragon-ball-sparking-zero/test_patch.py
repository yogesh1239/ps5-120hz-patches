"""python test_patch.py eboot.bin (x86-64 Linux). Applies PPSA15210.xml like Patch Manager and runs the changed code on this
PC's processor, in a private copy. (Unicorn does not work for this: it treats three-operand AVX instructions as two-operand ones.)"""
import ctypes, mmap, struct, sys
import xml.etree.ElementTree as ET
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes(); CODE = 0x5e0d9dc
xml = ET.parse(Path(__file__).with_name('PPSA15210.xml')).getroot()
stock = bytearray(raw[0x4000:0x4000 + CODE]); new = bytearray(stock)
for meta in xml.iter('Metadata'):
    for l in meta.iter('Line'):
        m, v = bytes.fromhex(l.get('Address')), bytes.fromhex(l.get('Value'))
        assert new.count(m) == 1, l.attrib
        p = new.index(m) + int(l.get('Offset'), 0); new[p:p + len(v)] = v
STEP, DELTA, TOTAL, OBJ, TRAMPOLINE = 0x8818d6c, 0x84e5050, 0x863b668, 0x8900000, 0x8910000


class Machine:
    """The program's code and constants in memory that may run. Addresses are the program's own."""
    def __init__(self, code):
        self.m = mmap.mmap(-1, 0x8920000, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
        self.base = ctypes.addressof(ctypes.c_char.from_buffer(self.m))
        self.write(0, bytes(code)); self.write(0x5e10000, raw[0x5e14000:0x5e14000 + 0x15036c9])
        # call(target, rbx, r13, rdi, out): out = xmm0, rax, rcx
        self.write(TRAMPOLINE, bytes.fromhex('53 4155 4156 4150 4150 4889f8 4889f3 4989d5 4889cf ffd0 4158 f3410f1100 49894008 49894810 4158 415e 415d 5b c3'))
        self.go = ctypes.CFUNCTYPE(None, *[ctypes.c_uint64] * 5)(self.base + TRAMPOLINE); self.out = ctypes.create_string_buffer(24)
    def write(self, a, b): self.m[a:a + len(b)] = b
    def read(self, a, n): return self.m[a:a + n]
    def run(self, at, end=None, rbx=0, r13=0, rdi=0):
        """Runs from at to end (or to the function's own return). Pointers are given as program addresses."""
        if end: keep = self.read(end, 1); self.write(end, b'\xc3')
        self.go(self.base + at, self.base + rbx, r13, self.base + rdi, ctypes.addressof(self.out))
        if end: self.write(end, keep)
        x, _, rax, rcx = struct.unpack('<fIQQ', self.out.raw); return x, rax - self.base, rcx - self.base


f = lambda u, a: struct.unpack('<f', u.read(a, 4))[0]
d = lambda u, a: struct.unpack('<d', u.read(a, 8))[0]
near = lambda a, b, e=1e-4: abs(a - b) <= e
s, n = Machine(stock), Machine(new)


def clock(u, dt):
    """The end of the engine's clock function."""
    u.write(DELTA, struct.pack('<d', dt)); assert u.run(0x4cadb5d, 0x4cadb77)[1:] == (TOTAL, DELTA)


for dt in (1 / 120, 1 / 85, 1 / 60, 1 / 30, 0.3):
    a = d(n, TOTAL); clock(n, dt)
    assert near(d(n, TOTAL) - a, dt, 1e-9) and near(f(n, STEP), min(dt, 1 / 30), 1e-7), dt
print('OK: the step is the real frame time, at most 1/30 s; the game clock still gets every frame time')

for at, end, target in ((0x1d5ded7, 0x1d5dedf, 'widget'), (0x1e876b9, 0x1e876c1, 'battle screen')):
    clock(n, 1 / 85); assert near(n.run(at, end)[0], 1 / 85, 1e-7) and near(s.run(at, end)[0], 1 / 60, 1e-7), target
print('OK: slow motion clocks')


def blend(u, fps, seconds, up, start):
    u.write(OBJ + 0x2560, struct.pack('<ff', start, 5.0))
    for _ in range(round(fps * seconds)): clock(u, 1 / fps); u.run(0x1b74719, 0x1b74764, rbx=OBJ, r13=up)
    return f(u, OBJ + 0x2560)


for up, start in ((1, 0.0), (0, 2.0)):
    want = blend(s, 60, 1, up, start)
    for fps in (60, 85, 120): assert near(blend(n, fps, 1, up, start), want, 1e-3), (up, fps)
print('OK: character blend; the original at 120 would give', round(blend(s, 120, 1, 1, 0.0), 2), 'instead of', round(blend(s, 60, 1, 1, 0.0), 2))


def gauge(u, fps, seconds, rising, dropping, start, goal, hold):
    """The whole battle gauge update 0x1f4e4a0(owner). Its one call (a sound or effect when the state changes) is skipped."""
    own, g = OBJ, OBJ + 0x2000
    u.write(OBJ, bytes(0x4000)); u.write(0x166f500, b'\xc3')
    u.write(own + 0x3ec, b'\1'); u.write(own + 0x3f0, struct.pack('<Q', u.base + g)); u.write(own + 0x404, struct.pack('<f', hold))
    u.write(g + 0x3f8, struct.pack('<fff', start, goal, 1.0)); u.write(g + 0x404, struct.pack('<f', 1.0))
    u.write(g + 0x40c, bytes([dropping])); u.write(g + 0x40f, bytes([rising]))
    for _ in range(round(fps * seconds)):
        clock(u, 1 / fps); u.run(0x1f4e4a0, rdi=own)
    return f(u, g + 0x3f8), f(u, own + 0x404)


for case in ((0.5, 1, 0, 0.1, 0.9, 0.0), (0.5, 0, 0, 0.9, 1.0, 0.0), (0.1, 0, 1, 0.9, 1.0, 0.7), (0.1, 1, 0, 0.5, 0.5, 0.0)):
    want = gauge(s, 60, *case)
    for fps in (60, 120): assert all(near(a, b, 2e-3) for a, b in zip(gauge(n, fps, *case), want)), (case, fps, gauge(n, fps, *case), want)
print('OK: battle gauges')


def settings(u):
    vals = OBJ + 0x3100
    for i, (g, v) in enumerate(((0x87e90a8, 25.), (0x87e90c0, 100.), (0x87e91b0, 2.), (0x87e90d8, 16.6), (0x87e9168, 2.), (0x87e90f0, 10.), (0x87e9150, .9))):
        u.write(g, struct.pack('<Q', u.base + vals + 16 * i)); u.write(vals + 16 * i, struct.pack('<ff', v, v))
    u.write(0x25e92c0, b'\x31\xc0\xc3'); u.write(0x25e6010, b'\x31\xc0\xc3')
    u.run(0x46730b0, rdi=OBJ + 0x3800); return [struct.unpack('<9I', u.read(OBJ + 0x3800, 36))[i] for i in range(9)]


a, b = settings(s), settings(n); fl = lambda i: struct.unpack('<f', struct.pack('<I', i))[0]
assert [i for i in range(9) if a[i] != b[i]] == [2, 4] and near(fl(a[2]), .25) and near(fl(b[2]), .5) and near(fl(a[4]), 16.6) and near(fl(b[4]), 8.9)
print('OK: resolution target 16.6 -> 8.9 ms, smallest size 25 -> 50 %, the other settings unchanged')
