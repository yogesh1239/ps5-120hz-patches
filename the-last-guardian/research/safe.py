from smooth import *
SAFE=[(a,o,n.replace("C5F2580DD5D25600","C5F2580DA5CB5600").replace("BB02000000","BB04000000")) for a,o,n in SMOOTH]
assert sum(x!=y for x,y in zip(SAFE,SMOOTH))==1
t=bytearray(open("text.bin","rb").read())
for a,o,n in SAFE: t[a:a+len(n)//2]=bytes.fromhex(n)
open("text3.bin","wb").write(t); import img
img.rd=lambda a,n,_=rd:bytes(t[a:a+n]) if a+n<=len(t) else _(a,n)
if __name__=="__main__": img.dis(0xf84c4f,0x34)
