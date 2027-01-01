"""Finish a retained master using the wide entrance and the original flight mattes.

All frame numbers are on the 24 fps Heart clock. The TV decoder sees a local
file only. Its sound, metadata and subtitles are never added to the film.
"""
import argparse
import os
import tempfile
from pathlib import Path

import cv2
import numpy as np
from heart.air.trace import box
from heart.welcome import Screen
from heart.welcome.replace import splice_reels, verify
from recut import deliver
from recut.look import smooth
from recut.picture import Reader, writer

EDITS = ((1296, 1368), (1368, 1536), (1908, 2004), (2004, 2148),
         (2148, 2352), (2352, 2520))


def matte(folder, i, sigma):
    """Accept the original RGBA flight pass or just its coverage channel."""
    x, y, side = box(i)
    path = folder / f'{i:05d}.png'
    if not path.is_file():
        path = folder / f'{i:04d}.png'
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED) if path.is_file() else None
    if a is not None and a.shape == (side, side, 4):
        a = a[:, :, 3]
    if a is None or a.shape != (side, side) or a.dtype != np.uint8:
        raise ValueError(f'Expected the original flight alpha for frame {i}')
    return x, y, cv2.GaussianBlur(a.astype('f') / 255., (0, 0), sigma)


def harbor(q, i, folder):
    """A slight rose cast through the sun glint. Do not tint the ocean."""
    v = smooth(i, 1296, 1324) * (1 - smooth(i, 1372, 1420))
    if not v:
        return q
    x, y, alpha = matte(folder, i, .91)
    s = len(alpha)
    mask = np.clip(alpha * 1.04 - .02, 0, 1)[..., None]
    out = q.copy()
    part = out[y:y+s, x:x+s]
    part[:] = part * (1 - v * mask * np.float32([.045, .128, .014])) + .5
    return out


def fade(x, lo, hi):
    a = np.clip((x - lo) / (hi - lo), 0., 1.)
    return a * a * (3 - 2 * a)


def twilight(q, i, folder):
    """Continue the sky gradient into the approach, protecting practical lights."""
    t = i / 24
    k = np.interp(t, [80, 81, 82.7, 85, 89, 91, 93.1], [0, .14, .33, .57, .82, .93, 1])
    k *= smooth(t, 80, 81.75) * (1 - smooth(t, 102.7, 103.7))
    if k < 1.e-5:
        return q
    n = 690
    p = q[:n].astype('f') / 65535.
    b, g, r = cv2.split(p)
    y = np.arange(n, dtype='f')[:, None] / 1080.
    # Raise the gradient as the camera turns above the roof.
    axis = np.interp(t, [80, 82.3, 84, 88, 90, 92.2, 92.8, 93.7, 95.5, 97],
                     [.20, .30, .35, .38, .42, .44, .50, .36, .24, .20])
    d = fade(y, 0., axis + .05)
    amount = (.97 - .14 * d) * (1 - fade(y, axis * .79, axis + .18))
    # The facade is much lighter than the hills. Keep its lettering neutral.
    m = smooth(t, 89.2, 92.4)
    sky = fade(b, .245 + .295 * m, .565 + .185 * m) * (1 - fade(r - b, .22, .54))
    z = sky * amount * k * (.8 + .2 * fade(b - g, -.027, .12))
    if i < 2148:
        x, y0, alpha = matte(folder, i, 1.2)
        h = min(len(alpha), max(0, n - y0))
        if h:
            z[y0:y0+h, x:x+len(alpha)] *= 1 - alpha[:h] * .94
    p[:, :, 0] = b * (1 - z * (.34 - .09 * d))
    p[:, :, 1] = g * (1 - z * (.52 - .09 * d))
    p[:, :, 2] = r * (1 - z * (.64 - .19 * d))
    out = q.copy()
    out[:n] = np.uint16(np.clip(p * 65535 + .5, 0, 65535))
    return out


def reel(work, start, stop):
    return work / f'{start:04d}-{stop:04d}.mp4'


def render(master, daylight, clip, masks, work, start, seconds=0., threads=2):
    stop = dict(EDITS)[start]
    target = reel(work, start, stop)
    if target.exists() or threads < 1:
        raise ValueError('Use a new reel and one or more threads')
    entrance = start >= 2148
    screen = Screen(movie=clip, start=seconds, background=True) if entrance else None
    reader = Reader(daylight if entrance else master)
    try:
        with writer(target, stop - start, threads) as pipe:
            for i in range(start, stop):
                q = screen.read(i - 720, reader) if entrance else reader(i)
                grade = harbor if i < 1908 else twilight
                pipe.write(np.ascontiguousarray(grade(q, i, masks)))
                if (i + 1 - start) % 48 == 0 or i + 1 == stop:
                    print(i + 1, 'of', stop, flush=True)
    finally:
        reader.close()
        if screen:
            screen.close()
    deliver.check(target, stop - start, silent=True)


def join(master, work, output):
    parts = [(a, b, reel(work, a, b)) for a, b in EDITS]
    if output.exists() or output.suffix.lower() != '.mp4':
        raise ValueError('Use a new MP4 path')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        candidate = Path(scratch) / 'check.mp4'
        splice_reels(master, parts, candidate)
        verify(master, parts, candidate)
        os.link(candidate, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('work', type=Path)
    sub = parser.add_subparsers(required=True)
    build = sub.add_parser('render')
    build.set_defaults(action=render)
    for key in ('daylight', 'clip', 'masks'):
        build.add_argument(key, type=Path)
    build.add_argument('start', type=int, choices=list(dict(EDITS)))
    build.add_argument('--seconds', type=float, default=0.)
    build.add_argument('--threads', type=int, default=2)
    finish = sub.add_parser('join')
    finish.set_defaults(action=join)
    finish.add_argument('output', type=Path)
    args = vars(parser.parse_args())
    args.pop('action')(**args)
