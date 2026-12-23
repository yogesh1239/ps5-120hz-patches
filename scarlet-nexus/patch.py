"""Experimental Scarlet Nexus PPSA02174 01.008.000. python -B patch.py <game> <new output>"""
import hashlib
import struct
import sys
from pathlib import Path

from keystone import Ks, KS_ARCH_X86, KS_MODE_64

BOOT = "7e4b0d911db4d5873232b55078ee392af61f105e2c351251cb4fe3deb3b91723"
PARAM = "4fe775ba8bc7f7026c27acf32c0d55d25983bee0b433ac9c45d49d24ec213351"
CODE = 0x2BB70
IMPORTS = (b"+I4K03i3EL0", b"Nv8c-Kb+DUM", b"w0hLuNarQxY")
SLOTS = 0x7E82C20
FLAG = 0x845A3F8


def add_video_functions(out):
    # Reserve three pointers in the remaining RELRO page and a byte at the end of BSS.
    ph = 0x1A0 + 64
    struct.pack_into("<Q", out, ph + 2*56 + 40, 0xB52C38)
    struct.pack_into("<Q", out, ph + 4*56 + 40, 0x5D6400)
    base = 0x7F2FE30
    va = 0x845A400
    strings = out[base:base+0x85E0]
    symbols = out[base+0x85E0:base+0x141C0]
    jumps = out[base+0x141C0:base+0x1FA10]
    rel = out[base+0x1FA10:base+0x1669200]
    for j, name in enumerate(IMPORTS):
        # R_X86_64_64 asks the loader for the address of an imported function.
        rel += struct.pack("<QIIQ", SLOTS+8*j, 1, len(symbols)//24, 0)
        symbols += struct.pack("<IBBHQQ", len(strings), 0x12, 0, 0, 0, 0)
        strings += name + b"#K#L\0"
    # A single ELF lookup bucket fits all old and new symbols without growing the file.
    count = len(symbols)//24
    lookup = struct.pack(f"<{count+3}I", 1, count, 1, 0, *range(2, count), 0)
    addresses = {}
    pos = 0
    for tag, table in [(5, strings), (6, symbols), (23, jumps), (7, rel), (4, lookup)]:
        addresses[tag] = va + pos
        out[base+pos:base+pos+len(table)] = table
        pos += len(table)
    if pos > 0x166D0A8:
        raise ValueError("No room for imports")
    out[base+pos:base+0x166D0A8] = bytes(0x166D0A8-pos)
    addresses.update({10:len(strings), 8:len(rel), 0x6100003F:len(symbols), 0x6100003D:len(lookup)})
    for p in range(0x959CF00, 0x959DF20, 16):
        tag = struct.unpack_from("<Q", out, p)[0]
        if tag in addresses:
            struct.pack_into("<Q", out, p+8, addresses.pop(tag))
    if addresses:
        raise ValueError("Unexpected loader tables")


# Both copies of the frame rate getter use the same cached setting. Share the first
# copy and use the space after the second entry point for the display request.
ASM = """
push rbx
call 0x55f5d70
mov ebx,eax
xor eax,eax
mov byte ptr [rip+FLAG],al
test ebx,ebx
jle done
sub rsp,64
mov rdi,rsp
mov ecx,8
rep stosq
mov rdi,rsp
call qword ptr [rip+INIT]
mov edi,ebx
mov esi,15
mov rdx,rsp
xor ecx,ecx
xor r8d,r8d
call qword ptr [rip+CHECK]
cmp eax,1
jne finish
mov edi,ebx
mov esi,15
mov rdx,rsp
xor ecx,ecx
xor r8d,r8d
call qword ptr [rip+SWITCH]
test eax,eax
sete byte ptr [rip+FLAG]
finish:
add rsp,64
done:
mov eax,ebx
pop rbx
ret
rate:
mov eax,60
cmp byte ptr [rip+FLAG],0
je normal
add eax,eax
normal:
ret
request:
call rate
cmp edi,60
jne normal
mov edi,eax
ret
default_rate:
call rate
mov ebx,eax
ret
"""


def patch_eboot(data):
    if hashlib.sha256(data).hexdigest() != BOOT:
        raise ValueError("Expected the original PPSA02174 01.008.000 eboot.bin")
    out = bytearray(data)
    add_video_functions(out)
    start = 0x1EE3A35
    asm = ASM
    targets = [FLAG, SLOTS, SLOTS+8, SLOTS+16]
    for j, name in enumerate(("FLAG", "INIT", "CHECK", "SWITCH")):
        asm = asm.replace(name, str(targets[j]))
    code = bytearray(Ks(KS_ARCH_X86, KS_MODE_64).asm(asm, start)[0])
    # Convert the absolute placeholders in the RIP-relative instructions to displacements.
    for target in targets:
        key = struct.pack("<I", target)
        while key in code:
            i = code.index(key)
            extra = int(code[i-2:i] == b"\x80\x3d")
            struct.pack_into("<i", code, i, target - (start+i+4+extra))
    if len(code) != 146:
        raise ValueError("Unexpected assembly layout")
    out[CODE+start:CODE+start+len(code)] = code
    def branch(at, dest, opcode=0xE8):
        struct.pack_into("<Bi", out, CODE+at, opcode, dest-at-5)
    branch(0x1EE3A30, 0x1EE3990, 0xE9)
    branch(0x1601425, start)
    for site in (0x188D4A1, 0x1EE39BD, 0x1EE3AD8, 0x1EE3B51, 0x1EE3BAF):
        branch(site, 0x1EE3AA1)
    branch(0x1EE3B1F, 0x1EE3AB2)
    branch(0x188D44D, 0x1EE3ABF)
    return bytes(out)


def main(game, out):
    if game.resolve() in (out.resolve(), *out.resolve().parents):
        sys.exit("Choose a new folder outside the backup")
    param = (game/"sce_sys/param.json").read_bytes()
    if hashlib.sha256(param).hexdigest() != PARAM:
        sys.exit("Unexpected param.json")
    boot = patch_eboot((game/"eboot.bin").read_bytes())
    param = param.replace(b'"attribute3": 16', b'"attribute3": 80')
    out.mkdir(parents=True)
    (out/"sce_sys").mkdir()
    (out/"eboot.bin").write_bytes(boot)
    (out/"sce_sys/param.json").write_bytes(param)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))