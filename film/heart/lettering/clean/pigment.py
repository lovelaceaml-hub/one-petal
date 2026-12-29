"""Render only the pixels behind the first title, linear before the global look."""
import argparse
import sys
import time
from pathlib import Path
import numpy as np

ORIGIN = (680, 812, 560, 112)

def render(micro, out):
    sys.path.insert(0, str(micro.resolve()))
    from render import Scene
    class Plate(Scene):
        def finish(self, img, t, f, gain=None):
            return img
    out.mkdir(exist_ok=True, parents=True)
    scene = Plate(1)
    for i in range(6, 86):
        dest = out / f'{i:05}.npz'
        if dest.is_file():
            continue
        t = time.monotonic()
        raw = scene.frame(i, 1920, 1080, nt=1, spp=8, hspp=5, shutter=.1, crop=ORIGIN)
        temp = dest.with_suffix('.part.npz')
        np.savez_compressed(temp, rgb=raw.astype('f2'))
        temp.replace(dest)
        print(i, '%.1fs' % (time.monotonic()-t), flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('micro',type=Path)
    p.add_argument('out',type=Path)
    a = p.parse_args()
    render(a.micro,a.out)
