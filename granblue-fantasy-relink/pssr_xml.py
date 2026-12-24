"""Make and test PPSA06955.xml: lower PSSR base size.  python -B pssr_xml.py <eboot.bin>... (original and/or patched)"""
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_64
from unicorn.x86_const import *

CODE = 0x22050
AT = 0x69C214           # last byte of "cmp dil,2"
END = 0x69C25A          # sizes are in edx/edi (drawn) and esi/ecx (final)
SKIP = 0xE              # the search pattern starts this many bytes earlier
SIZES = [(1920, 1080), (1600, 900)]


def value(old, w, h):
    new = bytearray(old)
    new[0] = 1                                          # mode 2 (PSSR) uses the fallback sizes
    for at, op, was, size in ((0x69C246, 0xB9, 1080, 2160), (0x69C24B, 0xBA, 1920, w),
                              (0x69C250, 0xBE, 1920, 3840), (0x69C255, 0xBF, 1080, h)):
        assert old[at-AT:at-AT+5] == struct.pack("<BI", op, was)
        new[at-AT+1:at-AT+5] = struct.pack("<I", size)
    return bytes(new)


def sizes(code, tables, mode):
    u = Uc(UC_ARCH_X86, UC_MODE_64)
    u.mem_map(0x69C000, 0x1000)
    u.mem_write(0x69C000, code[0x69C000:0x69D000])
    u.mem_map(0x6144000, 0x1000)
    u.mem_write(0x6144000, tables)
    u.reg_write(UC_X86_REG_EDI, mode)
    u.emu_start(0x69C211, END)
    r = [u.reg_read(x) for x in (UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ECX)]
    return tuple(r[:2]), tuple(r[2:])


blocks = None
for name in sys.argv[1:]:
    d = Path(name).read_bytes()
    code = d[CODE:CODE+0x42BB36C]
    tables = d[0x42EC8C0+0x6144000-0x42BC000:][:0x1000]
    mask = code[AT-SKIP:AT-SKIP+24]
    assert code.count(mask) == 1 and d.count(mask) == 1, "pattern is not unique"
    old = code[AT:END]
    uhd, fhd = (3840, 2160), (1920, 1080)
    assert [sizes(code, tables, m) for m in (0, 1, 2)] == [(uhd, uhd), (fhd, fhd), ((2560, 1440), uhd)]
    made = []
    for w, h in SIZES:
        new = value(old, w, h)
        patched = code[:AT] + new + code[END:]
        assert [sizes(patched, tables, m) for m in (0, 1, 2)] == [(uhd, uhd), (fhd, fhd), ((w, h), uhd)]
        assert mask not in patched      # a second patch cannot apply on top
        made.append(f'''  <Metadata Title="Granblue Fantasy: Relink"
            Name="PSSR mode: draw at {w} x {h}"
            Note="Experimental. Changes only the PSSR mode. Enable one size only, then restart the game."
            Author="PS5-Workspace"
            PatchVer="0.1"
            AppVer="02.000.006"
            AppElf="eboot.bin"
            isEnabled="false">
    <PatchList>
      <Line Type="mask" Address="{mask.hex(" ")}" Offset="{SKIP:#x}" Value="{new.hex()}"/>
    </PatchList>
  </Metadata>
''')
    assert blocks in (None, made)
    blocks = made
    print("OK", name)
Path("PPSA06955.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<Patch>\n  <TitleID>\n    <ID>PPSA06955</ID>\n  </TitleID>\n'
                                 + "".join(blocks) + "</Patch>\n")
