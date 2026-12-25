"""World section: landmark sets as numpy quads and height fields. Everything is generated here, from formulas and open building outlines."""
import json, os
import numpy as np, numba as nb
from path import *
LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data/')
OV = os.environ.get('OV_DATA', LOCAL)
# ---------------------------------------------------------------- noise
@nb.njit(cache=True, fastmath=True, inline='always')
def _h(i, j, s):
    n = (i*374761393+j*668265263+s*1274126177) & 0xffffffff
    n = ((n ^ (n >> 13))*1274126177) & 0xffffffff; n = ((n ^ (n >> 16))*2246822519) & 0xffffffff
    return (n ^ (n >> 15)) & 0xffffffff
@nb.njit(cache=True, fastmath=True, inline='always')
def _g(i, j, s, x, y):
    a = _h(i, j, s)*1.4629180792671596e-09; return np.cos(a)*x+np.sin(a)*y
@nb.njit(cache=True, fastmath=True)
def _p(x, y, s):
    i = int(np.floor(x)); j = int(np.floor(y)); x -= i; y -= j
    u = x*x*x*(x*(x*6-15)+10); v = y*y*y*(y*(y*6-15)+10)
    a = _g(i, j, s, x, y); b = _g(i+1, j, s, x-1, y); c = _g(i, j+1, s, x, y-1); d = _g(i+1, j+1, s, x-1, y-1)
    return 1.5*(a+(b-a)*u+(c-a)*v+(a-b-c+d)*u*v)
@nb.njit(cache=True, parallel=True, fastmath=True)
def _fbm(X, Y, o, s, ridged):
    n = X.size; out = np.empty(n); 
    for q in nb.prange(n):
        a = .5; f = 1.; r = 0.; w = 1.
        for k in range(o):
            v = _p(X[q]*f, Y[q]*f, s+k)
            if ridged: v = 1-abs(v); v *= v*w; w = min(max(v*1.6, 0.), 1.)
            r += a*v; a *= .5; f *= 2.03
        out[q] = r
    return out
def fbm(x, y, o=4, s=0, ridged=False):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return _fbm(x.ravel(), y.ravel(), o, s, ridged).reshape(x.shape)
def ss(x, a, b): x = np.clip((x-a)/(b-a), 0, 1); return x*x*(3-2*x)
def lin(*c): return srgb2lin(c)
def mixc(a, b, k): return a+(b-a)*np.asarray(k)[..., None]
# ---------------------------------------------------------------- mesh helpers
class Soup:
    """Loose quads with one colour each: V (n,4,3) flat set coordinates, C (n,3) linear colour."""
    def __init__(s): s.V = []; s.C = []
    def quads(s, V, C):
        V = np.asarray(V, float).reshape(-1, 4, 3); s.V.append(V); s.C.append(np.broadcast_to(np.asarray(C, float), (len(V), 3)).copy())
    def boxes(s, c, hx, hy, hz, C, yaw=0., top=None, jit=0, rng=None):
        """Boxes from centre of base c (n,3), half sizes, height hz. No bottom face."""
        c = np.atleast_2d(np.asarray(c, float)); n = len(c); hx, hy, hz, yaw = [np.broadcast_to(np.asarray(a, float), n) for a in (hx, hy, hz, yaw)]
        ca, sa = np.cos(yaw), np.sin(yaw); q = np.array([(-1,-1),(1,-1),(1,1),(-1,1)])
        X = c[:, 0, None]+q[:, 0]*hx[:, None]*ca[:, None]-q[:, 1]*hy[:, None]*sa[:, None]; Y = c[:, 1, None]+q[:, 0]*hx[:, None]*sa[:, None]+q[:, 1]*hy[:, None]*ca[:, None]
        z0 = np.broadcast_to(c[:, 2, None], X.shape); z1 = z0+hz[:, None]; lo = np.stack([X, Y, z0], -1); hi = np.stack([X, Y, z1], -1)
        F = [np.stack([lo[:, i], lo[:, (i+1) % 4], hi[:, (i+1) % 4], hi[:, i]], 1) for i in range(4)]
        C = np.broadcast_to(np.asarray(C, float), (n, 3)); T = C if top is None else np.broadcast_to(np.asarray(top, float), (n, 3))
        for f in F: s.quads(f, C)
        s.quads(hi, T)
    def beams(s, a, b, w, C):
        """Square bars from a to b, width w."""
        a = np.asarray(a, float).reshape(-1, 3); b = np.asarray(b, float).reshape(-1, 3); w = np.broadcast_to(np.asarray(w, float), len(a))[:, None]/2
        d = b-a; d /= np.linalg.norm(d, axis=1, keepdims=True)+1e-9; u = np.cross(d, np.where(np.abs(d[:, 2:]) > .9, [[1., 0, 0]], [[0, 0, 1.]])); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(d, u); u = u*w; v = v*w
        q = [u+v, u-v, -u-v, -u+v]
        for i in range(4): s.quads(np.stack([a+q[i], a+q[(i+1) % 4], b+q[(i+1) % 4], b+q[i]], 1), C)
    def prism(s, xy, z0, h, C, top):
        """Extrude one simple outline and close it with a fan (fine for the small, near convex outlines used here)."""
        xy = np.asarray(xy, float); n = len(xy); nx = np.roll(xy, -1, 0); L = lambda p, z: np.c_[p, np.full(n, z)]
        s.quads(np.stack([L(xy, z0), L(nx, z0), L(nx, z0+h), L(xy, z0+h)], 1), C); c = np.tile(np.r_[xy.mean(0), z0+h], (n, 1))
        s.quads(np.stack([L(xy, z0+h), L(nx, z0+h), c, c], 1), top)
    def get(s): return np.concatenate(s.V), np.concatenate(s.C)
