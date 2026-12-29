"""Optional check on the 131 full-resolution Paris plates at 24 fps.

Run from this directory with the film source tree on PYTHONPATH.
Supply a local movie. The checker reports numeric measurements only.
"""
from argparse import ArgumentParser
from fractions import Fraction

import av
import cv2
import numpy as np

from iron import anchors, foreground


def frames(path):
    with av.open(path) as movie:
        stream = movie.streams.video[0]
        if hasattr(stream, 'cctx'):
            stream.cctx.thread_count = 1
        else:
            stream.codec_context.thread_count = 1
        start = 967
        pts = Fraction(start, 24) / stream.time_base
        movie.seek(int(pts), stream=stream)
        for frame in movie.decode(stream):
            idx = frame.pts * stream.time_base * 24
            if idx < start:
                continue
            if idx >= 1098:
                return
            if idx.denominator != 1:
                raise ValueError('Expected integral 24 fps frames')
            bgr = frame.reformat(format='bgr48le', src_colorspace='ITU709',
                                 interpolation='BICUBIC').to_ndarray()
            yield int(idx), cv2.convertScaleAbs(bgr, alpha=1. / 257.)


def check(path):
    cv2.setNumThreads(1)
    mean, edge, decks, open_sky, trusses = [], [], [], [], []
    for i, bgr in frames(path):
        assert i == 967 + len(mean)
        a = foreground(i, bgr)
        assert a.shape == (1080, 1920) and a.dtype == np.float32
        assert a.flags.c_contiguous and 0 <= a.min() <= a.max() <= 1
        assert a[975:].min() == 1.
        mean.append(float(a.mean()))
        p = anchors(i)
        assert np.isfinite(list(p.values())).all()
        if i <= 1074:
            # Flat patches of sky outside the tower and the petal.
            clear = np.hstack((a[0:132, 18:272], a[0:132, 1628:1890]))
            open_sky.append(float(clear.mean()))
            edge.append(float((clear > .25).mean()))
        # The centre of the solid fascia, a little below the top of the deck.
        if 983 <= i <= 1088:
            x, y = np.rint(p['tower_deck']).astype(int)
            span = int(np.interp(i, [983, 1048, 1076, 1088], [6, 23, 33, 84]))
            tile = a[y + span:y + span + 6, x - 8:x + 8]
            decks.append(float(tile.mean()))
        if 977 <= i <= 1086:
            x, y = np.rint(p['tower_axis']).astype(int)
            if 84 <= y <= 844:
                width = int(np.interp(i, [977, 1048, 1086], [85, 180, 685]))
                tile = a[y - 75:y + 50, x - width:x + width]
                trusses.append((float((tile < .10).mean()),
                                float((tile > .90).mean()),
                                float(((tile >= .10) & (tile <= .90)).mean())))
    assert len(mean) == 131
    print('Exposure count', len(mean))
    print('Worst open-sky mean obstruction', max(open_sky))
    print('Worst share of open-sky pixels over 25 percent', max(edge))
    print('Deck mean coverage, min and median', min(decks), np.median(decks))
    print('Median tower area split, open, covered, partial',
          np.median(trusses, axis=0))
    differences = np.abs(np.diff(mean))
    print('Largest change of total foreground area', differences.max(),
          'at', 968 + np.argmax(differences))
    assert max(open_sky) < .02 and max(edge) < .001
    assert np.median(decks) > .96
    assert np.all(np.median(trusses, axis=0) > .035)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('movie')
    check(parser.parse_args().movie)
