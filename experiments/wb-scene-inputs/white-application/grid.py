import json,struct,numpy as np
from read_raw import read_tiff

def grids(dng):
 _,t,raw=read_tiff(dng);j=json.loads(dng.with_name(dng.stem+'_M10R_CAPTURE1B.json').read_text());r=j['photographicRawResponse2S']
 h,w=raw.shape
 assert (r['rawWidth'],r['rawHeight'],r['cfa'])==(w,h,0) and r['frameTimestampMatched']
 def coords(n,e):return 16+(2*np.arange(n)+1)*(e-32)//(2*n)
 px,py=np.meshgrid(coords(176,w),coords(128,h));cell=(((py+.5-16)/(h-32)*16).astype(int)*22+((px+.5-16)/(w-32)*22).astype(int)).ravel()
 sx=(px&~1).ravel();sy=(py&~1).ravel();counts=np.bincount(cell,minlength=352)
 assert np.array_equal(counts,r['sampleCounts']); sig=[];lsc=[];p=bytes(t[51009]);off=4
 assert list(t[50714])==r['blackByCfaPhase'] and t[50717]==[r['white']]
 for phase in range(4):
  y=sy+phase//2;x=sx+phase%2
  v=np.maximum(0,raw[y,x].astype(float)-r['blackByCfaPhase'][phase]);sig.append(v)
  ident,_,_,size=struct.unpack_from('>4I',p,off);off+=16;desc=struct.unpack_from('>10I4dI',p,off)
  nr,nc=desc[8:10]; assert ident==9 and list(desc[:8])==[phase//2,phase%2,h,w,0,1,2,2] and desc[-1]==1 and desc[10:14]==(1/(nr-1),1/(nc-1),0.,0.)
  gain=np.frombuffer(p,'>f4',nr*nc,off+76).reshape(nr,nc);off+=size
  gx=x/(w-1)*(nc-1);gy=y/(h-1)*(nr-1);ix=gx.astype(int);iy=gy.astype(int);fx=gx-ix;fy=gy-iy
  g=(1-fy)*((1-fx)*gain[iy,ix]+fx*gain[iy,np.minimum(ix+1,nc-1)])+fy*((1-fx)*gain[np.minimum(iy+1,nr-1),ix]+fx*gain[np.minimum(iy+1,nr-1),np.minimum(ix+1,nc-1)])
  lsc.append(g)
 assert off==len(p)
 sig=np.stack(sig,axis=1);lsc=np.stack(lsc,axis=1)
 def summed(v):return np.stack([np.bincount(cell,weights=c,minlength=352) for c in v.T],axis=1)
 assert np.array_equal(summed(sig).ravel(),r['blackSubtractedSumsCellMajor'])
 norm=15000/(r['white']-np.array(r['blackByCfaPhase'])); gl=lsc[:,1:3].mean(axis=1,keepdims=True)
 results={}
 for name,v in [('code16',16*sig),('headroom',norm*sig),('spatial',norm*sig*gl),('chromatic',norm*sig*lsc/gl),('gainmap',norm*sig*lsc)]:
  m=summed(v)/counts[:,None];results[name]=np.column_stack([m[:,0],m[:,1:3].mean(1),m[:,3]])
 return j,results