def grid(xs, ys): return np.meshgrid(xs, ys)           # shape (ny, nx)
def blobs(P, r, C, rng, squash=.85, n=6):
    """Tree and shrub blobs: low, lumpy domes as quads."""
    lon = np.linspace(0, 2*np.pi, n+1)[:-1]; lat = np.array([-.5, .15, .75, 1.35]); P = np.asarray(P, float); m = len(P)
    ring = np.stack([np.cos(lat)[:, None]*np.cos(lon), np.cos(lat)[:, None]*np.sin(lon), np.sin(lat)[:, None]*np.ones(n)], -1)
    V = P[:, None, None]+ring[None]*(np.asarray(r).reshape(-1, 1, 1, 1))*rng.uniform(.72, 1.22, (m, 4, n, 1))*np.array([1, 1, squash])
    nx = np.roll(V, -1, 2); Q = np.stack([V[:, :-1], nx[:, :-1], nx[:, 1:], V[:, 1:]], 3); sh = np.array([.6, .9, 1.15])[None, :, None, None]
    col = np.broadcast_to(np.asarray(C)[:, None, None]*sh, Q.shape[:3]+(3,)); return Q.reshape(-1, 4, 3), col.reshape(-1, 3)
# ---------------------------------------------------------------- 1 Great Wall
from scipy.interpolate import PchipInterpolator, CubicSpline
_wx = CubicSpline([-400,-200,0,150,330,500,660,820,1000,1200,1400,1620,1850,2100,2500],[90,50,33,30,44,92,150,126,20,-88,-70,90,290,380,300])
_wz = PchipInterpolator([-400,-200,0,110,240,400,520,660,820,1000,1150,1350,1600,1800,2100,2500],[128,140,143,139,146,172,206,190,226,286,266,322,420,398,500,520])
TOWERS = [-120, 104, 262, 520, 690, 836, 1004, 1190, 1352, 1604, 1840, 2100]
def wall_terrain(x, y, fine=True):
    wx = _wx(np.clip(y, -400, 2500)); wz = _wz(np.clip(y, -400, 2500)); sl = _wx(np.clip(y, -400, 2500), 1); d = np.abs(x-wx)/np.sqrt(1+sl*sl)
    n1 = fbm(x/420, y/420, 5, 3, True); n2 = fbm(x/130, y/130, 5, 9); q = np.maximum(d-7, 0)
    ridge = wz-9.5-q*(.40+.22*np.clip(n2, -1, 1))+ss(q, 5, 90)*(n1-.55)*60
    ridge = np.maximum(ridge, -900)
    mt = 40+330*np.clip(n1, 0, 1.2)**1.5+n2*45+230*ss(np.abs(x), 500, 2400)*fbm(x/900+7, y/900, 3, 21, True)+110*ss(y, 700, 2200)
    mt *= .28+.72*np.maximum(ss(np.abs(x-30), 170, 800), ss(y, 900, 2000)*ss(d, 60, 500))
    k = 40.; h = np.maximum(ridge, mt)+k/4*np.maximum(1-np.abs(ridge-mt)/k, 0)**2
    far = ss(y, 2100, 3000); h = h*(1-far)+(-60)*far          # the hills sink under the cloud sea
    for px, py, pr, ph in ((-900,1950,620,1010),(1150,2150,700,1080),(-2600,2350,900,1250),(3100,2300,1000,1180),(2050,1650,520,830),(-1900,1500,480,790)):   # snow ridge
        r = np.hypot((x-px)/1.25, y-py)/pr; h = np.maximum(h, ph*np.clip(1-r, 0, 1)**1.15*(.62+.55*n1)+n2*40*(r < 1.2)-80*np.clip(r-.6, 0, 1))
    e = np.maximum(ss(np.abs(x), 5200, 7000), ss(-y, 900, 1500)); return h*(1-e)-80*e, d
