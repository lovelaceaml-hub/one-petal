"""Make a verified playback print or a single chapter at the Journey clock.

Extract a chapter before assembly by combining only its closed source groups.
When a master is available, check every chapter against the assembled movie.
The final full and compact movies always start from the verified master.
"""
from argparse import ArgumentParser
from contextlib import ExitStack
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess as sp
import av
import numpy as np

from heart import compare
from heart.journey import release
from heart.journey.sources import MASTER,MIX
from heart.west import viewing
from heart.sunrise.screening import require, FF
from recut import deliver
from heart.west.release import COUNT,sha

CHAPTERS={
    '01':(0,630,'One petal'),
    '02':(630,1278,'Mountains to seas'),
    '03':(1278,1764,'East to West'),
    '04':(1764,2137,'Las Vegas'),
    '05':(2137,2520,'One open door'),
    '06':(2520,3402,'Earth to the heart'),
    '07':(3402,3888,'Come and see'),
}
STUDIES={
    'island':(1344,1620,'Liberty Island to the Hudson'),
    'glass':(1548,1848,'From the east to the west'),
    'return':(3528,3888,'Flower landing'),
    'light':(2952,3420,'The heart'),
    'spark':(630,923,'Along the wall'),
    'west':(1536,2004,'Manhattan to the Strip'),
    'ocean':(984,1296,'Paris to open water'),
}
OPTIONS={**CHAPTERS,**STUDIES}


def inputs_for(a,b):
    """Take the original whole groups surrounding the requested frames."""
    # A private closed group can have an independent start in the source
    # file, even when our edit changed only an inner portion of it.
    points=sorted({0,COUNT,*release.replace.edit.CUTS,*[i for pair in release.REELS for i in pair]})
    left=max(x for x in points if x<=a)
    right=min(x for x in points if x>=b)
    return left,right,tuple((i,j) for i,j in release.REELS if i<right and left<j)


