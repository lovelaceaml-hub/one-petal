"""Checks for the private edit that use no film or speech sources."""
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from heart.invitation import harbor, twilight
from heart.sound import crossing, edit
from heart.welcome.replace import splice_reels


class TimingTest(unittest.TestCase):
    def test_renumber(self):
        # Mimic the source layout with entirely fictional phrases and marks.
        starts = [900, 8000, 15000, 21000, 27390, 34327, 42678, 51706,
                  74666, 96544, 98848, 107200, 114100, 126200, 137000, 150000]
        text, rows = [], ['label,start,end,first,last']
        for i, start in enumerate(starts, 1):
            wording = 'A B' if i == 6 else f'C{i}'
            interval = f'{edit.stamp(start)} --> {edit.stamp(start + 1500)}'
            text.append(f'{i}\n{interval}\n{wording}')
        for i in edit.WORDS:
            start = starts[i - 1] / 1000
            rows.append(f'k{i},{start},{start + .55},0,1')
        marks = [dict(start=34.588, end=35.4163)] * 15
        srt, csv_text, spans = crossing.text_tracks('\n\n'.join(text), '\n'.join(rows), marks)
        self.assertEqual(len(spans), 15)
        self.assertEqual(spans[5:7], [(34588, 35938), (51706, 53206)])
        self.assertEqual(srt.strip().split('\n\n')[5].splitlines()[-1], 'B')
        self.assertEqual(srt.strip().split('\n\n')[6].splitlines()[-1], 'C8')
        result = list(csv.reader(io.StringIO(csv_text)))[1:]
        self.assertEqual(len(result), 18)
        self.assertEqual(result[6], ['k6', '34.588', '35.416', '830', '849'])
        self.assertNotIn('k7', [row[0] for row in result])
        with self.assertRaises(ValueError):
            crossing.text_tracks('\n\n'.join(text[:-1]), '\n'.join(rows), marks)


class PictureTest(unittest.TestCase):
    def test_cuts(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            target = root / 'out.mp4'
            good = (1296, 1368, root / 'part.mp4')
            for regions in ([], [(1296, 1370, good[2])], [good, good],
                            [(1908, 2004, good[2]), good]):
                with self.assertRaises(ValueError):
                    splice_reels(root / 'source.mp4', regions, target)
            self.assertFalse(target.exists())

    def test_selective_color(self):
        base = np.full((1080, 1920, 3), 50000, dtype=np.uint16)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for i in (1296, 1420):
                self.assertIs(harbor(base, i, root), base)
            for i in (1920, 2490):
                self.assertIs(twilight(base, i, root), base)
            alpha = np.zeros((64, 64), np.uint8)
            alpha[16:48, 16:48] = 255
            with patch('heart.invitation.box', return_value=(100, 40, 64)):
                with self.assertRaises(ValueError):
                    harbor(base, 1350, root)
                self.assertTrue(cv2.imwrite(str(root / '1350.png'), alpha))
                rose = harbor(base, 1350, root)
                self.assertLess(rose[72, 132, 1], rose[72, 132, 0])
                self.assertTrue(np.array_equal(rose[0], base[0]))
                self.assertTrue(np.array_equal(rose[104:], base[104:]))
                rgba = np.zeros((64, 64, 4), np.uint8)
                rgba[:, :, 3] = alpha
                self.assertTrue(cv2.imwrite(str(root / '02032.png'), rgba))
                blue = twilight(base, 2032, root)
                self.assertGreater(blue[72, 132, 2], blue[72, 80, 2])
                self.assertGreater(blue[72, 80, 0], blue[72, 80, 2])
                self.assertTrue(np.array_equal(blue[690:], base[690:]))
        self.assertEqual(int(base.min()), 50000)


if __name__ == '__main__':
    unittest.main()
