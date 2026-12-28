"""Locate weak silhouettes in the actual decoded city reels for a viewing pass.

Use the original moving alpha of the fold, then sample on opposite sides
of its edge. Low separation, an edge-on petal and cloud mist all deserve
a look. These are viewing hints, never automatic reasons to brighten a shot.
"""
from argparse import ArgumentParser
from pathlib import Path
from fractions import Fraction
import json
import os
import av
import cv2
import numpy as np


def measure(picture,alpha):
    """Separate the median core from its closest outside rim, in CIE Lab."""
    if picture.shape!=alpha.shape+(3,) or alpha.dtype!=np.uint8 or picture.dtype!=np.uint8:
        raise ValueError('Expected a decoded BGR picture and its alpha')
    mask=alpha>127
    if not mask.any() or mask.all():
        raise ValueError('Missing silhouette')
    # A normal to the smoothed alpha gives a consistent inside and outside
    # in narrow turns. Avoid self-occlusion along a fold or knife edge.
    field=cv2.GaussianBlur(alpha.astype('f4'),(0,0),2.25)
    dx=cv2.Sobel(field,cv2.CV_32F,1,0)
    dy=cv2.Sobel(field,cv2.CV_32F,0,1)
    y,x=np.nonzero(mask & (cv2.erode(mask.astype('u1'),np.ones((3,3),'u1'))==0))
    nx,ny=dx[y,x],dy[y,x]
    norm=np.maximum(.01,np.hypot(nx,ny))
    nx,ny=nx/norm,ny/norm
    def sample(r):
        u=np.clip(np.rint(x+r*nx).astype(int),0,alpha.shape[1]-1)
        v=np.clip(np.rint(y+r*ny).astype(int),0,alpha.shape[0]-1)
        return v,u
    inside,outside=sample(5.),sample(-6.)
    ok=(alpha[inside]>196)&(alpha[outside]<56)
    def lab(uv):
        bgr=small[uv][ok]
        return cv2.cvtColor((bgr.astype('f4')/255).reshape(1,-1,3),cv2.COLOR_BGR2LAB)[0]
    small=cv2.GaussianBlur(picture,(0,0),2.4)
    fields=dict(area_px=round(float(alpha.sum())/255,1),contour_px=len(x),paired=int(ok.sum()))
    if fields['paired']<12:
        return dict(**fields,delta_e=None,delta_l=None,lower_quartile=None)
    delta=lab(inside)-lab(outside)
    e=np.linalg.norm(delta,axis=1)
    return dict(**fields,delta_e=round(float(np.median(e)),2),
                delta_l=round(float(np.median(np.abs(delta[:,0]))),2),
                lower_quartile=round(float(np.percentile(e,25)),2))


def place(work,i,picture,box):
    x,y,w=box(i)
    sub='fold' if i<1997 else 'tissue'
    mask=cv2.imread(str(work/'flight'/sub/f'{i:05d}.png'),cv2.IMREAD_UNCHANGED)
    if mask is None or mask.shape!=(w,w,4):
        raise ValueError(('Missing exposure',i))
    a,b,c,d=cv2.boundingRect(mask[:,:,3])
    # The square used for rendering can extend past the picture. The actual
    # outline must have a margin for the eye and the rim measurement.
    if min(x+a,y+b,1920-(x+a+c),1080-(y+b+d),a,b,w-a-c,w-b-d)<0:
        raise ValueError(('Incorrect placement',i))
    x0,y0=max(0,a-10,-x),max(0,b-10,-y)
    x1,y1=min(w,a+c+10,1920-x),min(w,b+d+10,1080-y)
    crop=picture[y+y0:y+y1,x+x0:x+x1]
    alpha=mask[y0:y1,x0:x1,3]
    return dict(frame=i,x=x+a,y=y+b,w=c,h=d,**measure(crop,alpha))


def pick(notes,attr,limit=6):
    chosen=[]
    valid=[row for row in notes if row[attr] is not None]
    for r in sorted(valid,key=lambda q:q[attr]):
        if all(abs(q['frame']-r['frame'])>=12 for q in chosen):
            chosen.append(r)
        if len(chosen)>=limit:
            break
    return [(q['frame'],q[attr]) for q in chosen]


def scan(folder,start,target):
    from heart.journey import release
    from heart.air.trace import box
    if target.exists() or target.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError('Supply a new private report filename')
    end=dict(release.CITIES)[start]
    work=Path(os.environ['ONE_PETAL_WORK'])
    _,_,src=next(release.sources(folder,[(start,end)]))
    rows=[]
    with av.open(str(src)) as inp:
        st=inp.streams.video[0]
        st.codec_context.thread_count=1
        for i,f in enumerate(inp.decode(st),start):
            if (f.width,f.height)!=(1920,1080) or f.pts*st.time_base!=Fraction(i-start,24):
                raise ValueError(('Picture clock',i))
            rows.append(place(work,i,f.to_ndarray(format='bgr24',src_colorspace='ITU709'),box))
    if len(rows)!=end-start:
        raise ValueError('Incomplete picture run')
    report=dict(first=start,stop=end,sha256=release.sha(src),
                notes=['CIE76 units from an approximate sRGB display of the Rec.709 decode.',
                       'Outputs guide playback review. A low score can be deliberate.',
                       'Contours use coverage > 127 and compare small local neighbourhoods.',
                       'Blank values indicate a thin edge. Frame numbers are zero-based.'],
                weak=pick(rows,'delta_e'),narrow=pick(rows,'area_px'),
                thin=[r['frame'] for r in rows if r['delta_e'] is None],pictures=rows)
    with target.open('x') as f:
        json.dump(report,f,indent=2)
        f.write('\n')
    print(start,'through',end-1,'low separation',report['weak'],'thin',report['thin'])


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('start',type=int)
    cli.add_argument('target',type=Path)
    args=cli.parse_args()
    cv2.setNumThreads(1)
    scan(args.folder,args.start,args.target)
