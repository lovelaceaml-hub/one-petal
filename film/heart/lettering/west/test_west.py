"""Synthetic projection and visibility checks. No original images needed."""
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import cv2
import numpy as np

if __package__:
    from . import west
    from .rebuild.build_masks import EAST, WEST, Track, lens, sample
else:
    import west
    from rebuild.build_masks import EAST, WEST, Track, lens, sample


def fixture(target, value=255):
    records = {}
    dot = np.full((9, 9), value, np.uint8)
    encoded = cv2.imencode('.png', dot)[1].tobytes()
    with ZipFile(target, 'w') as z:
        for i in (1590, 1660, 1670, 1722, 1810):
            track = {'anchors': {'tower': [3., 4.]}, 'masks': {}}
            for name, x in [('spire', 25), ('tower', 52), ('glass', 25),
                            ('lake', 89), ('river', 106), ('ridge', 144)]:
                track['masks'][name] = [x, 14, 9, 9]
                z.writestr(f'{i}/{name}.png', encoded)
            records[str(i)] = track
        z.writestr('tracks.json', json.dumps({'schema': 'cities.v1', 'width': 1920,
                                             'height': 1080, 'entries': records}))


class Visibility(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.addCleanup(west.close)
        self.path = Path(root.name) / 'test.zip'
        fixture(self.path)
        self.assertEqual(west.configure(self.path), 5)

    def test_moving_glass(self):
        self.assertEqual(west.through(1660).max(), 0.)
        self.assertEqual(west.through(1722).min(), 1.)
        visible = west.through(1670)
        self.assertEqual(visible.shape, (1080, 1920))
        self.assertEqual(visible.dtype, np.float32)
        self.assertEqual(visible[16, 27], 1.)
        self.assertEqual(visible[16, 54], 0.)
        visible.fill(0.)
        self.assertEqual(west.through(1670)[16, 27], 1.)
        self.assertEqual(west.foreground(1670, None, 'east', blur=0)[16, 27], 1.)
        self.assertEqual(west.foreground(1670, None, 'west', blur=0)[16, 54], 1.)
        # Transmission is open only above the eastern dot.
        self.assertEqual(west.foreground(1670, None, blur=0).max(), 0.)

    def test_ridge_water_and_cutouts(self):
        self.assertEqual(west.foreground(1810, None)[16, 146], 0.)
        self.assertGreater(west.foreground(1810, None, ridge=True)[16, 146], .98)
        self.assertAlmostEqual(west.water(1810, blur=0)[18, 93], 1.)
        self.assertEqual(west.water(1590, blur=0)[18, 93], 0.)
        self.assertEqual(west.water(1590, blur=0)[18, 110], 1.)
        self.assertEqual(west.water(1590, blur=0)[14, 110], 0.)
        self.assertEqual(west.landmark(1810, 'balloon').max(), 0.)
        dot = west.landmark(1810, 'tower')
        self.assertTrue(0. < dot[16, 52] < 1.)
        self.assertGreater(dot[16, 54], .98)
        self.assertEqual(west.anchors(1810)['tower'], (3., 4.))

    def test_optional_wing(self):
        wing = self.path.with_name('edge.zip')
        img = cv2.imencode('.png', np.full((4, 5), 255, np.uint8))[1].tobytes()
        rows = {'1810': {'masks': {'wing': [20, 42, 5, 4]}}}
        with ZipFile(wing, 'w') as z:
            z.writestr('1810/wing.png', img)
            z.writestr('tracks.json', json.dumps({'schema': 'cities.wing.v1', 'width': 1920,
                                                 'height': 1080, 'entries': rows}))
        west.configure(self.path, wing=wing)
        self.assertEqual(west.landmark(1590, 'wing', blur=0).max(), 0.)
        self.assertEqual(west.landmark(1810, 'wing', blur=0)[42, 20], 1.)
        self.assertEqual(west.foreground(1810, None, 'west', blur=0)[42, 20], 0.)
        with self.assertRaises(ValueError):
            west.configure(self.path, wing=self.path)
        self.assertEqual(west.landmark(1810, 'wing', blur=0)[42, 20], 1.)

    def test_invalid_input(self):
        with self.assertRaises(KeyError):
            west.foreground(1900, None)
        with self.assertRaises(TypeError):
            west.anchors(1810.1)
        with self.assertRaises(ValueError):
            west.foreground(1810, np.zeros((540, 960, 3), np.uint8))
        with self.assertRaises(ValueError):
            west.landmark(1810, 'other')
        with self.assertRaises(ValueError):
            west.water(1810, 'other')

    def test_rebinding_clears_cache(self):
        self.assertEqual(west.landmark(1810, 'tower', blur=0).max(), 1.)
        second = self.path.parent / 'second.zip'
        fixture(second, value=64)
        west.configure(second)
        self.assertAlmostEqual(west.landmark(1810, 'tower', blur=0).max(), 64./255.)


class Projection(unittest.TestCase):
    def test_anchors(self):
        for kind, base in [(EAST, (0., 0., 0.)), (WEST, (5900., -3600., -80.))]:
            c = lens(*base, 0, 0, 0, 90, kind)
            self.assertEqual(Track.project(c, [0, 5, 0]), [960., 540.])
            self.assertEqual(Track.project(c, [1, 5, 1]), [1152., 348.])
            self.assertIsNone(Track.project(c, [1, -5, 1]))

    def test_balanced_shutter(self):
        for count in (2, 4, 8):
            data = np.array([sample(i, count) for i in range(count)])
            np.testing.assert_allclose(data.mean(0), np.zeros(3))
            self.assertLess(float(np.abs(data).max()), .5)


if __name__ == '__main__':
    unittest.main()
