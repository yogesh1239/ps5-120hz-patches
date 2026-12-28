"""Usage: python test_patch.py GAME_FOLDER/eboot.bin   Runs the game's own code, before and after PPSA30223.xml, in an emulator."""
from pathlib import Path
import struct, sys
import xml.etree.ElementTree as ET
import unicorn
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_MEM, X86_REG_RIP
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE
from unicorn.x86_const import *
from build import code_of, ENTRIES, OPEN, OPEN_SLOT, OPEN_PAGE, CHECK, SWITCH, REFRESH, CAVE, CAVE_END

d = Path(sys.argv[1]).read_bytes()
old = code_of(d)
RODATA = d[0x1CFA6D0:0x1CFA6D0+0x40FCF8]            # loaded at 0x1cec000

def apply(name):
    new = bytearray(old)
    for m in ET.parse(Path(__file__).with_name('PPSA30223.xml')).iterfind('.//Metadata'):
        if m.get('Name') == name:
            for line in m.iterfind('.//Line'):
                mask = bytes.fromhex(line.get('Address')); assert new.count(mask) == 1
                at = new.index(mask) + int(line.get('Offset'), 0); v = bytes.fromhex(line.get('Value')); new[at:at+len(v)] = v
    return bytes(new)

fps = apply(ENTRIES[0][0])
allowed = [(CAVE, CAVE_END), (0x1C773BF, 0x1C773C4), (0x18D49BD, 0x18D49D3), (0x18D49D9, 0x18D49E4), (0x14C6B2A, 0x14C6B30)]
assert all(any(a <= i < b for a, b in allowed) for i in range(len(old)) if old[i] != fps[i])

STACK, HEAP, END, LIB = 0x20000000, 0x30000000, 0x10000000, 0x10010000 + OPEN_PAGE

def emu(code, stubs):
    """stubs: address -> function(uc) returning rax; the call is skipped."""
    uc = Uc(UC_ARCH_X86, UC_MODE_64)
    uc.mem_map(0, 0x4000000); uc.mem_write(0, code); uc.mem_write(0x1CEC000, RODATA)
    for a in (STACK, HEAP, END): uc.mem_map(a, 0x100000)
    def hook(uc, a, n, _):
        if a in stubs:
            sp = uc.reg_read(UC_X86_REG_RSP); assert sp % 16 == 8, 'stack not aligned at a call'
            uc.reg_write(UC_X86_REG_RAX, stubs[a](uc) & 0xFFFFFFFFFFFFFFFF)
            uc.reg_write(UC_X86_REG_RIP, struct.unpack('<Q', uc.mem_read(sp, 8))[0]); uc.reg_write(UC_X86_REG_RSP, sp + 8)
    uc.hook_add(UC_HOOK_CODE, hook)
    uc.reg_write(UC_X86_REG_RSP, STACK + 0x80000); uc.reg_write(UC_X86_REG_RBP, STACK + 0x90000)
    return uc

SAVED = [UC_X86_REG_RBX, UC_X86_REG_R12, UC_X86_REG_R13, UC_X86_REG_R14, UC_X86_REG_R15, UC_X86_REG_RBP, UC_X86_REG_RSP]

def open_display(handle, bus, supported, switched, lib=LIB):
    """Runs the patched call at 0x1c773bf. Returns (what was called, refresh rate and the two results the game remembers)."""
    log = []
    args = lambda uc: tuple(uc.reg_read(r) for r in (UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_RDX, UC_X86_REG_RCX, UC_X86_REG_R8))
    def spoil(uc):
        for r in (UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_RSI, UC_X86_REG_RDI, UC_X86_REG_R8, UC_X86_REG_R9, UC_X86_REG_R10, UC_X86_REG_R11): uc.reg_write(r, 0xBAD)
    def opened(uc): log.append(('open',) + args(uc)[:4]); spoil(uc); return handle
    def check(uc): log.append(('check',) + args(uc)); spoil(uc); return supported
    def switch(uc): log.append(('switch',) + args(uc)); spoil(uc); return switched
    uc = emu(fps, {OPEN: opened, lib + CHECK: check, lib + SWITCH: switch})
    uc.mem_write(OPEN_SLOT, struct.pack('<Q', lib))
    for i, r in enumerate(SAVED[:5]): uc.reg_write(r, 0x1000 + i)
    before = [uc.reg_read(r) for r in SAVED]
    for r, v in ((UC_X86_REG_EDI, 0xFF), (UC_X86_REG_ESI, bus), (UC_X86_REG_EDX, 0), (UC_X86_REG_ECX, 0)): uc.reg_write(r, v)
    uc.emu_start(0x1C773BF, 0x1C773C4)
    assert [uc.reg_read(r) for r in SAVED] == before
    assert uc.reg_read(UC_X86_REG_EAX) == handle & 0xFFFFFFFF
    return log, struct.unpack('<3I', uc.mem_read(REFRESH, 12))

