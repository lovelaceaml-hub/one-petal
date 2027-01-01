"""The flight of the petal, told in moments (idea B). 28.0 s to 34.04 s; before and after it is today's flight (petal_motion.place), joined without a step in place, speed or push.

How it is made
  1. MOMENTS says what the petal does at each place: time, where it stands in the picture, how wide it is, and how strictly that has to be met.
  2. Each moment becomes a point in real space, in cm right of, above and in front of the lens (a 13 mm petal, a lens of 70 degrees).
  3. One soft line runs past all of them. It is the line with the least change of push, so it has no corners and no stops. Size and place both follow from it, nothing is zoomed.
  4. The petal keeps its fall from side to side: where the approved motion leans over, it also slides that way (SWING).
  5. The camera looks after the petal: a soft spring, late and small, and it rolls a little into its own pan, as a hand flown drone does. World and petal then move together.
Everything is worked out once at import. state(t) only reads a curve, so it does not depend on earlier calls."""
import hashlib, math, os, sys
import numpy as np
from scipy.interpolate import BSpline, CubicSpline
for _p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'film'),):
    if _p not in sys.path: sys.path.insert(0, _p)
import spec, petal_motion as PM

T0, T1 = 28.0, 817/24
F = .5/math.tan(math.radians(70/2)); AS = 16/9; SIZE = 1.3      # lens in widths of the picture, shape of the picture, petal in cm
#            time    x     y     wide   how strictly        what happens
MOMENTS = ((28.32, .420, .660, .068,  .5),    # out of the cloud, the ground opens below
           (28.62, .365, .735, .034, 1.2),    # the flight brakes and it runs ahead, small and far below over the roofs of Paris
           (28.92, .285, .530, .040,  .7),    # it turns up through the glow of the low sun
           (29.31, .405, .230, .060, 1.0),    # beside the tower, as high as the top of the picture allows
           (29.60, .490, .440, .042,  .8),    # it lets itself fall along the iron
           (29.92, .480, .730, .033, 1.0),    # first under the arch, small in the bright opening
           (30.15, .375, .650, .054,  .7),    # out on the other side, already going left
           (30.42, .245, .490, .118,  .9),    # it leads into the hard left turn; the flight speeds up and it falls back towards the lens
           (30.62, .315, .325, .096,  .7),    # in the cloud
           (30.83, .485, .265, .062, 1.4),    # over the sea, right before the low sun
           (31.10, .635, .255, .050,  .8),    # out of the cloud against the last light
           (31.35, .715, .285, .056, 1.0),    # we dive, it stays up a moment longer, in front of the bright sky
           (31.55, .700, .440, .061,  .9),    # the flight brakes, it falls into the canyon
           (31.80, .620, .600, .047, 1.0),    # and turns round far ahead over the depth
           (32.04, .555, .585, .085,  .7),    # it comes back
           (32.22, .470, .505, .170,  .8),    # edge first
           (32.39, .345, .470, .290, 1.5),    # and opens as it goes close past the lens
           (32.58, .215, .530, .160,  .8),    # out to the left, ahead of the left turn
           (32.80, .240, .615, .078,  .8),    # it sinks along the wall, away from us
           (33.02, .370, .625, .048,  .7),    # and is caught by the air that comes up the wall
           (33.22, .490, .480, .041, 1.0),    # up with us
           (33.45, .490, .325, .041, 1.4),    # over the rim, small against the dusk
           (33.68, .420, .355, .052, 1.0))    # it rests there and sinks back to us
NEAR = .30              # softness of the change of distance against softness of place
SOFT = 1.3e-5          # how much softness counts against meeting the moments exactly
SWING = .28            # cm of slide for one radian of lean
ANSWER = dict(pan=.10, tilt=.075, roll=.16, late=.17)     # part of the way the camera looks after it; roll per degree a second of pan; softness in seconds
ROOM = (1.86, 1.36, 2.29)          # degrees of pan, tilt and roll that the 7 percent of room in the preview allows, one at a time. None = no limit
MORE = 1.              # the whole answer times this. For pictures that are rendered with the answer in the camera itself: ROOM = None and MORE = 2.2
TILT_SIGN = -1.        # bench.py turns the picture the other way round for tilt than its text says (tilt +1 there looks down). For a camera where up is positive use +1.

