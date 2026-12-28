"""Check CUSA03173.xml against the original game file. Run: python3 test_patches.py [other.xml]"""
import itertools, os, struct, sys, xml.etree.ElementTree as ET

XML = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "CUSA03173.xml")
EBOOT = sys.argv[1]  # your own unlocked eboot.bin, version 1.09
BASE, CAVE = 0x400000, 0x5480000
ANY = "Any Frame Rate up to 120 (120 Hz + VRR)"
FPS = {ANY, "60 FPS++ with speed fixes", "90 FPS++ (120 Hz + VRR)", "60 FPS (With Deltatime)", "30 FPS Fix (Proper Frame Pacing)"}
SPEED = {n + " (only with Deltatime)" for n in ("Sprint Fix", "Timing Fix", "AI and Camera Fix")}
KNOWN = {frozenset(p) for p in itertools.combinations(FPS, 2)}
KNOWN |= {frozenset(("60 FPS++ with speed fixes", s)) for s in SPEED if "Sprint" not in s}  # the sprint bytes are identical
KNOWN |= {frozenset((n, s)) for n in ("90 FPS++ (120 Hz + VRR)", ANY) for s in SPEED}
RES = ("1440p (PS4 Pro mode)", "Native 4K (PS4 Pro mode, requires 8 GiB enabled)")
KNOWN |= {frozenset(RES)}
KNOWN |= {frozenset((r, s)) for r in RES for s in ("Resolution Patch (720p)", "Performance Patch (Perf Increase)", "lower specific renders (Perf Increase)")}
KNOWN |= {frozenset(p) for p in itertools.combinations(("Performance Patch (Perf Increase)", "1440p Light Grid (Perf Increase)", "4K Light Grid (Perf Increase)"), 2)}
KNOWN |= {frozenset(("Timing Fix (only with Deltatime)", "Restore Change Appearance Feature"))}

data = open(EBOOT, "rb").read()
count, = struct.unpack_from("<H", data, 0x18)
elf = 0x20 + 32 * count
phdr = [struct.unpack_from("<IIQQQQQQ", data, elf + 0x40 + 56 * i)
        for i in range(struct.unpack_from("<H", data, elf + 0x38)[0])]
segs = []  # (start, file end, memory end, file offset)
for i in range(count):
    flags, off = struct.unpack_from("<QQ", data, 0x20 + 32 * i)
    p = phdr[flags >> 20 & 0xfff]
    if flags & 0x800 and p[0] == 1:
        segs.append((BASE + p[3], BASE + p[3] + p[5], BASE + p[3] + p[6], off))

def original(a):
    for start, fend, mend, off in segs:
        if start <= a < fend: return data[off + a - start]
        if start <= a < mend: return 0
    raise AssertionError(f"{a:#x} is outside the program")

def address(line):
    if line.get("Type") != "mask": return int(line.get("Address"), 16)
    pat = bytes.fromhex(line.get("Address"))
    hits = [start + data.find(pat, off, off + fend - start) - off for start, fend, _, off in segs if data.find(pat, off, off + fend - start) >= 0]
    assert len(hits) == 1, "pattern found %d times" % len(hits)
    return hits[0] + int(line.get("Offset"))

def value(line):
    t, v = line.get("Type"), line.get("Value")
    size = {"byte": 1, "bytes16": 2, "bytes32": 4, "bytes64": 8}.get(t)
    if size: return (int(v, 0) & (1 << 8 * size) - 1).to_bytes(size, "little")
    if t in ("bytes", "mask"): return bytes.fromhex(v)
    if t == "float32": return struct.pack("<f", float(v))
    if t == "utf16": return v.encode("utf-16le") + b"\0\0"
    raise AssertionError("unknown type " + t)

patches = {}
for m in ET.parse(XML).iter("Metadata"):
    name, writes = m.get("Name"), {}
    assert name not in patches and m.get("AppVer") == "01.09", name
    for line in m.iter("Line"):
        start = address(line)
        # push [absolute address] crashes on 14.00: the game is not loaded at a fixed place
        assert not value(line).startswith(b"\xff\x34\x25"), f"{name}: absolute address"
        for i, b in enumerate(value(line)):
            a = start + i
            assert writes.get(a, b) == b, f"{name}: two values for {a:#x}"
            writes[a] = b
    for a in writes:
        o = original(a)
        assert not (CAVE <= a < segs[0][1]) or o == 0, f"{name}: {a:#x} is not empty"
    patches[name] = writes
found = {frozenset((a, b)) for a, b in itertools.combinations(patches, 2)
         if any(patches[a][x] != patches[b][x] for x in patches[a].keys() & patches[b].keys())}
assert found <= KNOWN, [sorted(x) for x in found - KNOWN]
print(f"OK: {len(patches)} patches, {len(found)} known conflicts, no other overlaps")
