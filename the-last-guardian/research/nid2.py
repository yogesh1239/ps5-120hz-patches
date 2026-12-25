import struct,hashlib,base64
from img import *
dyn=next(p for p in PH if p[0]==2); dl=next(p for p in PH if p[0]==0x61000000)[2]; T={}
for o in range(dyn[2],dyn[2]+dyn[5],16):
    t,v=struct.unpack_from("<QQ",b,o); T.setdefault(t,v)
st,sy,jr,js=T[0x61000035],T[0x61000039],T[0x61000029],T[0x6100002d]; got={}
for o in range(dl+jr,dl+jr+js,24):
    a,info,_=struct.unpack_from("<QQq",b,o); nm=struct.unpack_from("<I",b,dl+sy+24*(info>>32))[0]; got[a]=b[dl+st+nm:b.index(b"\0",dl+st+nm)].decode().split("#")[0]
def nid(s): return base64.b64encode(hashlib.sha1(s.encode()+bytes.fromhex("518D64A635DED8C1E6B039B1C3E55230")).digest()[:8][::-1]).decode()[:11].replace("/","-")
N={nid(x):x for x in "sceVideoOutOpen sceVideoOutSubmitFlip sceVideoOutSetFlipRate sceVideoOutGetFlipStatus sceVideoOutIsFlipPending sceVideoOutWaitVblank sceVideoOutGetVblankStatus sceVideoOutAddFlipEvent sceVideoOutAddVblankEvent sceKernelUsleep usleep nanosleep sceKernelNanosleep sceKernelWaitEqueue sceGnmSubmitDone sceGnmSubmitAndFlipCommandBuffers sceGnmInsertWaitFlipDone sceKernelGetProcessTime sceKernelGetProcessTimeCounter sceKernelGetProcessTimeCounterFrequency sceKernelReadTsc sceKernelGetTscFrequency sceKernelClockGettime clock_gettime gettimeofday sceKernelGettimeofday clock sceRtcGetCurrentTick sceKernelIsNeoMode".split()}
import numpy as np

CALL=np.nonzero(np.frombuffer(rd(TX[0],TX[2]),dtype=np.uint8)[:-4]==0xe8)[0]; TG=D[CALL+1]+CALL+5
def callers(a): return [int(x) for x in CALL[TG==a]]
if __name__=="__main__":
    t=rd(0,TX[2]); 
    for m in re.finditer(rb"\xff\x25(....)",t,re.S):
        g=m.start()+6+struct.unpack("<i",m[1])[0]
        if got.get(g) in N: print(hex(m.start()),N[got[g]],[hex(x) for x in callers(m.start())][:40])
