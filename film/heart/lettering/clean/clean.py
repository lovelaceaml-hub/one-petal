"""Selective removal of two inherited captions. Frame numbers are zero based."""
from functools import lru_cache
from pathlib import Path
import os
import zipfile

import cv2
import numpy as np

WINDOWS = ((6, 86), (482, 563))
# Left, top, width and height of the storage region, in full-resolution pixels.
BOX = (544, 736, 832, 232)


def active(i):
    return any(start <= i < stop for start, stop in WINDOWS)


@lru_cache(1)
def _archive(path):
    return zipfile.ZipFile(path, 'r')


def patch(i):
    """Lossless BGR tile and per-pixel replacement mask for an active frame."""
    x,y,w,h = BOX
    path = Path(os.environ.get('ONE_PETAL_CLEAN', Path(__file__).with_name('clean.zip')))
    data = _archive(path).read(f'{i:04}.png')
    q = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if q is None or q.shape != (h,w,4) or q.dtype != np.uint8:
        raise ValueError(f'Damaged restoration tile at frame {i}')
    return q[:,:,:3], q[:,:,3] != 0


def restore(i,bgr):
    """Apply before adding new type, grain, particles or grading. Never mutate input."""
    if not active(i):
        return bgr
    if bgr.shape != (1080,1920,3) or bgr.dtype != np.uint8:
        raise ValueError('Expected a 1920 by 1080 uint8 BGR frame decoded in BT.709')
    x,y,w,h = BOX
    pixels, changed = patch(i)
    result = bgr.copy()
    np.copyto(result[y:y+h,x:x+w], pixels, where=changed[:,:,None])
    return result
