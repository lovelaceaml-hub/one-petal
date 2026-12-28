"""Optional checks on source geometry, approach timing and two short image tests."""
import argparse

import cv2
import numpy as np

from heart.boulevard import lens, verify, join
from heart.boulevard.geometry import ORIGIN
from heart.boulevard.lattice import CENTER, TIP
from . import camera
from .base import root


def inspect_set():
    mesh = root() / 'mesh'
    if not (root() / 'Boulevard.blend').is_file():
        raise FileNotFoundError('The editable set must be built first')
    tris = np.fromfile(mesh / 'detail3d.bin', '<f4').reshape(-1, 23)
    lights = np.fromfile(mesh / 'practicals.bin', '<f4').reshape(-1, 8)
    if not (np.isfinite(tris).all() and np.isfinite(lights).all() and len(lights)):
        raise ValueError('Missing lights or non-finite data')
    if set(np.unique(tris[:, 15])) != set(range(30, 36)):
        raise ValueError('Six optical classes expected')
    base = (mesh / 'mesh.bin').stat().st_size // (4 * 23)
    print(len(tris), 'added triangles,', len(lights), 'lamp samples,',
          base + len(tris), 'triangles before moving objects')


def inspect_camera():
    # The old/new projections both use the same survey and sensor.
    p = (CENTER + [0., 0., TIP])[None]
    coast = np.arange(1846, 1930, .02) / 24.
    for version in (camera.west, camera):
        version.install()
        x = np.array([verify.project(p, i / 24)[0, 0] for i in (1712, 1846)]) * 1920.
        rates = [np.max(np.abs([version.curve(t, n)[3] for t in coast])) for n in (1, 2)]
        print(version.__name__, 'tower change at 1920 px', round(x[1] - x[0], 1),
              'maximum lake yaw rate, acceleration', np.round(rates, 2))
    camera.install()
    verify.geometry()
    for t in (camera.START, camera.END):
        for n in (0, 1):
            np.testing.assert_allclose(camera.crane(t, n), camera.west.curve(t, n), atol=1e-6)
    samples = np.array([lens.camera(i / 24.) for i in range(lens.FIRST, lens.END)])
    samples[:, :3] -= ORIGIN
    np.testing.assert_allclose(samples, np.load(root() / 'camera.npy'), rtol=1e-8, atol=1e-6)
    print('Camera export agrees with the render lens at all shutter centres')


def inspect_tests():
    gray = []
    for i in range(1806, 1836):
        p = root() / 'motion' / f'{i:05d}.png'
        q = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
        if q is None or q.shape != (270, 480, 3) or q.dtype != np.uint8:
            raise ValueError(f'Expected a 480 by 270 8-bit test at {p.name}')
        gray.append(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY))
    if any(np.array_equal(a, b) for a, b in zip(gray, gray[1:])):
        raise ValueError('Duplicated frame in motion test')
    errors = [verify.follow(*gray[i:i + 3]) for i in range(len(gray) - 2)]
    print('Motion residual, median and peak', round(float(np.median(errors)), 3),
          round(max(errors), 3), 'at frame', np.argmax(errors) + 1807)
    means = np.mean(gray, axis=(1, 2))
    print('Largest adjacent luma change', round(float(np.abs(np.diff(means)).max()), 3))
    first = round(lens.meet * 24)
    for i in range(first, lens.END):
        p = root() / 'retained' / f'{i:05d}.png'
        q = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
        if q is None or q.dtype != np.uint8:
            raise ValueError(f'Missing retained frame {p.name}')
        np.testing.assert_array_equal(q[:, :, ::-1], join.retained(i / 24, 1920))
    print(lens.END - first, 'aerial frames agree exactly with the retained 1920-wide source')


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--images', action='store_true')
    images = args.parse_args().images
    inspect_set()
    inspect_camera()
    if images:
        inspect_tests()
