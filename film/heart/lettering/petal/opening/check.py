"""Check every opening mask and measure the high-contrast contour in the cut."""
import argparse
import hashlib
from pathlib import Path

import cv2
import numpy as np

if __package__:
    from .opening import alpha, FIRST, RELEASE, STOP, W, H
    from .inspect_cut import frames
else:
    from opening import alpha, FIRST, RELEASE, STOP, W, H
    from inspect_cut import frames


def crossings(matte, frame):
    """Measure the right contour where pale tissue meets dark soft background.

    Keep only single, high-contrast edges. Exclude rows where other petals
    or a second flower could hide the edge.
    """
    y, x = np.where((matte[:, :-1] >= .5) & (matte[:, 1:] < .5))
    end = (np.diff(y, append=H) > 0) & (x >= 48) & (x < W-49)
    x, y = x[end], y[end]
    cx = x + (.5-matte[y, x]) / (matte[y, x+1]-matte[y, x])
    indices = (y[:, None], x[:, None]+np.arange(-36, 37))
    a = matte[indices]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)[indices].astype('f4')
    inside = np.median(gray[:, :10], axis=1)
    outside = np.median(gray[:, -10:], axis=1)
    keep = ((inside-outside > 50) & (np.std(gray[:, :10], axis=1) < 6)
            & (np.std(gray[:, -10:], axis=1) < 6)
            & (a[:, 8] > .96) & (a[:, -9] < .04))
    level = (inside+outside) * .5
    roots = (gray[:, :-1] >= level[:, None]) & (gray[:, 1:] < level[:, None])
    keep &= np.count_nonzero(roots, axis=1) == 1
    r = np.flatnonzero(keep)
    if not len(r):
        return np.array([])
    c = roots[r].argmax(axis=1)
    edge = x[r]-36+c+(level[r]-gray[r, c])/(gray[r, c+1]-gray[r, c])
    return edge-cx[r]


def check(source, display=True):
    offsets, medians, mass = [], [], []
    digest = hashlib.sha256()
    for i, bgr in frames(source, range(FIRST, STOP)):
        assert i == FIRST+len(mass)
        mask = alpha(i, bgr, display=display)
        assert mask.dtype == np.float32 and mask.shape == (H, W)
        assert mask.min() >= 0 and mask.max() <= 1
        assert np.isfinite(mask).all()
        mass.append(float(mask.sum(dtype=np.float64)))
        assert mass[-1] > 0
        digest.update(np.uint8(np.rint(mask*255)).tobytes())
        if 252 <= i < RELEASE:
            delta = crossings(mask, bgr)
            if len(delta) > 30:
                offsets.append(delta)
                medians.append(np.median(delta))
                print(f'{i} {len(delta):4d} rows checked, median {medians[-1]:+5.2f} px')
    assert not alpha(FIRST-1).any() and not alpha(STOP).any()
    assert len(mass) == STOP-FIRST and max(np.diff(mass)) < 1.
    assert len(offsets) >= 16, 'Check 24 fps alignment and source version'
    d = np.concatenate(offsets)
    last_solid = FIRST+next(j for j, s in enumerate(mass) if s < W*H-.01)-1
    print(f'Coverage across {len(mass)} frames. Full frame from {FIRST} through {last_solid}.')
    print(f'{len(d)} high-contrast rows from {len(offsets)} frames. '
          f'Median signed residual {np.median(d):.3f} px. '
          f'Median absolute error {np.median(abs(d)):.3f} px. '
          f'90th percentile {np.percentile(abs(d), 90):.3f} px.')
    print(f'Maximum absolute frame median {max(map(abs, medians)):.3f} px.')
    print('Display' if display else 'Geometric', 'alpha SHA-256', digest.hexdigest())
    if display:
        assert np.median(abs(d)) < 3., 'Check registration against the approved grade'


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('movie', type=Path)
    cli.add_argument('--geometric', action='store_true')
    args = cli.parse_args()
    check(args.movie, display=not args.geometric)
