"""Make a full AVC screening, light screening and private extracts.

The clock is one picture per 2,000 stereo samples. All inputs and outputs
are local. Only the full and compact screenings carry optional subtitles.
"""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
import json
import os
import subprocess as sp
from tempfile import TemporaryDirectory

import av
import numpy as np
import soundfile as sf

from heart import compare
from heart.sunrise.screening import FF, CLOCK, LIMIT, encoder, optional, decode, require
from heart.welcome.replace import packets
from heart.west.release import COUNT, sha
from recut import deliver

# Closed groups on the AVC clock, nearest outside the HEVC edit.
RANGES = ((1419, 2041), (3497, COUNT))
# The third chapter ends in the pause after the revised cue, before the
# next speaker enters. Keep all seven chapters contiguous.
CHAPTERS = {3:(1278, 1764), 4:(1764, 2137), 7:(3402, COUNT),
            'crossing':(1548, 2137), 'landing':(3528, COUNT), 'bridge':(1536, 1872)}


def check_picture(file, count):
    v = deliver.info(file)[0]
    require(v['codec_name'] == 'h264' and v['codec_tag_string'] == 'avc1'
            and v['pix_fmt'] == 'yuv420p' and v['color_range'] == 'tv', 'AVC format')
    require((v['width'], v['height']) == (1920, 1080)
            and v['time_base'] == '1/24000' and v['duration_ts'] == count*1000
            and v['r_frame_rate'] == v['avg_frame_rate'] == '24/1'
            and v['start_pts'] == 0 and int(v['nb_frames']) == count, 'AVC clock')
    require(all(v['color_'+k] == 'bt709' for k in ('primaries','transfer','space')),
            'AVC colour tags')
    return deliver.packets(file, count)


def crop(source, first, count, threads):
    return [*FF, '-filter_threads', '1', '-threads', str(min(threads, 3)),
            '-ss', '%.9f' % (first/24), '-i', str(source), '-map', '0:v:0',
            '-frames:v', str(count), '-an', '-sn', '-map_metadata', '-1',
            '-map_chapters', '-1']


def full_part(source, first, count, threads, path):
    # Keep the existing picture parameter set. A constant rate-control
    # zone gives more bits to the new shots without changing that header.
    sp.run([*crop(source, first, count, threads), *encoder(threads),
            '-crf', '14', '-x264-params', f'zones=0,{count-1},b=1.26',
            *CLOCK, str(path)], check=True)
    return check_picture(path, count)


