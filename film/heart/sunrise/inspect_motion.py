"""Check the moving mattes and the matched lighting before defocus.

These limits are for the 2048-wide exposure of the Morning lot. A violation
should prompt inspection of that frame in the context of both neighbours.
"""
import argparse
from pathlib import Path
import json
import numpy as np

from . import HOME, density
from .lens import camera, END

FIRST = 3535


def require(ok, i, what):
    if not ok:
        raise ValueError('Frame %d, %s' % (i, what))


def read_frame(root, i):
    with np.load(root / ('d%04d.npz' % i), allow_pickle=False) as f:
        require(int(f['spp']) == density(i), i, 'unmatched sampling rate')
        x, y, w, h = f['offset']
        require((x, y, w, h) == (92, 506, 2048, 1152), i, 'wrong render border')
        delta = f['rgb']
        mask = f['people']
    require(mask.dtype == np.uint8 and mask.shape == (612, 1908)
            and mask.max() == 1, i, 'wrong silhouette')
    require(delta.dtype == np.float16 and delta.shape == mask.shape + (3,),
            i, 'wrong lighting pass')
    delta = delta.astype('f4')
    require(np.isfinite(delta).all(), i, 'invalid radiance')
    touched = float((np.abs(delta) > .01).mean())
    require(.002 < touched < .18, i, 'empty or mismatched lighting')
    size = int(np.count_nonzero(mask))
    require(5000 < size < 60000, i, 'unexpected occupancy')
    # The camera pans across the sides of the intermediate exposure.
    # Some people begin out of shot. Test only edges inside the actual gate.
    left, top, zoom = camera(i / 24.)
    a, b = round(w * left - x), round(w * (left + 1 / zoom) - x)
    require(0 < a < b < mask.shape[1], i, 'exposed side of render')
    visible = np.flatnonzero(mask[:, a:b].any(axis=1))
    require(len(visible), i, 'empty view')
    upper = int(visible[0])
    lower = int(mask.shape[0] - 1 - visible[-1])
    if top * h < y:
        require(upper >= 3, i, 'head cut at top of pass')
    if (top + 1 / zoom) * h > y + mask.shape[0]:
        require(lower >= 3, i, 'foot cut at bottom of pass')
    row = dict(frame=i, pixels=size, changed=touched, upper=upper, lower=lower)
    return row, mask, delta[::4, ::4].copy()


def inspect(root=HOME/'members', start=FIRST, stop=END):
    if not FIRST <= start < stop - 1 < END:
        raise ValueError('Select at least two film frames in the moving pass')
    result = []
    previous = None
    for i in range(start, stop):
        stats, mask, delta = read_frame(root, i)
        if previous is not None:
            change = float(np.count_nonzero(mask ^ previous) / stats['pixels'])
            diff = float(np.abs(delta - response).mean())
            require(.001 < change < .60, i, 'repeat or sudden jump in the walk')
            require(.00001 < diff < .012, i, 'lighting discontinuity')
            stats.update(matte_change=change, mean_light_difference=diff)
        previous, response = mask, delta
        result.append(stats)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--start', type=int, default=FIRST)
    cli.add_argument('--stop', type=int, default=END)
    cli.add_argument('--report', type=Path)
    args = cli.parse_args()
    rows = inspect(start=args.start, stop=args.stop)
    print('Frames', len(rows), 'pairs', len(rows)-1)
    for name in rows[-1]:
        if name == 'frame':
            continue
        group = [(r[name], r['frame']) for r in rows if name in r]
        print(name, min(group), max(group))
    if args.report:
        with args.report.open('x') as file:
            json.dump(rows, file, indent=2, allow_nan=False)
            file.write('\n')
