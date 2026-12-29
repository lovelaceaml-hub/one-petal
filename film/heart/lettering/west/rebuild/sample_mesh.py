"""Keep the city features that cross the title, with the Journey transforms."""
import argparse
from pathlib import Path

import numpy as np


def compact(kind, p, output):
    name = output / (kind+'.npz')
    v, f = np.unique(p.reshape(-1, 3), axis=0, return_inverse=True)
    np.savez_compressed(name, v=v, f=f.astype('i4').reshape(-1, 3))
    print(kind, len(p), len(v), name.stat().st_size, flush=True)


def harvest(source, output):
    output.mkdir(parents=True, exist_ok=True)
    with np.load(source/'liberty/journey.npz') as q:
        v, f = q['v'], q['f']
        r = np.deg2rad(33.05)
        c, s = np.cos(r), np.sin(r)
        v = v @ np.float32([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + np.float32([0, 0, 49.96])
        np.savez_compressed(output/'liberty.npz', v=v, f=f)

    skyline, wtc, office, battery = [], [], [], []
    for file in ['ny/city.npz', 'nyc/cove.npz']:
        with np.load(source/file) as q:
            xyz = q['v'][q['f']]
            ids = q['id']
            mx = np.max(xyz[:, :, 2], 1)
            # The waterfront pass restores walls and ground below low roofs.
            mask = mx > 14.
            wtc.append(xyz[ids == 28])
            office.append(xyz[ids == 106])
            keep = (ids >= 21) & (ids <= 155) & (ids != 28) & (ids != 106) & (mx > 105)
            battery.append(xyz[keep])
            mask &= ~(keep | (ids == 28) | (ids == 106))
            # Discard the detail fixtures below low roofs.
            mask &= ((mx > 125) | (q['n'][:, 2] > .4))
            skyline.append(xyz[mask])
    for kind, ar in [('spire', wtc), ('window', office), ('bank', battery), ('shore', skyline)]:
        compact(kind, np.concatenate(ar), output)

    base = source/'strip/mesh'
    m = np.memmap(base/'mesh.bin', mode='r', dtype='<f4').reshape(-1, 23)
    a = m[:, :9].reshape(-1, 3, 3)
    x, y, z = a.mean(1).T
    k = m[:, 15]
    # Spatial and material tests separate the visible lattice, balloon and
    # wheel from neighboring pieces that use the same painted metal.
    radius = np.interp(z, [0, 29, 33, 50, 96, 112, 133, 161], [45, 34, 34, 20, 11, 8, 8, 11])
    tower = ((np.hypot(x-110, y+8) < 41) & (z > 1) & (np.abs(x-110)+np.abs(y+8) < radius)
             & np.isin(k, (7, 8, 9, 22)))
    balloon = (np.hypot(x-72.2, y+129) < 11.2) & (z > 12) & np.isin(k, (7, 8, 9, 10, 22))
    wheel = ((np.abs(x-472) < 32) & (np.abs(y-568) < 98) & (z > 29)
             & np.isin(k, (7, 8, 9, 13)))
    roof = (np.isin(k, (2, 21, 0, 26, 13)) & ((z > 24) | ((k == 2) & (z > 4)))
            & ~(tower | balloon | wheel))
    for kind, mask in [('tower', tower), ('balloon', balloon), ('wheel', wheel),
                       ('dome', k == 23), ('hotels', roof)]:
        compact(kind, a[mask], output)
    np.save(output/'lens.npy', np.load(source/'strip/camera.npy'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('output', type=Path)
    ar = ap.parse_args()
    harvest(ar.source, ar.output)
