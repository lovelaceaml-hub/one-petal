"""Rebuild two dialogue edits on the private 162-second stereo master."""
import argparse
import csv
import io
import json
from pathlib import Path
import re

import numpy as np
import soundfile as sf

if __package__:
    from . import edit
else:
    import edit

S = edit.S
source = edit.original
# Leave the music between the two edits and the entire ocean reveal untouched.
# Each interval includes handles for both the room and the score recovery.
EDITS = ((33.3, 37.6), (41.55, 45.6))
SHIFTS = edit.SHIFTS[:6] + edit.SHIFTS[7:]


def recut(lines):
    parts = list(source.pieces(lines))
    if [p[0] for p in parts[4:8]] != [5, 5, 6, 6]:
        raise ValueError('Unexpected source edit')
    # Between consonants, before the attack of the second noun.
    word = lines[4][S(1.415):].copy()
    word[:S(.012)] *= edit.ramp(S(.012))
    parts[5] = (5, S(34.58)-S(SHIFTS[5]), source.lengthen(word, 1.18), 0.)
    del parts[6]
    return parts


def text_tracks(captions, cues, marks):
    """Only the island around the two edits changes. Do not log private text."""
    groups = re.split(r'\n\s*\n', captions.strip())
    rows = list(csv.reader(io.StringIO(cues)))
    if (len(groups) != len(edit.SHIFTS) or len(rows) != len(edit.WORDS)+1
            or len(marks) != len(SHIFTS)):
        raise ValueError('Expected the close-up captions and reference cues')
    out, spans = [], []
    start = round(marks[5]['start']*1000)
    end = round(marks[5]['end']*1000)
    for i, group in enumerate(groups, 1):
        number, interval, words = group.split('\n', 2)
        a, b = map(edit.milliseconds, interval.split(' --> '))
        if str(i) != number or not words.strip():
            raise ValueError('Check source numbering and text')
        if i == 7:
            if a != 42678 or len(words.split()) != 1:
                raise ValueError('Unexpected city cue')
            continue
        if i == 5:
            words = words.rstrip().rstrip(',') + ','
        if i == 6:
            if a != 34327 or len(words.split()) != 2:
                raise ValueError('Unexpected desert cue')
            words = words.split()[1]
            a, b = start, max(start+1350, end+300)
        if not 0 <= a < b <= edit.DURATION*1000 or (spans and a <= spans[-1][1]):
            raise ValueError('Invalid caption bounds')
        out.append(f'{len(out)+1}\n{edit.stamp(a)} --> {edit.stamp(b)}\n{words}')
        spans.append((a, b))
    result = io.StringIO()
    writer = csv.writer(result, lineterminator='\n')
    writer.writerow(rows[0])
    for row, original in zip(rows[1:], edit.WORDS, strict=True):
        if original == 7:
            continue
        if original == 6:
            row = [row[0], f'{start/1000:.3f}', f'{end/1000:.3f}',
                   start*edit.FPS//1000, (end*edit.FPS+999)//1000-1]
        first, last = spans[original-1-int(original > 7)]
        a, b = (round(float(t)*1000) for t in row[1:3])
        if not first-30 <= a < b <= last+30:
            raise ValueError('Check spoken word timing')
        writer.writerow(row)
    return '\n\n'.join(out)+'\n', result.getvalue(), spans


def splice(reference, raw):
    """Measure the existing gain between phrases and match both edit handles."""
    if reference.shape != raw.shape or raw.shape != (edit.N, 2):
        raise ValueError('Expected the 162 second stereo master')
    mid = slice(S(38), S(41))
    x, y = reference[mid].ravel(), raw[mid].ravel()
    gain = (x @ y)/(y @ y)
    if not 1 < gain < 1.5 or edit.rms(x-y*gain) > 1e-4:
        raise ValueError('Check source mix and gain')
    output = reference.copy()
    h = S(.25)
    for start, end in EDITS:
        a, b = S(start), S(end)
        # Give the limiter room to settle outside each join.
        pad = S(.5)
        patch = source.peak(raw[a-pad:b+pad]*gain)[pad:-pad]
        difference = patch-reference[a:b]
        for handle in (difference[:h], difference[-h:][::-1]):
            if edit.rms(handle) > 1e-4:
                raise ValueError('Edit does not meet the surrounding score')
            handle *= edit.ramp(h)[:, None]
        output[a:b] += difference
    return output


def run(args):
    path = args.out.resolve()/'crossing.wav'
    if any((p/'.git').exists() for p in path.parents):
        raise ValueError('Keep results outside version control')
    if any(path.with_suffix(s).exists() for s in ('.wav', '.csv', '.srt', '.json')):
        raise ValueError('Choose an unused output directory')
    if sf.info(args.heart).subtype != 'PCM_24':
        raise ValueError('Expected the lossless 24-bit master WAV')
    score = source.read(args.music/'score.wav')
    ir = source.read(args.music/'voice/hall.wav', mono=True)[:S(1.4)]
    takes = json.loads((args.music/'voice/takes.json').read_text())['together']
    parts = recut(source.extract(score, source.read(args.mix), takes, ir))
    raw, marks = edit.speech(edit.bed(score, ir), parts, ir, SHIFTS)
    ref = source.read(args.heart)
    out = splice(ref, raw)
    srt, words, spans = text_tracks(args.captions.read_text(encoding='utf-8-sig'),
                                   args.words.read_text(encoding='utf-8-sig'), marks)
    day = source.read(args.daylight)
    edit.check(out, day, marks, spans)
    path.parent.mkdir(parents=True, exist_ok=True)
    edit.save(path, out, day, marks, spans)
    data = source.read(path)
    previous = 0
    for start, stop in (*EDITS, (edit.DURATION, edit.DURATION)):
        if not np.array_equal(data[previous:S(start)], ref[previous:S(start)]):
            raise ValueError('Audio changed outside the intended regions')
        previous = S(stop)
    path.with_suffix('.srt').write_text(srt, encoding='utf-8')
    path.with_suffix('.csv').write_text(words, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mix', 'daylight', 'heart', 'captions', 'words', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--music', type=Path, default=edit.MUSIC)
    run(parser.parse_args())
