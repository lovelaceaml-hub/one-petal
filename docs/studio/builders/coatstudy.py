import cv2
import numpy as np
from heart.sunrise.lens import HOME, Lens, aperture, camera, film

# Read the same exposure as the film at sensor pitch, with just pixel integration.
q = Lens()
for i in [3612, 3639, 3678]:
    delta, mask = q.walkers(i)
    h, w = delta.shape[:2]
    field = cv2.resize(q.plate, (w, h), interpolation=cv2.INTER_AREA)
    field += delta
    lft, top, zoom = camera(i / 24.0)
    x0 = int(((1470 - (i - 3632) * 5.6) / (1920 * zoom) + lft) * w)
    y0 = int((788 / (1080 * zoom) + top) * h)
    x0 += {3612: 29, 3639: 14, 3678: 29}[i]
    y0 += {3612: 33, 3639: 41, 3678: 9}[i]
    # Fit the 268 by 173 panel to the open gate.
    pix = field[y0 - 136 : y0 + 135, x0 - 210 : x0 + 210]
    print(i, pix.shape)
    pix = aperture(np.maximum(pix, 0.0), 0.59)
    cv2.imwrite(str(HOME.parent / 'qa' / ('coatClear%d.png' % i)), film(pix), [16, 2])
