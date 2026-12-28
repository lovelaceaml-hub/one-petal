import os
from pathlib import Path

import cv2
from heart.sunrise.lens import Lens

if os.environ.get('ONE_PETAL_LENS') == 'west':
    from heart.west.ending import FixedLens as Lens

p = Path(os.environ['W']) / 'studio' / 'samples'
l = Lens()
for i in [3528, 3552, 3604, 3612, 3639, 3644, 3658, 3670, 3708, 3730, 3731, 3732, 3883, 3887]:
    n = p / f'm{i:04d}.png'
    if n.exists() or i >= 3535 and not (l.actions / f'd{i}.npz').exists():
        continue
    assert cv2.imwrite(str(n), l.picture(i), [16, 2])
    print(i, flush=True)
