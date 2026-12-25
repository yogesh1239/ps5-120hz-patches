"""The two test entries for The Last Guardian 1.03 (program offsets). Checks the original bytes."""
from img import *
ONE=[(0xd16656,"BA","8E")]
SMOOTH=[(0xd1664a,"C5FA","EB1C"),
(0xf84c4f,"C5FA5905D5D25600C5FA5805D1D25600C4E3790AC009C57A2CF8C5F857C0C4C17A2AC7C5FA5905BAD25600E839A85300C5FA2CD8","C5FA590DD5D25600C5F2580DD5D25600C57A2CF9BB020000004139DF440F4CFBC4C1722ACFC5FA5ED9418D5F01D1EB9090909090"),
(0xf84ca0,"C5FA590D90D25600","C5FA59CB90909090"),(0xf84cbb,"85","9D"),(0xf84d7b,"ADD1","9DCA"),(0xf84d83,"68","78"),
(0xf84da5,"C5FA590D8BD15600","C5FA598D68FFFFFF"),(0xf84e7e,"AAD0","9AC9"),(0xf84e86,"68","78")]
for P in (ONE,SMOOTH):
    for a,o,n in P: assert len(o)==len(n) and rd(a,len(o)//2)==bytes.fromhex(o),hex(a)
if __name__=="__main__":
    t=bytearray(open("text.bin","rb").read())
    for a,o,n in SMOOTH: t[a:a+len(n)//2]=bytes.fromhex(n)
    open("text2.bin","wb").write(t); import img
    img.rd=lambda a,n,_=rd:bytes(t[a:a+n]) if a+n<=len(t) else _(a,n)
    for a,n in ((0xf84c46,0x7a),(0xf84d77,0x16),(0xf84d9c,0x1c),(0xf84e7a,0x18),(0xd16642,0x30)): print(f"--- {a:x}"); img.dis(a,n)
    # nobody may jump into the middle of the replaced 52 bytes
    import numpy as np
    inside=[int(x) for x in np.nonzero((D+PP>0xf84c4f)&(D+PP<0xf84c83))[0]]; print("possible far jumps into the block:",[hex(x-1) for x in inside if T[x-1] in (0xe8,0xe9) or (T[x-2]==0x0f and 0x80<=T[x-1]<=0x8f)])
