"""The petal's flight, idea A: the petal leads, the camera follows.
It comes out of the finished camera path (film/world/world_path.py); placed by hand are only two gusts: a step to the left beside the tower and the one under the arch. The petal flies the same path as the camera, only a little earlier:
 - distance: when the flight speeds up it is pulled ahead and gets small, when the flight brakes the camera catches up and it looms near,
 - place: far ahead it sits where the flight is going to (that brings it down to the arch; a gust placed by hand, see _run, carries it through the middle of the opening), near the lens it sits beside us, and it looks into each turn early,
 - the camera answers with the late half of the same movement.
The petal is placed in centimetres in front of the lens and then seen through the lens, so size and place always belong together.
state(t) reads a table that is worked out once, so it gives the same numbers for any t, in any order."""
import os, sys
import numpy as np
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [p for p in (H, os.path.join(H, 'bloom')) if p not in sys.path]
import spec, petal_motion as PM
from world import path as W
A, B, HZ = 28.0, 34.0417, 480                                  # the test; outside of it the petal flies as before
T = np.arange(A - 2, B + 2, 1 / HZ); FW = 1 / (2 * np.tan(np.radians(35)))   # widths of the picture per unit of slope (lens 70 degrees)
SIDE = .10                                                     # cm to the side for each degree a second of turning
PAN, TILT, ROLL = 15., 9., 2.4                                 # how much the camera answers
TILT_SIGN = -1                                                 # bench.py says up is positive, but its picture goes the other way (measured). -1 fits the bench as it is, +1 fits its words
def soft(v, s):
    """Rounds a curve off, s = seconds, the same to both sides, so nothing comes late."""
    n = int(4 * s * HZ); k = np.exp(-.5 * (np.arange(-n, n + 1) / (s * HZ)) ** 2); return np.convolve(np.pad(v, n, mode='edge'), k / k.sum(), 'valid')
def spring(v, f, z):
    """Follows v like a soft spring: late, and a little past it."""
    x, u, w = v[0], 0., 2 * np.pi * f; o = np.empty(len(v))
    for i, p in enumerate(v): u += (w * w * (p - x) - 2 * z * w * u) / HZ; x += u / HZ; o[i] = x
    return o
def early(v, s): return np.interp(T + s, T, v)
def lim(v, a): return a * np.tanh(v / a)
def bump(c, w): return np.exp(-((T - c) / w) ** 2)
def _run():
    lead = .33; push = np.gradient(soft(np.log(W.speed(T)), .08), 1 / HZ); turn = W.turn(T); climb = np.degrees(np.arctan2(np.gradient(W.height(T), 1 / HZ), W.speed(T)))
    # how far ahead of the lens, in cm. Speeding up takes the light petal along first, so that comes early. When the flight brakes the camera runs up to it, so that comes with the brake.
    ahead = early(spring(soft(np.clip(push, 0, None), .16), .90, .80), .22 + .42); caught = early(spring(soft(np.clip(-push, 0, None), .12), .95, .68), .20 - .07); cut = early(spring(soft(np.abs(turn), .10), .95, .7), .20 + lead)
    D = np.exp(np.log(9.3) + .20 * lim(ahead, 5) - .365 * lim(caught, 4.2) + .013 * lim(cut, 30))
    # where the flight goes to, seen by the camera, in widths from the middle, before the bank. The farther ahead the petal is, the more it sits there.
    m = 1 - np.exp(-D / 14.); lt = lim(early(spring(soft(turn, .09), 1.15, .7), .19 + .85 * lead), 40); side = lim(early(spring(soft(turn, .22), .75, .62), .26 + .75 * lead), 40); up = lim(early(soft(climb, .17), .09), 40)
    gx = FW * np.tan(np.radians(-m * soft(W.yaw(T), .12) + lead * lt)); gy = m * (soft(W.hory(T), .12) - .5) * 9 / 16 - FW * np.tan(np.radians(.30 * up))
    b = np.radians(soft(W.bank(T), .10)); gx, gy = gx * np.cos(b) - gy * np.sin(b), gx * np.sin(b) + gy * np.cos(b)
    # beside the line of flight, in cm: the usual place left of the middle, more to the inside of a turn, and the swing of the leaf
    X = -1.05 + SIDE * side - .75 * bump(29.48, .32); Y = -.25 + 0 * T
    X = X + (np.interp(T, PM.D['t'], PM.D['dx']) + .150 * PM.bump(T, 29.62, .42) * np.interp(T, PM.D['t'], PM.D['live'])) * 9.3 / FW; Y = Y + np.interp(T, PM.D['t'], PM.D['dy']) * 9.3 / FW
    X = X * (1 + .65 * np.exp(-(D - 3.5) / 2.5))                # close to the lens the air parts and pushes it farther to the side
    x = gx + X * FW / D; y = gy + Y * FW / D
    # the wind draws together under the arch and takes the petal through the opening (its middle, measured in the pictures)
    g = .95 * bump(29.86, .25); gate = np.array([(29.4, .62, .84), (29.62, .57, .80), (29.75, .54, .77), (29.875, .515, .745), (30., .50, .71), (30.125, .48, .56), (30.3, .45, .45)]); ox, oy = (soft(np.interp(T, gate[:, 0], gate[:, i]), .06) for i in (1, 2))
    x = x + (ox - .5 - x) * g; y = y + ((oy - .5) * 9 / 16 - y) * g
    x = .40 * np.tanh(x / .40); y = .21 * np.tanh(y / .21)
    return dict(x=soft(x, .08), y=soft(y, .08), w=soft(np.log(1.3 * FW / D), .06))
