"""python -B test_patch.py <game> <patched>   Runs the changed code in an emulator."""
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE
from unicorn.x86_const import *

import patch as P

SEG = [(0, 0x22050, 0x42BB36C), (0x42BC000, 0x42EC8C0, 0x1E9FF9C), (0x615C000, 0x61919C0, 0xA28EB8),
       (0x6B88000, 0x6BBAC20, 0x72648), (0x7896E70, 0x6C3B230, 0x1BF5178)]
game, new = Path(sys.argv[1]), Path(sys.argv[2])
old = (game/"eboot.bin").read_bytes()
boot = (new/"eboot.bin").read_bytes()
assert P.patch_eboot(old) == boot


def tables(d):
    def rd(v, n):
        o = next(f+v-a for a, f, s in SEG if a <= v < a+s)
        return d[o:o+n]
    dyn = dict(struct.iter_unpack("<QQ", rd(0x948AEB8, 0x1130)))
    strs, syms = rd(dyn[5], dyn[10]), rd(dyn[6], dyn[0x6100003F])
    names = [strs[s[0]:strs.index(b"\0", s[0])] + repr(s[1:]).encode()
             for s in struct.iter_unpack("<IBBHQQ", syms)]
    # A lookup must reach every named symbol.
    h = struct.unpack(f"<{dyn[0x6100003D]//4}I", rd(dyn[4], dyn[0x6100003D]))
    seen = set()
    for i in h[2:2+h[0]]:
        while i:
            assert i not in seen
            seen.add(i)
            i = h[2+h[0]+i]
    return names, rd(dyn[7], dyn[8]), rd(dyn[23], dyn[2]), dyn, seen


a, b = tables(old), tables(boot)
assert b[0][:len(a[0])] == a[0] and [n[:16] for n in b[0][len(a[0]):]] == [n+b"#e#f"+b"("for n in P.IMPORTS]
assert b[1][:len(a[1])] == a[1] and b[2] == a[2]
assert [struct.unpack("<QII", b[1][len(a[1])+24*i:][:16]) for i in range(3)] == \
       [(P.SLOTS+8*i, 1, len(a[0])+i) for i in range(3)]
assert b[4] == set(range(1, len(b[0])))
moved = {5, 6, 23, 7, 4, 10, 8, 0x6100003F, 0x6100003D}
assert all(a[3][t] == b[3][t] for t in a[3] if t not in moved)

# Only the planned code bytes differ.
c = 0x22050
allowed = [(P.CAVE, P.CAVE_END), (P.OPEN_CALL, P.OPEN_CALL+5), (P.LIMIT, P.LIMIT_END)]
diff = [i-c for i in range(c, c+0x42BB36C) if old[i] != boot[i]] if old[c:c+0x42BB36C] != boot[c:c+0x42BB36C] else []
assert diff and all(any(s <= x < e for s, e in allowed) for x in diff)

STACK, OBJ, MODE, STUBS, STOP = 0x100000000, 0x110000000, 0x111000000, 0x112000000, 0x112000800


def machine():
    u = Uc(UC_ARCH_X86, UC_MODE_64)
    u.mem_map(0, 0x9490000)
    for v, f, n in SEG[:4]:
        u.mem_write(v, boot[f:f+n])
    for at in (STACK, OBJ, MODE, STUBS):
        u.mem_map(at, 0x10000)
    u.mem_write(STUBS, b"\xc3"*0x1000)
    for i in range(3):
        u.mem_write(P.SLOTS+8*i, struct.pack("<Q", STUBS+16*i))
    u.mem_write(0x42B7470, b"\xc3")
    u.mem_write(0x6BFE838, struct.pack("<Q", OBJ))
    u.mem_write(0x7892C28, struct.pack("<Q", MODE))
    return u


def open_screen(u, rate, support, switch):
    log = []
    sp = STACK+0x8000
    u.mem_write(OBJ, b"\xaa"*0x40)
    u.mem_write(OBJ+0xC, struct.pack("<I", 7))
    answers = {0x42B7470: ("rate", rate), STUBS: ("init", 0), STUBS+16: ("check", support), STUBS+32: ("switch", switch)}

    def hook(uc, at, size, _):
        if at in answers:
            name, ret = answers[at]
            assert uc.reg_read(UC_X86_REG_RSP) % 16 == 8, "stack alignment"
            if name in ("check", "switch"):
                assert [uc.reg_read(r) for r in (UC_X86_REG_EDI, UC_X86_REG_RSI, UC_X86_REG_RCX, UC_X86_REG_R8)] == [7, 15, 0, 0]
                assert uc.reg_read(UC_X86_REG_RDX) == log_opts[0]
            if name == "init":
                log_opts[0] = uc.reg_read(UC_X86_REG_RDI)
                assert uc.mem_read(log_opts[0], 64) == bytes(64)
            log.append(name)
            for r in (UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_RSI, UC_X86_REG_RDI, UC_X86_REG_R8):
                uc.reg_write(r, 0xDEAD)
            uc.reg_write(UC_X86_REG_RAX, ret & 0xFFFFFFFF)
    log_opts = [0]
    h = u.hook_add(UC_HOOK_CODE, hook)
    u.reg_write(UC_X86_REG_RSP, sp)
    u.reg_write(UC_X86_REG_RBX, OBJ)
    u.reg_write(UC_X86_REG_EDI, 7)
    u.reg_write(UC_X86_REG_RSI, 0)
    u.emu_start(P.OPEN_CALL, P.OPEN_CALL+5)
    u.hook_del(h)
    assert u.reg_read(UC_X86_REG_RSP) == sp and u.reg_read(UC_X86_REG_RBX) == OBJ
    assert u.reg_read(UC_X86_REG_EAX) == rate & 0xFFFFFFFF
    assert u.mem_read(OBJ+0x28, 8) == b"\xaa"*8 and u.mem_read(OBJ+0x20, 4) == b"\xaa"*4
    return log, struct.unpack("<I", u.mem_read(OBJ+0x24, 4))[0]


def limit(u, mode):
    u.mem_write(MODE+0x3B, bytes([mode]))
    u.reg_write(UC_X86_REG_RSP, STACK+0x8000)
    u.emu_start(P.LIMIT, P.LIMIT_END)
    return round(1/struct.unpack("<d", u.mem_read(STACK+0x8030, 8))[0])


for case, calls, on in [((0, 1, 0), ["rate", "init", "check", "switch"], 1),
                        ((0, 0, 0), ["rate", "init", "check"], 0),
                        ((0, -1, 0), ["rate", "init", "check"], 0),
                        ((0, 1, -1), ["rate", "init", "check", "switch"], 0),
                        ((-1, 1, 0), ["rate"], 0)]:
    u = machine()
    assert open_screen(u, *case) == (calls, on), case
    fps = [limit(u, m) for m in (0, 1, 2)]
    assert fps == ([30, 120, 120] if on else [30, 60, 60]), fps
    print("screen answers", case, "-> 120 Hz", bool(on), "limits", fps)

# The destructor is now a plain return.
assert boot[c+P.CAVE] == 0xC3
p, q = ((x/"sce_sys/param.json").read_bytes() for x in (game, new))
assert p.replace(b"4194324", b"4194388") == q
print("OK")
