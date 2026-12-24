"""Oblivion Remastered (PS5, PPSA21203 v01.512.105): stutter fixes, optional 120 Hz.

python3 patch.py <game folder> <new output folder> [120]

The game folder is only read. The output folder gets the changed files at their places in the game. Needs keystone-engine.
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

from keystone import KS_ARCH_X86, KS_MODE_64, Ks

import build
sys.path.insert(0, str(Path(__file__).parent / "extra"))
import module

SHA256 = "2f193148a1985bbf18e33ebd7da8e40bb44ae9f201f46bc05c82c20c4f02f67e"
NEW = 0x6457C60         # free room after the last code byte
END = 0x6458000         # the next segment starts here

GRID, TEARDOWN = 0x5DB1750, 0x5D57F50
GRIDS, SLOTS, DATA, FLAGS = 0x8440DA8, 0x843D000, 0x843C170, 0x843EB98

# Unload old areas one per frame (idea and order: CellBufferPacedEvict, OblivionPerfFix, MIT).
# ponytail: if the frame's earlier, rare call (0x6253a87) shifted, one area is still unloaded in that frame; a flag would stop it.
# rdi = world object. Runs the original area shift; in a frame without a shift, unloads the oldest spare area.
PACED = f"""
    push rbx
    mov rbx, rdi
    call {GRID:#x}
    test al, al
    jne done
    cmp qword ptr [rbx + 0x50], 0
    jne done
    mov rcx, qword ptr [rbx + 0x60]
    test rcx, rcx
    je done
    mov r8, qword ptr [rip + FLAGS]
    test r8, r8
    je done
    test dword ptr [r8 + 0x30], 0x40801
    jne done
    mov r9, qword ptr [rip + DATA]
    test r9, r9
    je done
    mov edx, dword ptr [rip + GRIDS]
    lea esi, [rdx + 2]
    imul esi, edx
    inc esi
    mov eax, dword ptr [rip + SLOTS]
next:
    cmp eax, esi
    jbe done
    dec eax
    mov rdi, qword ptr [rcx + rax*8]
    test rdi, rdi
    je next
    mov dl, byte ptr [rdi + 0x7b]
    sub dl, 5
    cmp dl, 1
    jbe done
    mov qword ptr [rcx + rax*8], 0
    mov rsi, rdi
    mov rdi, r9
    call {TEARDOWN:#x}
    mov byte ptr [rbx + 0xa1], 1
done:
    pop rbx
    ret
"""


# The old engine asks for Data\\Menus\\strings.xml; in a plain folder on /data the file is data/menus/strings.xml and
# capitals matter (not in a package). Its one function that cleans file names now also makes them small, for /app0/ only.
# rbx = output position, r14 = characters written so far, r13b = character.
LOWER_AT, LOWER, LOWER_BACK = 0x6457D00, 0x6361972, 0x63619A2
LOWERCASE = f"""
    inc r12
    lea eax, [r13 - 0x41]
    cmp eax, 25
    ja store
    cmp r14, 6
    jb store
    mov rax, rbx
    sub rax, r14
    cmp dword ptr [rax], 0x7070612f
    jne store
    cmp word ptr [rax + 4], 0x2f30
    jne store
    or r13d, 0x20
store:
    mov byte ptr [rbx], r13b
    jmp {LOWER_BACK:#x}
"""

# Clearing a big patch of grass: reserve the whole command list at once instead of growing it about 30 times
# (InstanceClearReserve). rbx = grass object, r14 = command list {data, count, room}, r15d = commands to come.
GRASS_AT, GRASS, GRASS_BACK, RESIZE = 0x6457D50, 0x2643A3A, 0x2643A53, 0x71240
GRASS_CODE = f"""
    xor r13d, r13d
    cmp r15d, 256
    jl back
    cmp dword ptr [r14 + 8], 0
    jne back
    cmp dword ptr [r14 + 12], r15d
    jge back
    mov dword ptr [r14 + 12], r15d
    mov rdi, r14
    xor esi, esi
    mov edx, r15d
    mov ecx, 0x150
    mov r8d, 16
    call {RESIZE:#x}
back:
    jmp {GRASS_BACK:#x}
"""
# Removing an area: tell its objects about it 4 at a time, inside the game's own time limit per frame, instead of all at
# once (StreamOutEndPlaySlice). rdi = area, esi = how much (0x7fffffff = everything now); returns 1 when finished.
# Area: +0x98 objects, +0xa0 how many, +0x240 the game's own position counter; top bit set = our phase, rest = next object.
ENDPLAY_AT, UNREGISTER, ROUTE_END = 0x6457DA0, 0x273B200, 0x218C580
ENDPLAY_CODE = f"""
    push rbp
    mov rbp, rsp
    push rbx
    push r12
    mov rbx, rdi
    mov r12d, esi
    cmp dword ptr [rbx + 0x240], 0
    jl ours
    call {UNREGISTER:#x}
    test al, al
    je out
    cmp r12d, 0x7fffffff
    je out
    cmp dword ptr [rbx + 0xa0], 0
    jle out
    mov dword ptr [rbx + 0x240], 0x80000000
    jmp more
ours:
    cmp r12d, 0x7fffffff
    je done
    mov r12d, 4
next:
    mov eax, dword ptr [rbx + 0x240]
    and eax, 0x7fffffff
    cmp eax, dword ptr [rbx + 0xa0]
    jge done
    inc dword ptr [rbx + 0x240]
    mov rcx, qword ptr [rbx + 0x98]
    mov rdi, qword ptr [rcx + rax*8]
    test rdi, rdi
    je skip
    mov esi, 3
    call {ROUTE_END:#x}
skip:
    dec r12d
    jne next
    mov eax, dword ptr [rbx + 0x240]
    and eax, 0x7fffffff
    cmp eax, dword ptr [rbx + 0xa0]
    jge done
more:
    xor eax, eax
    jmp out
done:
    mov dword ptr [rbx + 0x240], 0
    mov eax, 1
out:
    pop r12
    pop rbx
    pop rbp
    ret
"""
# Our own code file, obfix.prx (extra/obfix.c): holds what does not fit here. The first frame loads it with the game's own
# loader; it writes the address of its table to HOOKS. If the PS5 refuses the file, HOOKS stays 1 and the game runs as before.
# HOOKS = 8 unused bytes behind the last variable, in its memory page. Table: +0 end of a frame, +8 add an area.
HOOKS, ADD_AREA = 0x84B3E48, 0x2CE3FB0
FRAME, FRAME_BACK, FRAME_AT, ADD_AT, LOAD_MODULE = 0x2C5A090, 0x2C5A096, 0x6457E60, 0x6457EE0, 0x6450E20
FRAME_CODE = f"""
    push rdi
    mov rax, qword ptr [rip + HOOKS]
    cmp rax, 1
    ja run
    je back
    mov eax, 1
    mov qword ptr [rip + HOOKS], rax
    sub rsp, 32
    movabs rax, 0x626f2f307070612f
    mov qword ptr [rsp], rax
    movabs rax, 0x007872702e786966
    mov qword ptr [rsp + 8], rax
    lea rax, [rip + PROGRAM]
    mov qword ptr [rsp + 16], rax
    mov rdi, rsp
    mov esi, 8
    lea rdx, [rsp + 16]
    xor ecx, ecx
    xor r8d, r8d
    xor r9d, r9d
    call {LOAD_MODULE:#x}
    add rsp, 32
    jmp back
run:
    lea rdi, [rsp + 8]
    call qword ptr [rax]
back:
    pop rdi
    push rbp
    mov rbp, rsp
    push r15
    jmp {FRAME_BACK:#x}
"""
PROGRAM = 0
ADD_CODE = f"""
    mov rax, qword ptr [rip + HOOKS]
    cmp rax, 1
    jbe plain
    jmp qword ptr [rax + 8]
plain:
    jmp {ADD_AREA:#x}
"""


def rel(op, at, to):
    return op + struct.pack("<i", to-at-5)


def asm(text, at):
    """Assemble; [rip + NAME] becomes the exact distance to that address (always the last 4 bytes of its instruction)."""
    names = re.findall(r"\[rip \+ ([A-Z]+)\]", text)
    code = bytearray(Ks(KS_ARCH_X86, KS_MODE_64).asm(re.sub(r"\[rip \+ [A-Z]+\]", "[rip + 0x11111111]", text), at)[0])
    for name in names:
        end = code.index(b"\x11" * 4) + 4
        code[end-4:end] = struct.pack("<i", globals()[name] - (at+end))
    return bytes(code)


# Unreal's own 120 Hz support is in the game, switched off (same places as in Silent Hill f)
HZ120 = {
    # check the screen for 120 Hz although bEnableHFR is not set: je -> nop
    0x548B388: (bytes.fromhex("0f8448ffffff"), bytes.fromhex("660f1f440000")),
    # highest frame rate = what the screen passed, although rhi.EnableConsole120Fps is not set: je -> nop
    0x3511F: (bytes.fromhex("7406"), bytes.fromhex("9090")),
    # frame limit from the saved settings -> no limit
    0x25F7B6B: (bytes.fromhex("c5fa5fc1"), bytes.fromhex("c5f857c0")),
}


def edits(hz120):
    code = asm(PACED, NEW)
    assert NEW + len(code) <= LOWER_AT
    grass, endplay = asm(GRASS_CODE, GRASS_AT), asm(ENDPLAY_CODE, ENDPLAY_AT)
    frame, add = asm(FRAME_CODE, FRAME_AT), asm(ADD_CODE, ADD_AT)
    assert GRASS_AT + len(grass) <= ENDPLAY_AT and ENDPLAY_AT + len(endplay) <= FRAME_AT
    assert FRAME_AT + len(frame) <= ADD_AT and ADD_AT + len(add) <= END
    assert LOWER_AT + len(asm(LOWERCASE, LOWER_AT)) <= GRASS_AT
    return {
        # 10 spare slots: slots = grid * (grid + 2) + 1 -> grid * (grid + 4) + 1 (36 -> 46)
        0x5DAE2D3: (bytes.fromhex("8d4102"), bytes.fromhex("8d4104")),
        # the area shift that runs every frame now goes through the new code
        0x6253AF2: (b"\xe8" + struct.pack("<i", GRID-0x6253AF7), b"\xe8" + struct.pack("<i", NEW-0x6253AF7)),
        NEW: (None, code),
        LOWER_AT: (None, asm(LOWERCASE, LOWER_AT)),
        # Install state: 0 = complete, 1 = still installing, 2 = one small chunk only ("mandatory game update is required").
        # A folder game has no chunk list, so the PlayGo stand-in gives 2. The whole game is there: always 0.
        0x39AE0: (bytes.fromhex("554889e5"), bytes.fromhex("31c0c3cc")),     # xor eax, eax; ret
        LOWER: (bytes.fromhex("49ffc444882beb28"), b"\xe9" + struct.pack("<i", LOWER_AT-LOWER-5) + b"\xcc"*3),
        GRASS_AT: (None, grass),
        GRASS: (bytes.fromhex("4531edeb14"), rel(b"\xe9", GRASS, GRASS_AT)),
        ENDPLAY_AT: (None, endplay),
        **{at: (rel(b"\xe8", at, UNREGISTER), rel(b"\xe8", at, ENDPLAY_AT)) for at in (0x2CE4FB6, 0x2CE50D8)},
        FRAME_AT: (None, frame),
        FRAME: (bytes.fromhex("554889e54157"), rel(b"\xe9", FRAME, FRAME_AT) + b"\xcc"),
        ADD_AT: (None, add),
        0x27587C1: (rel(b"\xe8", 0x27587C1, ADD_AREA), rel(b"\xe8", 0x27587C1, ADD_AT)),
        # a waiting thread put back a task that must not run there, then ran the next one unchecked: now it returns and
        # tries again (BusyWaitFlagCheck, four queues; the flag of NavmeshBuildNoBusyWait only works with this)
        0x48A42: (bytes.fromhex("41f6c50174"), rel(b"\xe9", 0x48A42, 0x48C17)),
        0x48D6E: (bytes.fromhex("488b7da08b"), rel(b"\xe9", 0x48D6E, 0x48F04)),
        0x4905E: (bytes.fromhex("488b7da08b"), rel(b"\xe9", 0x4905E, 0x491F4)),
        0x493F6: (bytes.fromhex("41f6c6014c"), rel(b"\xe9", 0x493F6, 0x4968C)),
        # bone upload: masked 32-byte store that writes 16 bytes -> plain 16-byte store (BoneUploadStores)
        0x2D55041: (bytes.fromhex("c4e2652e27"), bytes.fromhex("c5f8112790")),
        # path map tiles: flag "do not run inside another task's wait" (NavmeshBuildNoBusyWait)
        0x3902E2F: (bytes.fromhex("6641c74424280300"), bytes.fromhex("6641c74424280301")),
        **(HZ120 if hz120 else {}),
    }


def patch(data, hz120=False):
    out = bytearray(data)
    assert out[:4] == b"\x54\x14\xf5\xee"
    count, = struct.unpack_from("<H", out, 0x18)
    elf = 0x20 + count*32
    phdr = elf + struct.unpack_from("<Q", out, elf+0x20)[0]
    code = next(i for i in range(count) if struct.unpack_from("<Q", out, 0x20+32*i)[0] == 0x2804)
    _, at, size, full = struct.unpack_from("<QQQQ", out, 0x20+32*code)
    assert size == full and struct.unpack_from("<IIQQQQQ", out, phdr) == (1, 1, 0x4000, 0, 0, size, size) and size <= NEW
    nxt = struct.unpack_from("<Q", out, 0x20+32*(code+1)+8)[0]
    grow = at + END - nxt
    assert 0 <= grow < 0x1000 and grow % 16 == 0
    # the code segment now fills its last page; everything behind it in the file moves back
    out[nxt:nxt] = bytes(grow)
    out[at+size:at+END] = b"\xcc" * (END-size)
    struct.pack_into("<QQ", out, 0x20+32*code+16, END, END)
    struct.pack_into("<QQ", out, phdr+0x20, END, END)
    for i in range(count):
        o, = struct.unpack_from("<Q", out, 0x20+32*i+8)
        if o >= nxt:
            struct.pack_into("<Q", out, 0x20+32*i+8, o+grow)
    struct.pack_into("<Q", out, 0x10, struct.unpack_from("<Q", out, 0x10)[0]+grow)
    for va, (old, new) in edits(hz120).items():
        assert va + len(new) <= END
        if old is not None:
            assert out[at+va:at+va+len(old)] == old, hex(va)
        out[at+va:at+va+len(new)] = new
    return bytes(out)


def main(game, dest, hz120):
    data = (game / "eboot.bin").read_bytes()
    assert hashlib.sha256(data).hexdigest() == SHA256, "not the expected eboot.bin"
    result = patch(data, hz120)
    (dest / "altar/content/paks").mkdir(parents=True)
    (dest / "eboot.bin").write_bytes(result)
    (dest / "obfix.prx").write_bytes(module.make())
    build.make(game, dest / "altar/content/paks/pakchunk99-ps5_P.pak", hz120)
    if hz120:       # tell the console that the game supports 120 Hz
        text = (game / "sce_sys/param.json").read_bytes().decode()  # keeps the line ends
        value = json.loads(text)["attribute3"]
        new, n = re.subn(rf'("attribute3"\s*:\s*){value}\b', rf"\g<1>{value | 64}", text)
        assert n == 1 and json.loads(new) == {**json.loads(text), "attribute3": value | 64}
        (dest / "sce_sys").mkdir()
        (dest / "sce_sys/param.json").write_bytes(new.encode())


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:] == ["120"])
    for f in sorted(Path(sys.argv[2]).rglob("*")):
        if f.is_file():
            print(f, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest())
