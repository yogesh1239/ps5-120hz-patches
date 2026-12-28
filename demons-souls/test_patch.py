"""Usage: python test_patch.py eboot.bin   Runs the game's own time step, before and after PPSA01341.xml, on this PC (x86-64 Linux).
Needs unicorn and capstone. Only small pieces that do arithmetic are run; the game itself is not started."""
from pathlib import Path
import ctypes, mmap, struct, sys
import xml.etree.ElementTree as ET
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE
from unicorn.x86_const import *
from build import FILE_OFFSET, OPEN, OPEN_SLOT, OPEN_PAGE, CHECK, SWITCH, FIXED, PHYSICS, CAVE, CAVE_END, PLACES, STEP_AT, display, step

old = Path(sys.argv[1]).read_bytes()
new = bytearray(old)
for line in ET.parse(Path(__file__).with_name('PPSA01341.xml')).iterfind('.//Line'):
    mask = bytes.fromhex(line.get('Address')); assert new.count(mask) == 1 and old.count(mask) == 1
    at = new.index(mask) + int(line.get('Offset'), 0); v = bytes.fromhex(line.get('Value')); new[at:at+len(v)] = v
new = bytes(new)
allowed = [(at + FILE_OFFSET, at + FILE_OFFSET + len(v)) for _, _, _, at, _, v in PLACES]
assert len(old) == len(new) and all(any(a <= i < b for a, b in allowed) for i in range(len(old)) if old[i] != new[i])

# The room for the added code: only the switched-off debug option leads there, and it is off by default.
cs = Cs(CS_ARCH_X86, CS_MODE_64)
func = list(cs.disasm(old[0xBDC820 + FILE_OFFSET:0xBDD620 + FILE_OFFSET], 0xBDC820))
into = [i.address for i in func if (i.mnemonic[0] == 'j' or i.mnemonic == 'call') and i.op_str.startswith('0x')
        and CAVE <= int(i.op_str, 16) < CAVE_END and not CAVE <= i.address < CAVE_END]
assert not into and func[-1].address > CAVE_END
gate = [i for i in func if i.address in (0xBDC9A9, 0xBDC9B0, 0xBDC9B3)]
assert [i.mnemonic for i in gate] == ['mov', 'cmp', 'jne'] and int(gate[2].op_str, 16) == CAVE_END
assert old[0xBE4FCD + FILE_OFFSET:][:14] == bytes.fromhex('c60534523a0200 c605ad513a0200')  # both copies of the switch = 0
for name, at, code in (('display', CAVE, display), ('step', STEP_AT, step)):
    listing = list(cs.disasm(new[at + FILE_OFFSET:at + FILE_OFFSET + len(code)], at))
    assert sum(i.size for i in listing) == len(code), name

# 1. Opening the display
STACK, END, LIB = 0x20000000, 0x10000000, 0x10010000 + OPEN_PAGE
KEPT = [UC_X86_REG_RBX, UC_X86_REG_R12, UC_X86_REG_R13, UC_X86_REG_R14, UC_X86_REG_R15, UC_X86_REG_RBP]

def open_display(handle, supported, switched, lib=LIB):
    log = []
    uc = Uc(UC_ARCH_X86, UC_MODE_64)
    uc.mem_map(0, 0x4000000); uc.mem_write(0, new[FILE_OFFSET:FILE_OFFSET + 0x2000000])
    for a in (STACK, END): uc.mem_map(a, 0x100000)
    uc.mem_write(OPEN_SLOT, struct.pack('<Q', lib))
    answers = {OPEN: ('open', handle), lib + CHECK: ('check', supported), lib + SWITCH: ('switch', switched)}
    def hook(uc, a, n, _):
        if a in answers:
            sp = uc.reg_read(UC_X86_REG_RSP); assert sp % 16 == 8, 'stack not aligned at a call'
            log.append((answers[a][0],) + tuple(uc.reg_read(r) for r in (UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EDX, UC_X86_REG_ECX, UC_X86_REG_R8D)))
            for r in (UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_RSI, UC_X86_REG_RDI, UC_X86_REG_R8, UC_X86_REG_R9, UC_X86_REG_R10, UC_X86_REG_R11): uc.reg_write(r, 0xBAD)
            uc.reg_write(UC_X86_REG_RAX, answers[a][1] & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RIP, struct.unpack('<Q', uc.mem_read(sp, 8))[0]); uc.reg_write(UC_X86_REG_RSP, sp + 8)
    uc.hook_add(UC_HOOK_CODE, hook)
    for i, r in enumerate(KEPT): uc.reg_write(r, 0x20090000 + i * 64)
    uc.reg_write(UC_X86_REG_R8D, 7)
    uc.reg_write(UC_X86_REG_RSP, STACK + 0x80000)
    uc.emu_start(0x90AE7A, 0x90AE91)
    assert uc.reg_read(UC_X86_REG_RSP) == STACK + 0x80000 and [uc.reg_read(r) for r in KEPT] == [0x20090000 + i * 64 for i in range(6)]
    assert uc.reg_read(UC_X86_REG_EAX) == handle & 0xFFFFFFFF
    assert log[0][:5] == ('open', 0xFF, 0, 0, 0)
    assert all(l[1:] == (handle, 15, 0, 0, 0) for l in log[1:]), log
    return [l[0] for l in log]

assert open_display(5, 1, 0) == ['open', 'check', 'switch']
assert open_display(5, 1, 0x80290001) == ['open', 'check', 'switch']
assert open_display(5, 0, 0) == ['open', 'check']
assert open_display(0x80290001, 1, 0) == ['open']
assert open_display(5, 1, 0, LIB + 0x40) == ['open']       # another firmware: nothing is called

