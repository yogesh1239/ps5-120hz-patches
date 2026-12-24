"""Make obfix.prx from obfix.c, in the shape of Kraken Mount's small PlayGo stand-in (template.sprx), which the PS5 loads."""
import re
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
START, FINI, CODE_MAX, DATA, DATA_MAX, BSS_END = 0x10, 0x8, 0x4000, 0xC000, 0x1100, 0x8D170


def compile_c():
    """code, data, {name: address}"""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        # -march=x86-64-v2: no AVX, so that the emulator in the tests runs the same code correctly
        subprocess.run(["clang", "-c", "-O2", "-march=x86-64-v2", "-ffreestanding", "-fno-builtin", "-fpie", "-fvisibility=hidden",
                        "-fno-stack-protector", "-fno-omit-frame-pointer", "-fno-asynchronous-unwind-tables", "-fcf-protection=none",
                        "-Wall", "-Wextra", "-Werror", str(HERE/"obfix.c"), "-o", str(t/"a.o")], check=True)
        (t/"a.ld").write_text(f"""SECTIONS {{
. = 0; .text : {{ BYTE(0xCC) . = {FINI:#x}; BYTE(0x31) BYTE(0xC0) BYTE(0xC3) . = {START:#x}; *(.start) *(.text .text.*) }} =0xCCCCCCCC
. = {DATA:#x}; .data : {{ LONG(0) LONG(0) LONG(0) LONG(0) *(.rodata .rodata.* .data .data.*) }}
.bss : {{ *(.bss .bss.* COMMON) }} bss_end = .;
/DISCARD/ : {{ *(.comment .note* .eh_frame*) }} }}""")
        subprocess.run(["ld.lld", "-static", "--emit-relocs", "--no-relax", "-T", str(t/"a.ld"), "-e", "0", str(t/"a.o"), "-o", str(t/"a.elf")], check=True)
        run = lambda *c: subprocess.run(c, capture_output=True, text=True, check=True).stdout
        kinds = set(re.findall(r"R_X86_64_\w+", run("readelf", "-rW", str(t/"a.elf"))))
        assert kinds <= {"R_X86_64_PC32", "R_X86_64_PLT32"}, kinds            # nothing that depends on the load address
        sym = {n: int(a, 16) for a, n in re.findall(r"^(\w+) \w (\w+)$", run("nm", str(t/"a.elf")), re.M)}
        out = []
        for s in (".text", ".data"):
            subprocess.run(["llvm-objcopy", "-O", "binary", f"--only-section={s}", str(t/"a.elf"), str(t/"b")], check=True)
            out.append((t/"b").read_bytes())
    assert sym["start"] == START and len(out[0]) <= CODE_MAX and len(out[1]) <= DATA_MAX and sym["bss_end"] <= BSS_END
    return *out, sym


def make():
    d = (HERE/"template.sprx").read_bytes()
    code, data, _ = compile_c()
    n, = struct.unpack_from("<H", d, 0x18)
    elf = 0x20+32*n
    entries = [list(struct.unpack_from("<QQQQ", d, 0x20+32*i)) for i in range(n)]
    parts = [d[o:o+c] for _, o, c, _ in entries]
    size, = struct.unpack_from("<Q", d, 0x10)
    head = bytearray(d[:entries[0][1]])
    for i, (f, *_) in enumerate(entries):
        seg = f >> 20 & 0xfff
        if f & 0x800 and seg in (0, 4):
            parts[i] = code if seg == 0 else data
            struct.pack_into("<Q", head, elf+0x40+56*seg+0x20, len(parts[i]))         # size in the file
            if seg == 0:
                struct.pack_into("<Q", head, elf+0x40+0x28, len(code))
        if f & 0x800 and seg == 9:                                                    # the tables: where "stop" is
            t = bytearray(parts[i])
            old = struct.pack("<QQ", 0xD, 0x2060)
            assert t.count(old) == 1 and t.count(struct.pack("<QQ", 0xC, START)) == 1
            at = t.index(old)
            t[at:at+16] = struct.pack("<QQ", 0xD, FINI)
            parts[i] = bytes(t)
    out = bytearray(head)
    for i, p in enumerate(parts):
        out += bytes(-len(out) % 16)
        struct.pack_into("<QQQ", out, 0x20+32*i+8, len(out), len(p), len(p))
        out += p
    struct.pack_into("<Q", out, 0x10, len(out))
    out += d[size:]
    return bytes(out).replace(b"libScePlayGo", b"libOblivnFix")                        # its own name, same length
