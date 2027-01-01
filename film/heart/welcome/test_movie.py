"""Local-only optical and moving-picture tests. No production media is needed."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cv2
import numpy as np
from heart.welcome import CH, CW, DISPLAY, H, HEIGHT, Screen, W, playback, points, project
from heart.welcome.close import FIRST, STOP, lens
from heart.welcome.exposure import exposure
from heart.welcome.plates import index


class CameraTest(unittest.TestCase):
    def test_motion(self):
        widths, centers = [], []
        for j in np.arange(FIRST - 1, STOP + 1, 0.125):
            zoom, cy, strength, unit, center = lens(j)
            _, eye = project(j)
            self.assertGreaterEqual(zoom, 1.0 - 1e-8)
            self.assertTrue(-1.0e-8 <= strength <= 1.00000001)
            if j <= FIRST or j >= STOP:
                self.assertEqual(zoom, 1.0)
                self.assertEqual(cy, 540.0)
            pixels = zoom * unit * -eye[1] / (DISPLAY - eye[1])
            widths.append(CW * playback.WIDTH / W * pixels)
            centers.append(540 + zoom * unit * (center - eye[2]) - pixels * (HEIGHT - eye[2]))
        self.assertTrue(658.0 < max(widths) < 659.0)
        self.assertLess(abs(np.diff(widths)).max() * 8, 11.2)
        self.assertLess(abs(np.diff(centers)).max() * 8, 5.6)
        self.assertLess(abs(np.diff(widths, 2)).max() * 64, 0.6)
        self.assertLess(abs(np.diff(centers, 2)).max() * 64, 0.4)

    def test_background_camera(self):
        film = playback.Background
        self.assertEqual((film.first + 720, film.count), (93 * 24, 10 * 24))
        x = (np.array([film.left, film.left + film.width]) / W - .5) * CW
        z = HEIGHT + (.5 - np.array([film.top, film.top + film.height]) / H) * CH
        widths = []
        for j in range(film.first, film.first + film.count):
            mat, eye = project(j)
            for depth in (.115, .167):
                t = (depth - eye[1]) / (DISPLAY - eye[1])
                # Bound both axes at the front and back of each window post.
                self.assertLess(abs(eye[0] + t * (x - eye[0])).max(), .8715)
                pane_z = eye[2] + t * (z - eye[2])
                self.assertGreater(pane_z.min(), .985)
                self.assertLess(pane_z.max(), 2.252)
            pixels = points(mat, x, DISPLAY, HEIGHT)
            widths.append(abs(pixels[0, 0] - pixels[1, 0]))
        self.assertGreater(min(widths), 80.)
        self.assertTrue(200 < max(widths) < 210)

    def test_arch_switches(self):
        shape = (1080, 1920, 3)
        source = np.full(shape, 6000, np.uint16)
        other = np.full(shape, 26000, np.uint16)
        for frame in (1564, 1565, 1575, 1576):
            calls = []

            def read(t, frame=frame, calls=calls):
                calls.append(t)
                return source if t == frame else other

            revised = exposure(frame, read)
            if frame not in (1565, 1575):
                self.assertIs(source, revised)
                self.assertEqual(calls, [frame])
                continue
            self.assertEqual(calls, [frame, frame - 1, frame + 1])
            self.assertEqual(revised.dtype, np.uint16)
            self.assertEqual(int(source.max()), 6000)
            self.assertGreater(int(revised.max()), 25000)
            protected = slice(720, None) if frame == 1565 else slice(None, 1200)
            self.assertTrue(np.array_equal(revised[:, protected], source[:, protected]))

    def test_clean_source(self):
        frames = {index(i) for i in range(FIRST + 1, STOP)}
        self.assertEqual(frames - {None}, set(range(1143, 1251)))

    def test_missing_movie(self):
        with mock.patch.dict(os.environ, {'ONE_PETAL_CLOSE': '.'}):
            os.environ.pop('ONE_PETAL_SCREEN', None)
            with self.assertRaises(ValueError):
                Screen()


class PlaybackTest(unittest.TestCase):
    def test_offset_and_aspect(self):
        # A 4:3 test card and silent audio track. The 30 Hz rate is intentionally
        # different from the film rate. Avoid any dependence on private sources.
        with tempfile.TemporaryDirectory() as folder:
            test = Path(folder) / 'clock.mp4'
            subprocess.run(
                [
                    'ffmpeg',
                    '-nostdin',
                    '-v',
                    'error',
                    '-filter_threads',
                    '1',
                    '-f',
                    'lavfi',
                    '-i',
                    'testsrc2=size=160x120:rate=30:duration=11',
                    '-f',
                    'lavfi',
                    '-i',
                    'anullsrc=r=48000:cl=stereo:d=11',
                    '-threads:v',
                    '1',
                    '-c:v',
                    'libx264',
                    '-crf',
                    '16',
                    '-c:a',
                    'aac',
                    '-metadata',
                    'title=Clock',
                    str(test),
                ],
                check=True,
            )
            film = playback.Movie(test, 0.5)
            try:
                self.assertEqual(film.pictures.shape, (236, 234, 416, 3))
                first = film.image(playback.ON)[playback.IMAGE]
                later = film.image(playback.ON + 2)[playback.IMAGE]
                self.assertTrue(np.array_equal(first, film.pictures[0]))
                self.assertTrue(
                    np.array_equal(film.image(playback.OFF)[playback.IMAGE], film.pictures[-1])
                )
                self.assertGreater(float(cv2.absdiff(first, later).mean()), 1.0)
                for mask in (first[:, :51], first[:, -51:]):
                    self.assertEqual(mask.max(), 0.0)
                self.assertGreater(float(first[:, 52:-52].mean()), 40.0)
                a = playback.decode(test, 0.0)
                self.assertTrue(np.array_equal(first, a[12]))
            finally:
                film.close()
            self.assertIsNone(film.pictures)
            with mock.patch.dict(os.environ, {'ONE_PETAL_CLOSE': '.'}):
                screen = Screen(movie=test, start=1., background=True)
            self.assertIsNone(screen.focus)
            try:
                bg = screen.show
                self.assertEqual(bg.pictures.shape, (240, 216, 384, 3))
                view = np.s_[bg.top:bg.top+bg.height, bg.left:bg.left+bg.width]
                for frame, sample in [(1511, 0), (1512, 0), (1611, 99), (1751, 239), (1752, 239)]:
                    np.testing.assert_allclose(bg.image(frame)[view],
                                               bg.pictures[sample] * .72 + [4., 4., 3.], atol=.0001)
                self.assertGreater(float(cv2.absdiff(bg.pictures[0], bg.pictures[-1]).mean()), 1.)
            finally:
                screen.close()
            with self.assertRaises(ValueError):
                playback.Background(test, 1.5)
            for bad in (-0.1, 2.0, float('nan'), float('inf')):
                with self.assertRaises(ValueError):
                    playback.Movie(test, bad)


if __name__ == '__main__':
    cv2.setNumThreads(1)
    unittest.main()
