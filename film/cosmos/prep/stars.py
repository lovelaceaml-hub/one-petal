"""Real stars taken from the NASA SVS Deep Star Maps 2020 (Hipparcos and Tycho stars, public domain): place, brightness, colour.
Distances come from brightness and colour with normal star types, so the field can open up in depth as the camera leaves. Writes data/stars.npy: x y z (camera frame unit vector) flux r g b parsec"""
import OpenEXR,json,numpy as np; from geo import *; from PIL import Image
f=OpenEXR.InputFile(DL+'hiptyc_16k.exr'); WW,HH=16384,8192; rng=np.random.default_rng(2)
A=np.stack([np.frombuffer(f.channel(c),np.float16).reshape(HH,WW) for c in'RGB'],-1); L=A.astype(np.float32).mean(-1); print('range',L.max(),np.percentile(L,[50,90,99]))
P=np.pad(L,2); m=(L>0)
for dy in(-1,0,1):
    for dx in(-1,0,1):
        if dy or dx: q=P[2+dy:HH+2+dy,2+dx:WW+2+dx]; m&=(L>q) if (dy,dx)>(0,0) else (L>=q)
y,x=np.nonzero(m); print('peaks',len(y)); y0=y;x0=x
s=np.zeros((len(y),3)); cx=np.zeros(len(y));cy=np.zeros(len(y)); 
for dy in range(-1,2):
    for dx in range(-1,2):
        v=A[np.clip(y+dy,0,HH-1),(x+dx)%WW].astype(np.float64); s+=v; l=v.mean(1); cx+=l*dx; cy+=l*dy
t=s.mean(1); ok=t>0; y,x,s,t,cx,cy=y[ok],x[ok],s[ok],t[ok],cx[ok],cy[ok]; X=x+cx/t+.5; Y=y+cy/t+.5; dec=np.pi/2-Y/HH*np.pi; ra=-(X/WW-.5)*2*np.pi
R=np.array(json.load(open(DATA+'sky.json'))['R_icrs_to_cam']); u=np.stack([np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)],1); d=u@R.T
bigp=np.nonzero(L[y,x]>.90)[0]; keep=np.ones(len(t),bool)      # bright stars are drawn as clipped blobs: add up the whole blob once
from scipy.spatial import cKDTree
tt=t*np.cos(dec)
for i in bigp: a=A[np.clip(np.arange(y[i]-13,y[i]+14),0,HH-1)[:,None],np.arange(x[i]-13,x[i]+14)%WW].astype(float); g=a.mean(-1); tt[i]=g[g>.004].sum()*np.cos(dec[i]); s[i]=(a*((a.mean(-1,keepdims=True)<.97)*g[...,None])).sum((0,1))+1e-4
T=cKDTree(np.c_[x,y][bigp]); 
for a,b_ in T.query_pairs(9): j=bigp[a] if tt[bigp[a]]<tt[bigp[b_]] else bigp[b_]; keep[j]=False
y,x,s,t,tt,dec,ra,d=[q[keep] for q in(y,x,s,t,tt,dec,ra,d)]
rk=np.empty(len(tt)); rk[np.argsort(-tt)]=np.arange(1,len(tt)+1); mag_t=np.interp(np.log10(rk),np.log10([1,2,4,15,48,171,513,1602,4800,14000,41000,121000,340000,900000,1500000]),[-1.5,-.6,0,1,2,3,4,5,6,7,8,9,10,11,11.7]); fl=10**(-.4*mag_t)
mag=-2.5*np.log10(fl); print('mag of brightest',np.sort(mag)[:8],'counts',[(k,int((mag<k).sum())) for k in(2,4,6,8,9,10,11,12)])
i=np.argmin(((ra-np.radians(344.4127)+np.pi)%(2*np.pi)-np.pi)**2*np.cos(dec)**2+(dec-np.radians(-29.6222))**2); print('Fomalhaut (1.16) reads',mag[i],np.degrees(ra[i])%360,np.degrees(dec[i]),'camera',d[i],'colour',s[i]/s[i].max())
c=s/s.max(1,keepdims=True); br=np.log(np.maximum(c[:,2],.05)/np.maximum(c[:,0],.05)); bv=np.clip(.62-.95*br,-.3,1.9); print('bv pct',np.percentile(bv,[1,10,50,90,99]))
ms=np.interp(bv,[-.3,-.1,0,.3,.6,.8,1.1,1.5,1.9],[-3.5,-.3,.6,2.6,4.4,5.8,7.2,9.5,12]); g=rng.random(len(bv))<np.interp(bv,[.55,.85,1.2,2],[.05,.75,.97,.99]); M=np.where(g,.8-(bv-1)*.9+rng.normal(size=len(bv))*.75,ms+rng.normal(size=len(bv))*.45); pc=np.clip(10**((mag-M+5)/5),1.4,3000)
np.save(DATA+'stars.npy',np.c_[d,fl,c/c.mean(1,keepdims=True),pc].astype(np.float32)[np.argsort(-fl)]); print('distance pct',np.percentile(pc,[1,10,50,90,99]))
