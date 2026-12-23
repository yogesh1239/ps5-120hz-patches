"""Run with python -B test_patch.py <original game folder> [output folder]."""
import json
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE
from unicorn import x86_const as x
import patch

game = Path(sys.argv[1])
original = (game / "eboot.bin").read_bytes()
param = (game / "sce_sys/param.json").read_bytes()


def tables(data):
    # Follow the executable's loader records, independently of the patch writer.
    elf = 32 + 32 * struct.unpack_from("<H", data, 24)[0]
    ph = elf + struct.unpack_from("<Q", data, elf+32)[0]
    headers = [struct.unpack_from("<II6Q", data, ph+56*j) for j in range(14)]
    dyn = headers[6]
    meta = headers[9]
    offset = 0x7f2fe30 - meta[3]
    tags = dict(struct.iter_unpack("<QQ", data[offset+dyn[3]:offset+dyn[3]+dyn[5]]))
    def read(tag, size):
        at = tags[tag]
        assert meta[3] <= at < at + tags[size] <= dyn[3]
        return data[offset+at:offset+at+tags[size]]
    return headers, read(5,10), read(6,0x6100003f), read(23,2), read(7,8), read(4,0x6100003d)


def video_slots(data):
    headers, strings, symbols, jumps, rel, lookup = tables(data)
    _, names, syms, plt, old_rel, _ = tables(original)
    assert strings.startswith(names) and symbols.startswith(syms)
    assert jumps == plt and rel.startswith(old_rel) and len(rel) == len(old_rel)+72
    assert len(data) == len(original) and data[0x959ced8:0x959cf00] == original[0x959ced8:0x959cf00]
    buckets, count = struct.unpack_from("<II", lookup)
    assert buckets == 1 and count*24 == len(symbols)
    assert struct.unpack_from(f"<{count+1}I", lookup, 8) == (1,0,*range(2,count),0)
    result = {}
    for addr, kind, index, addend in struct.iter_unpack("<QIIQ", rel[len(old_rel):]):
        assert (kind, addend) == (1,0)
        start, info, other, section, value, size = struct.unpack_from("<IBBHQQ", symbols, 24*index)
        assert (info, other, section, value, size) == (18,0,0,0,0)
        assert headers[2][3]+headers[2][5] <= addr <= headers[2][3]+headers[2][6]-8
        result[strings[start:start+16]] = addr
    assert headers[4][3]+headers[4][5] <= 0x845a3f8 < headers[4][3]+headers[4][6] <= headers[9][3]
    return [result[key+b"#K#L\0"] for key in (b"+I4K03i3EL0", b"Nv8c-Kb+DUM", b"w0hLuNarQxY")]


def simulate(data, supported, result, expected, handle=5):
    cpu = Uc(UC_ARCH_X86, UC_MODE_64)
    cpu.mem_map(0, 0x9000000)
    cpu.mem_write(0, data[0x2bb70:0x2bb70 + 0x55fc86c])
    cpu.mem_map(0x10000000, 0x10000)
    def put(addr, value):
        cpu.mem_write(addr, struct.pack("<Q", value))

    calls = []
    if data is not original:
        for j, slot in enumerate(slots):
            put(slot, 0x10000100 + j)
    def hook(cpu, addr, size, _):
        reg = cpu.reg_read
        if addr == 0x55f5d70:
            answer = handle
        elif 0x10000100 <= addr <= 0x10000102:
            calls.append(addr - 0x10000100)
            if calls[-1] == 0:
                ptr = reg(x.UC_X86_REG_RDI)
                assert cpu.mem_read(ptr, 64) == bytes(64)
                put(ptr, 42)
                answer = 0
            else:
                assert reg(x.UC_X86_REG_EDI) == handle
                assert reg(x.UC_X86_REG_ESI) == 15
                assert reg(x.UC_X86_REG_ECX) == reg(x.UC_X86_REG_R8D) == 0
                assert cpu.mem_read(reg(x.UC_X86_REG_RDX), 1) == b"*"
                answer = supported if calls[-1] == 1 else result
        else:
            return
        sp = reg(x.UC_X86_REG_RSP)
        assert sp % 16 == 8
        cpu.reg_write(x.UC_X86_REG_EAX, answer)
        cpu.reg_write(x.UC_X86_REG_RSP, sp+8)
        cpu.reg_write(x.UC_X86_REG_RIP, int.from_bytes(cpu.mem_read(sp, 8), "little"))

    cpu.hook_add(UC_HOOK_CODE, hook)
    def run(start, stop):
        cpu.reg_write(x.UC_X86_REG_RSP, 0x10008000)
        cpu.emu_start(start, stop, count=500)
        assert cpu.reg_read(x.UC_X86_REG_RIP) == stop
        assert cpu.reg_read(x.UC_X86_REG_RSP) == 0x10008000
        return cpu.reg_read(x.UC_X86_REG_EAX)

    assert run(0x1601425, 0x160142a) == handle & 0xffffffff
    assert calls == ([] if data is original or handle <= 0 else [0,1,2] if supported == 1 else [0,1])
    run(0x188d44d, 0x188d452)
    assert cpu.reg_read(x.UC_X86_REG_EBX) == expected
    for interval in (1,2):
        cpu.reg_write(x.UC_X86_REG_ECX, interval)
        assert run(0x188d4a1, 0x188d4aa) == expected // interval
        cpu.reg_write(x.UC_X86_REG_R14D, interval)
        assert run(0x1ee3b51, 0x1ee3b5b) == expected // interval
        cpu.reg_write(x.UC_X86_REG_ECX, interval)
        assert run(0x1ee39bd, 0x1ee39c6) == expected // interval
        cpu.reg_write(x.UC_X86_REG_R14D, interval)
        assert run(0x1ee3baf, 0x1ee3bba) == expected // interval
    for requested in (30, 60, 120):
        cpu.reg_write(x.UC_X86_REG_EDI, requested)
        assert run(0x1ee3ad8, 0x1ee3ae6) & 255 == int(expected % requested == 0)
        run(0x1ee3b1f, 0x1ee3b2d)
        assert cpu.reg_read(x.UC_X86_REG_EDX) == expected % requested
        assert cpu.reg_read(x.UC_X86_REG_EDI) == (expected if requested == 60 else requested)
        if expected % requested == 0:
            cpu.reg_write(x.UC_X86_REG_R14D, cpu.reg_read(x.UC_X86_REG_EDI))
            assert run(0x1ee3b51, 0x1ee3b5b) == (1 if requested == 60 else expected // requested)
    print("display", calls, "timing", expected)


simulate(original, 1, 0, 60)
changed = patch.patch_eboot(original)
slots = video_slots(changed)
try:
    patch.patch_eboot(changed)
except ValueError:
    pass
else:
    raise AssertionError("Already patched executable accepted")
simulate(changed, 1, 0, 120)
simulate(changed, 0, 0, 60)
simulate(changed, -1, 0, 60)
simulate(changed, 1, -1, 60)
simulate(changed, 1, 0, 60, -1)
if len(sys.argv) > 2:
    out = Path(sys.argv[2])
    assert (out/"eboot.bin").read_bytes() == changed
    actual = (out/"sce_sys/param.json").read_bytes()
    assert json.loads(actual)["attribute3"] == 80
    assert actual == param.replace(b'"attribute3": 16', b'"attribute3": 80')
print("OK")