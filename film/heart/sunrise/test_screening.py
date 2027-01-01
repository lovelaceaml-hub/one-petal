"""Checks for editing the last reel and retaining the other tracks."""
from fractions import Fraction
from io import BytesIO
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

os.environ.setdefault('ONE_PETAL_WORK', '.')
from . import screening as c
from .lens import Lens, FIRST, END


class Viewing(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(c.END, END)
        self.assertEqual(FIRST - c.FIRST, 31)
        self.assertEqual(c.FIRST + c.TAIL, END)
        self.assertEqual(Fraction(END - c.CLIP, c.RATE), Fraction(81, 4))
        self.assertEqual((END - c.CLIP)*2000, 972000)

    def test_missing_bytes(self):
        # Normal, 64-bit, and end-of-container atoms must all skip correctly.
        payload = (struct.pack('>I4s8s', 16, b'free', b'padding!') +
                   struct.pack('>I4sQ4s', 1, b'tkhd', 20, b'test') +
                   struct.pack('>I4s4s', 0, b'tkhd', b'last'))
        scan = lambda s: list(c.atoms(BytesIO(s), 0, len(s), b'tkhd'))
        self.assertEqual(scan(payload), [(32,36), (44,48)])
        for data in [payload[:12], payload[:30], payload[:38], b'fake',
                     struct.pack('>I4s', 4, b'free')]:
            with self.assertRaises(ValueError):
                scan(data)

    def test_output(self):
        with TemporaryDirectory() as root:
            existing = Path(root)/'prior.mp4'
            existing.write_bytes(b'private')
            with self.assertRaises(FileExistsError):
                c.build(existing, existing, existing)
            self.assertEqual(existing.read_bytes(), b'private')
            fresh = existing.with_name('later.mp4')
            for values in [(True, True, 3), (False, False, 0)]:
                with self.assertRaises(ValueError):
                    c.build(existing, existing, fresh, *values)
            with patch.object(c, 'chapter', side_effect=ValueError('bad timing')):
                with self.assertRaises(ValueError):
                    c.build(existing, existing, fresh, clip=True)
            self.assertEqual(list(Path(root).iterdir()), [existing])

    def test_recovered_depth(self):
        with TemporaryDirectory() as root:
            d = Path(root)
            color = np.zeros((96,160,3),'f4')
            depth = np.full((96,160),23.,'f4')
            np.save(d/'test.npy',color)
            np.save(d/'test.depth.npy',depth)
            saved = Lens(d,'test')
            np.testing.assert_array_equal(saved.depth,depth)
            depth[1,2] = np.nan
            np.save(d/'test.depth.npy',depth)
            with self.assertRaises(ValueError):
                Lens(d,'test')
            # A new live Cycles render is the source of truth.
            (d/'test.exr').touch()
            with patch('heart.sunrise.lens.depth_pass', return_value=saved.depth):
                rebuilt = Lens(d,'test')
            np.testing.assert_array_equal(saved.plate,rebuilt.plate)
            np.testing.assert_array_equal(saved.depth,rebuilt.depth)


if __name__ == '__main__':
    unittest.main()
