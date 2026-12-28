"""Usage: python build.py GAME_FOLDER/eboot.bin   Writes PPSA30223.xml next to this file. Needs keystone-engine."""
from pathlib import Path
import struct, sys
import xml.etree.ElementTree as ET
from keystone import Ks, KS_ARCH_X86, KS_MODE_64

OPEN, OPEN_SLOT = 0x1CE8B80, 0x22666B8  # the game's stub for sceVideoOutOpen and the slot with its real address
CHECK, SWITCH = 0x5CE0, 0x1480          # sceVideoOutIsOutputSupported and sceVideoOutConfigureOutput, counted from it (firmware 14.00)
OPEN_PAGE = 0x6C0                       # its place in a 16 KB memory page on 14.00; a rough check, not proof of the firmware
REFRESH = 0x3CC7FF0                     # unused end of the game's last data page: 60 or 120, then the two results (-1 = not called)
CAVE, CAVE_END = 0x17F7626, 0x17F76CE   # setup of the FSR 1 upscaler: the PS5 version only ever picks FSR 3 or PSSR

# Replaces the call to sceVideoOutOpen. The game does not import the two functions that set 120 Hz, and looking them up with
# sceKernelDlsym did not work on the PS5, so they are called at their distance from sceVideoOutOpen. Output mode 15 = 120 Hz.
ASM = f"""
    test esi, esi
    jne {OPEN}
    push rbx
    push r12
    push r13
    call {OPEN}
    mov ebx, eax
    lea r13, [rip + REFRESH]
    mov dword ptr [r13], 60
    or qword ptr [r13 + 4], -1
    test eax, eax
    js done
    mov r12, qword ptr [rip + OPEN_SLOT]
    mov eax, r12d
    and eax, 0x3FFF
    cmp eax, {OPEN_PAGE}
    jne done
    lea rax, [r12 + {CHECK}]
    call ask
    mov dword ptr [r13 + 4], eax
    dec eax
    jne done
    lea rax, [r12 + {SWITCH}]
    call ask
    mov dword ptr [r13 + 8], eax
    test eax, eax
    jne done
    mov dword ptr [r13], 120
done:
    mov eax, ebx
    pop r13
    pop r12
    pop rbx
    ret
ask:
    mov edi, ebx
    push 15
    pop rsi
    xor edx, edx
    xor ecx, ecx
    xor r8d, r8d
    jmp rax
"""

# All colour settings of a scene go through one loader (0x8d6560). Its part for file version 0 is not needed: the game's files
# are version 7. There, fill in the values of the PC mod "FilterLESS" 1.0 instead of reading them. Saving still works as before.
LOAD, LOAD_NEW, LOAD_OLD = 0x8D658E, 0x8D6594, 0x8D6627
LOAD_TAIL = 0x8D719A  # the end for old files: tangent_sat = 0 and the default threshold and falloff, as with the mod
FILTER_ASM = """
    cmp byte ptr [r14 + 8], 2
    jne {LOAD_NEW}
    vpxor xmm0, xmm0, xmm0
    mov eax, {colour}
    vmovd xmm1, eax
    vpshufd xmm1, xmm1, 0
    mov eax, 0x3F800000
    vmovd xmm2, eax
    vpshufd xmm2, xmm2, 0
    vmovdqu xmmword ptr [rbx], xmm0
    vmovdqu xmmword ptr [rbx + 0x10], xmm0
    vmovdqu xmmword ptr [rbx + 0x20], xmm0
    vmovdqu xmmword ptr [rbx + 0x30], xmm1
    vmovdqu xmmword ptr [rbx + 0x40], xmm1
    vmovdqu xmmword ptr [rbx + 0x50], xmm1
    vmovdqu xmmword ptr [rbx + 0x60], xmm0
    vmovd dword ptr [rbx + 0x70], xmm0
    vmovdqu xmmword ptr [rbx + 0x74], xmm2
    vmovdqu xmmword ptr [rbx + 0x84], xmm2
    vmovq qword ptr [rbx + 0x94], xmm2
    vmovdqu xmmword ptr [rbx + 0x9C], xmm0
    vmovdqu xmmword ptr [rbx + 0xA8], xmm0
    mov dword ptr [rbx + 0xB8], 6500
    vmovd dword ptr [rbx + 0xBC], xmm2
    vmovdqu xmmword ptr [rbx + 0xC0], xmm0
    vmovdqu xmmword ptr [rbx + 0xCC], xmm2
    vmovd dword ptr [rbx + 0xDC], xmm2
    jmp {LOAD_TAIL}
"""


def assemble():
    """Keystone does not resolve [rip + address], so put in markers and turn them into distances."""
    asm, targets = ASM, {'REFRESH': REFRESH, 'OPEN_SLOT': OPEN_SLOT}
    for i, name in enumerate(targets):
        asm = asm.replace(f'[rip + {name}]', f'[rip + {0x11223340 + i}]')
    code = bytearray(Ks(KS_ARCH_X86, KS_MODE_64).asm(asm, CAVE)[0])
    for i, name in enumerate(targets):
        at = code.index(struct.pack('<I', 0x11223340 + i))
        struct.pack_into('<i', code, at, targets[name] - (CAVE + at + 4))
    assert len(code) <= CAVE_END - CAVE, len(code)
    return bytes(code)