def real(x, y, w): Z = SIZE*F/w; return np.array([(x-.5)*Z/F, (.5-y)*Z/F/AS, Z])
def _now(t): return real(*PM.place(t))
KNOTS = np.r_[[T0]*5, np.linspace(T0, T1, 58), [T1]*5]
def _fit():
    k = 5; n = 62; kn = KNOTS; I = np.eye(n)
    def basis(t, d=0): return np.stack([BSpline(kn, I[i], k)(t, d) for i in range(n)], -1)
    M = np.array(MOMENTS); P = np.array([real(*m[1:4]) for m in M]); W = M[:, 4:5]/P[:, 2:3]; B = basis(M[:, 0]); o = np.zeros_like(B)
    E = []; e = []; h = .02                                                         # both ends: place, speed and push of today's flight, exactly
    for T in (T0, T1):
        a = [_now(T+j*h) for j in (-1, 0, 1)]
        for d, v in ((0, a[1]), (1, (a[2]-a[0])/2/h), (2, (a[2]-2*a[1]+a[0])/h/h)):
            row = basis(np.array([T]), d)[0]
            for ax in range(3): r = np.zeros(3*n); r[ax*n:(ax+1)*n] = row; E.append(r); e.append(v[ax])
    E = np.array(E); e = np.array(e)
    meet = [np.hstack([B*W*F, o, -B*W*F*(P[:, 0:1]/P[:, 2:3])]), np.hstack([o, B*W*F, -B*W*F*(P[:, 1:2]/P[:, 2:3])]), np.hstack([o, o, B*W*.35])]; got = [np.zeros(len(M)), np.zeros(len(M)), (P[:, 2:3]*W*.35).ravel()]
    q = np.linspace(T0, T1, 364); dq = q[1]-q[0]; Bq = basis(q); Oq = np.zeros_like(Bq); D3 = np.diff(np.eye(len(q)), 3, axis=0)/dq**3; s = math.sqrt(dq*SOFT)
    tz = np.r_[T0, M[:, 0], T1]; now = np.array([_now(T0), *P, _now(T1)]); X, Y, Z = (np.interp(q, tz, now[:, j]) for j in range(3))
    for it in range(6):                                                             # softness is counted the way the eye sees it: right, up and how near, all three as seen from the lens
        z = Z[:, None]; ax, ay = (X/Z)[:, None], (Y/Z)[:, None]; V = Bq/z
        ro = meet+[s*F*D3@np.hstack([V, Oq, -ax*V]), s*F*D3@np.hstack([Oq, V, -ay*V]), s*NEAR*D3@np.hstack([Oq, Oq, V])]; rh = got+[-s*F*D3@ax[:, 0], -s*F*D3@ay[:, 0], -s*NEAR*D3@(np.log(Z)-1)]
        A = np.vstack(ro); N = A.T@A+1e-9*np.eye(3*n); c = np.linalg.solve(np.block([[N, E.T], [E, np.zeros((len(E),)*2)]]), np.r_[A.T@np.concatenate(rh), e])[:3*n].reshape(3, n)
        new = Bq@c.T; X, Y, Z = .4*X+.6*new[:, 0], .4*Y+.6*new[:, 1], np.maximum(.4*Z+.6*new[:, 2], 2.5)
    return np.round(c.T, 5)
def _key(): return hashlib.md5(repr((MOMENTS, SOFT, NEAR, [round(float(v), 4) for T in (T0, T1) for v in _now(T)])).encode()).hexdigest()[:12]
# The finished line in cm (right, up, forward). It is stored so that every machine flies the very same line. After a change in MOMENTS it is worked out anew: run  python flight.py  to store it.
KEY = '4dc24ab80615'
TABLE = [-1.35619, -0.33541, 8.89723, -1.33994, -0.34787, 8.91397, -1.29709, -0.38404, 8.94704, -1.27252, -0.50698, 9.31528, -1.28816, -0.80264, 10.32463, -1.56001, -1.57159, 13.18516, -2.22959, -2.85740, 17.69659, -3.56950, -4.44851, 23.39295, -5.49804, -5.29301, 28.01968, -7.10767, -4.26942, 28.95922, -7.37823, -1.89915, 26.28526, -6.37864, 0.44735, 22.17091, -4.89274, 2.04098, 18.51018, -3.52515, 2.88942, 16.12937, -2.45152, 3.24022, 15.23310, -1.61908, 3.22260, 15.87753, -0.88423, 2.73506, 18.09746, -0.15296, 1.46681, 21.78143, 0.46352, -0.81971, 26.22083, 0.47247, -3.57135, 29.43901, -0.61744, -5.10943, 28.84471, -2.26491, -4.38286, 23.91822, -3.27314, -2.61270, 17.47237, -3.37298, -1.17422, 12.25964, -3.07002, -0.31867, 9.17591, -2.79184, 0.21261, 7.94723, -2.62125, 0.69500, 8.21435, -2.35831, 1.30885, 9.78597, -1.60670, 2.12659, 12.52817, -0.05904, 3.04145, 15.77937, 1.94701, 3.73460, 18.20030, 3.65741, 3.95143, 18.90215, 4.63001, 3.68526, 18.10589, 4.91496, 3.06498, 16.77255, 4.81873, 2.23692, 15.81408, 4.63591, 1.31090, 15.81309, 4.49819, 0.30039, 17.06913, 4.18937, -0.82094, 18.94889, 3.32513, -1.59599, 19.17219, 1.98994, -1.38137, 15.84781, 0.74674, -0.65160, 10.75590, -0.01787, -0.14940, 6.62593, -0.38446, 0.03836, 4.27254, -0.60567, 0.07998, 3.28831, -0.91168, 0.06757, 3.30809, -1.52277, -0.01033, 4.29533, -2.59250, -0.25872, 6.47626, -3.94438, -0.81166, 10.03594, -4.75546, -1.56193, 14.47568, -4.18295, -1.94586, 18.56430, -2.50623, -1.41261, 21.46049, -0.76427, 0.00043, 23.13549, 0.16740, 1.77565, 23.93692, 0.06043, 3.15592, 23.71470, -0.73780, 3.34361, 21.97927, -1.48397, 2.18623, 18.51910, -1.64416, 0.59076, 14.27267, -1.42245, -0.44036, 10.77717, -1.29864, -0.72538, 9.51428, -1.25640, -0.82128, 9.08415, -1.27158, -0.80962, 9.13677, -1.27867, -0.80280, 9.16282]
LINE = BSpline(KNOTS, np.array(TABLE).reshape(-1, 3) if KEY == _key() else _fit(), 5)
def _ends(t, a=.45, b=.45): return spec.smooth(t, T0, T0+a)*(1-spec.smooth(t, T1-b, T1))
def _swing():
    t = PM.D['t']; k = np.arange(-120, 121)/480; k = np.exp(-(k/.11)**2/1.); k /= k.sum(); th = PM.D['th']; f = lambda v: np.convolve(np.pad(v, 120, 'edge'), k, 'valid')
    m = (t > T0-.3) & (t < T1+.3); return CubicSpline(t[m][::8], np.round(np.stack([f(np.sin(th)), .4*(f(np.cos(2*th))-.6)], -1), 8)[m][::8])