def wall_colour(x, y, h, d, g):
    n = fbm(x/60, y/60, 4, 31); n3 = fbm(x/14, y/14, 3, 40); a = mixc(lin(96,92,58), lin(74,86,46), ss(n, -.25, .35)); a = mixc(a, lin(134,116,82), .75*ss(n3+n*.5, .12, .6)); a = mixc(a, lin(128,112,88), .8*ss(g, .75, 1.5))
    a = mixc(a, lin(150,132,98), .7*np.exp(-(np.maximum(d-7, 0)/9)**2)); sn = ss(h+n*130, 455, 545)*(1-.45*ss(g, 1.2, 2.0)); return mixc(a, lin(236,241,248), sn)
def field(fx, fc, xs, ys, drop=None):
    X, Y = grid(xs, ys); H = fx(X, Y); d = None
    if isinstance(H, tuple): H, d = H
    gy, gx = np.gradient(H, ys, xs); g = np.hypot(gx, gy); C = fc(X, Y, H, d, g)
    if drop is not None: x0, x1, y0, y1 = drop; H = np.where((X > x0) & (X < x1) & (Y > y0) & (Y < y1), H-60, H)
    return X, Y, H, C
def great_wall():
    s = Soup(); rng = np.random.default_rng(4); st = lin(186,170,144); pv = lin(196,184,162); dk = lin(150,134,110)
    y = np.arange(-300, 2420, 3.); x = _wx(y); z = _wz(y); t = np.c_[_wx(y, 1), np.ones_like(y)]; t /= np.linalg.norm(t, axis=1, keepdims=True); nrm = np.c_[t[:, 1], -t[:, 0]]
    prof = [(-5.0,-14),(-4.1,1.0),(-3.4,1.0),(-3.4,0),(3.4,0),(3.4,1.0),(4.1,1.0),(5.0,-14)]
    L = [np.c_[x+nrm[:, 0]*u, y+nrm[:, 1]*u, z+v] for u, v in prof]
    for i in range(7):
        c = pv if i == 3 else st; j = rng.uniform(.86, 1.1, (len(y)-1, 1)); s.quads(np.stack([L[i][:-1], L[i][1:], L[i+1][1:], L[i+1][:-1]], 1), c*j*(np.array([1, .98, .95]) if i in (0, 6) else 1))
    # merlons with gaps on both sides
    arc = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; a = np.arange(0, arc[-1], 3.5); my = np.interp(a, arc, y); mx = _wx(my); mz = _wz(my); tx = _wx(my, 1); yw = np.arctan2(1, tx)
    for sd in (-1, 1):
        u = sd*3.75; nn = 1/np.sqrt(1+tx*tx); s.boxes(np.c_[mx+u*nn, my-u*tx*nn, mz+.9], 1.15, .42, 1.25, st*rng.uniform(.9, 1.1, (len(my), 1)), yw)
    for ty in TOWERS:                                      # square watchtowers: base, arched openings, crenellated roof line
        tx_, tz = float(_wx(ty)), float(_wz(ty)); a = np.arctan2(1, float(_wx(ty, 1))); ca, sa = np.cos(a), np.sin(a); w, dp, H = 9.2, 8.2, 13.5
        s.boxes([[tx_, ty, tz-16]], w+.5, dp+.5, 17.5, st*.97, a); s.boxes([[tx_, ty, tz+1.5]], w, dp, H-1.5, st*1.02, a, top=pv); s.boxes([[tx_, ty, tz+H-1.4]], w+.35, dp+.35, .6, dk, a)
        for sd in range(4):
            L_, D_ = (w, dp) if sd % 2 == 0 else (dp, w); b = a+sd*np.pi/2; cb, sb = np.cos(b), np.sin(b)
            q = np.linspace(-L_+.6, L_-.6, 7 if sd % 2 == 0 else 6); s.boxes(np.c_[tx_+cb*q+sb*(D_-.3), ty+sb*q-cb*(D_-.3), np.full(len(q), tz+H)], .95, .35, 1.9, st, b)
            for q in np.linspace(-L_*.6, L_*.6, 3):        # openings: a dark slot with a rounded head
                m = np.linspace(0, np.pi, 7); pts = np.r_[[(-.95, 0)], np.c_[-np.cos(m)*.95, 2.0+np.sin(m)*.95], [(.95, 0)]]; o = D_+.03
                P_ = np.array([[tx_+cb*(q+u)+sb*o, ty+sb*(q+u)-cb*o, tz+5.2+v] for u, v in pts]); c = P_.mean(0)
                s.quads(np.stack([P_[:-1], P_[1:], np.tile(c, (len(P_)-1, 1)), np.tile(c, (len(P_)-1, 1))], 1), lin(42,36,30)); s.quads([[P_[0], P_[-1], c, c]], lin(42,36,30))
    n = 9000; by = rng.uniform(-60, 900, n); bx = _wx(by)+rng.choice([-1, 1], n)*(9+rng.exponential(70, n)); bh, _ = wall_terrain(bx, by); m = fbm(bx/60, by/60, 4, 31) > -.12; bx, by, bh = bx[m], by[m], bh[m]
    r = rng.uniform(1.0, 2.7, len(bx)); c = mixc(lin(70,80,40), lin(104,92,56), rng.random(len(bx))); V, C_ = blobs(np.c_[bx, by, bh+r*.3], r, c*rng.uniform(.75, 1.1, (len(bx), 1)), rng); s.quads(V, C_)
    f1 = field(wall_terrain, wall_colour, np.arange(-420, 700, 6.), np.arange(-200, 1500, 6.)); f2 = field(wall_terrain, wall_colour, np.arange(-7000, 7001, 32.), np.arange(-1500, 3200, 32.), (-380, 660, -160, 1460))
    return s.get(), [f1, f2]
