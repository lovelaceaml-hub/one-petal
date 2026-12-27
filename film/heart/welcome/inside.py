"""A second, on-axis camera in the actual evening set."""

import cv2
import numpy as np
from heart.welcome import (
    CW,
    DISPLAY,
    HEIGHT,
    WALL,
    W,
    curve,
    fixture,
    light,
    mix,
    vector,
)
from heart.welcome.playback import IMAGE, WIDTH, surround
from heart.welcome.programme import mark

# Use a 1008px aperture and position the camera with
# the glass centre line through the island, allowing the rest of the panel
# to sit three of its own texels to camera left.
SW, SH = 1920, 1080
PIX = 1008
PX = (SW - PIX) // 2
PY = (SH - PIX * 9 / 16) / 2


class Inside:
    """All sample origins, incidence and lens diameters are in metres."""

    def __init__(self, size=PIX, sensor=2.225, off_x=3 * CW / W, off_z=HEIGHT, cx=960.0, cy=540.0):
        self.unit = float(CW * WIDTH / W / size)
        self.l = float(sensor)
        self.cx = 3 * CW / W
        self.eye = np.float32([off_x, DISPLAY - sensor, off_z])
        y, x = np.mgrid[0:SH, 0:SW].astype('f') + 0.5
        self.dx = (((x - cx) * self.unit + self.cx - off_x) / sensor).astype('f')
        self.dz = (((cy - y) * self.unit + HEIGHT - off_z) / sensor).astype('f')

    def at(self, d):
        return (
            self.eye[0] + (self.l + d - DISPLAY) * self.dx,
            self.eye[2] + (self.l + d - DISPLAY) * self.dz,
        )

    def aperture(self):
        from heart.welcome import glass

        d = np.minimum(glass(*self.at(0.115), True), glass(*self.at(0.167), True))
        u = self.unit * (self.l + 0.145 - DISPLAY) / self.l
        return cv2.GaussianBlur(curve(d, -0.72 * u, 0.84 * u), (3, 3), 0.55)


def panel_ready():
    blank, glow = surround()
    panel = blank + vector(99.0, 133.0, 110.0) * glow
    panel[IMAGE] = vector(7.0, 10.0, 6.0)
    return panel


def room(r=None, panel=None):
    if r is None:
        r = Inside()
    if panel is None:
        panel = panel_ready()
    x, z = r.at(WALL)
    v = z - HEIGHT
    u = x
    led = fixture(r, panel, 1.0, 1.22)[0]
    # Grazing light at the top, two overlapping wall washers.
    g = v - 0.95
    pool = np.exp(-g * g / 0.114)
    wash = np.exp(-((abs(u) - 1.29) ** 2) / np.maximum(0.005, 0.074 + (0.99 - v) * 0.112))
    key = pool * (0.15 + wash * 0.85)
    led += key[..., None] * (vector(6.0, 12.0, 16.0) + 0.63 * led)
    # Shadowline at the base and a reflected green glow along a limestone plinth.
    x, z = r.at(DISPLAY - 0.08)
    v = z - HEIGHT
    travertine = np.float32([52.0, 62.0, 70.0]) + light(
        np.exp(-(((v + 0.856) / 0.014) ** 2)), (58.0, 69.0, 77.0)
    )
    trim = curve(v, -0.935, -0.884) * np.exp(-(((v + 0.867) / 0.110) ** 2))
    travertine += light(trim, (17.0, 19.0, 24.0))
    travertine += light(
        np.exp(-(((v + 0.857) / 0.03) ** 2)) * np.exp(-(x * x) / 2.0), (19.0, 36.0, 4.0)
    )
    led = mix(led, travertine, curve(-v, 0.858, 0.861)[..., None])
    # Dark brushed brass framing inside the warm slats, with a thin illuminated reveal.
    x, z = r.at(WALL - 0.105)
    left = np.abs(x)
    side = curve(left, 1.586, 1.593)
    edge = np.exp(-(((left - 1.596) / 0.004) ** 2))
    lip = np.exp(-(((left - 1.611) / 0.012) ** 2))
    led = mix(
        led,
        vector(17.0, 25.0, 30.0) + light(edge, (41.0, 56.0, 80.0)) + light(lip, (5.0, 7.0, 10.0)),
        side[..., None],
    )
    # Wing lights reflect in the clear outside sheet, never over the actual player.
    x, z = r.at(DISPLAY)
    x -= r.cx
    y = z - HEIGHT
    led += light(
        np.exp(-(((abs(x) - 1.557) / 0.037) ** 2)) * (0.13 + 0.87 * curve(y, -0.89, 1)),
        (75.0, 130.0, 179.0),
    )
    led += light(
        np.exp(-(((abs(x) - 1.567) / 0.008) ** 2)) * (0.44 + 0.55 * curve(y, -0.9, 1)),
        (173.0, 197.0, 204.0),
    )
    led += light(np.exp(-(((abs(x) - 1.31) / 0.42) ** 2) - 0.7 * y * y), (5.0, 6.0, 7.0))
    # Conical logo on the wood above the screen uses the shape from the entrance.
    p = r.at(WALL - 0.026)
    logo = mark().astype('f') / 255.0
    lx = (p[0] - r.cx) * 672 / 0.232 + 336
    ly = (0.86 - (p[1] - HEIGHT)) * 672 / 0.232 + 276
    raised = cv2.remap(logo, lx, ly, cv2.INTER_LINEAR)
    image_blur = cv2.GaussianBlur(raised, (0, 0), 8.5)
    led *= 1 - 0.49 * np.roll(image_blur, 6, 0)[..., None]
    led += light(image_blur, (11.0, 19.0, 28.0))
    warm = vector(171.0, 219.0, 243.0) + light(curve(y, 0.691, 0.864), (45.0, 27.0, 13.0))
    led = mix(led, warm, raised[..., None])
    # Light from the opal strips just enters the lens.
    veil = cv2.GaussianBlur(np.maximum(led - 123.0, 0.0), (0, 0), 10.0)
    led += veil * 0.27
    led *= np.clip(1.0 - 0.083 * ((x / 1.71) ** 2 + (y / 0.953) ** 2), 0.67, 1.0)[..., None]
    led += np.random.default_rng(40).standard_normal((SH, SW, 1), dtype='f') * 0.57
    return np.uint8(np.clip(led + 0.5, 0.0, 255.0))
