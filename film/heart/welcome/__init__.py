"""Physical screen, wall, glazing and light for the invitation.

Pass the original 24 Hz Daylight frame index and the graded 16-bit BGR
picture to apply(). It returns a new array whenever the interior is visible.
"""
from functools import lru_cache
from pathlib import Path
import os
import numpy as np
import cv2

from recut.timing import source
from vegas.path import EX, EY, basis, cam
from .porch import WALL as PORCH_WALL, paint_porch
from .programme import Programme, H, W, CW, CH, HEIGHT, curve, mix

FIRST, STOP = 1525, 1779
GLASS = .145
DISPLAY, WALL = 1.615, 1.782


def project(i):
    """Local metres relative to the tower face. Match the original lens shift."""
    c = cam(source(i) / 24.)
    r, u, f = basis(c)
    lens = 960 / np.tan(np.deg2rad(c['hfov'] / 2))
    p = np.array([r * lens + f * (960 - 1920 * c.get('sx', 0.)),
                  -u * lens + f * (540 + 1080 * c['s']), f])
    eye = c['pos'] - np.array([EX, EY, 0.])
    return np.column_stack((p, -p @ eye)), eye


def points(mat, x, y, z):
    corners = np.stack(np.broadcast_arrays(x, y, z, 1.), axis=-1) @ mat.T
    return corners[..., :2] / corners[..., 2, None]


def rectangle(x, y, half_w, half_h, radius):
    """Metric signed distance from the rounded edge of a machined panel."""
    dx = np.abs(x) - (half_w - radius)
    dy = np.abs(y) - (half_h - radius)
    return (np.hypot(np.maximum(0, dx), np.maximum(0, dy))
            + np.minimum(0, np.maximum(dx, dy)) - radius)


def glass(x, z, central_pane=False):
    """Use one uninterrupted centre pane when there is a film to see."""
    gaps = 1.753 - np.abs(x)
    if not central_pane:
        gaps = np.minimum(gaps, np.abs(x) - .041)
    gaps = np.minimum(gaps, np.abs(np.abs(x) - .9125) - .041)
    return np.minimum(gaps, np.minimum(z - .985, 2.252 - z))


class Rays:
    def __init__(self, index, porch=False, area=None):
        mat, eye = project(index)
        if porch:
            corners = points(mat, [4.62, 6.50, 6.50, 4.62],
                             2.781, [2.18, 2.18, .73, .73])
            width, target, pane = 1.88, PORCH_WALL, 2.781
        else:
            corners = points(mat, [-1.825, 1.825, 1.825, -1.825],
                             GLASS, [2.324, 2.324, .914, .914])
            width, target, pane = 3.65, DISPLAY, GLASS
        x0, y0 = np.floor(corners.min(0)).astype(int) - 5
        x1, y1 = np.ceil(corners.max(0)).astype(int) + 6
        if area is not None:
            ys, xs = area
            y0, y1, x0, x1 = ys.start, ys.stop, xs.start, xs.stop
        self.area = np.s_[y0:y1, x0:x1]
        yy, xx = np.ogrid[y0:y1, x0:x1]
        xx, yy = xx.astype('f') + .5, yy.astype('f') + .5
        inv = np.linalg.inv(mat[:, :3]).astype('f')
        rays = [a * xx + b * yy + c for a, b, c in inv]
        self.dx, self.dz = rays[0] / rays[1], rays[2] / rays[1]
        self.eye = eye.astype('f')
        # Plane to plane derivative in metres per pixel. Only varies appreciably
        # once the camera is above the viewer's eye and moving over the roof.
        self.unit = float((eye[1] - target) / min(eye[1] - pane, -1)
                          * width / np.linalg.norm(corners[1] - corners[0]))

    def at(self, depth):
        x, y, z = self.eye
        return x + (depth - y) * self.dx, z + (depth - y) * self.dz

    def mask(self, central_pane=False):
        # The glazing bead sits behind the front edge of each upright.
        # Use both intersections so the top rail occludes more on the lift.
        gap = glass(*self.at(.115), central_pane)
        gap = np.minimum(gap, glass(*self.at(.167), central_pane))
        x, z = self.at(.057)
        gap = np.minimum(gap, np.minimum(z - .914, 2.324 - z))
        alpha = curve(gap, -.67 * self.unit, .9 * self.unit)
        return cv2.GaussianBlur(alpha, (3, 3), .51)


def vector(*bgr):
    return np.asarray(bgr, dtype='f')


def light(a, bgr):
    return a[..., None] * vector(*bgr)