def join_avc(previous, source, dest, ranges):
    """Use checked H.264 starts only, with no picture crossing the edit."""
    remap = {n:a for a,b in ranges for n in range(a,b)}
    edges = set(sum(ranges, ()))
    opts = {'video_track_timescale':'24000', 'movie_timescale':'48000',
            'movflags':'+faststart'}
    with ExitStack() as stack:
        src = stack.enter_context(av.open(str(previous)))
        target = stack.enter_context(av.open(str(dest), 'w', options=opts))
        stream, = src.streams.video
        out = target.add_stream_from_template(stream)
        out.time_base = stream.time_base
        parts = {}
        for a,b in ranges:
            shot = stack.enter_context(av.open(str(source[a])))
            st, = shot.streams
            require(st.codec_context.extradata == stream.codec_context.extradata,
                    'AVC parameter mismatch')
            parts[a] = iter(packets(shot, st, a, b-a))
        n=0
        for pkt in src.demux(stream):
            if pkt.dts is None:
                continue
            require(pkt.dts == (n-2)*1000 and pkt.pts%1000 == 0, 'AVC timestamp error')
            require(n not in edges or pkt.is_keyframe and pkt.pts == n*1000,
                    'AVC join is not an independent group')
            require(remap.get(n) == remap.get(pkt.pts//1000), 'Open group at an AVC join')
            if n in remap:
                pkt = next(parts[remap[n]])
            pkt.stream = out
            target.mux(pkt)
            n+=1
        require(n == COUNT and all(next(g, None) is None for g in parts.values()),
                'AVC length error')


def full(master, previous, work, threads):
    expected = check_picture(previous, COUNT)
    fresh = {}
    for a,b in RANGES:
        part = work / f'section-{a}.mp4'
        expected[a:b] = full_part(master, a, b-a, threads, part)
        fresh[a] = part
        print('Encoded', a, 'through', b-1, flush=True)
    picture = work / 'silent.mp4'
    join_avc(previous, fresh, picture, RANGES)
    require(expected == check_picture(picture, COUNT), 'AVC packets changed at assembly')
    return picture


def compact(master, work, threads):
    """Two passes over the whole film let complex city views use more bytes."""
    out = work/'light.mp4'
    # Reserve 320 kb/s for stereo and the measured table/caption overhead.
    kbps = int((LIMIT-630000)*8/162000-320)
    args = [*crop(master, 0, COUNT, threads), *encoder(threads, small=True),
            '-b:v', f'{kbps}k', '-passlogfile', str(work/'pass')]
    sp.run([*args, '-pass', '1', '-f', 'null', '-'], check=True)
    print('Compact analysis passed', flush=True)
    sp.run([*args, '-pass', '2', *CLOCK, str(out)], check=True)
    check_picture(out, COUNT)
    return out


def mux(silent, wav, srt, out):
    sp.run([*FF, '-i', str(silent), '-i', str(wav), '-i', str(srt),
            '-map', '0:v:0', '-map', '1:a:0', '-map', '2:s:0',
            '-map_metadata', '-1', '-map_chapters', '-1', '-c:v', 'copy',
            '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-threads:a', '1',
            '-c:s', 'mov_text', '-metadata:s:s:0', 'language=eng',
            '-metadata:s:s:0', 'handler_name=English', '-disposition:s:0', '0',
            *CLOCK, str(out)], check=True)
    optional(out)
    require(check_picture(silent, COUNT) == check_picture(out, COUNT),
            'Picture packets differ after caption mux')
    _, a, s = deliver.info(out)
    require(a['codec_name'] == 'aac' and a['time_base'] == '1/48000'
            and a['start_pts'] == 0 and a['duration_ts'] == COUNT*2000
            and a['channels'] == 2 and int(a['sample_rate']) == 48000, 'AAC clock')
    require(s['codec_name'] == 'mov_text' and s['tags']['language'] == 'eng'
            and not s['disposition']['default'], 'Caption format or default flag')
    text = sp.check_output([*FF, '-i', str(out), '-map', '0:s:0', '-f', 'srt', '-'],
                           text=True).replace('\r', '').strip()
    require(text == srt.read_text().strip() and len(text.split('\n\n')) == 19,
            'Captions differ after mux')


def screening(master, wav, srt, output, previous=None, threads=3):
    if output.exists():
        raise FileExistsError('Use a new screening name')
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        path = work/'screen.mp4'
        silent = full(master, previous, work, threads) if previous else compact(master, work, threads)
        mux(silent, wav, srt, path)
        require(previous or path.stat().st_size < LIMIT, 'Compact file is over the limit')
        # The structural comparison decodes both entire picture tracks.
        checks = dict(audio=compare.sound(master, path, 0, COUNT, wav),
                      video=compare.picture(master, path, 0, COUNT), captions=19,
                      previous_packets=COUNT-sum(b-a for a,b in RANGES) if previous else 0,
                      sha256=sha(path), bytes=path.stat().st_size)
        print(json.dumps(checks, indent=2), flush=True)
        os.link(path, output)


def audio_match(wav, dest, a, b):
    count = (b-a)*2000
    x, rate = sf.read(wav, start=a*2000, frames=count, dtype='float32')
    y=np.frombuffer(sp.check_output([*FF,'-i',str(dest),'-map','0:a','-f','f32le','-']),
                    '<f4').reshape(-1,2)
    require(rate==48000 and count<=len(y)<count+1024, 'Unexpected excerpt audio length')
    starts = sorted({*range(24000,count-120000,48000), count-120000})
    tests = [compare.verify.alignment(x[i:i+96000,k], y[i:i+96000,k])
             for i in starts for k in range(2)]
    require(all(lag==0 and score>.985 for lag,score in tests), 'Excerpt sync')
    return dict(windows=len(tests), correlation=min(r[1] for r in tests), offset=0)


def extract(master, wav, first, stop, output, threads=3):
    """Use clean score handles for chapter boundaries, avoid cutting through words."""
    require(0<=first<stop<=COUNT and stop-first>=96 and not output.exists(), 'Clip extent')
    with TemporaryDirectory(dir=output.parent) as tmp:
        work=Path(tmp)
        path=work/'clip.mp4'
        length=stop-first
        seconds=length/24
        video=work/'video.mp4'
        # Keep encoder timing separate from the audio endpoint.
        full_part(master, first, length, threads, video)
        fades = 'afade=in:st=0:d=0.16'
        if stop<COUNT:
            fades += f',afade=out:st={seconds-.23:.9f}:d=0.23'
        af = f'atrim=start_sample={first*2000}:end_sample={stop*2000},asetpts=PTS-STARTPTS,{fades}'
        sp.run([*FF,'-i',str(video),'-i',str(wav),'-map','0:v:0','-map','1:a:0',
                '-map_metadata','-1','-map_chapters','-1','-c:v','copy','-af',af,
                '-c:a','aac','-b:a','320k','-ar','48000','-threads:a','1',*CLOCK,str(path)],
               check=True)
        deliver.check(path, length, master=False)
        decode(path)
        info=dict(start=first, stop=stop, count=length, bytes=path.stat().st_size,
                  sha256=sha(path), **audio_match(wav,path,first,stop))
        print(json.dumps(info, indent=2), flush=True)
        os.link(path,output)


if __name__ == '__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('master',type=Path)
    cli.add_argument('wav',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--threads',type=int,default=3)
    sub=cli.add_subparsers(dest='step',required=True)
    film=sub.add_parser('film')
    film.add_argument('srt',type=Path)
    film.add_argument('--previous',type=Path)
    clip=sub.add_parser('clip')
    clip.add_argument('first',type=int)
    clip.add_argument('stop',type=int)
    args = vars(cli.parse_args())
    (screening if args.pop('step')=='film' else extract)(**args)
