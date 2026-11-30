"""Independent numpy reference for m10rDetail4A.h (same estimator, gates and arithmetic; float64)."""
import numpy as np
from scipy.ndimage import uniform_filter, convolve
NB,HIST,MIN_N=32,4096,2000
OPT=dict(noiseReduction=True,adaptiveCoring=True,lumaRadius=2,lumaK=0.8,lumaKeep=0.5,lumaGate=1.5,
         chromaRadius=6,chromaK=2.0,chromaKneeLo=1.5,chromaKneeHi=3.0,coringK=1.75)
K=np.zeros((5,5))
for (y,x),v in {(2,2):316}.items(): K[y,x]=v
for y,x in [(1,2),(3,2),(2,1),(2,3)]: K[y,x]=-46
for y,x in [(1,1),(1,3),(3,1),(3,3)]: K[y,x]=-4
for y,x in [(0,2),(4,2),(2,0),(2,4)]: K[y,x]=-20
for y,x in [(0,1),(0,3),(4,1),(4,3),(1,0),(3,0),(1,4),(3,4)]: K[y,x]=-3
for y,x in [(0,0),(0,4),(4,0),(4,4)]: K[y,x]=-3
DEC=np.array([(i/255/12.92) if i/255<=0.04045 else ((i/255+0.055)/1.055)**2.4 for i in range(256)])
def box(a,r): return uniform_filter(a,size=2*r+1,mode='nearest')
def levelbin(v,lo,hi): return np.clip(((v-lo)/(hi-lo)*NB).astype(np.int64),0,NB-1)
def sigma_hist(level,resid,lo,hi,bucket):
    b=levelbin(level,lo,hi); q=np.minimum(HIST-1,(np.abs(resid)*bucket).astype(np.int64))
    h=np.zeros((NB,HIST),np.int64); np.add.at(h,(b,q),1)
    raw=np.zeros(NB); valid=np.zeros(NB,bool); n=h.sum(1)
    for i in range(NB):
        if n[i]>=MIN_N:
            c=np.cumsum(h[i]); q0=int(np.argmax(c>(n[i]-1)//2)); raw[i]=1.4826*(q0+0.5)/bucket; valid[i]=True
    if not valid.any(): return np.zeros(NB),n
    idx=np.arange(NB); f=np.interp(idx,idx[valid],raw[valid])
    p=np.pad(f,1,mode='edge'); return 0.25*p[:-2]+0.5*p[1:-1]+0.25*p[2:],n
def lookup(s,v,lo,hi): return np.interp((v-lo)/(hi-lo)*NB-0.5,np.arange(NB),s)
def nr(rgb8,o,st):
    f=rgb8.astype(np.float64); R,G,B=f[...,0],f[...,1],f[...,2]
    Y=0.299*R+0.587*G+0.114*B; Cb=-0.168736*R-0.331264*G+0.5*B; Cr=0.5*R-0.418688*G-0.081312*B
    h,w=Y.shape; sl=(slice(2,h-2,2),slice(2,w-2,2)); sc=1/np.sqrt(8/9)
    st['sigmaY'],st['samplesY']=sigma_hist(Y[sl],(Y-box(Y,1))[sl]*sc,0,256,16)
    st['sigmaCb'],_=sigma_hist(Y[sl],(Cb-box(Cb,1))[sl]*sc,0,256,16)
    st['sigmaCr'],_=sigma_hist(Y[sl],(Cr-box(Cr,1))[sl]*sc,0,256,16)
    st['lumaNr']=st['sigmaY'].max()>=o['lumaGate']; st['chromaNr']=max(st['sigmaCb'].max(),st['sigmaCr'].max())>o['chromaKneeLo']
    if not(st['lumaNr'] or st['chromaNr']): return rgb8
    r,rc=o['lumaRadius'],o['chromaRadius']
    if st['lumaNr']:
        m1=box(Y,r); v=np.maximum(0,box(Y*Y,r)-m1*m1); s=o['lumaK']*lookup(st['sigmaY'],m1,0,256)
        a=v/(v+s*s+1e-6); b=m1-a*m1; fY=box(a,r)*Y+box(b,r); Yn=fY+o['lumaKeep']*(Y-fY)
    else: Yn=Y
    if st['chromaNr']:
        mG=box(Yn,rc); vG=np.maximum(0,box(Yn*Yn,rc)-mG*mG); s=o['chromaK']*lookup(st['sigmaY'],mG,0,256)
        out=[]
        for C,sC in ((Cb,st['sigmaCb']),(Cr,st['sigmaCr'])):
            mC=box(C,rc); a=(box(Yn*C,rc)-mG*mC)/(vG+s*s+1e-6); b=mC-a*mG; fC=box(a,rc)*Yn+box(b,rc)
            wg=np.clip((lookup(sC,Y,0,256)-o['chromaKneeLo'])/(o['chromaKneeHi']-o['chromaKneeLo']),0,1)
            out.append(C+wg*(fC-C))
        Cb,Cr=out
    rgb=np.stack([Yn+1.402*Cr,Yn-0.344136*Cb-0.714136*Cr,Yn+1.772*Cb],-1)
    return np.clip(np.floor(rgb+0.5),0,255).astype(np.uint8)
def edge(rgb8,iso,tab,o,st):
    lin=DEC[rgb8]; y14=np.floor(np.clip((1224*lin[...,0]+2404*lin[...,1]+467*lin[...,2])/4096,0,1)*16383+0.5)
    h,w=y14.shape; hp=convolve(y14,K,mode='nearest')/256.0
    core=np.full(16384,450.0)
    if o['adaptiveCoring']:
        sl=(slice(2,h-2,2),slice(2,w-2,2))
        st['sigmaHp'],_=sigma_hist(y14[sl],hp[sl],0,16384,1)
        core=np.maximum(450.0,o['coringK']*lookup(st['sigmaHp'],np.arange(16384.0),0,16384))
    c=core[y14.astype(np.int64)]; mag=np.abs(hp); shaped=np.minimum(mag,c+551.0)-c
    synth=(5400/4096) if iso<=160 else (1.0 if iso<=640 else 3700/4096); hfg=(160/256) if iso<=160 else ((128/256) if iso<=640 else 80/256)
    es=tab[np.clip(y14.astype(np.int64),0,16383)]/1023.0
    newY=np.clip(y14+np.sign(hp)*shaped*synth*es*hfg,0,16383)
    act=(mag>c)&(shaped>0)&(y14>1.0)&(np.abs(newY-y14)>=0.5)
    act[:2]=act[-2:]=False; act[:,:2]=act[:,-2:]=False
    ratio=newY/np.maximum(y14,1); out=np.clip(lin*ratio[...,None],0,1)
    enc=np.where(out<=0.0031308,12.92*out,1.055*np.power(out,1/2.4)-0.055)
    res=np.where(act[...,None],np.clip(np.floor(np.clip(enc,0,1)*255+0.5),0,255),rgb8).astype(np.uint8)
    st['affected']=int(act.sum()); return res
def run(rgb8,iso,tab,**kw):
    o=dict(OPT); o.update(kw); st={}
    x=nr(rgb8,o,st) if o['noiseReduction'] else rgb8
    return edge(x,iso,tab,o,st),st
