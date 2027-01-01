"""Exercise the gate and lighting checks without needing any film frames."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

os.environ.setdefault('ONE_PETAL_WORK', '.')
from . import inspect_motion as motion


class Moving(unittest.TestCase):
    def test_visible_edges(self):
        with TemporaryDirectory() as dst:
            root = Path(dst)
            matte = np.zeros((612, 1908), np.uint8)
            delta = np.zeros((*matte.shape, 3), 'f2')
            matte[120:240, 225:395] = 1
            delta[matte > 0] = .6

            def read():
                np.savez_compressed(root / 'd3670.npz', people=matte, rgb=delta,
                                    offset=[92, 506, 2048, 1152], spp=16)
                return motion.read_frame(root, 3670)

            stats = read()[0]
            self.assertEqual(stats['pixels'], 20400)
            self.assertEqual(stats['upper'], 120)
            matte[0, 0] = 1  # Off screen.
            self.assertEqual(read()[0]['upper'], 120)
            matte[0, 320] = 1
            with self.assertRaisesRegex(ValueError, 'head cut'):
                read()
            matte[0, 320] = 0
            matte[-1, 320] = 1
            with self.assertRaisesRegex(ValueError, 'foot cut'):
                read()
            matte[-1, 320] = 0
            delta[0, 0, 0] = np.nan
            with self.assertRaisesRegex(ValueError, 'invalid radiance'):
                read()
            delta.fill(.15)
            with self.assertRaisesRegex(ValueError, 'lighting'):
                read()

    def test_temporal(self):
        def pair(shift, gain):
            mask = np.zeros((50, 50), 'u1')
            mask[20:30, 20+shift:30+shift] = 1
            return {'pixels': 100}, mask, mask.astype('f4') * gain

        def run(shift, gain):
            with patch.object(motion, 'read_frame', side_effect=[pair(0,.5), pair(shift,gain)]):
                return motion.inspect(start=3632, stop=3634)

        self.assertAlmostEqual(run(1,.5)[1]['matte_change'], .2)
        with self.assertRaisesRegex(ValueError, 'repeat'):
            run(0, .5)
        with self.assertRaisesRegex(ValueError, 'jump'):
            run(5, .5)
        with self.assertRaisesRegex(ValueError, 'lighting'):
            run(1, 2.)
        with self.assertRaisesRegex(ValueError, 'two film frames'):
            motion.inspect(start=3650, stop=3651)


if __name__ == '__main__':
    unittest.main()
