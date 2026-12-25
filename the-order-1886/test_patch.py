"""Usage: test_patch.py <eboot.bin 1.02>   (needs capstone)
The PS5 loads the game at a random address, so mod code must not hold fixed addresses. Also checks that every call into our rewritten block hits an instruction start."""
import re, struct, sys, pathlib
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
d = open(sys.argv[1], "rb").read(); n = struct.unpack_from("<H", d, 0x18)[0]; e = 0x20 + n * 32
seg = [struct.unpack_from("<QQQQ", d, 0x20 + i * 32) for i in range(n)]
ph = [struct.unpack_from("<IIQQQQQQ", d, e + struct.unpack_from("<Q", d, e + 0x20)[0] + i * 56) for i in range(struct.unpack_from("<H", d, e + 0x38)[0])]
off = next(s[1] for s in seg if s[0] & 0x800 and s[0] >> 20 & 0xfff == 0); end = 0x400000 + ph[1][3]; top = end + ph[1][6]
game = lambda a, k: d[off + a - 0x400000:off + a - 0x400000 + k]
md = Cs(CS_ARCH_X86, CS_MODE_64)
xml = pathlib.Path(__file__).with_name("CUSA00785.xml").read_text(encoding="utf-8")
E = {re.search(r' Name="([^"]*)"', t)[1]: {int(a, 16): bytes.fromhex(v.replace("0x", "")) for a, v in re.findall(r'Address="([^"]*)" Value="([^"]*)"', t)} for t in re.findall(r"<Metadata.*?</Metadata>", xml, re.S)}
assert len(E) == 11
for name, P in E.items():
    for a, b in P.items():
        assert 0x400000 <= a and a + len(b) <= end, (name, hex(a))
        if len(b) > 100: # code blocks: forms that use a fixed address
            for m in re.finditer(rb"[\x04\x0c\x14\x1c\x24\x2c\x34\x3c]\x25(....)|\x48[\xa1\xa3\xb8-\xbf](....)\x00\x00\x00\x00|\x48\xc7[\xc0-\xc7](....)|[\xb8-\xbf](....)|\x0f\xb6[\x80-\xbf](....)|\x88[\x80-\xbf](....)", b, re.S):
                v = struct.unpack("<I", next(g for g in m.groups() if g))[0]; assert not 0x1000000 < v < top or v & 0xffff == 0 or v == 0x1000100, (name, hex(a + m.start()), hex(v))
    if 0x19b9ed0 in P:
        starts = {i.address for i in md.disasm(P[0x19b9ed0], 0x19b9ed0)}
        for a, b in P.items():
            if b[0] == 0xe8:
                t = a + 5 + struct.unpack("<i", b[1:5])[0]
                if 0x19b9ed0 <= t < 0x19b9f88: assert t in starts, (hex(a), hex(t))
