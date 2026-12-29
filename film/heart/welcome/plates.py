"""Cache just the area needed under the moving type in the church close-up."""

import argparse
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from recut.look import WD, finish
from recut.timing import source


def index(i):
    t = source(i)
    if 1142.2 < t < 1250.5:
        return round(t)
    return None


def strips(i, number):
    """Use the full original when grading. The glows sample neighbouring pixels."""
    path = WD / 'source' / 'layers' / 'vegas' / f'{number:05d}.png'
    if not path.is_file():
        raise FileNotFoundError('Need the evening clean plates or the cached letter backgrounds')
    plate = cv2.imread(str(path))
    if plate is None or plate.shape != (1080, 1920, 3):
        raise ValueError(f'Unreadable Vegas frame {number}')
    frame = finish(plate, i)
    return np.concatenate([frame[482:622, 564:1356], frame[937:1072, 564:1356]])


@lru_cache(2)
def fields(folder, number):
    path = folder / 'letters' / f'{number:05d}.png'
    if not path.is_file():
        return None
    buf = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if buf is None or buf.shape != (275, 792, 3) or buf.dtype != np.uint16:
        raise ValueError(f'Bad letter background {number}')
    return buf


def prepare(folder):
    """All used source indices fall on one constant grade. Check repeats exactly."""
    dest = folder / 'letters'
    dest.mkdir(parents=True, exist_ok=True)
    done = set()
    for i in range(1536, 1736):
        n = index(i)
        if n is None:
            continue
        pieces = strips(i, n)
        path = dest / f'{n:05d}.png'
        if not path.exists():
            ok = cv2.imwrite(str(path), pieces, [cv2.IMWRITE_PNG_COMPRESSION, 3])
            if not ok:
                raise OSError(f'Could not cache plate {n}')
        if not np.array_equal(fields(folder, n), pieces):
            raise ValueError(f'Cache differs from the graded image at {i}')
        done.add(n)
    print(len(done), 'registered backgrounds, checked at every sample')


if __name__ == '__main__':
    cv2.setNumThreads(1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    prepare(parser.parse_args().folder)
