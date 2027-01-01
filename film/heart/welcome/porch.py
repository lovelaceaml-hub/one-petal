"""Warm, unobstructed fluted wall behind the east porch glass."""
import cv2
import numpy as np

from .programme import curve, mix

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


def paint_porch(index, rays, q, room, screen, wood):
    original = q.astype('f') / 257.
    visible = float(curve(index, 1542, 1556) * (1 - curve(index, 1763, 1771)))
    if visible < .001:
        return q
    softness = 1.1 + 1.55 * float(curve(index, 1743, 1761))
    # No second video monitor here. The facing wall, fluted to match the
    # screen, is lit from above with warm light. A strip of green rolls
    # across the left return as the brightness in the main hall changes.
    x, z = rays.at(WALL)
    wall, _ = wood(rays, 0., .95, np.zeros(3, 'f'), WALL, 5.89)
    shade = (.36 + .92 * curve(z, .60, 2.01)) * np.exp(-.66 * (x - 6.06)**2)
    wall *= (1.12 + .45 * shade)[..., None]
    wall += (shade * 32)[..., None] * np.float32([.47, .8, 1.1])
    # The same uninterrupted surface is visible through both panes.
    inside = wall * np.float32([.80, .84, .86])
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
