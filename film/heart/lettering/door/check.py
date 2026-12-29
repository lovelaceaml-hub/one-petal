"""Verify clock, opacity, entrance protection, motion and rendered edges."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile
import os
import json

import cv2
import numpy as np

if __package__:
    from .door import anchors, foreground, church, START, STOP, W, H, DEFAULT
    from .bake import frames
else:
    from door import anchors, foreground, church, START, STOP, W, H, DEFAULT
    from bake import frames


def edge_residual(bgr,a):
    # Select isolated red-channel transits of a single silhouette. The late
    # sky and white wall have higher red contrast than blue contrast.
    x = np.arange(525,1390)
    edge = np.argmax(a[:,x]>=.5,axis=0)
    ys = edge[:,None]+np.arange(-19,20)[None,:]
    raw = bgr[ys,x[:,None],2].astype('f4')
    cover = a[ys,x[:,None]]
    left,right = raw[:,:7],raw[:,-7:]
    ok = ((left.std(1)<8.) & (right.std(1)<10.) &
          (left.mean(1)-right.mean(1)>50.) &
          (cover[:,:7].max(1)<.02) & (cover[:,-7:].min(1)>.98))
    def root(f):
        cross = (f[:,:-1] < .5) & (f[:,1:]>=.5)
        index = cross.argmax(1)
        row = np.arange(len(index))
        u,v = f[row,index],f[row,index+1]
        return index+(.5-u)/np.maximum(v-u,.0001), np.count_nonzero(cross,axis=1)==1
    m,am = root(cover)
    p,pm = root((left.mean(1)[:,None]-raw)/np.maximum(1.,(left.mean(1)-right.mean(1))[:,None]))
    return (p-m)[ok&am&pm]


def stats(a):
    return dict(count=int(len(a)),median_abs_px=round(float(np.median(abs(a))),3),
                p90_abs_px=round(float(np.quantile(abs(a),.9)),3))


def check(c):
    with ZipFile(os.environ.get('ONE_PETAL_DOOR',DEFAULT)) as z:
        if z.testzip() is not None or len(z.namelist())!=223:
            raise ValueError('Bad archive')
    for f in (START-1,STOP):
        if np.count_nonzero(foreground(f,None)) or np.count_nonzero(church(f)) or anchors(f):
            raise ValueError('Clock extends beyond requested boundaries')
    rows = []
    previous = None
    for i,bgr in frames(c.movie):
        fg = foreground(i,bgr)
        roof = church(i)
        for plate in (fg,roof):
            if (plate.shape!=(H,W) or plate.dtype!=np.float32 or
                not (0<=plate.min()<plate.max()<=1.) or not np.isfinite(plate).all()):
                raise ValueError(('Mask shape or range',i))
        if np.any(roof>fg) or np.max(fg[:300])>0 or np.min(fg[800:])!=1.:
            raise ValueError(('Sky, building or ground not protected',i))
        points = anchors(i)
        required = {'door','roof','ridge','roof_left','roof_right','trees',
                    'west_door','east_door'}
        if set(points)!=required or not np.isfinite(list(points.values())).all():
            raise ValueError(('Incomplete control points',i))
        principal = np.array([points['door'],points['roof']])
        if previous is not None and np.max(np.linalg.norm(principal-previous,axis=1))>16.:
            raise ValueError(('Check camera clock',i))
        previous = principal
        x,y = np.int32(np.round(points['door']))
        if i>=2172 and fg[y,x]<.999:
            raise ValueError(('Lost entrance',i))
        if i>=2210:
            r = edge_residual(bgr,fg)
            if len(r)>=20:
                rows.append((i,r))
    parts = {}
    for a,b in ((2210,2226),(2226,2244)):
        valid = [r for f,r in rows if a<=f<b]
        if len(valid)<b-a-1:
            raise ValueError(('Insufficient edge contrast',a))
        item = stats(np.concatenate(valid))
        if item['median_abs_px']>1.5:
            raise ValueError(('Check edge registration',a))
        parts[str(a)] = dict(usable_frames=len(valid),**item)
    print(json.dumps(dict(frames=STOP-START,sections=parts),indent=2))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('movie',type=Path)
    check(parser.parse_args())
