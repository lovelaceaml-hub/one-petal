"""Projected and image-derived foreground, excluding the flying petal."""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from zipfile import ZipFile
import json
import os
import struct

import numpy as np

START, STOP = 2133, 2244
W, H = 1920, 1080
HEADER = struct.Struct('<HH')
DEFAULT = Path(__file__).with_name('door.zip')


def _valid(i):
    if not isinstance(i, Integral):
        raise TypeError('Use an integer Journey frame')
    return START <= i < STOP


@lru_cache(1)
def _book():
    z = ZipFile(os.environ.get('ONE_PETAL_DOOR', DEFAULT))
    data = json.loads(z.read('anchors.json'))
    if sorted(map(int, data)) != list(range(START, STOP)):
        z.close()
        raise ValueError('Incomplete door archive')
    return z, data


def anchors(i):
    """Named points on the shot in full-resolution pixels."""
    if not _valid(i):
        return {}
    return {k: tuple(q) for k, q in _book()[1][str(i)].items()}


def _mask(i, name, bgr):
    if bgr is not None and bgr.shape[:2] != (H, W):
        raise ValueError('Use a native 1920 by 1080 frame')
    out = np.zeros((H, W), np.float32)
    if _valid(i):
        b = _book()[0].read(f'{i}/{name}.a8')
        y, h = HEADER.unpack_from(b)
        if not h or y+h > H or HEADER.size+h*W != len(b):
            raise ValueError(('Bad mask', i, name))
        out[y:y+h] = np.frombuffer(b, 'u1', offset=HEADER.size).reshape(h, W)
        out[y:y+h] *= np.float32(1/255)
        if name == 'town':
            out[y+h:] = 1.
    return out


def foreground(i, bgr):
    """1 keeps the roofs, trees and ground in front of the letters."""
    return _mask(i, 'town', bgr)


def church(i):
    """The church envelope and rooftop units, without nearby foliage."""
    return _mask(i, 'church', None)
