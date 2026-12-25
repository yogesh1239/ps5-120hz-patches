import re
from keystone import *
from capstone import *
F="/run/media/yogesh/Games/PS5-Workspace/patches/the-order-1886/CUSA00785.xml"
s=open(F,encoding="utf-8",newline="").read(); ks=Ks(KS_ARCH_X86,KS_MODE_64)
def asm(a,t):
    b=bytes(ks.asm(t,a)[0]); return b
def rip(op,dst,size,o): # op with rip-relative target
    raise
# assemble line by line so that every [rip] target can be computed
def block(a,lines):
    out=b""; lab={}
    for _ in range(3):
        p=a; out=b""
        for l in lines:
            if l.endswith(":"): lab[l[:-1]]=p; continue
            m=re.search(r"\{(\w+)\}",l)
            if m and m[1] in V:
                n=len(asm(p,l.replace(m[0],"rip+0x11111111"))); l=l.replace(m[0],"rip%+d"%(V[m[1]]-p-n)); b=asm(p,l)
                if len(b)!=n: raise SystemExit((l,n,len(b)))
            elif m: b=asm(p,l.replace(m[0],hex(lab.get(m[1],p+4))))
            else: b=asm(p,l)
            out+=b; p+=len(b)
    return out,lab
V={"idx":0x1b0fe58,"last":0x1b0fe5c,"b0":0x1b0fe78,"b1":0x1b0fe80,"b2":0x1b0fe88,"cur":0x1aa12c0,"can":0x1a6acc0,"back":0x10a5fb7}
A=0x19b9ed0
new,lab=block(A,"""mov rax, qword ptr [rbp-0x40]
mov qword ptr [{b0}], rax
mov rax, qword ptr [rbp-0x38]
mov qword ptr [{b1}], rax
movabs rax, 0x28b820000
mov qword ptr [{b2}], rax
lea rdx, [{b0}]
xor esi, esi
mov ecx, 3
ret
flip:
push rax
push rcx
push rdx
push rsi
push rdi
mov ecx, eax
lea rdi, [{idx}]
movzx edx, byte ptr [rcx+rdi]
xor edx, ecx
mov dword ptr [{last}], edx
mov esi, ecx
xor esi, 1
movzx eax, byte ptr [rsi+rdi]
xor eax, esi
add eax, edx
neg eax
add eax, 3
mov edx, eax
xor edx, ecx
mov byte ptr [rcx+rdi], dl
mov rsi, qword ptr [rbp+0x18]
movabs rdx, 0x28b820000
cmp eax, 2
je {own}
mov rdx, qword ptr [rsi+rax*8+0x60]
own:
shr rdx, 8
imul ecx, ecx, 0x30
mov dword ptr [rsi+rcx], edx
mov dword ptr [rsi+rcx-0x60], edx
pop rdi
pop rsi
pop rdx
pop rcx
pop rax
mov qword ptr [r14+0x1cfd0], rax
ret
getlast:
mov r15d, dword ptr [{last}]
ret
getcur:
mov eax, dword ptr [{cur}]
lea rdx, [{idx}]
movzx edx, byte ptr [rdx+rax]
xor edx, eax
ret""".splitlines())
assert A+len(new)<=0x19ba000; print("block",len(new),{k:hex(v) for k,v in lab.items()})
def line(addr,old,newb,cnt):
    global s
    pat=re.compile(r'(Address="0x0*%x" Value=")%s(")'%(addr,old),re.I); assert len(pat.findall(s))==cnt,(hex(addr),len(pat.findall(s))); s=pat.sub(lambda m:m[1]+newb+m[2],s)
def call(a,t): return (t-a-5).to_bytes(4,"little",signed=True).hex()
old=re.search(r'Address="0x19b9ed0" Value="([^"]*)"',s)[1]; line(0x19b9ed0,old,new.hex(),1)
for a,o,tail,n in ((0x10780d9,0,"",0),): pass
for a,old_t,name in ((0xc780d9,0x19b9f07,"flip"),(0xc7820d,0x19b9f6e,"getlast"),(0xc7b555,0x19b9f77,"getcur")):
    o=re.search(r'Address="0x%x" Value="([^"]*)"'%a,s)[1]; assert o.startswith("e8"+call(a,old_t)),(hex(a),o); line(a,o,"e8"+call(a,lab[name])+o[10:],1)
big=re.search(r'Address="0x19ba000" Value="([^"]*)"',s)[1]; b=bytearray.fromhex(big)
def rep(at,o,n):
    o=bytes.fromhex(o); assert bytes(b[at:at+len(o)])==o and len(n)<=len(o),(hex(at),b[at:at+12].hex()); b[at:at+len(o)]=n+b"\x90"*(len(o)-len(n))
rep(0x1f1,"48a1c0aca60100000000",block(0x19ba1f1,["mov rax, qword ptr [{can}]"])[0])
rep(0x1969,"48c7c1b75f0a01",block(0x19bb969,["lea rcx, [{back}]"])[0])
line(0x19ba000,big,b.hex(),2)
open(F,"w",encoding="utf-8",newline="").write(s)
md=Cs(CS_ARCH_X86,CS_MODE_64)
for a,x in ((A,new),(0x19ba1f1,bytes(b[0x1f1:0x1fc])),(0x19bb969,bytes(b[0x1969:0x1972]))):
    for i in md.disasm(x,a):
        m=re.search(r'\[rip ([+-]) (0x[0-9a-f]+)\]',i.op_str); print(hex(i.address),i.mnemonic,i.op_str,('-> '+hex(i.address+i.size+int(m[2],16)*(1 if m[1]=='+' else -1))) if m else '')
