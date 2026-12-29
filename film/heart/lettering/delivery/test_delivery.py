"""Unit checks and a no-media integration fixture for lettering exports."""
from contextlib import ExitStack, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import subprocess as sp
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave
from zipfile import ZipFile

import cv2
import numpy as np

from heart.journey import release
from heart.lettering import recovery
from recut import deliver
from . import pixels, render, publish

cv2.setNumThreads(1)


class RecoveryInstructions(unittest.TestCase):
    def test_saved_and_current_notes_are_distinct_from_changed_notes(self):
        old = b"Original recovery notes"
        with TemporaryDirectory() as td, patch.object(
                recovery, "ORIGINAL_README_SHA256", recovery.digest(old)):
            file = Path(td) / "materials.zip"
            for data in (old, recovery.README, b"Changed", None):
                with self.subTest(size=len(data or b"")):
                    with ZipFile(file, "w") as z:
                        z.writestr("README.txt" if data else "other.txt", data or b"missing")
                    if data in (old, recovery.README):
                        self.assertEqual(recovery.stored_instructions(file), data)
                    else:
                        with self.assertRaisesRegex(ValueError, "instructions"):
                            recovery.stored_instructions(file)


class Placement(unittest.TestCase):
    def test_overlaps_touching_and_gap(self):
        plan = render.read_plan(dict(revision='v1', ranges=[[7, 11], [2, 5], [5, 8], [17, 18]]))
        self.assertEqual(plan['ranges'], [[2, 11], [17, 18]])
        self.assertEqual(render.cuts(plan, [(0, 8), (8, 12), (12, 16), (16, 20)]),
                         [(0, 8, [2, 3, 4, 5, 6, 7]), (8, 12, [8, 9, 10]), (16, 20, [17])])

    def test_bad_clock(self):
        for ranges in ([], [[0, False]], [[2, 2]], [[0, 3889]], [[-1, 3]], [[3, 3.5]], [4]):
            with self.subTest(ranges=ranges), self.assertRaises(ValueError):
                render.read_plan(dict(revision='v1', ranges=ranges))


class Precision(unittest.TestCase):
    def test_noop_and_one_white_patch(self):
        for mode, dtype, white in [('u8', 'u1', 255), ('u16', 'u2', 65535), ('f32', 'f4', 255.)]:
            before = np.zeros((10, 16, 3), dtype)
            native = np.full((15, 16), 512, np.uint16)
            native[:10] = 64
            base = native.copy()
            self.assertEqual(pixels.mix(native, pixels.changed(before, before, mode)), (0, 0, 0))
            np.testing.assert_array_equal(native, base)
            printed = before.astype('f4')
            printed[1:7, 5:14] = white
            self.assertEqual(pixels.mix(native, pixels.changed(before, printed, mode)), (54, 0, 0))
            base[1:7, 5:14] = 940
            np.testing.assert_array_equal(native, base)

    def test_blue_and_red_chroma_sites(self):
        for colour, y, cb, cr in [([255, 0, 0], 127, 960, 471), ([0, 0, 255], 250, 409, 960)]:
            src = np.zeros((6, 10, 3), 'u1')
            native = np.full((9, 10), 512, 'u2')
            native[:6] = 64
            result = src.copy()
            result[:] = colour
            self.assertEqual(pixels.mix(native, pixels.changed(src, result, 'u8')), (60, 15, 15))
            np.testing.assert_array_equal(native[:6], y)
            u, v = native[6:].reshape(2, 3, 5)
            np.testing.assert_array_equal(u, cb)
            np.testing.assert_array_equal(v, cr)

    def test_left_chroma(self):
        # A single blue pixel on the second row shares the first chroma row.
        src = np.zeros((6, 10, 3), 'u1')
        native = np.full((9, 10), 512, 'u2')
        result = src.copy()
        result[1, 3, 0] = 255
        pixels.mix(native, pixels.changed(src, result, 'u8'))
        expected = np.full((3, 5), 512)
        expected[0, 1:3] += 56
        np.testing.assert_array_equal(native[6:].reshape(2, 3, 5)[0], expected)

    def test_bad_output(self):
        src = np.zeros((6, 10, 3), 'u1')
        for bad in ('f8', 'u2', 'i1'):
            with self.assertRaises(ValueError):
                pixels.changed(src, src.astype(bad), 'u8')
        for bad in (np.nan, np.inf, -.1, 265.):
            with self.assertRaises(ValueError):
                pixels.changed(src, np.full(src.shape, bad, 'f4'), 'u8')


