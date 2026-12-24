"""Experimental Granblue Fantasy Relink PPSA06955 02.000.006. python -B patch.py <game> <new output>"""
import hashlib
import struct
import sys
from pathlib import Path

from keystone import Ks, KS_ARCH_X86, KS_MODE_64

BOOT = "b6e9c3e48bda4bb77f7b94ef6c359cfe8b0209b26fe3e8d36063574ef2d5bdc0"
PARAM = "ab6781ae49aad43864c0e208fe3c28f69aebb7e57d3cdc33979eafd058432224"
CODE = 0x22050              # file offset of the code segment (address 0)
DYN = 0x6C3B230             # file offset of the loader tables
DYN_VA = 0x7896E70
# sceVideoOutInitializeOutputOptions, sceVideoOutIsOutputSupported, sceVideoOutConfigureOutput
IMPORTS = (b"+I4K03i3EL0", b"Nv8c-Kb+DUM", b"w0hLuNarQxY")
SLOTS = 0x6B84EC0           # free tail of the RELRO page
CAVE = 0x27FE960            # screen object destructor: only runs when the game shuts down
CAVE_END = 0x27FEA08
OPEN_CALL = 0x3A5B05        # call sceVideoOutSetFlipRate, right after sceVideoOutOpen
LIMIT = 0x35973B            # picks the frame time limit, up to 0x359760
LIMIT_END = 0x359760

# The game has a table of frame time limits: 1/30, 1/60, 1/120. It only uses the first two.
# The dword at +0x24 of the screen object is unused padding; it holds "120 Hz is on".
ASM = """
ret
open:
sub rsp,0x48
call 0x42b7470
mov dword ptr [rsp+0x40],eax
and dword ptr [rbx+0x24],0
test eax,eax
jne done
xorps xmm0,xmm0
movups [rsp],xmm0
movups [rsp+0x10],xmm0
movups [rsp+0x20],xmm0
movups [rsp+0x30],xmm0
mov rdi,rsp
call qword ptr [rip+{init}]
call args
call qword ptr [rip+{check}]
cmp eax,1
jne done
call args
call qword ptr [rip+{switch}]
test eax,eax
sete byte ptr [rbx+0x24]
done:
mov eax,dword ptr [rsp+0x40]
add rsp,0x48
ret
args:
mov edi,dword ptr [rbx+0xc]
push 15
pop rsi
lea rdx,[rsp+8]
xor ecx,ecx
xor r8d,r8d
ret
limit:
mov rax,qword ptr [rip+{mode}]
xor ecx,ecx
cmp byte ptr [rax+0x3b],cl
je pick
mov rax,qword ptr [rip+{screen}]
mov ecx,dword ptr [rax+0x24]
inc ecx
pick:
lea rax,[rip+{table}]
movsd xmm0,qword ptr [rax+rcx*8]
ret
"""
TARGETS = {"init": SLOTS, "check": SLOTS+8, "switch": SLOTS+16,
           "mode": 0x7892C28, "screen": 0x6BFE838, "table": 0x5E3D938}


