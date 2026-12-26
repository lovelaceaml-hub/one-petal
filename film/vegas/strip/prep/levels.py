# roof levels from the lidar grid: each flat level becomes a region, sloped or curved roofs become small height fields
import numpy as np,numba as nb,cv2,sys,time,pickle,shapely; from common import *; from raster import fill
from scipy.ndimage import grey_dilation
@nb.njit
def cc(h,mask,tol):
    H,W=h.shape; p=np.arange(H*W)
    def find(p,a):
        while p[a]!=a: p[a]=p[p[a]]; a=p[a]
        return a
    for j in range(H):
        for i in range(W):
            if not mask[j,i]: continue
            for dj,di in ((0,1),(1,0)):
                y,x=j+dj,i+di
                if y<H and x<W and mask[y,x] and abs(h[y,x]-h[j,i])<tol:
                    a=find(p,j*W+i); b=find(p,y*W+x)
                    if a!=b: p[max(a,b)]=min(a,b)
    L=np.zeros((H,W),np.int32); n=0; m={-1:0}
    for k in range(H*W):
        j,i=k//W,k%W
        if mask[j,i]:
            r=find(p,k)
            if r not in m: n+=1; m[r]=n
            L[j,i]=m[r]
    return L,n
def raster(polys,vals,x0,y1,m,H,W,dt=np.int32):
    im=np.zeros((H,W),dt)
    for g,v in zip(polys,vals):
        for p in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
            q=[np.round((np.asarray(r.coords)-[x0,y1])*[1/m,-1/m]*16-8).astype(np.int32) for r in [p.exterior,*p.interiors]]; cv2.fillPoly(im,q,v,shift=4)
    return im
def prepare(name):
    d=np.load(S+name+'.npz'); x0,y0,x1,y1,m=d['box']; h=np.load(S+name+'_h.npy').astype('f4'); v=np.load(S+name+'_v.npy'); H,W=h.shape
    B=pickle.load(open(S+'bld.pkl','rb')); g=B['g']; box=shapely.box(x0,y0,x1,y1); k=shapely.intersects(g,box)&(shapely.area(g)>12); ids=np.nonzero(k)[0]; hs=np.array([num(a) for a in B['height']]); o=np.argsort(-shapely.area(g[ids])); ids=ids[o]
    fp=raster(g[ids],[int(i)+1 for i in ids],x0,y1,m,H,W)
    n=np.load(S+'naip06.npy',mmap_mode='r'); I=int(round((x0+3500)/.6)); J=int(round((3500-y1)/.6)); q=n[:,J:J+int(round((y1-y0)/.6)),I:I+int(round((x1-x0)/.6))]
    r=np.asarray(q[0]).astype('f4'); nir=np.asarray(q[3]).astype('f4'); nd=cv2.resize((nir-r)/(nir+r+8),(W,H),interpolation=cv2.INTER_LINEAR); mis=np.isnan(h)
    # a tower whose roof points are missing: lift the hole to the rim
    for i in ids[hs[ids]>28]:
        a=raster([g[i]],[1],x0,y1,m,H,W,np.uint8) if False else None
        b=g[i].bounds; i0,i1=max(int((b[0]-x0)/m)-2,0),min(int((b[2]-x0)/m)+3,W); j0,j1=max(int((y1-b[3])/m)-2,0),min(int((y1-b[1])/m)+3,H)
        if i1-i0<4 or j1-j0<4: continue
        a=raster([g[i]],[1],x0+i0*m,y1-j0*m,m,j1-j0,i1-i0,np.uint8)>0; c=h[j0:j1,i0:i1]; z=c[a&~np.isnan(c)]; 
        if len(z)<20: continue
        t=float(np.percentile(z,97)); 
        if t<25: continue
        up=a&(c>t*.72); cl=cv2.morphologyEx(up.astype('u1'),cv2.MORPH_CLOSE,np.ones((5,5),'u1')); con,_=cv2.findContours(cl,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); f=np.zeros_like(cl)
        for e in con:
            if len(e)*m>25: cv2.fillPoly(f,[e],1)
        if hs[i]>85 and not (name=='strip' and abs(b[0]+b[2]-2*6330)<140 and abs(b[1]+b[3]+2*4005)<140) and .65<hs[i]/t<1.5 and np.nanmedian(np.where(a,np.nan_to_num(c),np.nan))<.6*t: c[a]=np.where(np.nan_to_num(c[a])>t*.72,c[a],np.percentile(c[up],35)-1.)
        hole=(f>0)&a&~(c>t*.72); nn=np.isnan(c)&hole
        if nn.sum()>.12*hole.sum() and hole.sum()>40: lv=np.percentile(c[up],35)-1.; c[hole]=lv
    X=lambda x:int((x-x0)/m); Y=lambda y:int((y1-y)/m)
    if name=='strip':
        yy,xx=np.mgrid[0:H,0:W].astype('f4') if False else (None,None)
        def disk(x,y,r,z): cv2.circle(h,(X(x),Y(y)),int(r/m),float(z),-1)
        def arm(x,y,dx,dy,a,b,w,z): d=np.array([dx,dy])/np.hypot(dx,dy); n=np.array([-d[1],d[0]]); P=np.array([[x,y]+d*a+n*w,[x,y]+d*b+n*w,[x,y]+d*b-n*w,[x,y]+d*a-n*w]); cv2.fillPoly(h,[np.array([[X(p[0]),Y(p[1])] for p in P])],float(z))
        disk(6011,-3607,52,10.5); disk(5974,-3725,16,0); arm(6262,-4000,1,-.02,0,150,14,181.)                      # left out on purpose: see the house rules
        arm(6157,-3607,-1,1,17,95,22,19.); arm(6260,-4723,0,1,17,150,22,15.); arm(6260,-4723,1,0,17,150,22,15.)       # two towers whose plan would read as a sign from above lose an arm or two
    w=(~np.isnan(h)).astype('f4'); h=fill(np.nan_to_num(h),w).astype('f4'); return dict(x0=x0,y0=y0,x1=x1,y1=y1,m=m,h=h,v=v,nd=nd,fp=fp,hole=mis)
