"""Check the supplied exteriors against the moving panel in a finished movie."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2
import numpy as np

from heart.welcome import DISPLAY, points, project
from heart.welcome.playback import Background as Screen, decode
from heart.welcome.programme import CH, CW, H, HEIGHT, W

FIRST = Screen.first + 720
STOP = FIRST + Screen.count
WIDTH = 96
ROWS = 54


def coordinates(number):
    """Rectify the inner screen at pixel centers in the actual 3D lens."""
    mat, _ = project(number - 720)
    x = Screen.left + (np.arange(WIDTH)+.5)*Screen.width/WIDTH
    y = Screen.top + (np.arange(ROWS)+.5)*Screen.height/ROWS
    local_x = (x/W-.5)*CW
    local_z = (.5-y/H)*CH+HEIGHT
    pos = points(mat, local_x[None,:], DISPLAY, local_z[:,None])
    if (pos.min()<=1 or pos[:,:,0].max()>=1919 or pos[:,:,1].max()>=1079):
        raise ValueError('Display leaves the screen')
    return np.float32(pos-.5)


def low(image):
    sm = cv2.resize(image,(WIDTH,ROWS),interpolation=cv2.INTER_AREA)
    v = cv2.cvtColor(sm,cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(v.astype('f'),(5,5),1.25)[3:-3,4:-4].ravel()


def evidence(source, film, start, proof=None):
    cv2.setNumThreads(1)
    reference = decode(source,0.,count=Screen.count,width=Screen.width,height=Screen.height)
    samples=[]
    matched=[]
    seen=[]
    widths=[]
    with av.open(str(film)) as c:
        st,=c.streams.video
        if (st.codec_context.width,st.codec_context.height,st.average_rate)!=(1920,1080,24):
            raise ValueError('Check the full size viewing file')
        st.codec_context.thread_count=2
        shift=FIRST-start
        if shift<0 or shift+Screen.count>st.frames:
            raise ValueError('Supply the complete screen interval')
        c.seek(int(Fraction(shift,24)/st.time_base),stream=st,backward=True)
        for frame in c.decode(st):
            f=frame.pts*st.time_base*24+start
            if f<FIRST:
                continue
            if f>=STOP:
                break
            if f!=FIRST+len(matched):
                raise ValueError('Out of sequence')
            n=int(f)-FIRST
            pos=coordinates(int(f))
            widths.append(np.ptp(pos[...,0]))
            img=frame.to_ndarray(format='bgr24',src_colorspace='ITU709')
            sample=cv2.remap(img,pos,None,cv2.INTER_LINEAR)
            matched.append(low(reference[n]))
            seen.append(low(sample))
            if proof and n in (0,30,60,90,120,150,180,210,239):
                samples.append((int(f),img,reference[n],sample))
    if len(matched)!=Screen.count:
        raise ValueError('Incomplete panel')
    def centered(a):
        a=np.float64(a)
        a-=a.mean(axis=1,keepdims=True)
        return a/np.maximum(1e-10,np.linalg.norm(a,axis=1,keepdims=True))
    correlations=centered(seen)@centered(matched).T
    diag=correlations.diagonal()
    opposite=correlations[np.arange(Screen.count),(np.arange(Screen.count)+120)%Screen.count]
    report=dict(first=FIRST,stop=STOP,count=len(diag),picture_rate=24,
                min_luma_match=round(float(diag.min()),6),
                median_luma_match=round(float(np.median(diag)),6),
                lowest_match_frame=FIRST+int(np.argmin(diag)),
                median_five_seconds_off=round(float(np.median(opposite)),6),
                projected_width_pixels=round(float(max(widths))*WIDTH/(WIDTH-1),1))
    print(json.dumps(report,indent=2),flush=True)
    if proof:
        panels=[]
        for f,pic,original,sample in samples:
            pos=coordinates(f)
            x,y=map(int,pos.mean(axis=(0,1)))
            context=pic[y-99:y+99,x-176:x+176].copy()
            block=np.full((332,352,3),[32,24,33],np.uint8)
            block[:198]=context
            block[206:296,:160]=cv2.resize(original,(160,90),interpolation=cv2.INTER_AREA)
            block[206:296,192:]=cv2.resize(sample,(160,90),interpolation=cv2.INTER_CUBIC)
            cv2.putText(block,str(f)+'    Source                  In scene',(10,319),0,.5,(223,228,241),1,16)
            panels.append(block)
        if proof.exists() or not cv2.imwrite(str(proof),np.vstack(
                [np.hstack(panels[i:i+3]) for i in (0,3,6)]),[1,97]):
            raise ValueError('Supply a fresh private proof path')
    if not np.isfinite(diag).all() or diag.min()<.90 or np.median(diag)<.97 or np.median(opposite)>.90:
        raise ValueError('Inspect panel registration and motion')


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('film',type=Path)
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--proof',type=Path)
    evidence(**vars(ap.parse_args()))