# 2. The time step
N = 0x3000000
class Clock:
    """A private copy of the program in memory, with a clock that the test sets."""
    def __init__(s, program):
        s.m = m = mmap.mmap(-1, N + 0x400000, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
        body = program[FILE_OFFSET:FILE_OFFSET + N]; m[0:len(body)] = body
        s.base = ctypes.addressof(ctypes.c_char.from_buffer(m))
        s.T = N; G = N + 0x1000; R = N + 0x10000; s.D = N + 0x300000; s.P = N + 0x310000; s.C = N + 0x9000
        s.w(0x831B70, b'\xc5\xfb\x10\x05' + struct.pack('<i', s.C - 0x831B78) + b'\xc3')      # the clock: load a number, return
        s.w(0xB21554 - 4, b'\xc5\xfa\x10\x05' + struct.pack('<i', FIXED - 0xB21558) + b'\xc3')  # "fixed step" getter, as in the game
        for a, v in ((0x2F662A8, R), (0x2F0A988, s.D), (PHYSICS, s.P), (s.T, G), (G + 0x2D50, N + 0x8000), (0x2EE5228, G),
                     (0x2F79030, N + 0x8010), (0x2F78E30, N + 0x8020), (0x2F78F30, N + 0x8030)):
            s.w(a, struct.pack('<Q', s.base + v))
        s.w(R + 0x229800, struct.pack('<i', 1))
        for a, v in ((N + 0x8010, 1.0), (N + 0x8020, -1.0), (N + 0x8030, 0.1)): s.f(a, v)      # the game's defaults
        s.call = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int)(s.base + 0xB280E0)
    def w(s, a, b): s.m[a:a+len(b)] = b
    def f(s, a, v): s.w(a, struct.pack('<f', v))
    def r(s, a): return struct.unpack('<f', s.m[a:a+4])[0]
    def run(s, frames, hz=59.94, rounding=1, paused=0):
        s.w(s.T + 8, bytes(0x40)); s.w(s.T + 0x34, struct.pack('<i', -1)); s.f(s.D + 0x28, hz); s.w(N + 0x8000, bytes([rounding]))
        t, out = 5.0, []
        for d in frames:
            t += d; s.w(s.C, struct.pack('<d', t)); s.call(s.base + s.T, paused)
            assert s.r(s.T + 0x20) == s.r(s.T + 0x24)
            out.append((s.r(s.T + 0x20), s.r(s.P + 0x2C), s.r(FIXED)))
            s.f(s.T + 0x24, 0)                              # the game does this after use (0xb29ad2)
        return out[1:]

assert old[0xB21554 - 4 + FILE_OFFSET:][:9] == b'\xc5\xfa\x10\x05' + struct.pack('<i', FIXED - 0xB21558) + b'\xc3'
before, after = Clock(old), Clock(new)
near = lambda a, b, e=1e-4: abs(a - b) <= e * b
for hz, fixed in ((59.94, 1 / 59.94), (29.97, 1 / 29.97)):
    for rounding in (0, 1):
        for fps in (20, 30, 45, 59.94, 60, 75, 90, 119.88):
            n = int(fps * 4); o = before.run([1 / fps] * n, hz, rounding); p = after.run([1 / fps] * n, hz, rounding)
            assert all(near(x[0], 1 / fps) and near(x[1], min(1 / fps, fixed)) and x[1] == x[2] for x in p), (hz, fps, p[:3])
            game, physics = (sum(x[k] for x in p) / (len(p) / fps) for k in (0, 1))
            was, was_physics = (sum(x[k] for x in o) / (len(o) / fps) for k in (0, 1))
            assert near(physics, min(1, fps * fixed)) and near(game, 1)
            assert near(was_physics, fps * fixed)
            if rounding: print(f'{1/fixed:5.2f} Hz mode, {fps:6.2f} fps: game speed {was:.2f} -> {game:.2f}, physics speed {was_physics:.2f} -> {physics:.2f}')
uneven = [1/60, 1/118, 1/90, 1/40, 1/75, 1/118] * 50
assert all(near(x[0], d, 1e-3) for x, d in zip(after.run(uneven), uneven[1:]))
assert after.run([0.0001] * 5)[1][0] == struct.unpack('<f', struct.pack('<I', 0x3B83126F))[0]        # shortest: 1/250 s
assert near(after.run([2.0] * 3)[0][0], 0.1) and near(after.run([2.0] * 3)[0][1], 1 / 59.94)          # longest: 0.1 s, physics as before
after.w(PHYSICS, bytes(8)); after.run([1 / 90] * 3)                                                    # no physics manager yet: no crash

# 3. Movies: the "pictures per refresh" branch now always goes to the movie player's clock
js = next(cs.disasm(old[0x982486 + FILE_OFFSET:][:6], 0x982486)); jmp = next(cs.disasm(new[0x982487 + FILE_OFFSET:][:5], 0x982487))
assert (js.mnemonic, jmp.mnemonic, js.op_str) == ('js', 'jmp', jmp.op_str) and new[0x982486 + FILE_OFFSET] == 0x90

# 4. The chain simulation at 0xe6f180 loads FIXED, and the register it no longer sets is overwritten right after
a, b = list(cs.disasm(new[0xE6F1F1 + FILE_OFFSET:][:16], 0xE6F1F1))[:2]
assert a.mnemonic == 'vmovss' and a.op_str.startswith('xmm0') and b.address + int(a.op_str.split('+ ')[1].rstrip(']'), 16) == FIXED
assert b.op_str.startswith('rax, qword ptr [rbx')
print('OK')
