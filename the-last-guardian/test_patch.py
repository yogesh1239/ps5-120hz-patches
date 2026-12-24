"""Run: python3 test_patch.py <unlocked eboot.bin>. Checks that the 120 Hz entry replaces the bytes we expect in 01.03."""
import struct, sys, pathlib, xml.etree.ElementTree as E
d = open(sys.argv[1], "rb").read()
want = {0x105151A: "be01000000", 0x10518D6: "e82dc48600", 0x1055E89: "e87a7e8600"}
m = next(m for m in E.parse(pathlib.Path(__file__).with_name("CUSA03745.xml")).iter("Metadata") if m.get("NeoRequires") == "120hz")
lines = {int(l.get("Address"), 16): bytes.fromhex(l.get("Value")) for l in m.iter("Line")}
assert set(lines) == set(want)
off = struct.unpack_from("<Q", d, struct.unpack_from("<Q", d, 32)[0] + 8)[0]  # first program header = code, base 0x400000
for a, v in lines.items():
    old = d[off + a - 0x400000:][:len(v)].hex()
    assert old == want[a], (hex(a), old)
print("OK:", len(lines), "lines fit the game")
