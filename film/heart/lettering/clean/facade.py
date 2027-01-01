"""Resolve the graded, moving facade one channel at a time."""
import numpy as np
import cv2
import scipy.sparse as sp
from scipy.sparse.linalg import splu

def to_ycr(q):
    y=q[:,:,0]*.0722+q[:,:,1]*.7152+q[:,:,2]*.2126
    return np.stack([y,q[:,:,0]-y,q[:,:,2]-y],axis=2)

def to_bgr(q):
    y,b,r=cv2.split(q)
    return np.stack([y+b,y-b*(.0722/.7152)-r*(.2126/.7152),y+r],axis=2)

def blur(q,n):
    return cv2.GaussianBlur(q,(0,0),n)

def grow(a,n):
    return cv2.dilate(a,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*n+1,2*n+1)))

class Spline:
    """A constrained, locally smooth surface across the missing strokes."""
    def __init__(self,weight):
        self.w=weight
        free=weight<999
        self.ix=np.nonzero(free.ravel())[0]
        ix=self.ix
        pos=np.full(free.size,-1,np.int32)
        pos[ix]=np.arange(ix.size)
        n=free.shape[1]
        offsets=np.array([0,1,-1,n,-n,2,-2,2*n,-2*n,n+1,n-1,-n+1,-n-1])
        # Biharmonic finite differences with a fixed two-pixel rim.
        b=np.array([20,-8,-8,-8,-8,1,1,1,1,2,2,2,2],'f8')
        p=(ix[:,None]+offsets[None,:]).reshape(-1)
        rows=np.repeat(np.arange(len(ix)),len(b));data=np.tile(b,len(ix));cols=pos[p]
        mask=cols>=0
        lhs=sp.csc_matrix((data[mask],(rows[mask],cols[mask])),shape=(len(ix),len(ix)))
        self.wc=weight.ravel()[ix].astype('f8')
        self.lhs=splu(lhs+sp.diags(self.wc,format='csc'),permc_spec='MMD_AT_PLUS_A')
        self.rhs=sp.csr_matrix((-data[~mask],(rows[~mask],p[~mask])),shape=(len(ix),free.size))
    def apply(self,image):
        pixels=image.reshape(-1,image.shape[-1])
        b=self.rhs@pixels + self.wc[:,None]*pixels[self.ix]
        pixels[self.ix]=self.lhs.solve(b)
        return image

class Facade:
    def __init__(self,alpha):
        # Luma remains trustworthy closer to ink than subsampled chroma does.
        self.a=alpha
        self.ywt=np.full_like(alpha,1e3)
        self.ywt[grow(alpha,3)>.05]=2.
        self.ywt[grow(alpha,2)>.08]=.28
        self.ywt[grow(alpha,1)>.08]=.036
        self.ywt[alpha>.05]=.003
        self.ywt[alpha>.28]=0.
        self.cwt=np.full_like(alpha,1e3)
        self.cwt[grow(alpha,5)>.015]=.10
        self.cwt[grow(alpha,4)>.015]=.02
        self.cwt[grow(alpha,3)>.015]=.002
        self.cwt[grow(alpha,2)>.015]=0.
        self.luma=Spline(self.ywt)
        self.chroma=Spline(self.cwt)
    def spatial(self,plate,shade,ink,opacity):
        clear=(plate-ink[:,:,None]*np.float32([244,250,255]))/np.maximum((1-ink)*(1-shade),.05)[:,:,None]
        q=to_ycr(clear)
        y=self.luma.apply(q[:,:,:1].copy())
        c=self.chroma.apply(q[:,:,1:].copy())
        # The faintest frames still carry HEVC ringing. Use their reliable
        # low frequencies while refusing the high-frequency letter contours.
        low=np.clip(1.-opacity/.34,0.,1.)
        anchor=np.concatenate([y,c],axis=2)
        if low>0:
            delta=np.clip(q-anchor,-14.,14.)
            gate=blur((grow(self.a,3)>.05).astype('f4'),1.50)
            anchor+=blur(delta,2.35)*(low*gate)[:,:,None]
        q=anchor
        return to_bgr(q)

class Transport:
    """Use neighbouring exposures where the camera has moved past the type."""
    def __init__(self, matte):
        self.h,self.w=matte.shape
        self.matte=matte
        y,x=np.indices(matte.shape,dtype='f4')
        self.grid=np.stack([x,y],2)
        self.clean=(grow(matte,5)<.01).astype('f4')
        self.push=np.minimum(1.,blur((grow(matte,5)>.06).astype('f4'),1.45))
        self.cmask=blur((grow(matte,7)>.04).astype('f4'),2.)
        self.dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        self.dis.setFinestScale(1)
        self.dis.setPatchStride(3)
        self.dis.setGradientDescentIterations(14)
        self.dis.setVariationalRefinementIterations(5)
        self.dis.setUseSpatialPropagation(True)

    def track(self,ref,adj):
        from recut.motion import affine_flow
        target=ref['luma']
        source=adj['luma']
        m=affine_flow(target,source)
        if m is None:
            m=np.eye(2,3,dtype='f4')
        coarse=cv2.warpAffine(source,m,(self.w,self.h),
               flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT101)
        delta=self.dis.calc(target,coarse,None)
        # Screen-locked strokes should never influence the landing position.
        delta=blur(delta,3.2)
        where=cv2.transform(self.grid+delta,m)
        read=lambda image,k:cv2.remap(image,where,None,k,borderMode=cv2.BORDER_REPLICATE)
        color=read(adj['flat'],cv2.INTER_CUBIC)
        valid=read(self.clean,cv2.INTER_LINEAR)
        xx,yy=cv2.split(where)
        valid*=((xx>=3)&(yy>=3)&(xx<self.w-3)&(yy<self.h-3))
        diff=ref['flat']-color
        dy=to_ycr(diff)[:,:,0]
        common=self.clean*valid
        good=common/(1+(dy/14.)**2)
        # Recover exposure differences from the visible ring of the same surface.
        bias=blur(diff*good[:,:,None],8)/np.maximum(blur(good,8),.035)[:,:,None]
        color+=bias
        dy=to_ycr(ref['flat']-color)[:,:,0]
        spread=blur(np.minimum(np.abs(dy),40.)*common,7)/np.maximum(blur(common,7),.025)
        weight=valid/(1+(spread/6.)**2)
        weight/=1+(np.abs(dy)/32.)**4
        return color,weight

    def refine(self,ref,neighbours):
        spatial=ref['flat']
        total=np.zeros_like(self.clean)
        accum=np.zeros_like(spatial)
        for adj in neighbours:
            d=abs(ref['i']-adj['i'])
            color,w=self.track(ref,adj)
            w*=1. if d==1 else .4
            total+=w
            accum+=w[:,:,None]*color
        ycr=to_ycr(spatial)
        # Trust source texture only where the warped adjacent camera agrees.
        mix=total/(.1+total)
        target=to_ycr(accum/np.maximum(total,.0001)[:,:,None])
        level=np.clip(.52+ref['k']/.65,0.,1.)
        tmp=(target-ycr)*(mix*level)[:,:,None]
        ycr[:,:,0]+=tmp[:,:,0]*self.push
        ycr[:,:,1:]+=tmp[:,:,1:]*self.cmask[:,:,None]*.86
        return to_bgr(ycr)
