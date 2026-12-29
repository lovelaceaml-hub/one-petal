"""Additional foreground on the branch. Merge with the main bloom only once."""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
import os
import cv2
import numpy as np

FIRST, STOP = 275,332

@lru_cache(maxsize=1)
def _read(path):
    with np.load(path,allow_pickle=False) as z:
        return dict(z)

def _mask(i,cache):
    a=cache[f'a{i}']
    x,y,step=map(int,cache[f'b{i}'])
    h,w=a.shape
    if (a.dtype!=np.uint8 or step not in (1,2) or min(x,y)<0 or
            (x+w)*step>1920 or (y+h)*step>1080):
        raise ValueError(('Invalid floral coverage',i))
    b=a.astype('f4') * np.float32(1./255.)
    if step!=1:
        b=cv2.resize(b,(w*step,h*step),interpolation=cv2.INTER_LINEAR)
    full=np.zeros((1080,1920),'f4')
    full[y*step:(y+h)*step,x*step:(x+w)*step]=b
    return full

def _smooth(x):
    a=min(1.,max(0.,x))
    return a*a*(3.-2.*a)


def flora(i,pic):
    """Extra foreground only. Keep the main bloom and flight layers in use."""

    if not isinstance(i, Integral):
        raise TypeError('Use an integer Journey frame')
    if pic is not None and pic.shape[:2]!=(1080,1920):
        raise ValueError('Expected 1920 by 1080')
    if not FIRST<=i<STOP:
        return np.zeros((1080,1920),'f4')
    path=Path(os.environ.get('ONE_PETAL_BUD',Path(__file__).with_name('bud.npz')))
    x=_mask(i,_read(path))
    x*=_smooth((i-274)/7)*_smooth((332-i)/8)
    return x
