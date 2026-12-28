"""Usage: python test_patch.py GAME_FOLDER/eboot.bin   Runs the game's own code, before and after PPSA29952.xml, in an emulator."""
from pathlib import Path
import struct, sys
import xml.etree.ElementTree as ET
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn.x86_const import *
from build import code_of, PATCHES

d = Path(sys.argv[1]).read_bytes()
old = code_of(d)
new = bytearray(old)
for line in ET.parse(Path(__file__).with_name('PPSA29952.xml')).iterfind('.//Line'):
    at = old.index(bytes.fromhex(line.get('Address'))) + int(line.get('Offset'), 0)
    v = bytes.fromhex(line.get('Value')); new[at:at+len(v)] = v
changed = {i for i in range(len(old)) if old[i] != new[i]}
assert changed <= {a + i for _, _, _, a, o, _ in PATCHES for i in range(len(o) // 2)} and len(changed) == 9, len(changed)

STACK, HEAP, END = 0x20000000, 0x30000000, 0x10000000
RATE, HFR_READY, HFR = 0x876C058, 0x8798640, 0x8798638   # best rate of the screen; bEnableHFR already read; its value
f32 = lambda x: struct.pack('<f', x)

def emu(code, stubs):
    """stubs: address -> function(uc) returning rax; the call is skipped."""
    uc = Uc(UC_ARCH_X86, UC_MODE_64)
    uc.mem_map(0, 0xB000000); uc.mem_write(0, bytes(code))
    for a in (STACK, HEAP, END): uc.mem_map(a, 0x100000)
    def hook(uc, a, n, _):
        if a in stubs:
            uc.reg_write(UC_X86_REG_RAX, stubs[a](uc))
            sp = uc.reg_read(UC_X86_REG_RSP)
            uc.reg_write(UC_X86_REG_RIP, struct.unpack('<Q', uc.mem_read(sp, 8))[0]); uc.reg_write(UC_X86_REG_RSP, sp + 8)
    uc.hook_add(UC_HOOK_CODE, hook)
    sp = STACK + 0x80000; uc.mem_write(sp, struct.pack('<Q', END)); uc.reg_write(UC_X86_REG_RSP, sp)
    uc.reg_write(UC_X86_REG_RBP, STACK + 0x90000)
    return uc

def ask_screen(code, answer):
    asked = []
    def supported(uc): asked.append(uc.reg_read(UC_X86_REG_RSI)); return answer
    uc = emu(code, {0x6C3F570: supported})
    uc.reg_write(UC_X86_REG_R15, HEAP); uc.mem_write(RATE, struct.pack('<I', 60)); uc.mem_write(HFR_READY, b'\1')
    uc.emu_start(0x3E1A48F, 0x3E1A3D3)
    return asked, struct.unpack('<I', uc.mem_read(RATE, 4))[0]

def max_rate(code, screen, allowed):
    uc = emu(code, {END + 0x100: lambda uc: allowed})
    ready, ptr = 0xEAAD + 0x8789B83, 0xEAB8 + 0x8789B70
    uc.mem_write(ready, b'\1'); uc.mem_write(ptr, struct.pack('<Q', HEAP)); uc.mem_write(HEAP, struct.pack('<Q', HEAP + 0x100))
    uc.mem_write(HEAP + 0x100 + 0xC0, struct.pack('<Q', END + 0x100)); uc.mem_write(RATE, struct.pack('<I', screen))
    uc.emu_start(0xEAA0, END)
    return uc.reg_read(UC_X86_REG_RAX) & 0xFFFFFFFF

def tick_limit(code, max_fps):
    uc = emu(code, {0xBAB90: lambda uc: 1})
    for ins, disp in ((0x381D2A6, 0x51C2CAA), (0x381D335, 0x51C2C4B)):   # other settings: 0
        uc.mem_write(ins + disp, struct.pack('<Q', HEAP))
    for ins, disp in ((0x381D3A6, 0x51C2B92), (0x381D3D8, 0x51C2B60)):   # t.MaxFPS
        uc.mem_write(ins + disp, struct.pack('<Q', HEAP + 0x40))
    uc.mem_write(HEAP + 0x40, f32(max_fps)); uc.reg_write(UC_X86_REG_RSI, 0)
    uc.emu_start(0x381D240, END)
    return struct.unpack('<f', struct.pack('<I', uc.reg_read(UC_X86_REG_XMM0) & 0xFFFFFFFF))[0]

assert ask_screen(old, 1) == ([], 60)
assert ask_screen(new, 1) == ([15], 120)
assert ask_screen(new, 0) == ([15], 60)          # the screen says no: stays at 60
assert max_rate(old, 120, 0) == 60 and max_rate(old, 120, 1) == 120
assert max_rate(new, 120, 0) == 120 and max_rate(new, 60, 0) == 60
assert tick_limit(old, 60) == 60 and tick_limit(old, 0) == 0
assert tick_limit(new, 60) == tick_limit(new, 0) == tick_limit(new, 30) == 0   # 0 = no limit
print('OK: 9 bytes differ; 120 Hz asked for and used, stays at 60 if the screen refuses, no 60 fps cap')
