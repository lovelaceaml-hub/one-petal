"""Distant forest holdout and stationary lettering plane for the Wall.

Times are absolute 24 fps frames. Render the word into the projected quad
before holding out the original unmodified forest. Native 1920 by 1080.
"""
from functools import lru_cache
import cv2
import numpy as np

from east.east import _great_wall, _project, _CREST, _NEAR

_X = np.arange(1920, dtype=np.int32)
_Y = np.arange(-52, 53, dtype=np.int32)[:, None]


def _smooth(v):
    a = np.clip(v, 0., 1.)
    return a*a*(3.-2.*a)


@lru_cache(maxsize=144)
def _guide(i):
    view = _great_wall(i)
    points = _project(view, np.vstack((_CREST, _NEAR[24:])))
    return np.interp(_X, *points.T).astype(np.float32)


def ridge(i, pic):
    """Return original scene coverage as a float32 array. One protects trees."""
    if pic.shape != (1080, 1920, 3) or pic.dtype != np.uint8:
        raise ValueError('Supply the ungraded 1080p uint8 BGR plate.')
    edge = _guide(i)
    h = np.rint(edge).astype(np.int32)
    y = _Y+h
    # Sample narrow bands on either side of the same photographed edge.
    # The fitted colors follow the clearing fog and changing sky.
    bgr = pic[np.clip(y, 0, 1079), _X].astype(np.float32)
    value = .59*bgr[..., 1] + .41*bgr[..., 2]
    sky = cv2.blur(value[29:39].mean(0, keepdims=True), (27, 1))
    trees = cv2.blur(value[68:82].mean(0, keepdims=True), (33, 1))
    delta = sky - trees
    level = (sky-value) / np.maximum(delta, 11.)
    # Respect thin, slightly translucent canopy. Only the transition band
    # uses the image key. Farther inside, every leaf holds the plate.
    offset = y.astype(np.float32) - edge
    a = _smooth((level-.045)/.88)
    conf = _smooth((delta-8.)/23.)
    a = a*conf + _smooth(.5 + offset*.065)*(1.-conf)
    a *= _smooth((offset+20.)/9.)
    np.maximum(a, _smooth((offset-9.)/10.), out=a)
    out = (np.arange(1080, dtype=np.int32)[:, None] >= h).astype(np.float32)
    keep = (y >= 0) & (y < 1080)
    out[y[keep], np.broadcast_to(_X, y.shape)[keep]] = a[keep]
    return out


def _plane(x, y, width, height, bank, distance):
    a = np.radians(bank)
    rot = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    uv = np.array([[-width/2., -height], [width/2., -height],
                   [width/2., 0.], [-width/2., 0.]]) @ rot + [x, y]
    eye, axes, focal = _great_wall(661)
    rays = np.column_stack([(uv-[960., 540.])*[1., -1.], -np.ones(4)*focal]) @ axes
    return eye + rays*(distance/focal)


def quad(i, x=560., y=331., width=968., height=141., bank=-6.6, distance=2620.):
    """Project a fixed word. Corners run TL, TR, BR, BL, measured to baseline."""
    return _project(_great_wall(i), _plane(x, y, width, height, bank, distance)).astype('f')