class Screening(unittest.TestCase):
    def test_chapter_receipts_survive_resume_and_reject_other_master(self):
        with TemporaryDirectory() as tmp, ExitStack() as stack, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            master, mix, folder = root / 'master', root / 'bed', root / 'chapters'
            master.write_bytes(b'example')
            mix.write_bytes(b'example bed')
            folder.mkdir()
            records = root / 'records'
            stack.enter_context(patch.object(publish, 'MIX', render.sha(mix)))

            def fake_chapter(master, mix, folder, key, threads, verify):
                path = publish.playback.location(folder, key)
                self.assertEqual(verify, path.is_file())
                if not verify:
                    path.write_text(key)
                return dict(source=render.sha(master), key=key, sha256=render.sha(path))

            stack.enter_context(patch.object(publish.playback, 'chapter', fake_chapter))
            printed = publish.chapters(master, mix, folder, records=records, threads=1)
            self.assertEqual(len(printed), 7)
            self.assertEqual(printed, publish.chapters(master, mix, folder, records=records,
                                                       threads=1, verify=True))
            self.assertEqual(len(list(records.glob('*.json'))), 7)
            master.write_bytes(b'other')
            with self.assertRaisesRegex(ValueError, 'Existing check'):
                publish.chapters(master, mix, folder, records=records)

    def test_compact_progress_removed_from_json(self):
        with TemporaryDirectory() as tmp, ExitStack() as stack, redirect_stdout(io.StringIO()) as stream:
            root = Path(tmp)
            sub = root / 'words.srt'
            sub.write_bytes(b'example')
            stack.enter_context(patch.object(publish, 'CAPTIONS', render.sha(sub)))
            stack.enter_context(patch.object(publish.playback, 'movie',
                                             lambda *args: print('analysis passed\n{"captions":19}')))
            receipt = root / 'screen.json'
            out = root / 'screen.mp4'
            result = publish.movie(out, out, sub, out, threads=1, receipt=receipt)
            self.assertEqual(result, json.loads(receipt.read_text()))
            self.assertEqual(result, json.loads(stream.getvalue()))
            with self.assertRaisesRegex(ValueError, 'new JSON'):
                publish.movie(out, out, sub, out, threads=1, receipt=receipt)


def sample(i, bgr):
    """Uniformly animated shape for a tiny fixture. Contains no film pixels."""
    if i <= 6:
        return None
    p = bgr.astype(np.float32)
    p[380:460, 384 + i:426 + i] = [132.75, 64., 212.]
    return p


