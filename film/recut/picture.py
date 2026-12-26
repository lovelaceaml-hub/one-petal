"""Finish 1080p reels without sending any picture or voice to a network service."""
from contextlib import contextmanager
from pathlib import Path
from collections import OrderedDict
import argparse, time, sys, os, json, subprocess
import numpy as np, av, cv2
from recut import timing
from recut.look import finish,titles,WD,H,W
cv2.setNumThreads(1)
CUTS=(0,309,576,1008,1128,1527,2016,2496,2880)
FOLDER=WD/'reels'
def reel(start,end):
    return FOLDER/('%04d-%04d.mp4'%(start,end))
class Reader:
    def __init__(self,file,base=0):
        self.movie=av.open(str(file))
        self.stream=self.movie.streams.video[0]
        self.stream.codec_context.thread_count=1
        self.lru=OrderedDict()
        self.base=base
        self.it=None
        self.last=-1
        self.path=str(file)
    def __call__(self,j):
        i=j-self.base
        if i in self.lru:return self.lru[i]
        if self.it is None or i<self.last or i>self.last+96:
            if i>0 or self.it is not None:self.movie.seek(int(i/24/self.stream.time_base),stream=self.stream,backward=True)
            self.it=self.movie.decode(self.stream)
        for frame in self.it:
            k=round(frame.time*24)
            self.last=k
            if k<i:continue
            assert k==i,(i,k)
            arr=frame.reformat(format='bgr48le',src_colorspace='ITU709',interpolation='BICUBIC').to_ndarray()
            assert arr.shape==(H,W,3) and arr.dtype==np.uint16
            if len(self.lru)>=4:self.lru.popitem(last=False)
            self.lru[i]=arr
            return arr
        raise IndexError(j)
    def close(self):self.movie.close()
def parameters(threads=2):
    return ['-an','-vf','scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p10le',
       '-c:v','libx265','-preset','faster','-crf','12','-x265-params',
       'pools=%d:frame-threads=1:log-level=error:aq-mode=3:aq-strength=0.77:open-gop=0:keyint=48:min-keyint=8:sao=0:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited:level-idc=5.1:high-tier=1'%(threads),
       '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-tag:v','hvc1',
       '-video_track_timescale','24000','-movflags','+faststart']
@contextmanager
def writer(output,frames,threads):
    output.parent.mkdir(exist_ok=True,parents=True)
    tmp=output.with_suffix('.tmp.mp4')
    args=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-filter_threads','1',
      '-f','rawvideo','-threads','1','-pix_fmt','bgr48le','-s','1920x1080','-framerate','24','-i','pipe:0',
      *parameters(threads),str(tmp)]
    p=subprocess.Popen(args,stdin=subprocess.PIPE)
    try:
        yield p.stdin
    finally:
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError('Encoder failed')
    with av.open(str(tmp)) as m:
        v=m.streams.video[0]
        assert v.frames==frames and v.average_rate==24
        assert v.codec_context.width==1920 and v.codec_context.height==1080 and v.codec_context.pix_fmt=='yuv420p10le'
        assert v.duration==frames*1000
    tmp.replace(output)
def source():
    return Reader(os.environ.get('ONE_PETAL_ORIGINAL') or os.environ['M'])
def frames(start,end):
    if start<309:
        r=source()
        for i in range(start,min(end,309)):yield i,finish(r(i),i)
        r.close()
    if start<1527 and end>309:
        for i in range(max(start,309),min(1527,end)):
            fn=WD/'travel'/('%05d.png'%i)
            q=cv2.imread(str(fn)) if fn.is_file() else None
            if q is None:raise FileNotFoundError(str(fn))
            yield i,titles(finish(q,i),i)
    if start<2016 and end>1527:
        from recut.ascent import climb
        r=source()
        for i,q in climb(r,max(start,1527),min(2016,end)):yield i,finish(q,i)
        r.close()
    if start<2496 and end>2016:
        r=Reader(WD/'space/pullback.mkv',2016)
        for i in range(max(start,2016),min(2496,end)):yield i,finish(r(i),i)
        r.close()
    if end>2496:
        from recut.return_home import final_shot
        yield from final_shot(max(start,2496),end)
def encode(start,end,threads=2,out=None):
    assert 0<=start<end<=timing.END
    target=out or reel(start,end)
    tic=time.monotonic()
    j=start
    with writer(target,end-start,threads) as w:
        for i,q in frames(start,end):
            assert i==j and q.shape==(H,W,3) and q.dtype==np.uint16
            w.write(memoryview(np.ascontiguousarray(q)))
            j+=1
            if (i-start)%24==0 or i==end-1:print('picture',i,round(time.monotonic()-tic,2),flush=True)
    assert j==end
    print(target.name,target.stat().st_size,round(time.monotonic()-tic,2),'seconds',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('start',type=int)
    a.add_argument('end',type=int)
    a.add_argument('--threads',type=int,default=2)
    a.add_argument('--out',type=Path)
    encode(**vars(a.parse_args()))
