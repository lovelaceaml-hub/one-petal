"""Build Heart's 162 second soundtrack from the original mix, score and Daylight.

All dialogue, caption text and deliverables stay outside version control.
See HANDOFF.md for the command and timing conventions.
"""
from pathlib import Path
import argparse
import csv
import io
import json
import re
import sys

import numpy as np
from scipy import ndimage, signal
import soundfile as sf

MUSIC = Path(__file__).resolve().parents[2] / "music"
sys.path.insert(0, str(MUSIC))
import recut_sound as original

SR = original.SR
FPS = 24
BEAT = original.BEAT / SR
DURATION = 162
N = SR * DURATION
S = original.samples
amp, db, rms = original.amp, original.db, original.rms
ramp, fade = original.ramp, original.faded

# Each entry shifts one of the sixteen Daylight spoken phrases. The shifts apply
# identically to the edited waveform, the captions and the spoken landmark cues.
SHIFTS = (0., 0., 0., 0., 0., 2.45, 3.28, 7.46, 22.36,
          30., 30., 30., 30.2, 36.6, 39.33, 41.19)
WORDS = (3, 3, 4, 4, 5, 5, 6, 7, 8, 9, 10, 12, 13, 14, 14, 15, 15, 15, 16)
# Output start and exclusive end, followed by the corresponding Daylight start.
LOCKED = ((0., 29.25, 0.), (89.5, 114., 59.5), (142., 147., 104.))


def curve(n, knots):
    """A smooth gain curve defined in seconds and dB."""
    result = np.empty(n, dtype=float)
    end, level = knots[0]
    result[:S(end)] = level
    for t, value in knots[1:]:
        a, b = S(end), S(t)
        if b > a:
            result[a:min(b, n)] = (level + (value - level) * ramp(b-a))[:max(0, n-a)]
        end, level = t, value
    result[S(end):] = level
    return amp(result)[:, None]


def room(x, ir, wet_db):
    """Direct stereo sound with a return from the supplied measured hall."""
    y = signal.oaconvolve(x, ir[:, None], axes=0)[:len(x)]
    return x + y * (rms(x) / max(1.e-12, rms(y))) * amp(wet_db)


def shelf(x, depth, hz=4000.):
    k = amp(depth)
    low = signal.sosfiltfilt(signal.butter(2, hz, fs=SR, output="sos"), x, axis=0)
    return low + (x-low)*k


def passage(out, source, at, begin, end, trim=(0., 0.), roll=0.,
            lead=.16, late=.12, ir=None, wet=None):
    """Patch a phrase. Match the outgoing sustained pitch before its next beat."""
    pre = S(lead)
    n = S(at) - pre
    m = S(at + end - begin)
    a = S(begin) - pre
    x = source[a:a+m-n].copy()
    assert len(x) == m-n and a >= 0 and n >= 0
    if roll:
        x = shelf(x, roll)
    if wet is not None:
        x = room(x, ir, wet)
    x *= amp(np.linspace(trim[0], trim[1], len(x)))[:, None]
    if pre:
        before = S(at) - S(.018)
        old = out[before-S(.44):before]
        hold = original.sustain(old, late+.05)
        start = before-S(.022)
        out[start:start+len(hold)] = hold
        mix = ramp(pre+S(late))[:, None]
        x[:len(mix)] *= np.sqrt(mix)
        x[:len(mix)] += out[n:n+len(mix)] * np.sqrt(1.-mix)
    out[n:n+len(x)] = x


def air_texture(x, low, high):
    """Attenuate the tonal part of a section of the existing field recording."""
    band = signal.butter(3, [low, high], btype="bandpass", fs=SR, output="sos")
    x = signal.sosfilt(band, x, axis=0)
    opts = dict(nperseg=6144, noverlap=5376, fs=SR)
    _, _, z = signal.stft(x.T, **opts)
    energy = np.sqrt(np.mean(np.abs(z)**2, axis=0))
    local = ndimage.percentile_filter(energy, 25, (17, 5))
    local = ndimage.gaussian_filter(local, (2.5, 2))
    z *= np.minimum(1., (local / np.maximum(energy, 1.e-10))**1.8)
    _, y = signal.istft(z, **opts)
    y = y.T[:len(x)]
    p = ndimage.uniform_filter1d(np.mean(y*y, axis=1), S(.22))
    y /= np.maximum(p, np.mean(p)*.06)[:, None]**.36
    return y * amp(-44-original.level(y))


