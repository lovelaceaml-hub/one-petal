"""Cool skylight and reflected dusk on the original Las Vegas ridge."""
from functools import lru_cache
import numpy as np
import cv2
from vegas import path
from recut import motion
cv2.setNumThreads(1)

@lru_cache(1)
def survey():
    from vegas.strip.scene_strip import City
    # Sample the actual height field used by the Blender mesh. Low evening
    # light picks up a little structure on the formerly black silhouette.
    rows = np.arange(-1320,430,1.)
    cols = np.arange(-1210,1211,1.)
    a,b=np.meshgrid(rows,cols,indexing='ij')
    h=np.radians(path.RIDGE_HEAD)
    axes=np.float64([[np.sin(h),np.cos(h),0],[np.cos(h),-np.sin(h),0],[0,0,1]])
    x=path.CREST[0]+a*axes[0,0]+b*axes[1,0]
    y=path.CREST[1]+a*axes[0,1]+b*axes[1,1]
    z=City.crest(None,x,y).astype('f4')
    rng=np.random.default_rng(34892)
    albedo=np.zeros_like(z)
    for sx,sy,weight in ((77,42,.063),(30,14,.070),(15,7,.067),(6,3,.075),(2,2,.04)):
        pixels=rng.standard_normal((len(rows)//sx,len(cols)//sy),dtype='f4')
        albedo+=weight*cv2.resize(pixels,(len(cols),len(rows)),interpolation=cv2.INTER_CUBIC)
    da,db=np.gradient(z)
    # Orient the fill towards the band of warm sky behind the next ridge.
    shade=np.clip(.97-1.56*da+.74*db+albedo,.46,1.57)
    return axes, z,shade, rows[0],cols[0]

def reflect(pos,w=768,h=432):
    axes,z,k,a0,b0=survey()
    c=path.cam(pos/24)
    eye=axes@(c['pos']-np.r_[path.CREST,0.])
    right,up,fwd=[axes@q for q in path.basis(c)]
    lens=float(.5*w/np.tan(np.radians(c['hfov']/2)))
    x,y=np.meshgrid((np.arange(w,dtype='f4')+.5-w*.5)/lens,(h*(.5+c['s'])-.5-np.arange(h,dtype='f4'))/lens)
    dx,dy,dz=[np.float32(f)+np.float32(r)*x+np.float32(u)*y for r,u,f in zip(right,up,fwd)]
    # Along the lens ray march to the first point on the crest. A denser
    # set of distances near the lens resolves the last outcrops as we pass.
    top=round(.389*h)
    dx,dy,dz=[v[top:].astype('f4') for v in (dx,dy,dz)]
    ax=eye[0]-a0
    by=eye[1]-b0
    def lookup(tex,d):
        return cv2.remap(tex,dy*d+np.float32(by),dx*d+np.float32(ax),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=-300.)
    d0=np.full_like(dx,30)
    d1=np.full_like(dx,1810.)
    for v in np.geomspace(39,1710,65).astype('f4'):
        test=lookup(z,v)>(np.float32(eye[2])+dz*v)
        d1=np.where(test & (d1>v),v,d1)
        d0=np.where((d1>v),v,d0)
    for i in range(6):
        d=(d0+d1)*.5
        test=lookup(z,d)>(np.float32(eye[2])+dz*d)
        d1=np.where(test,d,d1)
        d0=np.where(test,d0,d)
    valid=d1<1800.
    shade=lookup(k,d1)
    dist=np.clip(d1/920.,0,1)
    sky=np.exp(-2.85*x[top:]**2)
    rim=(.24+.76*sky)*np.sqrt(dist)
    ambient=np.float32([18.8,13.5,15.2])+rim[...,None]*np.float32([11.7,9.4,14.7])
    field=(ambient*(.56+.44*shade[...,None])+np.float32([2.6,4.1,7.7])*rim[...,None]*np.clip(1.95*(shade-1),-.59,1.)[...,None])
    plate=np.zeros((h,w,3),'f4')
    plate[top:]=field*valid[...,None]
    return cv2.GaussianBlur(plate,(5,5),.93)

@lru_cache(2)
def ridge(f):
    im=motion.plate('vegas',f)
    if f<806 or f>821:return im
    # Two sides and centre of a short exposure, preserving the old skyline.
    fill=.25*reflect(f-.174)+.5*reflect(f)+.25*reflect(f+.174)
    fill=cv2.resize(fill,(motion.W,motion.H),interpolation=cv2.INTER_LINEAR)
    base=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(9,9),1.8)
    m=np.clip((16.-base.astype('f4'))/9.,0.,1.)
    return cv2.add(im,np.uint8(np.maximum(0,fill*m[...,None])+.5))
