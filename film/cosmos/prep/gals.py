"""Galaxies for the smaller gravity run: where matter has gathered, more of them, with the measured spread of brightness (Schechter, slope -1.2) and about the measured number per volume. Old round ones in the densest places, and in every heavy cluster one or two giant yellow ellipticals at its middle. Also picks the spot for our own Milky Way: a modest strand, not a cluster.
Writes data/gals.f32: x y z (box units), brightness, half size in thousand parsecs, reserved number, turn, squeeze"""
import numpy as np; from geo import *
rng=np.random.default_rng(12); hd=np.fromfile(DATA+'webA.bin',np.float64,4); N=int(hd[0]); L=hd[1]/.7; SC=hd[2]; m=np.memmap(DATA+'webA.bin',np.uint8,'r',32,(N**3,8)); I=[]; WANT=.075*(L**3)   # brighter than one hundredth of a Milky Way
W=lambda b:np.clip(b[:,6].astype(np.float32)-84,0,95)**1.55
tot=sum(float(W(np.asarray(m[r*N*N:(r+16)*N*N])).sum()) for r in range(0,N,16))
for r in range(0,N,16): b=np.asarray(m[r*N*N:(r+16)*N*N]); I.append(np.nonzero(rng.random(len(b))<np.minimum(1,W(b)*WANT/tot))[0]+r*N*N)
I=np.concatenate(I); b=np.asarray(m[I]); q=np.stack([I//(N*N),I//N%N,I%N],1); X=(q+.5)/N+b[:,:6].copy().view(np.int16)*SC/32767; fine,wide=b[:,6].astype(float),b[:,7].astype(float); n=len(I); print(n,'galaxies in',L**3,'cubic million parsecs')
g=np.linspace(np.log(.01),np.log(9),4000); pdf=np.exp(g*(-.2)-np.exp(g)); cd=np.cumsum(pdf); lum=np.exp(np.interp(rng.random(n)*cd[-1],cd,g))
dens=np.clip((wide-112)/50,0,1); t=rng.random(n); early=.16+.66*dens; kind=np.where(t<early*.45,'G',np.where(t<early*.9,'L',np.where(t<early,'E',np.where((lum<.06)|(rng.random(n)>.95),'I',np.where(rng.random(n)<.12,'E','S')))))
half=np.where(np.isin(kind,['G','L']),9.5*lum**.52,14.5*lum**.36)*np.exp(rng.normal(size=n)*.24)
H=np.fromfile(DATA+'halosA.f32',np.float32).reshape(-1,4); c=H[H[:,3]>9000]; c2=c[rng.random(len(c))<.4].copy(); c2[:,:3]+=rng.normal(size=(len(c2),3))*.10/L; c=np.r_[c,c2]; print('clusters with a giant in the middle',len(c))
# every heavy cluster is a crowd: a few hundred separate galaxies round the giant, closer together towards the middle, old yellow ones inside, blue ones at the rim
cl=H[H[:,3]>1800]; M=[]
for x,y,z,w in cl:
    k=int(np.clip(230*(w/9000)**.80,45,900)); R=1.25*(w/9000)**.33; rr=R*.13*np.sqrt(1/(1-rng.random(k)*.985)**(1/1.05)-1); v=rng.normal(size=(k,3)); v/=np.linalg.norm(v,axis=1,keepdims=True); v*=np.array([1.,rng.uniform(.6,1),rng.uniform(.6,1)]); M.append(np.c_[np.array([x,y,z])+v*np.minimum(rr,R*1.6)[:,None]/L,rr/R])
M=np.concatenate(M); mk=len(M); ml=np.exp(np.interp(rng.random(mk)*cd[-1],cd,g)); ml=np.maximum(ml,.02); near=np.clip(1-M[:,3]/.9,0,1); q=rng.random(mk); k2=np.where(q<.35+.55*near,np.where(rng.random(mk)<.5,'G','L'),np.where(rng.random(mk)<.7,'S','E')); h2=np.where(np.isin(k2,['G','L']),10.5*ml**.50,14.5*ml**.36)*np.exp(rng.normal(size=mk)*.30); print('galaxies in the crowds of',len(cl),'clusters:',mk)
X=np.r_[X,M[:,:3]]; lum=np.r_[lum,ml]; kind=np.r_[kind,k2]; half=np.r_[half,h2]
X=np.r_[X,c[:,:3]]; lum=np.r_[lum,np.clip(3*(c[:,3]/9000)**.45,3,9)*np.where(np.arange(len(c))>=len(c)-len(c2),.5,1)]; kind=np.r_[kind,np.full(len(c),'G')]; half=np.r_[half,np.clip(27*(c[:,3]/9000)**.33,25,60)*np.where(np.arange(len(c))>=len(c)-len(c2),.65,1)]; n=len(lum)
# Preserve the established random sequence for inclinations and rotations.
# Index 5 stays in the record for compatibility. The lens chooses a Blender
# model by object number and size without reading any old image index.
spr=rng.random(n)
sq=np.where(kind=='S',np.clip(rng.random(n)**.75,.2,1),np.where(np.isin(kind,['G','L']),rng.uniform(.6,1,n),1)); br=np.clip(.62*lum**.27*np.exp(rng.normal(size=n)*.22),.16,1.5)
o=np.argsort(-lum); np.c_[X,br,half,spr,rng.uniform(0,6.283,n),sq].astype(np.float32)[o].tofile(DATA+'gals.f32')
print('kinds',{k:int((kind==k).sum()) for k in 'SELIG'},'half sizes',np.percentile(half,[1,50,99,99.9]))
if __import__('sys').argv[1:]!=['place']: raise SystemExit
# our own place: a group sized strand with a big cluster 14 to 22 million parsecs away, as Virgo is
from scipy.spatial import cKDTree
T=cKDTree((X%1)*(1-1e-9),boxsize=1); big=(X[(wide>150)]%1); big=big[rng.permutation(len(big))[:200000]]; c=np.nonzero((wide>84)&(wide<100)&(fine>95))[0]; c=c[rng.permutation(len(c))[:4000]]; n5=np.array([len(z) for z in T.query_ball_point((X[c]%1)*(1-1e-9),5/L)]); n12=np.array([len(z) for z in T.query_ball_point((X[c]%1)*(1-1e-9),20/L)]); B=cKDTree(big*(1-1e-9),boxsize=1) if len(big) else None; d=B.query((X[c]%1)*(1-1e-9))[0]*L if B else np.zeros(len(c)); sc=-abs(d-17)+n12/np.median(n12)*4-abs(np.log(n5/np.median(n5)))*3; k=np.argsort(-sc)[:6]
for j in k: print('place',np.round(X[c[j]]%1,4),'cluster at %.1f Mpc, near %d, around %d'%(d[j],n5[j],n12[j]))
