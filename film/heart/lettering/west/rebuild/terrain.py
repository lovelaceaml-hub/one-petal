"""Rebuild the survey grid for the mountain silhouette in the Strip lens."""
import argparse
from pathlib import Path

import cv2
import numpy as np


def surface(land, output):
    with np.load(land) as d:
        x0, y0, x1, y1, metric = d['box']
        v = d['g'].astype('f4')/50
        mx, my, _, mz = d['mbox']
        wide = d['m'].astype('f4')/8
    # Same live view footprint as heart/boulevard/district.py. The
    # distant ridge has no wet foreground, so no lake displacement here.
    x = np.r_[np.arange(-52000, -6000, 250), np.arange(-6000, 3600, 100),
              np.arange(3600, 5400, 24), np.arange(5400, 5780, 7),
              np.arange(5780, 6100, 2), np.arange(6100, 6600, 10),
              np.arange(6600, 9600, 40), np.arange(9600, 34000, 280)]
    y = np.r_[np.arange(-15000, -5000, 100), np.arange(-5000, -4180, 10),
              np.arange(-4180, -3320, 2), np.arange(-3320, -2600, 10),
              np.arange(-2600, 1800, 32), np.arange(1800, 14000, 90),
              np.arange(14000, 62500, 260)]
    x, y = np.meshgrid(x.astype('f8'), y.astype('f8'))
    shape = x.shape

    def samples(a, xx, yy, dx, dy):
        return cv2.remap(a, np.float32((x-xx)/dx-.5), np.float32((yy-y)/dy-.5),
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    high = samples(v, x0, y1, metric, metric)
    far = samples(wide, mx, mz, 50., (mz-my)/wide.shape[0])
    w = np.clip(np.minimum.reduce([x-x0, x1-x, y-y0, y1-y])/250., 0., 1.)
    z = np.float32(high*w+far*(1.-w))-(x*x+y*y)/(2.*7.3e6)
    xyz = np.stack((x-5900., y+3600., z+80.), axis=2).astype('f4')
    _, col = shape
    idx = np.arange(x.size, dtype='i4').reshape(shape)
    f = idx[:-1, :-1].ravel()[:, None]+np.int32([0, 1, 1+col, col])[None, :]
    m = xyz.reshape(-1, 3)[f[:, 0]]
    # Keep just the surrounding valley. Near faces below the floor plane
    # do not influence the ridge and cause unnecessary triangle overlap.
    q = f[np.hypot(m[:, 0], m[:, 1]) > 2450.]
    allfaces = q[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3)
    lut, rev = np.unique(allfaces, return_inverse=True)
    np.savez_compressed(output/'ridge.npz', v=xyz.reshape(-1, 3)[lut],
                        f=rev.reshape(-1, 3).astype('i4'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('land', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    cv2.setNumThreads(1)
    surface(a.land, a.output)