def synthetic(root):
    """Create three independent six-frame groups and a synthetic stereo bed."""
    for first in [0, 6, 12]:
        with render.writer(root / f'{first}.mp4', 1) as pipe:
            picture = np.full((1620, 1920), 512, 'u2')
            for i in range(first, first + 6):
                picture[:1080, :] = 180 + 19 * i
                pipe.write(memoryview(picture))
    (root / 'edit.txt').write_text("file 0.mp4\nfile 6.mp4\nfile 12.mp4\n")
    with wave.open(str(root / 'test.wav'), 'wb') as wav:
        wav.setparams((2, 3, 48000, 18 * 2000, 'NONE', 'NONE'))
        wav.writeframes(b'\x17\x00\x00\xf8\xff\xff' * 36000)
    sp.run([*deliver.FFMPEG, '-f', 'concat', '-safe', '1', '-i', 'edit.txt', '-i', 'test.wav',
            '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-tag:v', 'hvc1',
            '-c:a', 'alac', '-sample_fmt', 's32p', *deliver.TAIL, 'base.mp4'],
           cwd=root, check=True)
    return root / 'base.mp4', root / 'test.wav'


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'Needs FFmpeg')
class Pipeline(unittest.TestCase):
    def test_raw_input_is_bt709(self):
        # With output-only colour tags FFmpeg may silently reinterpret the
        # 709 planes as limited-range 601 and insert a second conversion.
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'uniform.mp4'
            frame = np.full((1620, 1920), 766, 'u2')
            u, v = frame[1080:].reshape((2, 540, 960))
            u[:] = 149
            v[:] = 597
            with render.writer(path, 1) as pipe:
                for _ in range(4):
                    pipe.write(memoryview(frame))
            for _, decoded in render.read_group(path, 0, 4):
                native = decoded.to_ndarray()
                for plane, expected in zip([native[:1080], *native[1080:].reshape(2, 540, 960)],
                                           (766, 149, 597)):
                    self.assertLessEqual(abs(float(np.median(plane)) - expected), 2.)

    def test_resume_splice_decode_and_tamper(self):
        with TemporaryDirectory() as tmp, ExitStack() as stack, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            master, mix = synthetic(root)
            for mod in (release, release.replace, render, publish):
                stack.enter_context(patch.object(mod, 'COUNT', 18))
            for mod in (render, publish):
                stack.enter_context(patch.object(mod, 'JOURNEY', render.sha(master)))
            stack.enter_context(patch.object(release.replace.edit, 'CUTS', (0, 12, 18)))
            stack.enter_context(patch.object(publish, 'MIX', render.sha(mix)))
            plan = render.read_plan(dict(ranges=[[1, 4], [7, 11]], revision='test1'))
            cache = root / 'groups'
            renderer = __name__ + ':sample'
            self.assertEqual(render.scan(master, plan)['groups'], [[0, 6], [6, 12]])
            render.render(master, plan, cache, renderer, threads=1, starts=[6])
            with self.assertRaises(FileNotFoundError):
                publish.join(master, plan, cache, mix, root / 'new.mp4')
            render.render(master, plan, cache, renderer, threads=1)
            with self.assertRaisesRegex(ValueError, 'or CRF differs'):
                render.render(master, plan, cache, renderer, threads=1, crf=9)
            with self.assertRaisesRegex(ValueError, 'another release'):
                render.render(master, dict(plan, revision='test2'), cache, renderer, threads=1)
            out = root / 'new.mp4'
            info = publish.join(master, plan, cache, mix, out)
            self.assertEqual((info['retained'], info['replaced'], info['requested'], info['changed']),
                             (12, 6, 7, 4))
            self.assertEqual(info['audio']['samples'], 36000)
            self.assertEqual(info, publish.verify(master, mix, out))
            self.assertEqual(info, publish.verify(master, mix, out, plan=plan))
            with self.assertRaisesRegex(ValueError, 'requested edit plan'):
                publish.verify(master, mix, out, plan=dict(plan, ranges=[[0, 1]]))
            with self.assertRaisesRegex(ValueError, 'requested edit plan'):
                publish.verify(master, mix, out, plan=dict(plan, revision='another-edit'))
            with self.assertRaises(ValueError):
                publish.join(master, plan, cache, mix, out)
            edited = cache / '0006-0012' / 'picture.mp4'
            with edited.open('ab') as fp:
                fp.write(b'changed')
            with self.assertRaisesRegex(ValueError, 'Altered group'):
                render.render(master, plan, cache, renderer, threads=1)
            info['edits'][1]['packet_digest'] = '0' * 64
            out.with_suffix('.checks.json').write_text(json.dumps(info))
            with self.assertRaisesRegex(ValueError, 'packets differ'):
                publish.verify(master, mix, out)


if __name__ == '__main__':
    unittest.main()
