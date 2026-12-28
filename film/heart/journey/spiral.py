"""Confirm the movement of the first spiral on a 24 fps master.

Use reconstructed angles from the same optical model as space/verify.py.
The original verifier takes a separate lossless 4:4:4 working print. Here
the measured source is the full movie in 4:2:0 10-bit, on its own clock.
"""
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path
import hashlib
import json

import av
import cv2
import numpy as np
from heart.space.flight_curve import logwidth, pan, nucleus


def track(i):
    q=logwidth(i)
    p=pan(q)
    x=nucleus(q,p)
    size=10**q/3.0857e19/(2*np.tan(np.deg2rad(28)))+1.11415948*(1-p)
    return 960.+x,540.-x*.66348663/8.07656092,float(size)


def center(y,u,v):
    x=np.arange(round(u)-170,round(u)+170)
    j=np.arange(round(v)-170,round(v)+170)
    if x.min()<0 or x.max()>=1920 or j.min()<0 or j.max()>=1080:
        raise ValueError('Projected centre is outside the tracking box')
    weights=np.maximum(y[np.ix_(j,x)]-220.,0.)**2
    if weights.sum()<=0:
        raise ValueError('The luminous centre disappeared')
    return float((weights.sum(0)@(x+.5))/weights.sum()-u)


def check(master,output):
    if output.exists() or output.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError('Use a fresh private output')
    gx,gy=np.meshgrid(np.arange(640,dtype='f'),np.arange(360,dtype='f'))
    region=np.s_[21:306,45:-45]
    previous=None
    rows=[]
    start,stop=2895,3037
    with av.open(str(master)) as opened:
        st=opened.streams.video[0]
        ctx=st.codec_context
        ctx.thread_count=1
        if (st.frames,st.average_rate,ctx.width,ctx.height,ctx.format.name)!=(3888,24,1920,1080,'yuv420p10le'):
            raise ValueError('Use the 10-bit master')
        opened.seek(int(Fraction(start,24)/st.time_base),stream=st,backward=True)
        for pic in opened.decode(st):
            t=pic.pts*st.time_base*24
            if t<start:
                continue
            i=start+len(rows)
            if t!=i:
                raise ValueError(('Clock',i))
            p=pic.planes[0]
            y=np.frombuffer(p,'<u2',count=1080*(p.line_size//2)).reshape(1080,-1)[:,:1920]
            y=(y.astype('f4')-64)*np.float32(255/876)
            u,v,d=track(i)
            row={'frame':i,'projected_x':float(u),'projected_y':float(v),'mean_luma':float(y.mean())}
            small=cv2.resize(y,(640,360),interpolation=cv2.INTER_AREA)
            if previous is not None:
                u0,v0,d0=track(i-1)
                z=np.float32(d/d0)
                xx=(gx-np.float32(u/3-.5))*z+np.float32(u0/3-.5)
                yy=(gy-np.float32(v/3-.5))*z+np.float32(v0/3-.5)
                expected=cv2.remap(previous,xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
                actual=float(np.abs(small-previous)[region].mean())
                row.update(luma_step=abs(row['mean_luma']-rows[-1]['mean_luma']),
                           residual=float(np.abs(small-expected)[region].mean())/max(actual,1.e-8))
            if i in range(2928,3037,12):
                row['offset_px']=center(y,u,v)
            rows.append(row)
            previous=small
            if i==stop-1:
                break
    if len(rows)!=stop-start:
        raise ValueError('Missing measurements')
    live=rows[1:3025-start]
    stats=dict(pictures=len(rows),first=start,stop=stop,
               max_offset_px=max(abs(r['offset_px']) for r in rows if 'offset_px' in r),
               max_luma_step=max(r['luma_step'] for r in live),
               median_residual=float(np.median([r['residual'] for r in live])),
               p95_residual=float(np.percentile([r['residual'] for r in live],95)))
    print(stats,flush=True)
    with master.open('rb') as file:
        source=hashlib.file_digest(file,'sha256').hexdigest()
    if (stats['max_offset_px']>=7 or stats['max_luma_step']>=1.9 or stats['p95_residual']>=.72):
        raise ValueError('Inspect trajectory, luminance and blur before release')
    with output.open('x') as f:
        json.dump(dict(master=source,measured=stats,notes=[
            'Coded brightness mapped from legal 10-bit luma to 0 to 255.',
            'Projection uses the geometric centre. The slightly asymmetric bar influences its bright centroid.',
            'Residual divides motion-compensated luma error by stationary luma error from frames 2896 through 3024.',
            'Limits carried over from the lossless working-print review.'],rows=rows),f,indent=2,allow_nan=False)
        f.write('\n')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('master',type=Path)
    p.add_argument('output',type=Path)
    cv2.setNumThreads(1)
    check(**vars(p.parse_args()))
