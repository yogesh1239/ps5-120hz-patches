"""Builds the test entries in CUSA03745.xml. usage: mk4.py CUSA03745.xml"""
import sys,re,zlib,xml.etree.ElementTree as ET
from fix4 import *
f=sys.argv[1]; s=open(f,encoding="utf-8",newline="").read(); nl="\r\n" if "\r\n" in s else "\n"
s=re.sub(r'[ \t]*<Metadata(?:(?!</Metadata>).)*?Name="(?:Smooth clock and physics|Clock fix above 115|Fix:|30 FPS at the last pillar|Slow down at the last pillar)(?:(?!</Metadata>).)*?</Metadata>\r?\n',"",s,flags=re.S)
lua=re.search(r"```lua\n(.*?)```",A,re.S)[1].rstrip("\n").encode().ljust(661); assert zlib.crc32(lua)==0xa7868407
LIM=F4["limit"]+[(0x437deb,"90"*6)]+[(0x437fb3+i,lua[i:i+64].hex()) for i in range(0,661,64)]
SM=[(a,n) for a,o,n in SAFE]
B=[("Clock fix above 115 (one byte)","Small fallback. Do not use together with Smooth clock and physics.",[(a,n) for a,o,n in ONE]),
("Smooth clock and physics (test)","Base of the other test fixes. Game and physics follow the exact picture time, also in slow motion. Turn Clock fix above 115 off. Copy the save first.",SM),
("Fix: low gaps, height of the boy (test)","The upward pull of the boy and Trico follows time instead of pictures, so he can crouch through low gaps.",F4["height"]),
("Fix: tower dome heals at normal speed (test)","The dome in the tower heals per second instead of per picture.",F4["dome"]),
("Fix: button hold time (test)","Held buttons and sticks are recognised after the same time as at 30 FPS.",F4["input"]),
("Fix: soldiers fly too far (test)","A soldier hit by Trico gets the same push per second as at 30 FPS.",F4["soldier"]),
("Fix: bats, flying helmet, particles (test)","Needs Smooth clock and physics.",P["bat"]+P["helmet"]+P["particle"]),
("Slow down at the last pillar and with L1 + L3 (test)","Needs Lua Main Code. Replaces the QA menu on L1 + L3 by a 30 FPS switch. Runs at 30 FPS by itself while Trico turns on the last pillar.",LIM)]
def e(n,note,p): return nl.join(['    <Metadata Title="The Last Guardian"',f'              Name="{n}"',f'              Note="{note}"','              Author="PS5-Workspace"','              PatchVer="1.0"','              AppVer="01.03"','              AppElf="eboot.bin">','        <PatchList>']+[f'            <Line Type="bytes" Address="{a+0x400000:#010x}" Value="{v.lower()}"/>' for a,v in p]+['        </PatchList>','    </Metadata>',''])
i=s.rindex("</Patch>"); s=s[:i]+"".join(e(*x) for x in B)+s[i:]; ET.fromstring(s.encode()); open(f,"w",encoding="utf-8",newline="").write(s)
