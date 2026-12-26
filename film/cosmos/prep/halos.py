"""Finds the places in the two gravity runs where matter has fallen together: peaks of the particle count on a 512 cube grid. Writes data/halosA.f32 and data/halosB.f32: x y z (box units) and particles in the peak, heaviest first"""
import numpy as np,numba as nb,os,time; from geo import *; nb.set_num_threads(int(os.environ.get('NT','2'))); G=512
@nb.njit
def drop(D,P,K,n0,N,SC):
    for i in range(P.shape[0]):
        j=n0+i; x=((j//(N*N))+.5)/N+P[i,0]*SC/32767; y=((j//N%N)+.5)/N+P[i,1]*SC/32767; z=((j%N)+.5)/N+P[i,2]*SC/32767; D[int((x%1.)*K)%K,int((y%1.)*K)%K,int((z%1.)*K)%K]+=1
@nb.njit(parallel=True)
def box(D):
    K=D.shape[0]; B=np.zeros((K,K,K),np.uint16)
    for i in nb.prange(K):
        for a in(-1,0,1):
            s=D[(i+a)%K]
            for j in range(K):
                for b in(-1,0,1):
                    r=s[(j+b)%K]
                    for k in range(K): B[i,j,k]+=r[k-1]+r[k]+r[(k+1)%K]
    return B
@nb.njit(parallel=True)
def peaks(D,B,lo):
    K=D.shape[0]; O=np.zeros((K,20000,4),np.float32); n=np.zeros(K,np.int64)
    for i in nb.prange(K):
        for j in range(K):
            for k in range(K):
                v=B[i,j,k]
                if v<lo: continue
                top=True; X=Y=Z=S=0.
                for a in(-1,0,1):
                    for b in(-1,0,1):
                        for c in(-1,0,1):
                            w=B[(i+a)%K,(j+b)%K,(k+c)%K]
                            if w>v or (w==v and (a,b,c)>(0,0,0)): top=False
                            d=float(D[(i+a)%K,(j+b)%K,(k+c)%K]); X+=d*a; Y+=d*b; Z+=d*c; S+=d
                if top and n[i]<20000: o=O[i,n[i]]; o[0]=(i+.5+X/S)/K; o[1]=(j+.5+Y/S)/K; o[2]=(k+.5+Z/S)/K; o[3]=v; n[i]+=1
    return O,n
import sys
for name,lo in(('A',70),('B',34)):
    if sys.argv[1:] and name not in sys.argv[1:]: continue
    t0=time.time(); f=DATA+f'web{name}.bin'; hd=np.fromfile(f,np.float64,4); N=int(hd[0]); m=np.memmap(f,np.int16,'r',32,(N**3,4)); D=np.zeros((G,G,G),np.uint16)
    for r in range(0,N,16): drop(D,np.asarray(m[r*N*N:(r+16)*N*N,:3]),G,r*N*N,N,hd[2])
    B=box(D); O,n=peaks(D,B,lo); H=np.concatenate([O[i,:n[i]] for i in range(G)]); H=H[np.argsort(-H[:,3])]; H.tofile(DATA+f'halos{name}.f32'); print(name,'halos',len(H),'particles pct',np.percentile(H[:,3],[1,50,90,99,100]),'box million parsecs',hd[1]/.7,'%.0f s'%(time.time()-t0),flush=True)