# ---------------------------------------------------------------- 2 Giza. E,N metres from the centre of the middle pyramid
GP0 = np.array([166., -995.]); _b = np.radians(318.); GF = np.array([np.sin(_b), np.cos(_b)]); GR = np.array([np.cos(_b), -np.sin(_b)]); GZ = 62.
def g2l(E, N): d = np.stack([np.asarray(E, float), np.asarray(N, float)], -1)-GP0; return d@GR, d@GF
def giza_terrain(x, y, coast=True):
    n = fbm(x/700, y/700, 4, 5); n2 = fbm(x/160+.3*n, y/90, 4, 12); far = ss(np.hypot(x-300, y-900), 900, 2600)
    h = GZ+far*(26*n+13*np.abs(n2)+30*fbm(x/1500, y/1500, 2, 15))+n2*2.0
    e = np.maximum(ss(y+300*n, 3100, 3500)*coast, np.maximum(ss(-y, 2600, 3600), ss(np.abs(x), 6000, 8000))); return h*(1-e)-50*e
def giza_colour(x, y, h, d, g):
    n = fbm(x/220, y/220, 5, 25); n3 = fbm(x/26, y/26, 3, 26); a = mixc(lin(204,170,122), lin(178,142,98), ss(n, -.3, .45)); a = mixc(a, lin(216,186,140), .35*ss(n3, .0, .7)); return mixc(a, lin(168,150,96), ss(-h, -12, 6))
def pyramid(s, E, N, base, height, courses, col, rng, z=GZ, cap=0., seg=8., rough=.34, stepped=0):
    hb = base/2; dz = height/courses; ax = np.array([1., 0]); 
    for k in range(courses):
        r0 = hb*(1-k/courses); r1 = hb*(1-(k+1)/courses); z0 = z-1+k*dz if k == 0 else z+k*dz; z1 = z+(k+1)*dz; smooth = cap > 0 and k > courses*(1-cap); n = max(int(2*r0/seg), 1); c0 = col*rng.uniform(.86, 1.1); 
        if smooth: c0 = lin(226,206,170)*rng.uniform(.97, 1.03)
        for q in range(4):
            a = q*np.pi/2; ca, sa = np.cos(a), np.sin(a); u = np.linspace(-r0, r0, n+1); j = rng.uniform(-rough, rough, n) if not smooth else np.zeros(n); f = -(r0+j) if not smooth else np.full(n, -r0); b = np.full(n, -r1+(rough if not smooth else 0)); f1 = f if not smooth else b
            def P_(U, V, Z): X, Y = g2l(E+U*ca-V*sa, N+U*sa+V*ca); return np.stack([X, Y, np.broadcast_to(Z, X.shape)], -1)
            c = c0*rng.uniform(.88, 1.1, (n, 1)); s.quads(np.stack([P_(u[:-1], f, z0), P_(u[1:], f, z0), P_(u[1:], f1, z1), P_(u[:-1], f1, z1)], 1), c)
            if not smooth: s.quads(np.stack([P_(u[:-1], f, z1), P_(u[1:], f, z1), P_(u[1:], b, z1), P_(u[:-1], b, z1)], 1), c*1.04)
    X, Y = g2l(np.array([E-r1, E+r1, E+r1, E-r1]), np.array([N-r1, N-r1, N+r1, N+r1])); s.quads([np.c_[X, Y, np.full(4, z+height)]], col)
def outlines(name):
    f = LOCAL+name+'.json'
    if os.path.exists(f): return json.load(open(f))
    D = json.load(open(OV+'ov_'+name+'.geojson'))['features']; out = []
    for x in D:
        if x['geometry']['type'] != 'Polygon': continue
        p = x['properties']; n = p.get('names') or {}; n = n.get('primary') if isinstance(n, dict) else n; n = n or ''; out.append(dict(skip=(bool(n) if name == 'eiffel' else any(w in n for w in ('ول', 'رم', 'yramid', 'otel', 'Inn'))), h=p.get('height'), c=[[round(a, 7), round(b, 7)] for a, b in x['geometry']['coordinates'][0]]))
    os.makedirs(LOCAL, exist_ok=True); json.dump(out, open(f, 'w')); return out
