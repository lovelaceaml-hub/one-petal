"""Reproject the Cycles entrance and its depth pass for the invitation.

Inputs are Daylight frame indices. Distances are in metres at the facade.
"""

import math
from functools import lru_cache

import cv2
import numpy as np
from recut.look import LINES, finish, gate, ink

from . import DISPLAY, Rays, curve, fixture, mix, plates, points, project, vector

DEPTH = 15.5
NEG = 7.54
SENSOR = 2784
HIGH = 1566
DENS = SENSOR / NEG
CENTER = 2.145
OFF = -0.28
FIRST, STOP = 1535, 1736


def ease(v, a, b):
    u = max(0.0, min(1.0, (v - a) / (b - a)))
    return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))


@lru_cache(1)
def load(folder):
    raw = cv2.imread(str(folder / 'negative.png'), -1)
    depth = cv2.imread(str(folder / 'depth.png'), -1)
    if (
        raw is None
        or depth is None
        or raw.shape != (HIGH, SENSOR, 3)
        or depth.shape != raw.shape[:2]
        or raw.dtype != np.uint16
        or depth.dtype != np.uint16
    ):
        raise ValueError('Need the full-resolution 16-bit Cycles colour and depth files')
    return raw, depth.astype('f') * 0.0001 - 1.0


def lens(i):
    mat, eye = project(i)
    s = float(mat[0, 0] / -eye[1])
    u = points(mat, 0, 0, 0)[1]
    z = float((u - 540) / s)
    # Keep the original entrance, landing and upward journey. Smooth the
    # change in angle of view and ease the tilt towards the centre of the TV.
    strength = ease(i, FIRST, 1625) * (1 - ease(i, 1653, STOP))
    view = 4.76
    high = 1.661
    zoom = math.exp(strength * math.log(1920 / (s * view)))
    center = z + strength * (high - z)
    return zoom, 540.0 + s * (z - center), strength, s, center


def clean(q, i, folder):
    """Restore just the graded strips under the original type before zooming."""
    number = plates.index(i)
    if number is None:
        return q
    strips = plates.fields(folder, number)
    if strips is None:
        strips = plates.strips(i, number)
    q = q.copy()
    for ya, yb, xa, xb, top in [(482, 622, 636, 1284, 0), (937, 1072, 564, 1356, 140)]:
        y, x = np.ogrid[ya:yb, xa:xb]
        mask = curve(np.minimum(y - ya, yb - y), 0, 15) * curve(np.minimum(x - xa, xb - x), 0, 25)
        view = q[ya:yb, xa:xb]
        paper = strips[top : top + yb - ya, xa - 564 : xb - 564]
        view[:] = mix(view.astype('f'), paper.astype('f'), mask.astype('f')[..., None]) + 0.5
    return q