def regions(D):
    h,m=D['h'],D['m']; H,W=h.shape; g=cv2.medianBlur(h,3); fp=D['fp']>0
    veg=cv2.boxFilter(((D['nd']>.10)&(cv2.boxFilter((D['v']>0).astype('f4'),-1,(5,5))>.35)).astype('f4'),-1,(5,5))>.5
    mask=(g>2.2)&(fp|~veg)&(fp|(cv2.morphologyEx((g>2.4).astype('u1'),cv2.MORPH_OPEN,np.ones((7,7),'u1'))>0))
    e=np.zeros((H,W),'f4'); d=np.abs(np.diff(g,axis=1)); e[:,1:]=d; e[:,:-1]=np.maximum(e[:,:-1],d); d=np.abs(np.diff(g,axis=0)); e[1:]=np.maximum(e[1:],d); e[:-1]=np.maximum(e[:-1],d)
    core=mask&(e<.42); n,L,st,_=cv2.connectedComponentsWithStats(core.astype('u1'),connectivity=4); L=L.astype('i4'); ar=st[:,4]*m*m; keep=ar>=9.; keep[0]=False; L[~keep[L]]=0
    # the rest joins the neighbour that is closest in height, ring by ring
    for r in range(8):
        best=np.full((H,W),2.5+4.*r,'f4'); new=L.copy(); free=mask&(L==0)
        if not free.any(): break
        mz=np.zeros_like(g); mz[L>0]=g[L>0]
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
            l2=np.roll(L,(dy,dx),(0,1)); z2=np.roll(mz,(dy,dx),(0,1)); q=np.abs(z2-g); k=free&(l2>0)&(q<best); new[k]=l2[k]; best[k]=q[k]
        L=new
    return L,g,mask
if __name__=='__main__':
    t=time.time(); name=sys.argv[1]; D=prepare(name); print('ready',time.time()-t,flush=True); L,g,mask=regions(D); u,c=np.unique(L,return_counts=True); print('regions',len(u),(c*D['m']**2>400).sum(),time.time()-t,flush=True)
    np.savez(S+name+'_r.npz',L=L,g=g,fp=D['fp'],nd=(D['nd']*100).astype('i1'),mask=mask,v=D['v'],box=[D[k] for k in ('x0','y0','x1','y1','m')])
    if name=='strip':
        m=D['m']; i,j=int((5300-4300)/m),int((800+3300)/m); c=L[j:j+2400,i:i+2400]; r=np.random.default_rng(1).integers(40,255,(L.max()+1,3)).astype('u1'); r[0]=0; cv2.imwrite(S+'look_levels_p.png',cv2.resize(r[c],(1600,1600),interpolation=cv2.INTER_AREA)); 
