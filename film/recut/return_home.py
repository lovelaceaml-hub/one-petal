"""Return through the original flower, close in on the daylight doors and hold."""
import numpy as np
import cv2
from functools import lru_cache
from recut import timing,motion
from recut.look import finish,WD,smooth,W,H
from recut.morning import Morning,type_over_picture

def bloom(i):
    p=timing.source(i);f=int(p);u=p-f
    if i==2496 or u<.004:q=motion.bg(f)
    elif f<1719:q=motion.combine(motion.bg(f),motion.bg(f+1),u)
    else:q=motion.pair(f).produce(u)
    return finish(q,i)

@lru_cache(1)
def lens():
    y,x=np.ogrid[:H,:W]
    return np.float32(np.hypot((x-W*.566)/W,(y-H*.48)/W))
def soft(img,amount):
    if amount<.015:return img
    thumb=cv2.resize(img,(W//5,H//5),interpolation=cv2.INTER_AREA)
    blur=cv2.GaussianBlur(thumb,(0,0),.3+3.78*amount)
    blur=cv2.resize(blur,(W,H),interpolation=cv2.INTER_CUBIC)
    return cv2.addWeighted(img,1.-amount,blur,amount,0.)
def melt(flower,church,t):
    # Daylight grows outwards from the bright stamens. A soft exposure
    # separates the two focal planes and prevents a second outline of the roof.
    q=smooth(t,108.96,110.88)
    if q<=.001:return flower
    if q>=.999:return church
    d=lens()
    transit=np.clip((q-.218*d)/.89,0.,1.)
    f=transit*transit*(3.-2.*transit)
    strength=4.*f*(1.-f)
    shine=(strength*(.46+.37*np.exp(-d*d*7.3)))[...,None]
    a=soft(flower,smooth(q,.0,.66))
    b=soft(church,1-smooth(q,.42,.965))
    exposure=cv2.blendLinear(a.astype('f4'),b.astype('f4'),1.-f,f)
    fill=np.array([56900.,62400.,65535.],np.float32)
    return np.uint16(np.clip(exposure+(fill-exposure)*shine+.5,0,65535))

def final_shot(first,end):
    scene=None
    for i in range(first,end):
        t=i/24.
        if t<108.96:
            q=bloom(i)
        else:
            if scene is None:scene=Morning()
            q=scene.picture(i)
            if t<110.88:q=melt(bloom(i),q,t)
            q=type_over_picture(q,i)
        yield i,q
