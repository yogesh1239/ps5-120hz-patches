"""Usage: python build.py eboot.bin   Writes PPSA28183.xml next to this file. Needs keystone-engine.
eboot.bin: the decrypted one, copied from /mnt/sandbox/PPSA28183_000/app0/ while the game runs."""
from pathlib import Path
import struct, sys
import xml.etree.ElementTree as ET
from keystone import Ks, KS_ARCH_X86, KS_MODE_64

MODE, SETTINGS, VSYNC = 0xC052248, 0xC08F068, 0xB760048  # [MODE]+0x34 = picture mode; [[SETTINGS]+0x10]+0x24 = target fps
PERFORMANCE = 5009  # "PS5 Pro Performance"; 5010 = Balanced, the only Pro mode that gets 120 Hz in the original
PRESENT, PRESENT_END, NO_VSYNC = 0x1782260, 0x17822A8, 0x1782332
DRS = 0x16D5877     # 1000 / target fps = graphics time that the automatic resolution aims at

# Out: esi = refresh rate, eax = refreshes per picture. Original: 120 only for Balanced; refreshes = rate / target.
# New: 120 for Performance too; a target of 60 or more = 1 refresh, so up to 120 fps. Targets 30 and 40 stay exact.
PRESENT_ASM = f"""
    mov esi, 60
    mov rax, qword ptr [rip + MODE]
    mov eax, dword ptr [rax + 0x34]
    sub eax, {PERFORMANCE}
    cmp eax, 1
    ja rate
    add esi, esi
rate:
    cmp dword ptr [rip + VSYNC], 0
    je {NO_VSYNC}
    mov rax, qword ptr [rip + SETTINGS]
    mov rax, qword ptr [rax + 0x10]
    vcvttss2si ecx, dword ptr [rax + 0x24]
    push 1
    pop rax
    cmp ecx, 60
    jae {PRESENT_END}
    xor edx, edx
    mov eax, esi
    div ecx
"""


def assemble():
    """Keystone does not resolve [rip + name], so put in markers and turn them into distances."""
    asm, targets = PRESENT_ASM, {'MODE': (MODE, 4), 'VSYNC': (VSYNC, 5), 'SETTINGS': (SETTINGS, 4)}  # 5: a byte follows
    for i, name in enumerate(targets):
        asm = asm.replace(f'[rip + {name}]', f'[rip + {0x11223340 + i}]')
    code = bytearray(Ks(KS_ARCH_X86, KS_MODE_64).asm(asm, PRESENT)[0])
    for i, (to, after) in enumerate(targets.values()):
        at = code.index(struct.pack('<I', 0x11223340 + i))
        struct.pack_into('<i', code, at, to - (PRESENT + at + after))
    room = PRESENT_END - PRESENT
    assert len(code) <= room, len(code)
    return bytes(code) + b'\x90' * (room - len(code))


def code_of(d):
    assert d[:4] == b'\x7fELF', 'not a decrypted eboot.bin'
    ph, n = struct.unpack_from('<Q', d, 0x20)[0], struct.unpack_from('<H', d, 0x38)[0]
    for i in range(n):
        kind, access, off, addr, _, size = struct.unpack_from('<IIQQQQ', d, ph + 56 * i)
        if kind == 1 and access & 1 and addr == 0: return d[off:off+size]
    raise SystemExit('no code found')


def drs_place(fps):
    def places(d, code):
        value = struct.pack('<f', fps)
        off, addr, size = next((o, a, s) for k, _, o, a, _, s in (struct.unpack_from('<IIQQQQ', d, 0x40 + 56 * i)
            for i in range(14)) if k == 1 and a == 0x96D4000)  # read-only data
        at = d.index(value, off, off + size)
        while (at - off) % 4: at = d.index(value, at + 1, off + size)
        # vdivss xmm3, xmm0, [rbp-0xc8]  ->  vdivss xmm3, xmm0, [rip + fps]
        return [('resolution target', DRS - 0xA, 0x20, DRS, bytes.fromhex('c5fa5e9d38ffffff'),
                 bytes.fromhex('c5fa5e1d') + struct.pack('<i', addr + at - off - (DRS + 8)))]
    return places


def fps_places(d, code):
    # (what it does, start of the signature, its length, patched address, original bytes or None, new bytes)
    return [
        ('120 Hz and one refresh per picture in Performance', PRESENT, PRESENT_END - PRESENT, PRESENT, None, assemble()),
        # The limiter waits for 1/(fps * 1.05) s. vmulss xmm1,xmm0,[0.05 or 0.15] -> vmovaps xmm1,xmm0: 1/(fps * 2) s.
        # Only for targets above 50, so 30 and 40 keep theirs.
        ('limiter 60 -> 120', 0x1130066, 0x26, 0x113007F, bytes.fromhex('c5fa590c88'), bytes.fromhex('c5f828c890')),
    ]


NOTE = 'PS5 Pro, Performance mode. Experimental. Restart the game after switching.'
DRS_NOTE = 'Use with the frame rate entry, in Performance mode only. Turn on only one resolution entry. Restart the game after switching.'
ENTRIES = [
    ('Unlocked frame rate (120 Hz output)', NOTE + ' Needs a 120 Hz display.', fps_places),
    ('Lower automatic resolution (aims at 90 fps)', DRS_NOTE, drs_place(90)),
    ('Lowest automatic resolution (aims at 120 fps)', DRS_NOTE, drs_place(120)),
]


def main():
    d = Path(sys.argv[1]).read_bytes(); code = code_of(d)
    root = ET.Element('Patch')
    ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA28183'
    for name, note, places in ENTRIES:
        meta = ET.SubElement(root, 'Metadata', Title="Assassin's Creed Black Flag Resynced", Name=name, Note=note,
            Author='PS5-Workspace', PatchVer='0.1', AppVer='01.006.038', AppElf='eboot.bin', isEnabled='false')
        lines = ET.SubElement(meta, 'PatchList')
        for what, start, size, at, old, new in places(d, code):
            mask = code[start:start+size]
            assert d.count(mask) == 1, 'signature must be unique: ' + what
            assert old is None or (len(old) == len(new) and code[at:at+len(old)] == old), what
            assert start <= at and at + len(new) <= start + size, what
            ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset=hex(at - start), Value=new.hex())
    ET.indent(root)
    Path(__file__).with_name('PPSA28183.xml').write_bytes(ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n')
    print('OK:', len(ENTRIES), 'entries')


if __name__ == '__main__':
    main()
