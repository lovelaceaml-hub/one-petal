"""Idea C, real air. The petal is a light thing with drag in real space (centimeters, seen from the lens); the camera is a heavier body that follows it.
What moves it: the wind of the flight (the camera brakes: the petal is carried ahead; it speeds up: the petal falls back to the lens), the air that stays behind in a turn or a bank,
its own weight and tilt (a petal that leans slides sideways, the angles come from petal_motion.py), a table of soft gusts, two slow swirls, a cushion of air in front of the lens, and a weak pull that keeps it before us.
Everything is worked out once on a fine grid and then only read. No chance is used: the swirls and gusts are fixed numbers.
state(t) gives x, y, w, pan, tilt, roll as bench.py wants them. Outside 28.0 to 34.04 s it is today's flight."""
import math, os, sys
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
_H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [p for p in (_H + '/film',) if p not in sys.path]
import spec, petal_motion as PM
from world import world_path as WP
A, B, HZ = 28.0, 34.04, 240
ZOOM = 1.07                                          # the bench shows 93 percent of the picture, so its lens is that much longer. 1 in the film
TILT_SIGN = -1                                       # bench.py turns the camera DOWN for a positive tilt although its text says up. Set to 1 if the bench is changed.
NOW = dict(
    ahead=7.2, tau_z=.20,                            # cm the petal is carried ahead when the flight becomes 2.7 times slower
    behind=.36,                                      # part of a turn or bank of the camera in which the air stays behind
    kn=6.0, kt=2.3, up=9.0, flat=.42, lean=.35,       # drag against the face and along the face (1/s), rising air that carries it (cm/s), how flat it lies on average, how much the flight wind pushes a leaning petal aside
    pull=.36, pull_z=.34, rest=10.6,                 # the weak pull, swings a second; where it wants to rest, cm
    cushion=4.5,                                     # cm, how far the air in front of the lens is dammed up
    swirl=((3.0, .46, .4, 1), (2.0, .83, 2.1, -1)),  # cm/s, turns a second, phase, way round
    pan=.13, tilt=.115, roll=.038, heavy=.52)         # how much the camera answers and how heavy it is (swings a second)
GT = np.array([28.0, 28.4, 28.8, 29.2, 29.6, 29.95, 30.25, 30.55, 30.85, 31.2, 31.6, 32.0, 32.4, 32.8, 33.2, 33.65, 34.04])
GUST = np.array([(3.4, 0.5, 17.3), (0.8, 9.6, 8.8), (-5.1, 10.1, -2.5), (-5.2, 0.4, -16.6), (7.9, 6.4, -15.9), (0.1, 10.7, -7.4), (-3, 2.2, -6.4), (8.2, -4.5, 30.1), (11.8, 0.7, 20.1), (1.1, -0, 5.4), (4.6, -4.7, -24.1), (4.2, 10.5, -16.7), (-12.9, 5.8, -4.3), (-1.6, -2.2, -8.8), (-4.7, -0.4, -14.7), (-10.3, 2.8, -14.8), (-5.3, 0.6, -4.6)])       # wind to the right, up, and away from the lens, cm/s (found with tune.py, then fixed)

def _drives(o):
    """All that the finished camera path says, on the grid."""
    t = np.arange(A, B + 1.5 / HZ, .5 / HZ); d = .5 / HZ; T = np.tan(np.radians(spec.hfov(t)) / 2) / ZOOM
    ls = np.gradient(np.log(WP.speed(t)), d); pan = np.radians(WP.turn(t) + np.gradient(WP.yaw(t), d)); til = np.gradient(-np.arctan((.5 - WP.hory(t)) * WP.VF), d); rol = -np.radians(np.gradient(WP.bank(t), d)); bk = np.radians(WP.bank(t))
    ls, pan, til, rol = [gaussian_filter1d(q, .085 / d, mode='nearest') for q in (ls, pan, til, rol)]      # air does not start or stop in an instant
    n = np.array([PM.turn(q)[:, 2] for q in t]); n[:, 2] *= -1; p = np.array([PM.place(q) for q in t])
    z = 1.3 / (p[:, 2] * 2 * T); now = np.stack([(p[:, 0] - .5) * 2 * T * z, (.5 - p[:, 1]) * 2 * T * z * 9 / 16, z], 1)
    return dict(t=t, T=T, ls=ls, pan=pan, til=til, rol=rol, bk=bk, n=n, now=now, vnow=np.gradient(now, d, axis=0))
