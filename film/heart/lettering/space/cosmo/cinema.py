"""Private motion proof. Supply the 24 fps picture and a variable font."""
from pathlib import Path
from functools import lru_cache
from argparse import ArgumentParser

from PIL import ImageDraw,ImageFont,Image
import av
import numpy as np
import cv2 as cv
from horizon import expose

cv.setNumThreads(1)

@lru_cache(2)
def word(fontfile,text,weight,gap):
    cap=450
    font=ImageFont.truetype(str(fontfile),600)
    font.set_variation_by_axes([weight])
    img=Image.new('L',(8000,800))
    d=ImageDraw.Draw(img)
    x=20.
    for k in text:
        d.text((x,0),k,font=font,fill=255)
        x+=font.getlength(k)+float(gap*cap)
    return np.asarray(img.crop(img.getbbox()))


@lru_cache(4)
def softened(fontfile,text,weight,gap,sigma):
    original=word(fontfile,text,weight,gap)
    return cv.GaussianBlur(cv.copyMakeBorder(original,12,12,12,12,cv.BORDER_CONSTANT),(0,0),sigma)


def typeface(fontfile,text,weight,gap,cx,cy,cap):
    glyph=word(fontfile,text,weight,gap)
    h, w=glyph.shape
    z=cap/h
    blurred=softened(fontfile,text,weight,gap,max(.1,round(2.*.51/z)*.5))
    x0,y0=cx-w*.5*z,cy-.5*cap
    box=(x0,y0,x0+z*w,y0+cap)
    m=np.float32([[z,0.,x0-.5-11.5*z],[0.,z,y0-.5-11.5*z]])
    alpha=cv.warpAffine(blurred,m,(1920,1080),flags=cv.INTER_LINEAR).astype('f')/255.
    return alpha,box


def plate_frames(file,start,stop):
    with av.open(file) as movie:
        stream=movie.streams.video[0]
        stream.codec_context.thread_count=1
        movie.seek(round(start/24/stream.time_base),stream=stream)
        frames=movie.decode(stream)
        for i in range(start,stop):
            pts=round(i/24/stream.time_base)
            f=next(y for y in frames if y.pts>=pts)
            assert f.pts==pts
            yield i,f.to_ndarray(format='bgr24')


def render(i,plate,fontfile,variant):
    if variant=='you':
        from heart.journey.spiral import track
        phase=(i-2960)/105.
        x,y,_=track(i)
        cap=187.-41.*phase
        # The O sits over the hot centre. The camera carries the other letters.
        alpha,box=typeface(fontfile,'YOU',775,.066,x+6.,y-3.,cap)
    else:
        phase=(i-2740)/89.
        cap=93.+17.*phase+6.*phase**2
        alpha,box=typeface(fontfile,'EVERY STAR',743,.071,960.,541.-8.*phase,cap)
    out=expose(i,plate,alpha,box,phase)
    return np.uint8(out.clip(0,255)+.5)


def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument('source',type=Path)
    args.add_argument('font',type=Path)
    args.add_argument('out',type=Path)
    args.add_argument('--variant',default='stars',choices=['you','stars'])
    a=args.parse_args()
    assert not a.out.exists()
    start,stop=(2960,3066) if a.variant=='you' else (2740,2830)
    with av.open(a.out,mode='w',options={'movflags':'+faststart'}) as out:
        stream=out.add_stream('libx264',rate=24)
        stream.codec_context.width=1920
        stream.codec_context.height=1080
        stream.codec_context.pix_fmt='yuv420p'
        stream.codec_context.options={'preset':'fast','crf':'19','threads':'1',
                        'x264-params':'lookahead_threads=1:vbv-maxrate=22500:vbv-bufsize=10000'}
        stream.codec_context.thread_count=1
        for i,pic in plate_frames(a.source,start,stop):
            result=render(i,pic,a.font,a.variant)
            if i in [2784,3000]:
                cv.imwrite(a.variant+'-'+str(i)+'.jpg',result,[1,93])
            f=av.VideoFrame.from_ndarray(result,format='bgr24')
            f.pts=i-start
            for p in stream.encode(f): out.mux(p)
        for p in stream.encode():out.mux(p)
    print(a.out.name,a.out.stat().st_size)
    with av.open(a.out) as encoded:
        stream=encoded.streams.video[0]
        stream.codec_context.thread_count=1
        assert stream.frames==stop-start and stream.average_rate==24
        count=0
        for j,f in enumerate(encoded.decode(stream)):
            count+=1
            assert round(f.pts*stream.time_base*24)==j
        assert count==stop-start
        print('verified',count)


if __name__=='__main__':
    main()
