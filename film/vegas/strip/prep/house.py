# small houses: footprint -> up to four rectangles in the building's own direction, with eave height and pitch from the lidar
import numpy as np,numba as nb,pickle,shapely,sys,time,cv2; from common import *; from outline import dominant
from concurrent.futures import ProcessPoolExecutor
@nb.njit
def bigrect(M):
    H,W=M.shape; h=np.zeros(W,np.int64); best=(0,0,0,0,0)
    for j in range(H):
        for i in range(W): h[i]=h[i]+1 if M[j,i] else 0
        for i in range(W):
            if h[i]==0: continue
            mn=h[i]
            for k in range(i,-1,-1):
                if h[k]<mn: mn=h[k]
                if mn==0: break
                a=mn*(i-k+1)
                if a>best[0]: best=(a,k,j-mn+1,i+1,j+1)
    return best
def job(a):
    lo,hi=a; h=np.load(S+'lid1m_h.npy',mmap_mode='r'); G=np.load(S+'ground2.npy',mmap_mode='r'); g=GEO[lo:hi]; out=[]
    for n,(p,hh) in enumerate(zip(g,HH[lo:hi])):
        if p.geom_type!='Polygon': p=max(p.geoms,key=lambda q:q.area)
        R=np.asarray(p.exterior.coords)[:-1]; c=R.mean(0); th,_=dominant(R); C,Sn=np.cos(th),np.sin(th); Q=(R-c)@np.array([[C,-Sn],[Sn,C]]); q0=Q.min(0); sz=Q.max(0)-q0; st=.5; W,H=int(np.ceil(sz[0]/st)),int(np.ceil(sz[1]/st))
        if W<5 or H<5 or W>160 or H>160: continue
        M=np.zeros((H,W),'u1'); cv2.fillPoly(M,[np.round((Q-q0)/st*16-8).astype(np.int32)],1,shift=4); tot=M.sum(); rc=[]; left=M.copy()
        for _ in range(4):
            a_,x0,y0,x1,y1=bigrect(M*(left>0) if not rc else M*((left>0)|(cv2.dilate(left,np.ones((9,9),'u1'))>0)))
            nw=left[y0:y1,x0:x1].sum()
            if a_<48 or nw<max(28,.05*tot) or min(x1-x0,y1-y0)<5: break
            rc.append((x0,y0,x1,y1)); left[y0:y1,x0:x1]=0
            if left.sum()<.07*tot: break
        i,j=c[0]+3500,3500-c[1]; inside=3<i<12690 and 3<j<10490; gz=float(G[int(np.clip(j/2,0,5249)),int(np.clip(i/2,0,6349))])
        for x0,y0,x1,y1 in rc:
            cx=(q0+np.array([x0+x1,y0+y1])*st/2); w,l=(x1-x0)*st,(y1-y0)*st; X=c+np.array([cx[0]*C-cx[1]*Sn,cx[0]*Sn+cx[1]*C]); e=float(hh) if hh else 4.; pitch=.33
            if inside:
                u,v=np.meshgrid(np.linspace(-.5,.5,9)*w*.98,np.linspace(-.5,.5,9)*l*.98); ii=(X[0]+u*C-v*Sn+3500).astype(int).clip(0,12699); jj=(3500-X[1]-u*Sn-v*C).astype(int).clip(0,10499); z=h[jj,ii].astype('f4'); d=np.minimum(w/2-np.abs(u),l/2-np.abs(v)); ok=~np.isnan(z)&(z>1.8)&(z<14)
                if ok.sum()<8: continue
                zz=z[ok]; md=np.median(zz); ok2=np.abs(zz-md)<2.6; dd=d[ok][ok2]; zz=zz[ok2]
                if len(dd)<6: continue
                if np.ptp(dd)>1.: A=np.c_[dd,np.ones(len(dd))]; s,b=np.linalg.lstsq(A,zz,rcond=None)[0]
                else: s,b=0.,md
                pitch=float(np.clip(s,0,.6)); pitch=0. if pitch<.1 else np.clip(pitch,.25,.45); e=float(np.median(zz-pitch*dd)); e=min(max(e,2.3),11.)
            else: e=max(e-1.2,2.5) 
            out.append((X[0],X[1],gz,th,w,l,e,pitch,lo+n))
    return np.array(out,'f8').reshape(-1,9)
B=pickle.load(open(S+'bld.pkl','rb')); A=shapely.area(B['g']); cen=shapely.centroid(B['g']); X,Y=shapely.get_x(cen),shapely.get_y(cen); hs=np.array([num(a) for a in B['height']])
SEL=np.nonzero((A>28)&(A<=650)&((hs<9.5))&(X>-9000)&(X<9200)&(Y>-7000)&(Y<8000))[0]; GEO=B['g'][SEL]; HH=hs[SEL]
if __name__=='__main__':
    t=time.time(); print(len(SEL)); n=1500
    with ProcessPoolExecutor(4) as ex: r=np.concatenate(list(ex.map(job,[(i,min(i+n,len(SEL))) for i in range(0,len(SEL),n)])))
    r[:,8]=SEL[r[:,8].astype(int)]; np.save(S+'houses.npy',r); print(len(r),'boxes',np.percentile(r[:,6],[5,50,95]),(r[:,7]==0).mean(),time.time()-t)