_DR = None
def simulate(o=NOW, gust=None):
    global _DR
    if _DR is None: _DR = _drives(o)
    D = _DR; t = D['t']; N = (len(t) - 1) // 2 + 1; h = 1 / HZ; gust = GUST if gust is None else gust
    W = CubicSpline(GT, gust, bc_type='clamped')(t); on = spec.smooth(t, A, A + .45); sw = np.zeros((len(t), 2))
    for a, f, ph, d in o['swirl']: q = d * 2 * np.pi * f * (t - A) + ph + .5 * np.sin(2 * np.pi * .21 * t + ph); sw += a * np.stack([np.cos(q), np.sin(q)], 1)
    home = spec.smooth(t, 32.95, 33.95); lx, ly = W[:, 0] + sw[:, 0], W[:, 1] + sw[:, 1]
    wp, wz, wh = [(2 * math.pi * f) ** 2 for f in (o['pull'], o['pull_z'], 1.15)]; kn, kt, up, lean = o['kn'], o['kt'], o['up'], o['lean']; g = up * (kt + (kn - kt) * o['flat']); bh = o['behind']
    cols = [c.tolist() for c in (lx * on, ly * on, W[:, 2] * on, -o['ahead'] * D['ls'] * on, D['pan'] * bh * on, D['til'] * bh * on, D['rol'] * bh * on, np.sin(D['bk']), np.cos(D['bk']), home, on)]
    nx, ny, nz = [c.tolist() for c in D['n'].T]; X0, Y0, Z0 = [c.tolist() for c in D['now'].T]; U0, V0, W0 = [c.tolist() for c in D['vnow'].T]; rest, cu2 = o['rest'], o['cushion'] ** 2; tz = 1 / o['tau_z']
    def acc(i, x, y, z, vx, vy, vz):
        ax, ay, az, ah, wy, wx, wr, sb, cb, hm, live = [c[i] for c in cols]; z1 = max(z, 1.); k = (z1 / 9.) ** .5
        # the air at this place: gust and swirl, what stays behind when the camera turns, and the slow rise that carries the weight of the petal (it points up in the world, not in the picture)
        ax = ax * k - wy * z1 + wr * y + up * sb * live; ay = ay * k - wx * z1 - wr * x + up * cb * live; az = az + ah
        q = z1 * z1; e = az * 2 * q * cu2 / (z1 * (q + cu2) ** 2) if az < 0 else 0.; az = az * q / (q + cu2) if az < 0 else az; ax -= .5 * x * e; ay -= .5 * y * e      # close to the lens the air slows down and flows round it
        rx, ry, rz = vx - ax, vy - ay, vz - az; a, b, c = nx[i], ny[i], nz[i]; r = (kn - kt) * (rx * a + ry * b + lean * rz * c)      # against the face the air holds it, along the face it slides
        Fx = -kt * rx - r * a - g * sb * live; Fy = -kt * ry - r * b - g * cb * live; Fz = -tz * rz - r * c * lean
        # the pull before the lens, the air cushion, and the way home at the end
        k1 = wp * live * (1 - hm); Fx += k1 * (-.07 * z1 - x); Fy += k1 * (-.03 * z1 - y); Fz += wz * live * (1 - hm) * (rest - z) + 60. * (2.2 / z1) ** 3
        w2 = wh * (hm + (1 - live)); c2 = 2 * math.sqrt(wh) * (hm + (1 - live)) * .9
        return Fx + w2 * (X0[i] - x) + c2 * (U0[i] - vx), Fy + w2 * (Y0[i] - y) + c2 * (V0[i] - vy), Fz + w2 * (Z0[i] - z) + c2 * (W0[i] - vz)
    x, y, z, vx, vy, vz = X0[0], Y0[0], Z0[0], U0[0], V0[0], W0[0]; P = np.zeros((N, 3)); V = np.zeros((N, 3))
    for i in range(N):
        P[i] = x, y, z; V[i] = vx, vy, vz; j = 2 * i
        if i == N - 1: break
        a = acc(j, x, y, z, vx, vy, vz); xm, ym, zm, um, vm, wm = x + h / 2 * vx, y + h / 2 * vy, z + h / 2 * vz, vx + h / 2 * a[0], vy + h / 2 * a[1], vz + h / 2 * a[2]
        a = acc(j + 1, xm, ym, zm, um, vm, wm); x += h * um; y += h * vm; z += h * wm; vx += h * a[0]; vy += h * a[1]; vz += h * a[2]
    tt = t[::2]; e = spec.smooth(tt, 33.45, 34.0)[:, None]; P = P * (1 - e) + D['now'][::2] * e; T = D['T'][::2]
    return tt, P, T
