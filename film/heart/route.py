"""One unbroken foreground over a sequence of matched cameras.

Absolute frame inputs, 24 fps. All incoming backgrounds are ungraded 8-bit
BGR with a fourth glass channel for the two-city overlap. The finished picture is in the 16-bit working colour of the master.
"""
from pathlib import Path
from functools import lru_cache
import os
import cv2
import numpy as np
from recut import motion,look,timing
from recut.look import W,H,smooth,gate
from heart import occlusion, ripples
from heart.air.wind import aerial,distance,pose
from heart.air.trace import box
from heart.reproject import view,clear
from heart.harbor.nautical import lens as port_lens
from heart.measures import axes

WD=Path(os.environ['ONE_PETAL_WORK'])
cv2.setNumThreads(1)
def plate(folder,i,alpha=False):
    path=WD/folder/('%05d.png'%i)
    if not path.is_file():raise FileNotFoundError(path)
    q=cv2.imread(str(path),cv2.IMREAD_UNCHANGED if alpha else cv2.IMREAD_COLOR)
    if q is None or (not alpha and q.shape!=(H,W,3)):raise ValueError(path)
    return q

def aerial_view(i):
    position=float(aerial(i/24.))
    a=int(position);f=position-a
    if f<.002:return motion.bg(a)
    if f>.998:return motion.bg(a+1)
    return motion.pair(a).produce(f)
def ground(i):
    if i<=756:return view('wall',i)
    if i<777:return occlusion.sand(i,view('wall',i),view('giza',i))
    if i<=931:return view('giza',i)
    if i<974:return occlusion.pyramid(i,view('giza',i),view('paris',max(i,940)))
    if i<1157:return view('paris',i)
    if i<1231:
        if i<=1160:
            water=view('paris',i)
        elif i<1178:
            water=occlusion.river(i,view('paris',i),plate('port/prints',i))
        else:
            water=plate('port/prints',i)
        return ripples.reflection(i,water)
    if i<1660:return plate('port/prints',i)
    if i<1724:return glass(i,plate('port/prints',i,True),plate('boulevard',i))
    if i<2004:return plate('boulevard',i)
    return aerial_view(i)

