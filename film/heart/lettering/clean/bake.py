"""Build private restoration tiles from the two camera versions and pigment crops."""
from functools import lru_cache
from pathlib import Path
import argparse
import subprocess
import zipfile

import av
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import spec
from recut import look

if __package__:
    from .clean import BOX, WINDOWS
    from .pigment import ORIGIN
else:
    from clean import BOX, WINDOWS
    from pigment import ORIGIN

cv2.setNumThreads(1)
X,Y,W,H=BOX
ROI=np.s_[Y:Y+H,X:X+W]
PX,PY,PW,PH=ORIGIN
SUB=np.s_[PY-Y:PY-Y+PH,PX-X:PX-X+PW]
WHITE=np.float32([244,250,255])
def u8(q):
    return np.clip(q+.5,0,255).astype('u1')
def frames(path,start,end):
    with av.open(str(path)) as m:
        st=m.streams.video[0]
        st.codec_context.thread_count=1
        m.seek(int(start/24/st.time_base),stream=st)
        expected=start
        for frame in m.decode(st):
            i=round(frame.time * 24)
            if i<start:
                continue
            if i>=end:
                break
            if i!=expected:
                raise RuntimeError(f'Discontinuity at frame {i}, expected {expected}')
            expected+=1
            yield i,frame.reformat(format='bgr48le',src_colorspace='ITU709',interpolation='BICUBIC').to_ndarray()
        if expected!=end:
            raise RuntimeError(f'Missing frames at {expected}')

@lru_cache(2)
def print_layers(opening):
    if opening:
        image=Image.new('L',(W*2,H*2))
        ImageDraw.Draw(image).text(((960-X)*2,(.83*1080-Y)*2),spec.TEXT[0][3],
                   255,font=look.font('light',152),anchor='ms')
        image=image.resize((W,H),Image.Resampling.LANCZOS)
        a=np.asarray(image,'f4')/255
        blur=lambda k: np.asarray(image.filter(ImageFilter.GaussianBlur(k)),'f4')/255
        sh=np.minimum(1.,blur(26)*2.4+blur(5)*.9)*.55
    else:
        ink,shadow,width,pad=look.lettering(spec.TEXT[2][3],'light',81)
        dx=round(960-width*.5-pad)-X
        dy=893-81-pad-Y
        h=min(H-dy,ink.shape[0])
        r=np.s_[dy:dy+h,dx:dx+ink.shape[1]]
        a=np.zeros((H,W),'f4')
        sh=a.copy()
        a[r]=ink[:h]
        sh[r]=shadow[:h]*.59
    return a,sh

def opacity(i):
    t=i/24
    if i<309:
        a=float(spec.smooth(t,.2,.55)*(1-spec.smooth(t,3.15,3.6)))
        return a if a>.002 else 0.
    a=look.gate(t,20.04,23.46)
    return a if a>.0001 else 0.

def mask(i):
    a,sh=print_layers(i<309)
    k=opacity(i)
    return a*k,sh*k

def blur(q,n):
    return cv2.GaussianBlur(q,(0,0),n)

def gray(q):
    return q[:,:,0]*.0722+q[:,:,1]*.7152+q[:,:,2]*.2126

def band(a,n):
    return cv2.dilate(a,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*n+1,2*n+1)))

def light(q):
    f=q/255
    return np.where(f<.04045,f/12.92,((f+.055)/1.055)**2.4)
def display(x):
    x=np.maximum(x,0)
    x=np.where(x<=.72,x,1-.28*np.exp(np.minimum(0.,(.72-x)/.28)))
    return np.where(x<.0031308,12.92*x,1.055*x**(1/2.4)-.055)*255

