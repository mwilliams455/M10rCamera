"""Minimal DNG reader: raw CFA, black/white, matrices, GainMap opcodes (DNG 1.3 spec)."""
import struct, numpy as np, tifffile
from fractions import Fraction

def _r(vals):
    out=[]
    for i in range(0,len(vals),2):
        out.append(vals[i]/vals[i+1] if vals[i+1] else 0.0)
    return np.array(out)

def parse_gainmaps(blob):
    n=struct.unpack('>I',blob[:4])[0]; off=4; maps=[]
    for _ in range(n):
        opid,ver,flags,size=struct.unpack('>IIII',blob[off:off+16]); off+=16
        body=blob[off:off+size]; off+=size
        if opid!=9: maps.append(('op',opid)); continue
        top,left,bottom,right,plane,planes,rowpitch,colpitch,mpv,mph=struct.unpack('>10I',body[:40])
        spv,sph,ov,oh=struct.unpack('>4d',body[40:72])
        mplanes=struct.unpack('>I',body[72:76])[0]
        g=np.frombuffer(body[76:],dtype='>f4').reshape(mpv,mph,mplanes).astype(np.float64)
        maps.append(dict(top=top,left=left,bottom=bottom,right=right,plane=plane,planes=planes,
                         rowpitch=rowpitch,colpitch=colpitch,spv=spv,sph=sph,ov=ov,oh=oh,gain=g))
    return maps

def read(path):
    t=tifffile.TiffFile(path); p=t.pages[0]; tg={x.code:x.value for x in p.tags.values()}
    raw=p.asarray().astype(np.float64)
    d=dict(raw=raw,tags=tg)
    d['black']=np.array(tg[50714],float); d['white']=float(tg[50717][0] if isinstance(tg[50717],tuple) else tg[50717])
    d['cfa']=bytes(tg[33422])
    m=lambda c:_r(tg[c]).reshape(3,3) if c in tg else None
    d['CM1'],d['CM2'],d['CC1'],d['CC2'],d['FM1'],d['FM2']=m(50721),m(50722),m(50723),m(50724),m(50964),m(50965)
    d['ill1'],d['ill2']=tg.get(50778),tg.get(50779)
    d['neutral']=_r(tg[50728])
    d['noise']=tg.get(51041)
    d['gainmaps']=parse_gainmaps(tg[51009]) if 51009 in tg else []
    d['orientation']=tg.get(274,1)
    return d

def apply_gainmaps(raw,maps):
    H,W=raw.shape; out=raw.copy()
    for g in maps:
        if not isinstance(g,dict): continue
        ys=np.arange(g['top'],g['bottom'],g['rowpitch']); xs=np.arange(g['left'],g['right'],g['colpitch'])
        # map coords relative to image (0..1)
        v=(ys/H - g['ov'])/g['spv']; u=(xs/W - g['oh'])/g['sph']
        G=g['gain'][:,:,0]; mv,mh=G.shape
        v=np.clip(v,0,mv-1); u=np.clip(u,0,mh-1)
        v0=np.floor(v).astype(int); u0=np.floor(u).astype(int)
        v1=np.minimum(v0+1,mv-1); u1=np.minimum(u0+1,mh-1); fv=(v-v0)[:,None]; fu=(u-u0)[None,:]
        gg=(G[v0][:,u0]*(1-fv)*(1-fu)+G[v1][:,u0]*fv*(1-fu)+G[v0][:,u1]*(1-fv)*fu+G[v1][:,u1]*fv*fu)
        out[np.ix_(ys,xs)]*=gg
    return out
