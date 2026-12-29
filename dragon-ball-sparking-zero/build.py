"""python build.py eboot.bin -> PPSA15210.xml. Needs the decrypted eboot.bin of PPSA15210 03.000.005 (only read)."""
import hashlib, struct, sys
import xml.etree.ElementTree as ET
from pathlib import Path

SHA = '87430d42ad8b0fcb14e35fe5e7928696ef6ad03923c4516e301c248a60d4b9e6'
OFF, CODE = 0x4000, 0x5e0d9dc              # place in the file = address + OFF
RATE = 0x84e4670                           # int: 60, or 120 once the screen accepted 120 Hz
DELTA = 0x84e5050                          # double: seconds of the last frame (FApp::DeltaTime)
STEP = 0x8818d6c                           # unused gap after a 1-byte variable; here: the same as a float, at most 1/30
CAVE, CAVE_END = 0x4cad786, 0x4cad7bc      # fixed frame rate path of the engine's clock, dead once that option is ignored
HOOK, BACK = 0x4cadb5d, 0x4cadb64

rel = lambda op, at, to: op + struct.pack('<i', to - at - len(op) - 4)


def constant(raw, value):
    """Address of a float in the read-only data."""
    b = struct.pack('<f', value); i = raw.index(b, 0x5e14000)
    while i % 4: i = raw.index(b, i + 1)
    assert i < 0x5e14000 + 0x15036c9
    return i - OFF


def cave(raw):
    c = b''
    for op, to in ((b'\x48\x8d\x0d', DELTA),                       # lea rcx,[DELTA]  (the instruction the hook replaces)
                   (b'\xc5\xfb\x5a\x01', None),                    # vcvtsd2ss xmm0,xmm0,[rcx]
                   (b'\xc5\xfa\x5d\x05', constant(raw, 1 / 30)),   # vminss xmm0,xmm0,[1/30]
                   (b'\xc5\xfa\x11\x05', STEP),                    # vmovss [STEP],xmm0
                   (b'\xe9', BACK)):
        c += op if to is None else rel(op, CAVE + len(c), to)
    blink = CAVE + len(c)
    for op, to in ((b'\xc5\xfa\x10\x15', STEP),                    # vmovss xmm2,[STEP]
                   (b'\xc5\xea\x59\x15', constant(raw, -3.0)),     # vmulss xmm2,xmm2,[-3]   (-0.05 = -3/60)
                   (b'\xe9', 0x1f4e504)):
        c += rel(op, CAVE + len(c), to)
    assert len(c) <= CAVE_END - CAVE
    return c, blink


def unlock(raw):
    """(what, address, old bytes, new bytes), in this order."""
    c, blink = cave(raw)
    fixed = [('ignore bUseFixedFrameRate', a, '40', b'\0') for a in
             (0x20b0e89, 0x255e406, 0x46f8e43, 0x4cad4e9, 0x4cad589, 0x4cad75c, 0x4cad77a, 0x4cad7c7, 0x4cad8ff, 0x4cad9ce)]
    step = lambda what, a, old, op: (what, a, old, rel(bytes.fromhex(op), a, STEP))
    return [
        ('ask the screen for 120 Hz although bEnableHFR is off', 0x255e170, '744b', b'\x90\x90'),
        ('use the answer', 0x255e2af, '488b07ff90900000004189c7', b'\x83\x3d' + struct.pack('<i', RATE - 0x255e2b6) + bytes.fromhex('78410f94c790')),
        ('report the real refresh rate', 0x25830ff, '7406', b'\x90\x90'),
        ('the same for the setting', 0x2cbae3f, '2305df48a205', b'\x90' * 6),
        *fixed,
        ('added code', CAVE, None, c),
        ('fill the step each frame', HOOK, '488d0dec748303', rel(b'\xe9', HOOK, CAVE) + b'\x90\x90'),
        step('widget clock in slow motion', 0x1d5ded7, 'c5fa100559fbce04', 'c5fa1005'),
        step('battle screen clock in slow motion', 0x1e876b9, 'c5fa10057763bc04', 'c5fa1005'),
        step('wait of 0.1 s before a battle setup step', 0x199f6dc, 'c5fa580554e30a05', 'c5fa5805'),
        step('character blend, up', 0x1b74726, 'c5fa580d0a93ed04', 'c5fa580d'),
        step('character blend, down', 0x1b74744, 'c5fa5805849ded04', 'c5fa5c05'),
        step('battle gauge, up', 0x1f4e540, 'c5fa5815f0f4af04', 'c5fa5815'),
        step('battle gauge, hold time', 0x1f4e557, 'c5e2581dd9f4af04', 'c5e2581d'),
        step('battle gauge, down', 0x1f4e581, 'c5fa581547ffaf04', 'c5fa5c15'),
        ('battle gauge, fast drop', 0x1f4e4fc, 'c5fa1015dcf7af04', rel(b'\xe9', 0x1f4e4fc, blink) + b'\x90\x90\x90'),
    ]


def resolution(raw):
    # The engine copies its automatic resolution settings here each time. movzx eax,al; vmovss xmm0,[r14+rax*4] -> mov dword [rbx+n],value
    put = lambda n, v: b'\xc7\x43' + bytes([n]) + struct.pack('<f', v) + b'\x90\x90'
    return [
        ('smallest size: 50 % instead of 25 %', 0x46730f3, '0fb6c0c4c17a100486', put(0x08, 0.5)),
        ('do not overwrite it', 0x467310b, 'c5fa114308', bytes.fromhex('0f1f440000')),
        ('aim at 8.9 ms per picture instead of 16.6', 0x467317a, '0fb6c0c4c17a100486', put(0x10, 8.9)),
        ('do not overwrite it', 0x467318a, 'c5fa114310', bytes.fromhex('0f1f440000')),
    ]


ENTRIES = [
    ('Unlocked frame rate (120 Hz output)', unlock, 'Experimental. Offline only. Needs a 120 Hz screen, best with VRR. Restart the game after switching.'),
    ('Lower automatic resolution (aims at 120 instead of 60)', resolution,
     'Use it together with the unlocked frame rate. The picture gets softer in heavy scenes. Restart the game after switching.'),
]


def main():
    raw = Path(sys.argv[1]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA, 'expected the decrypted PPSA15210 03.000.005 eboot.bin'
    trial = bytearray(raw)
    root = ET.Element('Patch'); ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA15210'
    for name, places, note in ENTRIES:
        meta = ET.SubElement(root, 'Metadata', Title='DRAGON BALL: Sparking! ZERO', Name=name, NeoRequires='120hz', Note=note,
                             Author='PS5-Workspace', PatchVer='0.2', AppVer='03.000.005', AppElf='eboot.bin', isEnabled='false')
        lines = ET.SubElement(meta, 'PatchList')
        for what, at, old, new in places(raw):
            o = at + OFF
            assert old is None or trial[o:o + len(new)].hex() == old, what
            # The search text is what the program holds at that moment, because Patch Manager applies the lines in order.
            before, size = 8, max(len(new) + 8, 24)
            while trial.count(mask := bytes(trial[o - before:o - before + size + before])) != 1:
                before += 4; assert before < 64, what
            ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset=hex(before), Value=new.hex())
            trial[o:o + len(new)] = new
    ET.indent(root)
    Path(__file__).with_name('PPSA15210.xml').write_bytes(ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n')
    print('OK:', ', '.join(f'{len(m.findall(".//Line"))} lines in "{m.get("Name")}"' for m in root.iter('Metadata')))


if __name__ == '__main__':
    main()
