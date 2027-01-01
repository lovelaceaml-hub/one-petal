"""Bright clear edge diagnostic against a supplied full-resolution film.

At each contour point sample along the normalized alpha gradient. Reject the
point if the ends cross another edge or show too little contrast. Compare the
half-colour and half-opacity positions along the remaining transects.
"""
from argparse import ArgumentParser
import json
from pathlib import Path

import cv2
import numpy as np

if __package__:
    from .petal import crop
    from .sample import selected
else:
    from petal import crop
    from sample import selected


def probe(bgr,piece):
    x,y,a=piece
    d=17
    h,w=a.shape
    if min(x,y,1920-x-w,1080-y-h)<d:
        return np.empty((0,4))
    pic=bgr[y-d:y+h+d,x-d:x+w+d]
    alpha=np.pad(a.astype('f4')/255.,d)
    q=cv2.GaussianBlur(alpha,(7,7),1.4)
    dy,dx=np.gradient(q)
    inside=np.uint8(alpha>=.5)
    y,x=np.nonzero(inside-cv2.erode(inside,np.ones((3,3),'u1')))
    nx,ny=dx[y,x],dy[y,x]
    mag=np.maximum(np.hypot(nx,ny),.001)
    nx/=mag
    ny/=mag
    steps=np.arange(-12,12.25,.5,'f4')[None,:]
    tx=np.float32(x[:,None]+nx[:,None]*steps)
    ty=np.float32(y[:,None]+ny[:,None]*steps)
    fp=cv2.remap(alpha,tx,ty,cv2.INTER_LINEAR)
    rgb=cv2.remap(pic.astype('f4'),tx,ty,cv2.INTER_LINEAR)
    base,tip=rgb[:,:10],rgb[:,-10:]
    dark=base.mean(axis=1)
    delta=tip.mean(axis=1)-dark
    contrast=(delta**2).sum(1)
    field=((rgb-dark[:,None])*delta[:,None]).sum(axis=2)/np.maximum(contrast[:,None],1.)
    usable=(contrast>67**2)&(np.sum(np.var(base,axis=1),1)<16**2)&(np.sum(np.var(tip,axis=1),1)<16**2)&(np.mean(fp[:,:10],1)<.005)&(np.mean(fp[:,-10:],1)>.995)
    def cross(field):
        crossings=(field[:,:-1]<.5)&(field[:,1:]>=.5)
        p=crossings.argmax(1)
        r=np.arange(len(p))
        u=field[r,p]
        return p + (.5-u)/np.maximum(field[r,p+1]-u,.001),np.count_nonzero(crossings,axis=1)==1
    ac,s1=cross(fp)
    fc,s2=cross(field)
    ok=usable&s1&s2
    return np.stack(((ac-fc)*.5,nx,ny,np.sqrt(contrast)),axis=-1)[ok]


def report(movie,step):
    rows={}
    for i,bgr in selected(movie,range(270,2251,step)):
        pts=probe(bgr,crop(i))
        if len(pts)<20:
            continue
        rows[i]=pts
    print('Statistics for accepted isolated contours. Distances are pixels.')
    stats=[]
    for lo,hi in ((270,309),(309,669),(669,1296),(1296,1997),(1997,2146),(2146,2251)):
        r=[v for i,v in rows.items() if lo<=i<hi]
        if not r:
            continue
        pts=np.concatenate(r,axis=0)
        d=pts[:,0]
        dx=pts[:,1]
        dy=pts[:,2]
        item=dict(start=lo,stop=hi,count=len(d),accepted=len(r),
                  signed=round(float(np.median(d)),3),
                  median=round(float(np.median(abs(d))),3),p90=round(float(np.quantile(abs(d),.90)),3))
        print(item, flush=True)
        print('directional fit',np.round(np.linalg.lstsq(np.column_stack((np.ones(len(d)),dx,dy)),d,rcond=None)[0],3))
        stats.append(item)
    worst=sorted(((float(np.median(abs(a[:,0]))),i,len(a)) for i,a in rows.items()), reverse=True)
    print('largest per-frame residuals',[(i,round(m,3),n) for m,i,n in worst[:12]])
    return stats


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('movie',type=Path)
    parser.add_argument('--step',type=int,default=1)
    parser.add_argument('--report',type=Path)
    opts=parser.parse_args()
    result=report(opts.movie,opts.step)
    if opts.report:
        with opts.report.open('x',encoding='utf8') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
