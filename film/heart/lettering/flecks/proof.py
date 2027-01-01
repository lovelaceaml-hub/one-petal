"""Temporary flat-face study with optional foreground masks and a master plate."""
from argparse import ArgumentParser
import math
import time
from fractions import Fraction
from pathlib import Path
import av
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if __package__:
    from . import scatter
else:
    from flecks import scatter

if __package__ and "." in __package__:
    from ..delivery.pixels import read_rgb
else:
    from delivery.pixels import read_rgb

TITLES = {'sand':('DESERTS',856,906), 'wind':('LOVE',528,557), 'star':('STAR',2792,2832)}


def plane(font, kind, p):
    q = ImageFont.truetype(str(font), 590)
    q.set_variation_by_axes([750])
    title = TITLES[kind][0]
    x,y,r,b = q.getbbox(title)
    tile = Image.new('L',(r-x,b-y))
    ImageDraw.Draw(tile).text((-x,-y),title,font=q,fill=255)
    matte = np.array(tile,dtype=np.float32)/255.
    if kind=='sand':
        w,x,y,r = 1480+480*p,986-306*p,318-86*p,0.
        start,end=(109,161,212),(189,221,249)
    elif kind=='star':
        w,x,y,r = 1160-493*p,968,515,0.
        start,end=(252,221,193),(251,242,250)
    else:
        w,x,y,r = 809-252*p,1060-260*p,647-185*p,14-8*p
        start,end=(205,211,245),(231,239,250)
    h = w * matte.shape[0] / matte.shape[1]
    M=cv2.getRotationMatrix2D((matte.shape[1]*.5,matte.shape[0]*.5),r,w/matte.shape[1])
    M[:,2]+=np.array([x-matte.shape[1]*.5,y-matte.shape[0]*.5])
    m=cv2.warpAffine(matte,M,(1920,1080),flags=cv2.INTER_LINEAR)
    out=np.empty((1080,1920,4),np.float32)
    gradient=(np.clip((np.arange(1080,dtype='f')-y)/h+.5,0.,1.))[:,None]
    ramp=np.float32(end)+np.float32(np.subtract(start,end))*gradient
    out[:,:,:3]=m[:,:,None]*ramp[:,None,:]
    out[:,:,3]=m
    left=w*.52+h*abs(math.sin(math.radians(r)))*.5
    top=h*.53+w*abs(math.sin(math.radians(r)))*.5
    return out,(x-left,y-top,x+left,y+top)


def make(master,face,folder,kind,sequence=False,occlusion=False,restore=False):
    if occlusion:
        if __package__ and "." in __package__:
            from .. import petal, east
        else:
            import petal, east
    if restore and kind=='wind':
        if __package__ and "." in __package__:
            from .. import clean
        else:
            import clean
    _,f0,f1=TITLES[kind]
    folder.mkdir(parents=True,exist_ok=True)
    if any(folder.glob(kind+"*")):
        raise FileExistsError("Use a fresh location for the material study.")
    clip=av.open(str(master));s=clip.streams.video[0];s.cctx.thread_count=1
    clip.seek(round(Fraction(f0,24)/s.time_base),stream=s)
    ids=[f0+int(round((f1-f0)*p)) for p in [.06,.245,.36,.46,.57,.69,.79,.91]]
    if sequence:
        writer=cv2.VideoWriter(str(folder/(kind+'.mp4')),cv2.VideoWriter_fourcc(*'mp4v'),24,(1280,720))
        if not writer.isOpened():
            raise RuntimeError('Unable to create motion study')
    rows=[]
    times=[]
    for frame in clip.decode(s):
        i=round(frame.pts*24*s.time_base)
        if i>f1: break
        if i<f0 or (not sequence and i not in ids):continue
        p=(i-f0)/(f1-f0)
        bgr=read_rgb(frame,'u8')
        if restore and kind=='wind':
            bgr=clean.restore(i,bgr)
        w,box=plane(face,kind,p)
        t=time.perf_counter()
        layer=scatter(i,w,p,kind,box)
        if 0.<p<1.: times.append(time.perf_counter()-t)
        if occlusion:
            if kind=='sand':
                layer*=1.-east.foreground(i,bgr)[:,:,None]
            if kind!='star':
                layer*=1.-petal.foreground(i,bgr)[:,:,None]
        out=np.uint8(np.clip((1.-layer[:,:,3,None])*bgr+layer[:,:,:3]+.5,0.,255.))
        if i in ids:
            if ids.index(i) in (2,3,5):
                cv2.imwrite(str(folder/(f'{kind}-{i}.jpg')),out,[cv2.IMWRITE_JPEG_QUALITY,97])
            tiny=cv2.resize(out,(546,307),interpolation=cv2.INTER_AREA)
            cv2.putText(tiny,str(i),(8,298),0,.51,(0,0,0),3,16)
            cv2.putText(tiny,str(i),(8,298),0,.51,(255,255,255),1,16)
            rows.append(tiny)
        if sequence:writer.write(cv2.resize(out,(1280,720),interpolation=cv2.INTER_AREA))
    if sequence:
        writer.release()
        with av.open(str(folder/(kind+'.mp4'))) as check:
            check.streams.video[0].cctx.thread_count=1
            length=sum(1 for frame in check.decode(video=0))
        if length!=f1-f0+1:
            raise ValueError('Incomplete motion study')
    if len(rows)!=len(ids):raise ValueError('Incomplete proof frames.')
    clip.close()
    sheet=np.concatenate([np.concatenate(rows[j:j+2],axis=1) for j in range(0,len(rows),2)])
    cv2.imwrite(str(folder/(kind+'.jpg')),sheet,[cv2.IMWRITE_JPEG_QUALITY,96])
    print(kind,len(times),np.quantile(times[1:],[.5,.95,1.]),'wall seconds after cache',flush=True)


if __name__=='__main__':
    cv2.setNumThreads(1)
    cli=ArgumentParser()
    for q in ('master','face','folder'):cli.add_argument(q,type=Path)
    cli.add_argument('--kinds',nargs='+',choices=list(TITLES),default=['sand','star'])
    cli.add_argument('--occlusion',action='store_true')
    cli.add_argument('--sequence',action='store_true')
    cli.add_argument('--restore',action='store_true',help='Use the private restoration tiles for LOVE')
    a=vars(cli.parse_args())
    for name in a.pop('kinds'):
        make(kind=name,**a)