i = next(md.disasm(game(0x10a48a4, 2), 0x10a48a4)); assert (i.mnemonic, i.op_str) == ("jae", "0x10a48b1")
assert not {0x10a48a4} & {a + k for n in E if "motion" not in n for a, b in E[n].items() for k in range(len(b))}
# 4K entries: both memory requests go to our helpers, which store the address the rest of the mod uses
def movabs(b): return [int(i.op_str.split(", ")[1], 16) for i in md.disasm(b, 0) if i.mnemonic == "movabs"]
for name, P in E.items():
    if "PS4 Pro mode" not in name: continue
    want = {}
    for site, reg in ((0x698d23, "pool"), (0x698f1b, "next")):
        assert game(site, 8) == bytes.fromhex("48c745c000000000") and P[site][0] == 0xe8
        h = site + 5 + struct.unpack("<i", P[site][1:5])[0]; ins = [(i.mnemonic, i.op_str) for i in md.disasm(P[h], h)]
        assert ins[1:] == [("mov", "qword ptr [rbp - 0x40], rax"), ("ret", "")], ins; want[reg], = movabs(P[h]); assert not any(game(h, 15))
    size = struct.unpack("<I", P[0x698d34])[0]; assert want["next"] == want["pool"] + size and size % 0x200000 == 0 and want["pool"] % 0x200000 == 0
    c = P[0x19ba000]; at = lambda a, f="<I": struct.unpack_from(f, c, a - 0x19ba000)[0]
    small = at(0x19bbbaa, "<Q"); assert small == at(0x19bb9d4) << 8 and want["pool"] < small and small + 125 * 4 <= want["next"] # inside the pool: the next area holds live command lists (GPU crash 2026-12-24)
    lo, hi = want["pool"], want["next"]
    assert all(lo <= at(a) << 8 < hi for a in (0x19ba7b4, 0x19ba914, 0x19baa04, 0x19bb647, 0x19ba760, 0x19bb9ac, 0x19bb9c0))
    k = c.index(bytes.fromhex("ff0388be")); assert (c[k + 8] - 0x80) << 32 | struct.unpack_from("<I", c, k + 4)[0] == at(0x19bb9ac) << 8 == at(0x19bb9c0) << 8
    assert at(0x19ba914) << 8 == lo + 0xb52e00 and at(0x19baa04) << 8 == lo + 0xb52b00 and at(0x19bb9ac) << 8 == lo + 0x7fd0000 + struct.unpack("<I", P[0x10a5e95])[0] # measured on the PS5
    window, room = at(0x19bb95d, "<Q"), at(0x19bb955); assert lo < window and window + room <= small
    if 0x19b9ed0 in P:
        third = set(movabs(P[0x19b9ed0])); assert len(third) == 1; third, = third; assert third + 0x1fe0000 <= small and third >= window + (at(0x19bb948) if "16:9" not in name else room)
    dim = lambda a, o=0: struct.unpack_from("<I", P[a], o)[0]
    w, h = (2560, 1440) if "1440p" in name else (3840, 2160); rh = h if "16:9" in name else 1600; rows = (h + 63) // 64 * 64
    assert (dim(0xc96b47), dim(0xc96b51), dim(0xc39c54, 1), dim(0xc39c59, 1)) == (w, h, w, rh) and at(0x19ba06f) == w * rows // 64 - 1
    assert (at(0x19bba04), at(0x19bba08)) == (w // 8, rh // 8) and struct.pack("<I", 0x160c0c80 + w // 64) in c
    first = w * ((rh + 63) // 64 * 64) * 8; assert first - 0x100000 < at(0x19bb93f) <= first  # moved pictures start behind the first one
    # every helper that calls a system function must do so with the stack at 16 bytes (it is entered at 16n+8)
    for start, blob, base in [(0x19bbf00, c, 0x19ba000)] + ([(0x19bbf50, P[0x19bbf50], 0x19bbf50)] if 0x19bbf50 in P else []):
        depth = 8; n = 0
        for i in md.disasm(blob[start - base:], start):
            if i.mnemonic == "push": depth += 8
            elif i.mnemonic == "pop": depth -= 8
            elif i.op_str.startswith("rsp, "): depth += int(i.op_str[5:], 16) * (1 if i.mnemonic == "sub" else -1)
            elif i.mnemonic == "call": assert depth % 16 == 0 and 0x12f4000 < int(i.op_str, 16) < 0x12f5000, (name, hex(i.address)); n += 1
            elif i.mnemonic == "ret": break
        assert depth == 8 and n == 1
    # nothing may still point into the author's old layout
    for a, b in P.items():
        if len(b) < 100: continue
        for k in range(len(b) - 7):
            v = struct.unpack_from("<Q", b, k)[0]; assert not 0x244a00000 <= v < 0x290c00000, (name, hex(a + k), hex(v))
    assert ("16:9" in name) == (0x84ce8c in P)
    sites = sorted((a, a + len(b)) for a, b in P.items()); assert all(x[1] <= y[0] for x, y in zip(sites, sites[1:])), name
print("OK", {k: len(v) for k, v in E.items()})
for tag in re.findall(r"<Metadata[^>]*16:9 \(PS4[^>]*>", xml): assert ('NeoRequires="pro,8gib,120hz"' if "60fps" in tag else 'NeoRequires="pro,8gib"') in tag