NOT = 0xFFFFFFFF
o, c, s = ('open', 0xFF, 0, 0, 0), ('check', 7, 15, 0, 0, 0), ('switch', 7, 15, 0, 0, 0)
assert open_display(7, 0, 1, 0) == ([o, c, s], (120, 1, 0))
assert open_display(7, 0, 0, 0) == ([o, c], (60, 0, NOT))                                 # screen or permission says no
assert open_display(7, 0, 0x80290001, 0) == ([o, c], (60, 0x80290001, NOT))
assert open_display(7, 0, 1, 0x80290001) == ([o, c, s], (60, 1, 0x80290001))              # the switch fails
assert open_display(7, 0, 1, 0, LIB + 0x40) == ([o], (60, NOT, NOT))                      # address looks wrong
assert open_display(0x80290009, 0, 1, 0) == ([o], (60, NOT, NOT))                         # the display does not open
assert open_display(7, 1, 1, 0) == ([('open', 0xFF, 1, 0, 0)], (0, 0, 0))                 # not the main output: untouched

def frames(code, mode, cap, refresh, real, count=1, force60=False, hidden=False):
    """Runs the middle of the timing function (0x18d45a0). Returns (refreshes per frame, sum of game time in ns)."""
    uc = emu(code, {})
    uc.mem_write(0x2286C0C, struct.pack('<I', mode)); uc.mem_write(REFRESH, struct.pack('<I', refresh))
    uc.mem_write(0x241B0B0, struct.pack('<I', 0x20 if force60 else 0))
    uc.mem_write(0x241B578, struct.pack('<Q4I', HEAP, 32, 0, 0, 0))   # list of time already paid: buffer, size, count, first, next
    uc.mem_write(HEAP + 0x1000, bytes([cap])); uc.mem_write(0x241B9F0, struct.pack('<QIII', HEAP + 0x1000, 1, cap != 0, 0))
    total = 0
    for i in range(count):
        uc.reg_write(UC_X86_REG_EBX, real(i)); uc.reg_write(UC_X86_REG_ECX, real(i))
        uc.reg_write(UC_X86_REG_EFLAGS, 0x42 if cap == 0 else 2)      # result of the comparison before 0x18d476d
        uc.reg_write(UC_X86_REG_R15, 4 if hidden else 0)
        uc.emu_start(0x18D476D, 0x18D49E4)
        total += uc.reg_read(UC_X86_REG_EBX)
    return uc.reg_read(UC_X86_REG_EDI), total

at = lambda ns: lambda i: ns
MODE = {n: struct.unpack('<I', c[0x14C6B2C:0x14C6B30])[0] for n, c in (('old', old), ('new', fps))}
assert MODE == {'old': 3, 'new': 1}
assert frames(old, 3, 0, 0, at(16666666))[0] == 1 and frames(old, 3, 4, 0, at(33333333))[0] == 2
assert [frames(fps, 1, cap, 120, at(8333333))[0] for cap in (0, 1, 2, 3, 4)] == [1, 1, 1, 2, 4]    # 120, 120, 90, 60, 30 fps
assert [frames(fps, 1, cap, 60, at(16666666))[0] for cap in (0, 3, 4)] == [0, 1, 2]                # screen stays at 60 Hz
assert frames(fps, 1, 0, 120, at(8333333), force60=True)[0] == 2
assert frames(fps, 1, 0, 0, at(8333333))[0] == 0                                                    # before the display opens
# Game time follows real time at any speed, also when it varies.
for real in (at(8333333), at(11000000), at(16666666), at(25000000), lambda i: (8000000, 12000000, 9000000, 21000000)[i % 4]):
    want, got = sum(real(i) for i in range(240)), frames(fps, 1, 0, 120, real, 240)[1]
    assert abs(got / want - 1) < 0.01, (want, got)