def tissue(i,base,folder='flight/tissue'):
    # Match the two inherited camera times exactly before the adjoining reel.
    blend=smooth(i,668.,680.)*(1.-smooth(i,2134.,2146.))
    if blend<1:
        pos=timing.source(i if i<700 else i-720)
        old=motion.lay(base,pos)
        if blend<=0:return old
    x,y,w=box(i)
    bud=plate(folder,i,True)
    if bud.shape!=(w,w,4):raise ValueError(('foreground size',i,bud.shape,w))
    # Nearby light passes through an almost weightless sheet. Sample the
    # horizon and local edges from this background before inserting it.
    u,v,r,h=cv2.boundingRect(bud[:,:,3])
    if r<=0 or h<=0:raise ValueError(('foreground absent',i))
    fg=np.float32(bud[v:v+h,u:u+r])/255.
    x+=u;y+=v
    s=14
    cut=base[y-s:y+h+s,x-s:x+r+s].astype('f4')/255.
    if cut.shape[:2]!=(h+2*s,r+2*s):raise ValueError(('frame edge',i))
    cut=cv2.pow(cut,2.2)
    box0=(slice(s,s+h),slice(s,s+r))
    bg=cut[box0]
    alpha=fg[:,:,3:]
    color=cv2.pow(np.ascontiguousarray(fg[:,:,:3]),2.2)
    soft=cv2.GaussianBlur(cv2.resize(cut,(max(8,r//8),max(8,h//8))), (0,0),7.)
    surround=cv2.resize(soft,(r,h))
    # The denser, backlit particle stream passes closest over the wall.
    veil=1.-np.exp(-(.32+.68*gate(i,752.,783.,12.,13.))*distance(i/24.)*.001)
    color=cv2.addWeighted(color,1.-veil,surround,veil,0.)
    mask=np.ones(cut.shape[:2],'f4')
    mask[box0]-=alpha[:,:,0]
    gap=cv2.GaussianBlur(mask,(0,0),4.45)[box0][:,:,None]
    spill=cv2.GaussianBlur(cut*mask[:,:,None],(0,0),4.45)[box0]
    dark=smooth(i,1410.,1550.)
    wrap=.225-.068*dark
    color=color*(1.-wrap*gap)+spill*wrap
    if 1794<i<1864:
        # The illuminated balloon casts a warm edge on the passing fold.
        energy=.39*gate(i,1794.,1864.,26.,24.)
        facing=np.float32(np.linspace(1.,.36,r)[None,:,None])
        rim=np.minimum(.91,1.52*gap+.17)
        hot=np.float32([.033,.022,.26])*facing+np.float32([.12,.08,.34])*rim
        color+=energy*hot*(1.-color)
        color*=1.-energy*np.float32([.035,.074,.0])
    if i<1332:
        # In bright sun the very thin tissue passes more red than green.
        # Bias the brighter half of the sky and retain the raised veins.
        response=gate(i,670.,1332.,39.,65.)
        backlight=np.clip((surround@np.float32([.14,.70,.16])-.14)/.42,0.,1.)
        strength=response*(.36+.64*backlight[:,:,None])
        color=color+strength*(color-np.float32([.70,.72,.83]))*.34
        color*=1.-strength*np.float32([.077,.228,.041])
        color+=strength*gap*np.float32([.033,.022,.087])
    p=cv2.pow(np.clip(bg*(1.-alpha)+color*alpha,0.,1.),1/2.2)
    dst=base.copy()
    dst[y:y+h,x:x+r]=cv2.convertScaleAbs(p,alpha=255.)
    if blend<1:
        # Shared orientation, speed and position through both short crossovers.
        return cv2.addWeighted(old,1.-blend,dst,blend,0.)
    return dst

# Light at the two joins is the Daylight print. The city cameras are
# already carrying their highlights, including the light on the glass.
P=dict(look.P)
P.update(stone=(.001,.116,.193,.154,.083,.055,.057,.034),
         river=(.013,.070,.161,.16,.086,.047,.034,.032),
         ocean=(.001,.075,.123,.125,.074,.044,.016,.028),
         pearl=(-.004,.093,.14,.132,.118,.053,.023,.032),
         blue=(.023,.065,.145,.099,.181,.049,.034,.030),
         show=(.007,.055,.097,.074,.084,.029,.016,.022),
         vegas=(.018,.067,.143,.134,.168,.051,.035,.047))
STOCK=[(27.75,'hill'),(30.68,'hill'),(32.17,'stone'),(34.32,'dry'),
       (37.7,'dry'),(39.40,'stone'),(40.92,'paris'),(45.20,'paris'),
       (48.02,'river'),(50.2,'river'),(51.98,'ocean'),(55.,'ocean'),
       (58.34,'pearl'),(61.25,'pearl'),(65.04,'blue'),(68.1,'blue'),
       (69.95,'show'),(70.91,'show'),(72.37,'vegas'),(81.48,'vegas'),
       (83.5,'strip'),(89.55,'strip')]
def grade(q,i):
    t=i/24.
    for (lo,a),(hi,b) in zip(STOCK,STOCK[1:]):
        if lo<=t<hi:break
    f=smooth(t,lo,hi)
    p=np.array([u+(v-u)*f for u,v in zip(P[a],P[b])]+[0.],'f4')
    q=np.ascontiguousarray(q)
    assert q.shape==(H,W,3) and q.dtype==np.uint8
    dst=np.empty((H,W,3),'u2')
    look.engine().finish(W,H,1,q.ctypes.data,dst.ctypes.data,p.ctypes.data)
    return flare(dst,t)

@lru_cache(1)
def lens_grid():
    y,x=np.mgrid[0:270,0:480].astype('f4')
    return x,y

def flare(dst,t):
    # The leading edge of the glass sees a soft echo of the sun.
    strength=gate(t,50.35,58.92,1.32,1.85)
    if strength<=.002:return dst
    ang=np.deg2rad(-48.4-2.8*smooth(t,50.45,60.8))
    el=np.deg2rad(3.46-5.82*smooth(t,51.5,61.24))
    _,_,_,a,b,c,l=port_lens(t)
    u,v,z=axes(a,b,c)@np.array([np.sin(ang)*np.cos(el),np.cos(ang)*np.cos(el),np.sin(el)])
    x0,y0=np.array([240.,135.])+np.array([u,-v])*(240./np.tan(np.deg2rad(l/2))/-z)
    strength*=1.-smooth(y0,265.,289.)
    if strength<.001:return dst
    x,y=lens_grid()
    fog=np.zeros((270,480,3),'f4')
    for k,r,color in ((.47,29.,(.023,.017,.006)),(.91,12.,(.006,.014,.022)),
                      (-.43,4.3,(.008,.015,.011)),(.04,4.6,(.003,.003,.006))):
        u0=x-(240.+k*(240.-x0))
        v0=y-(135.+k*(135.-y0))
        d=np.hypot(u0,v0)/r
        sector=np.clip(1.42-.84*d*d,0.,1.)
        m=.32*np.exp(-np.square((d-1.0)/.20))+.80*sector*sector*(3.-2.*sector)
        fog+=m[:,:,None]*np.float32(color)
    hot=np.exp(-np.square((x-x0)/104.)-np.square((y-y0)/.93))
    fog+=hot[:,:,None]*np.float32([.015,.030,.055])
    return cv2.add(dst,cv2.resize(np.uint16(fog*(strength*65535.)),(W,H)))

def glass(i,near,far,*,extra_radius=0.,transmission=0.):
    """Focus through an actual office window into the reflected boulevard.

    Mask values come from individual ray hits and the real sill geometry.
    As the focus pulls forward, the near edges soften in premultiplied
    exposure space. The transmitted image never moves with the mullions.
    """
    h,w=far.shape[:2]
    if near.shape!=(h,w,4):raise ValueError(('glass layer',i,near.shape))
    if i<=1660:return near[:,:,:3].copy()
    if i>=1722:
        if near[:,:,3].min()!=255:raise ValueError(('window still visible',i))
        return far
    weight=1.-np.float32(near[:,:,3])/255.
    ny=np.square(np.float32(near[:,:,:3]))*weight[:,:,None]
    fall=smooth(i,1681.,1720.)
    blur=(.29+26.*fall**2.4+extra_radius)*w/1920.
    if transmission:
        weight*=1.-transmission
        ny*=1.-transmission
    if blur>.45:
        p=1 if blur<2.2 else 2 if blur<6. else 4
        def soften(x):
            if p>1:x=cv2.resize(x,(w//p,h//p),interpolation=cv2.INTER_AREA)
            y=cv2.GaussianBlur(x,(0,0),blur/p)
            return y if p==1 else cv2.resize(y,(w,h),interpolation=cv2.INTER_LINEAR)
        weight=soften(weight)
        ny=soften(ny)
    view=np.square(np.float32(far))
    # Cold coating at the top of the glass, a trace of the warm street
    # below and a narrow moving highlight from a joint catching light.
    x,y=lens_grid()
    d=x/480.+.12*y/270.-(1.24-.021*(i-1660))
    strength=gate(i,1663.,1719.,23.,17.)
    flare=(np.exp(-np.square(d/.136))*.026+np.exp(-np.square(d/.023))*.008)
    fog=flare[:,:,None]*np.float32([.96,.86,.75])
    fog+=np.float32((y/270.)**2)[:,:,None]*np.float32([.004,.006,.012])
    q=ny+view*(1.-weight[:,:,None])
    q+=cv2.resize(fog*(strength*255.**2),(w,h),interpolation=cv2.INTER_LINEAR)
    return cv2.convertScaleAbs(cv2.sqrt(np.maximum(0.,q)))
def frame(i):
    q=ground(i)
    return grade(tissue(i,q),i)
def travel(a,b):
    if not 666<=a<=b<=2148:raise ValueError('invalid travel interval')
    try:
        for i in range(a,b):yield i,frame(i)
    finally:
        clear()
