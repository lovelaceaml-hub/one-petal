"""Checks for the private edit that use no film or speech sources."""
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import soundfile as sf

from heart import revision
from heart.harbor.sunset import sun, sunset
from heart.invitation import harbor, twilight
from heart.welcome import Rays, wood
from heart.welcome.porch import aperture, paint_porch
from heart.sound import crossing, edit, pickups
from heart.welcome.replace import splice_reels


class TimingTest(unittest.TestCase):
    def test_keep_each_landmark(self):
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
        marks = [dict(start=34.588, end=35.4163)] * 16
        srt, csv_text, spans = crossing.text_tracks('\n\n'.join(text), '\n'.join(rows), marks)
        self.assertEqual(len(spans), 16)
        self.assertEqual(spans[5:8], [(34588, 35938), (42678, 44178), (51706, 53206)])
        self.assertEqual(srt.strip().split('\n\n')[5].splitlines()[-1], 'B')
        self.assertEqual(srt.strip().split('\n\n')[6].splitlines()[-1], 'C7,')
        self.assertEqual(srt.strip().split('\n\n')[7].splitlines()[-1], 'C8')
        result = list(csv.reader(io.StringIO(csv_text)))[1:]
        self.assertEqual(len(result), 19)
        self.assertEqual(result[6], ['k6', '34.588', '35.416', '830', '849'])
        self.assertEqual([row[0] for row in result], [f'k{i}' for i in edit.WORDS])
        self.assertEqual(result[7:], list(csv.reader(rows))[8:])
        with self.assertRaises(ValueError):
            crossing.text_tracks('\n\n'.join(text[:-1]), '\n'.join(rows), marks)


class RecordingTest(unittest.TestCase):
    def test_restore(self):
        # A tiny stereo test. Every value is an exact 24-bit PCM sample.
        with tempfile.TemporaryDirectory() as work, patch.object(edit, 'N', 480), \
                patch.object(pickups, 'INTERVALS', ((.001, .002), (.006, .009))):
            root = Path(work)
            source, out = root / 'source.wav', root / 'out.wav'
            data = np.arange(960, dtype=np.int32).reshape(480, 2) * 256
            sf.write(source, data, edit.SR, subtype='PCM_24')
            spec = dict(version=1, source_pcm=pickups.digest(data), cuts=[])
            for i, (a, b) in enumerate(((48, 96), (288, 432)), 1):
                data[a:b] *= -1
                sf.write(root / f'cut-{i:02d}.wav', data[a:b], edit.SR, subtype='PCM_24')
                spec['cuts'].append(dict(bounds=[a, b], pcm=pickups.digest(data[a:b])))
            spec['result_pcm'] = pickups.digest(data)
            plan = root / 'edits.json'
            plan.write_text(json.dumps(spec))
            pickups.assemble(source, root, out)
            self.assertTrue(np.array_equal(pickups.pcm(out, 480), data))
            with self.assertRaises(ValueError):
                pickups.assemble(source, root, out)
            target = root / 'bad.wav'
            with self.assertRaises(ValueError):
                pickups.assemble(out, root, target)
            spec['cuts'][0]['bounds'][0] += 1
            plan.write_text(json.dumps(spec))
            with self.assertRaises(ValueError):
                pickups.assemble(source, root, target)
            self.assertFalse(target.exists())

    def test_protected_windows(self):
        for first, last in ((41.55, 45.6), (51., 53.25), (93.67, 94.03), (135., 162.)):
            for a, b in (*crossing.EDITS, *pickups.INTERVALS):
                self.assertTrue(b <= first or a >= last)


class PictureTest(unittest.TestCase):
    def test_unobstructed_wall(self):
        # Both panes see warm timber. A framed sheet used to obscure the
        # change in grain across this precise part of the wall.
        for j in (1556, 1575, 1626, 1697, 1744):
            rays = Rays(j, porch=True)
            blank = np.zeros((*rays.dx.shape, 3), np.uint16)
            lit = paint_porch(j, rays, blank, 1., np.zeros(3, 'f'), wood)
            x, z = rays.at(3.817)
            patch = (np.abs(x - 6.30) < .268) & (np.abs(z - 1.545) < .34)
            patch &= aperture(rays) > .99
            self.assertGreater(int(patch.sum()), 600)
            self.assertLess(float(np.percentile(lit[patch, 2], 99))/257, 135)
            self.assertGreater(float(np.std(lit[patch, 2]))/257, 4)
            self.assertTrue(np.array_equal(lit[0], blank[0]))

    def test_setting_sun(self):
        values = np.array([sun(i / 24) for i in range(1226, 1419)])
        height = values[:, 3] - values[:, 1]
        self.assertTrue(np.all(np.diff(height) < 0))
        self.assertTrue(1366 <= int(np.argmin(abs(height))) + 1226 <= 1369)
        self.assertGreater(height[0], values[0, 5])
        self.assertLess(height[-1], -values[-1, 5])
        grey = np.full((1080, 1920, 3), 50200, dtype=np.uint16)
        self.assertIs(sunset(grey, 1225, None), grey)
        self.assertIs(sunset(grey, 1419, None), grey)
        # A fully opaque foreground patch blocks both glare and disc.
        cover = np.ones((132, 132), dtype='f')
        x, y = np.rint(sun(1345 / 24)[:2]).astype(int)
        with patch('heart.harbor.sunset.matte', return_value=(x-66, y-66, cover)):
            frame = sunset(grey, 1345, Path('.'))
        self.assertTrue(np.array_equal(grey[y-66:y+66, x-66:x+66], frame[y-66:y+66, x-66:x+66]))
        self.assertFalse(np.array_equal(grey, frame))
        self.assertTrue(np.array_equal(grey[:, -200:], frame[:, -200:]))

    def test_revision_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src, out = root / 'source.mp4', root / 'out.mp4'
            cuts = [(a, b) for a, b, _ in revision.parts(root)]
            self.assertEqual(cuts, [(1200, 1296), (1296, 1368), (1368, 1536),
                                    (2148, 2352), (2352, 2520), (2736, 3408)])
            with self.assertRaises(FileNotFoundError):
                revision.join(src, root, out)
            self.assertFalse(out.exists())
            out.write_bytes(b'original')
            with self.assertRaises(ValueError):
                revision.join(src, root, out)
            self.assertEqual(out.read_bytes(), b'original')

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
