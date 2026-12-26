"""Motion-compensated timing for the retained camera plates. Optical flows never see the flying layer or the type."""
import numpy as np, cv2, os,sys
from pathlib import Path
from functools import lru_cache

cv2.setNumThreads(1)
A=Path(os.environ.get('ONE_PETAL_WORK',os.environ.get('B','.')))
LAYERS=A/'source/layers'
os.environ.setdefault('ONE_PETAL_LIGHT',str(A/'source/light-387d9e70.npy'))
from recut import timing
from assemble import petal_flight as track, petal_light as light
import spec
W,H=1920,1080
cv=lambda a:np.ascontiguousarray(a,dtype='f4')

def plate(name,f):
    file=LAYERS/name/('%05d.png'%f)
    if not file.exists():raise RuntimeError('need '+name+' '+str(f))
    return cv2.imread(str(file),-1)

def combine(im,jm,u):
    # A short cross exposure in linear light.
    k=cv2.addWeighted(cv2.multiply(im,im,dtype=cv2.CV_32F),1-u,cv2.multiply(jm,jm,dtype=cv2.CV_32F),u,0)
    return cv2.convertScaleAbs(cv2.sqrt(k))

@lru_cache(4)
def bg(f):
    if f<536:return plate('bloom',f)
    if f<545:return combine(plate('bloom',f),plate('world',f),float(spec.smooth(f/24,22.3,22.7)))
    if f<806:return plate('world',f)
    if f<=821:
        from recut.crest import ridge
        if f<815:return combine(plate('world',f),ridge(f),float(spec.smooth(f/24,33.55,33.95)))
        return ridge(f)
    if f<=1076:return plate('vegas',f)
    if f>=1702:return plate('ending',f)
    raise ValueError(f)

@lru_cache(10)
def grid(w,h):
    x,y=np.meshgrid(np.arange(w,dtype='f4'),np.arange(h,dtype='f4'))
    return np.stack([x,y],2)

def advect(q,m):
    return cv2.remap(q,m,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)

def affine_flow(a,b):
    p=cv2.goodFeaturesToTrack(a,maxCorners=620,qualityLevel=.009,minDistance=8,blockSize=6)
    if p is None or len(p)<12:return None
    q,ok,e=cv2.calcOpticalFlowPyrLK(a,b,p,None,winSize=(27,27),maxLevel=4,
                           criteria=(cv2.TERM_CRITERIA_COUNT|cv2.TERM_CRITERIA_EPS,16,.05))
    keep=(ok.ravel()>0)&(e.ravel()<28)
    if keep.sum()<12:return None
    m,mask=cv2.estimateAffinePartial2D(p[keep],q[keep],ransacReprojThreshold=3.6,maxIters=400,confidence=.97,refineIters=9)
    if m is None or np.linalg.norm(m[:2,2])>400 or not .48<np.linalg.det(m[:,:2])<1.95:return None
    return m.astype('f4')