def _join(q):
    """Meets today's flight at both ends, in value and in speed, and lets go of it softly."""
    p = np.array([PM.place(t) for t in T]); now = dict(x=p[:, 0] - .5, y=(p[:, 1] - .5) * 9 / 16, w=np.log(p[:, 2]))
    for n, v in now.items():
        d = q[n] - v; ds = np.gradient(d, 1 / HZ)
        for e, sg, r in ((A, 1, .55), (B, -1, .55)):
            u = np.clip(sg * (T - e) / r, 0, None); d0, s0 = np.interp(e, T, d), np.interp(e, T, ds) * sg * r
            d = d - (d0 + (s0 + 2.5 * d0) * u + (3.125 * d0 + 2.5 * s0) * u * u) * np.exp(-2.5 * u)            # its curve is let go as well
        q[n] = v + np.where((T >= A) & (T <= B), d, 0)
    return q
D = _join(_run())
def _answer(q):
    """The camera answers: late and softly it turns a little to where the petal went, and leans with it. On the picture the petal then comes back by as much."""
    win = spec.smooth(T, A, A + .9) * (1 - spec.smooth(T, B - .9, B)); late = lambda v, s: np.interp(T - s, T, soft(v, .16))
    px, py = q['x'] - soft(q['x'], .9), q['y'] - soft(q['y'], .9)
    q['pan'] = win * lim(PAN * spring(late(px, .12), .80, .75), 1.6); q['tilt'] = win * lim(-TILT * spring(late(py, .12), .80, .75), .66); q['roll'] = win * lim(ROLL * np.gradient(spring(late(px, .05), .75, .80), 1 / HZ), .56)
    # the petal on the picture after the answer: the picture moves against the pan and the tilt, and turns against the roll
    a, b, c = (np.radians(q[k]) for k in ('pan', 'tilt', 'roll')); x, y = q['x'] - 1.07 * FW * np.tan(a), q['y'] + 1.07 * FW * np.tan(b); q['x'], q['y'] = x * np.cos(c) + y * np.sin(c), y * np.cos(c) - x * np.sin(c); return q
D = _answer(D)
def state(t):
    if t <= A or t >= B:                                       # not part of the test: today's flight, camera at rest
        p = PM.place(t); return None if p is None else dict(x=float(p[0]), y=float(p[1]), w=float(p[2]), pan=0., tilt=0., roll=0.)
    g = {n: float(np.interp(t, T, v)) for n, v in D.items()}
    return dict(x=.5 + g['x'], y=.5 + g['y'] * 16 / 9, w=float(np.exp(g['w'])), pan=g['pan'], tilt=TILT_SIGN * g['tilt'], roll=g['roll'])