def reverse_map(depth, eye, scale, center, x, y):
    # Reproject rays onto the Cycles depth pass. Two iterations resolve
    # the setback from the plaster to the glass at viewing angles near normal.
    X = (x - 960.0) / scale
    Z = center + (540.0 - y) / scale
    u = X * DENS + SENSOR / 2 - 0.5
    v = (CENTER - Z) * DENS + HIGH / 2 - 0.5
    for _ in range(2):
        d = cv2.remap(depth, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        d = np.clip(d, -0.155, 0.525)
        k = d / (DEPTH + d)
        u = DENS * (X + k * (OFF - X + DEPTH * (X - eye[0]) / -eye[1])) + SENSOR / 2 - 0.5
        v = DENS * (CENTER - Z - k * (0.1 - Z + DEPTH * (Z - eye[2]) / -eye[1])) + HIGH / 2 - 0.5
    return u, v


def render(i, screen, orig, *, lettering=True):
    if i <= FIRST or i >= STOP:
        return screen._base(i, orig)
    factor, cy, p, base, center = lens(i)
    s = factor * base
    # Keep the original animated entrance and porch illumination outside
    # the high-resolution inset. Redraw type at delivery size after the lens.
    view = screen._base(i, clean(orig, i, screen.focus))
    a = 1 / factor
    T = np.float32([[a, 0, (1.0 - a) * 959.5], [0, a, cy - 0.5 - a * 539.5]])
    image = cv2.warpAffine(
        view,
        T,
        (1920, 1080),
        flags=cv2.WARP_INVERSE_MAP | cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    # Expose the moving foreground at three instants during a 130 degree
    # shutter. Inner screen image does not need the facade's motion blur.
    if 0.005 < p < 0.992:
        for delta, b in ((-0.156, 0.25), (0.156, 0.25)):
            rel, c, _, _, _ = lens(i + delta)
            da = 1 / rel
            near = np.float32([[da, 0, (1.0 - da) * 959.5], [0, da, c - 0.5 - da * 539.5]])
            moving = cv2.warpAffine(
                view,
                near,
                (1920, 1080),
                flags=cv2.WARP_INVERSE_MAP | cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE,
            )
            weight = b if delta > 0 else b / 0.75
            image = cv2.addWeighted(image, 1.0 - weight, moving, weight, 0.0)
    gain = ease(p, 0.014, 0.45)
    if gain > 0:
        _, eye = project(i)
        x0 = max(0, int(960 - s * 3.36))
        x1 = min(1920, 1920 - x0)
        y0 = max(0, int(540 + s * (center - 4.10)))
        y1 = min(1080, int(540 + s * (center - 0.357)))
        roi = np.s_[y0:y1, x0:x1]
        y, x = np.mgrid[y0:y1, x0:x1].astype('f') + 0.5
        neg, depth = load(screen.focus)
        u, v = reverse_map(depth, eye.astype('f'), s, center, x, y)
        detailed = cv2.remap(neg, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        # Shade once in final-image space. The quarter-resolution finish
        # kernel has a fixed frame size. Fill unused edges with nearby values.
        bg = cv2.copyMakeBorder(detailed, y0, 1080 - y1, x0, 1920 - x1, cv2.BORDER_REPLICATE)
        ref = finish(bg, i)[roi]
        xw = (x - 960.0) / s
        zw = center + (540.0 - y) / s
        boundary = (
            curve(3.36 - np.abs(xw), 0.005, 0.49)
            * curve(zw - 0.357, 0.004, 0.24)
            * curve(4.10 - zw, 0.008, 0.29)
        )
        # Old plate includes a dynamic pool of light around the entrance.
        # Retain the sign when distant. The areas which can be seen through
        # the window and in the upper plaster are the focus plane.
        boundary *= 1.0 - 0.88 * curve(zw, 3.20, 3.44)
        part = image[roi]
        active = gain * boundary
        # Render the screen and bezel using the shifted, longer lens.
        x0 = max(0, int(960 - 1.892 * s))
        x1 = min(1920, 1920 - x0)
        y0 = max(0, int(540 + (center - 2.362) * s))
        y1 = min(1080, int(540 + (center - 0.822) * s))
        box = np.s_[y0:y1, x0:x1]
        ray = Rays(i, area=box)
        yy, xx = np.ogrid[y0:y1, x0:x1]
        ray.dx = np.broadcast_to(((xx + 0.5 - 960.0) / s - eye[0]) / -eye[1], ray.dx.shape).astype(
            'f'
        )
        ray.dz = np.broadcast_to(
            (center - (yy + 0.5 - 540.0) / s - eye[2]) / -eye[1], ray.dx.shape
        ).astype('f')
        ray.unit = 1 / s
        tv = screen.show.image(i)
        on = float(curve(i, 1543, 1557))
        room = float(curve(i, 1540, 1555))
        led, mask = fixture(ray, tv, on, room)
        # A concealed strip light slots into the cut between the wood and the
        # dark aluminium. Amber along the sides keeps the cooler screen lit.
        xw, zw = ray.at(DISPLAY)
        distance = np.abs(xw) - 1.605
        accent = np.exp(-np.square(distance / 0.013))
        broad = np.exp(-np.abs(distance) / 0.108)
        raise_lights = (0.29 + 0.70 * curve(zw, 1.0, 2.16)) * room
        led += ((accent * 0.76 + broad * 0.36) * raise_lights)[..., None] * vector(
            100.0, 158.0, 219.0
        )
        window = ray.mask(True) * mask
        sub = np.s_[y0 - roi[0].start : y1 - roi[0].start, x0 - roi[1].start : x1 - roi[1].start]
        glass = ref[sub].astype('f') / 257.0
        shine = cv2.GaussianBlur(glass, (0, 0), 1.82)
        fine = glass - shine
        transmitted = (
            led * vector(0.852, 0.861, 0.829)
            + shine * 0.122
            + fine * 0.20
            + np.maximum(fine - 12.0, 0) * 0.20
            + vector(10.0, 8.0, 6.0)
        )
        transmitted = cv2.GaussianBlur(transmitted, (0, 0), 0.47)
        emission = np.maximum(transmitted - glass, 0.0) * window[..., None]
        bloom = 0.049 * cv2.GaussianBlur(emission, (0, 0), 2.0) + 0.054 * cv2.GaussianBlur(
            emission, (0, 0), 8.2
        )
        ref[sub] = np.uint16(
            np.clip((mix(glass, transmitted, window[..., None]) + bloom) * 257.0 + 0.5, 0, 65535)
        )
        part[:] = np.uint16(mix(part.astype('f'), ref.astype('f'), active[..., None]) + 0.5)
    return titles(image, i) if lettering else image


def titles(image, i):
    # Keep the invitation in the wall above the television. The lower
    # line appears near the bottom on its own, on the address downbeat.
    head = gate(i, 1590, 1658, 16, 15)
    addr = gate(i, 1640, 1734, 15, 16)
    if head > 0:
        pos = 170.0 + 34.0 * (1.0 - ease(i, 1585, 1615))
        ink(image, LINES['invite'], 960, pos, 'light', 83, head, align='center', shadow=0.65)
    if addr > 0:
        ink(
            image,
            LINES['address'],
            960,
            971,
            'regular',
            49,
            addr,
            track=0.01,
            align='center',
            shadow=0.83,
        )
    return image
