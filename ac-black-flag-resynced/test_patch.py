"""Usage: python test_patch.py eboot.bin   Applies PPSA28183.xml to a copy in memory and runs the changed code there.
Needs keystone-engine and a PC processor with AVX (the pieces run directly on it; Unicorn cannot run AVX)."""
from pathlib import Path
import ctypes, mmap, struct, sys
import xml.etree.ElementTree as ET
from keystone import Ks, KS_ARCH_X86, KS_MODE_64
import build

D = Path(sys.argv[1]).read_bytes()
SEGS = [s for s in (struct.unpack_from('<IIQQQQQ', D, 0x40 + 56 * i) for i in range(14)) if s[0] == 1]
ENTRIES = [[(bytes.fromhex(l.get('Address')), int(l.get('Offset'), 16), bytes.fromhex(l.get('Value'))) for l in m.iter('Line')]
           for m in ET.parse(Path(__file__).with_name('PPSA28183.xml')).getroot().iter('Metadata')]
PLACES = [[(D.index(mask), off, new) for mask, off, new in e if D.count(mask) == 1 or sys.exit('signature not unique')] for e in ENTRIES]
HEAP, HZ, SIZE = 0xF000000, 1596300000, 0xF200000  # HEAP: free space behind the game
MEM = mmap.mmap(-1, SIZE, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
BASE = ctypes.addressof(ctypes.c_char.from_buffer(MEM))
for _, _, off, addr, _, size, _ in SEGS: MEM[addr:addr+size] = D[off:off+size]
put = lambda at, kind, *v: struct.pack_into('<' + kind, MEM, at, *v)
get = lambda at, kind: struct.unpack_from('<' + kind, MEM, at)[0]


def run(entries, start, end):
    """Runs start..end. rbx = HEAP, rbp = HEAP + 0x90000, xmm0 = 1000; returns rax, rsi, xmm3."""
    undo = []
    def write(at, new): undo.append((at, MEM[at:at+len(new)])); MEM[at:at+len(new)] = new
    for e in entries:
        for at, off, new in PLACES[e]: write(at - SEGS[0][2] + off, new)
    stub, out = HEAP + 0x1000 * 0xF0, HEAP + 0xE0000
    asm = f"""push rbx; push rbp; push r12; push r13; push r14; push r15; mov r12, rsp
        mov rbx, {BASE + HEAP}; mov rbp, {BASE + HEAP + 0x90000}; mov eax, 0x447a0000; vmovd xmm0, eax
        mov r11, {BASE + start}; jmp r11"""
    back = f"""mov r11, {BASE + out}; mov [r11], rax; mov [r11 + 8], rsi; vmovss dword ptr [r11 + 16], xmm3
        sub r12, rsp; mov [r11 + 24], r12; add rsp, r12
        pop r15; pop r14; pop r13; pop r12; pop rbp; pop rbx; vzeroupper; ret"""
    ks = Ks(KS_ARCH_X86, KS_MODE_64)
    MEM[stub:stub+256] = bytes(ks.asm(asm)[0]).ljust(256, b'\xcc'); MEM[stub+256:stub+512] = bytes(ks.asm(back)[0]).ljust(256, b'\xcc')
    write(end, bytes(ks.asm(f'mov r11, {BASE + stub + 256}; jmp r11')[0]))
    ctypes.CFUNCTYPE(None)(BASE + stub)()
    for at, old in reversed(undo): MEM[at:at+len(old)] = old
    assert get(out + 24, 'Q') == 0, 'stack not balanced'
    return get(out, 'I'), get(out + 8, 'I'), get(out + 16, 'f')


def present(entries, mode, fps, vsync=1):
    """Refresh rate, refreshes per picture."""
    put(build.MODE, 'Q', BASE + HEAP); put(HEAP + 0x34, 'I', mode)
    put(build.SETTINGS, 'Q', BASE + HEAP + 0x1000); put(HEAP + 0x1010, 'Q', BASE + HEAP + 0x2000)
    put(HEAP + 0x2024, 'f', fps); put(build.VSYNC, 'I', vsync)
    each, rate, _ = run(entries, build.PRESENT, build.PRESENT_END)
    return rate, each


def limiter(entries, fps):
    """Frame rate at which the limiter starts to wait."""
    put(HEAP + 0x70, 'Q', 0); put(HEAP + 0x98, 'ffI', fps, 30, 4); put(0xCCBDDC0, 'Q', HZ); put(0xCCBA8D4, 'I', 5000); put(0xCBDF574, 'B', 0)
    run(entries, 0x112FF1D, 0x11300ED)
    return HZ / get(HEAP + 0x90, 'Q')


def resolution_ms(entries):
    put(HEAP + 0x90000 - 0xC8, 'f', 60)
    return run(entries, build.DRS, build.DRS + 8)[2]


# The original first: this also proves that the test runs the right code.
assert present([], 5009, 60) == (60, 1) and present([], 5010, 40) == (120, 3) and present([], 5011, 30) == (60, 2)
assert present([], 5009, 30) == (60, 2) and present([], 5009, 60, 0) == (60, 0)
assert present([0], 5009, 60) == (120, 1), 'Performance: 120 Hz, every refresh'
assert present([0], 5009, 30) == (120, 4), 'a 30 fps scene in Performance stays at 30'
assert present([0], 5009, 60, 0) == (120, 0)
for mode, fps in ((5010, 40), (5011, 30), (5008, 60)): assert present([0], mode, fps) == present([], mode, fps), mode
near = lambda a, b: abs(a - b) < b * 0.002
assert near(limiter([], 60), 63) and near(limiter([0], 60), 120), (limiter([], 60), limiter([0], 60))
for fps in (30, 40): assert limiter([0], fps) == limiter([], fps)
assert near(resolution_ms([]), 1000 / 60) and near(resolution_ms([1]), 1000 / 90) and near(resolution_ms([2]), 1000 / 120)
print('OK: all checks passed')
