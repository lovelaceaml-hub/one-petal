"""A sandstone corner crosses a second camera, and two low surface passes.

Each wipe uses local coordinates in the survey. The Nile valley beyond the
close pyramid is excluded by range and height in the plateau's metre grid.
"""
import numpy as np
from functools import lru_cache
import cv2
from heart.measures import camera
from heart.reproject import depth,W,H
from recut.look import smooth

cv2.setNumThreads(1)
@lru_cache(1)
def codes():
    q=2.**((np.arange(65536,dtype='f4')-12290.)/3200.)
    q[0]=100000.
    return q

def coords(name,i,step=1):
    o,rot,fov=camera(name,i/24.)
    raw=np.fromfile(depth(name,i),'<u2').reshape(H,W)
    z=codes()[raw[::step,::step]]
    t=np.float32(np.tan(np.deg2rad(fov/2))*2./W)
    vx=t*(np.arange(0,W,step,dtype='f4')[None,:]+.5-.5*W)
    vy=t*(.5*H-.5-np.arange(0,H,step,dtype='f4')[:,None])
    r=np.float32(rot)
    xx,yy,zz=(float(o[k])+z*(vx*r[0,k]+vy*r[1,k]-r[2,k]) for k in range(3))
    zz+=50000.
    rad=np.sqrt(xx*xx+yy*yy+zz*zz)
    return (np.arcsin(xx/rad)*50000.,np.arctan2(yy,zz)*50000.,rad-50000.,z)
def monument(i,step=1):
    x,y,h,z=coords('giza',i,step)
    c,s=np.cos(np.deg2rad(42.)),np.sin(np.deg2rad(42.))
    dx=168.+x*float(c)-(y-4219.)*float(s)
    dy=-987.+x*float(s)+(y-4219.)*float(c)
    wall=np.maximum(np.abs(dx),np.abs(dy))
    width=107.65*(1.-(h-70.5)/140.2)
    return (z<320.) & (h>69.8) & (wall<width+2.20) & (wall>width-2.0)
def contour(i):
    a=monument(i).astype('u1')
    # Remove single-pixel depth cracks between fitted blocks without
    # straightening the masonry steps along the lit edge.
    close=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((5,5),'u1'))
    return np.float32(close)

def dissolve(A,B,f):
    if np.isscalar(f):
        if f<=0.:return A.copy()
        if f>=1.:return B.copy()
        from recut.motion import combine
        return combine(A,B,f)
    f=np.float32(f)
    # The frames are display-referred. Mix squared channels at moving edges.
    a=np.float32(A)
    b=np.float32(B)
    return cv2.convertScaleAbs(cv2.sqrt(np.maximum(0.,a*a+f[:,:,None]*(b*b-a*a))))

def drift(i):
    """The image of the corner slows as the lens rounds the closest stones."""
    k=1.+.152*smooth(i,931.,941.)*(1.-smooth(i,941.,957.))
    x=(max(0,i-945)/29.0)**2*887.
    return k,x