# Why the refresh rate matters: a 60 fps scene shown at 120 would run at double speed.
assert frames(fps, 1, 3, 120, at(8333333), 240)[1] > 1.9 * 240 * 8333333

# Hidden scenes: real time up to 1/60 s; the original game and the other modes always count the fixed time.
hid = lambda code, mode, cap, ns: frames(code, mode, cap, 120, at(ns), hidden=True)[1]
assert [hid(fps, 1, 0, ns) for ns in (8400000, 12000000, 16666666, 16666667, 90000000)] == [8400000, 12000000, 16666666, 16666666, 16666666]
assert abs(frames(fps, 1, 0, 120, at(16666666), 120, hidden=True)[1] / 2e9 - 1) < 0.01
for cap in (2, 3, 4): assert hid(fps, 1, cap, 20000000) == hid(old, 1, cap, 20000000)
assert hid(old, 3, 0, 20000000) == 16666666 and hid(old, 1, 0, 16666666) == 8333333

def size(name, pro=1):
    code = apply(name) if name else old
    uc = emu(code, {0x1C89B60: lambda uc: 1, 0x1C883A0: lambda uc: 1})
    uc.mem_write(0x2286BB8, struct.pack('<II', 3840, 2160)); uc.mem_write(0x22BFB58, struct.pack('<Q', HEAP)); uc.mem_write(HEAP + 0xE9, bytes([pro]))
    uc.emu_start(0x14C7988, 0x14C79A8)
    kind, picked = uc.mem_read(0x22F2400 + 0x1284D4, 2)
    quality = struct.unpack('<8I', RODATA[0x203F3C0-0x1CEC000:][:32])[picked & 7]
    ratio = (1, 1.5, 1.7, 2, 2.5)[quality]          # table at 0x20facb0
    return kind, tuple(round(x / ratio) + 1 & ~1 for x in (3840, 2160))

assert size(None, 0)[0] == 5
assert size(None) == (6, (2260, 1272))
assert [size(e[0]) for e in ENTRIES[1:4]] == [(6, (1536, 864)), (6, (1920, 1080)), (6, (2560, 1440))]
# The mod's colour block (the same in all its 113 files), read by the original loader, must give the same memory as the patch.
MOD = {'curve': 0, 'den': [0] * 5, 'gain': 1, 'hue': [0] * 5, 'hue_params_h': [0] * 12, 'hue_params_s': [1] * 12, 'middle0': 0, 'middle1': 0,
    'offset': 0, 'sat': [1] * 5, 'tone_curve_tangent0_ds': 1, 'tone_curve_tangent0_dt': 1, 'tone_curve_tangent0_p': 0, 'tone_curve_tangent1_ds': 1,
    'tone_curve_tangent1_dt': 1, 'tone_curve_tangent1_p': 1, 'tone_curve_tangent_sat': 0, 'val': [1] * 5, 'white_balance': 6500}