def giza():
    s = Soup(); rng = np.random.default_rng(8); sd = lin(206,172,122)
    pyramid(s, 328, 343, 230, 138.8, 62, sd, rng); pyramid(s, 0, 0, 215, 143, 62, lin(204,168,118), rng, cap=.22); pyramid(s, -241, -398, 105, 66, 34, lin(200,164,116), rng, seg=6)
    pyramid(s, -241, -500, 44, 28.5, 15, sd, rng, seg=4, rough=.25); pyramid(s, -289, -499, 37, 23, 9, sd*.96, rng, seg=4, rough=.3); pyramid(s, -337, -500, 37, 23, 9, sd*.98, rng, seg=4, rough=.3)
    for o in outlines('giza'):                             # low stone tomb blocks and temple walls only: no town, no Sphinx, no hotels
        c = np.array(o['c'])[:-1]; E = (c[:, 0]-31.1308)*96490; N = (c[:, 1]-29.9761)*110850; e, n = E.mean(), N.mean()
        if e > 520 or n < -330 or o['skip'] or len(c) > 24: continue
        ar = .5*abs(np.dot(E, np.roll(N, 1))-np.dot(N, np.roll(E, 1)))
        if ar < 40 or ar > 6000: continue
        X, Y = g2l(E, N); s.prism(np.c_[X, Y], GZ-2, 2+min(5.5, 1.5+ar**.5*.1), sd*rng.uniform(.78, .95), sd*rng.uniform(.92, 1.05))
    return s.get(), [field(giza_terrain, giza_colour, np.arange(-1000, 1800, 14.), np.arange(-900, 2100, 14.)), field(giza_terrain, giza_colour, np.arange(-8000, 8001, 60.), np.arange(-3600, 3900, 60.), (-940, 1740, -840, 2040))+(27.2, 99.), field(lambda x, y: giza_terrain(x, y, False), giza_colour, np.arange(-10000, 10001, 80.), np.arange(-3600, 15001, 80.), (-920, 1720, -820, 2020))+(0., 27.2)]
# ---------------------------------------------------------------- 3 Paris. Tower centre at 0,0; the lawn lies behind (y < 0)
PZ = 18.
def paris_terrain(x, y):
    n = fbm(x/500, y/500, 3, 51); h = PZ+4*n*ss(np.hypot(x, y+300), 700, 1400); riv = ss(np.abs(y-245-.00012*x*x), 78, 66); h = h*(1-riv)-14*riv
    hill = 26*ss(y, 330, 560)*ss(np.abs(x), 900, 200); h = h+hill*(1-riv)
    e = np.maximum(ss(y+160*n+.05*np.abs(x), 780, 1000), np.maximum(ss(-y+120*n+.05*np.abs(x), 880, 1080), ss(np.abs(x), 3300, 4300))); return h*(1-e)-40*e
def paris_colour(x, y, h, d, g):
    n = fbm(x/30, y/30, 4, 61); a = mixc(lin(186,174,150), lin(150,146,128), ss(n, -.3, .3)); ax = np.abs(x); L = ss(-y, 66, 72)*ss(-y, 900, 880)
    m = fbm(x/9, y/9, 3, 62); grass = mixc(lin(104,138,58), lin(126,152,70), ss(m, -.3, .3)); a = mixc(a, lin(204,186,150), L*ss(ax, 124, 122)); a = mixc(a, grass, L*ss(ax, 39, 38.5)*np.where((np.mod(-y-70, 210) > 13), 1., 0)); a = mixc(a, grass*.86, L*ss(ax, 56, 57)*ss(ax, 112, 110)); a = mixc(a, lin(206,188,150), .9*ss(np.hypot(x, y), 96, 92)); a = mixc(a, lin(104,132,60), .9*ss(y, 330, 345)*ss(ax, 66, 64)*ss(y, 620, 600))
    return a
