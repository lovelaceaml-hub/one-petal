"""Lay the two halves of a private pickup across the two-city reflection.

One existing cue changes. Restore the undisturbed base first. Never filter
the full track when replacing just one line. Preserve signed 24-bit samples
outside the approved region, and time the consonants from the new audio.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal, ndimage

from heart.sound.edit import N, SR, S, MUSIC, amp, room, original, shelf
from heart.sound.pickups import pcm, digest

A, B = S(65.68), S(73.90)
START, SECOND = 67.75, 70.82
PAUSE = 1.202
SPEED = .91


def phrase(path, speed=SPEED):
    x, rate = sf.read(path)
    if (x.ndim != 1 or abs(len(x) / rate - 2.4) > .002 or
            not np.isfinite(x).all() or not .80 < speed <= 1):
        raise ValueError('Check the selected dry take and speed')
    x = signal.resample_poly(x, SR, rate, window=('kaiser', 10.))
    x = signal.sosfiltfilt(signal.butter(2, 62, 'highpass', fs=SR, output='sos'), x)
    # Stretch one continuous recording before introducing the longer pause.
    # Pad the beginning for the analysis window, and trim both handles.
    x = np.pad(x, (S(.12), S(.22)))
    if speed != 1.:
        x = original.ff(x, 'rubberband=tempo=%.6f:transients=mixed:window=long:'
                        'pitchq=quality:channels=together' % speed)
    x = shelf(x[S(.12 / speed):S(2.52 / speed)], -1.25, 4600.)
    # Within the actual breath, locate a low-amplitude interval for the edit.
    quiet = signal.fftconvolve(x * x, np.ones(S(.024)), mode='same')
    low, high = S((PAUSE - .077) / speed), S((PAUSE + .026) / speed)
    cut = low + np.argmin(quiet[low:high])
    halves = [x[:cut].copy(), x[cut:].copy()]
    for y in halves:
        y[:S(.015)] *= original.ramp(S(.015))
        y[-S(.022):] *= original.ramp(S(.022))[::-1]
    # Ride a strong leading vowel and bring up the quieter half without
    # flattening the final consonants or running a limiter across the score.
    for j, y in enumerate(halves):
        y *= amp((-15.38, -15.98)[j] - original.level(y))
        peak = ndimage.maximum_filter1d(np.abs(y), S(.052))
        gain = np.minimum(1., .65/np.maximum(peak, 1.e-8))
        y *= ndimage.uniform_filter1d(gain, S(.031))
    return halves, int(cut)


def mix(previous, base, take, out, start=START, second=SECOND, speed=SPEED):
    if out.exists() or any((p / '.git').exists() for p in out.resolve().parents):
        raise ValueError('Use a fresh private output folder')
    ref = pcm(previous, N)
    bed = pcm(base, N)
    if (not np.array_equal(ref[S(64.):A], bed[S(64.):A]) or
            not np.array_equal(ref[S(71.75):S(74.)], bed[S(71.75):S(74.)])):
        raise ValueError('The base must match the neighboring master')
    pieces, cut = phrase(take, speed)
    onsets = [S(start), S(second)]
    if not A < onsets[0] < onsets[0]+len(pieces[0]) < onsets[1] < onsets[1]+len(pieces[1]) < B:
        raise ValueError('Check the phrase edit')
    voice = np.zeros(B-A)
    env = np.zeros(B-A)
    ranges = []
    for i, (start_sample, x) in enumerate(zip(onsets, pieces, strict=True)):
        off = start_sample-A
        voice[off:off+len(x)] = x
        # Audio alignment, not the model's rounded word boundaries.
        head = off + S(.05/speed) if not i else off + S(1.232/speed) - cut
        tail = off + S(1.115/speed) if not i else off + S(2.135/speed) - cut
        ranges.append([head+A, tail+A])
        original.ducks(env, head, tail, -6.2747, .57, 1.07 if not i else 1.50)
    if env[0] or env[-1]:
        raise ValueError('Room or gain tail reaches an edit boundary')
    ir = original.read(MUSIC/'voice/hall.wav', mono=True)[:S(1.4)]
    direct = room(voice[:, None], ir, -23.)
    direct[-S(.18):] *= original.ramp(S(.18))[::-1, None]
    result = bed[A:B].astype(float)/2**31 * amp(env[:, None]) + direct
    if not np.isfinite(result).all() or np.abs(result).max() > .87:
        raise ValueError('Check sound headroom')
    data = ref.copy()
    data[A:B] = np.int32(np.rint(result*2**23)) * 256
    out.mkdir(parents=True)
    sf.write(out/'mix.wav', data, SR, subtype='PCM_24')
    sf.write(out/'cue.wav', data[A:B], SR, subtype='PCM_24')
    sf.write(out/'dry.wav', voice, SR, subtype='FLOAT')
    if not np.array_equal(pcm(out/'mix.wav', N), data):
        raise ValueError('PCM round-trip failed')
    info = dict(bounds=[A, B], onsets=onsets, split=cut, speed=speed,
                marks=[[a/SR, b/SR] for a, b in ranges],
                room=-23., dip=-6.2747, attack=.57, release=[1.07, 1.5],
                source_pcm=digest(ref), base_pcm=digest(bed),
                cue_pcm=digest(data[A:B]), result_pcm=digest(data))
    (out/'placement.json').write_text(json.dumps(info, indent=2)+'\n')
    print('Voice ranges', np.round(info['marks'], 3), 'peak',
          round(float(original.db(np.abs(result).max())), 2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    for arg in ('previous', 'base', 'take', 'out'):
        cli.add_argument(arg, type=Path)
    cli.add_argument('--start', type=float, default=START)
    cli.add_argument('--second', type=float, default=SECOND)
    cli.add_argument('--speed', type=float, default=SPEED)
    mix(**vars(cli.parse_args()))