def heavy(q, f, t):
    """A heavier body that follows q, late and soft: two slow steps behind each other."""
    k = 2 * math.pi * f; a = b = v = 0.; out = np.zeros(len(q)); h = 1 / HZ
    for i, s in enumerate(q.tolist()): v += h * (k * k * (s - b) - 2 * .85 * k * v); b += h * v; out[i] = b
    return out
def camera(tt, P, o=NOW):
    ax = np.degrees(np.arctan2(P[:, 0], P[:, 2])); ay = np.degrees(np.arctan2(P[:, 1], P[:, 2])); go = spec.smooth(tt, A, A + .8) * (1 - spec.smooth(tt, 32.9, 33.9)); end = 1 - spec.smooth(tt, 33.2, 34.0)
    near = np.clip(9 / P[:, 2], .5, 1.6) ** .5
    pan = heavy(o['pan'] * (ax + .8) * go * near, o['heavy'], tt) * end; til = heavy(o['tilt'] * (ay + 1.5) * go * near, o['heavy'], tt) * end
    rol = heavy(o['roll'] * np.gradient(ax, 1 / HZ) * go, o['heavy'], tt) * end
    return pan, til, rol
def picture(P, T, pan, til, rol):
    """Where the petal stands in the shown picture when the camera has answered. The same turns as in bench.py."""
    a, b, c = np.radians(pan), np.radians(til), np.radians(rol); x, y, z = P[:, 0], -P[:, 1], P[:, 2]
    x, z = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)      # turned back to the left by pan
    y, z = y * np.cos(b) + z * np.sin(b), -y * np.sin(b) + z * np.cos(b)      # and down by tilt
    x, y = x * np.cos(c) + y * np.sin(c), -x * np.sin(c) + y * np.cos(c)
    return .5 + x / z / 2 / T, .5 + y / z / 2 / T * 16 / 9
def _run():
    tt, P, T = simulate(); pan, til, rol = camera(tt, P); x, y = picture(P, T, pan, til, rol); return CubicSpline(tt, np.stack([x, y, np.log(1.3 / (P[:, 2] * 2 * T)), pan, TILT_SIGN * til, rol], 1))
_S = _run()
def state(t):
    if t <= A or t >= B: x, y, w = PM.place(t); return dict(x=x, y=y, w=w, pan=0., tilt=0., roll=0.)
    x, y, w, p, q, r = _S(t); return dict(x=float(x), y=float(y), w=float(math.exp(w)), pan=float(p), tilt=float(q), roll=float(r))