def assemble():
    """Return the code and the addresses of the open and limit labels."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    # Placeholders are unique 32-bit values; replace them with real displacements afterwards.
    marks = {name: 0x11111100+i for i, name in enumerate(TARGETS)}
    code = bytearray(Ks(KS_ARCH_X86, KS_MODE_64).asm(ASM.format(**marks), CAVE)[0])
    if len(code) > CAVE_END-CAVE:
        raise ValueError("Patch code is too long")
    limit = None
    seen = 0
    for ins in Cs(CS_ARCH_X86, CS_MODE_64).disasm(bytes(code), CAVE):
        end = ins.address+ins.size
        for name, mark in marks.items():
            raw = struct.pack("<I", mark)
            if raw in ins.bytes:
                at = ins.address-CAVE+bytes(ins.bytes).index(raw)
                struct.pack_into("<i", code, at, TARGETS[name]-end)
                seen += 1
                if name == "mode":
                    limit = ins.address
    if seen != len(TARGETS):
        raise ValueError("Unexpected assembly layout")
    return bytes(code), CAVE+1, limit


def add_video_functions(out):
    # Memory size of the segment that holds the import slots.
    ph = 0x1A0 + 64
    if struct.unpack_from("<QQ", out, ph+3*56+32) != (0xA28EB8, 0xA28EB8):
        raise ValueError("Unexpected segment")
    struct.pack_into("<Q", out, ph+3*56+40, SLOTS+24-0x615C000)

    def table(start, size):
        return out[DYN+start-DYN_VA:DYN+start-DYN_VA+size]
    strings = table(0x7896E70, 0x5532)
    symbols = table(0x789C3A8, 0x7188)
    jumps = table(0x78A3530, 0x6B88)
    rel = table(0x78AA0B8, 0x1BDE7F8)
    end = 0x948AE90
    for j, name in enumerate(IMPORTS):
        # R_X86_64_64 asks the loader for the address of an imported function.
        rel += struct.pack("<QIIQ", SLOTS+8*j, 1, len(symbols)//24, 0)
        symbols += struct.pack("<IBBHQQ", len(strings), 0x12, 0, 0, 0, 0)
        strings += name + b"#e#f\0"
    # A single lookup bucket fits all old and new symbols without growing the file.
    count = len(symbols)//24
    lookup = struct.pack(f"<{count+3}I", 1, count, 1, 0, *range(2, count), 0)
    sizes = {10: len(strings), 8: len(rel), 0x6100003F: len(symbols), 0x6100003D: len(lookup)}
    values = dict(sizes)
    pos = DYN_VA
    for tag, data in [(5, strings), (6, symbols), (23, jumps), (7, rel), (4, lookup)]:
        pos = pos+7 & ~7
        values[tag] = pos
        out[DYN+pos-DYN_VA:DYN+pos-DYN_VA+len(data)] = data
        pos += len(data)
    if pos > end:
        raise ValueError("No room for imports")
    out[DYN+pos-DYN_VA:DYN+end-DYN_VA] = bytes(end-pos)
    dyn = DYN+0x948AEB8-DYN_VA
    for p in range(dyn, dyn+0x1130, 16):
        tag = struct.unpack_from("<Q", out, p)[0]
        if tag in values:
            struct.pack_into("<Q", out, p+8, values.pop(tag))
    if values:
        raise ValueError("Unexpected loader tables")


def patch_eboot(data):
    if hashlib.sha256(data).hexdigest() != BOOT:
        raise ValueError("Expected the original PPSA06955 02.000.006 eboot.bin")
    out = bytearray(data)
    size = len(out)
    add_video_functions(out)
    code, open_, limit = assemble()

    def put(at, new):
        out[CODE+at:CODE+at+len(new)] = new

    def call(at, dest):
        put(at, struct.pack("<Bi", 0xE8, dest-at-5))
    put(CAVE, code.ljust(CAVE_END-CAVE, b"\xcc"))
    call(OPEN_CALL, open_)
    call(LIMIT, limit)
    put(LIMIT+5, bytes.fromhex("f20f11442430"))     # movsd [rsp+0x30],xmm0 (as before)
    put(LIMIT+11, b"\x90"*(LIMIT_END-LIMIT-11))
    if len(out) != size:
        raise ValueError("Size changed")
    return bytes(out)


def main(game, out):
    if game.resolve() in (out.resolve(), *out.resolve().parents):
        sys.exit("Choose a new folder outside the backup")
    param = (game/"sce_sys/param.json").read_bytes()
    if hashlib.sha256(param).hexdigest() != PARAM:
        sys.exit("Unexpected param.json")
    boot = patch_eboot((game/"eboot.bin").read_bytes())
    old = b'"attribute3": 4194324'
    if param.count(old) != 1:
        sys.exit("Unexpected attribute3")
    param = param.replace(old, b'"attribute3": 4194388')
    out.mkdir(parents=True)
    (out/"sce_sys").mkdir()
    (out/"eboot.bin").write_bytes(boot)
    (out/"sce_sys/param.json").write_bytes(param)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
