"""Back-light key and tracking points for the Paris passage at 24 fps.

Read the moving lattice from its actual exposure. The projection tracks the
skyline and the central axis, including the approach underneath the arch.
No image or private path is embedded.
"""
from functools import lru_cache

import cv2
import numpy as np

from heart.measures import camera, geo

_W, _H = 1920, 1080
_X = np.arange(_W, dtype=np.float32)

# Dimensions in metres from the Eiffel stage. Include the 18 m set offset.
_TARGETS = {
    'tower_summit': (0., 0., 342.),
    'tower_axis': (0., 0., 118.),
    'tower_deck': (0., -35.35, 75.6),
    'tower_arch': (0., -39.35, 58.4),
    'tower_far_arch': (0., 39.35, 58.4),
    'tower_base': (0., 0., 18.),
}
_WORLD = np.array([geo(*xyz)[0] for xyz in _TARGETS.values()])


@lru_cache(maxsize=192)
def _view(i):
    eye, r, hfov = camera('paris', i / 24.)
    f = 960. / np.tan(np.radians(hfov * .5))
    p = (_WORLD - eye) @ r.T
    uv = [960., 540.] + p[:, :2] * [-f, f] / p[:, 2:3]
    # Vertical component of an untilted scene ray is zero at the horizon.
    horizon = 540. + ((_X - 960.) * r[0, 2] - f * r[2, 2]) / r[1, 2]
    return uv, horizon.astype(np.float32)


def anchors(i):
    """Return subpixel (x, y) locations on a 1920 by 1080 frame.

    Values outside the image are intentional. The summit leaves the frame
    first and the front arch rises overhead ahead of the rear one.
    """
    return {key: (float(x), float(y)) for key, (x, y) in zip(_TARGETS, _view(i)[0])}


def _smooth(t):
    t = np.clip(t, 0., 1.)
    return t * t * (3. - 2. * t)


def foreground(i, bgr):
    """Return a continuous float32 holdout in [0, 1]. One preserves the plate.

    Input is the full-range 8-bit BGR plate before adding any type.
    Valid film frames are 964 to 1097 inclusive. The petal uses its own key.
    """
    if bgr.shape != (_H, _W, 3) or bgr.dtype != np.uint8:
        raise ValueError('Expected a 1920 by 1080 byte BGR image')
    _, horizon = _view(i)
    # Allow for the tallest roof even when the sun is directly behind it.
    # Below the skyline all materials hold out, including the bright road.
    h0 = np.interp(i, (967, 984, 1008, 1028, 1048, 1066, 1084, 1097),
                   (-45., -42., -25., -5., 11., 15., 18., 25.))
    bottom = min(_H, int(np.max(horizon)) + 74)
    image = bgr[:bottom]
    green = cv2.extractChannel(image, 1)
    g = green.astype(np.float32)
    dy = horizon - np.arange(bottom, dtype=np.float32)[:, None]

    # Use the local bright aperture and a lower bound for overlaid trusses.
    # The larger sky gradient follows the camera's tilt. The smaller one
    # tracks the photographed clouds and light around each bit of the tower.
    sky = cv2.dilate(green, np.ones((17, 19), np.uint8))
    sky = cv2.blur(sky.astype(np.float32), (7, 7))
    low = 128. + 31. * _smooth((570. - dy) / 450.)
    np.maximum(sky, low, out=sky)
    diff = sky - g
    # Distant iron is warmer and hazier than its backlit underside on the
    # approach. Retain the partial coverage at the edges of each moving bar.
    dark = 56. - 22. * float(_smooth((i - 968.) / 112.))
    alpha = _smooth((diff - 7.) / (sky - dark - 4.))
    # Sunlit truss members can be much brighter than the iron key. Exclude
    # the peach sky with a luminance guard before restoring their highlights.
    metal = cv2.subtract(cv2.extractChannel(image, 2), green)
    color = _smooth((metal.astype(np.float32) - 20.) / 15.)
    color *= _smooth((221. - g) / 32.)
    np.maximum(alpha, color, out=alpha)

    # Roof textures have less separation and must not open transparent
    # windows. Back the roofs with a matte below the last visible gap.
    height = min(bottom, int(np.ptp(horizon)) + 212)
    floor = dy[-height:]
    relief = _smooth((diff[-height:] - 11.) / 43.)
    relief *= _smooth((h0 + 80. - floor) / 35.)
    np.maximum(relief, _smooth((h0 - floor) / 13.), out=relief)
    np.maximum(alpha[-height:], relief, out=alpha[-height:])
    # Below the last clean sky pixels a pale facade has the same luminance
    # as a cloud. Stop that ambiguity before the tone creates holes in it.
    band = alpha[-height:]
    sky_min = 149. + 40. * _smooth((1810. - _X) / 1420.)
    clear = (g[-height:] > sky_min) & (band < .34)
    local = cv2.erode(clear.astype(np.uint8),
                      np.ones((4, 3), np.uint8), anchor=(1, 3))
    distance = np.argmax(local[::-1], axis=0).astype(np.float32)
    # Cap how far up the hold can rise. The upper segment contains actual
    # truss holes that must remain open even if a dense bar lies underneath.
    top = np.minimum(h0 + 45., distance + (horizon - bottom))
    np.maximum(band, _smooth((top - floor) / 3.), out=band)
    matte = np.ones((_H, _W), np.float32)
    matte[:bottom] = alpha
    return matte