_wz_ = np.array([0,10,20,30,40,50,57.6,70,85,100,115.7,135,155,175,200,230,276,300]); _wv = np.array([62.5,57.4,52.8,48.6,44.7,41.0,38.2,33.6,28.9,24.6,20.6,17.2,14.4,12.2,9.9,7.6,5.0,3.4])
tw = PchipInterpolator(_wz_, _wv); tl = PchipInterpolator([0,30,57.6,90,115.7,150,185,200,300],[25,20.5,17,13,10.6,8.9,9.4,9.9,9.9])
def eiffel(s):
    c = lin(112,84,58); rng = np.random.default_rng(2); O = np.array([0, 0, PZ])
    def panel(a0, b0, a1, b1, w, sub=2):                   # one braced panel between two chords: crossed diagonals plus a rail, repeated
        a0, b0, a1, b1 = [np.asarray(q, float) for q in (a0, b0, a1, b1)]; A = []; Bb = []; 
        for i in range(sub):
            for j in range(sub):
                P_ = lambda u, v: (a0*(1-u)+b0*u)*(1-v)+(a1*(1-u)+b1*u)*v; u0, u1, v0, v1 = i/sub, (i+1)/sub, j/sub, (j+1)/sub
                A += [P_(u0, v0), P_(u1, v0)]; Bb += [P_(u1, v1), P_(u0, v1)]
        s.beams(np.array(A)+O, np.array(Bb)+O, w*.72, c); s.beams([a0+O], [b0+O], w, c)
    Z = [0,11,22,32.5,42.5,54]; Z2 = [60,71,81.5,91.5,101,111]; Z3 = [119,128,137,146,155,164,173,182,191]
    for seg in (Z, Z2, Z3):
        for z0, z1 in zip(seg[:-1], seg[1:]):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    def cr(i, j, z): w = float(tw(z)); l = min(float(tl(z)), w); return np.array([sx*(w-(l if i else 0)), sy*(w-(l if j else 0)), z])
                    bw = np.interp(z0, [0, 57, 116, 190], [1.9, 1.35, .95, .7]); q = [(0, 0), (1, 0), (1, 1), (0, 1)]
                    for a, b in zip(q, q[1:]+q[:1]):
                        panel(cr(*a, z0), cr(*b, z0), cr(*a, z1), cr(*b, z1), bw*.62, 3 if z0 < 57 else 2); s.beams([cr(*a, z0)+O], [cr(*a, z1)+O], bw, c)
    z = np.linspace(191, 274, 14)
    for z0, z1 in zip(z[:-1], z[1:]):
        w0, w1 = float(tw(z0)), float(tw(z1)); q0 = np.array([(-w0,-w0,z0),(w0,-w0,z0),(w0,w0,z0),(-w0,w0,z0)]); q1 = np.array([(-w1,-w1,z1),(w1,-w1,z1),(w1,w1,z1),(-w1,w1,z1)])
        for i in range(4): panel(q0[i], q0[(i+1) % 4], q1[i], q1[(i+1) % 4], .62, 2); s.beams([q0[i]+O], [q1[i]+O], 1.0, c)
    def ring(z, h, o, i, col): 
        for k in range(4):
            a = k*np.pi/2; ca, sa = np.cos(a), np.sin(a); m = (o+i)/2; s.boxes([[m*sa, -m*ca, z+PZ]], o, (o-i)/2, h, col, a)
        # underside
        for k in range(4):
            a = k*np.pi/2; ca, sa = np.cos(a), np.sin(a); R2 = lambda u, v: [u*ca+v*sa, u*sa-v*ca, z+PZ]; s.quads([[R2(-o, o), R2(o, o), R2(i, i), R2(-i, i)]], np.asarray(col)*.8)
    ring(54, 2.2, 39.5, 14, c*.9); ring(56.2, 4.6, 37.6, 14, c*1.1); ring(60.8, 1.0, 39.0, 15, c); ring(111, 2, 22.4, 5, c*.9); ring(113, 4.2, 21, 5, c*1.1); ring(117.2, .9, 22.4, 6, c); ring(274, 2, 8.6, 0.1, c*.9); ring(276, 4.5, 7.4, .1, c*1.1)
    s.boxes([[0, 0, PZ+280.5]], 4.2, 4.2, 9, c); s.boxes([[0, 0, PZ+289.5]], 2.4, 2.4, 7, c); s.beams([[0, 0, PZ+296]], [[0, 0, PZ+326]], 1.5, c)
    for k in range(4):                                     # the great arches between the legs, band of two ribs with repeated struts, and the frieze above
        a = k*np.pi/2; ca, sa = np.cos(a), np.sin(a); th = np.linspace(.10, np.pi-.10, 37)
        def pt(r, th): u = r*np.cos(th); zz = 5.5+r*np.sin(th); v = tw(np.clip(zz, 0, 60))-.8; return np.stack([u*ca+v*sa, u*sa-v*ca, zz+PZ], -1)
        o, i = pt(41.5, th), pt(37.6, th)
        for r, w in ((o, 1.3), (i, 1.6)): s.beams(r[:-1], r[1:], w, c*1.05)
        s.beams(o[:-1], i[1:], .55, c); s.beams(i[:-1], o[1:], .55, c); s.beams(o, i, .6, c)
        u = np.linspace(-37, 37, 34)
        def fz(z, u=u): v = np.full_like(u, float(tw(z))); return np.stack([u*ca+v*sa, u*sa-v*ca, np.full_like(u, z+PZ)], -1)
        lo, hi = fz(48.), fz(54.); s.beams(lo[:-1], hi[1:], .5, c); s.beams(hi[:-1], lo[1:], .5, c); s.beams(lo[:1], lo[-1:], 1.2, c)
    for sx in (-1, 1):
        for sy in (-1, 1): s.boxes([[sx*50, sy*50, PZ-3]], 14.5, 14.5, 6.5, lin(196,178,146))
