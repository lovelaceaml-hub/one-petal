"""Check coverage, archive integrity and continuity at both dissolves."""
import hashlib
import json
from zipfile import ZipFile

import cv2
import numpy as np

if __package__:
    from . import petal
else:
    import petal


def check():
    cv2.setNumThreads(1)
    for path,frames in [
        ('release', [*range(270,680), *range(2135,2251)]),
        ('travel', list(range(669,2146))),
    ]:
        with ZipFile(petal.ROOT/(path+'.zip')) as a:
            if a.namelist() != [f'{i:04d}.a8' for i in frames] or a.testzip() is not None:
                raise ValueError(('Film clock or ZIP checksum mismatch',path))
    if np.count_nonzero(petal.foreground(224,None)) or np.count_nonzero(petal.foreground(2251,None)):
        raise ValueError('Mask out of range')
    points=[]
    sha=hashlib.sha256()
    for i in range(petal.START,petal.STOP):
        a=petal.foreground(i,None)
        if a.dtype!=np.float32 or a.shape!=(1080,1920) or not (0<=a.min()<=a.max()<=1):
            raise ValueError(('Invalid coverage',i))
        if not a.max()>0 or (i<=250 and a.min()<1):
            raise ValueError(('Incorrect flower hold',i))
        x,y,w,h=cv2.boundingRect(np.uint8(a>0))
        sha.update(np.uint8(np.rint(a[y:y+h,x:x+w]*255)).tobytes())
        p=petal.crop(i)
        if p is None:
            if i>=270:raise ValueError(('Missing flight patch',i))
            continue
        x,y,b=p
        m=cv2.moments(b)
        if m['m00']<=0 or b.max()<100:
            raise ValueError(('Missing central coverage',i))
        if i>=346 and np.max(np.abs(a[y:y+b.shape[0],x:x+b.shape[1]]*255.-b))>.001:
            raise ValueError(('Wrong location',i))
        points.append((x+m['m10']/m['m00'], y+m['m01']/m['m00'],m['m00']/255.))
    a=np.asarray(points)
    speed=np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1)
    print(json.dumps(dict(frames=petal.STOP-petal.START,air=len(points),
        peak_speed_px=round(float(speed.max()),3), peak_frame=int(np.argmax(speed))+271,
        dissolves_px=[round(float(speed[i-271]),2) for i in (669,680,2135,2146)],
        min_area=round(float(a[:,2].min()),2),max_area=round(float(a[:,2].max()),2),
        digest=sha.hexdigest()),indent=2))


if __name__=='__main__':
    check()
