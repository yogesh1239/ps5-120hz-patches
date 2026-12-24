"""Make the settings file pakchunk99-ps5_P.pak.  Used by patch.py."""
import os
import re
import struct
from hashlib import sha1

ENGINE = "Altar/Config/PS5/PS5Engine.ini"
PROFILES = "Altar/Config/PS5/PS5DeviceProfiles.ini"
CVARS = """r.GPUScene.ParallelUpdate=1
p.MaxPayloadSize=10000000
p.Chaos.AccelerationStructureTimeSlicingMaxQueueSizeBeforeForce=100000
p.IterationsPerTimeSlice=40000
s.LevelStreamingComponentsRegistrationGranularity=1
s.AdaptiveAddToWorld.AddToWorldTimeSliceMax=2
s.AsyncLoadingTimeLimit=3
TaskGraph.TaskPriorities.NavTriggerAsyncQueries=nnn
"""
PHYSICS = """
[/Script/Engine.PhysicsSettings]
MaxSubstepDeltaTime=0.030000
MaxSubsteps=4
"""
# only in the 120 Hz version
SMOOTH = """
[/Script/Engine.Engine]
bSmoothFrameRate=False
"""
# with less than 800 MB free the game cleaned its memory every 1 second
GC = ("gc.LowMemory.TimeBetweenPurgingPendingKillObjects=1", "gc.LowMemory.TimeBetweenPurgingPendingKillObjects=10")
HZ120 = [("r.DynamicRes.FrameTimeBudget=16.667", "r.DynamicRes.FrameTimeBudget=11.111"),
         ("t.TargetFrameTimeThreshold=16.667", "t.TargetFrameTimeThreshold=8.333"),
         ("t.MaxFPS=60", "t.MaxFPS=120")]


def fstr(b, o):
    n, = struct.unpack_from("<i", b, o)
    return b[o+4:o+4+n-1].decode("latin1"), o+4+n


def pstr(s):
    return struct.pack("<i", len(s)+1) + s.encode() + b"\0"


def path_hash(path, seed):
    h = (0xcbf29ce484222325 + seed) & (1 << 64)-1
    for c in path.lower().encode("utf-16le"):
        h = ((h ^ c) * 0x100000001b3) & (1 << 64)-1
    return h


def read(pak, name):
    """Return seed, path hash entry offset and data of one stored file, checking every hash on the way."""
    with open(pak, "rb") as f:
        def at(o, n):
            f.seek(o)
            return f.read(n)
        foot = at(os.path.getsize(pak)-221, 221)
        magic, ver, off, size = struct.unpack_from("<IIQQ", foot, 17)
        assert (foot[16], magic, ver) == (0, 0x5A6F12E1, 11)
        index = at(off, size)
        assert sha1(index).digest() == foot[41:61]
        mount, o = fstr(index, 0)
        assert mount == "../../../"
        _, seed, has = struct.unpack_from("<iQi", index, o)
        po, pn = struct.unpack_from("<QQ", index, o+16)
        fo, fn = struct.unpack_from("<QQ", index, o+56)
        paths, full = at(po, pn), at(fo, fn)
        assert has == 1 and sha1(paths).digest() == index[o+32:o+52] and sha1(full).digest() == index[o+72:o+92]
        hashes = dict(struct.unpack_from("<Qi", paths, 4+12*i) for i in range(struct.unpack_from("<i", paths)[0]))
        entry, q = None, 4
        for _ in range(struct.unpack_from("<i", full)[0]):
            d, q = fstr(full, q)
            n, = struct.unpack_from("<i", full, q)
            q += 4
            for _ in range(n):
                x, q = fstr(full, q)
                if d+x == name:
                    entry, = struct.unpack_from("<i", full, q)
                q += 4
        assert entry is not None and hashes[path_hash(name, seed)] == entry
        flags, eo, n = struct.unpack_from("<III", index, o+96+entry)
        assert flags == 0xE0000000                      # stored, not encrypted
        head = at(eo, 53)
        data = at(eo+53, n)
        assert sha1(data).digest() == head[28:48]
        return seed, data


def build(seed, files):
    """files: {name: data}, all in one folder."""
    folder = next(iter(files)).rsplit("/", 1)[0].split("/")
    assert all(n.split("/")[:-1] == folder for n in files)
    dirs = ["/"]
    for p in folder:
        dirs.append((dirs[-1] if dirs[-1] != "/" else "") + p + "/")
    body = hashes = names = entries = b""
    for name, data in files.items():
        n, e = len(data), struct.pack("<i", len(entries))
        entries += struct.pack("<III", 0xE0000000, len(body), n)
        body += struct.pack("<QQQI", 0, n, n, 0) + sha1(data).digest() + bytes(5) + data
        hashes += struct.pack("<Q", path_hash(name, seed)) + e
        names += pstr(name.split("/")[-1]) + e
    tree = struct.pack("<i", len(dirs))
    for d in dirs[:-1]:
        tree += pstr(d) + struct.pack("<i", 0)
    tree += pstr(dirs[-1]) + struct.pack("<i", len(files)) + names
    paths = struct.pack("<i", len(files)) + hashes + tree
    top = pstr("../../../") + struct.pack("<iQ", len(files), seed)
    pos = len(body) + len(top) + 2*40 + 4 + len(entries) + 4

    def ref(o, b):
        return struct.pack("<iQQ", 1, o, len(b)) + sha1(b).digest()
    index = (top + ref(pos, paths) + ref(pos+len(paths), tree)
             + struct.pack("<i", len(entries)) + entries + struct.pack("<i", 0))
    assert len(body)+len(index) == pos
    return (body + index + paths + tree + bytes(17) + struct.pack("<IIQQ", 0x5A6F12E1, 11, len(body), len(index))
            + sha1(index).digest() + bytes(160))


def make(game, out, hz120):
    pak = game / "altar/content/paks/pakchunk0-ps5.pak"
    seed, engine = read(pak, ENGINE)
    _, profiles = read(pak, PROFILES)
    nl = "\r\n" if b"\r\n" in engine else "\n"
    enc = lambda t: t.replace("\n", nl).encode()
    assert engine.count(enc("[SystemSettings]\n")) == 1
    assert b"PhysicsSettings" not in engine and b"[/Script/Engine.Engine]" not in engine
    engine = engine.replace(enc("[SystemSettings]\n"), enc("[SystemSettings]\n" + CVARS))
    engine += enc(PHYSICS + (SMOOTH if hz120 else ""))
    for old, new in [GC] + (HZ120 if hz120 else []):
        assert len(re.findall(re.escape(old.encode()) + rb"(?![0-9.])", profiles)) == 1, old
        profiles = profiles.replace(old.encode(), new.encode())
    files = {ENGINE: engine, PROFILES: profiles}
    out.write_bytes(build(seed, files))
    for name, data in files.items():
        assert read(out, name) == (seed, data)
