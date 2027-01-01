"""Calibration tests and optional comparisons against held-out path traces."""
import argparse
import json

import cv2
import numpy as np

from heart import reproject as rp
from heart.measures import camera


def shutter():
    """Measure exposure centroid, width and energy on a translating point light."""
    h,w=32,256
    line=np.zeros((h,w,3),'u1')
    line[:,w//2]=255
    z=np.full((h,w),12290,'<u2')  # plane one metre from the lens
    track=np.empty((h,w),'f')
    ray=np.eye(3,4,dtype='f')
    angle,source=rp.SHUTTER['wall'],rp.NATIVE['wall']
    half=.5*np.sqrt(angle**2-source**2)/360
    x=np.arange(w)-w//2
    checks=[]
    for speed in (0,5,15,25,30,40,50,80,120,250,600):
        ends=np.stack([ray,ray])
        ends[:,0,3]=[-speed*half,speed*half]
        image,_=rp._kernel(z,z,[line],[z],ray,0.,False,ends,track)
        light=(image[h//2,:,0].astype(float)/255.)**2
        total=light.sum()
        center=light@x/total
        span=np.sqrt(12*light@(x*x)/total)
        raw=2*half*speed
        length=raw/(1+(raw/rp.MAX_STROKE)**4)**.25
        if (np.max(np.abs(track-length))>.0001 or abs(center)>.001
                or abs(total-1)>.02 or abs(span-length)>.35):
            raise AssertionError((speed,length,span,center,total))
        checks.append([speed,round(float(length),3),round(float(span),3)])
    return checks


def schedule():
    counts={}
    for scene,(first,end) in rp.LIMITS.items():
        seq=rp.CADENCE[scene]
        assert tuple(sorted(set(seq)))==seq
        assert (seq[0],seq[-1])==(first,end-1)
        for i in range(first,end):
            pair=rp.bracket(scene,i)
            assert pair==(i,) or (pair[0]<i<pair[1] and pair[1]-pair[0]<=3)
            assert len(rp.required(scene,i))==(5 if len(pair)==2 else 1 if scene=='paris' else 2)
        counts[scene]=dict(native=len(seq),total=end-first)
    return counts


def gray(image):
    assert image.shape==(rp.H,rp.W,3) and image.dtype==np.uint8
    assert image.flags.c_contiguous and image.flags.writeable
    return cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)


def holdout(scene,i,r):
    """Deny the synthesizer the middle exposure and all auxiliary views."""
    target,_=rp.probe(scene,i,anchors=(i,),shutter=0)
    test,stats=rp.probe(scene,i,anchors=(i-r,i+r),shutter=0,auxiliary=False)
    pair=[rp._read(rp.plate(scene,j),rp._png) for j in (i-r,i+r)]
    baseline=cv2.addWeighted(pair[0],.5,pair[1],.5,0)

    def errors(image):
        d=cv2.absdiff(gray(image),gray(target))
        return dict(mae=round(float(d.mean()),4),psnr=round(cv2.PSNR(target,image),3),
                    p99=int(np.percentile(d,99)),over35=int(np.sum(d>35)))

    return dict(view=stats,estimated=errors(test),unaligned=errors(baseline))


def residual(scene,i,previous,current):
    """Track visible samples from i to i-1 independently with the world camera."""
    y,x=np.mgrid[20:rp.H-20:3,20:rp.W-20:3]
    a,za=previous
    b,zb=current
    depth=zb[y,x].astype(float)
    inv=np.where(depth==0,0.,np.exp2((12290.-depth)/3200))
    origin,basis,hfov=camera(scene,i/24)
    other,rows,width=camera(scene,(i-1)/24)
    u=(x-(rp.W-1)*.5).ravel()
    v=(y-(rp.H-1)*.5).ravel()
    pix=2*np.tan(np.deg2rad(hfov/2))/rp.W
    ray=basis.T@np.array([pix*u,-pix*v,-np.ones_like(u)])
    pos=rows@(ray+(origin-other)[:,None]*inv.ravel())
    exact=np.array([-1.,1.])[:,None]*(rp.W*.5/np.tan(np.deg2rad(width/2)))*pos[:2]/pos[2]
    estimate=rp.transfer(scene,i,i-1)@np.stack([u,v,np.ones_like(u),inv.ravel()])
    sx=(exact[0]+(rp.W-1)*.5).reshape(x.shape).astype('f')
    sy=(exact[1]+(rp.H-1)*.5).reshape(y.shape).astype('f')
    inside=(sx>1)&(sx<rp.W-2)&(sy>1)&(sy<rp.H-2)&(-pos[2].reshape(x.shape)>.025)
    z=cv2.remap(za,sx,sy,cv2.INTER_NEAREST)
    observed=np.where(z==0,0.,np.exp2((12290.-z)/3200))
    wanted=inv/(-pos[2].reshape(y.shape))
    visible=inside&(np.abs(observed-wanted)<.02*(wanted+.00001))
    mismatch=np.abs(exact-estimate[:2]/estimate[2])[:,visible.ravel()].max()
    if mismatch>.002:
        raise AssertionError((scene,i,mismatch))
    warped=cv2.remap(a,sx,sy,cv2.INTER_LINEAR)
    return [float(cv2.absdiff(warped,b[y,x])[visible].mean()),
            float(cv2.absdiff(a[y,x],b[y,x])[visible].mean()),float(mismatch)]


def sequence(scene,start,last):
    def read(i):
        return gray(rp.view(scene,i)),rp._read(rp.depth(scene,i),rp._z)

    if start>=last:
        raise ValueError('Expected at least two consecutive frames')
    values=[]
    a=read(start)
    for i in range(start+1,last+1):
        b=read(i)
        values.append(residual(scene,i,a,b))
        a=b
    motion,still,errors=np.array(values).T
    return dict(scene=scene,start=start,end=last,tracked=round(float(motion.mean()),4),
                still=round(float(still.mean()),4),max_pixel_error=round(float(errors.max()),7))


def main():
    cv2.setNumThreads(1)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--holdout',nargs=3,action='append',metavar=('SET','FRAME','RADIUS'))
    parser.add_argument('--sequence',nargs=3,action='append',metavar=('SET','FIRST','LAST'))
    args=parser.parse_args()
    print(json.dumps(dict(schedule=schedule(),exposure=shutter())),flush=True)
    for name,i,r in args.holdout or ():
        print(json.dumps(holdout(name,int(i),int(r))),flush=True)
        rp.clear()
    for name,i,j in args.sequence or ():
        print(json.dumps(sequence(name,int(i),int(j))),flush=True)
        rp.clear()


if __name__=='__main__':
    main()
