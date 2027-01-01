"""Projection and moving holdouts. Times are master frames at 24 fps.

The incoming plate is 1920 x 1080, full-range BGR8. A matte value of one
preserves the original scene. Supply a separate petal matte for all shots.
"""
from functools import lru_cache
import cv2
import numpy as np
from scipy.interpolate import CubicSpline
from heart.measures import camera, geo, axes
from heart.harbor.nautical import lens

if __package__:
    from .hill import _EARLY, _WALK, _NEAR, _CREST, _TAIL, _LOOKOUTS
    from .paris import iron
else:
    from hill import _EARLY, _WALK, _NEAR, _CREST, _TAIL, _LOOKOUTS
    from paris import iron

W, H = 1920, 1080
_X = np.arange(W, dtype=np.float32)
_Y = np.arange(H, dtype=np.float32)[:, None]


def _smooth(x):
    u = np.clip(x, 0., 1.)
    return u*u*(3. - 2.*u)


def _project(view, pts):
    eye, r, f = view
    p = (pts - eye) @ r.T
    return p[..., :2] * [-f, f] / p[..., 2:] + [960., 540.]


def _camera(stage, i):
    c, r, f = camera(stage, i/24.)
    return c, r, 960. / np.tan(np.radians(f/2.))


def _pairs(keys, uv):
    return {k: (float(x), float(y)) for k, (x, y) in zip(keys, uv)}


def _paint(matte, p):
    if len(p) > 2:
        q = np.rint(np.clip(p, -16384., 16384.) * 16.).astype(np.int32)
        cv2.fillPoly(matte, [q], 255, cv2.LINE_AA, shift=4)


def _soft(matte, sigma):
    return cv2.GaussianBlur(matte, (0, 0), sigma).astype(np.float32) * (1./255.)


# Great Wall. The first part uses the retimed establishing camera.
_early = CubicSpline(_EARLY[:, 0], _EARLY[:, 1:])
_s = np.arange(368., 500.01, .5)
_walk = CubicSpline(_WALK[:, 0], _WALK[:, 1:])(_s)
_tail = CubicSpline(_TAIL[:, 0], _TAIL[:, 1:])(np.arange(510., 739., 1.))


def _parapet(b, h, line=_walk):
    return np.array([geo(x + b*ty, y - b*tx, z + h)[0]
                      for x, y, z, tx, ty in line])


# Outer, inner cap and foot, on the sunlit and the shaded side.
_PARAPETS = [_parapet(b, h) for b, h in
             ((-2.4, 1.49), (2.4, 1.78), (2.53, -4.1), (-2.58, -5.2))]
_DISTANT = [_parapet(b, h, _tail) for b, h in
          ((-2.39, -.04), (2.42, .24), (2.55, -4.95), (-2.62, -5.55))]
_CENTER = np.array([28.85544359, 225.97447795])
_T = np.array([.48076764, .87684804])
_R = _T[::-1] * [1., -1.]


def _stone(width, length, h):
    return geo(*(_CENTER + length*_T + width*_R), 148.875 + h)[0]


