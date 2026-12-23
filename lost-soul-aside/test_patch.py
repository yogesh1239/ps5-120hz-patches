"""Run the patched parts of the game's own code in a CPU emulator.

Usage: python test_patch.py <game folder>          Needs unicorn and capstone.
System calls are stand-ins; the logic in between is the real code.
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

IS_120 = 0x7DBB028                     # the game's "running at 120 Hz" flag
HFR_LOOKED_UP = 0x7D11090              # bEnableHFR was looked up in the config (and is absent)
SYNC_INTERVAL_PTR = 0x7D9A078          # rhi.SyncInterval setting
STACK, HEAP, RET = 0x20000000, 0x21000000, 0x23000000


class Game:
    def __init__(self, data, tv_120hz, switch_works=True):
        self.cpu = Uc(UC_ARCH_X86, UC_MODE_64)
        self.cpu.mem_map(0, 0x9500000)
        nseg = struct.unpack_from("<H", data, 0x18)[0]
        elf = 0x20 + nseg * 0x20
        phdrs = elf + struct.unpack_from("<Q", data, elf + 0x20)[0]
        for i in range(nseg):
            flags, offset, size, _ = struct.unpack_from("<QQQQ", data, 0x20 + i * 32)
            kind, access, _, address = struct.unpack_from("<IIQQ", data, phdrs + ((flags >> 20) & 0xFFF) * 56)
            if flags & 0x800 and kind == 1 and access:
                self.cpu.mem_write(address, data[offset:offset + size])
        for base in (STACK, HEAP, RET):
            self.cpu.mem_map(base, 0x10000)
        self.output_mode, self.tv, self.works = 1, tv_120hz, switch_works
        self.stubs = {
            0x53C18B0: lambda: 0,                    # sceVideoOutInitializeOutputOptions
            0x53C18C0: lambda: int(self.tv and self.reg("ESI") == 15),   # sceVideoOutIsOutputSupported
            0x53C18D0: self.configure,               # sceVideoOutConfigureOutput
            0x53BD500: lambda: 0,                    # user service start
            0x53C0180: lambda: 0x80960000,           # Performance Mode preset: not available
        }
        self.write(HFR_LOOKED_UP, 1, 1)
        self.cpu.hook_add(UC_HOOK_CODE, self.hook)

    def configure(self):
        if not self.works:
            return 0x80290001
        self.output_mode = self.reg("ESI")
        return 0

    def write(self, at, value, size=8):
        self.cpu.mem_write(at, value.to_bytes(size, "little"))

    def reg(self, name):
        return self.cpu.reg_read(getattr(x, "UC_X86_REG_" + name))

    def hook(self, cpu, address, size, _):
        if address in self.stubs:
            sp = self.reg("RSP")
            assert sp % 16 == 8
            cpu.reg_write(x.UC_X86_REG_RAX, self.stubs[address]())
            cpu.reg_write(x.UC_X86_REG_RSP, sp + 8)
            cpu.reg_write(x.UC_X86_REG_RIP, int.from_bytes(cpu.mem_read(sp, 8), "little"))
        elif address < SIZE and cpu.mem_read(address, 1)[0] in (0xC4, 0xC5):
            cpu.reg_write(x.UC_X86_REG_RIP, address + size)      # vector code: not emulated

    def start_up(self):
        """From the display-mode decision to just after the flag is stored."""
        self.cpu.reg_write(x.UC_X86_REG_RSP, STACK + 0x8000)
        self.cpu.reg_write(x.UC_X86_REG_RBP, STACK + 0x9000)
        self.cpu.reg_write(x.UC_X86_REG_R14, 0)
        self.cpu.reg_write(x.UC_X86_REG_RBX, HEAP)
        self.write(HEAP + 0x6C, 5, 4)
        self.cpu.emu_start(0x1340466, 0x1340483, count=5000)
        assert self.reg("RIP") == 0x1340483
        return self.output_mode, self.cpu.mem_read(IS_120, 1)[0]


# (output mode: 1 = 60 Hz, 15 = 119.88 Hz; the game's own 120 Hz flag)
assert Game(ORIGINAL, True).start_up() == (1, 0)
assert Game(PATCHED, True).start_up() == (15, 1)
assert Game(PATCHED, False).start_up() == (1, 0)
assert Game(PATCHED, True, switch_works=False).start_up() == (1, 0)

# without the second change the console's game preset would still block 120 Hz
only_first = bytearray(PATCHED)
only_first[OFFSET + 0x1340529:OFFSET + 0x134052B] = bytes.fromhex("7555")
assert Game(bytes(only_first), True).start_up() == (1, 0)


# frames per second the game aims for: refresh rate / rhi.SyncInterval (1 = performance, 2 = quality)
def pace(data, tv_120hz, interval):
    game = Game(data, tv_120hz)
    game.start_up()
    setting, code = HEAP + 0x1000, HEAP + 0x2000
    game.write(SYNC_INTERVAL_PTR, setting)
    game.write(setting, setting + 0x100)
    game.write(setting + 0x198, code)
    game.stubs[code] = lambda: interval
    game.cpu.reg_write(x.UC_X86_REG_RSP, STACK + 0x8000)
    game.cpu.emu_start(0x33D74D0, 0x33D7512, count=1000)
    assert game.reg("RIP") == 0x33D7512
    return game.reg("EBX")


assert [pace(ORIGINAL, True, i) for i in (1, 2)] == [60, 30]
assert [pace(PATCHED, True, i) for i in (1, 2)] == [120, 60]
assert [pace(PATCHED, False, i) for i in (1, 2)] == [60, 30]


# a saved limit of 60 is passed on as 0 = no limit
def saved_limit(data):
    cpu = Uc(UC_ARCH_X86, UC_MODE_64)
    cpu.mem_map(0xDEF000, 0x1000)
    cpu.mem_map(STACK, 0x10000)
    cpu.mem_write(0xDEF000, data[OFFSET + 0xDEF000:OFFSET + 0xDF0000])
    cpu.reg_write(x.UC_X86_REG_RBP, STACK + 0x9000)
    cpu.mem_write(STACK + 0x9000 - 0xC, struct.pack("<f", 60))
    cpu.reg_write(x.UC_X86_REG_XMM0, 0x3F800000)
    cpu.emu_start(0xDEF0EB, 0xDEF0F0)
    return struct.unpack("<f", (cpu.reg_read(x.UC_X86_REG_XMM0) & 0xFFFFFFFF).to_bytes(4, "little"))[0]


assert (saved_limit(ORIGINAL), saved_limit(PATCHED)) == (60, 0)

# every patch decodes to whole instructions that end where the originals ended
disasm = Cs(CS_ARCH_X86, CS_MODE_64)
for address, (old, _) in patch.PATCHES.items():
    end = address + len(old) // 2
    code = list(disasm.disasm(PATCHED[OFFSET + address:OFFSET + end], address))
    assert code and code[-1].address + code[-1].size == end, hex(address)
    print(f"{address:#x}: " + "; ".join(f"{i.mnemonic} {i.op_str}".strip() for i in code))
print("OK")
