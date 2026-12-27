"""East side of the lobby. A framed, warm paper print lit by the porch."""
from functools import lru_cache

import cv2
import numpy as np

from .programme import curve, mix

GLASS = 2.781
FRAME = 3.817
WALL = 3.91


def under_arch(x, z):
    radius = (1.46 ** 2 + .71 ** 2) / (2 * .71)
    d = np.clip(x - 5.14, -1.46, 1.46)
    return 3. - radius + np.sqrt(radius * radius - d * d) - z


def aperture(rays):
    """Trace through the rebate and porch as the camera clears the eaves."""
    gap = 10.
    for depth in (2.751, 2.810):
        x, z = rays.at(depth)
        opening = np.minimum(.869 - np.abs(x - 5.56), np.abs(x - 5.56) - .040)
        opening = np.minimum(opening, np.minimum(z - .799, 2.110 - z))
        gap = np.minimum(gap, opening)
    # The left post occludes this window only on the ascent. Its plinth
    # has a slightly wider footprint than the rest of the column.
    x, z = rays.at(.11)
    gap = np.minimum(gap, x - np.where(z < 1.089, 3.668, 3.577))
    gap = np.minimum(gap, under_arch(*rays.at(.237)) - .018)
    gap = np.minimum(gap, 3.085 - rays.at(-.269)[1])
    # Keep an extra few centimetres clear of the clay tiles' irregular lip.
    return curve(gap, -.3 * rays.unit, 1.5 * rays.unit)


@lru_cache(1)
def print_art():
    """A quiet botanical print, painted from the shapes of two tapered sprigs."""
    paint = np.full((768, 512, 3), (183, 217, 236), dtype='u1')

    def line(tip, root, bow, count, field):
        a, b = np.array(root), np.array(tip)
        tan = b - a
        perp = np.array([-tan[1], tan[0]]) / np.linalg.norm(tan)

        def sample(t):
            return a + np.outer(t, tan) + np.outer(np.sin(np.pi * t), perp) * bow

        stem = sample(np.linspace(0, 1, 31))
        cv2.polylines(paint, [np.int32(stem)], False, field, 6, cv2.LINE_AA)
        for k in range(count):
            s = .18 + .79 * k / count
            base = sample(s)[0]
            side = 1 if not k % 2 else -1
            length = (1.24 - .5 * s)
            tangent = sample(s + .15)[0] - base
            direction = (side * perp * 125 + tangent) * length
            normal = np.array([-direction[1], direction[0]]) / np.linalg.norm(direction)
            t = np.linspace(0, 1, 42)
            mid = base + np.outer(t, direction) + np.outer(np.sin(t * np.pi), normal) * 14
            offset = np.outer(np.sin(t * np.pi) ** 1.2, normal) * 37 * length
            outline = np.int32(np.concatenate([mid + offset, (mid - offset)[::-1]]))
            shade = tuple(int(v * (.87 + .19 * (k % 3))) for v in field)
            cv2.fillPoly(paint, [outline], shade, cv2.LINE_AA)
            cv2.polylines(paint, [np.int32(mid[:29])], False, (142, 180, 183), 3, cv2.LINE_AA)

    line((88, 211), (221, 811), -93, 6, (106, 143, 134))
    line((337, 93), (136, 801), -85, 8, (52, 99, 55))
    paper = np.random.default_rng(347).standard_normal((768, 512), dtype='f')
    # Filter the veins before sampling the oblique image at a distance.
    stock = cv2.GaussianBlur(paint.astype('f') + paper[..., None] * 8., (0, 0), 3.55)
    return cv2.resize(stock, (128, 192), interpolation=cv2.INTER_AREA)


def paint_porch(index, rays, q, room, screen, wood, rectangle):
    original = q.astype('f') / 257.
    visible = float(curve(index, 1542, 1556) * (1 - curve(index, 1763, 1771)))
    if visible < .001:
        return q
    softness = 1.1 + 1.55 * float(curve(index, 1743, 1761))
    depth = rays.unit
    # No second video monitor here. The facing wall, fluted to match the
    # screen, is lit from above with warm light. A strip of green rolls
    # across the left return as the brightness in the main hall changes.
    x, z = rays.at(WALL)
    wall, _ = wood(rays, 0., .95, np.zeros(3, 'f'), WALL, 5.89)
    shade = (.36 + .92 * curve(z, .60, 2.01)) * np.exp(-.66 * (x - 6.06)**2)
    wall *= (1.12 + .45 * shade)[..., None]
    wall += (shade * 32)[..., None] * np.float32([.47, .8, 1.1])
    # Project the frame's cast shadow onto the rear surface.
    shade_x = x - 6.32
    shade_z = z - 1.45
    d = rectangle(shade_x, shade_z, .34, .457, .015)
    wall *= (.49 + .51 * curve(d, -.043, .05))[..., None]
    dx, dz = rays.at(FRAME)
    px = dx - 6.30
    py = 1.545 - dz
    dist = rectangle(px, py, .327, .46, .012)
    mount = 1 - curve(dist, -.63 * depth, .63 * depth)
    gold = np.float32([53., 85., 113.])
    edge = np.exp(-((dist + .009) / (.005 + depth))**2)
    frame = gold * (.48 + .68 * edge[..., None])
    frame *= (.55 + .65 * curve(dz, 1.1, 1.9))[..., None]
    matte = 1 - curve(dist, -.026 - depth, -.026 + depth)
    paper = np.float32([167., 192., 207.])
    frame = mix(frame, paper, matte[..., None])
    ink = rectangle(px, py, .24, .36, .002)
    mx, my = (px / .48 + .5) * 128 - .5, (py / .72 + .5) * 192 - .5
    drawing = cv2.remap(print_art(), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    frame = mix(frame, drawing, (1 - curve(ink, -depth, depth))[..., None])
    spot = np.exp(-((dx - 6.28) / .55)**2 - ((dz - 2.01) / .84)**2)
    frame *= (.49 + .45 * spot[..., None]) * np.float32([.76, .92, .99])
    inside = mix(wall, frame, mount[..., None])
    inside *= np.float32([.80, .84, .86])
    indirect = screen * np.float32([.07, .081, .076])
    inside += np.exp(-2.51 * (x - 4.98)**2)[..., None] * indirect
    # Soft reflections on the left pane are outside tree silhouettes and
    # the lit porch overhang. Suppress the former curtains and the pot.
    reflection = cv2.GaussianBlur(original, (0, 0), 5.)
    glint = .22 + .18 * np.exp(-2.9 * (x - 5.12)**2)
    inside += glint[..., None] * reflection
    inside = cv2.GaussianBlur(inside, (0, 0), .60 * softness)
    alpha = aperture(rays) * visible * room
    alpha = cv2.GaussianBlur(alpha, (0, 0), .55 * softness)
    return np.uint16(np.clip(mix(original, inside, alpha[..., None]) * 257. + .5, 0, 65535))