# (what it does, start of the signature, its length, patched address, original bytes or None, new bytes)
def fps_places():
    return [
        ('ask for 120 Hz', CAVE, 0xA8, CAVE, None, assemble()),
        ('go there when the display is opened', 0x1C773B2, 0x20, 0x1C773BF, bytes.fromhex('e8bc170700'),
            b'\xe8' + struct.pack('<i', CAVE - 0x1C773C4)),
        # Screen refreshes per frame = refresh rate / frame rate. The 60 was fixed.
        # mov eax,60; xor edx,edx; div esi; mov edi,eax  ->  mov eax,[REFRESH]; cdq; div esi; mov edi,eax
        ('hold 60 and 30 fps scenes on a 120 Hz screen', 0x18D49D3, 0x16, 0x18D49D9, bytes.fromhex('b83c00000031d2f7f689c7'),
            b'\x8b\x05' + struct.pack('<i', REFRESH - 0x18D49DF) + bytes.fromhex('99f7f689c7')),
        # While the scene is hidden the engine counts a fixed time per frame. At mode 1 that is 1/120 s, too little if the
        # console is slower. Count the real time instead, up to 1/60 s as before; other modes keep their fixed time.
        # lea rcx,[times]; cmp eax,1; jne fixed; cmp ebx,[rcx+12]; jbe done; mov al,3; fixed: mov ebx,[rcx+rax*4]; done:
        ('no slow motion while the scene is hidden', 0x18D49BD, 0x16, 0x18D49BD, bytes.fromhex('bb2a50fe0083f804770c89c0488d0d24957c008b1c81'),
            b'\x48\x8d\x0d' + struct.pack('<i', 0x209DEF4 - 0x18D49C4) + bytes.fromhex('83f80175073b590c7605b0038b1c81')),
        ('frame rate mode 60 -> 120', 0x14C6B20, 0x18, 0x14C6B2A, bytes.fromhex('c70203000000'), bytes.fromhex('c70201000000')),
    ]


def size_place(value):
    # mov esi,6; ...; sub esi,(1 on a Pro) = PSSR quality
    return [('PSSR quality', 0x14C7986, 0x22, 0x14C798F, bytes.fromhex('be06000000'), b'\xbe' + struct.pack('<I', value))]


def filter_places(colour):
    code = bytes(Ks(KS_ARCH_X86, KS_MODE_64).asm(FILTER_ASM.format(LOAD_NEW=LOAD_NEW, LOAD_TAIL=LOAD_TAIL,
        colour=struct.unpack('<I', struct.pack('<f', colour))[0]), LOAD_OLD)[0])
    return [
        ('fill in the neutral colours', LOAD_OLD, 0x100, LOAD_OLD, None, code),
        ('go there for every file', 0x8D656D, 0x30, LOAD, bytes.fromhex('0f8493000000'),
            b'\x90\xe9' + struct.pack('<i', LOAD_OLD - LOAD_NEW)),
    ]


FILTER_NOTE = 'Based on the PC mod FilterLESS. Turn on only one filter entry. Restart the game after switching.'
NOTE = 'PS5 Pro. Experimental. Turn on only one resolution entry. Restart the game after switching.'
ENTRIES = [
    ('Unlocked frame rate (120 Hz output)', 'Firmware 14.00 only. Experimental. Needs a 120 Hz display. Restart the game after switching.', fps_places),
    ('Render at 864p (PSSR to 4K)', NOTE, lambda: size_place(8)),
    ('Render at 1080p (PSSR to 4K)', NOTE, lambda: size_place(7)),
    ('Render at 1440p (PSSR to 4K)', NOTE, lambda: size_place(5)),
    ('No colour filter', FILTER_NOTE, lambda: filter_places(1)),
    ('No colour filter, 9% stronger colours', FILTER_NOTE, lambda: filter_places(1.09)),
]


def code_of(d):
    """The code in the fake-signed eboot; it is loaded at address 0."""
    n = struct.unpack_from('<H', d, 24)[0]
    e = 0x20 + 32 * n
    assert d[e:e+4] == b'\x7fELF', 'not a decrypted PS5 eboot.bin'
    ph = e + struct.unpack_from('<Q', d, e + 0x20)[0]
    for i in range(n):
        flags, off, size, _ = struct.unpack_from('<4Q', d, 0x20 + 32 * i)
        kind, access, _, addr = struct.unpack_from('<IIQQ', d, ph + (flags >> 20 & 0xFFF) * 56)
        if flags & 0x800 and kind == 1 and access & 1 and addr == 0:
            return d[off:off+size]
    raise SystemExit('no code found')


def main():
    d = Path(sys.argv[1]).read_bytes()
    code = code_of(d)
    root = ET.Element('Patch')
    ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA30223'
    for name, note, places in ENTRIES:
        meta = ET.SubElement(root, 'Metadata', Title='Yakuza Kiwami 3 & Dark Ties', Name=name, Note=note,
            Author='PS5-Workspace', PatchVer='0.1', AppVer='01.015.000', AppElf='eboot.bin', isEnabled='false')
        lines = ET.SubElement(meta, 'PatchList')
        for what, start, size, at, old, new in places():
            mask = code[start:start+size]
            assert code.count(mask) == 1 and d.count(mask) == 1, 'signature must be unique: ' + what
            assert old is None or (len(old) == len(new) and code[at:at+len(old)] == old), what
            assert start <= at and at + len(new) <= start + size, what
            ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset=hex(at - start), Value=new.hex())
    ET.indent(root)
    Path(__file__).with_name('PPSA30223.xml').write_bytes(ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n')
    print('OK:', len(ENTRIES), 'entries, added code', len(assemble()), 'of', CAVE_END - CAVE, 'bytes')


if __name__ == '__main__':
    main()
