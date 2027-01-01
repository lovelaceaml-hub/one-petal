"""Camera and flower paths in millimetres. The ledge is in the XY plane.

The optical centre follows the flower in free flight. The last part of the
camera move eases out independently as the flower meets the stone.
"""
from functools import lru_cache
from pathlib import Path
import math
import os
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import ConvexHull

from recut import timing
import spec

FPS = 24
FIRST = 147 * FPS
END = 162 * FPS
HIT = 155.44
ROOT = Path(os.environ.get('ONE_PETAL_WORK', '.')) / 'fall'
TAN = np.tan(np.radians(15.))
SCALE = 9./16.


def seed():
    m = np.load(ROOT / 'pose.npz')
    return m['M'], m['L'], m['C']


def rot(az, elev, spin):
    a, b, c = np.radians([az, 90-elev, spin])
    sa, ca = np.sin(a), np.cos(a)
    sb, cb = np.sin(b), np.cos(b)
    sc, cc = np.sin(c), np.cos(c)
    return np.array([[ca*cc - sa*cb*sc, -ca*sc - sa*cb*cc, sa*sb],
                     [sa*cc + ca*cb*sc, -sa*sc + ca*cb*cc, -ca*sb],
                     [sb*sc, sb*cc, cb]])


@lru_cache(1)
def support():
    """Use three real supports. The hairs flex and don't carry the load."""
    m = np.load(ROOT / 'model.npz')
    v, k = m['xyz'], m['mat']
    v = v[k != 17].astype(float)  # the downy filaments on the calyx
    hull = ConvexHull(v)
    n, d = -hull.equations[:, :3], -hull.equations[:, 3]
    # The centre of gravity lies above the foot triangle of the chosen face.
    mass = np.array([0., 0., 1.])
    p = mass - n*(d+n@mass)[:, None]
    footprint = v[hull.simplices]
    w = np.linalg.solve(footprint.transpose(0, 2, 1), p[..., None])[..., 0]
    eligible = (w.min(axis=1) > .08) & (n[:, 2] > .5)
    target = np.array([-.38, -.56, .73])
    q = np.linalg.norm(n-target, axis=1)
    q[~eligible] = 9.
    j = int(q.argmin())
    assert q[j] < .08
    spin = np.degrees(np.arctan2(*n[j, :2])) % 360.
    elev = np.degrees(np.arcsin(n[j, 2]))
    return elev, spin, d[j], v[hull.vertices], footprint[j], w[j]


def smooth(t, a, b):
    u = min(1., max(0., (t-a)/(b-a)))
    return u*u*(3.-2.*u)


# Match the original logarithmic lens track during the overlap.
OLD_WIDTH = PchipInterpolator(
    [70., 71.2, 71.9, 72.6, 73.3, 74.2, 75.5, 77., 80.],
    np.log10([8.5, 9.8, 16.5, 31., 47., 58., 64.5, 67.2, 69.2]))


@lru_cache(1)
def basis():
    matrix, light, cup = seed()
    first = np.degrees([np.arctan2(matrix[0, 2], -matrix[1, 2]),
                        np.arcsin(matrix[2, 2]),
                        np.arctan2(*matrix[2, :2])])
    assert np.allclose(rot(*first), matrix)
    el, sp, _, _, _, _ = support()
    knots = [
        (147.40, *first),
        (148.21, -14., 21., 55.),
        (149.10, 9., 34., 82.),
        (150.03, 24., 41., 104.),
        (150.93, 12., 53., 130.),
        (151.72, -13., 29., 137.),
        (152.54, -27., 20., 151.),
        (153.50, -33., 31., 171.),
        (154.38, -18., 50., 199.),
        (155.06, -15., 54., 211.),
        (HIT, -19., el+3.2, sp-2.3)]
    a = np.array(knots)
    angles = CubicSpline(a[:, 0], a[:, 1:], axis=0,
                         bc_type=((1, np.zeros(3)), (1, np.array([-7., -12., 6.]))))
    return angles, light, cup


def curve(*q, vel=(0., 0.)):
    data = np.array(q).reshape(-1, 2)
    return CubicSpline(*data.T, bc_type=((1, vel[0]), (1, vel[1])))


PITCH = 9.72
WIDTH = curve(147.3, 49.35, 148.2, 64., 149.4, 97., 150.9, 111.,
              152.3, 124., 153.9, 118., 155.6, 111., 157.5, 109.,
              160.0, 101., 162.35, 94., vel=(4.1, -1.2))
X = curve(147.3, .612, 148.2, .606, 149.65, .420, 150.35, .365,
          151.08, .412, 152.46, .604, 153.3, .629, 153.96, .607,
          154.66, .640, 155.51, .713, 156.28, .718, 158.4, .721,
          162.4, .717, vel=(.025, -.001))
Y = curve(147.3, .5, 148.2, .470, 149.8, .360, 150.8, .415,
          151.9, .473, 152.9, .454, 153.94, .506, 154.72, .561,
          155.25, .666, HIT, .729, vel=(0., .362))
REST_Y = curve(HIT, .729, 155.81, .715, 156.6, .706, 158.4, .702,
               162.35, .706, vel=(-.012, .0015))