def _roof_curve(length):
    u = np.linspace(-3.35, 3.35, 29)
    k = 1. - abs(u) / 2.8
    h = 9.31 + 2.366 * np.sign(k) * abs(k)**1.32
    h[len(u)//2] += .37
    return np.array([_stone(x, length, z) for x, z in zip(u, h)])


_CORNERS = np.array([_stone(w, l, z) for w in (-5.02, 5.02)
                     for l in (-5.25, 5.25) for z in (-3.95, 8.39)])
_ROOF = [_roof_curve(l) for l in [-3.56, 3.56]]
_DOOR = _stone(0., -5.25, 1.58)
_PEAK = _stone(0., -3.56, 12.21)


# Smaller towers and the rising section between them on the skyline.
def _lookout(plan, z, length, width, height):
    x, y, tx, ty = plan
    return np.array([geo(x+t*tx+u*ty, y+t*ty-u*tx, z+h)[0]
                     for t in [-length/2, length/2] for u in [-width/2, width/2]
                     for h in [-4.1, height]])


_SUMMIT = [_lookout(p, *dims) for p, dims in zip(_LOOKOUTS, (
    (201.2, 9.6, 9.4, 7.30), (220., 9.2, 9., 6.95),
    (241.6, 11.5, 11., 9.), (260., 11., 10.5, 8.4)))]
_WALL_TARGETS = np.array([_DOOR, _PEAK, _NEAR[15], _CREST[9],
                          _PARAPETS[0][-41], _PARAPETS[1][-41]])


@lru_cache(maxsize=148)
def _great_wall(i):
    if i < 666:
        y, z, h, p, r = _early(i)
        return np.array([0., y, z]), axes(h, p, r), 960./np.tan(np.radians(35.))
    return _camera('wall', i)


def _front(view, p):
    return _project(view, p[(view[0]-p) @ view[1][2] > 1.])


def _wall(i):
    view = _great_wall(i)
    image = np.zeros((H, W), np.uint8)
    chain = [_front(view, p) for p in _DISTANT]
    for a, b in zip(chain, chain[1:] + chain[:1]):
        _paint(image, np.vstack((a, b[::-1])))
    for tower in [_CORNERS, *_SUMMIT]:
        hull = cv2.convexHull(_project(view, tower).astype('f'))
        _paint(image, hull.reshape(-1, 2))
    roof0, roof1 = [_project(view, p) for p in _ROOF]
    _paint(image, np.vstack((roof0, roof1[::-1])))
    for edge, y in zip((roof0, roof1), (-3.56, 3.56)):
        deck = [_stone(x, y, h) for x, h in
                [(2.8, 9.22), (2.8, 7.), (-2.8, 7.), (-2.8, 9.22)]]
        _paint(image, np.vstack((edge, _project(view, np.asarray(deck)))))
    # Project four strips so that the nearer piece can cover the side wall.
    chain = [_front(view, p) for p in _PARAPETS]
    for a, b in zip(chain, chain[1:] + chain[:1]):
        _paint(image, np.vstack((a, b[::-1])))
    return image


def masonry(i, bgr):
    """Just the stone tower and wall. Use for lettering in front of foliage."""
    return _soft(_wall(i), .77 + .63 * float(_smooth((i-695.)/38.)))


def _slope(i, bgr, backdrop):
    view = _great_wall(i)
    if backdrop:
        path = np.vstack((_project(view, _CREST), _project(view, _NEAR[24:])))
    else:
        path = _front(view, _NEAR)
    # Extend the visible curve past the crop when moving in on its right.
    if path[0, 0] > -30:
        y0 = path[0, 1] + .66*(path[0, 0]+32.)
        path = np.vstack(([-32., y0], path))
    path = np.vstack((path, [W+64., path[-1, 1]], [W+64., H+112.],
                      [-64., max(H+112., path[0, 1])]))
    a = np.zeros((H, W), np.uint8)
    _paint(a, path)
    # Bring the line back into the photographed leaves. A faint gradient
    # near the foot avoids a cut-paper edge on the closer hillside.
    radius = 12 if backdrop else 16
    wide = cv2.blur(a, (2*radius+1,)*2)
    y, x = np.where((wide > 0) & (wide < 255))
    out = a.astype(np.float32) * (1./255.)
    if len(x):
        gray = cv2.extractChannel(bgr, 1)
        detail = gray[y, x].astype(np.float32) - cv2.blur(gray, (21, 21))[y, x]
        prior = wide[y, x].astype(np.float32) * (1./255.)
        # Canopy above is darker than snow or sunlit blue sky.
        shift = .014 * np.clip(detail, -28., 28.)
        out[y, x] = _smooth((prior - .5 - shift)*1.45 + .5)
    return out


def ridge(i, bgr):
    """Frame the full distant tree line against the clouds."""
    return np.maximum(_slope(i, bgr, True), masonry(i, bgr))


# Giza, in surveyed stage coordinates. Keep the small queens' pyramids too.
_PYR = ((332, 340, 230.3, 146.6, 138.6, 60.5),
        (-2, -8, 215.3, 140.2, 137.6, 70.5),
        (-243, -398, 104., 65.5, 61., 72.5),
        (-232, -497, 44., 29.536, 28.4, 71.3),
        (-284, -498, 36.8, 23., 23., 71.3),
        (-335, -498, 36.8, 21.5, 21.5, 71.3))


def _pyr_xyz(e, n, b, h0, h, z):
    a = np.radians(318.)
    basis = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    base = [e-166, n+995] @ basis + [0., 4219.]
    shape = [[-1, -1], [1, -1], [1, 1], [-1, 1]] @ basis
    q = np.vstack((base + shape*(b/2), base + shape*(b/2*(1-h/h0)), base))
    return np.array([geo(x, y, z+h*int(k > 3))[0] for k, (x, y) in enumerate(q)])


_PYRAMIDS = np.array([_pyr_xyz(*p) for p in _PYR])


@lru_cache(maxsize=164)
def _giza(i):
    view = _camera('giza', i)
    return _project(view, _PYRAMIDS), (view[0] - _PYRAMIDS) @ view[1][2]


def _blocks(i):
    uv, depth = _giza(i)
    image = np.zeros((H, W), np.uint8)
    for p, d in zip(uv, depth):
        if np.min(d) <= 2.:
            continue
        hull = cv2.convexHull(p[:8].astype('f')).reshape(-1, 2)
        _paint(image, hull)
    return image


def monuments(i, bgr):
    """Solid pyramids only, including the lower courses, without the plateau."""
    return _soft(_blocks(i), 1.1)


def _desert(i, bgr):
    if i < 797:
        return np.ones((H, W), np.float32)
    # Fit the rough stone silhouette from per-pixel sky separation. At the
    # horizon this sky goes warm. The blue channel stays nearly constant.
    image = bgr[:865]
    blue = cv2.extractChannel(image, 0)
    red = cv2.extractChannel(image, 2)
    shade = _smooth((181. - blue.astype(np.float32)) / 20.)
    warm = _smooth((cv2.subtract(red, blue).astype(np.float32)-21.) / 20.)
    np.maximum(shade, warm, out=shade)
    # A blue zenith requires a second color guard.
    shade *= _smooth((red.astype(np.float32) - blue + 35.) / 32.)
    blocks = cv2.erode(_blocks(i)[:len(blue)], np.ones((9, 9), np.uint8))
    np.maximum(shade, blocks.astype(np.float32)/255., out=shade)
    np.maximum.accumulate(shade, axis=0, out=shade)
    out = np.ones((H, W), np.float32)
    out[:len(blue)] = cv2.GaussianBlur(shade, (5, 5), .79)
    return out


@lru_cache(maxsize=128)
def _ocean(i):
    t = i/24.
    _, _, _, yaw, tilt, roll, field = lens(t)
    r = axes(yaw, tilt, roll)
    f = 960. / np.tan(np.radians(field/2.))
    # The last distant row of ocean lies just below the optical horizon.
    h = 540. - f * r[2, 2] / r[1, 2] + 6.2
    a = np.radians(-48.4 - 2.8 * _smooth((t-50.45)/10.35))
    e = np.radians(3.46 - 5.82 * _smooth((t-51.5)/9.74))
    p = np.array([np.sin(a)*np.cos(e), np.cos(a)*np.cos(e), np.sin(e)])
    sun = _project((np.zeros(3), r, f), p)
    return float(h), float(r[0, 2]/r[1, 2]), tuple(map(float, sun))


def waterline(i, x):
    """Sea surface in pixels for one x value or an array."""
    h, bank, _ = _ocean(i)
    return h + (x - 960.) * bank


def anchors(i):
    """Pixel positions. Offscreen values are intentional."""
    if 600 <= i < 744:
        return _pairs(('tower_door', 'tower_peak', 'slope', 'ridge', 'wall_left',
                       'wall_right'), _project(_great_wall(i), _WALL_TARGETS))
    if 770 <= i < 926:
        p = _giza(i)[0]
        base = p[1, :4]
        # The nearest corner swaps as the camera passes the centerline.
        # Preserve lateral continuity by tracking the cap's middle x.
        contact = (p[1, -1, 0], base[:, 1].max())
        left = p[2, -1] if i <= 889 else _giza(889)[0][2, -1]
        return _pairs(('left_pyramid', 'pyramid', 'right_pyramid', 'contact'),
                      [left, p[1, -1], p[0, -1], contact])
    if 964 <= i < 1098:
        return iron.anchors(i)
    if 1190 <= i < 1312:
        h, bank, sun = _ocean(i)
        return dict(horizon=(960., h), bank=(1920., h+960.*bank), sun=sun)
    return {}


def foreground(i, bgr):
    """Occlude lettering by the nearby slope, desert, iron or water."""
    if bgr.shape != (H, W, 3) or bgr.dtype != np.uint8:
        raise ValueError('Expected a 1920 by 1080 uint8 BGR image')
    if 600 <= i < 744:
        return np.maximum(_slope(i, bgr, False), masonry(i, bgr))
    if 770 <= i < 926:
        return _desert(i, bgr)
    if 964 <= i < 1098:
        return iron.foreground(i, bgr)
    if 1190 <= i < 1312:
        return _smooth((_Y - waterline(i, _X))/4.8 + .5)
    return np.zeros((H, W), np.float32)
