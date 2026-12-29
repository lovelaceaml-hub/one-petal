"""Visual comparison. Keep contact frames in the private work directory."""
from argparse import ArgumentParser
from pathlib import Path

from zipfile import ZipFile
from fractions import Fraction
import numpy as np
import cv2
import av

if __package__:
    from . import petal
else:
    import petal

cv2.setNumThreads(1)

def selected(path,ids):
    with av.open(str(path)) as m:
        st=m.streams.video[0]
        st.codec_context.thread_count=1
        last=-99
        for i in ids:
            pts=round(Fraction(i,24)/st.time_base)
            if i<=last or i-last>=45:
                m.seek(pts,stream=st)
                frames=m.decode(st)
            fr=next(k for k in frames if k.pts>=pts)
            if fr.pts!=pts:raise ValueError(i)
            yield i, fr.reformat(format='bgr24',src_colorspace='ITU709').to_ndarray()
            last=i

def piece(i,src,raw):
    if src:
        return petal._read(src,i)
    if raw:
        return petal.crop(i)
    return None

def render(c):
    if c.frames:
        ids = c.frames
    elif c.source:
        with ZipFile(petal.ROOT / (c.source+'.zip')) as archive:
            ids = sorted(int(n[:4]) for n in archive.namelist())[::c.stride]
    else:
        ids = [270, 274, 285, 309, 407, 515, 680, 827, 1021, 1228,
               1460, 1620, 1680, 1818, 2024, 2135, 2146, 2190, 2240]
    if c.crop and not c.source and (min(ids)<270 or max(ids)>2250):
        raise ValueError('The flight crop runs from 270 through 2250.')
    rows=[]
    for i,im in selected(c.movie,ids):
        if c.source or c.crop:
            x,y,a=piece(i,c.source,c.crop)
            h,w=a.shape
            off=round(max(w,h)*.1)+5
            r=min(1080,max(w,h)+off*2)
            x0=max(0,min(1920-r,int(x+w/2.-r/2)))
            y0=max(0,min(1080-r,int(y+h/2.-r/2)))
            first=im[y0:y0+r,x0:x0+r].copy()
            m=np.zeros(first.shape[:2],'u1')
            m[y-y0:y-y0+h,x-x0:x-x0+w]=a
        else:
            m=np.uint8(petal.foreground(i,im)*255+.5)
            first=im
        q=cv2.resize(first,(c.width,round(first.shape[0]*c.width/first.shape[1])),interpolation=cv2.INTER_AREA)
        a=cv2.resize(m,(q.shape[1],q.shape[0]),interpolation=cv2.INTER_AREA)
        n=cv2.findContours(np.uint8(a>=128),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]
        cv2.drawContours(q,n,-1,(80,255,60),1,lineType=cv2.LINE_AA)
        cv2.putText(q,str(i),(2,17),cv2.FONT_HERSHEY_SIMPLEX,.47,(30,50,20),3,cv2.LINE_AA)
        cv2.putText(q,str(i),(2,17),cv2.FONT_HERSHEY_SIMPLEX,.47,(255,255,255),1,cv2.LINE_AA)
        rows.append(q)
    while len(rows)%c.cols:rows.append(np.zeros_like(rows[-1]))
    table=np.vstack([np.hstack(rows[j:j+c.cols]) for j in range(0,len(rows),c.cols)])
    if not cv2.imwrite(str(c.output),table,[cv2.IMWRITE_JPEG_QUALITY,96]):
        raise OSError('Could not write private sample sheet')

if __name__=='__main__':
    cli=ArgumentParser()
    cli.add_argument('movie',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--source',choices=['travel','release'])
    cli.add_argument('--frames',nargs='+',type=int)
    cli.add_argument('--stride',type=int,default=48)
    cli.add_argument('--width',type=int,default=190)
    cli.add_argument('--cols',type=int,default=5)
    cli.add_argument('--crop',action='store_true')
    render(cli.parse_args())
