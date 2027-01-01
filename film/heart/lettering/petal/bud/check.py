"""Measure how far isolated blossom transitions sit from the lens coverage."""
from argparse import ArgumentParser
from pathlib import Path

import cv2
import numpy as np
from petal.sample import selected
from petal import foreground

if __package__:
    from .bud import flora,FIRST,STOP,_read,_mask
else:
    from bud import flora,FIRST,STOP,_read,_mask

cv2.setNumThreads(1)


def probe(i,bgr,m,hero):
    contour = np.uint8(m>=.5)
    inner = cv2.erode(contour,np.ones((3,3),'u1'))
    y,x = np.where((contour-inner)>0)
    keep=(x>40)&(x<1879)&(y>40)&(y<1039)
    y,x=y[keep][::3],x[keep][::3]
    if not len(x):
        return np.empty((0,4),'f4')
    t = cv2.GaussianBlur(m,(9,9),1.65)
    gx = cv2.Sobel(t,-1,1,0)[y,x]
    gy = cv2.Sobel(t,-1,0,1)[y,x]
    amp = np.maximum(np.hypot(gx,gy),1e-6)
    dist = float(np.interp(i,[275,290,304,318,331],[35.,31.,21.,11.,6.]))
    u = np.linspace(-dist,dist,81,dtype='f4')[None,:]
    X,Y = np.float32(x[:,None]+u*(gx/amp)[:,None]),np.float32(y[:,None]+u*(gy/amp)[:,None])
    coverage = cv2.remap(m,X,Y,cv2.INTER_LINEAR)
    exclude = cv2.remap(hero,X,Y,cv2.INTER_LINEAR)
    color = cv2.remap(bgr,X,Y,cv2.INTER_LINEAR).astype('f4')
    field,object_=color[:,:10],color[:,-10:]
    p,q=field.mean(1),object_.mean(1)
    contrast=((q-p)**2).sum(1)
    bright = (((color-p[:,None])*(q-p)[:,None]).sum(2)/np.maximum(contrast[:,None],.01))
    def root(v):
        is_cross=(v[:,:-1]<.5)&(v[:,1:]>=.5)
        j=is_cross.argmax(1)
        a=np.arange(len(j))
        start=v[a,j]
        return (j+(.5-start)/np.maximum(v[a,j+1]-start,.0001)-40.)*(dist/40.),is_cross.sum(1)==1
    a,ok1 = root(coverage)
    b,ok2 = root(bright)
    ok=(contrast>94.**2)&(exclude.max(1)<.02)&(coverage[:,:10].mean(1)<.015)
    ok&=(coverage[:,-10:].mean(1)>.985)&(np.sum(np.var(field,axis=1),1)<16**2)
    ok&=(np.sum(np.var(object_,axis=1),1)<16**2)&ok1&ok2
    at=np.clip(40.+40.*b/dist,0.,80.)
    k=at.astype('i4').clip(0,79)
    idx=np.arange(len(k))
    level=coverage[idx,k]*(k+1.-at)+coverage[idx,k+1]*(at-k)
    return np.column_stack(((a-b)[ok],(q[:,2]-p[:,2])[ok],i*np.ones(ok.sum()),level[ok]))


def check(master,cache_path=None,proof=None):
    views=[]
    observe=(282,285,288,291,294,297,299,303,307,310,314,318)
    test = _read(cache_path) if cache_path is not None else None
    frames = sorted(int(n[1:]) for n in test if n.startswith('a')) if test else range(FIRST,STOP)
    if np.any(flora(FIRST-1,None)) or np.any(flora(STOP,None)):
        raise ValueError('Exposure outside branch range')
    samples = []
    for i,q in selected(master,frames):
        primary = foreground(i,q)
        m = _mask(i,test) if test else flora(i,q)
        if m.shape!=(1080,1920) or m.dtype!=np.float32 or not 0<=m.min()<=m.max()<=1:
            raise ValueError(('Invalid coverage',i))
        if not test and 281<=i<=324 and m.max()<.8:
            raise ValueError(('Empty blossom in middle of range',i))
        if 281<=i<=324:
            samples.append(probe(i,q,m,primary))
        if proof and i in observe:
            contour=cv2.findContours(np.uint8(m>.5),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]
            view=q.copy()
            cv2.drawContours(view,contour,-1,(45,246,12),2,cv2.LINE_AA)
            y=80 if i<292 else 160
            x=0 if i<303 else 260
            field=view[y:y+740,x:x+1380]
            sheet=cv2.resize(field,(650,349),interpolation=cv2.INTER_AREA)
            cv2.putText(sheet,str(i),(5,19),0,.65,(0,0,0),3,cv2.LINE_AA)
            cv2.putText(sheet,str(i),(5,19),0,.65,(238,240,255),1,cv2.LINE_AA)
            views.append(sheet)
    if proof:
        panels=np.vstack([np.hstack(views[j:j+2]) for j in range(0,len(views),2)])
        if not cv2.imwrite(str(proof),panels):
            raise OSError('Unable to save private contour proof')
    pts=np.vstack(samples)
    print('Masks',len(frames))
    for start,stop in ((281,292),(292,304),(304,314),(314,325),(281,325)):
        for name,key in (('all',True),('bright',pts[:,1]>0),('dark',pts[:,1]<0)):
            ok=(pts[:,2]>=start)&(pts[:,2]<stop)&key
            rows=pts[ok,0]
            if len(rows):
                print(start,stop,name,len(rows),round(float(np.median(rows)),3),
                      np.percentile(np.abs(rows),[50,90]).round(3).tolist(),
                      round(float(np.median(pts[ok,3])),3))


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('master',type=Path)
    args.add_argument('--probe',type=Path)
    args.add_argument('--proof',type=Path)
    cfg=args.parse_args()
    check(cfg.master,cfg.probe,cfg.proof)
