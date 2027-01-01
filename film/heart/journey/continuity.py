"""Rank picture changes in a local 1920x1080 progressive 24 fps movie.

The first decoded picture gets --first on the film clock. A seam is the first
picture after a join. Times are zero-based HH:MM:SS:FF. No audio is decoded.
Requires NumPy and PyAV 19. Example from the film directory:
python -B -m heart.journey.continuity study.mp4 check.json --first 630 --seam 764
"""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path

if __name__ == '__main__':
    for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
        os.environ[key] = '1'

import numpy as np

# Snapshot of the Journey reel edges and inherited picture joins. Avoid
# importing the renderer, which needs private sources even for a simple scan.
JOINS = (298, 346, 666, 762, 768, 816, 912, 948, 984, 1080, 1104, 1152,
         1200, 1296, 1368, 1536, 1692, 1908, 2004, 2148, 2352, 2520,
         2736, 3203, 3347, 3408, 3528)
FPS = 24


def stamp(n):
    seconds, picture = divmod(n, FPS)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f'{h:02d}:{m:02d}:{s:02d}:{picture:02d}'


def identical(a, b):
    """Confirm a thumbnail match against decoded samples, ignoring row padding."""
    if a.format.name != b.format.name:
        return False
    for idx, (p, q) in enumerate(zip(a.planes, b.planes)):
        if a.format.is_planar:
            size = p.width * sum((c.bits+7)//8 for c in a.format.components if c.plane == idx)
        else:
            size = (p.width*a.format.padded_bits_per_pixel + 7)//8
        if not 0 < size <= min(p.line_size, q.line_size):
            raise ValueError('Unsupported pixel layout for duplicate check')
        x = np.frombuffer(p, np.uint8).reshape(p.height, p.line_size)
        y = np.frombuffer(q, np.uint8).reshape(q.height, q.line_size)
        if not np.array_equal(x[:, :size], y[:, :size]):
            return False
    return True


def scan(path, first):
    import av
    rows = []
    previous = None
    with path.open('rb') as src, av.open(src, options={'protocol_whitelist': 'file'}) as movie:
        if len(movie.streams.video) != 1:
            raise ValueError('Expected a single video track')
        stream = movie.streams.video[0]
        stream.codec_context.thread_count = 1
        if stream.average_rate and stream.average_rate != FPS:
            raise ValueError('Expected 24 fps')
        base = stream.time_base
        for frame in movie.decode(stream):
            n = first + len(rows)
            if (frame.width, frame.height) != (1920, 1080) or frame.interlaced_frame:
                raise ValueError(f'Expected 1080p at frame {n}')
            if frame.pts is None or frame.time_base != base or frame.is_corrupt:
                raise ValueError(f'Missing PTS, time-base change or damaged frame at {n}')
            if not rows:
                origin = frame.pts
            if (frame.pts - origin)*base*FPS != len(rows):
                raise ValueError(f'Off the 24 fps clock at frame {n}, PTS {frame.pts}')
            thumb = frame.reformat(width=320, height=180, format='rgb24',
                                   interpolation='AREA', threads=1).to_ndarray().astype('f4')
            y = thumb[..., 0]*.2126 + thumb[..., 1]*.7152 + thumb[..., 2]*.0722
            mean = float(y.mean())
            tail = float(np.percentile(y, 99.5))
            row = dict(frame=n, tc=stamp(n), pts=frame.pts, mean_y=mean, p995_y=tail,
                       highlights_pct=float((y >= 235).mean()*100),
                       shadows_pct=float((y <= 16).mean()*100))
            if previous is not None:
                change = mean - rows[-1]['mean_y']
                diff = np.abs(thumb - old)
                row.update(rgb_mae=float(diff.mean()), delta_y=change,
                           delta_p995=tail - rows[-1]['p995_y'],
                           motion=float(np.abs(y - old_y - change).mean()),
                           duplicate=not diff.any() and identical(previous, frame))
            rows.append(row)
            previous, old, old_y = frame, thumb, y
        if not rows or (stream.frames and stream.frames != len(rows)):
            raise ValueError('Empty or incomplete decode')
    return str(base), rows


def rank(rows, limit):
    """Compare each transition with nearby transitions on both sides."""
    keys = ('motion', 'rgb_mae', 'delta_y', 'delta_p995')
    values = np.array([[row[k] for k in keys] for row in rows[1:]])
    for i, value in enumerate(values):
        near = np.concatenate((values[max(0, i-12):i], values[i+1:i+13]))
        center = np.median(near, axis=0) if len(near) else np.zeros_like(value)
        mad = np.median(np.abs(near-center), axis=0) if len(near) else np.zeros_like(value)
        # Keep fluctuations in nearly black holds and tiny highlights in scale.
        scale = np.maximum(1.4826*mad, (.8, .8, .5, 3.))
        z = np.abs(value-center)/scale
        j = int(z.argmax())
        rows[i+1].update(score=float(z[j]), driver=keys[j], typical=float(center[j]))
    picks = []
    for row in sorted(rows[1:], key=lambda r: -r['score']):
        if row['score'] and all(abs(row['frame']-r['frame']) > 6 for r in picks):
            picks.append(row)
            if len(picks) == limit:
                break
    return picks


def holds(rows):
    """Report quiet intervals including the picture before the first quiet pair."""
    start = 0
    for i in range(1, len(rows)+1):
        if i < len(rows) and rows[i]['rgb_mae'] <= .2:
            continue
        if i-start >= 6:
            yield dict(first=rows[start]['frame'], stop=rows[i-1]['frame']+1,
                       tc=rows[start]['tc'], frames=i-start,
                       exact_pairs=sum(r['duplicate'] for r in rows[start+1:i]))
        start = i


def report(path, first=0, seams=(), top=15):
    before = path.stat()
    base, rows = scan(path, first)
    with path.open('rb') as src:
        source = file_digest(src, 'sha256').hexdigest()
    after = path.stat()
    if (before.st_dev, before.st_ino, before.st_mtime_ns, before.st_size) != (
            after.st_dev, after.st_ino, after.st_mtime_ns, after.st_size):
        raise ValueError('The input changed during review')
    stop = first+len(rows)
    picks = rank(rows, top)
    windows = []
    for n in sorted(set(JOINS).union(seams)):
        if first <= n < stop:
            windows.append(dict(frame=n, tc=stamp(n), has_previous=n > first,
                                neighbors=rows[max(n-first-4, 0):n-first+5]))
    quiet = list(holds(rows))
    for row in rows:
        for key, value in row.items():
            if isinstance(value, float):
                row[key] = round(value, 5)
    return dict(first=first, stop=stop, fps=FPS, time_base=base, pictures=len(rows), source=source,
                notes=[
                    'Frames are absolute. Stop is exclusive. PTS uses source ticks.',
                    'Each change is from the previous picture. No pair exists at the start.',
                    '320x180 area RGB, Rec.709 display luma in 0..255 codes, not physical exposure.',
                    'Tails use Y <=16 and >=235. p995_y is the 99.5th percentile.',
                    'rgb_mae includes fades. Motion is mean absolute luma change after removing '
                    'the signed mean shift. It measures picture change, not camera speed.',
                    'Score is the largest absolute departure from a local median (+/-12 pairs) '
                    'divided by 1.4826 MAD with floors of 0.8 for motion and RGB, 0.5 for mean '
                    'and 3 for highlights. Picks are separated by at least seven frames.',
                    'Duplicates match native samples. Quiet runs have >=6 pictures at RGB MAE '
                    '<=0.2. Fine motion can disappear at this scale. Fades, glints, titles and '
                    'deliberate holds need playback review. Rankings are not defect verdicts.'
                ],
                review=picks, duplicate_frames=[r['frame'] for r in rows if r.get('duplicate')],
                quiet_runs=quiet, seams=windows, frames=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('movie', type=Path, help='local film or chapter with exact 24 fps PTS')
    parser.add_argument('output', type=Path, help='new private .json file, parent must exist')
    parser.add_argument('--first', type=int, default=0, help='absolute first frame, default 0')
    parser.add_argument('--seam', type=int, action='append', default=[],
                        help='additional absolute join, repeatable. Also checks Journey joins '
                             'in this clip. Each window extends four frames each way.')
    parser.add_argument('--top', type=int, default=15, help='maximum ranked picks, default 15')
    args = parser.parse_args()
    if min([args.first, *args.seam]) < 0 or args.top < 1:
        parser.error('Use nonnegative frames and a positive --top')
    if not args.movie.is_file():
        parser.error('Choose a local movie file')
    out = args.output
    if out.suffix.lower() != '.json' or not out.parent.is_dir() or os.path.lexists(out):
        parser.error('Choose a new .json path in an existing private directory')
    try:
        data = report(args.movie, args.first, args.seam, args.top)
        payload = json.dumps(data, allow_nan=False, indent=2)
        with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                       'w', encoding='utf-8') as dest:
            dest.write(payload+'\n')
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(data['pictures'], 'pictures,', len(data['duplicate_frames']),
          'identical adjacent pairs,', len(data['quiet_runs']), 'quiet spans')
    for pick in data['review']:
        print(pick['tc'], pick['frame'], pick['driver'], pick[pick['driver']],
              'local median', pick['typical'])


if __name__ == '__main__':
    main()