SLIDE = _swing()
def where(t):
    """cm right, up and forward of the finished camera path."""
    p = np.array(LINE(t)); s = SWING*float(_ends(t))*SLIDE(t); return p+np.array([s[0], s[1], 0.])
def _camera():
    h = 1/240; t = np.arange(T0, T1+h/2, h); p = np.array([where(min(q, T1)) for q in t]); win = _ends(t, .7, .75)
    want = [np.degrees(np.arctan2(p[:, 0], p[:, 2]))*ANSWER['pan']*MORE, np.degrees(np.arctan2(p[:, 1], p[:, 2]))*ANSWER['tilt']*MORE]; out = []
    for w in want:                                                                   # two soft followers, one behind the other
        a = b = 0.; o = np.zeros(len(t)); L = ANSWER['late']
        for i in range(len(t)): a += h/L*(w[i]*win[i]-a); b += h/L*(a-b); o[i] = b
        out.append(o)
    tail = 1-spec.smooth(t, T1-.55, T1); pan, tilt = out[0]*tail, out[1]*tail; roll = np.gradient(pan, h)*ANSWER['roll']
    if ROOM is None: keep = np.ones(len(t))
    else: use = sum(np.sqrt((v/r)**2+.02) for v, r in zip((pan, tilt, roll), ROOM))-.42; keep = (1+(use/.95)**4)**(-1/4)      # softly held inside the room, so the edge never shows
    return CubicSpline(t[::5], np.round(np.stack([pan, tilt, roll], -1)*keep[:, None], 8)[::5], bc_type='clamped')
CAM = _camera()
def state(t):
    t = float(t)
    if t <= T0 or t >= T1: x, y, w = PM.place(t); return dict(x=x, y=y, w=w, pan=0., tilt=0., roll=0.)
    p = where(t); pan, tilt, roll = (float(v) for v in CAM(t)); a, b, c = np.radians([pan, tilt, roll])
    r, u, f = p; r, f = r*math.cos(a)-f*math.sin(a), r*math.sin(a)+f*math.cos(a); u, f = u*math.cos(b)-f*math.sin(b), u*math.sin(b)+f*math.cos(b); r, u = r*math.cos(c)-u*math.sin(c), r*math.sin(c)+u*math.cos(c)   # the same petal, seen by the answering camera
    return dict(x=.5+F*r/f, y=.5-F*AS*u/f, w=SIZE*F/f, pan=pan, tilt=TILT_SIGN*tilt, roll=roll)
if __name__ == '__main__':
    import re
    c = _fit(); q = open(__file__).read(); q = re.sub(r"(?m)^KEY = .*$", "KEY = '%s'" % _key(), q); q = re.sub(r"(?m)^TABLE = .*$", lambda m: "TABLE = ["+", ".join("%.5f" % v for v in c.ravel())+"]", q); open(__file__, 'w').write(q); print('stored', len(c), 'points')
