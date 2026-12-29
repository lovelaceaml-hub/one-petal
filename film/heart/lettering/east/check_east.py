"""Check holdouts against a read-only Journey master, 24 fps, 1920 by 1080.

Print measurements only. Set the project film tree on PYTHONPATH. This
script also works when launched as a module from the typography package.
"""
from argparse import ArgumentParser
from fractions import Fraction

import av
import cv2
import numpy as np

if __package__:
    from .east import anchors, foreground, masonry, monuments, ridge, waterline
else:
    from east import anchors, foreground, masonry, monuments, ridge, waterline


def plates(path, start, stop):
    with av.open(path) as movie:
        stream = movie.streams.video[0]
        codec = stream.cctx if hasattr(stream, 'cctx') else stream.codec_context
        codec.thread_count = 1
        pts = int(Fraction(start, 24) / stream.time_base)
        movie.seek(pts, stream=stream)
        for frame in movie.decode(stream):
            i = frame.pts * stream.time_base * 24
            if i < start:
                continue
            if i >= stop:
                return
            assert i.denominator == 1
            picture = frame.reformat(format='bgr48le', src_colorspace='ITU709',
                                     interpolation='BICUBIC').to_ndarray()
            yield int(i), cv2.convertScaleAbs(picture, alpha=1./257.)


def valid(a):
    assert a.shape == (1080, 1920) and a.dtype == np.float32
    assert a.flags.c_contiguous and 0. <= a.min() <= a.max() <= 1.


def check(path, start, stop):
    mean, band, error = [], [], []
    last_x = None
    for i, bgr in plates(path, start, stop):
        assert i == start + len(mean)
        p = anchors(i)
        assert p and np.isfinite(list(p.values())).all()
        a = foreground(i, bgr)
        valid(a)
        mean.append(float(a.mean()))
        if i < 744:
            wall = masonry(i, bgr)
            trees = ridge(i, bgr)
            valid(wall)
            valid(trees)
            assert np.all(wall <= a) and np.all(wall <= trees)
            x, y = np.rint(p['tower_door']).astype(int)
            band.append(float(wall[y, x]))
            assert wall[y, x] > .98
            error.append(float(np.maximum(a - trees, 0.).mean()))
        elif i < 926:
            stone = monuments(i, bgr)
            valid(stone)
            assert a[-20:].min() == 1.
            x, y = p['contact']
            if last_x is not None and i >= 798:
                assert abs(x-last_x) < 16.
            last_x = x
            if 809 <= i <= 909:
                x, y = np.rint(p['pyramid']).astype(int)
                band.append(float(a[y+21:y+32, x-5:x+5].mean()))
                error.append(float(np.maximum(stone-a, 0.).mean()))
        elif i < 1098:
            assert a[-50:].min() == 1.
            if 983 <= i <= 1088:
                x, y = np.rint(p['tower_deck']).astype(int)
                offset = int(np.interp(i, [983, 1048, 1076, 1088], [6, 23, 33, 84]))
                band.append(float(a[y+offset:y+offset+6, x-8:x+8].mean()))
        else:
            assert a[-10:].min() == 1.
            x = np.arange(0, 1920, 120)
            y = np.rint(waterline(i, x)).astype(int)
            if y.min() > 4:
                assert np.all(a[y-4, x] == 0.) and np.all(a[y+4, x] == 1.)
                band.append(float(a[y+4, x].mean()))
                error.append(float(np.max(abs(a[y, x]-.5))))
    assert len(mean) == stop-start
    diff = np.abs(np.diff(mean))
    if start == 600:
        assert max(error) < .003
    elif start == 770:
        assert min(band) > .98 and max(error) < .002
    elif start == 964:
        assert np.median(band) > .96
    elif start == 1190:
        assert max(error) < .17
    print(start, stop, len(mean), 'frames, minimum and median sample',
          round(min(band), 6), round(float(np.median(band)), 6),
          'largest area change', round(float(diff.max()), 6),
          'at', start+1+int(np.argmax(diff)))
    if error:
        print('Largest auxiliary error', round(max(error), 6))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('movie')
    parser.add_argument('--shot', choices=('wall', 'desert', 'paris', 'sea'))
    args = parser.parse_args()
    cv2.setNumThreads(1)
    shots = dict(wall=(600, 744), desert=(770, 926), paris=(964, 1098), sea=(1190, 1312))
    for name, window in shots.items():
        if args.shot in (None, name):
            check(args.movie, *window)