def gleam(original, i, native):
    """Fit the original camera exposure on visible pixels and replay the finish."""
    a,s=mask(i)
    plate=original[ROI].astype('f4')/257
    unshade=plate/(1-s[:,:,None])
    tint=unshade[SUB]
    with np.load(native/f'{i:05}.npz') as source:
        rgb=source['rgb'].astype('f4')[:,:,::-1]
    avoid=band(a,4)[SUB]>.003
    # By construction the first camera uses one scalar exposure before the toe
    # and shoulder. Ignore white ink, clipped whites and the deepest shadows.
    usable=(~avoid)&(tint.max(axis=2)<215)&(tint.min(axis=2)>10)
    ratio=gray(light(tint))/np.maximum(gray(rgb),1e-6)
    gain=float(np.median(ratio[usable]))
    color=display(rgb*gain)
    # Match codec softness. Keep luma texture while limiting 4:2:0 chroma bleed.
    l=gray(color)[:,:,None]
    den=cv2.GaussianBlur(color-l,(0,0),1.1)
    projected=blur(l[:,:,0],.47)[:,:,None]+den
    # Smooth local calibration accounts for the denoiser's finite crop context.
    error=tint-projected
    distance=np.abs(gray(error))
    weight=(1./(1.+(distance/8)**2))*(~avoid)
    drift=blur(np.clip(error,-15,15)*weight[:,:,None],6)/np.maximum(blur(weight,6)[:,:,None],.012)
    recovered=projected+drift
    w=blur((band(a,4)>.003).astype('f4'),1.65)
    w=np.maximum(w,np.minimum(1.,band(a,2)*25))
    # Include the contour of the lightest fade. Inverting ink alone leaves
    # codec ringing, particularly as the last particles go out of focus.
    inv=(plate-a[:,:,None]*WHITE)/np.maximum((1-a)*(1-s),.05)[:,:,None]
    mix=1. if i>=80 else np.clip((opacity(i)-.015)/.18,0.,1.)
    restored=inv.copy()
    restored[SUB]=inv[SUB]+mix*w[SUB][:,:,None]*(recovered-inv[SUB])
    restored[SUB]=np.where((band(a,1)[SUB]>.01)[:,:,None],
                       inv[SUB]+mix*(recovered-inv[SUB]),restored[SUB])
    frame=original.copy()
    frame[ROI]=np.uint16(np.clip(restored*257+.5,0,65535))
    old=look.finish(original,i)[ROI].astype('f4')/257
    new=look.finish(frame,i)[ROI].astype('f4')/257
    # Never modify the scale bar or its shadow.
    cutoff=np.clip((944-Y-np.arange(H,dtype='f4'))/13,0,1)[:,None]
    return old,new,cutoff,w,dict(gain=gain,mae=float(np.mean(distance[~avoid])))

def opening(original,journey,i,native):
    old,new,cutoff,w,log=gleam(original,i,native)
    current=journey[ROI].astype('f4')/257
    residual=current-old
    # Preserve the existing encoded texture where it still describes the plate.
    # Exclude color ringing of the old strokes from the new picture.
    change=(new-old-w[:,:,None]*residual)*cutoff[:,:,None]
    return current+change,np.max(abs(change),axis=2)>.45,log

def departure(path,low,high):
    if __package__:
        from .facade import Facade,Transport
    else:
        from facade import Facade,Transport
    import collections
    # Extra top and side context accommodates the tower during the steep bank.
    tx,ty,tw,th=464,616,992,464
    tile=np.s_[Y-ty:Y-ty+H,X-tx:X-tx+W]
    full=np.s_[ty:ty+th,tx:tx+tw]
    ref=print_layers(False)[0]
    spatial=Facade(ref)
    mark=np.zeros((th,tw),'f4')
    mark[tile]=ref
    track=Transport(mark)
    queue=collections.deque(maxlen=5)
    for i,j in frames(path,low-2,high+2):
        img=j[full].astype('f4')/257
        base=img[tile].copy()
        alpha,shade=mask(i)
        k=opacity(i)
        img[tile]=spatial.spatial(base,shade,alpha,k)
        queue.append(dict(i=i,k=k,src=base,flat=img,luma=u8(gray(img))))
        if len(queue)<5:
            continue
        frame=queue[2]
        if frame['k']>0:
            use=[q for q in queue if q['i']!=frame['i']]
            out=track.refine(frame,use)[tile]
        else:
            out=frame['flat'][tile]
        changed=np.max(np.abs(out-frame['src']),axis=2)>.45
        yield frame['i'],out,changed