def portion(previous,folder,a,b,dest):
    """Join only the required silent HEVC frames. Never cache a partial master."""
    left,right,ranges=inputs_for(a,b)
    require(0<=left<=a<b<=right<=COUNT,'Time outside the film')
    changes=list(release.sources(folder,ranges))
    if not changes:
        return previous,0
    require(not dest.exists() and sha(previous)==MASTER,'Original master and a fresh destination required')
    expected=[]
    with ExitStack() as opened:
        base=opened.enter_context(av.open(str(previous)))
        track=base.streams.video[0]
        require(track.time_base==Fraction(1,24000),'Unexpected previous timescale')
        config=release.replace.parameter_sets(track)
        groups={}
        for x,y,p in changes:
            rr=opened.enter_context(av.open(str(p)))
            st,=rr.streams
            require(release.replace.parameter_sets(st)==config,'Mismatched HEVC')
            groups[x]=iter(release.replace.packets(rr,st,x,y-x))
        target=opened.enter_context(av.open(str(dest),'w',format='mp4',
                                   options={'video_track_timescale':'24000','movflags':'+faststart'}))
        out=target.add_stream_from_template(track)
        out.codec_context.codec_tag='hvc1'
        owner={i:x for x,y,_ in changes for i in range(x,y)}
        edges={left,right,*[i for a1,b1 in ranges for i in (a1,b1)]}
        for n,p in enumerate(base.demux(track)):
            if p.dts is None:
                continue
            if n in edges:
                require(p.is_keyframe and p.pts==n*1000,'Open picture group')
            if n>=right:
                break
            if n<left:
                continue
            require(p.dts==(n-2)*1000 and p.pts%1000==0 and left<=p.pts//1000<right,'Source timing')
            require(owner.get(n)==owner.get(p.pts//1000),'Picture crosses a cut')
            if n in owner:
                p=next(groups[owner[n]])
            expected.append('SHA256:'+hashlib.sha256(bytes(p)).hexdigest())
            p.pts-=left*1000
            p.dts-=left*1000
            p.stream=out
            target.mux(p)
        require(all(next(g,None) is None for g in groups.values()),'Not all frames consumed')
    require(deliver.check(dest,right-left,silent=True)==expected,'Study join changed pictures')
    return dest,left


def picture_score(source,film,first,stop):
    """Compare each 1080p luma and chroma plane at its intended master frame."""
    filters=('[0:v]zscale=rangein=limited:range=limited:dither=none,format=yuv420p,'
             'setpts=PTS-STARTPTS[ref];[1:v]setpts=PTS-STARTPTS[user];'
             '[user][ref]ssim=stats_file=-:shortest=1[out]')
    data=sp.check_output([*FF,'-threads','2','-ss',f'{first/24:.10f}','-i',str(source),
                          '-threads','2','-i',str(film),'-filter_complex_threads','1',
                          '-filter_complex',filters,'-map','[out]','-an','-f','null','-'],text=True)
    scores=np.array([float(s.split('All:')[1].split()[0]) for s in data.splitlines() if 'All:' in s])
    require(len(scores)==stop-first and np.isfinite(scores).all(),'Incomplete picture comparison')
    require(np.min(scores)>.90,'Inspect frame '+str(int(np.argmin(scores))+first))
    return dict(pictures=len(scores),min_ssim=float(np.min(scores)),mean_ssim=float(np.mean(scores)),
                lowest=int(np.argmin(scores)))


def location(folder,key):
    title=OPTIONS[key][2]
    return folder/((key+' - ' if key in CHAPTERS else '')+title+'.mp4')


def chapter(master,mix,folder,key,threads,reels=None,verify=False):
    a,b,title=OPTIONS[key]
    require(sha(mix)==MIX,'Use the unaltered original mix')
    require(not verify or reels is None,'Final check needs the joined master')
    out=location(folder,key)
    out.parent.mkdir(exist_ok=True,parents=True)
    if verify:
        require(out.is_file(),'Expected the finished chapter')
    else:
        require(not out.exists(),'Choose a new chapter destination')
    with TemporaryDirectory(dir=out.parent) as stage:
        tmp=Path(stage)
        src,offset=portion(master,reels,a,b,tmp/'plates.mp4') if reels else (master,0)
        target=out if verify else tmp/'print.mp4'
        if not verify:
            # Remap only the picture offset. Keep absolute, integer sound
            # sample bounds. Use a short, separate fade on chapter playback.
            valid=tmp/'video.mp4'
            viewing.full_part(src,a-offset,b-a,threads,valid)
            fades='afade=in:st=0:d=0.16'
            if b<COUNT:
                fades+=f',afade=out:st={(b-a)/24-.23:.9f}:d=0.23'
            trim=f'atrim=start_sample={a*2000}:end_sample={b*2000},asetpts=PTS-STARTPTS,{fades}'
            sp.run([*FF,'-i',str(valid),'-i',str(mix),'-map','0:v:0','-map','1:a:0',
                    '-map_metadata','-1','-map_chapters','-1','-c:v','copy','-af',trim,
                    '-c:a','aac','-b:a','320k','-ar','48000','-threads:a','1',
                    *viewing.CLOCK,str(target)],check=True)
        deliver.check(target,b-a,master=False)
        check=picture_score(src,target,a-offset,b-offset)
        data=dict(key=key,first=a,stop=b,bytes=target.stat().st_size,sha256=sha(target),
                  source=sha(master) if reels is None else None,
                  basis='early splice' if reels else 'joined master',
                  **viewing.audio_match(mix,target,a,b),**check)
        data['lowest']+=a
        if not verify:
            os.link(target,out)
        print(json.dumps(data),flush=True)
        return data


def movie(master,mix,srt,path,threads,compact=False):
    require(not path.exists() and sha(mix)==MIX,'New destination and original mix required')
    deliver.check(master,COUNT)
    with TemporaryDirectory(dir=path.parent) as scratch:
        tmp=Path(scratch)
        if compact:
            silent=viewing.compact(master,tmp,threads)
        else:
            silent=tmp/'picture.mp4'
            viewing.full_part(master,0,COUNT,threads,silent)
        out=tmp/'playback.mp4'
        viewing.mux(silent,mix,srt,out)
        require(not compact or out.stat().st_size<viewing.LIMIT,'Compact too large')
        data=dict(audio=compare.sound(master,out,0,COUNT,mix),video=compare.picture(master,out,0,COUNT),
                  bytes=out.stat().st_size,sha256=sha(out),source=sha(master),captions=19,srt_sha256=sha(srt),
                  captions_default=False,compact=compact)
        os.link(out,path)
        print(json.dumps(data,indent=2),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('master',type=Path)
    cli.add_argument('mix',type=Path)
    sub=cli.add_subparsers(dest='task',required=True)
    play=sub.add_parser('movie')
    play.add_argument('srt',type=Path)
    play.add_argument('path',type=Path)
    play.add_argument('--threads',type=int,default=2)
    play.add_argument('--compact',action='store_true')
    clip=sub.add_parser('clip')
    clip.add_argument('folder',type=Path)
    clip.add_argument('keys',nargs='+',choices=OPTIONS)
    clip.add_argument('--reels',type=Path)
    clip.add_argument('--verify',action='store_true')
    clip.add_argument('--threads',type=int,default=2)
    args=vars(cli.parse_args())
    if args.pop('task')=='movie':
        movie(**args)
    else:
        for key in args.pop('keys'):
            chapter(key=key,**args)
