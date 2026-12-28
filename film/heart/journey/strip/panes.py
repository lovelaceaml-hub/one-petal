"""Optional room and stone lighting pass for the original Journey district.

Run after building the Strip. Apply once to an ungraded BGR boulevard
plate, including the far side of the glass, before weather, spray and petal.
Only the adjustment is traced. The full-size plate remains untouched.
Run python -m heart.journey.strip.panes to test the survey and compile.
"""
import ctypes as C
from functools import lru_cache
import hashlib
from importlib.util import find_spec
import os
from pathlib import Path
import subprocess

import numpy as np


def root():
    return Path(os.environ["ONE_PETAL_WORK"]) / "strip"


def _section(text, start, end):
    if text.count(start) != 1:
        raise ValueError(f"Missing or ambiguous pass boundary {start!r}")
    a = text.index(start)
    return text[a:text.index(end, a)]


def _ease(t):
    t = min(1., max(0., t))
    return t*t*t*(6.*t*t - 15.*t + 10.)


@lru_cache(1)
def _track():
    data = np.load(root() / "camera.npy", allow_pickle=False)
    if data.shape != (344,13) or not np.isfinite(data).all():
        raise ValueError("Expected 344 evaluated camera transforms")
    return data


def _source():
    text = (root() / 'boulevard.cpp').read_text()
    return ''.join([
        _section(text, '// A local ray renderer', 'struct Texture{'),
        _section(text, 'enum Material{', 'void addDetails();'),
        _section(text, 'inline bool intersect(', 'inline float tintAmt('),
        _section(text, 'inline V ray(', 'inline V blurPath('),
        Path(__file__).with_suffix('.hpp').read_text(),
    ])


@lru_cache(1)
def _kernel():
    text = _source()
    embree = Path(find_spec("heart.boulevard.district").origin).resolve().parents[2] / 'world/ext/embree'
    work = root() / 'panes'
    work.mkdir(exist_ok=True)
    key = hashlib.sha256((text + str(embree)).encode()).hexdigest()[:16]
    lib = work / f'panes-{key}.so'
    if not lib.exists():
        tmp = lib.with_suffix(f'.{os.getpid()}.tmp')
        subprocess.run(['g++', '-x', 'c++', '-', '-std=c++17', '-march=x86-64-v3',
                        '-O3', '-ffast-math', '-fno-finite-math-only', '-fPIC',
                        '-shared', '-I'+str(embree/'include'), '-L'+str(embree/'lib'),
                        '-lembree4', '-ltbb', '-lpthread', '-Wl,-rpath,'+str(embree/'lib'),
                        '-o', str(tmp)], input=text, text=True, check=True,
                       env={**os.environ, 'TMPDIR': str(work)})
        os.replace(tmp, lib)
    fn = C.CDLL(str(lib))
    f32 = np.ctypeslib.ndpointer(dtype=np.float32, flags=('C_CONTIGUOUS',))
    bgr = np.ctypeslib.ndpointer(dtype=np.uint8, flags=('C_CONTIGUOUS',))
    fn.survey.argtypes = [C.c_char_p]
    fn.survey.restype = fn.relight.restype = C.c_int
    fn.relight.argtypes = [bgr, C.c_int, C.c_int, f32, C.c_int, C.c_float, C.c_float]
    n = fn.survey(str(root() / 'mesh').encode())
    if n <= 0:
        raise ValueError(f'Invalid number of glazing bays ({n})')
    return fn


def _shutter(i):
    t = i / 24.
    width = .47 + .071 * _ease((t-79.) / 3.)
    count = 10
    delta = ((np.arange(count)+.5)/count-.5) * width
    # The evaluated rig already contains the origin shift. Use four
    # adjacent shutter centres to recover the path between them without
    # loading the original terrain or lens modules into the compositor.
    index = i-1660
    start = min(max(index-1,0),len(_track())-4)
    d = delta+(index-start)
    coeff = np.column_stack([-(d-1)*(d-2)*(d-3)/6., d*(d-2)*(d-3)/2.,
                             -d*(d-1)*(d-3)/2., d*(d-1)*(d-2)/6.])
    return np.float32(coeff @ _track()[start:start+4])


def apply(screen, i, rooms=1., stone=1.):
    """Trace masks on the surveyed facades. Each setting can be bypassed."""
    if not (0. <= rooms <= 1. and 0. <= stone <= 1.):
        raise ValueError('Use weights from zero to one')
    if not 1660 < i < 1961 or max(rooms, stone) == 0:
        return screen
    h,w = screen.shape[:2]
    if screen.shape != (h,w,3) or screen.dtype != np.uint8 or h*16 != w*9:
        raise ValueError('Use a 16 by 9 ungraded 8-bit BGR plate')
    fade = _ease((1961-i)/85.)
    poses = _shutter(i)
    if fade*max(rooms,stone) < .001:
        return screen
    output = screen.copy()
    status = _kernel().relight(output, w, h, poses, len(poses), fade*rooms, fade*stone)
    if status != 0:
        raise RuntimeError(f'Facade trace failed at {i} ({status})')
    return output


def check():
    """Check a fresh pass without replacing any input or output."""
    import cv2

    cv2.setNumThreads(1)
    source = root().parent / 'boulevard' / '01818.png'
    if not source.is_file():
        raise FileNotFoundError('Keep frame 1818 available for --check')
    plate = cv2.imread(str(source), cv2.IMREAD_UNCHANGED)
    if plate is None or plate.shape != (1080, 1920, 3) or plate.dtype != np.uint8:
        raise ValueError('Expected the original 1080p 8-bit BGR street plate')
    original = plate.copy()
    result = apply(plate, 1818)
    np.testing.assert_array_equal(plate, original)
    np.testing.assert_array_equal(result, apply(plate, 1818))
    for i in (1659, 1660, 1961, 1998, 2003):
        np.testing.assert_array_equal(apply(plate, i), plate)
    np.testing.assert_array_equal(apply(plate, 1818, 0., 0.), plate)
    # Compare the sky, replica tower, median and fountain array.
    # The near roofs and stone now graze the old tower and lake crop
    # corners. Keep every pixel outside the two affected intersections.
    for region in (np.s_[0:190, :], np.s_[258:604, 1270:1464],
                   np.s_[604:627, 1287:1464], np.s_[627:648, 1270:1464],
                   np.s_[475:668, 853:1062], np.s_[686:743, 404:1130],
                   np.s_[743:1077, 404:1154]):
        np.testing.assert_array_equal(result[region], plate[region])
    for start, stop in ((210, 502), (1560, 1825)):
        region = np.s_[338:478, start:stop]
        delta = cv2.absdiff(result[region], plate[region]).mean()
        if delta < 1.:
            raise ValueError('No visible material change at wall ' + str(start))
        print('Mean absolute change in wall at x', start, round(float(delta), 2))
    for area in (np.s_[746:763, 1505:1557], np.s_[828:911, 1387:1461]):
        if cv2.absdiff(result[area], plate[area]).mean() < 1.:
            raise ValueError('Missing roof or arcade relief')
    print('Repeat, bypass, joins and protected regions passed')


if __name__ == '__main__':
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Test using the ungraded Strip plate at 1818')
    if parser.parse_args().check:
        check()
    else:
        _kernel()
        print('Surveyed walls and panes ready')
