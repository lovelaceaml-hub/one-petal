"""Resolve the two mismatched exposures in Daylight's lamp switches."""

import cv2
import numpy as np
from heart.welcome import curve, mix, points, project
from recut.timing import source


def exposure(i, reader):
    # The east and west walls brighten independently. A motion-vector estimate
    # between states of very different luminance can bend an arch for one frame.
    # Reproject each neighbour before interpolating just the light in this bay.
    q = reader(i)
    if i not in (1565, 1575):
        return q
    sign = -1 if i == 1565 else 1
    left, right = reader(i - 1), reader(i + 1)
    a, e = project(i)
    s = float(a[0, 0] / -e[1])
    y0, y1 = 0, 1080
    x0, x1 = (0, 720) if sign < 0 else (1200, 1920)
    y, x = np.mgrid[y0:y1, x0:x1].astype('f') + 0.5
    dx = (x - 960) / s
    z0 = float((points(a, 0, 0, 0)[1] - 540) / s)
    dz = z0 + (540 - y) / s
    p = (dx - float(e[0])) / float(-e[1])
    r = (dz - float(e[2])) / float(-e[1])
    # One plane through the stucco at the front, a second through the back.
    # The column and steel lintel keep their own parallax during the switch.
    X = dx * sign
    R = (1.46**2 + 0.71**2) / (2 * 0.71)
    cap = 3.0 - R + np.sqrt(np.maximum(0.0, R**2 - (X - 5.14) ** 2))
    deep = curve(X, 3.57, 3.74) * curve(6.63 - X, 0.0, 0.18) * curve(cap - dz, 0.01, 0.23)
    d = 0.15 + deep * 2.61
    keep = (
        curve(X, 2.80, 3.33)
        * curve(7.85 - X, 0, 0.20)
        * curve(3.69 - dz, 0.0, 0.33)
        * curve(dz, -0.50, -0.22)
    )

    def see(t, image):
        mt, eye = project(t)
        u = (mt[0, 0] * (dx + d * p) + mt[0, 1] * d + mt[0, 2] * (dz + d * r) + mt[0, 3]) / (
            d - eye[1]
        ) - 0.5
        v = (mt[1, 0] * (dx + d * p) + mt[1, 1] * d + mt[1, 2] * (dz + d * r) + mt[1, 3]) / (
            d - eye[1]
        ) - 0.5
        return cv2.remap(
            image, u.astype('f'), v.astype('f'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        ).astype('f')

    l = see(i - 1, left)
    h = see(i + 1, right)
    f = (source(i) - source(i - 1)) / (source(i + 1) - source(i - 1))
    # Interpolate the reprojected exposures in a power-2 approximation to linear light.
    mapped = np.sqrt(l * l * (1.0 - f) + h * h * f)
    out = q.copy()
    out[:, x0:x1] = np.uint16(
        np.clip(mix(q[:, x0:x1].astype('f'), mapped, keep[..., None]) + 0.5, 0, 65535)
    )
    return out
