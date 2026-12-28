"""Finish the Morning viewing copies without retranscoding the earlier film.

Use the joined 10-bit master as picture source, with an earlier AVC file
of the same type for each target. Copy the AAC and optional captions intact.
"""
import argparse
import hashlib
from fractions import Fraction
from pathlib import Path
import struct
import subprocess as sp
import tempfile

import av
from heart.welcome.replace import packets
from recut import deliver

RATE = 24
# The last independent group begins 31 pictures before the HEVC edit.
FIRST = 3497
END = 3888
TAIL = END - FIRST
CLIP = 3402
LIMIT = 100 * 1024**2
FF = ['ffmpeg', '-hide_banner', '-nostdin', '-xerror', '-loglevel', 'error', '-n']
CLOCK = ['-video_track_timescale', '24000', '-movie_timescale', '48000',
         '-movflags', '+faststart']
FILTER = 'zscale=rangein=limited:range=limited:dither=ordered,format=yuv420p'
require = deliver.require


def encoder(threads, small=False):
    """Keep the parameter sets of the prior H.264 stream."""
    return ['-vf', FILTER, '-c:v', 'libx264', '-preset', 'fast' if small else 'medium',
            '-tune', 'film', '-threads:v', str(threads), '-profile:v', 'high',
            '-level:v', '4.0' if small else '4.1', '-refs', '2' if small else '4',
            '-maxrate', '14M' if small else '30M', '-bufsize', '21M' if small else '36M',
            '-g', '48', '-keyint_min', '12', '-color_range', 'tv', '-color_primaries', 'bt709',
            '-color_trc', 'bt709', '-colorspace', 'bt709']


def source_from(source, start):
    return [*FF, '-threads', '2', '-filter_threads', '1', '-ss', '%.9f' % (start / RATE),
            '-i', str(source)]


def budget(prior):
    """Allow for the unchanged video, audio, subtitles and container overhead."""
    with av.open(str(prior)) as src:
        removed = sum(p.size for j, p in enumerate(src.demux(video=0)) if j >= FIRST)
    room = LIMIT - prior.stat().st_size + removed - 48 * 1024
    require(room > 0, 'The earlier movie does not leave space for the closing reel')
    return room


def avc(source, prior, work, small, threads):
    root = [*source_from(source, FIRST), '-map', '0:v:0', '-an', '-sn',
            '-frames:v', str(TAIL), '-map_metadata', '-1', *encoder(threads, small)]
    if not small:
        tail = work / 'picture.mp4'
        sp.run([*root, '-crf', '14', *CLOCK, str(tail)], check=True)
        return tail
    # Match the starting quantizer of the two-pass source. A single zone
    # varies the allocation without changing the parameter sets. Measure
    # actual compressed bytes, then refine only the short reel if needed.
    room = budget(prior)
    gain, lo, hi, best = 1.86, 0., None, None
    for i in range(5):
        path = work / f'picture-{i}.mp4'
        zone = 'zones=0,%d,b=%.5f' % (TAIL-1, gain)
        sp.run([*root, '-crf', '27', '-x264-params', zone, *CLOCK, str(path)], check=True)
        size = path.stat().st_size
        print('Viewing reel', size, 'bytes of', room, 'gain', round(gain, 5), flush=True)
        if size <= room:
            best, lo = path, gain
            if size > room * .90:
                break
        else:
            hi = gain
        if lo and hi:
            gain = (lo + hi) / 2.
        else:
            gain *= max(.5, min(1.8, (.955 * room / size) ** .70))
    if best is None:
        raise ValueError('Closing reel does not fit')
    return best


def remux(prior, tail, out):
    """Keep the caption time base, AAC priming and final partial packet."""
    opts = {'video_track_timescale': '24000', 'movie_timescale': '48000',
            'movflags': '+faststart'}
    with (av.open(str(prior)) as src, av.open(str(tail)) as reel,
          av.open(str(out), 'w', options=opts) as mux):
        v, a, s = src.streams
        require([st.type for st in (v, a, s)] == ['video', 'audio', 'subtitle'], 'stream order')
        (rv,) = reel.streams
        require(v.codec_context.extradata == rv.codec_context.extradata, 'H.264 configuration')
        streams = [mux.add_stream_from_template(st) for st in src.streams]
        for old, new in zip(src.streams, streams):
            new.time_base = old.time_base
            new.metadata['language'] = old.metadata.get('language', 'und')
            new.disposition = old.disposition
        groups = packets(reel, rv, FIRST, TAIL)
        n = 0
        for pkt in src.demux():
            if pkt.dts is None:
                continue
            idx = pkt.stream.index
            if idx == 0:
                if n == FIRST:
                    require(pkt.is_keyframe and pkt.pts == FIRST * 1000, 'Missing key frame')
                require(pkt.dts == (n-2)*1000 and (pkt.pts < FIRST*1000) == (n < FIRST),
                        'Open group across edit')
                if n >= FIRST:
                    pkt = next(groups)
                n += 1
            pkt.stream = streams[idx]
            mux.mux(pkt)
        require(n == END and next(groups, None) is None, 'Incomplete group')


