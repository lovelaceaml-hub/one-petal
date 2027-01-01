"""Prepare waterline silhouettes from the archived city geometry."""
import argparse
from io import BytesIO
from pathlib import Path
import zipfile

import numpy as np

if __package__:
    from .sample_mesh import compact
else:
    from sample_mesh import compact


def coastline(west, journey, lakes, output):
    walls = []
    for package, members in [(west, ['ny/city.npz', 'ny/ferry.npz']),
                             (journey, ['nyc/cove.npz', 'liberty/garden.npz'])]:
        with zipfile.ZipFile(package) as z:
            for entry in members:
                with np.load(BytesIO(z.read(entry))) as src:
                    p = src['v'][src['f']]
                    if entry == 'ny/ferry.npz':
                        np.savez_compressed(output/'ferry.npz', v=src['v'], f=src['f'],
                                            motion=src['motion'])
                    elif entry == 'liberty/garden.npz':
                        compact('island', p, output)
                    else:
                        # Coast walls and ground caps are separate from the skyline.
                        k = src['m']
                        select = np.isin(k, [0, 1, 2]) | (p[:, :, 2].min(1) <= 1.1)
                        walls.append(p[select])
    compact('walls', np.concatenate(walls), output)
    with np.load(lakes) as ar:
        v = ar['v'].copy()
        v[:, 2] -= (v[:, 0]**2+v[:, 1]**2)/(2.*7.3e6)
        v -= np.float32([5900, -3600, -80])
        tri = v[ar['t']]
        keep = np.abs(tri[:, :, 0].mean(1)) < 215
        keep &= np.abs(tri[:, :, 1].mean(1)) < 206
        compact('lake', tri[keep], output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['west', 'journey', 'lakes', 'output']:
        p.add_argument(name, type=Path)
    coastline(**vars(p.parse_args()))