def paris():
    s = Soup(); rng = np.random.default_rng(6); eiffel(s); wall = lin(214,196,164); roof = lin(120,126,138); q = np.sqrt(.5); keep = []
    def house(xy, h): 
        xy = np.asarray(xy, float); m = xy.mean(0); f = rng.uniform(.9, 1.06); n = len(xy); nx = np.roll(xy, -1, 0); L = lambda p, z: np.c_[p, np.full(n, z)]
        s.quads(np.stack([L(xy, PZ-6), L(nx, PZ-6), L(nx, PZ+h), L(xy, PZ+h)], 1), wall*f); i = m+(xy-m)*(1-3.2/max(np.sqrt(((xy-m)**2).sum(1).mean()), 5)); j = np.roll(i, -1, 0); r = roof*rng.uniform(.82, 1.12); s.quads(np.stack([L(xy, PZ+h), L(nx, PZ+h), L(j, PZ+h+3.6), L(i, PZ+h+3.6)], 1), r); c = np.tile(np.r_[m, PZ+h+4.2], (n, 1)); s.quads(np.stack([L(i, PZ+h+3.6), L(j, PZ+h+3.6), c, c], 1), r*1.12)
    for o in outlines('eiffel'):
        c = np.array(o['c'])[:-1]; E = (c[:, 0]-2.29448)*73380; N = (c[:, 1]-48.85829)*111200; X = (E+N)*q; Y = (N-E)*q; x, y = X.mean(), Y.mean(); ar = .5*abs(np.dot(X, np.roll(Y, 1))-np.dot(Y, np.roll(X, 1)))
        if o['skip'] or np.hypot(x, y) < 130 or (abs(x) < 128 and y < 150) or 140 < y < 350 or ar < 220 or y < -1000: continue
        keep.append((x, y, np.sqrt(ar)/2+8)); h = o['h'] or 0; house(np.c_[X, Y], np.clip(h if h > 9 else rng.uniform(17, 23), 12, 26))
    kp = np.array(keep)
    for by in np.arange(-1040, 900, 54.):                  # plain blocks: broken rows, mixed lengths, a few gaps
        x0 = -3500+rng.uniform(0, 80)
        while x0 < 3500:
            w = rng.uniform(17, 46); gap = rng.choice([4, 9, 15, 26], p=[.35, .3, .25, .1]); bx = x0+w; x0 += 2*w+gap; tilt = .22*np.sin(bx/610+by/480)+rng.uniform(-.05, .05); y = by+rng.uniform(-8, 8)+90*np.sin(bx/700+1.)*ss(np.abs(bx), 150, 500); x = bx
            if (abs(x)-w < 128 and y < 170) or 140 < y-.00012*x*x < 350 or (abs(x)-w < 145 and y < 660) or np.any(np.hypot(kp[:, 0]-x, kp[:, 1]-y) < kp[:, 2]+w*.8) or rng.random() < .10: continue
            l = rng.uniform(12, 21); c_, s_ = np.cos(tilt), np.sin(tilt); house([(x+u*c_-v*s_, y+u*s_+v*c_) for u, v in ((-w, -l), (w, -l), (w, l), (-w, l))], rng.uniform(14, 24))
    P_ = []                                                # clipped tree rows beside the lawn, looser trees behind and on the far bank
    for row, st in ((62, 9.5), (74, 9.5), (88, 10), (101, 10), (114, 11)):
        for sd in (-1, 1): yy = np.arange(-880, -112, st); P_.append(np.c_[np.full(len(yy), sd*row)+rng.uniform(-1.5, 1.5, len(yy)), yy+rng.uniform(-2, 2, len(yy)), np.full(len(yy), PZ+7.)])
    n = 420; x = rng.uniform(-900, 900, n); y = rng.choice([158, 336], n)+rng.uniform(-6, 6, n)+.00012*x*x; P_.append(np.c_[x, y, np.full(n, PZ+7)][np.abs(x) > 40]); n = 260; x = rng.uniform(70, 170, n)*rng.choice([-1, 1], n); y = rng.uniform(360, 640, n); P_.append(np.c_[x, y, paris_terrain(x, y)+6])
    P_ = np.concatenate(P_); c = mixc(lin(92,120,48), lin(120,134,62), rng.random(len(P_))); V, C_ = blobs(P_, rng.uniform(4.2, 5.8, len(P_)), c, rng, 1.0, 7); s.quads(V, C_)
    return s.get(), [field(paris_terrain, paris_colour, np.arange(-200, 201, 4.), np.arange(-920, 700, 4.)), field(paris_terrain, paris_colour, np.arange(-4400, 4401, 36.), np.arange(-1500, 1100, 24.), (-180, 180, -900, 680))]