def atlantic(score):
    """The ocean tilt and the quieter air over the harbor."""
    out = np.zeros((S(21), 2))
    # Water, branches and air are from the supplied recording.
    water = air_texture(score[S(4.55):S(10.65)], 155, 5500)
    wind = air_texture(score[S(19.7):S(32.2)], 180, 4100)
    air = original.garden(score)
    out[S(2.75):S(8.85)] += fade(water, S(1.1), S(1.5)) * curve(
        len(water), [(0., -12), (1.5, 5), (3.35, 1), (6.1, -6)])
    out[S(5.7):S(18.2)] += fade(wind, S(1.85), S(2.3)) * curve(
        len(wind), [(0., -2), (4., 1), (7., -3), (10.8, 0), (12.5, -4)])
    out[S(4.):S(20.5)] += air * amp(-1.5)
    return out


def route(day, score, ir):
    """A longer crossing, then the Strip. Positions are native score beats."""
    out = np.zeros((N, 2))
    out[:S(38*BEAT)] = day[:S(38*BEAT)]
    def cue(at, old, stop, start_db, end_db, top, **kwargs):
        passage(out, score, at*BEAT, old*BEAT, stop*BEAT, (start_db, end_db),
                top, ir=ir, **kwargs)

    cue(38., 33., 36.5, 0., 1., -1.)
    cue(41.5, 62., 68., 1., -1., -1.)
    # The recorded arch gust at 29.8 s now reaches the camera at 46.20625 s.
    cue(47.5, 30., 36.4, -1., -.5, 0.)
    # Broaden the ocean passage by one eighth. The four-note figure
    # stays open, with the first piano attack at the statue reveal.
    prep = .24
    first = 53.5*BEAT
    x = score[S(36*BEAT-prep):S(46.2*BEAT)]
    # The insects in this recording belong to the church evening only.
    notch = signal.butter(6, [4120, 5890], btype='bandstop', fs=SR, output='sos')
    x = shelf(signal.sosfiltfilt(notch, x, axis=0), -2.5)
    x = original.ff(x, "rubberband=tempo=0.88888889:transients=mixed:"
                        "window=long:phase=laminar:channels=together")
    x = room(x, ir, -14.)
    x *= curve(len(x), [(0., 0.), (4., 1.), (6., 1.5), (9., 1.)])
    x = fade(x, 0, S(.58))
    n = S(first-prep*1.125)
    t = ramp(S(first+.31)-n)[:, None]
    x[:len(t)] *= np.sqrt(t)
    x[:len(t)] += out[n:n+len(t)] * np.sqrt(1.-t)
    out[n:n+len(x)] = x
    cue(65.5, 16., 20.5, -3.5, -2., -2., lead=.51, late=.04)
    cue(70., 60., 70., 3.1, -3., -1., wet=-17., lead=.28, late=.19)
    cue(80., 22., 24., -1., -1., -2.)
    cue(82., 27., 30., -3., -1., -3.)
    cue(85., 33., 36., 0., 0., -1.)
    passage(out, day, 88*BEAT, 56*BEAT, 95*BEAT)
    out[S(44.):S(65.)] += atlantic(score)
    return out


def pullback(music, day, score, ir):
    """Stretch the quiet sustained texture between two original played phrases."""
    at = 127*BEAT
    lead = .32
    source = score[S(36*BEAT-lead):S(41.9*BEAT)]
    x = fade(shelf(source, -3., 3100.), S(.12), S(.41))
    # Keep the far piano octave and both channels at their original pitch.
    slow = original.ff(x, "rubberband=tempo=0.675:transients=smooth:detector=soft:"
                          "window=long:phase=laminar:channels=together")
    slow = room(slow, ir, -8.)
    gain = curve(len(slow), [(0., 1.), (1.5, 1.), (5., 2.), (7.4, 2.5)])
    slow *= gain
    n = S(at) - S(.43)
    # Carry the same bowed chord over the move to a weightless texture.
    end = S(at+.54)
    carry = S(23*BEAT-.43)
    chord = shelf(score[carry:carry+end-n], -5., 4300.)
    begin = ramp(S(.16))[:, None]
    chord *= amp(-3.)
    chord[:len(begin)] *= begin
    chord[:len(begin)] += music[n:n+len(begin)]*(1.-begin)
    music[n:end] = chord
    t = ramp(S(.94))[:, None]
    slow[:len(t)] *= np.sqrt(t)
    slow[:len(t)] += music[n:n+len(t)] * np.sqrt(1-t)
    music[n:n+len(slow)] = slow
    # The original high strings resolve after the words over the heart.
    passage(music, day, at+8., 95*BEAT, 112.85, lead=.35, late=.13)


