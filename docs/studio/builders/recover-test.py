import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from heart.sunrise.lens import HOME, Lens

base = Path(os.environ['K']) / 'Finishing' / 'Morning set'
with TemporaryDirectory(dir=HOME.parent / 'tmp') as folder:
    root = Path(folder) / 'daylight'
    for p in sorted(base.glob('*.zip')):
        with ZipFile(p) as z:
            for file in z.namelist():
                if file.startswith('daylight/') and (file.endswith('.npy') or file.endswith('.npz')):
                    z.extract(file, folder)
    a, b = Lens(), Lens(root)
    assert np.array_equal(a.plate, b.plate) and np.array_equal(a.depth, b.depth)
    for n in '06 08 16'.split():
        assert np.array_equal(a.reference(int(n)), b.reference(int(n)))
    for i in map(int, sys.argv[1:]):
        for y in (False, True):
            pix1 = a.picture(i, titles=y)
            pix2 = b.picture(i, titles=y)
            assert np.array_equal(pix1, pix2)
        print('Verified', i)
    print('restored exact custom depth and scene')
