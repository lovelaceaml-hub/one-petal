"""Private delivery verification, no scene data in the source checkout."""

import re
import subprocess as sp
import sys
from collections import Counter

import numpy as np
import soundfile as sf
from common import chapter, checked, drive, full, hashfile, json, k, master, prior, r, w
from heart.compare import sound
from heart.sound.verify import alignment
from heart.sunrise import density
from heart.sunrise.screening import audio, fingerprint
from recut import deliver

ff = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-threads', '2']
Q = k / 'One Petal - Morning Master.mp4'
wav = k / 'One Petal - Morning.wav'
srt = k / 'One Petal - Morning.srt'
N = 3888
report = k / 'Finishing' / 'Verification.json'


def norm(s):
    return s.replace('\r', '').strip()


def captions(movie):
    data = norm(sp.check_output(ff + ['-i', movie, '-map', '0:s:0', '-f', 'srt', '-'], text=True))
    src = norm(srt.read_text())
    assert src == data
    lines = data.split('\n\n')
    assert len(lines) == 19

    def samples(x):
        a, b, c, d = map(int, re.split('[:,]', x))
        return int(((a * 60 + b) * 60 + c) * 48000 + d * 48)

    return [tuple(samples(u) for u in p.splitlines()[1].split(' --> ')) for p in lines]


def phrases(movie, spans):
    src, rate = sf.read(wav, dtype='float32')
    assert src.shape == (N * 2000, 2) and rate == 48000
    buf = sp.check_output(ff + ['-i', movie, '-map', '0:a', '-f', 'f32le', '-'])
    dest = np.frombuffer(buf, '<f4').reshape(-1, 2)
    scores = []
    for a, b in spans:
        for i in range(2):
            lag, score = alignment(src[a:b, i], dest[a:b, i])
            assert lag == 0 and 0.985 < score <= 1
            scores.append(score)
    return dict(phrase_windows=len(scores), minimum_phrase_correlation=float(min(scores)))


def ssim(movie, anchor=0, both=True, label='viewing'):
    # Trim by presentation timestamp after seeking, match the first frame of the clip.
    count = N - anchor
    begin = '%.9f' % (anchor / 24)
    args = ff + ['-ss', begin, '-i', Q, '-threads', '2', '-ss', begin if both else '0', '-i', movie]
    filters = '[0:v]zscale=rangein=limited:range=limited:dither=none,format=yuv420p,setpts=PTS-STARTPTS[ref];[1:v]setpts=PTS-STARTPTS[view];[view][ref]ssim=stats_file=-:shortest=1:repeatlast=0[out]'
    buf = sp.check_output(
        args
        + [
            '-filter_complex_threads',
            '1',
            '-filter_complex',
            filters,
            '-map',
            '[out]',
            '-an',
            '-f',
            'null',
            '-',
        ],
        text=True,
    )
    scores = []
    for line in buf.splitlines():
        row = dict(item.split(':', 1) for item in line.split() if ':' in item)
        assert int(row['n']) == len(scores) + 1
        scores.append(float(row['All']))
    values = np.asarray(scores)
    assert len(values) == count and np.isfinite(values).all(), (len(values), count)
    (w / 'tmp' / ('compare-' + label + '.txt')).write_text(buf)
    small = np.argmin(values)
    print(
        label,
        'pictures compared',
        count,
        'minimum',
        values[small],
        'at',
        anchor + small,
        'average',
        values.mean(),
        flush=True,
    )
    assert values.min() > 0.90
    cut = max(0, 3528 - anchor)
    return dict(
        pictures=len(values),
        mean=float(values.mean()),
        min=float(values.min()),
        at=int(small + anchor),
        below_0_90=int((values < 0.9).sum()),
        morning_min=float(values[cut:].min()),
        morning_mean=float(values[cut:].mean()),
        metric='FFmpeg SSIM at 1920x1080 against the limited-range 10-bit master converted to yuv420p',
    )


def timing(movie, expected):
    streams = deliver.info(movie)
    v, a = streams[:2]
    assert v['r_frame_rate'] == v['avg_frame_rate'] == '24/1' and int(v['nb_frames']) == expected
    assert v['start_pts'] == 0 and v['time_base'] == '1/24000' and v['duration_ts'] == expected * 1000
    assert (
        v['width'] == 1920
        and v['height'] == 1080
        and v['color_range'] == 'tv'
        and v['color_space'] == 'bt709'
    )
    assert a['start_pts'] == 0 and a['time_base'] == '1/48000' and a['duration_ts'] == expected * 2000
    if len(streams) > 2:
        t = streams[2]
        assert (
            t['codec_name'] == 'mov_text'
            and t['tags']['language'] == 'eng'
            and not t['disposition']['default']
        )
    assert a['channels'] == 2
    return True


