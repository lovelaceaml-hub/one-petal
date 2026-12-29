"""Render a single fixed Cycles sample group in the original set and camera."""
import argparse
import json
import resource
from time import monotonic, process_time
from unittest.mock import patch

import numpy as np

from heart.sunrise import HOME, density
from .performance import directed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--threads', type=int, default=1)
    p.add_argument('--width', type=int, default=2048)
    p.add_argument('--samples', type=int, required=True)
    p.add_argument('--frames', type=int, nargs='+')
    p.add_argument('--folder', default='company')
    args = p.parse_args()
    if not args.folder.isidentifier() or args.folder in ('members', 'patterns'):
        p.error('Use a new private subdirectory name')
    if args.width < 640 or args.width % 16 or min(args.samples, args.threads) < 1:
        p.error('Check the width, samples and thread count')
    frames = args.frames or [i for i in range(3535,3888) if density(i) == args.samples]
    if not frames or min(frames)<3535 or max(frames)>=3888:
        p.error('Select the moving part of the shot')
    root = HOME / args.folder
    root.mkdir(exist_ok=True)
    jobs = [i for i in frames if not (root/('d%04d.npz' % i)).is_file()]
    if not jobs:
        return
    from heart.sunrise import moving, vehicles, set as stage
    start, cpu = monotonic(), process_time()

    def report(tag):
        elapsed = monotonic()-start
        used = process_time()-cpu
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
        print(tag, 'elapsed %.2fs CPU %.2fs peak %.1f MiB' % (elapsed, used, peak), flush=True)

    with directed(), patch.object(stage, 'HOME', root), patch.object(vehicles, 'HOME', root):
        shot = moving.Exposure(root, args.width, args.threads)
        for name in ('parked.json','cars.npz'):
            if name.endswith('json'):
                assert json.loads((root/name).read_text()) == json.loads((HOME/name).read_text())
            else:
                with np.load(root/name) as actual, np.load(HOME/name) as expected:
                    assert set(actual) == set(expected)
                    for key in expected:
                        np.testing.assert_array_equal(actual[key], expected[key])
        report('Stage matched')
        shot.reference(args.samples)
        report('Empty')
        for i in jobs:
            shot.frame(i,args.samples)
            report('Exposed %d' % i)


if __name__ == '__main__':
    main()
