"""Heart picture clock. All intervals are half open, at 24 fps."""
import argparse
from pathlib import Path
import os, sys, time
import numpy as np
import cv2
from recut.picture import Reader, writer, reel, WD
from recut.look import finish, gate, ink, lettering, smooth
from recut import deliver
from recut.timing import FPS
CUTS=(0,666,768,948,984,1104,1200,1296,1368,1536,1692,1908,2004,2148,2352,2520,2736,3408,3528,3888)
SOUND=WD/'sound'/'heart-final.wav'


def last_light(img,i):
    # Carry the last point of the heart through the change of focus.
    # Both sides of the edit use the same optical centre and clock.
    if not 3360<i<3436:
        return img
    strength=smooth(i,3360.,3409.)**2*(1.-smooth(i,3409.,3436.))
    growth=smooth(i,3370.,3429.)
    spread=16.+111.*growth**2
    core=13.+21.*growth
    y,x=np.ogrid[-359.5:360.,-479.5:480.]
    xx=np.float32(x*x)
    yy=np.float32(y*y)
    r2=xx+yy
    halo=.142*np.exp(-r2/spread**2)+.13*np.exp(-r2/core**2)
    # A thin horizontal glint softens as the pollen resolves.
    glint=.18*np.exp(-xx/(24.+111.*growth)**2-yy/(1.3+2.*growth)**2)
    gain=(strength*(halo+glint))[...,None]*np.array([.53,.68,1.],np.float32)
    a=img[180:900,480:1440]
    a[:]=a+.5+(65535.-np.float32(a))*gain
    return img

def cosmic(r,i):
    x=finish(r(i),2016+(i-2736)*20/28)
    a=gate(i/24.,134.22,137.90,.68,.76)
    if a:
        ink(x,'God is love.',960,542,'light',79,a,track=.005,align='center',shadow=.82)
    return last_light(x,i)

def frames(a,b):
    r=None
    if b<=666 or (a>=2148 and b<=2736) or (a>=3408 and b<=3528):
        d=0 if b<=666 else (-720 if b<=2736 else -912)
        r=Reader(os.environ['DAY'])
        screen=None
        if a<2499 and b>2245:
            from heart.welcome import Screen
            screen=Screen()
        try:
            for i in range(a,b):
                j=i+d
                if j>=2615:
                    from recut.return_home import bloom
                    yield i,bloom(j)
                    continue
                q=r(j)
                yield i,last_light(screen.apply(j,q) if screen is not None else q,i)
        finally:
            if screen is not None:screen.close()
            r.close()
    elif a>=2736 and b<=3408:
        r=Reader(WD/'space/pullback.mkv',2736)
        try:
            for i in range(a,b):yield i,cosmic(r,i)
        finally:r.close()
    elif a>=3528:
        from heart.last import exit_scene
        yield from exit_scene(a,b)
    else:
        from heart.route import travel
        yield from travel(a,b)

def encode(a,b,threads):
    start=time.monotonic()
    assert a in CUTS and b in CUTS and a<b
    with writer(reel(a,b),b-a,threads) as pipe:
        num=0
        for i,img in frames(a,b):
            assert i==a+num and img.dtype==np.uint16 and img.shape==(1080,1920,3)
            pipe.write(np.ascontiguousarray(img))
            num+=1
            if num==1 or num%48==0 or i==b-1:
                print(i,'of',b,'seconds',round(time.monotonic()-start,1),flush=True)
        assert num==b-a
    deliver.check(reel(a,b),b-a,silent=True)

def join(path,a,b):
    deliver.CUTS=CUTS
    deliver.SOUND=SOUND
    deliver.master(path,a,b)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('step',choices=['join','encode'])
    p.add_argument('a',type=int)
    p.add_argument('b',type=int)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.step=='encode':
        sel=CUTS[CUTS.index(args.a):CUTS.index(args.b)+1]
        for a,b in zip(sel,sel[1:]):encode(a,b,args.threads)
    else:
        join(args.out,args.a,args.b)
