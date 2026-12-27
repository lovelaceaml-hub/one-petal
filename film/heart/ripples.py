"""Continuous surface detail in the downward pan, from the port's own sea.

The two cameras meet on open water. A faint trail of the light on the
river and a cooler reflection of the sky pick out the ripples as the sun
goes out of sight. Both reflections break up on the same wave normals
used for the sea. Nine shutter samples resolve the fastest passing waves.
"""
from functools import lru_cache
import cv2
import numpy as np
from heart.harbor.nautical import lens, smooth
from heart.harbor.port import spectral
from heart.measures import axes

@lru_cache(1)
def surface():
    waves,_=spectral()
    return tuple(np.ascontiguousarray(w[:,:,:]) for w in waves[1:6])

@lru_cache(1)
def grid():
    y,x=np.mgrid[:540,:960].astype('f4')
    return (x+.5-480.)/480.,(269.5-y)/480.

def projection(t):
    ox,oy,h,a,p,r,f=map(float,lens(t))
    u,v=grid()
    c=np.float32(axes(a,p,r))
    w=float(np.tan(np.deg2rad(f*.5)))
    x,y,z=[(c[0,j]*u+c[1,j]*v)*w-c[2,j] for j in range(3)]
    d=h/np.maximum(-z,.005)
    return x*d+float(ox),y*d+float(oy),d

def scatter(t,motion=None):
    x,y,depth=projection(t)
    u,v=grid()
    # The wave clock advances in world coordinates.
    w=surface()
    s=t-50.
    east=np.zeros_like(x)
    north=np.zeros_like(x)
    for j,(freq,a,b,k) in enumerate(((1.87,-1.35,3.36,.31),
             (4.53,-2.20,.78,.35),(13.9,-.91,1.17,.26),
             (38.1,-1.2,-.26,.19),(107.,-.33,.46,.13))):
        q=cv2.remap(w[j],(x+a*s)*freq,(y+b*s)*freq,cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_WRAP)
        weight=k*np.clip(1.40-depth*(freq/10100.),0.,1.)
        # Average waves smaller than the shutter's travel separately.
        # The field gets wider in the distance and faster across the near edge.
        if motion is not None:
            shear=np.hypot(motion[0]+a*.367/24.,motion[1]+b*.367/24.)
            weight*=1./(1.+(shear*(freq/48.))**2)
        east+=weight*q[:,:,0]
        north+=weight*q[:,:,1]
    tilt=(north-east)*.95
    blue=np.clip(.54+.36*tilt+.12*east,0.,1.32)
    # A narrowing path of scattered gold changes direction with the bank.
    axis=u+.245-.109*v+.083*east+.027*north
    sun=np.exp(-(axis/.233)**2)
    body=np.exp(-(axis/.55)**2)
    fine=np.maximum(tilt-.635,0.)**2
    warm=fine*sun+body*.055*blue**2
    arrival=1.-smooth(t,50.55,51.32)
    support=np.clip((107.-depth)/62.,0.,1.)*arrival
    return np.stack((warm*support,blue*support),axis=2)

def reflection(i,picture):
    t=i/24.
    amount=smooth(t,48.22,48.85)*(1.-smooth(t,50.4,51.25))
    if amount<.001:return picture
    # Accumulate the crest movement as the camera passes close to the surface.
    a=projection(t-.1835/24.)
    b=projection(t+.1835/24.)
    motion=b[0]-a[0],b[1]-a[1]
    f=0.
    for dt,k in ((-.166,.084),(-.133,.112),(-.088,.118),(-.046,.126),(0.,.120),
                 (.046,.126),(.088,.118),(.133,.112),(.166,.084)):
        f=f+scatter(t+dt/24.,motion)*np.float32(k)
    gold,sky=f[:,:,0],f[:,:,1]
    gold=1.-np.exp(-gold*2.49)
    broad=cv2.GaussianBlur(gold,(0,0),6.)
    sparkle=(gold+.51*broad)[:,:,None]*np.float32([7100.,12300.,19600.])
    light=sky[:,:,None]*np.float32([3190.,1920.,520.])
    field=cv2.resize((sparkle+light)*amount,(1920,1080))
    src=picture.astype('f4')
    return cv2.convertScaleAbs(cv2.sqrt(src*src+field))