def avx(uc, i, regs):
    """The emulator has no AVX. Runs the few such instructions this loader uses."""
    a, b = i.operands[:2]
    def where(o):
        base = i.address + i.size if o.mem.base == X86_REG_RIP else uc.reg_read(getattr(unicorn.x86_const, 'UC_X86_REG_' + i.reg_name(o.mem.base).upper()))
        assert o.mem.index == 0; return base + o.mem.disp
    vec = lambda o: i.reg_name(o.reg)[1:]
    if i.mnemonic in ('vxorps', 'vpxor'):
        assert a.reg == b.reg == i.operands[2].reg; regs[vec(a)] = bytes(32)
    elif i.mnemonic == 'vpshufd':
        assert i.operands[2].imm == 0; regs[vec(a)] = regs[vec(b)][:4] * 4 + bytes(16)
    elif i.mnemonic == 'vpermilps':
        v, k = bytes(uc.mem_read(where(b), 16)), i.operands[2].imm
        regs[vec(a)] = b''.join(v[4*x:4*x+4] for x in (k & 3, k >> 2 & 3, k >> 4 & 3, k >> 6)) + bytes(16)
    else:
        assert i.mnemonic in ('vmovups', 'vmovdqu', 'vmovd', 'vmovss', 'vmovq'), i
        n = {'vmovd': 4, 'vmovss': 4, 'vmovq': 8}.get(i.mnemonic, a.size)
        if a.type == X86_OP_MEM: uc.mem_write(where(a), regs[vec(b)][:n])
        else: regs[vec(a)] = (bytes(uc.mem_read(where(b), n)) if b.type == X86_OP_MEM else uc.reg_read(UC_X86_REG_EAX).to_bytes(4, 'little')).ljust(32, b'\0')
    uc.reg_write(UC_X86_REG_RIP, i.address + i.size)

def colours(code, version, reading, block):
    log = []
    def field(kind, many):
        def run(uc):
            desc = uc.reg_read(UC_X86_REG_RDX if many else UC_X86_REG_RSI)
            name, to, n = struct.unpack('<QQI', uc.mem_read(desc, 20))
            name = bytes(uc.mem_read(name, 64)).split(b'\0')[0].decode().removeprefix('m_data.m_'); log.append((name, to))
            if reading and name in block:
                v = block[name] if many else [block[name]]; assert not many or len(v) == n
                uc.mem_write(to, struct.pack(f'<{len(v)}{kind}', *v))
            return 0
        return run
    uc = emu(code, {0x262D30: field('f', 1), 0x2F8140: field('i', 1), 0x1F8B40: field('i', 0), 0x8F180: field('f', 0)})
    regs, cs = {}, Cs(CS_ARCH_X86, CS_MODE_64); cs.detail = True
    def vector(uc, a, n, _):
        raw = bytes(uc.mem_read(a, 15))
        if raw[0] in (0xC4, 0xC5): avx(uc, next(cs.disasm(raw, a)), regs)
    uc.hook_add(UC_HOOK_CODE, vector, begin=0x8D6560, end=0x8D71DF)
    uc.mem_write(0x2265B88, struct.pack('<Q', HEAP + 0x8000)); uc.mem_write(HEAP + 0x8000, struct.pack('<Q', 0x1234567))
    uc.mem_write(HEAP + 0x100, struct.pack('<QB', HEAP + 0x9000, 2 if reading else 1)); uc.mem_write(HEAP + 0x1000, b'\xCC' * 0x200)
    sp = STACK + 0x80000 - 8; uc.reg_write(UC_X86_REG_RSP, sp); uc.mem_write(sp, struct.pack('<Q', END))
    for i, r in enumerate(SAVED[:5]): uc.reg_write(r, 0x1000 + i)
    before = [uc.reg_read(r) for r in SAVED[:6]]
    for r, v in ((UC_X86_REG_RDI, HEAP + 0x1000), (UC_X86_REG_RSI, HEAP + 0x100), (UC_X86_REG_EDX, version)): uc.reg_write(r, v)
    uc.emu_start(0x8D6560, END)
    assert [uc.reg_read(r) for r in SAVED[:6]] == before and uc.reg_read(UC_X86_REG_RSP) == sp + 8
    return bytes(uc.mem_read(HEAP + 0x1000, 0x200)), log

for entry, colour in ((4, 1), (5, 1.09)):
    code = apply(ENTRIES[entry][0])
    assert all(0x8D658E <= i < 0x8D6594 or 0x8D6627 <= i < 0x8D6953 for i in range(len(old)) if old[i] != code[i])
    want, log = colours(old, 6, True, MOD | {'hue_params_s': [colour] * 12})
    assert {n for n, _ in log} == set(MOD)
    for version in (0, 5, 6, 7): assert colours(code, version, True, {}) == (want, [])
    assert colours(code, 7, False, {}) == colours(old, 7, False, {}) and len(colours(code, 7, False, {})[1]) == 21      # saving

print('OK: colours, output request, refreshes per frame, game time and PSSR quality. Real output, pacing and speed need a PS5.')
