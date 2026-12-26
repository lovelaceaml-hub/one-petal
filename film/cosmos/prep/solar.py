"""Real minor planets (NASA/JPL Small-Body Database, public domain) at their true places on 11 April 2027 07:00 UTC, and planet maps as raw bytes with half size copies behind them."""
import json,numpy as np; from geo import *; from PIL import Image; Image.MAX_IMAGE_PIXELS=None
JD=2461506.79167; AU=149597870700.; R=np.array(json.load(open(DATA+'sky.json'))['R_icrs_to_cam']); ep=np.radians(23.4392911); X=np.array([[1,0,0],[0,np.cos(ep),-np.sin(ep)],[0,np.sin(ep),np.cos(ep)]])
def place(a,e,i,om,w,M):
    i,om,w=map(np.radians,(i,om,w)); E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    x=a*(np.cos(E)-e); y=a*np.sqrt(1-e*e)*np.sin(E); co,so,cw,sw,ci,si=np.cos(om),np.sin(om),np.cos(w),np.sin(w),np.cos(i),np.sin(i)
    v=np.stack([(co*cw-so*sw*ci)*x+(-co*sw-so*cw*ci)*y,(so*cw+co*sw*ci)*x+(-so*sw+co*cw*ci)*y,sw*si*x+cw*si*y],1); return (v@X.T@R.T)*AU
D=[d for d in json.load(open(DL+'ast.json'))['data'] if all(q is not None for q in d[:8])]; a,e,i,om,w,ma,epo,H=np.array([[float(q) for q in d[:8]] for d in D]).T
k=(a>0)&(e<.97); a,e,i,om,w,ma,epo,H=[q[k] for q in(a,e,i,om,w,ma,epo,H)]; n=.01720209895/a**1.5; M=(np.radians(ma)+n*(JD-epo)+np.pi)%(2*np.pi)-np.pi; P=place(a,e,i,om,w,M)
# check with the Earth: same routine, J2000 mean elements
L=np.radians(100.46457166+35999.37244981*(JD-2451545)/36525); E0=place(np.array([1.00000261]),np.array([.0167]),np.array([0.]),np.array([0.]),np.array([102.94]),np.array([(L-np.radians(102.94)+np.pi)%(2*np.pi)-np.pi])); print('Earth',E0[0],'wanted',json.load(open(DATA+'sky.json'))['earth_from_sun'])
f=10**(-.2*(H-10))                                  # size, softened so the small ones still show
rng=np.random.default_rng(1); np.save(DATA+'minor.npy',np.c_[P/AU,f].astype(np.float32)); print(len(P),'minor planets, a pct',np.percentile(a,[1,50,99,99.8]),'H',H.min(),H.max(),'beyond Neptune',(a>30).sum())
S=DL+'planets/'
def raw(n,im,w,h):
    a=np.asarray(im.convert('RGB').resize((w,h),Image.LANCZOS))
    if n=='neptune': l=a.mean(-1,keepdims=True); l=l.mean()+(l-l.mean())*.7; a=np.clip(l/l.mean()*np.array([146,186,204]),0,255).astype(np.uint8)      # Neptune is a pale blue green, close to Uranus. The deep blue of old prints was stretched (Irwin and others, 2024)
    if n=='uranus': l=a.mean(-1,keepdims=True); a=np.clip(l/l.mean()*np.array([168,206,208]),0,255).astype(np.uint8)
    with open(DATA+n+'.bin','wb') as f:
        while a.shape[1]>=64: f.write(np.ascontiguousarray(a).tobytes()); a=(a[::2,::2].astype(int)+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2]).astype(int)//4; a=a.astype(np.uint8)
for n,f in(('mercury','2k_mercury.jpg'),('venus','2k_venus_atmosphere.jpg'),('mars','2k_mars.jpg'),('jupiter','8k_jupiter.jpg'),('saturn','8k_saturn.jpg'),('uranus','2k_uranus.jpg'),('neptune','2k_neptune.jpg')): raw(n,Image.open(S+f),*((4096,2048) if n in('jupiter','saturn') else (1024,512)))
raw('moon',Image.open(DL+'moon_color_8k.tif'),2048,1024)
a=np.asarray(Image.open(S+'8k_saturn_ring_alpha.png').convert('RGBA'))[250].astype(np.float32)/255; a=a.reshape(4096,2,4).mean(1); a.astype(np.float32).tofile(DATA+'ring.bin'); print('ring',a[::512])
