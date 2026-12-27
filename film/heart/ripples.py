"""Continuous surface detail in the downward pan, from the port's own sea.

The two cameras meet on open water. A faint trail of the light on the
river and a cooler reflection of the sky pick out the ripples as the sun
goes out of sight. Both reflections break up on the same wave normals
used for the sea, including the half-frame shutter.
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

def scatter(t):
    x,y,depth=projection(t)
    u,v=grid()
    # Clock and boats' wake move in world coordinates, not with the lens.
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
        east+=weight*q[:,:,0]
        north+=weight*q[:,:,1]
    tilt=(north-east)*.91
    blue=np.clip(.54+.36*tilt+.12*east,0.,1.32)
    # A narrowing path of scattered gold changes direction with the bank.
    axis=u+.245-.109*v+.074*east
    sun=np.exp(-(axis/.233)**2)
    body=np.exp(-(axis/.55)**2)
    fine=np.maximum(tilt-.69,0.)**2
    warm=fine*sun+body*.055*blue**2
    arrival=1.-smooth(t,50.55,51.32)
    support=np.clip((107.-depth)/62.,0.,1.)*arrival
    return np.stack((warm*support,blue*support),axis=2)

def reflection(i,picture):
    t=i/24.
    amount=smooth(t,48.22,48.85)*(1.-smooth(t,50.4,51.25))
    if amount<.001:return picture
    # Accumulate the crest movement as the camera passes close to the surface.
    f=scatter(t-.14/24.)*.28+scatter(t)*.44+scatter(t+.14/24.)*.28
    gold,sky=f[:,:,0],f[:,:,1]
    gold=1.-np.exp(-gold*2.26)
    broad=cv2.GaussianBlur(gold,(0,0),5.4)
    sparkle=(gold+.44*broad)[:,:,None]*np.float32([7100.,12300.,19600.])
    light=sky[:,:,None]*np.float32([3190.,1920.,520.])
    field=cv2.resize((sparkle+light)*amount,(1920,1080))
    src=picture.astype('f4')
    return cv2.convertScaleAbs(cv2.sqrt(src*src+field))
