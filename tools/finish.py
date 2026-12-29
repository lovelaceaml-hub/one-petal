"""Assemble the approved private 1080p chapters without encoding any picture again.

Run outside Actions, after approval. All media paths must be outside this repository.
python tools/finish.py --mix MIX.wav --out FILM.mp4 FIRST.mp4 SECOND.mp4 ...
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import job
import kit

RATE = 48000
FPS = kit.spec.FPS
SAMPLES = RATE // FPS


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read(*args):
    return subprocess.check_output(args, stdin=subprocess.DEVNULL)


def inspect(path):
    """Return coded picture hashes and display times in decode order."""
    info = json.loads(read('ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path))
    video, sound = info['streams']
    expected = dict(codec_name='hevc', codec_tag_string='hvc1', width=1920, height=1080,
                    pix_fmt='yuv420p10le', color_space='bt709', color_primaries='bt709',
                    color_transfer='bt709', color_range='tv', time_base='1/24000', avg_frame_rate='24/1')
    for key, value in expected.items():
        need(video.get(key) == value, 'Expected %s for %s, got %s' % (value, key, video.get(key)))
    need(sound.get('codec_name') == 'alac' and sound.get('bits_per_raw_sample') == '24' and
         sound['channels'] == 2 and int(sound['sample_rate']) == RATE, 'Expected 24 bit stereo ALAC')
    packets = json.loads(read('ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'packet=pts,dts,duration,data_hash,flags', '-show_data_hash', 'sha256', '-of', 'json', path))['packets']
    count = len(packets)
    need(count and count == int(video['nb_frames']) and 'K' in packets[0]['flags'], 'Incomplete chapter')
    need(sorted(p['pts'] for p in packets) == list(range(0, count * 1000, 1000)) and
         all(p['duration'] == 1000 for p in packets), 'A display time has changed')
    need(all(p['dts'] < q['dts'] for p, q in zip(packets, packets[1:])), 'Decode times out of order')
    need(sound['time_base'] == '1/48000' and int(sound['start_pts']) == 0 and
         int(sound['duration_ts']) == count * SAMPLES, 'Sound and picture clocks differ')
    return [(p['data_hash'], p['pts']) for p in packets]


def pcm(path):
    return read('ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', path, '-map', '0:a:0', '-f', 's24le', '-')


def chapters(files, reference):
    data = []
    for path in files:
        rows = inspect(path)
        i = len(data)
        data.extend((digest, pts + i * 1000) for digest, pts in rows)
        need(pcm(path) == reference[i*SAMPLES*6:len(data)*SAMPLES*6], 'Wrong chapter order or sound')
    need(len(data) * SAMPLES * 6 == len(reference), 'Missing or extra pictures')
    return data


def assemble(files, mix, output):
    root = Path(kit.ROOT).resolve()
    need(not os.environ.get('GITHUB_ACTIONS'), 'Only run on the private computer')
    need(all(root not in p.resolve().parents for p in [*files, mix, output]), 'Keep all media outside the repository')
    need(output.suffix.lower() == '.mp4' and not os.path.lexists(output), 'Choose a new MP4 name')
    track, = json.loads(read('ffprobe', '-v', 'error', '-show_streams', '-of', 'json', mix))['streams']
    need(track['codec_name'] == 'pcm_s24le' and int(track['sample_rate']) == RATE and
         track['channels'] == 2 and int(track['duration_ts']) == kit.spec.N * SAMPLES, 'Wrong mix format or length')
    reference = pcm(mix)
    need(len(reference) == kit.spec.N * SAMPLES * 6, 'Incomplete mix')
    pictures = chapters(files, reference)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        folder = Path(folder)
        lines = []
        for i, movie in enumerate(files):
            link = folder / ('chapter-%03d.mp4' % i)
            link.symlink_to(movie.resolve())
            lines.append("file '%s'\n" % link.name)
        listing = folder / 'cuts.txt'
        listing.write_text(''.join(lines))
        dest = folder / 'film.mp4'
        _, credit, _ = job.credits(voices=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-f', 'concat', '-safe', '1',
            '-i', listing, '-i', mix, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-tag:v', 'hvc1',
            '-c:a', 'alac', '-sample_fmt', 's32p', '-movie_timescale', '24000', '-video_track_timescale',
            '24000', '-map_metadata', '-1', '-metadata', 'title=One Petal', '-metadata', 'comment=Credits. ' + credit,
            '-movflags', '+faststart', dest], check=True)
        need(inspect(dest) == pictures, 'A coded picture or display time changed in the join')
        need(pcm(dest) == reference, 'The stereo mix changed in the join')
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-threads', '3', '-i', dest,
                        '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True)
        os.link(dest, output)
    print('Verified %d pictures and %d audio samples per channel' % (len(pictures), len(reference)//6))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mix', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('files', nargs='+', type=Path)
    a = p.parse_args()
    try:
        assemble(a.files, a.mix, a.out)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        sys.exit(str(e))
