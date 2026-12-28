"""Usage: python build.py eboot.bin   Writes PPSA01341.xml next to this file. Needs keystone-engine. Takes the decrypted eboot.bin."""
from pathlib import Path
import struct, sys
import xml.etree.ElementTree as ET
from keystone import Ks, KS_ARCH_X86, KS_MODE_64

FILE_OFFSET = 0x4000                    # place in the file = address + this
OPEN, OPEN_SLOT = 0x1E75CD0, 0x26D3578  # the game's stub for sceVideoOutOpen and the slot with its real address
CHECK, SWITCH = 0x5CE0, 0x1480          # sceVideoOutIsOutputSupported and sceVideoOutConfigureOutput, counted from it (firmware 14.00)
OPEN_PAGE = 0x6C0                       # its place in a 16 KB memory page on 14.00; a rough check, not proof of the firmware
FIXED, PHYSICS = 0x2F7B4A0, 0x2F8C3B0   # the engine's fixed step, and the pointer to its physics manager
CAVE, CAVE_END = 0xBDC9B9, 0xBDD434     # text of the debug option physicsDebugPrintTimingStats, which is off and has no other user
OPEN_CALL, STEP_STORE, STEP_BACK = 0x90AE8C, 0xB28276, 0xB2827B

# Output mode 15 = 120 Hz, as in ../yakuza-kiwami-3/build.py. If it is refused, the display stays at 60 Hz.
DISPLAY = f"""
    push rbx
    call {OPEN}
    mov ebx, eax
    test eax, eax
    js done
    mov rax, qword ptr [rip + OPEN_SLOT]
    mov ecx, eax
    and ecx, 0x3FFF
    cmp ecx, {OPEN_PAGE}
    jne done
    add rax, {CHECK}
    call ask
    dec eax
    jne done
    mov rax, qword ptr [rip + OPEN_SLOT]
    add rax, {SWITCH}
    call ask
done:
    mov eax, ebx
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

# End of the time step. rbx = clock, xmm3 = time of this frame, xmm1 = 1/59.94 (1/29.97 in cinematic mode).
# The engine never let a frame count for less than xmm1, so it ran too fast above 60 fps. Now the limit is 1/250 s.
# Physics makes one step per frame of the fixed length FIXED. Give it the real time instead, but never more than before.
STEP = f"""
    mov eax, 0x3B83126F
    vmovd xmm0, eax
    vmaxss xmm3, xmm3, xmm0
    vmovss dword ptr [rbx + 0x20], xmm3
    vmovss dword ptr [rbx + 0x24], xmm3
    vminss xmm0, xmm3, xmm1
    vmovss dword ptr [rip + FIXED], xmm0
    mov rax, qword ptr [rip + PHYSICS]
    test rax, rax
    je back
    vmovss dword ptr [rax + 0x2C], xmm0
back:
    jmp {STEP_BACK}
"""


def assemble(asm, at):
    """Keystone does not resolve [rip + name], so put in markers and turn them into distances."""
    names = {'OPEN_SLOT': OPEN_SLOT, 'FIXED': FIXED, 'PHYSICS': PHYSICS}
    for i, name in enumerate(names):
        asm = asm.replace(f'[rip + {name}]', f'[rip + {0x11223340 + i}]')
    code = bytearray(Ks(KS_ARCH_X86, KS_MODE_64).asm(asm, at)[0])
    for i, target in enumerate(names.values()):
        while (p := code.find(struct.pack('<I', 0x11223340 + i))) >= 0:
            struct.pack_into('<i', code, p, target - (at + p + 4))
    return bytes(code)


display = assemble(DISPLAY, CAVE)
STEP_AT = CAVE + len(display)
step = assemble(STEP, STEP_AT)
jump = lambda op, at, to: op + struct.pack('<i', to - at - 5)

# (what it does, start of the signature, its length, patched address, original bytes or None, new bytes)
PLACES = [
    ('added code', CAVE, len(display + step), CAVE, None, display + step),
    ('ask for 120 Hz when the display is opened', 0x90AE7A, 0x1A, OPEN_CALL, bytes.fromhex('e83fae5601'), jump(b'\xe8', OPEN_CALL, CAVE)),
    ('do not give physics the fixed step first', 0xB28118, 0x12, 0xB28125, bytes.fromhex('e8665c0b00'), bytes.fromhex('0f1f440000')),
    ('do not round frame times to whole 60 Hz steps', 0xB28191, 0x20, 0xB2819B, bytes.fromhex('0f857d000000'), bytes.fromhex('90e97d000000')),
    ('no 1/59.94 s minimum per frame', 0xB28242, 0x1A, 0xB28251, b'\x76\x09', b'\xeb\x09'),
    ('finish the time step in the added code', 0xB28263, 0x20, STEP_STORE, bytes.fromhex('c5fa115b24'), jump(b'\xe9', STEP_STORE, STEP_AT)),
    # The simulation of hanging chains (the engine's "MultiChain", 0xe6f180) takes 1/59.94 s from the display. Give it the step from above.
    # mov rax,[rax]; vdivss xmm0,xmm0,[rax+0x28]  ->  vmovss xmm0,[FIXED]
    ('real time for hanging chains', 0xE6F1E3, 0x20, 0xE6F1F1, bytes.fromhex('488b00c5fa5e4028'),
        b'\xc5\xfa\x10\x05' + struct.pack('<i', FIXED - 0xE6F1F9)),
    # Movies showed one picture per screen refresh (or per two). Always use the movie player's own clock, as the game
    # already does when the display mode and the movie do not match.
    ('movies follow the clock', 0x98247E, 0x12, 0x982486, bytes.fromhex('0f88f2000000'), bytes.fromhex('90e9f2000000')),
]
NOTE = ('Firmware 14.00 only. Experimental. Needs a 120 Hz screen, best with VRR. Performance mode is unlocked up to 120, cinematic mode up to 60. '
        'Restart the game after switching.')


def main():
    d = Path(sys.argv[1]).read_bytes()
    assert CAVE + len(display + step) <= CAVE_END
    root = ET.Element('Patch')
    ET.SubElement(ET.SubElement(root, 'TitleID'), 'ID').text = 'PPSA01341'
    meta = ET.SubElement(root, 'Metadata', Title="Demon's Souls", Name='Unlocked frame rate (120 Hz output)', NeoRequires='120hz', Note=NOTE,
        Author='PS5-Workspace', PatchVer='0.1', AppVer='01.007.000', AppElf='eboot.bin', isEnabled='false')
    lines = ET.SubElement(meta, 'PatchList')
    for what, start, size, at, old, new in PLACES:
        mask = d[start + FILE_OFFSET:start + FILE_OFFSET + size]
        assert d.count(mask) == 1, 'signature must be unique: ' + what
        assert old is None or (len(old) == len(new) and d[at + FILE_OFFSET:at + FILE_OFFSET + len(old)] == old), what
        assert start <= at and at + len(new) <= start + size, what
        ET.SubElement(lines, 'Line', Type='mask', Address=mask.hex(' '), Offset=hex(at - start), Value=new.hex())
    ET.indent(root)
    Path(__file__).with_name('PPSA01341.xml').write_bytes(ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n')
    print('OK: added code', len(display + step), 'of', CAVE_END - CAVE, 'bytes')


if __name__ == '__main__':
    main()
