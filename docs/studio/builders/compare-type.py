import os
from pathlib import Path

import cv2
import numpy as np
from heart.last import type_over
from heart.sunrise.lens import Lens, lettering

if os.environ.get('ONE_PETAL_LENS') == 'west':
    from heart.west.ending import FixedLens as Lens

p = Path(os.environ['W']) / 'studio' / 'samples'
x = Lens()
f = 3670
base = x.picture(f, titles=False)
for name, fn in [('verse-previous', type_over), ('verse-now', lettering)]:
    img = fn(base.copy(), f)
    if fn == lettering:
        assert np.array_equal(img, cv2.imread(str(p / 'm3670.png'), -1))
    assert cv2.imwrite(str(p / (name + '.png')), img[675:1057, :1170], [16, 3])
