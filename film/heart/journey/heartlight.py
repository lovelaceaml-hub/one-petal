"""Re-expose the central phrase from the original gravitational simulation.

Use from the private folder containing structures/webB.bin and matter.so.
The surrounding West pictures remain available on both sides. Only this
already fully formed volume needs to be exposed without the earlier text.
"""
import math
from pathlib import Path
from functools import lru_cache
import cv2
import numpy as np
from heart.space.flight_curve import logwidth, rate
from heart.space.heart_lens import Heart
from recut import look

COPY = 'God is love.'
START, END = 3221, 3313
MID, BASELINE, SIZE, TRACKING = 960, 542, 79, .005
LO, HI = (190,420),(826,1500)


@lru_cache(1)
def title():
    a,s,w,pad = look.lettering(COPY,'light',SIZE,TRACKING)
    x,y = round(MID-pad-w*.5),BASELINE-pad-SIZE
    inside = (slice(y,y+a.shape[0]),slice(x,x+a.shape[1]))
    return inside,a,s,w,pad


@lru_cache(1)
def lightfield():
    y,x = np.ogrid[LO[0]:HI[0],LO[1]:HI[1]]
    # A broad feather encloses the type without creating a rectangular shade.
    r = ((x+.5-MID)/251.)**2+((y+.5-518)/90.)**2
    return np.float32(np.exp(-.90*r) * np.clip((4.30-r)/1.24,0,1))


def paint(img, i):
    """Set the entire line in one still block. Light settles from left to right."""
    if i<START or i>=END:
        return img
    gate = look.gate(i,3221.,3312.,17.,19.)
    veil = look.gate(i,3221.,3312.,14.,18.)
    dst = img[LO[0]:HI[0], LO[1]:HI[1]]
    if veil:
        orig = dst.astype('f4')/65535.
        # Reduce distracting pinpoints in the reading area. The center stays
        # transparent enough to read as part of the moving volume.
        amount = lightfield()[:,:,None]*veil
        ambient = cv2.GaussianBlur(orig,(0,0),3.75)
        shade = np.float32([.041,.009,.021])
        dst[:] = np.clip(((orig-.27*amount*(orig-ambient))*(1-.40*amount)
                         +shade*amount)*65535.+.5,0,65535).astype('u2')
    if not gate:
        return img
    block,a,shadow,w,pad = title()
    y,x=np.ogrid[:a.shape[0],:a.shape[1]]
    u=(x+.5-pad)/w
    # The same typeface, tracking, point and baseline as the first print.
    # Soft warm light travels through the ink and resolves to ivory.
    age=np.clip((i-3222-u*4.25)/15.,0.,1.)
    opacity=age*age*(3.-2.*age)*(1-look.smooth(i,3293.,3312.))
    front=(i-3224.)/21.
    glint=np.exp(-np.square((u-front)/.26))*look.gate(i,3221.,3254.,10.,12.)
    bloom=cv2.GaussianBlur(a,(0,0),6.30)
    inside=img[block]
    orig=inside.astype('f4')/65535.
    gain=np.float32((.24+.66*glint)*bloom*opacity)
    raised=orig*(1.-np.float32(shadow*gate*.56)[:,:,None])
    raised+=(1.-raised)*gain[:,:,None]*np.float32([.44,.65,.92])
    color=np.float32([244,250,255])/255. - np.float32(glint[...,None])*np.float32([.215,.096,.006])
    ink=np.float32(a*opacity)[:,:,None]
    result=raised*(1.-ink)+ink*color
    inside[:]=np.uint16(np.clip(result,0.,1.)*65535.+.5)
    return img


def raw(camera,i):
    """The original Heart camera at full exposure, before lettering."""
    log=float(logwidth(i))
    if not START<=i<END or log<26.86:
        raise ValueError('Outside the pure heart interval')
    picture=camera.render(i,log,float(rate(i)*math.log(10)))
    if picture.dtype!=np.uint16 or picture.shape!=(1080,1920,3):
        raise ValueError('Bad 3D picture')
    return look.finish(np.ascontiguousarray(picture[:,:,::-1]),2016+(i-2736)*20/28)


def frame(camera,i,west):
    # Use the original graded print outside the words for the handoff.
    a=look.gate(i,START-1.,END,4.,5.)
    new=paint(raw(camera,i),i)
    if a<.99999:
        return cv2.addWeighted(new,a,west(i),1.-a,0.)
    return new


if __name__=='__main__':
    from recut.picture import Reader
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('master',type=Path)
    cli.add_argument('folder',type=Path)
    cli.add_argument('ids',nargs='+',type=int)
    args=cli.parse_args()
    camera=Heart(1920,1080)
    r=Reader(args.master)
    try:
        args.folder.mkdir(parents=True,exist_ok=True)
        for i in sorted(args.ids):
            img=frame(camera,i,r)
            old=r(i)
            region=np.abs(img.astype('f4')-old)/257.
            print(i, 'outside MAE',round(float(region[:240].mean()),3),
                  'inside',round(float(region[425:588,692:1228].mean()),3),flush=True)
            if not cv2.imwrite(str(args.folder/f'{i:05d}.png'),np.uint8(img//257)):
                raise RuntimeError(i)
    finally:r.close()
