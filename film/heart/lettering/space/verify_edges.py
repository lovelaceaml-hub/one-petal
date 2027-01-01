"""Measure optical edge residuals perpendicular to the returning blossom."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import cv2
import numpy as np

from verify import read
from space import foreground, FLOWER_START, FLOWER_STOP


def offset(i,plate):
    # Compare high-contrast outer-edge transitions over 24px normals.
    # Integrating their ramps tolerates soft focus and subpixel motion.
    a=foreground(i,plate)
    dim=cv2.resize(a[::2,::2],(960,540))
    zz,_=cv2.findContours(np.uint8(dim>.5),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    if not zz:
        return []
    ctr=max(zz,key=lambda c:cv2.contourArea(c))[:,0,:].astype(np.float32)*2.
    m=16
    der=np.roll(ctr,m,axis=0)-np.roll(ctr,-m,axis=0)
    x,y=ctr[::6,:].T
    ny,nx=der[::6,:].T
    ss=np.maximum(np.hypot(nx,ny),1.)
    nx,ny=nx/ss,-ny/ss
    good=(x>14)&(x<1906)&(y>14)&(y<1066)
    if not np.any(good):
        return []
    u=np.arange(-12,12.01,.25,dtype=np.float32)
    xx,yy=x[good,None]+u[None,:]*nx[good,None],y[good,None]+u[None,:]*ny[good,None]
    lens=cv2.remap(a,xx,yy,cv2.INTER_LINEAR)
    bgr=cv2.remap(plate,xx,yy,cv2.INTER_LINEAR).astype(np.float32)
    lo=bgr[:,:12].mean(1)
    hi=bgr[:,-12:].mean(1)
    axis=hi-lo
    spread=np.linalg.norm(axis,axis=1)
    axis /= np.maximum(spread[:,None],1)
    projected=((bgr-lo[:,None,:])*axis[:,None,:]).sum(2)
    picked=(spread>90)&(np.abs(lens[:,-5]-lens[:,5])>.985)
    if not np.any(picked):
        return []
    dir=np.where(lens[:,0]>.5,-1.,1.)
    # Positive residuals place the source rim beyond the projection.
    t0=u[0]+np.maximum(np.minimum(projected/np.maximum(spread[:,None],1.),1.),0.).sum(1)*.25
    t1=u[0]+np.where(dir[:,None]==1,lens,1.-lens).sum(1)*.25
    return ((t0-t1)*dir)[picked].tolist()

def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument('source',type=Path)
    args.add_argument('output',type=Path)
    a=args.parse_args()
    cv2.setNumThreads(1)
    rows=[]
    for i,plate in read(range(FLOWER_START,FLOWER_STOP),a.source):
        d=offset(i,plate)
        if len(d)>10:
            rows.append([i,len(d),np.median(d),np.median(np.abs(d)),
                         np.percentile(np.abs(d),90)])
    if not rows:
        raise ValueError('No measurable frames')
    with a.output.open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow(['frame','samples','signed_median','median_abs','p90_abs'])
        w.writerows(rows)
    arr=np.asarray(rows)
    print('%d measurable frames, %d normals. Median of frame medians %.3f px.' %
          (len(rows),arr[:,1].sum(),np.median(arr[:,3])))


if __name__ == '__main__':
    main()
