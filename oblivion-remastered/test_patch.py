"""Run the new code in an emulator, and check the patched program.  python3 test_patch.py <game folder>
Needs unicorn and keystone-engine."""
import struct
import sys
from pathlib import Path

from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_64, Uc
from unicorn.x86_const import UC_X86_REG_RAX, UC_X86_REG_RBX, UC_X86_REG_RDI, UC_X86_REG_RIP, UC_X86_REG_RSI, UC_X86_REG_RSP

import patch as p

TES, BUF, CELLS, FLAG, DH, STACK = 0x10000000, 0x10001000, 0x10002000, 0x10010000, 0x10011000, 0x10020000


def frame(slots, shifted=0, interior=0, flags=0, attached=(), grids=5, count=46):
    """One frame. slots: which of the buffer's places hold an area. Returns the unloaded place, places left."""
    u = Uc(UC_ARCH_X86, UC_MODE_64)
    u.mem_map(0x5D57000, 0x5B000)
    u.mem_map(0x6457000, 0x1000)
    u.mem_map(0x843C000, 0x5000)
    u.mem_map(TES, 0x30000)
    u.mem_write(p.NEW, p.asm(p.PACED, p.NEW))
    u.mem_write(p.GRID, b"\xc3")
    u.mem_write(p.TEARDOWN, b"\xc3")
    q = lambda a, v: u.mem_write(a, struct.pack("<Q", v))
    q(p.GRIDS, grids), q(p.SLOTS, count), q(p.DATA, DH), q(p.FLAGS, FLAG)
    u.mem_write(FLAG+0x30, struct.pack("<I", flags))
    q(TES+0x50, interior), q(TES+0x60, BUF)
    cell = lambda i: CELLS + i*0x100
    for i in slots:
        q(BUF+8*i, cell(i))
        u.mem_write(cell(i)+0x7B, bytes([5 if i in attached else 4]))
    gone = []

    def hook(u, at, size, _):
        if at == p.GRID:
            assert u.reg_read(UC_X86_REG_RDI) == TES and u.reg_read(UC_X86_REG_RSI) == 0x77
            assert u.reg_read(UC_X86_REG_RSP) % 16 == 8
            u.reg_write(UC_X86_REG_RAX, shifted)
        if at == p.TEARDOWN:
            assert u.reg_read(UC_X86_REG_RDI) == DH and u.reg_read(UC_X86_REG_RSP) % 16 == 8
            gone.append((u.reg_read(UC_X86_REG_RSI)-CELLS)//0x100)
    u.hook_add(UC_HOOK_CODE, hook)
    sp = STACK + 0x1008
    q(sp, STACK)
    u.reg_write(UC_X86_REG_RSP, sp)
    u.reg_write(UC_X86_REG_RBX, 0x1234)
    u.reg_write(UC_X86_REG_RDI, TES)
    u.reg_write(UC_X86_REG_RSI, 0x77)
    u.emu_start(p.NEW, STACK, count=2000)
    assert u.reg_read(UC_X86_REG_RIP) == STACK and u.reg_read(UC_X86_REG_RSP) == sp+8 and u.reg_read(UC_X86_REG_RBX) == 0x1234
    left = [i for i in range(50) if struct.unpack("<Q", u.mem_read(BUF+8*i, 8))[0]]
    assert u.mem_read(TES+0xA1, 1)[0] == bool(gone)
    return gone, left


full = list(range(46))
assert frame(full) == ([45], full[:45])                     # oldest first, one per frame
assert frame(range(41)) == ([40], list(range(40)))          # skips empty places
assert frame(range(36)) == ([], list(range(36)))            # the game's own 36 places are never touched
for blocked in (dict(shifted=1), dict(interior=1), dict(flags=1), dict(flags=0x800), dict(flags=0x40000), dict(attached=[45])):
    assert frame(full, **blocked) == ([], full), blocked
assert frame(range(36), count=36) == ([], list(range(36)))
assert frame([], count=0) == ([], [])
print("new code OK")

data = (Path(sys.argv[1]) / "eboot.bin").read_bytes()


def load(d):
    """{part number: bytes} (0 = code), read through the wrapper's own table."""
    n, = struct.unpack_from("<H", d, 0x18)
    elf = 0x20 + 32*n
    assert struct.unpack_from("<Q", d, 0x10)[0] <= len(d)
    ph = elf + struct.unpack_from("<Q", d, elf+0x20)[0]
    parts, spans = {}, []
    for i in range(n):
        flags, off, size, full_ = struct.unpack_from("<QQQQ", d, 0x20+32*i)
        assert off+size <= len(d)
        spans.append((off, off+size))
        if flags & 0x800:
            k = (flags >> 20) & 0xFFF
            assert struct.unpack_from("<Q", d, ph + 56*k + 0x20)[0] in (0, size) and full_ == size
            parts[k] = d[off:off+size]
    spans.sort()
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
    return parts


old = load(data)
for hz in (False, True):
    new = load(p.patch(data, hz))
    assert old.keys() == new.keys() and all(old[v] == new[v] for v in old if v)
    a, b = bytearray(old[0].ljust(p.END, b"\xcc")), new[0]
    assert len(b) == p.END
    for va, (_, x) in p.edits(hz).items():
        a[va:va+len(x)] = x
    assert a == b
    print("program OK", "120" if hz else "60", len(p.edits(hz)), "places")


def clean(code, name):
    """The game's own file name function, run on one name."""
    from unicorn.x86_const import UC_X86_REG_RDX
    u = Uc(UC_ARCH_X86, UC_MODE_64)
    u.mem_map(0x6361000, 0x1000), u.mem_map(0x6451000, 0x7000), u.mem_map(TES, 0x30000)
    u.mem_write(0x6361000, bytes(code[0x6361000:0x6362000]))
    u.mem_write(0x6451000, bytes(code[0x6451000:0x6458000]))
    u.mem_write(0x6451480, bytes.fromhex("48b8") + struct.pack("<Q", BUF+0x4000) + b"\xc3")     # character table: no control characters
    u.mem_write(TES, name + b"\0")
    sp = STACK + 0x1008
    u.mem_write(sp, struct.pack("<Q", STACK))
    for r, v in ((UC_X86_REG_RSP, sp), (UC_X86_REG_RDI, TES), (UC_X86_REG_RSI, BUF), (UC_X86_REG_RDX, 0x400)):
        u.reg_write(r, v)
    u.emu_start(0x6361900, STACK, count=20000)
    assert u.reg_read(UC_X86_REG_RSP) == sp+8
    out = bytes(u.mem_read(BUF, 0x400)).split(b"\0")[0]
    assert u.reg_read(UC_X86_REG_RAX) & 0xffffffff == len(out)
    return out


base, new = old[0].ljust(p.END, b"\xcc"), load(p.patch(data))[0]
menu = rb"\app0\altar\content\dev\obvdata\Data\Menus\\strings.xml"
assert clean(base, menu) == b"/app0/altar/content/dev/obvdata/Data/Menus/strings.xml"
assert clean(new, menu) == b"/app0/altar/content/dev/obvdata/data/menus/strings.xml"
assert clean(new, b"/app0/A/Oblivion - Textures [@Z`z].BSA") == b"/app0/a/oblivion - textures [@z`z].bsa"
for same in (b"/savedata0/Saves/Quick.ESS", b"Data\xc3\x84B", b"/App0/X", b"", b"/app0"):
    assert clean(new, same) == clean(base, same) == same
print("file names OK")


R = __import__("unicorn.x86_const", fromlist=["x"])
C, OBJ, W = bytes(new), 0x10004000, 0x10008000


def machine(*pages):
    u = Uc(UC_ARCH_X86, UC_MODE_64)
    u.ctl_set_cpu_model(R.UC_CPU_X86_HASWELL)
    u.mem_map(TES, 0x30000)
    for at, n in pages:
        u.mem_map(at, n)
        if at < p.END:
            u.mem_write(at, C[at:at+n])
    u.reg_write(UC_X86_REG_RSP, STACK+0x1008)
    u.mem_write(STACK+0x1008, struct.pack("<Q", STACK))
    return u


def w32(u, at, v): u.mem_write(at, struct.pack("<I", v & 0xffffffff))
def w64(u, at, v): u.mem_write(at, struct.pack("<Q", v))
def r32(u, at): return struct.unpack("<I", u.mem_read(at, 4))[0]


# grass: the engine's own allocation helper is asked once, for exactly the right size
for count, num, room, want in ((5000, 0, 0, True), (255, 0, 0, False), (5000, 1, 0, False), (5000, 0, 5000, False)):
    u = machine((0x2643000, 0x1000), (0x6457000, 0x1000), (0x71000, 0x1000))
    u.mem_write(p.RESIZE, b"\xc3")
    got = []

    def hook(u, at, size, _):
        if at == p.RESIZE:
            got.append([u.reg_read(getattr(R, "UC_X86_REG_"+r)) for r in ("RDI", "ESI", "EDX", "ECX", "R8D")])
            assert u.reg_read(UC_X86_REG_RSP) % 16 == 8
    u.hook_add(UC_HOOK_CODE, hook)
    u.reg_write(UC_X86_REG_RSP, STACK+0x1000)
    u.reg_write(R.UC_X86_REG_R14, OBJ), u.reg_write(R.UC_X86_REG_R15, count), u.reg_write(R.UC_X86_REG_R13, 77)
    w32(u, OBJ+8, num), w32(u, OBJ+12, room)
    u.emu_start(p.GRASS, p.GRASS_BACK, count=100)
    assert u.reg_read(UC_X86_REG_RIP) == p.GRASS_BACK and u.reg_read(R.UC_X86_REG_R13) == 0
    assert got == ([[OBJ, 0, count, 0x150, 16]] if want else []) and r32(u, OBJ+12) == (count if want else room)
print("grass OK")


def removal(n, holes=(), force_at=None, steps=3):
    """Whole removal of an area with n objects. The game's walk needs `steps` calls. Returns objects told per call."""
    u = machine((0x273B000, 0x1000), (0x218C000, 0x1000), (0x6457000, 0x1000))
    u.mem_write(p.UNREGISTER, b"\xc3"), u.mem_write(p.ROUTE_END, b"\xc3")
    w64(u, OBJ+0x98, W), w32(u, OBJ+0xA0, n)
    for i in range(n):
        w64(u, W+8*i, 0 if i in holes else 0x5000+i)
    told, walks = [], [0]

    def hook(u, at, size, _):
        if at == p.UNREGISTER:
            walks[0] += 1
            u.reg_write(UC_X86_REG_RAX, walks[0] >= steps)
        if at == p.ROUTE_END:
            assert u.reg_read(R.UC_X86_REG_ESI) == 3 and u.reg_read(UC_X86_REG_RSP) % 16 == 8
            told[-1].append(u.reg_read(UC_X86_REG_RDI)-0x5000)
    u.hook_add(UC_HOOK_CODE, hook)
    for call in range(1000):
        told.append([])
        u.reg_write(UC_X86_REG_RSP, STACK+0x1008)
        u.reg_write(UC_X86_REG_RDI, OBJ), u.reg_write(UC_X86_REG_RBX, 0x1234), u.reg_write(R.UC_X86_REG_R12, 0x99)
        u.reg_write(UC_X86_REG_RSI, 0x7fffffff if force_at is not None and call >= force_at else 5)
        u.emu_start(p.ENDPLAY_AT, STACK, count=500)
        assert u.reg_read(UC_X86_REG_RSP) == STACK+0x1010 and u.reg_read(UC_X86_REG_RBX) == 0x1234 and u.reg_read(R.UC_X86_REG_R12) == 0x99
        if u.reg_read(R.UC_X86_REG_AL):
            break
    assert r32(u, OBJ+0x240) == 0 and walks[0] == steps
    return told


assert removal(10) == [[], [], [], [0, 1, 2, 3], [4, 5, 6, 7], [8, 9]]
assert removal(8, holes=(0, 5)) == [[], [], [], [1, 2, 3], [4, 6, 7]]
assert removal(0) == [[], [], []]
assert removal(10, force_at=0) == [[], [], []]                   # everything now: the game's own way
assert removal(10, force_at=4) == [[], [], [], [0, 1, 2, 3], []]  # forced in the middle: the game tells the rest
print("area removal OK")


MODULE, TICKS, TICKC, NOW = 0x40000000, 0x6450580, 0x8074088, 0x80C0920
mcode, mdata, msym = p.module.compile_c()


def with_module():
    """A machine in which our code file is loaded; the first frame loads it through the game's loader."""
    u = machine((0x2C5A000, 0x1000), (0x2CE3000, 0x1000), (0x6450000, 0x8000), (0x8074000, 0x8000), (0x80C0000, 0x1000), (0x84B3000, 0x1000),
                (MODULE, 0x90000))
    u.mem_write(MODULE, mcode), u.mem_write(MODULE+p.module.DATA, mdata)
    u.mem_write(p.LOAD_MODULE, b"\xc3")
    calls = []

    def load(u, at, size, _):
        if at == p.LOAD_MODULE:
            assert bytes(u.mem_read(u.reg_read(UC_X86_REG_RDI), 16)) == b"/app0/obfix.prx\0" and u.reg_read(UC_X86_REG_RSP) % 16 == 8
            assert r64(u, u.reg_read(R.UC_X86_REG_RDX)) == 0 and u.reg_read(UC_X86_REG_RSI) == 8
            calls.append(at)
            u.reg_write(UC_X86_REG_RDI, 8), u.reg_write(UC_X86_REG_RSI, u.reg_read(R.UC_X86_REG_RDX))
            u.reg_write(UC_X86_REG_RIP, MODULE+p.module.START)
    h = u.hook_add(UC_HOOK_CODE, load)
    run_frame(u)
    assert len(calls) == 1 and r64(u, p.HOOKS) == MODULE+msym["table"]
    u.hook_del(h)
    return u


def r64(u, a):
    return struct.unpack("<Q", u.mem_read(a, 8))[0]


def run_frame(u):
    for r, v in (("RSP", STACK+0x1008), ("RDI", 0xABC), ("RBP", 0x77), ("R15", 0x55)):
        u.reg_write(getattr(R, "UC_X86_REG_"+r), v)
    u.emu_start(p.FRAME, p.FRAME_BACK, count=600)
    assert u.reg_read(UC_X86_REG_RIP) == p.FRAME_BACK and u.reg_read(UC_X86_REG_RDI) == 0xABC and u.reg_read(R.UC_X86_REG_RBP) == STACK+0x1000
    assert u.reg_read(UC_X86_REG_RSP) == STACK+0xFF8 and (r64(u, STACK+0xFF8), r64(u, STACK+0x1000)) == (0x55, 0x77)


def adding(frames, pending=OBJ, limit_on=1, started=2, kind=1, load=5.0):
    """frames: ms already used, or a tuple for several calls in one frame. Returns which calls reached the game."""
    u = with_module()
    u.mem_write(p.ADD_AREA, b"\xc3"), u.mem_write(TICKS, b"\xc3")
    u.mem_write(TICKC, struct.pack("<d", 1e-6)), u.mem_write(0x807B76C, struct.pack("<f", load))
    w64(u, W+0xE0, pending), u.mem_write(W+0x13D, bytes([started])), u.mem_write(W+0x13A, bytes([kind]))
    clock, reached = [0], []

    def hook(u, at, size, _):
        if at == TICKS:
            assert u.reg_read(UC_X86_REG_RSP) % 16 == 8
            for r in ("RCX", "RDX", "RSI", "RDI", "R8", "R9", "R10", "R11"):
                u.reg_write(getattr(R, "UC_X86_REG_"+r), 0xDEAD)
            u.reg_write(UC_X86_REG_RAX, clock[0])
        if at == p.ADD_AREA:
            assert [u.reg_read(getattr(R, "UC_X86_REG_"+r)) for r in ("RDI", "RSI", "RDX", "CL", "R8", "R9")] == [W, OBJ, 3, limit_on, 5, 6]
            reached.append(1)
    u.hook_add(UC_HOOK_CODE, hook)
    out = []
    for i, f in enumerate(frames):
        start = 100_010_000 + i*50_000
        u.mem_write(NOW, struct.pack("<d", start*1e-6))
        w64(u, W+0xE0, 0 if f is None else pending)             # None: a frame in which no area is being added
        f = 30 if f is None else f
        for ms in f if isinstance(f, tuple) else (f,):
            clock[0], before = start + int(ms*1000), len(reached)
            for r, v in (("RSP", STACK+0x1008), ("RDI", W), ("RSI", OBJ), ("RDX", 3), ("RCX", limit_on), ("R8", 5), ("R9", 6)):
                u.reg_write(getattr(R, "UC_X86_REG_"+r), v)
            u.emu_start(p.ADD_AT, STACK, count=600)
            assert u.reg_read(UC_X86_REG_RIP) == STACK and u.reg_read(UC_X86_REG_RSP) == STACK+0x1010
            out.append(len(reached)-before)
    return out


assert adding([5, 16.9, 17.1, 5, 30]) == [1, 1, 0, 1, 0]
assert adding([30]*6) == [0, 1, 0, 1, 0, 1]                      # never two frames in a row
assert adding([30]*20).count(0) == 8                            # at most 8 per area
assert adding([(30, 31, 32), 5]) == [0, 1, 1, 1]                # a second call in the same frame goes on
assert adding([30]*20 + [None] + [30]*20).count(0) == 16         # the same area again later: a fresh count
for other in (dict(pending=0), dict(pending=OBJ+16), dict(limit_on=0), dict(started=0), dict(kind=2), dict(load=5000.0)):
    assert adding([30]*4, **other) == [1]*4, other
print("area adding OK")

# the PS5 refuses the file: the game goes on without it
u = machine((0x2C5A000, 0x1000), (0x2CE3000, 0x1000), (0x6450000, 0x8000), (0x84B3000, 0x1000))
u.mem_write(p.LOAD_MODULE, b"\xc3"), u.mem_write(p.ADD_AREA, b"\xc3")
run_frame(u), run_frame(u)
assert r64(u, p.HOOKS) == 1
u.reg_write(UC_X86_REG_RSP, STACK+0x1008), u.emu_start(p.ADD_AT, p.ADD_AREA, count=10)
assert u.reg_read(UC_X86_REG_RIP) == p.ADD_AREA

# recorder: frame times, one helper thread, and the chain of calls of a stopped main thread
u = with_module()
u.mem_write(TICKC, struct.pack("<d", 1e-6))
clock, threads = [5_000_000], []


def service(u, at, size, _):
    back = {TICKS: clock[0], 0x6450480: 0x1234, 0x6456A60: 0, 0x64578F0: 0}
    if at in back:
        assert u.reg_read(UC_X86_REG_RSP) % 16 == 8
        if at == 0x6456A60:
            threads.append(u.reg_read(R.UC_X86_REG_RDX))
        u.reg_write(UC_X86_REG_RAX, back[at])
u.hook_add(UC_HOOK_CODE, service)
for a in (TICKS, 0x6450480, 0x6456A60, 0x64578F0):
    u.mem_write(a, b"\xc3")
for i in range(3):
    u.mem_write(NOW, struct.pack("<d", clock[0]*1e-6))
    clock[0] += 9000
    run_frame(u)
    clock[0] += 1000
assert threads == [MODULE+msym["watcher"]]
for i in (0, 1):
    k, no, total, work = struct.unpack("<IIII", u.mem_read(MODULE+msym["frames"]+16*i, 16))
    assert (k, no) == (1, i+1) and abs(total-10000) < 2 and abs(work-9000) < 2
assert r64(u, MODULE+msym["stack_top"]) == STACK+0x1008+0x200
w64(u, MODULE+msym["stack_top"], STACK+0x2000)
chain = [STACK+0x1400, STACK+0x1500, STACK+0x1600]
for i, f in enumerate(chain):
    w64(u, f, chain[i+1] if i < 2 else 0x1234567), w64(u, f+8, 0x1000*(i+1))
w64(u, STACK+0x1200+0xE0, 0x777), w64(u, STACK+0x1008, 0x300)
for r, v in (("RSP", STACK+0x1008), ("RBP", chain[0]), ("RDI", 30), ("RSI", STACK+0x1200)):
    u.reg_write(getattr(R, "UC_X86_REG_"+r), v)
u.emu_start(MODULE+msym["stopped"], 0x300, count=2000)
k = struct.unpack("<IIII5I", u.mem_read(MODULE+msym["samples"], 36))
assert k[0] == 2 and k[3:] == (5, 0x777, 0x300, 0x1000, 0x2000, 0x3000), k
print("own code file and recorder OK")

# the four task queues: after putting a task back, return "nothing done" (or "something done" if an earlier task ran)
for at, end, reg in ((0x48A42, 0x48C27, "R13D"), (0x48D6E, 0x48F16, "ESI"), (0x4905E, 0x49206, "ESI"), (0x493F6, 0x4969C, "R14D")):
    for ran in (0, 1) if reg in ("R13D", "R14D") else (0,):
        u = machine((0x48000, 0x2000), (0x7EE0000, 0x1000))
        w64(u, 0x7EE0840, OBJ), w64(u, OBJ, 0xC0DE), w64(u, STACK+0x800-0x30, 0xC0DE)
        u.reg_write(R.UC_X86_REG_RBP, STACK+0x800), u.reg_write(R.UC_X86_REG_RSI, 9)
        u.reg_write(getattr(R, "UC_X86_REG_"+reg), ran if reg != "ESI" else 9)
        u.emu_start(at, end, count=20)
        assert u.reg_read(UC_X86_REG_RIP) == end and u.reg_read(getattr(R, "UC_X86_REG_"+reg)) == ran, hex(at)
print("task queues OK")