@lru_cache(1)
def grain():
    # Saw cuts, annual grain and micro pores stay fixed in the wood as the
    # camera moves. They do not flicker or change seed from picture to picture.
    rng = np.random.default_rng(8003)
    val = np.zeros((612, 1224), 'f')
    for w, h, amp in [(30, 4, 7.), (130, 6, 3.), (537, 11, 4.), (1133, 48, 3.)]:
        base = rng.standard_normal((h, w), dtype='f')
        val += amp * cv2.resize(base, (val.shape[1], val.shape[0]),
                               interpolation=cv2.INTER_CUBIC)
    return val, rng.standard_normal(128, dtype='f')


def wood(rays, turn, room, emission, depth=WALL, center=0.):
    """Warm fluted millwork and a shadow gap behind the display.

    All dimensions are in metres. Side grazing lamps and the LED light on
    the wall continue underneath the panel when the camera rises away.
    """
    x, z = rays.at(depth)
    x = x - center
    y = z - HEIGHT
    d = rectangle(x, y, CW / 2, CH / 2, .046)
    color, cuts = grain()
    marks = cv2.remap(color, 270 * x + 615, 215 * z, cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_REFLECT)
    strips = x / .052
    blade = np.floor(strips).astype('i4')
    frac = strips - np.floor(strips)
    marks += cuts[blade % 128] * 5.5
    # Rounded wood faces with a narrow dark gap between them.
    face = (1 - .72 * curve(frac, .776, .84)
            + .135 * np.exp(-((frac - .721) / .077)**2)
            - .22 * np.exp(-((frac - .036) / .071)**2))
    heel = 1 - curve(d, -.069, .089) if depth == WALL else 0.
    edge = np.exp(-((np.abs(x) - 1.67) / .139)**2)
    graze = .33 + .69 * curve(z, .82, 2.55)
    wash = (.56 + .45 * edge) * graze
    caustic = np.exp(-np.maximum(0, d) * 7.) * (.69 + .31 * wash)
    albedo = vector(54, 89, 119) + light(marks, (.64, .94, 1.))
    warm = wash * (.18 + .82 * room)
    base = albedo * (warm * face * (1 - .71 * heel))[..., None]
    k = 1. - .44 * (1 - face)
    base += light(edge * warm * k, (8, 15, 25))
    base += (caustic * k * turn)[..., None] * emission
    # A sliver of the room remains visible beyond either end of the millwork.
    return base, 1 - curve(np.abs(x), 1.77, 1.814)


def remap(frame, x, y, depth, unit):
    # Trace the panel through the glazing at the camera's current tilt.
    u = (.5 + x / CW) * W - .5
    v = (.5 - y / CH) * H - .5
    sig = .33 * unit * W / CW
    frame = cv2.GaussianBlur(frame, (0, 0), sig)
    ray = cv2.remap(frame, u, v, cv2.INTER_CUBIC,
                    borderMode=cv2.BORDER_REPLICATE)
    # The LCD's cover glass loses a little light as the viewing angle rises.
    return ray * (1 - .14 * curve(np.abs(depth), .2, .78))[..., None]


def fixture(rays, panel, turn, room):
    x, z = rays.at(DISPLAY)
    y = z - HEIGHT
    d = rectangle(x, y, CW / 2, CH / 2, .017)
    edge = d - .031
    unit = .74 * rays.unit
    # Each side is a separate surface, so the visible edge thickens toward
    # the top when the moving eye rises past the sign.
    rx, rz = rays.at(DISPLAY + .066)
    back = rectangle(rx, rz - HEIGHT, CW / 2 + .03, CH / 2 + .03, .043)
    case = 1 - curve(np.minimum(edge, back), -unit, unit)
    rim = 1 - curve(edge, -unit, unit)
    screen = 1 - curve(d, -unit, unit)
    # Thin bevel catches a line of the warm overhead light and the lower edge
    # picks up the polished floor near the face, below the sill.
    bevel = np.exp(-((edge + .007) / (.004 + unit))**2)
    lit = bevel * (.42 + .58 * curve(y, -.76, .31)) * room
    frame = vector(12., 14., 17.) + light(lit, (39., 43., 47.))
    frame += light((1 - rim) * room, (18., 21., 25.))
    q = remap(panel, x, y, rays.dz, rays.unit)
    mean = panel[::8, ::8].mean((0, 1))
    spill = mean * vector(.35, .36, .24)
    surface = mix(vector(14., 15., 16.), q, turn)
    surface = mix(frame, surface, screen[..., None])
    base, blend = wood(rays, turn, room, spill)
    return mix(base, surface, case[..., None]), blend


