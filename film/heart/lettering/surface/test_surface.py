"""Native synthetic checks. No media or network access required."""
import unittest

import cv2
import numpy as np

if __package__:
    from .surface import reflect
else:
    from surface import reflect


class SurfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gray = 51 + 8*np.sin(np.arange(1080, dtype=np.float32)*.49)
        cls.plate = np.broadcast_to(gray[:, None, None], (1080, 1920, 3)).astype('u1')
        cls.ink = np.zeros((1080, 1920, 4), 'f4')
        cls.ink[164:384, 820:916] = (125., 177., 231., 1.)
        cls.ink[248:324, 916:1050] = (125., 177., 231., 1.)
        cls.water = np.zeros((1080, 1920), 'f4')
        cls.water[380:, 650:1270] = 1.
        cls.water[430:530, 833:887] = 0.
        for src in (cls.plate, cls.ink, cls.water):
            src.setflags(write=False)

    def test_output_and_permission(self):
        for kind in ('sea', 'hudson', 'lake'):
            with self.subTest(kind=kind):
                out = reflect(1257, self.plate, self.ink, None, kind, water=self.water)
                self.assertEqual(out.dtype, np.float32)
                self.assertEqual(out.shape, self.plate.shape)
                self.assertTrue(0 <= np.min(out) <= np.max(out) <= 255.)
                self.assertFalse(np.shares_memory(out, self.plate))
                delta = np.abs(out - self.plate)
                self.assertGreater(delta.max(), 1.)
                delta *= (1.-self.water)[:, :, None]
                self.assertEqual(delta.max(), 0.)

    def test_neutral(self):
        blank = np.zeros_like(self.ink)
        for kind in ('sea', 'hudson', 'lake'):
            a = reflect(1257, self.plate, self.ink, 380., kind, 0., self.water)
            b = reflect(1257, self.plate, blank, 380., kind, 1., self.water)
            self.assertTrue(np.array_equal(a, self.plate))
            self.assertTrue(np.array_equal(b, self.plate))
        for kind in ('hudson', 'lake'):
            out = reflect(1619, self.plate, self.ink, None, kind)
            self.assertTrue(np.array_equal(out, self.plate))

    def test_camera_and_gain(self):
        first = reflect(1257, self.plate, self.ink, None, 'sea')
        self.assertTrue(np.array_equal(first[:355], self.plate[:355]))
        self.assertGreater(float(first.max()), 80.)
        half = reflect(1257, self.plate, self.ink, None, 'sea', .5)
        self.assertLess(float(np.max(np.abs(.5*(first+self.plate)-half))), .001)
        repeated = reflect(1257, self.plate, self.ink, None, 'sea')
        self.assertTrue(np.array_equal(first, repeated))

    def test_premultiplication(self):
        dim = self.ink * .5
        for kind in ('sea', 'hudson', 'lake'):
            with self.subTest(kind=kind):
                out = reflect(1257, self.plate, self.ink, 380., kind, .5, self.water)
                half = reflect(1257, self.plate, dim, 380., kind, 1., self.water)
                self.assertLess(float(np.max(np.abs(half-out))), .001)

    def test_invalid_inputs(self):
        for axis, kind, amount, water in ((None, 'city', 1., None),
                                         (np.nan, 'sea', 1., None),
                                         (0., 'sea', -1., None),
                                         (0., 'sea', 1., self.water[::2])):
            with self.assertRaises(ValueError):
                reflect(1257, self.plate, self.ink, axis, kind, amount, water)
        with self.assertRaises(ValueError):
            reflect(1257, self.plate, self.ink[:, :, :3], None, 'sea')


if __name__ == '__main__':
    cv2.setNumThreads(1)
    unittest.main()
