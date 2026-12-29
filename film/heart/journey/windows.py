"""Look for local pulses at the office glass and on the moving hotel walls.

The window test compares the same point on two measured facade planes.
The rail test runs the recorded glass matte through a constant white field
to isolate its changing weight. Keep the absolute film clock throughout.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path

import av
import cv2
import numpy as np

HEIGHT, WIDTH = 1080, 1920
RAIL, WINDOWS = (1686,1725), (1847,1874)
# In the 1859 lens these rectangles exclude street lighting, mist and hero.
# Least-squares local plane from the median of four depth rays per grid cell.
PLANES = {
    'near': ((194,350,280,443), (1.,-.3645565,0.), -302.41490),
    'far': ((505,346,654,454), (.04732057,1.,0.), 277.00058),
}


def digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def facade(camera,plane):
    (left,top,right,bottom),normal,intercept=plane
    origin,x,y,axis=camera[:12].reshape(4,3)
    j,i=np.mgrid[top:bottom,left:right]+.5
    ray=axis+((i-960)[:,:,None]*x+(540-j)[:,:,None]*y)*camera[12]/960
    return origin+ray*((intercept-np.dot(origin,normal))/(ray@normal))[:,:,None]


def project(camera,world):
    p,r,u,v=camera[:12].reshape(4,3)
    rel=world-p
    scale=960/((rel@v)*camera[12])
    x,y=959.5+(rel@r)*scale,539.5-(rel@u)*scale
    if not (x.min()>2 and y.min()>2 and x.max()<1917 and y.max()<1077):
        raise ValueError('Facade sample leaves the image')
    return np.float32(x),np.float32(y)


def reverse(a,b,c):
    """Amount reversed in a single frame. Constant slopes contribute zero."""
    left,right=b-a,b-c
    return np.where(left*right>0,np.minimum(np.abs(left),np.abs(right)),0.)


def patches(frames,track):
    maps={k:facade(track[1859-1660],v) for k,v in PLANES.items()}
    records={k:[] for k in maps}
    corners={k:[] for k in maps}
    for i,y in frames:
        for k,xyz in maps.items():
            x,z=project(track[i-1660],xyz)
            patch=cv2.remap(y,x,z,cv2.INTER_LINEAR)
            records[k].append(cv2.GaussianBlur(patch,(7,7),1.25))
            corners[k].append([round(float(value),1) for value in (x.min(),z.min(),x.max(),z.max())])
    reports={}
    for k,seq in records.items():
        if len(seq)!=WINDOWS[1]-WINDOWS[0]:
            raise ValueError('Window sequence incomplete')
        vals=np.stack(seq)
        flips=reverse(vals[:-2],vals[1:-1],vals[2:])
        rows=[dict(frame=WINDOWS[0]+1+j,mean=round(float(seq[j+1].mean()),4),
                   p90=round(float(np.percentile(change,90)),4),box=corners[k][j+1])
              for j,change in enumerate(flips)]
        med=float(np.median([r['p90'] for r in rows]))
        reports[k]=dict(typical=med,peak=max(rows,key=lambda r:r['p90']),
                        boundary=rows[1860-WINDOWS[0]-1],rows=rows)
    return reports


def decode(path,span):
    first,stop=span
    with av.open(str(path)) as m:
        s=m.streams.video[0]
        s.codec_context.thread_count=1
        if s.frames!=3888 or s.average_rate!=24 or s.start_time!=0:
            raise ValueError('Expected a complete 24 fps film')
        m.seek(int(Fraction(first,24)/s.time_base),stream=s,backward=True)
        i=first
        for f in m.decode(s):
            pos=f.pts*s.time_base*24
            if pos<first:
                continue
            if pos!=i or f.is_corrupt or (f.width,f.height)!=(WIDTH,HEIGHT):
                raise ValueError(('Picture clock or raster',i))
            if f.format.name not in ('yuv420p10le','yuv420p') or f.color_range!=1:
                raise ValueError('Expected a limited-range screening or master')
            typ='<u2' if f.format.name=='yuv420p10le' else 'u1'
            p=f.planes[0]
            raw=np.frombuffer(p,typ).reshape(HEIGHT,-1)[:,:WIDTH]
            y=np.float32(raw)*(0.25 if typ=='<u2' else 1.)
            yield i,(y-16)*np.float32(255/219)
            i+=1
            if i==stop:
                return
        raise ValueError('Incomplete range')


def rail_test(work,frames):
    from heart import route
    from heart.journey import optics
    # Keep the projected petal out of the row means with a generous margin.
    # Measure the rail alone by comparing a black near layer with a transparent
    # one. Keep both ground and coating identical. Match the lens in optics.
    far=np.full((HEIGHT,WIDTH,3),185,np.uint8)
    clear=np.zeros((HEIGHT,WIDTH,4),np.uint8)
    clear[:,:,3]=255
    rows=[]
    for i,y in frames:
        x,_,w=route.box(i)
        include=(np.arange(WIDTH)<x-16)|(np.arange(WIDTH)>x+w+16)
        if i<1724:
            near=cv2.imread(str(work/'port/prints'/f'{i:05d}.png'),cv2.IMREAD_UNCHANGED)
            if near is None or near.shape!=(HEIGHT,WIDTH,4):
                raise ValueError(('Missing office layer',i))
            near[:,:,:3]=0
            opts=dict(extra_radius=optics.FOCUS[2]*route.smooth(i,*optics.FOCUS[:2]),
                      transmission=optics.THROUGH[2]*route.smooth(i,*optics.THROUGH[:2]))
            ref=route.glass(i,clear,far,**opts)
            test=route.glass(i,near,far,**opts)
            signal=(np.float32(ref[:,:,1])-test[:,:,1])[:,include].mean(1)
        else:
            signal=np.zeros(HEIGHT,np.float32)
        actual=y[:,include].mean(1)
        # Suppress the long skyline gradient. Use only complete side bands.
        d=min(122,round(26*1.112**(i-1686)))
        def contrast(p):
            q=np.convolve(p,np.ones(9)/9.,mode='valid')
            return q[d:-d]-.5*(q[:-2*d]+q[2*d:])
        strength=contrast(signal)
        j=int(np.argmax(strength))
        visible=strength[j]>=.1
        rows.append(dict(frame=i,rail_y=j+4+d if visible else None,
                         radius=d,maximum_loss=round(float(np.max(signal)),3),
                         rail_contrast=round(float(strength[j]),3),
                         image_contrast=round(float(-contrast(actual)[j]),3) if visible else None))
    if len(rows)!=RAIL[1]-RAIL[0] or any(r['maximum_loss'] for r in rows if r['frame']>=1722):
        raise ValueError('Office mask failed to clear or interval incomplete')
    return rows


def check(path,output,root):
    if os.path.lexists(output) or output.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError('Supply a fresh private filename')
    track=root/'strip/camera.npy'
    camera=np.load(track,allow_pickle=False)
    if camera.shape!=(344,13) or not np.isfinite(camera).all():
        raise ValueError('Invalid camera')
    windows=patches(decode(path,WINDOWS),camera)
    rails=rail_test(root,decode(path,RAIL))
    report=dict(source=digest(path),camera=digest(track),windows=windows,rails=rails,
                notes=['All measurements use display codes from 0 to 255.',
                       'Windows use Rec.709 luma on projected surfaces. P90 is the 90th percentile of one-frame reversals after a 1.25 px low-pass filter.',
                       'Rail loss uses a black structure over a constant grey field. Image contrast includes the changing skyline. Review both in motion.'])
    with output.open('x') as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write('\n')
    print('Last structure response',max((r['frame'] for r in rails if r['maximum_loss']),default=None))
    for k,q in windows.items():
        print(k,'typical',q['typical'],'peak',q['peak']['p90'],'at',q['peak']['frame'],'switch',q['boundary']['p90'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('film',type=Path)
    cli.add_argument('report',type=Path)
    args=cli.parse_args()
    cv2.setNumThreads(1)
    check(args.film,args.report,Path(os.environ['ONE_PETAL_WORK']))
