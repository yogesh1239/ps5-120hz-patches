"""Exercise only the built local routines against a synthetic game layout on x86-64."""
import tempfile,subprocess,struct,hashlib
from build_v6 import *
xml=(here/'CUSA03694.xml').read_bytes()
orig=(here.parent/'CUSA03694.xml').read_bytes().rstrip().removesuffix(b'</Patch>')
assert xml.startswith(orig)
mods=ET.fromstring(xml).findall('Metadata')
assert len(mods)==24 and mods[-1].get('Name')==name and mods[-1].get('NeoRequires')=='120hz'
data=writes(mods[-1])
def get(a,n):return bytes(data[i] for i in range(a,a+n))
def branch(a):return a+5+int.from_bytes(get(a+1,4),'little',signed=True)
for l in (here/'sites.txt').read_text().splitlines():
    if l.startswith('#'):continue
    a,n,t=(int(f,16) for f in l.split())
    assert data[a]==0xe9 and branch(a)==t and get(a+5,n-5)==b'\x90'*(n-5)
assert branch(0x14eeaa1)==FACE and data[0x14eeaa1]==0xe8
assert get(0x8be47e,5).hex()=='0f1f440000'
assert get(0x50bdc1,5).hex()=='c4e1fa2a05'
assert 0x50bdca+int.from_bytes(get(0x50bdc6,4),'little')==0x1f585c8
for i in [0,1,2,3,*range(8,12),*range(13,23)]:
    assert data.keys().isdisjoint(writes(mods[i]))
assert writes(mods[12]).items()<=data.items()
for i in range(4,8):assert not data.keys().isdisjoint(writes(mods[i]))
with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    def extract(a,file):
        end=a
        while end in data:end+=1
        (d/file).write_bytes(get(a,end-a))
    extract(STUB,'stubs')
    extract(FACE,'faces')
    # Only expose individual entry points. Return sites lead back to the C test.
    (d/'test.s').write_text(f"""
.section .mock,"ax",@progbits
.global eye,rotate,budget,face
.org 0x7a24d0-0x7a0000
jmp sample
.org 0x861023-0x7a0000
budget: jmp body+{branch(0x861023)-STUB}
.org 0x861028-0x7a0000
mov %esi,%eax
ret
.org 0x8fe722-0x7a0000
rotate: jmp body+{branch(0x8fe722)-STUB}
.org 0x8fe732-0x7a0000
vmovaps %xmm13,%xmm0
ret
.org 0x156a66e-0x7a0000
eye: jmp body+{branch(0x156a66e)-STUB}
.org 0x156a674-0x7a0000
ret
.org 0x17f8440-0x7a0000
jmp powf@PLT
.org {STUB}-0x7a0000
body: .incbin "stubs"
.org {FACE}-0x7a0000
face: .incbin "faces"
.section .clock,"aw",@progbits
.global frame
frame: .float 1.0
""")
    subprocess.run(['cc','-O2','-no-pie',here/'native_test.c','test.s','-lm','-Wl,-z,noexecstack,--section-start=.mock=0x7a0000,--section-start=.clock=0x1f7c600','-o','check'],check=True,cwd=d)
    subprocess.run(['./check'],cwd=d,check=True)
print('PASS: branch targets, unchanged fallback, resolution and optional switches')