def prior_audio(movie, previous, length, isview=True):
    timing(movie, length)
    prior_fp = fingerprint(previous)
    now = fingerprint(movie)
    assert len(now[0]) == length
    assert audio(prior_fp[1]) == audio(now[1])
    assert deliver.audio_hash(movie) == deliver.audio_hash(previous)
    if isview:
        assert prior_fp[0][:3497] == now[0][:3497]
        assert prior_fp[2] == now[2]
        assert now[0][3497][0] == 3497 * 1000
    return {
        'audio_packets': len(now[1]),
        'audio_decode_matches': True,
        'identical_caption_packets': len(now[2]) if isview else 0,
        'unchanged_video_packets': 3497 if isview else 0,
    }


def score_preview(original):
    print('checking original cue windows and captions', flush=True)
    for movie in [full, drive]:
        timing(movie, N)
        print(movie.name, phrases(movie, captions(movie)), flush=True)


def run():
    checked(master)
    assert not report.exists()
    pre = deliver.check(master, N)
    post = deliver.check(Q, N)
    assert len(post) == len(pre) == N and pre[:3528] == post[:3528]
    assert deliver.audio_hash(master) == deliver.audio_hash(Q) == deliver.audio_hash(wav)
    at = hashfile(Q)
    print('Verified exact audio and first 3528 pictures', flush=True)
    current = {
        field: prior[field]
        for field in [
            'resolution',
            'fps',
            'pictures',
            'duration',
            'captions',
            'master_audio',
            'panel',
            'church_landing_note_preserved',
        ]
    }
    current.update(
        dict(
            edition='Morning arrivals',
            master_sha256=at,
            primary_viewing_file='One Petal - Morning.mp4',
            source_master_sha256=hashfile(master),
            approved_wav_sha256=hashfile(wav),
            approved_srt_sha256=hashfile(srt),
            versions={},
            clips={},
            unchanged='All pictures before frame 3528 in the master. The TV and early-window measurements were inherited after comparing those packets. The master mix and timing are unchanged.',
            picture_revisions=dict(
                first_replaced=3528,
                end_exclusive=3888,
                protected=3528,
                changed=sum(a != b for a, b in zip(pre, post)),
                duration_seconds=15,
            ),
        )
    )
    for key, new, old in [
        ('full', k / 'One Petal - Morning.mp4', full),
        ('drive', k / 'One Petal - Morning Compact.mp4', drive),
    ]:
        checked(old)
        assert key != 'drive' or new.stat().st_size < 104857600
        metrics = prior_audio(new, old, N)
        phrases_test = phrases(new, captions(new))
        metrics.update(
            dict(
                audio=sound(Q, new, 0, N, wav),
                sha256=hashfile(new),
                bytes=new.stat().st_size,
                **phrases_test,
            )
        )
        print(key, 'sound checked, measuring images', flush=True)
        metrics['picture'] = ssim(new, label=key)
        current['versions'][key] = metrics
    for name, clip in prior['clips'].items():
        src = checked(r / 'Clips' / (name + '.mp4'))
        out = k / 'Clips' / src.name
        item = dict(clip)
        if out == k / chapter:
            metrics = prior_audio(out, src, N - 3402, False)
            metrics.pop('identical_caption_packets')
            item.update(metrics)
            item.update(bytes=out.stat().st_size, picture=ssim(out, 3402, False, 'chapter'))
        else:
            assert hashfile(src) == hashfile(out)
        item.update(sha256=hashfile(out))
        current['clips'][name] = item
    rows = json.loads((w / 'qa' / 'all_motion.json').read_text())
    assert len(rows) == 353 and [e['frame'] for e in rows] == list(range(3535, 3888))

    def summary(k):
        group = [e[k] for e in rows if k in e]
        return dict(min=min(group), max=max(group), median=float(np.median(group)))

    pose = (w / 'tmp' / 'walkers.log').read_text().strip().splitlines()[-1]
    assert '13 guests 360 instants' in pose
    shoe = json.loads((w / 'qa' / 'plants.json').read_text())
    assert len(shoe) == 354 and sum(d['code'] == 'pause' for d in shoe) == 4
    assert all(d['drift_mm'] < 0.00001 for d in shoe)
    current['arrival_checks'] = dict(
        exposures=len(rows),
        neighbour_pairs=len(rows) - 1,
        sampling=Counter(density(n) for n in range(3535, 3888)),
        blender_round_trip=pose,
        sole_holds=sum(t['frames'] > 1 for t in shoe),
        sole_drift_under_mm=0.00001,
        checked_path_record=(w / 'tmp' / 'castfinal.log').read_text().splitlines(),
        **{
            name: summary(name)
            for name in ['matte_change', 'mean_light_difference', 'pixels', 'changed']
        },
    )
    with report.open('x') as f:
        json.dump(current, f, indent=2, allow_nan=False)
        f.write('\n')
    print('Verification complete', at, flush=True)


if __name__ == '__main__':
    if 'early' in sys.argv:
        score_preview(master)
    else:
        run()
