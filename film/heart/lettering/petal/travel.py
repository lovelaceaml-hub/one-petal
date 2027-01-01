"""Capture private flight coverage on the absolute film clock.

All 1477 exposures are 8-bit holdouts. The packed data omit colour entirely.
The 2 short overlaps remain available for the older flight when merging.
"""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import time
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import struct

import numpy as np


WIDTH, HEIGHT = 1920, 1080
HEADER = struct.Struct('<HHHH')


def add(out, i, x, y, layer):
    """Keep unaltered coverage samples, including the softest shoulder."""
    if layer.dtype != np.uint8 or layer.ndim != 2:
        raise ValueError(('Expected a single 8-bit alpha channel', i))
    x, y = int(x), int(y)
    h, w = layer.shape
    roi = layer[max(0,-y):min(h,HEIGHT-y), max(0,-x):min(w,WIDTH-x)]
    ys,xs = np.nonzero(roi)
    if not len(xs):
        raise ValueError(("Empty flight alpha",i))
    u,v = int(xs.min()),int(ys.min())
    w,h = int(xs.max())+1-u, int(ys.max())+1-v
    x,y = max(0, x)+u, max(0, y)+v
    if not (w and h and x >= 0 and y >= 0 and x+w <= WIDTH and y+h <= HEIGHT):
        raise ValueError(('Missing or clipped exposure', i))
    info = ZipInfo(f'{i:04d}.a8', (2026,12,29,0,0,0))
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o100600 << 16
    out.writestr(info, HEADER.pack(x,y,w,h)+roi[v:v+h,u:u+w].tobytes())


def capture(dest, frames):
    import cv2
    from heart.air import trace
    from heart.air.wind import BASE
    lens = None
    counters = dict(tissue=0, fold=0, retraced=0)
    t0 = time.monotonic()
    cv2.setNumThreads(1)
    try:
        with ZipFile(dest,'x',compression=ZIP_DEFLATED, compresslevel=6) as out:
            for index,i in enumerate(frames):
                x,y,w = trace.box(i)
                part = 'fold' if 1296 <= i < 1997 else 'tissue'
                plate = BASE / part / f'{i:05d}.png'
                if plate.is_file():
                    raw = cv2.imread(str(plate), -1)
                    if part == 'fold':
                        receipt = plate.with_suffix('.light')
                        if not receipt.is_file() or len(receipt.read_text().strip()) != 64:
                            raise ValueError(('Need the approved fold exposure receipt',i))
                elif part == 'tissue':
                    if lens is None:
                        lens = trace.Exposure()
                    raw = lens.frame(i,32)
                    part = 'retraced'
                else:
                    raise FileNotFoundError(plate)
                if raw.shape != (w,w,4) or raw.dtype != np.uint8:
                    raise ValueError(('Invalid crop from the flight camera',i))
                counters[part] += 1
                add(out, i, x, y, raw[:,:,3])
                if index % 96 == 0:
                    print('clock',i, counters, round(time.monotonic()-t0,1), flush=True)
    finally:
        if lens is not None:
            lens.close()
    with ZipFile(dest) as f:
        if len(f.namelist()) != len(frames) or f.testzip() is not None:
            raise ValueError('Incomplete capture')
    with dest.open('rb') as f:
        print('accepted', counters, dest.stat().st_size, hashlib.file_digest(f,'sha256').hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    capture(parser.parse_args().output, range(669,2146))
