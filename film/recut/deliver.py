"""Join silent reels and the private mix, check every packet and make a viewing copy."""
import argparse
import json
import os
from pathlib import Path
import subprocess as sp

from recut.picture import CUTS, FOLDER, WD, reel

RATE = 24
SAMPLES = 48000 // RATE
SOUND = WD / 'sound' / 'day-final.wav'
FFMPEG = ['ffmpeg', '-nostdin', '-y', '-v', 'error', '-xerror']
TAIL = ['-video_track_timescale', '24000', '-movflags', '+faststart',
        '-map_metadata', '-1', '-map_chapters', '-1']


def require(condition, label):
    if not condition:
        raise ValueError(label)


def info(path):
    return json.loads(sp.check_output(['ffprobe', '-v', 'error', '-show_streams',
                                      '-of', 'json', str(path)]))['streams']


def packets(path, count):
    # Check presentation order separately from the encoder's B-frame ordering.
    data = sp.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                            '-show_packets', '-show_entries', 'packet=pts,dts,duration,data_hash',
                            '-show_data_hash', 'sha256', '-of', 'json', str(path)])
    entries = json.loads(data)['packets']
    require(len(entries) == count, 'packet count')
    require(sorted(p['pts'] for p in entries) == list(range(0, 1000*count, 1000)), 'presentation time')
    first = entries[0]['dts']
    require(all(p['dts'] == first + 1000*i and p['duration'] == 1000 for i,p in enumerate(entries)),
            'decode time')
    return [p['data_hash'] for p in entries]


def audio_hash(path, first=0, length=None):
    args = [*FFMPEG, '-i', str(path), '-map', '0:a:0']
    if length is not None:
        args.extend(['-af', 'atrim=start_sample=%d:end_sample=%d' % (first, first+length)])
    return sp.check_output([*args, '-c:a', 'pcm_s24le', '-f', 'hash', '-hash', 'sha256', '-']).strip()


def check(path, count, master=True, silent=False):
    streams = info(path)
    require(len(streams) == (1 if silent else 2), 'unexpected tracks')
    v = streams[0]
    require(v['codec_type'] == 'video' and v['codec_name'] == ('hevc' if master else 'h264'), 'video')
    require(v['pix_fmt'] == ('yuv420p10le' if master else 'yuv420p'), 'colour precision')
    require(v['codec_tag_string'] == ('hvc1' if master else 'avc1'), 'sample entry')
    require(v['width'] == 1920 and v['height'] == 1080, 'resolution')
    require(v['time_base'] == '1/24000' and v['duration_ts'] == count*1000, 'duration')
    require(v['r_frame_rate'] == v['avg_frame_rate'] == '24/1', 'rate')
    require(v['start_pts'] == 0 and int(v['nb_frames']) == count, 'frames')
    require(v['color_range'] == 'tv' and all(v['color_'+c] == 'bt709'
                                            for c in ('primaries', 'transfer', 'space')), 'colour tags')
    if not silent:
        a = streams[1]
        require(a['codec_type'] == 'audio' and a['codec_name'] == ('alac' if master else 'aac'), 'audio')
        require(a['channels'] == 2 and int(a['sample_rate']) == 48000 and
                a['time_base'] == '1/48000', 'audio format')
        require(a['start_pts'] == 0 and a['duration_ts'] == count*SAMPLES, 'audio timing')
        if master:
            require(int(a['bits_per_raw_sample']) == 24, 'mix precision')
    return packets(path, count)


def master(dest, start=0, end=CUTS[-1]):
    """A partial range is useful for testing, with both ends on reel boundaries."""
    require(start in CUTS and end in CUTS and start < end, 'reel boundary')
    order = FOLDER / ('join-%04d-%04d.ffconcat' % (start, end))
    expected = []
    with order.open('w') as out:
        print('ffconcat version 1.0', file=out)
        for left, right in zip(CUTS, CUTS[1:]):
            if left < start or right > end:
                continue
            path = reel(left, right)
            expected.extend(check(path, right-left, silent=True))
            print('file ' + path.name, file=out)
            print('duration %.12f' % ((right-left)/RATE), file=out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_suffix('.checking.mp4')
    select = 'atrim=start_sample=%d:end_sample=%d,asetpts=PTS-STARTPTS' % (start*SAMPLES,end*SAMPLES)
    sp.run([*FFMPEG, '-f', 'concat', '-safe', '1', '-i', str(order), '-i', str(SOUND),
            '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-tag:v', 'hvc1',
            '-af', select, '-c:a', 'alac', '-sample_fmt', 's32p', *TAIL, str(temp)], check=True)
    count = end-start
    require(check(temp, count) == expected, 'picture content or order changed during join')
    require(audio_hash(temp) == audio_hash(SOUND, start*SAMPLES, count*SAMPLES), 'mix changed')
    temp.replace(dest)
    print('Joined and verified', count, 'picture packets and', count*SAMPLES, 'stereo samples', flush=True)


def viewing(src, dest, kbps=6400, threads=3):
    """Two passes share the picture budget between still and fast-moving sequences."""
    count = int(info(src)[0]['nb_frames'])
    prefix = str(WD / ('view-%d' % os.getpid()))
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_suffix('.checking.mp4')
    args = [*FFMPEG, '-threads', '2', '-filter_threads', '1', '-i', str(src), '-map', '0:v:0',
            '-vf', 'scale=in_range=tv:out_range=tv:flags=accurate_rnd,format=yuv420p',
            '-c:v', 'libx264', '-threads:v', str(threads), '-preset', 'fast', '-tune', 'film',
            '-b:v', '%dk' % kbps, '-g', '48', '-keyint_min', '12', '-bf', '3',
            '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709',
            '-color_trc', 'bt709', '-x264-params', 'colorprim=bt709:transfer=bt709:colormatrix=bt709',
            '-passlogfile', prefix]
    sp.run([*args, '-pass', '1', '-an', '-f', 'null', '-'], check=True)
    print('First pass complete', flush=True)
    sp.run([*args, '-pass', '2', '-map', '0:a:0', '-c:a', 'aac', '-b:a', '320k',
            '-ar', '48000', *TAIL, str(temp)], check=True)
    check(temp, count, master=False)
    temp.replace(dest)
    print('Viewing copy', count, 'frames', dest.stat().st_size, 'bytes', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(required=True)
    join = commands.add_parser('master')
    join.add_argument('dest', type=Path)
    join.add_argument('--start', type=int, default=0)
    join.add_argument('--end', type=int, default=CUTS[-1])
    join.set_defaults(run=master)
    play = commands.add_parser('view')
    play.add_argument('src', type=Path)
    play.add_argument('dest', type=Path)
    play.add_argument('--kbps', type=int, default=6400)
    play.add_argument('--threads', type=int, default=3)
    play.set_defaults(run=viewing)
    kw = vars(cli.parse_args())
    kw.pop('run')(**kw)
