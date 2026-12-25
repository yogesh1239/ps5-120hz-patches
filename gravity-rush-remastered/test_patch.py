"""Usage: test_patch.py <unlocked eboot.bin>. Checks that each mod lands in program code and that mods used together do not overlap."""
import itertools, os, struct, sys, xml.etree.ElementTree as ET
d = open(sys.argv[1], "rb").read()
SEGS = [(0x400000, 0xb710, 0x15e785c), (0x19e8000, 0x15f6c10, 0x790748)]  # address, file offset, size (US 1.00)
def rd(a, n):
    for va, o, s in SEGS:
        if va <= a and a + n <= va + s: return d[o + a - va:o + a - va + n]
    raise AssertionError(f"{a:#x} is outside the program")
assert rd(0x7f0480, 6) == bytes.fromhex("ffa088000000") and struct.unpack("<f", rd(0x1441c10, 4))[0] == struct.unpack("<f", struct.pack("<f", 1 / 60))[0], "wrong game version"
root = ET.parse(os.path.join(os.path.dirname(os.path.abspath(__file__)), "CUSA01130.xml")).getroot()
mods = {m.get("Name"): [(int(l.get("Address"), 16), bytes.fromhex(l.get("Value"))) for l in m.iter("Line")] for m in root.iter("Metadata")}
for n, lines in mods.items():
    same = sum(rd(a, len(b)) == b for a, b in lines)
    for a, b in lines:
        if a >= 0x19c3200 and a < 0x19e8000: assert not any(rd(a, len(b))), f"{n}: {a:#x} is not empty space"
    print(f"{n}: {len(lines)} changes, {same} already equal")
for x, y in itertools.combinations(mods, 2):
    hit = [hex(a) for a, b in mods[x] for c, e in mods[y] if a < c + len(e) and c < a + len(b)]
    either_or = ("1440p" in x + y and "4K" in x + y) or ("120 fps" in (x, y) and "FPS Unlock" in x + y)
    if hit: assert either_or, (x, y, hit)
# The unlock entry must leave the game's own timers alone: they read the measured frame time (0x19e8434) and tick count (0x19e843c).
unlock = next(v for k, v in mods.items() if k.startswith("FPS Unlock"))
assert sorted(a for a, _ in unlock) == [0x494308, 0x4968f0]
for a, target in ((0x57fcd4, 0x19e8434), (0x57fdd1, 0x19e8434), (0x7573da, 0x19e8434), (0x757219, 0x19e843c), (0x757279, 0x19e843c), (0x5f900f, 0x19e843c)):
    assert a + 7 + struct.unpack("<i", rd(a + 3, 4))[0] == target, hex(a)
print("OK")