# ---------------------------------------------------------------- 4 Grand Canyon and the dark plateau
_t = np.linspace(31.3, 33.6, 60); _cp = np.array([local(A_CANYON, t)[:2] for t in _t]); RIM = 432.
_off = CubicSpline([-2600,-1200,-700,-350,0,250,500,800,1100,1450,1900,2500,4100],[220,70,125,50,115,52,128,48,96,40,84,50,60])
_sl = (_cp[-1, 0]-_cp[-12, 0])/(_cp[-1, 1]-_cp[-12, 1])
def river(y): return np.interp(y, _cp[:, 1], _cp[:, 0])+_sl*np.clip(y-_cp[-1, 1], 0, 2600)+_off(np.clip(y, -2500, 4000))
_ry = np.arange(-2600, 4100, 10.); _rx = np.convolve(np.pad(river(_ry), 12, 'edge'), np.ones(25)/25, 'valid'); _rs = np.gradient(_rx, _ry)
_tr = np.array([0,.018,.032,.15,.19,.36,.44,.465,.55,.572,.64,.662,.72,.742,.83,.862,.93,.95,1.0]); _th = np.array([-9,-7,2,118,130,152,182,240,258,288,298,324,334,362,376,414,422,431,434.])
def canyon_terrain(x, y):
    yc = np.clip(y, -2600, 4090); d = np.abs(x-np.interp(yc, _ry, _rx))/np.sqrt(1+np.interp(yc, _ry, _rs)**2); n = fbm(x/520+3, y/520, 5, 71); r = fbm(x/300, y/300, 4, 77, True); n3 = fbm(x/70, y/70, 4, 79)
    g = ss(d, 60, 330); raw = (d+g*(420*n-330*(r-.55)+36*n3))/790; raw = np.where(d < 330, np.maximum(raw, .16*ss(d, 26, 120)), raw); raw = np.minimum(raw, .02+d/330); raw = raw+.006*n3*(d < 60); h = np.interp(np.clip(raw, 0, 1), _tr, _th)+n3*4*ss(d, 40, 120)
    p = 23.; z = h/p+.25*n; fr_ = z-np.floor(z); h = h+(np.floor(z)+ss(fr_, .30, .62)-z)*p*.8*ss(h, 135, 170)*ss(h, 430, 415)      # ledges
    pl = ss(raw, .95, 1.3); h = h+pl*(16*n+6)
    e = np.maximum(ss(-y+260*n, 1350, 1750), np.maximum(ss(np.abs(x), 7000, 8500), ss(y, 7500, 9000))); return h*(1-e)-60*e, raw
_ch = np.array([-10,3,60,118,140,165,196,240,262,290,300,324,336,362,380,414,430,436,460.])
_cc = np.array([lin(*c) for c in [(96,84,74),(104,84,76),(92,74,74),(112,88,80),(156,146,112),(168,152,116),(206,170,126),(196,104,72),(184,88,60),(214,132,92),(172,84,60),(222,146,100),(176,86,62),(214,126,88),(224,176,128),(242,222,184),(226,208,172),(132,126,88),(112,108,72)]])
def canyon_colour(x, y, h, raw, g):
    n = fbm(x/90, y/90, 4, 81); q = h+4*n; c = np.stack([np.interp(q, _ch, _cc[:, i]) for i in range(3)], -1); b = 1+.17*np.tanh(2.5*np.sin(q*.55))*ss(h, 120, 160)+.12*np.sin(q*.23+1)+.10*n; c = c*b[..., None]; pl = ss(h, 428, 440); return mixc(c, mixc(lin(120,104,74), lin(86,88,56), ss(n, -.2, .3)), pl)
def canyon():
    return None, [field(canyon_terrain, canyon_colour, np.arange(-1250, 1400, 6.5), np.arange(-1300, 2300, 6.5)), field(canyon_terrain, canyon_colour, np.arange(-8500, 8501, 45.), np.arange(-1800, 9000, 45.), (-1200, 1350, -1250, 2250))]
SETS = dict(wall=(great_wall, A_WALL, 22.0, 26.35), giza=(giza, A_GIZA, 25.0, 28.6), paris=(paris, A_TOWER, 27.9, 31.25), canyon=(canyon, A_CANYON, 30.55, 35.0))   # builder, anchor, first and last time in the scene
def clearance():
    for nme, f, A, a, b in (('wall', wall_terrain, A_WALL, 22, 26.0), ('giza', giza_terrain, A_GIZA, 25.6, 28.2), ('paris', paris_terrain, A_TOWER, 28.2, 31), ('canyon', canyon_terrain, A_CANYON, 31, 34.1)):
        for t in np.arange(a, b, .125):
            p = local(A, t); h = f(np.array([p[0]]), np.array([p[1]])); h = h[0] if isinstance(h, tuple) else h; print('%s %.3f alt %.0f ground %.0f clear %.0f' % (nme, t, height(t), h[0], height(t)-h[0]))
if __name__ == '__main__': clearance()
