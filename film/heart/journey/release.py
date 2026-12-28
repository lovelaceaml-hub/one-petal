"""Render only revised 24 fps groups and join them to the approved West sound."""
from argparse import ArgumentParser
from contextlib import closing, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import os
import sys
import time
import av
import numpy as np

from heart.welcome import replace
from heart.west.release import sha, path_for, COUNT
from recut import deliver, picture

DUST = ((298,346), (666,762), (816,912), (984,1080), (1152,1200), (1200,1296))
CITIES = ((1296,1368), (1368,1536), (1536,1692), (1692,1908), (1908,2004))
WORDS = (3203,3347)
ARRIVAL = (3528,3888)
PICTURES = (*DUST, *CITIES, WORDS)
REELS = (*PICTURES, ARRIVAL)


def boundaries(master,ranges=REELS):
    """Check edit points before starting any expensive work."""
    if not ranges or tuple(sorted(set(ranges)))!=tuple(ranges):
        raise ValueError('Distinct, sorted reels required')
    if any(type(a)!=int or type(b)!=int or not 0<=a<b<=COUNT for a,b in ranges):
        raise ValueError('Outside the film')
    if any(a<c<b for a,b in ranges for c in replace.edit.CUTS):
        raise ValueError('Split at the original edit points')
    coverage={i:a for a,b in ranges for i in range(a,b)}
    if len(coverage)!=sum(b-a for a,b in ranges):
        raise ValueError('Overlapping sections')
    edges=set(i for pair in ranges for i in pair if i not in (0,COUNT))
    with av.open(str(master)) as video:
        if len(video.streams)!=2:
            raise ValueError('Supply the master with lossless sound')
        track,audio=video.streams
        if (track.frames!=COUNT or track.codec_context.name!='hevc'
                or audio.codec_context.name!='alac'):
            raise ValueError('Wrong original format')
        seen=set()
        for n,p in enumerate(video.demux(track)):
            if p.dts is None:
                continue
            if p.dts!=(n-2)*1000 or (coverage.get(n)!=coverage.get(p.pts//1000)):
                raise ValueError(('A picture crosses a boundary',n))
            if p.is_keyframe and p.pts==n*1000:
                seen.add(n)
    if edges-seen:
        raise ValueError(('Not closed edit points',sorted(edges-seen)))
    return sorted(edges)


def reel(old,start,stop):
    """Yield full 16-bit BGR prints. Never modify a cached source frame."""
    from heart.journey import pollen
    if (start,stop) in DUST:
        for i in range(start,stop):
            yield i,pollen.expose(old(i).copy(),i)
    elif (start,stop) in CITIES:
        from heart.journey import optics,fold
        from heart import route
        try:
            with closing(fold.Flight()) as camera:
                for i in range(start,stop):
                    yield i,pollen.expose(optics.make(i,old,camera),i)
        finally:
            route.clear()
    elif (start,stop)==WORDS:
        from heart.journey import heartlight
        camera=heartlight.Heart(1920,1080)
        for i in range(start,stop):
            if heartlight.START<=i<heartlight.END:
                yield i,heartlight.frame(camera,i,old)
            else:
                yield i,old(i)
    else:
        raise ValueError('Unknown reel')


def render(folder,master,start,threads=2):
    """Write a checked reel, a list of raw image digests and its packet receipt."""
    end=dict(PICTURES)[start]
    dest=path_for(folder,start)
    receipt=dest.with_suffix('.checks.json')
    if dest.exists() or receipt.exists():
        raise FileExistsError('Keep the completed reel and choose a free destination')
    t=time.monotonic()
    rows=[]
    with closing(picture.Reader(master)) as old,picture.writer(dest,end-start,threads) as pipe:
        for i,frame in reel(old,start,end):
            if i!=start+len(rows) or frame.dtype!=np.uint16 or frame.shape!=(1080,1920,3):
                raise ValueError(('Invalid print',i))
            img=np.ascontiguousarray(frame)
            pipe.write(memoryview(img))
            rows.append(dict(frame=i,bgr48le_sha256=hashlib.sha256(img).hexdigest()))
            if i==end-1 or (i-start)%24==0:
                print('Frame',i,'through',end-1,'elapsed',round(time.monotonic()-t,2),flush=True)
    digests=deliver.check(dest,end-start,silent=True)
    with av.open(str(master)) as west,av.open(str(dest)) as printed:
        if replace.parameter_sets(west.streams.video[0])!=replace.parameter_sets(printed.streams.video[0]):
            raise ValueError('Incompatible picture configuration')
    note=dict(first=start,stop=end,sha256=sha(dest),pictures=rows,packets=len(digests))
    with receipt.open('x') as out:
        json.dump(note,out,indent=2)
    print('Checked',end-start,'frames',note['sha256'],flush=True)


def sources(folder,ranges):
    for a,b in ranges:
        p=path_for(folder,a)
        note=json.loads(p.with_suffix('.checks.json').read_text())
        if [r['frame'] for r in note['pictures']]!=list(range(a,b)):
            raise ValueError(('Incorrect range',a))
        if len({r['bgr48le_sha256'] for r in note['pictures']})!=b-a:
            raise ValueError(('Unexpected exact duplicates',a))
        if (a,b)!=ARRIVAL and (note.get('first'),note.get('stop'),note.get('packets'))!=(a,b,b-a):
            raise ValueError(('Unexpected reel clock',a))
        if (a,b)!=ARRIVAL and sha(p)!=note.get('sha256'):
            raise ValueError(('Reel digest changed',a))
        if (a,b)==ARRIVAL:
            if (note['width'],note['height'],note['fps'])!=(1920,1080,24):
                raise ValueError('Unexpected finishing resolution')
            if any(len(r.get('foreground_sha256',''))!=64 for r in note['pictures']):
                raise ValueError('No foreground checks')
            if note['aperture_px']!=8.55 or note['foreground_samples']!=48:
                raise ValueError('Unexpected finishing lens')
        yield a,b,p


def assemble(folder,master,mix,output,*,test=False):
    """Keep all original audio packets, then compare decoded PCM with the WAV."""
    if output.exists():
        raise FileExistsError('Use a new master path')
    ranges=DUST[:1] if test else REELS
    extra=boundaries(master,ranges)
    parts=list(sources(folder,ranges))
    track=deliver.info(mix)
    if (len(track)!=1 or track[0]['codec_name']!='pcm_s24le'
            or int(track[0]['duration_ts'])!=COUNT*2000):
        raise ValueError('Expected the exact 24-bit mix')
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        final=Path(scratch)/'join.mp4'
        # Keep stdout parseable by the frame collector. The shared verifier
        # also prints a human-readable progress message on success.
        with redirect_stdout(sys.stderr):
            replace.splice_reels(master,parts,final,extra_cuts=extra)
            replace.verify(master,parts,final)
        pcm=deliver.audio_hash(final)
        if pcm!=deliver.audio_hash(mix):
            raise ValueError('Audio differs from the signed-off print')
        changed=sum(b-a for a,b in ranges)
        note=dict(mode='splice test' if test else 'release',source=sha(master),master=sha(final),
                  mix=sha(mix),frames=COUNT,ranges=ranges,retained=COUNT-changed,
                  replaced=changed,reels={a:sha(p) for a,b,p in parts},pcm=pcm.decode('ascii'),
                  checked='All packet hashes, joins, decoded picture and 24-bit sound')
        if not test:
            os.link(final,output)
        print(json.dumps(note,indent=2),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('master',type=Path)
    sub=cli.add_subparsers(dest='task',required=True)
    shot=sub.add_parser('reel')
    shot.add_argument('starts',type=int,nargs='+',choices=dict(PICTURES))
    shot.add_argument('--threads',type=int,default=2)
    combine=sub.add_parser('assemble')
    combine.add_argument('mix',type=Path)
    combine.add_argument('output',type=Path)
    combine.add_argument('--test',action='store_true',help='Try just the earliest change and discard')
    sub.add_parser('preflight')
    args=cli.parse_args()
    if args.task=='assemble':
        assemble(args.folder,args.master,args.mix,args.output,test=args.test)
    else:
        print('Checked closed edits at',boundaries(args.master),flush=True)
        if args.task=='reel':
            for start in args.starts:
                render(args.folder,args.master,start,args.threads)
