"""Create a high-rate, portable private excerpt on exact frame and sample boundaries."""
from pathlib import Path
import argparse,subprocess,os,time
from recut.picture import frames,WD
import numpy as np

def excerpt(start,end,path):
    assert 0<=start<end<=2880
    path.parent.mkdir(exist_ok=True,parents=True)
    dest=path.with_suffix('.writing.mp4')
    dur=end-start
    fade='atrim=start_sample=%d:end_sample=%d,asetpts=PTS-STARTPTS,afade=in:ss=0:ns=10560,afade=out:ss=%d:ns=18720'%(start*2000,end*2000,dur*2000-18720)
    args=['ffmpeg','-nostdin','-v','error','-y','-filter_threads','1','-f','rawvideo','-threads','1',
          '-pix_fmt','bgr48le','-s','1920x1080','-framerate','24','-i','pipe:0',
          '-i',str(WD/'sound/day-final.wav'),'-map','0:v','-map','1:a','-af',fade,
          '-vf','scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
          '-c:v','libx264','-threads:v','1','-preset','veryfast','-crf','13','-tune','film',
          '-g','48','-bf','3','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',
          '-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
          '-color_trc','bt709','-c:a','aac','-b:a','320k','-ar','48000','-video_track_timescale','24000',
          '-movflags','+faststart',str(dest)]
    p=subprocess.Popen(args,stdin=subprocess.PIPE)
    tick=time.monotonic()
    try:
        for i,q in frames(start,end):
            if (i-start)%24==0:print('frame',i,round(time.monotonic()-tick,2),flush=True)
            p.stdin.write(memoryview(np.ascontiguousarray(q)))
    finally:
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder')
    dest.replace(path)
    print('Saved',path.name,path.stat().st_size,flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('start',type=int)
    cli.add_argument('end',type=int)
    cli.add_argument('path',type=Path)
    excerpt(**vars(cli.parse_args()))