def atoms(f, lo, hi, kind):
    """Read the direct children of one ISO media container."""
    while lo + 8 <= hi:
        f.seek(lo)
        size, tag = struct.unpack('>I4s', f.read(8))
        head = 8
        if size == 1:
            require(lo + 16 <= hi, 'Incomplete 64-bit media header')
            size, = struct.unpack('>Q', f.read(8))
            head = 16
        elif size == 0:
            size = hi-lo
        require(head <= size <= hi-lo, 'Bad container atom')
        if tag == kind:
            yield lo+head, lo+size
        lo += size
    require(lo == hi, 'Incomplete container atom')


def optional(path):
    """FFmpeg may default the first caption track on. Clear just that flag."""
    with av.open(str(path)) as file:
        st, = file.streams.subtitles
        if not int(st.disposition) & 1:
            return
        ordinal, track_id = st.index, st.id
    with path.open('r+b') as f:
        moov, = atoms(f, 0, path.stat().st_size, b'moov')
        tracks = list(atoms(f, *moov, b'trak'))
        pos, end = next(atoms(f, *tracks[ordinal], b'tkhd'))
        f.seek(pos)
        version, _, _, flags = f.read(4)
        require(version in (0, 1) and flags & 1, 'Unexpected track flags')
        at = pos + (20 if version else 12)
        require(at+4 <= end, 'Missing track ID')
        f.seek(at)
        require(int.from_bytes(f.read(4), 'big') == track_id, 'Unexpected caption track')
        f.seek(pos+3)
        f.write(bytes([flags & 254]))


def fingerprint(path):
    with av.open(str(path)) as f:
        result = [[] for _ in f.streams]
        for pkt in f.demux():
            if pkt.size:
                result[pkt.stream.index].append((pkt.pts, pkt.dts, pkt.duration,
                                                 hashlib.sha256(bytes(pkt)).digest()))
        return result


def audio(samples):
    # AAC duration can round by a sample before the movie edit list.
    # Verify packet positions and content here and decoded samples below.
    return [p[:2]+p[3:] for p in samples]


def decode(path):
    sp.run([*FF, '-threads', '3', '-i', str(path), '-map', '0:v', '-map', '0:a',
            '-f', 'null', '-'], check=True)


def audit(prior, out, tail, small):
    a, b = fingerprint(prior), fingerprint(out)
    require(len(a) == len(b) == 3 and a[2] == b[2], 'Captions changed')
    require(audio(a[1]) == audio(b[1]), 'Audio packets changed')
    require(deliver.audio_hash(prior) == deliver.audio_hash(out), 'Audio samples changed')
    require(a[0][:FIRST] == b[0][:FIRST], 'Earlier pictures changed')
    require(len(b[0]) == END, 'Length changed')
    require([p[3] for p in b[0][FIRST:]] == [p[3] for p in fingerprint(tail)[0]],
            'Final reel changed')
    require({p[0] for p in b[0]} == set(range(0, END*1000, 1000)), 'Presentation times')
    require(all(dts == (i-2)*1000 and dur == 1000 for i, (_, dts, dur, _) in enumerate(b[0])),
            'Decode times')
    with av.open(str(out)) as f:
        v, au, text = f.streams
        require((v.codec_context.width, v.codec_context.height) == (1920, 1080), 'Dimensions')
        require(v.average_rate == RATE and v.time_base == Fraction(1, 24000), 'Video clock')
        require(text.metadata['language'] == 'eng' and not int(text.disposition) & 1,
                'Optional captions')
        require(au.time_base == Fraction(1, 48000) and au.duration == END*2000, 'Audio clock')
        require(au.start_time == 0 and v.start_time == 0, 'Start of playback')
        require(v.duration == END*1000 and v.codec_context.name == 'h264', 'Viewing video')
    require(not small or out.stat().st_size < LIMIT, 'Viewing copy exceeds size limit')
    decode(out)
    print(FIRST, 'unchanged AVC packets,', TAIL, 'new,', len(b[1]), 'unaltered audio,',
          len(b[2]), 'identical caption packets,', out.stat().st_size, 'bytes', flush=True)


def chapter(master, prior, out, threads):
    sp.run([*source_from(master, CLIP), '-i', str(prior), '-map', '0:v:0', '-map', '1:a:0',
            '-map_metadata', '-1', *encoder(threads), '-crf', '13', '-c:a', 'copy',
            *CLOCK, str(out)], check=True)
    deliver.check(out, END-CLIP, master=False)
    require(audio(fingerprint(prior)[1]) == audio(fingerprint(out)[1]), 'Clip audio packets')
    require(deliver.audio_hash(prior) == deliver.audio_hash(out), 'Clip audio samples')
    decode(out)
    print(END-CLIP, 'pictures with the existing chapter audio', flush=True)


def build(src, play, out, small=False, clip=False, threads=3):
    if threads <= 0 or (small and clip) or out.suffix.lower() != '.mp4':
        raise ValueError('Choose one type of MP4 and a positive thread count')
    if out.exists():
        raise FileExistsError('Choose a new output name')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as root:
        work = Path(root)
        target = work / 'screening.mp4'
        if clip:
            chapter(src, play, target, threads)
        else:
            tail = avc(src, play, work, small, threads)
            remux(play, tail, target)
            optional(target)
            audit(play, target, tail, small)
        out.hardlink_to(target)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path, help='New master')
    cli.add_argument('play', type=Path, help='Matching prior viewing file or chapter')
    cli.add_argument('output', type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--small', action='store_true')
    mode.add_argument('--chapter', action='store_true')
    cli.add_argument('--threads', type=int, default=3)
    q = cli.parse_args()
    build(q.source, q.play, q.output, q.small, q.chapter, q.threads)
