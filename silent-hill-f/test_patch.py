"""Run the patched parts of the game's own code in a CPU emulator.

Usage: python test_patch.py <game folder>          Needs: pip install unicorn capstone
System calls and settings objects are stand-ins; the logic in between is the real code.
"""
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_64, Uc
from unicorn import x86_const as x

import patch

ORIGINAL = (Path(sys.argv[1]) / "eboot.bin").read_bytes()
PATCHED = patch.patch_eboot(ORIGINAL)
OFFSET, SIZE = patch.code_segment(ORIGINAL)

MAX_FPS = 0x7B38058                                   # 60, or 120 once the screen check passed
ENABLE_120 = (0x7B66AA8, 0x7B66AB0)                   # settings: (pointer, "already looked up" flag)
SYNC_INTERVAL = ((0x7C19200, 0x7C19208), (0x7C19210, 0x7C19218))
HFR_CONFIG = (0x7B66AB8, 0x7B66AC0)
TARGET_FPS_PTR, STACK_GUARD_PTR = 0x7DECB90, 0x7B1CB70
GET_FPS, SET_PACE, NEW_FRAME, FORMAT = 0x11580, 0x4BC750, 0x490ABE0, 0x51E00
STACK, HEAP, STUBS, RET = 0x20000000, 0x21000000, 0x22000000, 0x23000000


class Game:
    """The eboot in memory, with system calls and settings objects answered by Python."""

    def __init__(self, data, tv_120hz, switch_works=True):
        self.cpu = Uc(UC_ARCH_X86, UC_MODE_64)
        self.cpu.mem_map(0, 0x9D00000)
        nseg = struct.unpack_from("<H", data, 0x18)[0]
        elf = 0x20 + nseg * 0x20
        phdrs = elf + struct.unpack_from("<Q", data, elf + 0x20)[0]
        for i in range(nseg):
            flags, offset, size, _ = struct.unpack_from("<QQQQ", data, 0x20 + i * 32)
            kind, access, _, address = struct.unpack_from("<IIQQ", data, phdrs + ((flags >> 20) & 0xFFF) * 56)
            if flags & 0x800 and access:
                self.cpu.mem_write(address, data[offset:offset + size])
        for base in (STACK, HEAP, STUBS, RET):
            self.cpu.mem_map(base, 0x10000)

        self.sync_interval, self.output_mode = 1, 1
        self.switch_works = switch_works
        self.stubs = {
            0x61AAFE0: lambda: int(tv_120hz),                       # sceVideoOutIsOutputSupported
            0x61ABCD0: lambda: 0,                                   # sceVideoOutInitializeOutputOptions
            0x61ABCC0: self.configure_output,
            0x61ABCE0: lambda: 0,                                   # sceVideoOutSetFlipRate
            0x8CD910: lambda: self.sync_interval,                   # reads rhi.SyncInterval
            0x8CDD70: lambda: 0,
            FORMAT: self.format_number,
            0xA5970: lambda: 0,                                     # free
        }
        self.write(STACK_GUARD_PTR, HEAP)
        self.setting(ENABLE_120, 0x1000, {0xA0: lambda: 0})         # off, as shipped
        for number, where in enumerate(SYNC_INTERVAL):
            self.setting(where, 0x2000 + number * 0x1000,
                         {0xA8: lambda: self.sync_interval, 0x90: self.set_sync_interval})
        self.write(HFR_CONFIG[1], 1, 1)                             # bEnableHFR looked up: absent
        self.write(HFR_CONFIG[0], 0, 1)
        self.write(TARGET_FPS_PTR, HEAP + 0x5000)
        self.write(HEAP + 0x5000, 60, 4)                            # TargetFPS of PS5_Pro_60
        self.cpu.hook_add(UC_HOOK_CODE, self.hook)

    def setting(self, where, at, answers):
        self.write(where[0], HEAP + at)
        self.write(where[1], 1, 1)
        self.write(HEAP + at, HEAP + at + 0x100)
        for slot, answer in answers.items():
            self.write(HEAP + at + 0x100 + slot, STUBS + at + slot)
            self.stubs[STUBS + at + slot] = answer

    def configure_output(self):
        if not self.switch_works:
            return 0x80290001
        self.output_mode = self.reg("ESI")
        return 0

    def format_number(self):
        self.write(self.reg("RDI"), HEAP + 0x6000)
        self.write(self.reg("RDI") + 8, 1, 4)
        self.write(HEAP + 0x6000, self.reg("EDX"), 4)
        return 0

    def set_sync_interval(self):
        self.sync_interval = self.read(HEAP + 0x6000)
        return 0

    def write(self, at, value, size=8):
        self.cpu.mem_write(at, value.to_bytes(size, "little"))

    def read(self, at, size=4):
        return int.from_bytes(self.cpu.mem_read(at, size), "little")

    def reg(self, name):
        return self.cpu.reg_read(getattr(x, "UC_X86_REG_" + name))

    def hook(self, cpu, address, size, _):
        if address in self.stubs:
            sp = self.reg("RSP")
            assert sp % 16 == 8
            cpu.reg_write(x.UC_X86_REG_RAX, self.stubs[address]())
            cpu.reg_write(x.UC_X86_REG_RSP, sp + 8)
            cpu.reg_write(x.UC_X86_REG_RIP, self.read(sp, 8))
        elif address < SIZE and cpu.mem_read(address, 1)[0] in (0xC4, 0xC5):
            cpu.reg_write(x.UC_X86_REG_RIP, address + size)         # vector code: not emulated

    def run(self, start, stop=RET, **regs):
        sp = STACK + 0x8000 - (8 if start in (GET_FPS, SET_PACE, NEW_FRAME) else 0)
        self.cpu.reg_write(x.UC_X86_REG_RSP, sp)
        self.cpu.reg_write(x.UC_X86_REG_RBP, STACK + 0x9000)
        self.write(sp, RET)
        for name, value in regs.items():
            self.cpu.reg_write(getattr(x, "UC_X86_REG_" + name), value)
        self.cpu.emu_start(start, stop, count=5000)
        assert self.reg("RIP") == stop, hex(self.reg("RIP"))
        return self.reg("EAX")

    def start_up(self):
        """Screen check, first frame, graphics mode applied (asks for 60), next frame."""
        screen = HEAP + 0x7000
        self.write(screen + 0x64, 5, 4)
        self.run(0x490AB13, 0x490AA9C, R12=screen)
        self.frame(screen)
        self.run(0x42E85B4, 0x42E85C7)
        self.frame(screen)
        return self.run(GET_FPS), self.output_mode, self.sync_interval, self.read(screen + 0x74)

    def frame(self, screen):
        # the part after 0x490acdc only sends the picture margins
        self.run(NEW_FRAME, 0x490ACF1, RDI=screen, RSI=0)