def save(z,i,plate,changed):
    block=np.zeros((H,W,4),'u1')
    block[changed,:3]=u8(plate[changed])
    block[changed,3]=255
    ok,png=cv2.imencode('.png',block,[cv2.IMWRITE_PNG_COMPRESSION,4])
    if not ok:
        raise RuntimeError(f'PNG encode failed at frame {i}')
    member=zipfile.ZipInfo(f'{i:04}.png')
    member.external_attr=0o600<<16
    z.writestr(member,png.tobytes())

def bake(source,master,native,out,early=None,skip=None):
    # Write atomically, preserving the previous archive until all CRCs pass.
    out=out.resolve()
    out.parent.mkdir(exist_ok=True,parents=True)
    partial=out.with_suffix('.part.zip')
    intro_limit=early or WINDOWS[0][1]
    labels={f'{i:04}.png' for j,k in WINDOWS for i in range(j,k) if i>=482 or i<intro_limit}
    with zipfile.ZipFile(partial,'w') as z:
        if skip:
            with zipfile.ZipFile(skip,'r') as previous:
                for name in previous.namelist():
                    if name in labels:
                        z.writestr(previous.getinfo(name),previous.read(name))
        previous_names=set(z.namelist())
        need=[i for i in range(WINDOWS[0][0],intro_limit) if f'{i:04}.png' not in previous_names]
        if need:
            subrange=(min(need),max(need)+1)
            for (i,orig),(k,current) in zip(frames(source,*subrange),frames(master,*subrange)):
                if i!=k:
                    raise RuntimeError('Mismatched source timecodes')
                if i in need:
                    result,changed,metrics=opening(orig,current,i,native)
                    if not np.isfinite(result).all():
                        raise RuntimeError(f'Invalid pigment data on frame {i}')
                    save(z,i,result,changed)
                    print('opening',i,int(changed.sum()),round(metrics['mae'],3),flush=True)
        need=[i for i in range(*WINDOWS[1]) if f'{i:04}.png' not in previous_names]
        if need:
            from itertools import groupby
            for _,group in groupby(enumerate(need),key=lambda pair:pair[0]-pair[1]):
                missing=[i for _,i in group]
                for i,result,changed in departure(master,min(missing),max(missing)+1):
                    if not np.isfinite(result).all():
                        raise RuntimeError(f'Invalid transport data on frame {i}')
                    save(z,i,result,changed)
                    print('departure',i,int(changed.sum()),flush=True)
    with zipfile.ZipFile(partial) as archive:
        if archive.testzip() or set(archive.namelist())!=labels:
            raise IOError('Incomplete restoration cache')
    partial.replace(out)
    print(f'{out.name}  {len(labels)} tiles  {out.stat().st_size} bytes')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,help='First 1080p master')
    p.add_argument('master',type=Path,help='Journey master')
    p.add_argument('native',type=Path,help='Folder of pigment crops')
    p.add_argument('out',type=Path)
    p.add_argument('--preview-end',type=int)
    p.add_argument('--resume',type=Path)
    args=p.parse_args()
    look.WD=args.out.resolve().parent
    look.WD.mkdir(exist_ok=True,parents=True)
    subprocess.run(['g++','-std=c++17','-O3','-ffast-math','-fPIC','-shared',
         str(look.FILM/'recut/finish.cpp'),'-o',str(look.WD/'finish.so')],check=True)
    bake(args.source,args.master,args.native,args.out,args.preview_end,args.resume)
