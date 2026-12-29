"""Separate the lake's near west wing as a foreground wipe for the city name."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import cv2
import numpy as np

if __package__:
    from .build_masks import H, W, WEST, Stage, ease, sample
    from .pack import store, write_member
else:
    from build_masks import H, W, WEST, Stage, ease, sample
    from pack import store, write_member

FRAMES = range(1660, 1922)


class Wing(Stage):
    def __init__(self, sources, camera, lib):
        super().__init__(sources, camera, lib)
        xyz, tri, _ = self.mesh('hotels')
        x, y, z = xyz[tri].mean(1).T
        # Isolate the long curved facade and its stepped crown. The low
        # restaurants at its foot and the hotel beyond it stay uncovered.
        keep = (x > -313) & (x < -225) & (y > -61) & (y < 192) & (z > 15.)
        verts, faces = np.unique(tri[keep], return_inverse=True)
        if not len(verts):
            raise ValueError('The original measured wing is missing')
        self.vertices = np.ascontiguousarray(xyz[verts], dtype='f4')
        self.triangles = np.ascontiguousarray(faces.reshape(-1, 3), dtype='i4')

    def mask(self, i, passes=8):
        t = i/24
        shutter = .47 + .071*ease(t, 79., 82.)
        v, f = self.vertices, self.triangles
        target = np.zeros((H, W), 'u1')
        for j in range(passes):
            phase, dx, dy = sample(j, passes)
            c = self.track.at(WEST, i, phase*shutter)
            self.lib.clear_grid(self.grid)
            self.lib.draw(self.grid, 1, c.ctypes.data, len(v), v.ctypes.data,
                          len(f), f.ctypes.data, dx, dy)
            self.lib.read_grid(self.grid, self.scale, 1, target.ctypes.data)
        return np.rint(target*float(255/passes)).astype('u1')


def build(sources, camera, lib, output):
    cv2.setNumThreads(1)
    stage = Wing(sources, camera, lib)
    records = {}
    try:
        with zipfile.ZipFile(output, 'x') as z:
            for i in FRAMES:
                masks = {}
                store(z, stage.mask(i), i, 'wing', masks)
                records[str(i)] = {'masks': masks}
            index = {'schema': 'cities.wing.v1', 'width': W, 'height': H,
                     'samples': 8, 'entries': records}
            data = json.dumps(index, sort_keys=True, separators=(',', ':'))
            write_member(z, 'tracks.json', data, zipfile.ZIP_DEFLATED)
    finally:
        stage.close()
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None or json.loads(z.read('tracks.json')) != index:
            raise ValueError('Invalid wing archive')
        stored = len(z.namelist())-1
    with output.open('rb') as handle:
        sha = hashlib.file_digest(handle, 'sha256').hexdigest()
    print('Verified wing package', len(records), 'exposures', stored, 'PNGs',
          output.stat().st_size, 'bytes', sha)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('sources', 'camera', 'lib', 'output'):
        p.add_argument(key, type=Path)
    build(**vars(p.parse_args()))