class Screen:
    """One instance per rendering worker, independent of the order of frames."""
    background = False

    def __init__(self, path=None, *, movie=None, start=None, focus=None, background=False):
        self.background = background
        clip = os.environ.get('ONE_PETAL_SCREEN') if movie is None else movie
        if start is None:
            start = os.environ.get('ONE_PETAL_SCREEN_START')
        self.has_movie = clip is not None
        folder = os.environ.get('ONE_PETAL_CLOSE') if focus is None else focus
        self.focus = None if folder is None or background else Path(folder)
        if self.focus is not None:
            if not self.has_movie:
                raise ValueError('The close-up requires a screen movie.')
            if not self.focus.is_dir():
                raise ValueError('Set the entrance layers directory.')
        if self.background and not self.has_movie:
            raise ValueError('A local video file is required for the background TV.')
        if self.has_movie:
            from .playback import Movie, Background
            reader = Background if self.background else Movie
            self.show = reader(clip, 0. if start is None else start)
        elif start is not None:
            raise ValueError('A start time requires a screen movie.')
        else:
            self.show = Programme(path)

    def close(self):
        self.show.close()

    def read(self, index, reader):
        """Access neighbouring frames only for the two porch light switches."""
        if self.focus is not None or self.background:
            from .exposure import exposure
            return self.apply(index, exposure(index, reader))
        return self.apply(index, reader(index))

    def apply(self, index, q):
        if index < (1504 if self.background else FIRST) or index >= STOP:
            return q
        if q.shape != (1080, 1920, 3) or q.dtype != np.uint16:
            raise ValueError('The foyer needs the full 16-bit BGR picture.')
        if self.focus is not None:
            from .close import render
            return render(index, self, q)
        return self._base(index, q)

    def _base(self, index, q):
        rays = Rays(index)
        orig = q[rays.area].astype('f') / 257
        room = float(curve(index, 1540, 1555))
        if self.background:
            turn = float(curve(index, 1506, self.show.first))
            visible = curve(index, 1504, self.show.first)
        else:
            turn = float(curve(index, 1543, 1557))
            visible = curve(index, FIRST, 1543)
        visibility = float(visible * (1 - curve(index, 1763, STOP)))
        screen = self.show.image(index)
        indoor, coverage = fixture(rays, screen, turn, room)
        alpha = coverage * rays.mask(self.has_movie)
        if 1744 <= index <= 1771:
            # During the lift the building retreats behind the roof in just
            # over a second. Sample rays at three instants in the exposure
            # before filtering the lens. Use premultiplication at boundaries.
            colour = indoor * alpha[..., None]
            for dt in (-.142, .142):
                between = Rays(index + dt, area=rays.area)
                image, vignette = fixture(between, screen, turn, room)
                a = vignette * between.mask(self.has_movie)
                colour += image * a[..., None]
                alpha += a
            indoor = colour / np.maximum(.00001, alpha[..., None])
            alpha /= 3
        alpha *= visibility
        # Keep dark glass, actual exterior reflection and moving porch lights
        # above the interior. Strong reflections survive at glancing angles.
        glazing = orig
        if self.has_movie:
            # Continue the measured reflection over the old centre post.
            # Keep the original surround, other posts and exterior pixels.
            x, _ = rays.at(GLASS)
            post = np.abs(x) < .083
            side = max(2, int(round(.13 / rays.unit)))
            glazing = orig.copy()
            rows, cols = np.nonzero(post)
            blend = (.5 + .5 * x[post] / .083)[:, None]
            glazing[post] = mix(orig[rows, cols - side], orig[rows, cols + side], blend)
        bright = cv2.GaussianBlur(glazing, (0, 0), 2.7)
        fine = glazing - bright
        specular = np.maximum(fine - 10., 0)
        # The facade glass was tinted in the original render.
        trans = vector(.84, .84, .81)
        # The shifting high-contrast palm reflection is visible briefly at
        # grazing incidence. Exclude the old furniture as the camera lifts.
        palms = curve(index, 1743, 1748) * (1 - curve(index, 1749, 1753))
        broad = .14 + .24 * (1 - room) + .23 * float(palms)
        interior = indoor * trans
        reflection = bright * broad + fine * .24 + specular * .31
        interior += vector(13., 10.5, 8.) + reflection
        # Lens diffusion and shutter sampling. Scale with both angular size
        # and the original loss of focus when the petal lifts from the curb.
        k = .56 + .84 * float(curve(index, 1744, 1759))
        interior = cv2.GaussianBlur(interior, (0, 0), k)
        # Light reaches the anodized frame through the lens in two broad lobes.
        # Neither light band can cover a bar or tint the lettering on the wall.
        extra = np.maximum(interior - orig, 0.) * alpha[..., None]
        glow = .056 * cv2.GaussianBlur(extra, (0, 0), 2.3)
        glow += .067 * cv2.GaussianBlur(extra, (0, 0), 7.2)
        comp = mix(orig, interior, alpha[..., None]) + glow
        out = q.copy()
        out[rays.area] = np.uint16(np.clip(comp * 257 + .5, 0, 65535))
        if 1542 < index < 1771:
            porch = Rays(index, porch=True)
            green = screen[::12, ::12].mean((0, 1))
            out[porch.area] = paint_porch(index, porch, q[porch.area], room, green, wood)
        return out