def morning(music, day, score, ir):
    """From the blossom to the ledge. The quiet ending now has four more seconds."""
    t = 150.7
    # The already played final chord leaves a soft bed of strings under the verse.
    x = score[S(80.38*BEAT):S(83.86*BEAT)]
    x = room(shelf(x, -7., 2600.), ir, -9.)
    x = fade(x, S(.76), S(.42)) * curve(len(x), [(0., -15), (1., -11), (2.75, -7)])
    n = S(t)-S(.63)
    music[n:n+len(x)] += x
    air = original.garden(score)
    music[S(145.):S(161.5)] += air * amp(-1.)
    # The five-note theme comes back as the petal reaches the ledge at 155 s.
    final = day[S(113.03):]
    music[-len(final):] += fade(final, S(.32), 0)


def bed(score, ir):
    day = original.recut(score, ir)
    music = route(day, score, ir)
    pullback(music, day, score, ir)
    morning(music, day, score, ir)
    return music


def milliseconds(value):
    fields = re.fullmatch(r'(\d{2}):(\d{2}):(\d{2}),(\d{3})', value)
    if fields is None:
        raise ValueError('Expected an SRT timestamp')
    h, m, s, ms = map(int, fields.groups())
    return ((h*60+m)*60+s)*1000+ms


def stamp(ms):
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, sub = divmod(rem, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{sub:03d}'


def captions(caption_path, words_path):
    """Shift the private captions and time reference without embedding any text."""
    text = caption_path.read_text(encoding='utf-8-sig').strip()
    groups = re.split(r'\n\s*\n', text)
    blocks, spans = [], []
    for i, (group, delta) in enumerate(zip(groups, SHIFTS, strict=True), 1):
        number, times, words = group.split('\n', 2)
        start, finish = (milliseconds(t)+round(1000*delta) for t in times.split(' --> '))
        if (number != str(i) or not words.strip() or not 0 <= start < finish <= DURATION*1000
                or (spans and start <= spans[-1][1])):
            raise ValueError('Check caption order, duration and overlap')
        blocks.append(f'{i}\n{stamp(start)} --> {stamp(finish)}\n{words}')
        spans.append((start, finish))
    rows = list(csv.reader(words_path.read_text(encoding='utf-8-sig').splitlines()))
    ref = io.StringIO()
    writer = csv.writer(ref, lineterminator='\n')
    writer.writerow(rows[0])
    for row, index in zip(rows[1:], WORDS, strict=True):
        shift = SHIFTS[index-1]
        a, b = [round(1000*(float(t)+shift)) for t in row[1:3]]
        s, e = spans[index-1]
        if not s-30 <= a < b <= e+30:
            raise ValueError('Check spoken cue association')
        writer.writerow([row[0], f'{a/1000:.3f}', f'{b/1000:.3f}', a*FPS//1000,
                         (b*FPS+999)//1000-1])
    return '\n\n'.join(blocks)+'\n', ref.getvalue(), spans


def speech(music, pieces, ir, shifts=SHIFTS):
    """Seat each dry phrase within its new orchestral dynamic."""
    dry = np.zeros(N)
    duck = np.zeros(N)
    timings = []
    keep = {12: -14.35, 13: -18.6, 14: -17.65}
    for n, ((line, start, data, trim), delta) in enumerate(zip(pieces, shifts, strict=True), 1):
        a = start+S(delta)
        b = a+len(data)
        level = original.level(music[a:b])
        target = keep.get(line, np.interp(level, [-26, -16, -10], [-20., -15.9, -14.3])+trim)
        reduction = min(0., target-7.5-level)
        attack, release = (.55, 1.65)
        if line == 12:
            attack, release = (1., 1.14)
        original.ducks(duck, a, b, reduction, attack, release)
        dry[a:b] += data*amp(target-original.level(data))
        voiced = np.flatnonzero(np.abs(data)>amp(-46))
        timings.append(dict(line=line, start=round((a+int(voiced[0]))/SR, 4),
                            end=round((a+int(voiced[-1]))/SR, 4), caption=n))
    wet = signal.oaconvolve(dry, ir)[:N]
    voices = dry + original.hall_gain(dry, wet)*wet
    return music*amp(duck)[:, None]+voices[:, None], timings


def preserve(mix, reference):
    """Choose exact, contiguous Daylight samples. Crossfades occupy handles only."""
    for start, stop, source in LOCKED:
        a, b = S(start), S(stop)
        d, e = S(source), S(source+stop-start)
        # The handles fall between phrases, where the score is in phase.
        if start:
            k = S(.62)
            t = ramp(k)[:, None]
            mix[a-k:a] = mix[a-k:a]*(1-t) + reference[d-k:d]*t
        mix[a:b] = reference[d:e]
        k = S(.68)
        t = ramp(k)[:, None]
        mix[b:b+k] = reference[e:e+k]*(1-t) + mix[b:b+k]*t
    mix[-S(.1):] = 0.
    return mix


def check(audio, reference, timings, spans):
    if audio.shape != (N, 2) or not np.all(np.isfinite(audio)):
        raise ValueError('Stereo sample count or signal is invalid')
    for start, stop, source in LOCKED:
        if not np.array_equal(audio[S(start):S(stop)], reference[S(source):S(source+stop-start)]):
            raise ValueError('Daylight sample mismatch')
    if np.any(audio[-S(.1):]):
        raise ValueError('Expected silence at the end')
    if not all(a['end'] < b['start'] for a, b in zip(timings, timings[1:])):
        raise ValueError('Two phrases overlap')
    for cue, (a, b) in zip(timings, spans, strict=True):
        if abs(cue['start']-a*.001)>.002 or cue['end']>b*.001:
            raise ValueError('Dialogue and captions out of sync')
    landing = 93.75
    if any(cue['start'] <= landing+.5 and cue['end'] >= landing-.5 for cue in timings):
        raise ValueError('Leave the landing clear of dialogue')


def master(raw, reference):
    loud, _ = original.meter(raw)
    gain = -16.-loud
    for attempt in range(3):
        mix = preserve(original.peak(raw*amp(gain)), reference)
        loud, true_peak = original.meter(mix)
        if abs(loud+16.) <= (.15 if attempt == 2 else .05) and true_peak < -1.:
            return mix
        gain += 1.45*(-16.-loud)
    raise ValueError('Review master level')


def save(output, audio, reference, timings, spans):
    sf.write(output, audio, SR, subtype='PCM_24')
    delivered = original.read(output)
    check(delivered, reference, timings, spans)
    loud, true_peak = original.meter(delivered)
    print(f'{DURATION} seconds, {N} samples per channel, {loud} LUFS, {true_peak} dBTP')
    if abs(loud+16.) > .2 or true_peak >= -1.:
        raise ValueError('Review encoded WAV levels')
    audit = dict(seconds=DURATION, frames=DURATION*FPS, sample_rate=SR, samples=N,
                 lufs=loud, dBTP=true_peak, anchors=timings,
                 unchanged_samples_per_channel=sum(S(b-a) for a,b,_ in LOCKED))
    output.with_suffix('.json').write_text(json.dumps(audit, indent=2)+'\n')


def run(mix_path, day_path, score_path, caption_path, words_path, out):
    if any((p/'.git').exists() for p in (out.resolve(), *out.resolve().parents)):
        raise ValueError('Choose a private output directory outside version control')
    path = out/'heart-final.wav'
    if any(path.with_suffix(s).exists() for s in ('.wav', '.csv', '.srt', '.json')):
        raise ValueError('Choose an unused output directory')
    day = original.read(day_path)
    if day.shape != (120*SR, 2):
        raise ValueError('The input Daylight soundtrack should run for two minutes')
    srt, words, spans = captions(caption_path, words_path)
    score = original.read(score_path/'score.wav')
    takes = json.loads((score_path/'voice/takes.json').read_text())['together']
    ir = original.read(score_path/'voice/hall.wav', mono=True)[:S(1.4)]
    lines = original.extract(score, original.read(mix_path), takes, ir)
    music = bed(score, ir)
    raw, timings = speech(music, original.pieces(lines), ir)
    del music, lines
    audio = master(raw, day)
    check(audio, day, timings, spans)
    out.mkdir(parents=True, exist_ok=True)
    save(path, audio, day, timings, spans)
    path.with_suffix('.srt').write_text(srt, encoding='utf-8')
    path.with_suffix('.csv').write_text(words, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mix', type=Path, required=True, help='Original stereo WAV')
    parser.add_argument('--daylight', type=Path, required=True, help='Daylight master WAV')
    parser.add_argument('--captions', type=Path, required=True, help='Daylight SRT')
    parser.add_argument('--words', type=Path, required=True, help='Daylight spoken cue CSV')
    parser.add_argument('--music', type=Path, default=MUSIC, help='Directory with score.wav')
    parser.add_argument('--out', type=Path, required=True, help='Private output directory')
    args = parser.parse_args()
    run(args.mix, args.daylight, args.music, args.captions, args.words, args.out)