def profile(t):
    a, light, cup = basis()
    age = max(0., t-HIT)
    opening = smooth(t, 147.40, 148.09)
    breeze = smooth(t, 147.4, 148.8)*(1.-smooth(t, 154.7, HIT))
    angles = a(min(HIT, max(147.4, t)))
    if t > HIT:
        el, spin = support()[:2]
        w = np.array([16.4, 14.3, 13.1])
        d = np.array([4., 5.7, 4.8])
        amp = np.array([0., 3.2, -2.3])
        vel = np.array([-7., -12., 6.])
        turn = amp*np.cos(w*age)+(vel+amp*d)/w*np.sin(w*age)
        angles = np.array([-19., el, spin])+turn*np.exp(-age*d)
    angles += breeze*np.sin([t*4.9, t*6.3, t*7.3])*[1.8, 2.75, .82]
    m = rot(*angles)
    pitch = np.radians(PITCH*smooth(t, 147.4, 151.15))
    cp, sp = math.cos(pitch), math.sin(pitch)
    # The shot begins exactly on the optical path of the old flower.
    t0 = timing.source(min(110., t-38.)*FPS)/FPS
    u = float(spec.smooth(t0, 71.8, 75.2))
    width = 10.**float(OLD_WIDTH(t0))
    offset = light+(cup-light)*u
    x = .5 + .24*u
    y = .5
    if t > 147.4:
        x += opening*(X(t)-x)
        fy = Y(t) if t <= HIT else REST_Y(t)
        y += opening*(fy-y)
        width += opening*(WIDTH(t)-width)
        offset *= 1.-opening
    depth = width/(2*TAN)
    # Solve the last part of descent with a terminal velocity. The lift
    # after contact is distributed over two short, damped rebounds.
    lag = max(0., HIT-t)
    fall = 24.*lag + 7.*lag**1.62
    lift = 0.
    for t1, size, span in ((0., .56, .246), (.246, .093, .139)):
        f = (age-t1)/span
        if 0. < f < 1.:
            lift += size*4*f*(1.-f)
    # The support value includes the roll from one point to three.
    floor = -np.min(support()[3]@m[2])
    z = floor + fall + lift
    # Friction arrests the lateral drift over the first two rebounds.
    slip = .145*(1.-math.exp(-age/.145))-min(lag,2.)
    y -= (lift + (floor-support()[2])*smooth(t, HIT-.46, HIT))*cp/(width*SCALE)
    # Basis vectors are right, forward, up. Use the same camera as the
    # morning plate once the sun has become visible.
    cam = np.array([[1., 0., 0.], [0., cp, -sp], [0., sp, cp]])
    pos = offset-cam[1]*depth
    focus = depth+light[1]-offset[1]-2.2
    focus += opening*((m[:, 2]*4.3)@cam[1]+depth-focus)
    sun = smooth(t, 147.37, 149.29)
    aperture = .017*depth*(1.-opening)+opening*(1.56+.50*smooth(t,155.8,161.9))
    # A light wind bends each blade independently, with the drop in
    # airspeed exciting a second smaller ripple at impact.
    phase = np.arange(5)*2.39996323
    # Two small, different puffs catch the upper petals on the ledge.
    gust = (1.+1.10*math.exp(-((age-1.53)/.53)**2)
            +.66*math.exp(-((age-4.35)/.85)**2))
    flutter = (breeze*(.225*np.sin(7.8*t+phase)+.106*np.sin(11.08*t-phase)) +
               .20*np.exp(-age*5.)*np.sin(age*18.+phase)*smooth(t, HIT-.38, HIT) +
               gust*(.053*np.sin(3.1*t+phase)+.026*np.sin(4.5*t-phase))*
               smooth(t, HIT, HIT+.85)*np.array([0., 1., 1., 1., .35]))
    # Motion near the ledge is a fraction of a millimetre. Hold the
    # contacting rim in place once its weight is on the stone.
    flutter[0] *= 1.-smooth(t, HIT-.6, HIT-.03)
    return dict(rot=m, cam=cam, pos=pos, width=width, x=x, y=y, focus=focus,
                aperture=aperture, height=z, sun=sun, fall=fall,
                shift=np.array([slip*6.5, -slip*1.1, z]),
                flutter=flutter, t=t)


def project(p, v):
    q = (v@p['rot'].T - p['pos'])@p['cam'].T
    return np.column_stack((p['x']+q[:, 0]/(2*TAN*q[:, 1]),
                            p['y']-q[:, 2]/(2*TAN*SCALE*q[:, 1])))


def packed(p):
    """Row vectors. The native shutter samples interpolate these values."""
    row = np.concatenate([p['rot'].ravel(), p['cam'].ravel(),
                          p['pos'], p['shift'], [p['x'], p['y'], p['focus'],
                          p['aperture'], p['sun'], p['width'], p['t']-147.,
                          TAN], p['flutter']])
    assert row.shape == (37,)
    return row.astype('f4')


if __name__ == '__main__':
    v = support()[3]
    print('Rest', support()[:3], 'supports', support()[4], support()[5])
    for s in np.arange(147., 162.1, .25):
        p = profile(s)
        a = project(p, v)
        pp = lambda q: ','.join('%6.3f'%x for x in q)
        print(f'{s:6.2f} h={p["height"]:6.1f}  cx={p["x"]:5.3f}  '
              f'x={pp([a[:, 0].min(),a[:, 0].max()])}'
              f' y={pp([a[:, 1].min(),a[:, 1].max()])}')
