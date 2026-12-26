"""Make self-contained 1080p excerpts with a short fade at each audio edit."""
from pathlib import Path
import argparse
import subprocess as sp
from recut.deliver import FFMPEG, TAIL, SOUND, SAMPLES, CUTS, check, reel

WINDOWS = {
    'mountains': (576, 912, 'Mountains and Deserts'),
    'sky': (2016, 2496, 'From the Stars to the Omniverse'),
    'return': (2496, 2880, 'Daylight Return'),
}


def extract(key, folder, threads=2):
    first,last,title=WINDOWS[key]
    src=reel(first,CUTS[CUTS.index(first)+1])
    count=last-first
    dst=folder/(title+'.mp4')
    folder.mkdir(parents=True,exist_ok=True)
    temp=dst.with_suffix('.checking.mp4')
    fadein=10560
    fadeout=18720
    audio=('atrim=start_sample=%d:end_sample=%d,asetpts=PTS-STARTPTS,afade=in:ss=0:ns=%d' %
           (first*SAMPLES,last*SAMPLES,fadein))
    # The ending already carries a full fade to silence.
    if last<CUTS[-1]:
        audio+=',afade=out:ss=%d:ns=%d'%(count*SAMPLES-fadeout,fadeout)
    picture='trim=end_frame=%d,scale=in_range=tv:out_range=tv:flags=accurate_rnd,format=yuv420p'%count
    sp.run([*FFMPEG, '-threads', '1', '-filter_threads','1','-i',str(src),'-i',str(SOUND),
            '-map','0:v:0','-map','1:a:0','-af',audio,'-vf',picture,'-c:v','libx264',
            '-threads:v',str(threads),'-preset','veryfast','-tune','film','-crf','13','-g','48','-bf','3',
            '-maxrate','36M','-bufsize','36M','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',
            '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-c:a','aac','-b:a','320k','-ar','48000',*TAIL,str(temp)],check=True)
    check(temp,count,master=False)
    temp.replace(dst)
    print(title,first,last-1,dst.stat().st_size,'bytes',flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('key',choices=list(WINDOWS))
    cli.add_argument('folder',type=Path)
    cli.add_argument('--threads',type=int,default=2)
    extract(**vars(cli.parse_args()))
