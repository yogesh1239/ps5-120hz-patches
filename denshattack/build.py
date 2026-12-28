"""Usage: python build.py GAME_FOLDER/eboot.bin   Writes PPSA29952.xml next to this file."""
from pathlib import Path
import struct, sys
import xml.etree.ElementTree as ET

# (what it does, start of the signature, its length, patched address, original bytes, new bytes)
# The game already contains Unreal's own 120 Hz support, switched off. No code is added.
PATCHES = [
    # The game asks the screen about 120 Hz only if its config has bEnableHFR=True, and it does not. Always ask.
    ('ask the screen for 120 Hz', 0x3E1A494, 0x26, 0x3E1A496, '0f8437ffffff', '660f1f440000'),   # je -> nop
    # rhi.EnableConsole120Fps is 0, which holds the output at 60. Use what the screen answered.
    ('allow 120 Hz', 0xEAC6, 0x1A, 0xEACF, '7406', '9090'),                                     # je -> nop
    # The PS5 settings file and the saved settings hold t.MaxFPS (60). Never apply it.
    ('no 60 fps cap', 0x381D3C2, 0x16, 0x381D3CF, '76b7', 'ebb7'),                              # jbe -> jmp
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
    ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA29952'
    meta = ET.SubElement(root, 'Metadata', Title='Denshattack!', Name='Unlocked frame rate (120 Hz output)',
        Note='Experimental. Needs a 120 Hz display. Restart the game after switching.',
        Author='PS5-Workspace', PatchVer='0.1', AppVer='01.001.000', AppElf='eboot.bin', isEnabled='false')
    lines = ET.SubElement(meta, 'PatchList')
    for what, start, size, at, old, new in PATCHES:
        mask, old, new = code[start:start+size], bytes.fromhex(old), bytes.fromhex(new)
        assert code.count(mask) == 1 and d.count(mask) == 1, 'signature must be unique: ' + what
        assert len(old) == len(new) and code[at:at+len(old)] == old and at + len(old) <= start + size, what
        ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset=hex(at - start), Value=new.hex())
    ET.indent(root)
    out = Path(__file__).with_name('PPSA29952.xml')
    out.write_bytes(ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n')
    print('OK:', len(PATCHES), 'places')


if __name__ == '__main__':
    main()
