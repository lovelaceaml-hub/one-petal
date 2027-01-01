"""How the traveling petal moves: where it drifts, how it turns and how it bends. The same numbers on every machine, for any time.
A loose petal swings from side to side like a falling leaf: it is slow and tilted at the ends, fast and level in the middle, and now and then it turns right over.
The air bends it. Each way of bending is a soft spring that is pushed by the air, so the petal follows late, swings past and comes back.
spec.petal(t) is the calm path. place(t) adds the drift. Up to 11.75 s and from 44.6 s on both are the same, so the start on the blossom and the landing do not move.
flight.py turns this into the petal of the scene and of the petal layer; film/assemble/assemble.py takes the place from here."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec
STIR = .5                                            # seconds before it comes loose
LD = spec.LAND; T0, T1, REST0, REST1, HZ = 11.25, 53.6, LD['t0'] + .4, LD['down'], 480
L = 6.5                                              # half a petal in mm
def noise(t, k, f):
    """Smooth uneven wave between about -1 and 1. k picks another one, f is its usual number of swings a second."""
    r = np.random.RandomState(1000 + k); a = r.uniform(.6, 1, 6); w = f * np.array([.31, .53, .83, 1.19, 1.73, 2.41]) * r.uniform(.9, 1.1, 6); p = r.uniform(0, 2 * np.pi, 6); a *= np.array([.8, 1, 1, .8, .5, .3])
    return sum(a[i] * np.sin(2 * np.pi * w[i] * np.asarray(t) + p[i]) for i in range(6)) / 2.1
def bump(t, c, w): return np.exp(-((t - c) / w) ** 2)
# times at which it turns right over, how long that takes, and which way
OVER = ((14.9, 2.7, 1), (19.4, 3.0, -1), (25.0, 2.7, 1), (31.9, 2.6, -1), (36.4, 2.8, 1), (40.2, 2.8, -1))
def _run():
    t = T0 + np.arange(-round(STIR * HZ), round((T1 - T0) * HZ) + 2) / HZ; dt = 1 / HZ; i0 = round(STIR * HZ); since = lambda v: np.cumsum(v) - np.cumsum(v)[i0]          # it stirs a little before it comes loose; all swings are counted from there on
    go = spec.smooth(t, T0, T0 + 1.5); live = go * (1 - spec.smooth(t, REST0, REST1)); calm = spec.smooth(t, 11.75, 13.) * (1 - spec.smooth(t, LD['t0'], 44.6)); gust = np.clip(.5 + .5 * noise(t, 1, .23), 0, 1.15)
    # the swing: faster and wider in a gust, almost still between gusts
    ph = since(2 * np.pi * (.31 + .31 * gust)) * dt; am = np.radians(30 + 34 * np.clip(.5 + .5 * noise(t, 2, .31), 0, 1)); s = np.sin(ph + .30 * np.sin(ph) + .25 * noise(t, 3, .5)); th = am * np.tanh(1.25 * s) / math.tanh(1.25)
    over = sum(d * 2 * np.pi * spec.smooth(t, c - w / 2, c + w / 2) for c, w, d in OVER)
    th = (th * (1 - .55 * sum(bump(t, c, w / 2.6) for c, w, d in OVER)) + np.radians(7) * noise(t, 4, .9)) * live      # the swing rests while it turns over
    # the step to the left that keeps clear of the Eiffel Tower: a gust carries it, so it leans over, and the air presses into it
    side = -.150 * bump(t, 29.62, .42) * live; vs = np.gradient(side, dt); push_s = np.gradient(vs, dt); th = th + np.radians(105) * vs * live
    yaw = np.radians(35) + (np.radians(34) * noise(t, 5, .17) + np.radians(12) * noise(t, 6, .55) - np.radians(48) * vs) * live; tilt = np.radians(-24 + 22 * noise(t, 7, .21) + 9 * noise(t, 8, .7)) * live; beta = np.radians(38 * noise(t, 9, .13)) + .25
    # air against the face of the petal: the fall, the swing, and small eddies
    sp = np.gradient(ph, dt) * np.cos(ph); w = np.gradient(th + over, dt); air = (.55 * np.cos(th + over) + .20 * sp * np.sin(th) + .13 * w) * live; fast = np.clip(.35 + .20 * np.abs(sp) + .09 * np.abs(w) + .35 * gust, 0, 1.6) * live
    push = dict(long=.80 * air + .56 * noise(t, 20, .62) * live + .30 * push_s, cup=.52 * np.abs(air) + .42 * noise(t, 21, .55) * live + .9 * np.abs(vs), twist=.095 * w * np.sin(beta + .6) + .58 * noise(t, 22, .50) * live - 1.1 * vs, tip=.022 * np.gradient(w, dt) + .64 * noise(t, 23, .95) * fast)
    # the air gets under the free end and tugs while the foot still holds
    push['long'] = push['long'] - .30 * bump(t, T0 - .17, .13); push['tip'] = push['tip'] - .40 * bump(t, T0 - .12, .12); push['twist'] = push['twist'] + .16 * bump(t, T0 - .08, .12)
    # let go: the free end lifts first, before the petal leaves
    push['long'] = push['long'] - .75 * bump(t, T0 + .42, .22); push['tip'] = push['tip'] - .55 * bump(t, T0 + .62, .2); push['twist'] = push['twist'] + .30 * bump(t, T0 + .7, .25)
    # it touches down: the last air under it is pressed out
    push['long'] = push['long'] + .45 * bump(t, LD['down'] - .20, .18); push['cup'] = push['cup'] + .30 * bump(t, LD['down'] - .10, .18)
    # the wind takes it up again: the raised side first
    push['long'] = push['long'] - .60 * bump(t, LD['up'] + .05, .18); push['tip'] = push['tip'] - .80 * bump(t, LD['up'] + .15, .18); push['twist'] = push['twist'] + .55 * bump(t, LD['up'] + .32, .25) - .40 * bump(t, LD['up'] + .80, .28)
    out = {}
    for n, f, z in (('long', 1.5, .30), ('cup', 1.75, .34), ('twist', 1.3, .28), ('tip', 2.1, .26)):
        q = np.zeros(len(t)); x = v = 0.; k = (2 * np.pi * f) ** 2; c = 2 * z * 2 * np.pi * f; P = push[n]
        for i in range(len(t)): v += dt * (k * (P[i] - x) - c * v); x += dt * v; q[i] = x
        out[n] = q
    lim = dict(long=1.30, cup=1.05, twist=.90, tip=.88); out = {n: lim[n] * np.tanh(q / lim[n]) for n, q in out.items()}
    ph2 = since(2 * np.pi * (.8 + 1.0 * fast)) * dt; breeze = spec.smooth(t, LD['down'], LD['down'] + .8) * (.5 + .5 * noise(t, 30, .4)); out.update(ripple=.125 * fast + .018 * breeze, wave=ph2)
    # drift over the picture, in widths of the frame: out at the ends of a swing, low in the middle
    dx = (.034 * s * (.6 + .5 * gust) + .020 * noise(t, 40, .19)) * calm; dy = (.024 * (.5 - s * s) * (.6 + .5 * gust) + .022 * noise(t, 41, .24)) * calm
    off = spec.smooth(t, 11.8, 13.) / np.maximum(go, 1e-9); dx, dy = dx * off, dy * off                       # until about 11.75 s it is still between the stamens
    dx = dx + side                                                                                        # keeps clear of the Eiffel Tower while it fills the picture
    big = 1 + (.075 * noise(t, 42, .27)) * calm
    return dict(t=t, th=th, over=over, yaw=yaw, tilt=tilt, beta=beta, dx=dx, dy=dy, big=big, live=live, go=go, **out)
D = _run()
def at(n, t): return float(np.interp(t, D['t'], D[n]))
def place(t):
    """x, y, width like spec.petal(t), with the drift."""
    p = spec.petal(t)
    if p is None: return None
    return p[0] + at('dx', t), p[1] + at('dy', t) * 16 / 9, p[2] * at('big', t)
def rot(axis, a): x, y, z = axis; c, s = math.cos(a), math.sin(a); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def turn(t):
    """Way it faces, as a 3x3 matrix: x to the right, y up, z to the viewer. Without the slow poses of start and landing."""
    b = at('beta', t); return rot((0, 0, 1), at('yaw', t)) @ rot((1, 0, 0), at('tilt', t)) @ rot((math.sin(b), math.cos(b), 0), at('th', t) + at('over', t))
def bend(V, t):
    """V in mm, x from foot to tip, z out of the face. Every bend keeps the length of the petal, it is never stretched."""
    x, y, z = V[:, 0].astype(float), V[:, 1].astype(float), V[:, 2].astype(float); s = x / L; r = np.clip((s * s + (y / 5.6) ** 2) ** .5, 0, 1.25); u = np.clip((s + .55) / 1.55, 0, 1); free = u * u * (3 - 2 * u)
    a, wv = at('ripple', t) * L, at('wave', t); edge = np.clip((r - .35) / .75, 0, 1) ** 1.6; g = np.arctan2(y, x + 7.)
    z = z + a * edge * (.60 * np.sin(1.15 * x - wv + 1.7 * np.sin(2.1 * g)) + .42 * np.sin(9.5 * g + .55 * x - 1.31 * wv + 1.) + .25 * np.sin(17 * g - .8 * x - 1.77 * wv))
    k = (at('cup', t) * (.55 + .75 * free) + .30 * at('tip', t) * free * s) / 5.6; k = np.where(np.abs(k) < 1e-6, 1e-6, k); q = k * y; y, z = np.sin(q) / k - z * np.sin(q), (1 - np.cos(q)) / k + z * np.cos(q)
    q = at('twist', t) * (s * .55 + .45 * s * np.abs(s)); y, z = y * np.cos(q) - z * np.sin(q), y * np.sin(q) + z * np.cos(q)
    X = np.linspace(-1.35 * L, 1.35 * L, 400); S = X / L; U = np.clip((S + .1) / 1.1, 0, 1.3); kx = -(at('long', t) * (.75 + .35 * S) + 1.25 * at('tip', t) * U ** 2) / L; h = X[1] - X[0]; A = np.cumsum(kx) * h; A -= np.interp(0, X, A); cx, cz = np.cumsum(np.cos(A)) * h, np.cumsum(np.sin(A)) * h; cx -= np.interp(0, X, cx); cz -= np.interp(0, X, cz)
    q = np.interp(x, X, A); return np.stack([np.interp(x, X, cx) - z * np.sin(q), y, np.interp(x, X, cz) + z * np.cos(q)], 1)
def check():
    t = np.arange(T0, T1, 1 / 24); w = [math.degrees(math.acos(np.clip((np.trace(turn(b).T @ turn(a)) - 1) / 2, -1, 1))) for a, b in zip(t, t[1:])]; p = np.array([place(q) for q in t]); c = np.array([spec.petal(q) for q in t])
    print('turn per frame: middle %.1f, most %.1f degrees' % (np.median(w), max(w))); print('drift: most %.3f of the frame; at the start %.5f, from 44.6 s on %.5f' % (np.abs(p - c)[:, :2].max(), np.abs(p - c)[0].max(), np.abs(p - c)[t >= 44.6].max())); print('place inside the frame: x %.2f to %.2f, y %.2f to %.2f' % (p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()))
    for n in 'long', 'cup', 'twist', 'tip', 'ripple': print('%-6s from %.2f to %.2f' % (n, D[n].min(), D[n].max()))
if __name__ == '__main__': check()
