"""Lost Soul Aside (PS5, PPSA26358 v01.102.000): 120 fps patch.

Usage: python patch.py <game folder> <new output folder>

<game folder> is your own dump of the game. It is only read. The output folder gets the two
changed files, eboot.bin and sce_sys/param.json. Python 3.6 or newer, standard library only.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

# SHA-256 of the game's code, without the fake-sign wrapper, so any dump of this version matches.
CODE_SHA256 = "7bae30668295c253c9628ef18309671b0ea5d9b910f408656949f12d56c1d4e8"

# address: (expected original bytes, new bytes)
# The game already contains Unreal's own 120 Hz support, switched off. No code is added.
PATCHES = {
    # The game only tries 120 Hz if its config has bEnableHFR=True, and it does not. Always try.
    # The screen is still asked first; if it says no, the game stays at 60. jne -> jmp
    0x1340476: ("0f8581000000", "e98200000090"),
    # By default 120 Hz also needs the console's "Performance Mode" game preset. Skip that.
    # jne -> jmp
    0x1340529: ("7555", "eb55"),
    # Saved user settings can hold a frame-rate limit; always apply "no limit" (0).
    # vmovss xmm0, [rbp - 0xc] -> vxorps xmm0, xmm0, xmm0; nop
    0xDEF0EB: ("c5fa1045f4", "c5f857c090"),
}


def code_segment(data):
    """(file offset, size) of the code in the fake-signed eboot; it is loaded at address 0."""
    try:
        nseg = struct.unpack_from("<H", data, 0x18)[0]
        elf = 0x20 + nseg * 0x20
        if data[elf:elf + 4] == b"\x7fELF":
            phdrs = elf + struct.unpack_from("<Q", data, elf + 0x20)[0]
            for i in range(nseg):  # a cut-off file has segments that end past its end
                _, offset, size, _ = struct.unpack_from("<QQQQ", data, 0x20 + i * 32)
                if offset + size > len(data):
                    raise ValueError("eboot.bin is incomplete")
            for i in range(nseg):
                flags, offset, size, _ = struct.unpack_from("<QQQQ", data, 0x20 + i * 32)
                phdr = phdrs + ((flags >> 20) & 0xFFF) * 56
                kind, access, _, address = struct.unpack_from("<IIQQ", data, phdr)
                if flags & 0x800 and kind == 1 and access & 1 and address == 0:
                    return offset, size
    except struct.error:
        pass
    raise ValueError("eboot.bin is not a fake-signed PS5 executable")


def patch_eboot(data):
    offset, size = code_segment(data)
    if hashlib.sha256(data[offset:offset + size]).hexdigest() != CODE_SHA256:
        raise ValueError("eboot.bin is not the unpatched v01.102.000 game")
    out = bytearray(data)
    for address, (old, new) in PATCHES.items():
        at, old, new = offset + address, bytes.fromhex(old), bytes.fromhex(new)
        if len(old) != len(new) or out[at:at + len(old)] != old:
            raise ValueError(f"unexpected bytes at {address:#x}")
        out[at:at + len(new)] = new
    return bytes(out)


def patch_param(text):
    """Declare high-frame-rate support (value 64 in attribute3), keeping the other flags."""
    value = json.loads(text).get("attribute3")
    old = f'"attribute3": {value}'
    if isinstance(value, int) and text.count(old) == 1:
        text = text.replace(old, f'"attribute3": {value | 64}')
        if json.loads(text)["attribute3"] == value | 64:
            return text
    raise ValueError("sce_sys/param.json has no readable attribute3")


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python patch.py <game folder> <new output folder>")
    game, out = Path(sys.argv[1]), Path(sys.argv[2])
    if game.resolve() in (out.resolve(), *out.resolve().parents):
        sys.exit("error: the output folder must be outside the game folder")
    try:
        # both files are checked before anything is written
        eboot = patch_eboot((game / "eboot.bin").read_bytes())
        param = patch_param((game / "sce_sys" / "param.json").read_bytes().decode("utf-8"))
        # a new folder, so nothing can be overwritten, not even through a link
        out.mkdir(parents=True)
        (out / "sce_sys").mkdir()
        (out / "eboot.bin").write_bytes(eboot)
        (out / "sce_sys" / "param.json").write_bytes(param.encode("utf-8"))
    except (OSError, ValueError) as error:
        sys.exit(f"error: {error}")
    print(f"done: {out / 'eboot.bin'} and {out / 'sce_sys' / 'param.json'}")


if __name__ == "__main__":
    main()
