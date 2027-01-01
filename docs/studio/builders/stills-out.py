import numpy as np
from common import hashfile, k, w
from heart.sunrise import HOME
from heart.sunrise.lens import Lens, cv2

p = None
for i, path in [(3552, w / 'qa' / '3552.png'), (3883, k / 'Stills' / '12 - The blossom.png')]:
    if not (HOME / 'members' / f'd{i}.npz').exists():
        continue
    if p is None:
        p = Lens()
    picture = p.picture(i, titles=False)
    if not path.exists():
        assert cv2.imwrite(str(path), picture, [16, 4])
    out = cv2.imread(str(path), -1)
    assert np.array_equal(out, picture)
    print('Verified picture', i, path.name, out.shape, out.dtype, hashfile(path)[:12])
