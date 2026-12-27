"""Compare a complete playback copy to the master after the last encode.

The optional interval is useful for testing an uncut reel with its original
sound. Clips with their own sound fades have different sample values.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
import soundfile as sf

from heart import edit
from heart.sound import verify
from recut import deliver


def sound(master, playback, start, count, wav):
    offset = start * deliver.SAMPLES
    length = count * deliver.SAMPLES
    if deliver.audio_hash(master) != deliver.audio_hash(wav, offset, length):
        raise ValueError('Master mix differs from the WAV')
    reference, rate = sf.read(wav, start=offset, frames=length, dtype='float32')
    if rate != 48000 or reference.shape != (length, 2) or sf.info(wav).subtype != 'PCM_24':
        raise ValueError('Unexpected reference file')
    data = subprocess.check_output([*deliver.FFMPEG, '-threads', '1',
        '-i', str(playback), '-map', '0:a:0', '-f', 'f32le', '-threads', '1', '-'])
    probe = np.frombuffer(data, '<f4').reshape(-1, 2)
    if not length <= len(probe) < length+1024 or not np.isfinite(probe).all():
        raise ValueError('Unexpected decoded AAC length or sample')
    probe = probe[:length]
    tests = []
    # Test each channel independently and repeat at two-second intervals.
    # Analysis windows overlap by one second to include internal joins.
    window = min(rate*2, length)
    starts = sorted({*range(0, length-window+1, rate), length-window})
    for a in starts:
        for channel in range(2):
            x, y = (samples[a:a+window, channel] for samples in (reference, probe))
            if np.max(np.abs(x)) < .0001:
                if np.max(np.abs(y)) > .001:
                    raise ValueError(('Unexpected sound', a, channel))
                continue
            lag, score = verify.alignment(x, y)
            tests.append((lag, score, a, channel))
            if lag or not np.isfinite(score) or score < .99:
                raise ValueError(('Audio alignment', tests[-1]))
    if not tests:
        raise ValueError('No audible windows')
    loudness, peak = verify.edit.original.meter(probe)
    if count == edit.CUTS[-1] and (abs(loudness+16) > .2 or peak >= -1):
        raise ValueError(('Mix level or true peak', loudness, peak))
    return dict(samples=length, checks=len(tests), minimum_correlation=min(t[1] for t in tests),
                max_sample_offset=max(abs(t[0]) for t in tests), lufs=loudness, dBTP=peak)


def picture(master, playback, start, count):
    # Compare all three planes at native size. Round the reference to eight
    # bits independently of the dither used for the playback encode.
    filters = ('[0:v]zscale=rangein=limited:range=limited:dither=none,format=yuv420p[ref];'
               '[1:v][ref]ssim=stats_file=-:shortest=1[out]')
    result = subprocess.check_output([*deliver.FFMPEG, '-threads', '2', '-i', str(master),
        '-threads', '2', '-i', str(playback), '-filter_complex_threads', '1',
        '-filter_complex', filters, '-map', '[out]', '-an', '-f', 'null', '-'], text=True)
    scores = []
    for line in result.splitlines():
        row = dict(item.split(':', 1) for item in line.split() if ':' in item)
        if int(row['n']) != len(scores)+1:
            raise ValueError('Unexpected frame number in comparison')
        scores.append(float(row['All']))
    scores = np.asarray(scores)
    if len(scores) != count or not np.isfinite(scores).all():
        raise ValueError('Incomplete comparison')
    by_reel = []
    for left, right in zip(edit.CUTS, edit.CUTS[1:]):
        section = scores[max(0, left-start):min(count, max(0, right-start))]
        if len(section):
            by_reel.append(dict(start=max(left, start), mean=round(float(section.mean()), 6),
                                minimum=float(section.min())))
    worst = start + int(np.argmin(scores))
    if scores.min() < .90:
        raise ValueError(('Inspect playback frame', worst, float(scores.min())))
    return dict(pictures=count, mean_ssim=round(float(scores.mean()), 6),
                min_ssim=float(scores.min()), lowest_frame=worst, reels=by_reel)


def compare(master, playback, wav, start=0, end=edit.CUTS[-1]):
    if not 0 <= start < end <= edit.CUTS[-1]:
        raise ValueError('Edit interval')
    count = end - start
    deliver.check(master, count)
    deliver.check(playback, count, master=False)
    result = dict(sound=sound(master, playback, start, count, wav),
                  picture=picture(master, playback, start, count))
    print(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('playback', type=Path)
    parser.add_argument('wav', type=Path)
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--end', type=int, default=edit.CUTS[-1])
    compare(**vars(parser.parse_args()))
