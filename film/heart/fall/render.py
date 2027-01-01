"""Render the separate blossom and ledge as scene-referred, covered pixels."""
from argparse import ArgumentParser
from pathlib import Path
from functools import lru_cache
import time
import math
import cv2
import numpy as np
from scipy.stats import qmc

if __package__:
    from . import flight, bake
else:
    import flight
    import bake
from bloom.film import film

cv2.setNumThreads(1)
WD=flight.ROOT


@lru_cache(16)
def sampler(n):
    """A time-stratified shutter with low discrepancy lens and sun samples."""
    tiles=[]
    for j in range(64):
        s=qmc.Sobol(7,seed=11178+j).random_base2(math.ceil(math.log2(n)))[:n]
        s=s[np.argsort(s[:,2])]
        s[:,2]=(np.arange(n)+.5)/n
        for a,b in ((3,4),(5,6)):
            radius=np.sqrt(s[:,a])
            angle=s[:,b]*(2*np.pi)
            s[:,a]=radius*np.cos(angle)
            s[:,b]=radius*np.sin(angle)
        tiles.append(s)
    return np.ascontiguousarray(tiles,'f4')


def box(p,w,h):
    """Conservative projection of the deformed hull and top of the ledge."""
    v=flight.support()[3]
    q=flight.project(p,v)
    pad=.016
    x0,y0=np.maximum(0.,np.min(q,0)-pad)
    x1,y1=np.minimum(1.,np.max(q,0)+pad)
    if p['height']<87.:
        lower=np.array([[-140.,-9.4,0.],[93.,74.5,0.]])
        bound=flight.project(p,(lower-p['shift'])@p['rot'])
        edge=np.min(bound[:,1])-.030
        if edge<1.:
            x0=0.
            x1=y1=1.
            y0=max(0.,min(y0,edge))
    return (int(w*x0),int(h*y0),math.ceil(w*x1),math.ceil(h*y1))


class Renderer:
    def __init__(self,w=1920,threads=1):
        self.w=w
        self.h=w*9//16
        self.obj=bake.Object(threads)
        self.stone=np.load(WD/'stone.npy',mmap_mode='r')
        self.lamp=np.load(WD/'lamp.npy',mmap_mode='r')
        self.threads=threads

    def frame(self,i,n):
        w,h=self.w,self.h
        t=i/flight.FPS
        p=flight.profile(t)
        x,y,r,b=box(p,w,h)
        frame=np.zeros((b-y,r-x,4),'f4')
        samples=sampler(n)
        paths=np.stack([flight.packed(flight.profile(t+(s-.5)*.50/24))
                        for s in samples[0,:,2].astype(float)])
        self.obj.lib.trace(self.obj.ptr,w,h,x,y,r,b,paths.ctypes.data,
                           self.stone.ctypes.data,self.lamp.ctypes.data,samples.ctypes.data,n,
                           frame.ctypes.data,self.threads)
        assert np.all(np.isfinite(frame))
        return frame,x,y

    def close(self):
        self.obj.close()


def toned(frame,x,y,w,h,i):
    a=frame[...,3]
    p=flight.profile(i/24)
    color=frame[...,:3]/np.maximum(a[...,None],1.e-6)
    lamp=.28-.06*p['sun']
    q=film(color,lamp)
    rgb=q[...,::-1]*a[...,None]
    dst=np.zeros((h,w,4),'u2')
    win=dst[y:y+len(a),x:x+a.shape[1]]
    win[:,:,:3]=np.uint16(np.clip(65535.*rgb+.5,0.,65535.))
    win[:,:,3]=np.uint16(65535.*a+.5)
    return dst


def save(img,folder,i):
    name=folder/('%05d.png'%i)
    tmp=name.with_suffix('.part.png')
    if not cv2.imwrite(str(tmp),img,[cv2.IMWRITE_PNG_COMPRESSION,2]):
        raise OSError(name)
    tmp.replace(name)
    return name.stat().st_size


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--size',type=int,default=1920)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--frames',type=int,nargs='+')
    p.add_argument('--first',type=int,default=flight.FIRST)
    p.add_argument('--end',type=int,default=flight.END)
    p.add_argument('--step',type=int,default=1)
    p.add_argument('--samples',type=int,default=24)
    p.add_argument('--folder',type=Path,default=WD/'plates')
    p.add_argument('--replace',action='store_true')
    args=p.parse_args()
    if min(args.samples,args.threads,args.step)<1 or args.size<64 or args.size%16:
        p.error('Use positive counts and a width divisible by sixteen')
    folder=args.folder
    folder.mkdir(parents=True,exist_ok=True)
    fs=args.frames or list(range(args.first,args.end,args.step))
    assert min(fs)>=flight.FIRST and max(fs)<flight.END
    if not args.replace:
        fs=[i for i in fs if not (folder/('%05d.png'%i)).exists()]
    if not fs:
        return
    flight.support()
    start=time.monotonic()
    engine=Renderer(args.size,args.threads)
    print('ready',round(time.monotonic()-start,3),flush=True)
    for i in fs:
        t=time.monotonic()
        cpu=time.process_time()
        frame,x,y=engine.frame(i,args.samples)
        rgba=toned(frame,x,y,engine.w,engine.h,i)
        size=save(rgba,folder,i)
        print('%d   %d x %d   wall %.2f cpu %.2f   %d'%
              (i,frame.shape[1],frame.shape[0],time.monotonic()-t,
               time.process_time()-cpu,size),flush=True)
    engine.close()
    print('rendered',len(fs),round(time.monotonic()-start,1),'s',flush=True)


if __name__=='__main__':
    main()
