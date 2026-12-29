"""Native 1920 by 1080 holdouts for the single moving petal.

Set ONE_PETAL_MATTES before import, or keep the three archives next to this
module. The mask follows the film clock, independent of color correction.
"""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from zipfile import ZipFile
import os
import struct

import numpy as np

WIDTH, HEIGHT = 1920, 1080
HEADER = struct.Struct('<HHHH')
ROOT = Path(os.getenv('ONE_PETAL_MATTES', Path(__file__).resolve().parent))
START, STOP = 225,2251


@lru_cache(maxsize=2)
def _source(name):
    return ZipFile(ROOT / (name+'.zip'))


def _read(name, i):
    blob = _source(name).read(f'{i:04d}.a8')
    x, y, w, h = HEADER.unpack_from(blob)
    if (not w or not h or x+w > WIDTH or y+h > HEIGHT
            or len(blob) != HEADER.size + w*h):
        raise ValueError(('Invalid flight matte',i))
    return x, y, np.frombuffer(blob,np.uint8,offset=HEADER.size).reshape(h,w)


def _ease(t,a,b):
    u = min(1.,max(0.,(t-a)/(b-a)))
    return u*u*(3.-2.*u)


def crop(i):
    """Return (x, y, alpha) for only the moving petal, or None before lift.

    Alpha is a clipped uint8 array. During the two short dissolves the small
    reconstructions share the exact opacity weights of the flight compositor.
    """
    if not isinstance(i, Integral):
        raise TypeError('Use an integer frame at 24 fps.')
    i=int(i)
    if i<270 or i>=STOP:
        return None
    if 680<=i<=2134:
        return _read('travel',i)
    if i<=668 or i>=2146:
        return _read('release',i)
    k=_ease(i,668,680)*(1.-_ease(i,2134,2146))
    x,y,a=_read('travel',i)
    v,w,b=_read('release',i)
    l,t=min(v,x),min(y,w)
    r,d=max(v+b.shape[1],x+a.shape[1]),max(y+a.shape[0],w+b.shape[0])
    matte=np.zeros((d-t,r-l),np.float32)
    matte[y-t:y-t+a.shape[0],x-l:x-l+a.shape[1]] = a*np.float32(k)
    matte[w-t:w-t+b.shape[0],v-l:v-l+b.shape[1]] += b*np.float32(1.-k)
    return l,t,np.uint8(matte+.5)


def foreground(i,bgr):
    """Return a display-calibrated coverage mask. One keeps the film in front of type.

    The flower is present from frame 225 through 345. The flying petal lifts
    at 270 and continues through 2250. Other frames have no foreground.
    """
    if not isinstance(i, Integral):
        raise TypeError('Use an integer frame at 24 fps.')
    if bgr is not None and bgr.shape[:2] != (HEIGHT,WIDTH):
        raise ValueError('Use the native full HD picture.')
    if START<=i<346:
        if __package__:
            from .opening.opening import alpha
        else:
            from opening.opening import alpha
        out = np.asarray(alpha(int(i),bgr),dtype=np.float32).copy()
    else:
        out=np.zeros((HEIGHT,WIDTH),np.float32)
    piece=crop(i)
    if piece is not None:
        x,y,a=piece
        patch=out[y:y+a.shape[0],x:x+a.shape[1]]
        patch+=(1.-patch)*(a.astype('f4')*(1./255.))
    return out
