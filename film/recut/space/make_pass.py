"""Render one or more inclusive ranges as lossless 10-bit 4:4:4, with temporal diagnostics."""
import time,os,sys,json,numpy as np,subprocess,cv2
from pathlib import Path
from lens import Camera
from flight_curve import FIRST,LAST,rate,logwidth
cv2.setNumThreads(1)
W,H=1920,1080
def encoder(path):
    return subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-threads','1','-f','rawvideo','-pix_fmt','rgb48le','-s','1920x1080','-r','24','-i','-',
                             '-vf','scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int',
                             '-filter_threads','1','-an','-threads:v','1','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
                             '-c:v','ffv1','-pix_fmt','yuv444p10le','-level','3','-coder','0','-context','0','-g','1','-slices','4','-slicecrc','1',str(path)],stdin=subprocess.PIPE)
def render(path,frames,mask=63,review=False):
    t0=time.monotonic();cam=Camera(W,mask)
    p=Path(path)
    if review:Path("review").mkdir(exist_ok=True)
    q=p.with_suffix('.csv')
    ff=encoder(p);prev=None
    with q.open('wt') as log:
        print('frame,seconds,log_width,dex_per_frame,mean,std,peak,abs_diff,abs_velocity,render_cpu_s,wall_s',file=log)
        for i in frames:
            sec=time.perf_counter();cpu=time.process_time()
            data=cam.render(i)
            task=time.process_time()-cpu
            assert data.shape==(H,W,3) and data.dtype==np.uint16 and data.flags.c_contiguous
            ff.stdin.write(memoryview(data).cast('B'))
            thumb=cv2.resize(cv2.cvtColor(data,cv2.COLOR_RGB2GRAY),(640,360),interpolation=cv2.INTER_AREA).astype('f')/257.
            if prev is None:prev=thumb.copy();old=np.zeros_like(thumb)
            diff=thumb-prev
            vals=[i,round(i/24,5),round(float(logwidth(i)),6),round(float(rate(i)),6),*map(lambda x:round(float(x),5),(thumb.mean(),thumb.std(),thumb.max(),np.abs(diff).mean(),np.abs(diff-old).mean(),task,time.perf_counter()-sec))]
            print(*vals,sep=',',file=log,flush=True);print(*vals,flush=True)
            if review and (i%12==0 or i in (2155,2202,2266,2274,2286)):
                xy=cv2.resize(data,(768,432),interpolation=cv2.INTER_AREA)
                view=cv2.cvtColor(cv2.convertScaleAbs(xy,alpha=1/257),cv2.COLOR_RGB2BGR)
                cv2.imwrite('review/%04d.jpg'%i,view,[cv2.IMWRITE_JPEG_QUALITY,95])
            old=diff;prev=thumb
    ff.stdin.close()
    assert ff.wait()==0
    print('DONE',path,len(frames),'frames',round(time.monotonic()-t0,3),'s',round(p.stat().st_size/1e6,2),'MB',flush=True)
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    ap.add_argument('--frames',nargs='+',type=int)
    ap.add_argument('--start',type=int,default=FIRST)
    ap.add_argument('--end',type=int,default=LAST)
    ap.add_argument('--mask',type=int,default=63)
    ap.add_argument('--review',action='store_true')
    args=ap.parse_args()
    render(args.output,args.frames or range(args.start,args.end+1),args.mask,args.review)