class Pair:
    """Estimate both directions, transport them into the new lens, downweight occlusions."""
    def __init__(self,a,b,old,small=False):
        self.a=a;self.b=b;self.old=old;h,w=a.shape[:2]; self.h=h; self.w=w
        if a.shape!=b.shape:raise ValueError('dimensions')
        self.small=small
        if small:
            sw=min(256,w);sh=sw
        else:sw=800;sh=450
        self.sw,self.sh=sw,sh
        self.g=grid(sw,sh)
        def lum(src):
            q=cv2.resize(src,(sw,sh),interpolation=cv2.INTER_AREA)
            y=cv2.cvtColor(q,cv2.COLOR_BGR2GRAY)
            if y.dtype==np.uint16:y=cv2.convertScaleAbs(y,alpha=1./257.)
            if small:y=cv2.addWeighted(y,.4,q[:,:,3],.55,0)
            else:
                p,t=np.quantile(y[::7,::7],[.01,.997])
                s=min(4.3,245/max(t-p,12))
                y=cv2.addWeighted(y,float(s),y,0,float(5-p*s))
            return cv2.GaussianBlur(y,(3,3),.65)
        x,y=lum(a),lum(b)
        self.c=0.
        self.scale=False
        m=None
        if not small and old>=1259:
            # At altitude the Earth's surface is effectively distant. Supply the
            # radial component before solving for the actual clouds and terrain.
            if old<=1372:
                z=float(spec.W_large(old/24)/spec.W_large((old+1)/24))
                m=cv2.getRotationMatrix2D((sw/2,sh/2),0.,z).astype('f4')
            if old<=1307 or 1360<old<=1416 or old>=1710:
                b0=affine_flow(x,y)
                if b0 is not None:m=b0
        elif not small and (429<old<537 or 574<=old<637 or 687<=old<804 or 841<=old<=1066):
            m=affine_flow(x,y)
        elif small:
            m=affine_flow(x,y)
        dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        dis.setFinestScale(1 if not small else 0)
        dis.setPatchStride(3)
        dis.setGradientDescentIterations(14)
        dis.setVariationalRefinementIterations(3)
        dis.setUseSpatialPropagation(True)
        def move(x,y,m):
            if m is not None:
                yp=cv2.warpAffine(y,m,(sw,sh),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT101)
                q=dis.calc(x,yp,None)
                return cv2.transform(self.g+q,m)-self.g
            return dis.calc(x,y,None)
        v=move(x,y,m)
        u=move(y,x,cv2.invertAffineTransform(m) if m is not None else None)
        self.u,self.v=u,v
        self.lv=cv2.magnitude(*cv2.split(self.v))
        self.lu=cv2.magnitude(*cv2.split(self.u))
        self.mean=np.mean(self.lv)
        self.c=float(np.median(self.lv[::9,::9]))
    def produce(self,t):
        if t<.003:return self.a.copy()
        if t>.997:return self.b.copy()
        # Inverse map both images from the current shutter centre.
        g=self.g;q=1-t;v=self.v;u=self.u
        iv=g-v*t;iu=g-u*q
        for j in range(2):
            iv=g-advect(v,iv)*t
            iu=g-advect(u,iu)*q
        sva=advect(v,iv);svb=advect(u,iu)
        ca=sva+advect(u,iv+sva)
        cb=svb+advect(v,iu+svb)
        lam=1.7 if self.small else 2.4
        av=cv2.magnitude(*cv2.split(ca));au=cv2.magnitude(*cv2.split(cb))
        def bound(z):
            return np.minimum(np.minimum(z[...,0],z[...,1]),np.minimum(self.sw-1-z[...,0],self.sh-1-z[...,1]))
        av-=np.minimum(0,bound(iv))*9
        au-=np.minimum(0,bound(iu))*9
        weight=cv2.GaussianBlur(np.clip((av+lam)*t/((av+lam)*t+(au+lam)*q),0,1),(5,5),.86)
        if self.small:weight=np.clip(weight,t*.45,.55+t*.45)
        # If a structure is hidden on the far side, preserve the visible side.
        def lookup(image,pts):
            delta=pts-g
            if (self.w,self.h)!=(self.sw,self.sh):
                delta=cv2.resize(delta,(self.w,self.h),interpolation=cv2.INTER_LINEAR)
                delta*=np.float32(self.w/self.sw)
            where=delta+grid(self.w,self.h)
            return cv2.remap(image,where,None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        a=lookup(self.a,iv);b=lookup(self.b,iu)
        wf=cv2.resize(weight,(self.w,self.h))
        if self.small:
            return cv2.addWeighted(a,q,b,t,0)
        if a.dtype==np.uint16:
            return np.uint16(cv2.blendLinear(cv(a),cv(b),1-wf,wf)+.5)
        return cv2.blendLinear(a,b,1-wf,wf)

@lru_cache(2)
def pair(f):
    return Pair(bg(f),bg(f+1),f)

@lru_cache(3)
def petimg(f):
    im=plate('petal',f)
    return cv2.cvtColor(im,cv2.COLOR_RGBA2mRGBA)

@lru_cache(2)
def petpair(f):
    maxs=max(petimg(f).shape[0],petimg(f+1).shape[0])
    ab=[cv2.resize(petimg(k),(maxs,maxs),interpolation=cv2.INTER_CUBIC) for k in (f,f+1)]
    return Pair(ab[0],ab[1],f,True)

def lay(plate_,pos):
    f=int(pos);u=pos-f;t=pos/24
    place=place0=track.place(t)
    if place is None:return plate_.copy()
    x,y,w=place
    a=petimg(f) if u<.002 else petpair(f).produce(u)
    size=w*W*track.canvas(t);k=size/a.shape[0]
    cx=x*W;cy=y*H
    x0,y0=max(0,int(cx-size/2)-3),max(0,int(cy-size/2)-3)
    x1,y1=min(W,int(cx+size/2)+4),min(H,int(cy+size/2)+4)
    if x1<=x0 or y1<=y0:return plate_.copy()
    m=np.float32([[k,0,cx-size/2-x0],[0,k,cy-size/2-y0]])
    blend=cv2.warpAffine(a,m,(x1-x0,y1-y0),flags=cv2.INTER_CUBIC)
    # Reproduce the air and edge light from petal_light on just the exposed region.
    q=blend.astype('f4')/255.
    a=q[:,:,3:]
    if not a.any():return plate_.copy()
    x,y,w,h=cv2.boundingRect(blend[:,:,3])
    m=int(.03*W)
    x0+=x;y0+=y
    x1=x0+w;y1=y0+h
    L=light.at(t)
    k=float(L['k']) if L else 0.
    b=plate_[y0:y1,x0:x1].astype('f4')/255.
    q=q[y:y+h,x:x+w];a=q[:,:,3:];q=q[:,:,:3]
    direct=b*(1-a)+q
    if k>0.0001:
        place=cv2.pow(plate_[::8,::8].astype('f4')/255,2.2)
        blur=lambda a,s:cv2.GaussianBlur(a,(0,0),s,borderType=cv2.BORDER_REPLICATE)
        place=blur(place,.035*W/8)
        xx=np.arange(x0,x1,dtype='f4')[None,:];yy=np.arange(y0,y1,dtype='f4')[:,None]
        mx,my=np.broadcast_arrays((xx+.5)/8-.5,(yy+.5)/8-.5)
        air=cv2.remap(place,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        d=float(track.distance(t,w=place0[2]))
        cloud=light.wisps((xx-W/2)/W,(yy-H/2)/W,t) if L['cloud']>.001 else np.ones_like(a[...,0])
        v=light.veil(L,d,cloud).astype('f4')[...,None]
        p=cv2.pow(np.clip(q/np.maximum(a,1.e-4),0,1),2.2)
        p=p*(1-v)+air*v
        x2,y2=max(0,x0-m),max(0,y0-m)
        b0=cv2.pow(plate_[y2:y1+m,x2:x1+m].astype('f4')/255.,2.2)
        sel=(slice(y0-y2,y1-y2),slice(x0-x2,x1-x2))
        mask=np.ones(b0.shape[:2],'f4');mask[sel]-=a[...,0]
        gap=blur(mask,.0045*W)[sel][...,None]
        spill=blur(b0*mask[...,None],.0045*W)[sel]
        p=p*(1-light.WRAP*gap)+spill*light.WRAP
        o=cv2.pow(np.clip(b0[sel]*(1-a)+p*a,0,1),1/2.2)
        direct=cv2.addWeighted(direct,1-k,o,k,0)
    canvas=plate_.copy()
    canvas[y0:y1,x0:x1]=np.uint8(np.clip(direct*255+.5,0,255))
    return canvas

def travel(i):
    pos=timing.source(i)
    f=int(pos);u=pos-f
    if timing.CROSSING[0]<=i<timing.CROSSING[1]:im=plate('crossing',i)
    elif u<.002:im=bg(f)
    elif u>.998:im=bg(f+1)
    else:im=pair(f).produce(u)
    return lay(im,pos)

def cache(start,end,folder):
    import time
    p=Path(folder)
    p.mkdir(exist_ok=True,parents=True)
    tick=time.monotonic()
    for i in range(start,end):
        file=p/('%05d.png'%i)
        if file.is_file():continue
        q=travel(i)
        assert q.shape==(H,W,3) and np.isfinite(q).all()
        tmp=file.with_suffix('.tmp.png')
        assert cv2.imwrite(str(tmp),q,[cv2.IMWRITE_PNG_COMPRESSION,1])
        tmp.replace(file)
        if (i-start)%24==0 or i==end-1:
            print('frame',i,'from',round(timing.source(i),2),'elapsed',round(time.monotonic()-tick,1),flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('start',type=int)
    p.add_argument('end',type=int)
    p.add_argument('--folder',type=Path,default=A/'travel')
    args=p.parse_args()
    cache(args.start,args.end,args.folder)