def outside(stone,width):
    """Extend reflected stone light under the shutter's moving edge.

    The stored color has already seen a few samples beyond the rim. A
    subpixel mix must not carry the old valley back onto the new skyline.
    Copy a narrow strip along each visible course, keeping its texture.
    """
    y=np.nonzero((width>0) & (width<W))[0]
    if not y.size:return stone
    edge=width[y,None]
    offsets=np.arange(-13,35,dtype='i4')[None,:]
    dst=edge+offsets
    src=np.maximum(0,edge-(14+np.abs(offsets+4)//2))
    valid=(dst>=0) & (dst<W)
    rows=np.broadcast_to(y[:,None],dst.shape)[valid]
    dst=dst[valid]
    src=src[valid]
    weight=np.clip((offsets+13.)/11.,0.,1.)
    w=np.broadcast_to(weight,valid.shape)[valid,None]
    a=stone[rows,dst].astype('f4')
    b=stone[rows,src].astype('f4')
    extended=stone.copy()
    extended[rows,dst]=np.uint8(.5+a+w*(b-a))
    return extended

def pyramid(i,stone,town):
    alpha=contour(i)
    # Fill interior spaces in the masonry from the masonry exposure. The top
    # right skyline and the natural contour of each row remain unchanged.
    width=W-np.argmax(alpha[:,::-1],axis=1)
    width[np.max(alpha,axis=1)<.5]=0
    bound=np.arange(W)[None,:]<width[:,None]
    alpha=np.float32(bound)
    k,x=drift(i)
    lens=np.float32([[k,0,-x],[0,k,740*(1.-k)]])
    alpha=cv2.erode(alpha,np.ones((3,4),'u1'))
    alpha=cv2.warpAffine(alpha,lens,(W,H),flags=cv2.INTER_LINEAR)
    if i>=936:
        stone=outside(stone,width)
    stone=cv2.warpAffine(stone,lens,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    # Shutter coverage along the edge, with minimal vertical bleeding.
    sigma=4.8+3.5*smooth(i,933.,938.)*(1.-smooth(i,941.,945.))+2.9*smooth(i,949.,970.)
    alpha=cv2.GaussianBlur(alpha,(0,0),sigma,sigmaY=2.4)
    alpha=1.-smooth(i,931.,936.)*(1.-alpha)
    # A still nearly invisible first sliver of Paris lies above the skyline.
    # Extrapolate only the sky until the first native view of the street.
    if i<940:
        a=940-i
        town=cv2.warpAffine(town,np.float32([[1,0,2.1*a],[0,1,-1.20*a]]),(W,H),
            flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    haze=1.-smooth(i,936.,953.)
    if haze>0:
        town=cv2.convertScaleAbs(np.float32(town)*np.float32([1.+.029*haze,1.-.026*haze,1.-.082*haze])+
                   np.float32([14.,7.,4.])*haze)
        far=cv2.resize(town,(640,360),interpolation=cv2.INTER_AREA)
        far=cv2.GaussianBlur(far,(0,0),1.2)
        town=cv2.addWeighted(town,1.-haze,cv2.resize(far,(W,H)),haze,0.)
    return dissolve(town,stone,alpha)

@lru_cache(2)
def dust(scale):
    r=np.random.default_rng(67265+scale)
    return r.normal(size=(512,512)).astype('f4')

def sand(i,brick,desert):
    """Backlit sand crosses the path in the local frame of the paving."""
    u=smooth(i,756.,777.)
    if u<=0:return brick.copy()
    if u>=1:return desert.copy()
    t=(i-768)/24.
    # Sample moving dust in the coordinates of the paving as the camera tips.
    x,y,h,z=coords('wall',i,step=2)
    left=(x-21.05)*.894-(y-211.33)*.448
    ahead=(y-211.33)*.894+(x-21.05)*.448
    def wind(speed,scale,shear,key=0):
        return cv2.remap(dust(key),np.float32((left-t*speed+.12*ahead)*scale+53.),
                  np.float32((ahead-5.4*t-.22*left)*scale*shear+74.8),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
    # The long eddies carry the front. Shorter, faint streamers run ahead.
    roll=.058*wind(2.8,2.27,1.69)+.042*wind(4.3,6.32,2.4,1)+.021*wind(4.2,17.28,2.1)
    wisp=.23*wind(6.3,7.6,11.2)+.21*wind(5.5,24.3,13.,1)+.13*wind(5.9,8.3,1.3)
    xx=np.arange(W//2,dtype='f4')[None,:]/(W//2)
    yy=np.arange(H//2,dtype='f4')[:,None]/(H//2)
    q=1.67*u-.47-.46*xx+.18*yy+roll+.072*wisp
    diffuse=np.exp(-np.square((q-.06)/.32))*(.48+.52*np.clip(.5+wisp,0,1))*u*(1.-u)*4.
    # Film the last courses catching the same warm highlights as the sand.
    s=smooth(i,754.,772.)
    brick=cv2.convertScaleAbs(np.float32(brick)*np.float32([1.-.066*s,1.+.004*s,1.+.088*s])+
         np.float32([9.,24.,42.])*s)
    f=np.clip((q+.06)/.74,0.,1.)
    f=f*f*(3.-2.*f)
    f=f*smooth(i,756.,761.)
    f=1.-(1.-f)*(1.-smooth(i,772.,777.))
    result=dissolve(brick,desert,cv2.resize(f,(W,H)))
    windlight=cv2.resize(diffuse,(W,H))[:,:,None]
    return cv2.convertScaleAbs(result+windlight*(np.float32([189.,222.,252.])-result)*.285)

def river(i,paris,sea):
    """Follow the river's highlights under the lens until only ripples remain."""
    u=smooth(i,1160.,1178.)
    if u<=0:return paris.copy()
    # Recover shadow colour early, retaining the moving reflections of the trees.
    if u>=1:return sea.copy()
    t=(i-1160)/24.
    y,x=np.ogrid[0:270,0:480]
    w=np.float32(x*.09+y*.011)
    v=np.float32(y*.22-x*.033)
    a=cv2.remap(dust(1),w+np.float32(.3*t),v-np.float32(7.4*t),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
    wave=np.clip(.50+.32*a,.0,1.)
    u0=np.clip(u+u*(1-u)*(.33*(wave-.5)+.55*(1.-y/135.)),0.,1.).astype('f4')
    f=cv2.resize(u0,(W,H),interpolation=cv2.INTER_LINEAR)
    k=4*u*(1-u)
    river=cv2.add(paris,(10*k,6*k,6*k,0))
    ocean=cv2.convertScaleAbs(sea,alpha=1.+.048*k)
    return dissolve(river,ocean,f)
