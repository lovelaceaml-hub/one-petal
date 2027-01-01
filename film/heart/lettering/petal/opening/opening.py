"""Native-size holdout for the first blossom on the 24 fps Journey clock."""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
import os

import numpy as np

FIRST, RELEASE, STOP = 225, 270, 346
W, H = 1920, 1080


@lru_cache(1)
def _cache(path):
    with np.load(path, allow_pickle=False) as z:
        if not np.array_equal(z['clock'], np.arange(FIRST, STOP)):
            raise ValueError('Incomplete opening holdout')
        return {k: z[k] for k in z.files}


@lru_cache(128)
def _response(i):
    """Match the apparent tissue edge in the display-referred carrier.

    A geometric half-coverage pixel is already quite bright here. Keep the
    optical footprint and move the half-tone in that footprint. Fade the
    correction away when the flower is reduced to a few pixels on the tree.
    """
    x = np.arange(256) / 255.
    xp = [0., .05, .15, .25, .35, .45, .55, .65, .75, .85, .95, 1.]
    yp = [0., .08, .29, .45, .59, .70, .79, .86, .91, .95, .98, 1.]
    mix = np.interp(i, [251, 253, 256, 259, 262, 267, 286, 310, 334],
                    [0., .22, 1., 1., .84, 1., 1., .6, 0.])
    return (x + mix * (np.interp(x, xp, yp) - x)).astype(np.float32)


def _frame(cache, i, *, display=True):
    a = cache.get(f'a{i}')
    if a is None:
        if f'z{i}' in cache:
            return np.zeros((H, W), dtype=np.float32)
        if i <= 250:
            return np.ones((H, W), dtype=np.float32)
        raise ValueError(f'Missing flower in frame {i}')
    x, y, s = (int(v) for v in cache[f'b{i}'])
    if (a.dtype != np.uint8 or a.ndim != 2 or s not in (1, 2)
            or min(x, y) < 0 or s * (x + a.shape[1]) > W
            or s * (y + a.shape[0]) > H):
        raise ValueError(f'Invalid flower crop in frame {i}')
    crop = _response(i)[a] if display else a.astype(np.float32) * (1. / 255.)
    if s != 1:
        import cv2
        crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
    out = np.zeros((H, W), dtype=np.float32)
    out[y*s:y*s+crop.shape[0], x*s:x*s+crop.shape[1]] = crop
    return out


def alpha(i, bgr=None, *, display=True):
    """All petals to frame 269. From 270 include the stationary blossom only.

    Use display=False for the original lens coverage. The moving petal
    has its own alpha from 270. Composite the union of both masks once.
    """
    if not isinstance(i, Integral):
        raise TypeError('Use an integer film frame')
    if bgr is not None and bgr.shape[:2] != (H, W):
        raise ValueError('Expected a 1920 x 1080 frame')
    if not FIRST <= i < STOP:
        return np.zeros((H, W), dtype=np.float32)
    root = Path(os.environ.get('ONE_PETAL_MATTES', Path(__file__).resolve().parent))
    path = root / 'opening.npz'
    if 'ONE_PETAL_MATTES' not in os.environ and not path.exists():
        path = root.parent / 'opening.npz'
    return _frame(_cache(path), int(i), display=display)