# (top frame rate, output mode: 1 = 60 Hz, 15 = 119.88 Hz, refreshes per frame, flip rate: 0 = every refresh)
assert Game(ORIGINAL, True).start_up() == (60, 1, 1, 0)
assert Game(PATCHED, True).start_up() == (120, 15, 1, 0)
assert Game(PATCHED, False).start_up() == (60, 1, 1, 0)

# screen says yes but the switch fails: still 60 Hz and one frame per refresh, so 60 fps
assert Game(PATCHED, True, switch_works=False).start_up() == (120, 1, 1, 0)

# graphics mode applied before the screen check: the refused request leaves one frame per refresh
game = Game(PATCHED, True)
game.run(0x42E85B4, 0x42E85C7)
assert game.sync_interval == 1 and game.start_up() == (120, 15, 1, 0)

# why the graphics-mode patch is needed: the profile's own 60 would halve a 120 Hz screen
game = Game(PATCHED, True)
game.write(MAX_FPS, 120, 4)
game.run(SET_PACE, RDI=60)
assert game.sync_interval == 2
game.run(0x42E85B4, 0x42E85C7)
assert game.sync_interval == 1

# every patch decodes to whole instructions that end where the originals ended
disasm = Cs(CS_ARCH_X86, CS_MODE_64)
for address, (old, _) in patch.PATCHES.items():
    start, end = address, address + len(old) // 2
    code = list(disasm.disasm(PATCHED[OFFSET + start:OFFSET + end], start))
    assert code and code[-1].address + code[-1].size == end, hex(address)
    print(f"{start:#x}: " + "; ".join(f"{i.mnemonic} {i.op_str}".strip() for i in code))
print("OK")
