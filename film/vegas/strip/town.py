"""The city as arrays: ground, towers with real windows, low buildings, houses, light on the ground. All from the prepared open data in data/.
Everything is made from fixed seeds, so every machine gets the same city. Frame of reference: the squared-up plan of the church, metres, like the church scene."""
import collections, math, os
import numpy as np, cv2, numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, 'data')+'/'; CACHE = os.path.join(HERE, 'cache')+'/'; os.makedirs(CACHE, exist_ok=True)
_x = np.load(os.path.join(HERE, '..', 'data', 'map_to_plan.npz')); R_, t_ = _x['R'], _x['t']; TURN = math.atan2(R_[1, 0], R_[0, 0])
to_plan = lambda p: np.asarray(p, float)@R_.T+t_
to_map = lambda p: (np.asarray(p, float)-t_)@R_
drop = lambda x, y: (np.square(x)+np.square(y))/(2*7.3e6)           # curve of the Earth, with the usual bending of light
LAND = np.load(DATA+'land.npz'); GX0, GY0, GX1, GY1, GM = LAND['box']; G5 = LAND['g'].astype('f4')/50; MZ = LAND['m'].astype('f4')/8; MB = LAND['mbox']; WIDE = (GX0, GY0, GX1, GY1)
def _beds():
    """The scan has no ground under water, so the filled ground is pressed down below each lake."""
    d = np.load(DATA+'lakes.npz'); v = d['v']; m = np.full(G5.shape, np.nan, 'f4')
    for t in d['t']: cv2.fillConvexPoly(m, np.round(np.c_[(v[t, 0]-GX0)/GM-.5, (GY1-v[t, 1])/GM-.5]*16).astype(np.int32), float(v[t, 2].min()-1.2), shift=4)
    k = np.isfinite(m); G5[k] = np.minimum(G5[k], m[k])
_beds()
def bil(A, x0, y1, mx, my, x, y): return cv2.remap(A, np.atleast_2d(((x-x0)/mx-.5).astype('f4')), np.atleast_2d(((y1-y)/my-.5).astype('f4')), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def ground(x, y):
    """Height of the ground at map metres x, y: the lidar near the flight, the 3DEP survey beyond, joined softly."""
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8'); sh = x.shape; x, y = x.reshape(-1), y.reshape(-1); o = np.empty(len(x), 'f4')
    for i in range(0, len(x), 30000):
        a, b = x[i:i+30000], y[i:i+30000]; far = bil(MZ, MB[0], MB[3], 50., (MB[3]-MB[1])/MZ.shape[0], a, b)[0]; near = bil(G5, GX0, GY1, GM, GM, a, b)[0]
        e = np.minimum(np.minimum(a-GX0, GX1-a), np.minimum(b-GY0, GY1-b)); k = np.clip(e/250, 0, 1); o[i:i+30000] = far*(1-k)+near*k
    return o.reshape(sh)
def path_points():
    import path as P; return np.array([to_map(P.cam(t)['pos'][:2]) for t in np.arange(33.9, 41.9, .1)])
def dist_path(p, PP=None):
    PP = path_points() if PP is None else PP; from scipy.spatial import cKDTree; return cKDTree(PP).query(np.asarray(p, float).reshape(-1, 2))[0]
# ---- how the tall buildings look. x, y on the map, wall colour, kind of front, bay and floor in metres, glass tint, share of lit rooms, wash light (colour, strength), crown light
# kinds: 0 single windows in a wall, 1 glass front with thin frames, 2 balconies, 3 windows between tall piers
CREAM, WHITE, SAND, GRAY, ROSE = (.52, .43, .31), (.56, .54, .50), (.42, .33, .24), (.30, .30, .31), (.46, .33, .26); WW, WN, WC = (1., .70, .40), (1., .84, .64), (.86, .93, 1.)
LOOK = [(6399, -2327, CREAM, 0, 4.2, 3.2, (.5, .5, .5), .34, WW, .75, 1.), (6669, -1727, (.10, .065, .045), 1, 3.6, 3.15, (.42, .27, .16), .36, WW, .0, .7), (6602, -2032, (.10, .065, .045), 1, 3.6, 3.15, (.42, .27, .16), .36, WW, .0, .7),
 (5652, -3900, (.27, .29, .32), 2, 4.4, 3.1, (.42, .50, .60), .33, WN, .0, .3), (5833, -3861, (.27, .29, .32), 2, 4.4, 3.1, (.42, .50, .60), .33, WN, .0, .3), (6339, -4014, (.24, .27, .32), 1, 3.4, 3.2, (.36, .46, .60), .30, WC, .0, .4),
 (5553, -4193, (.31, .32, .34), 1, 3.4, 3.3, (.46, .52, .56), .34, WN, .0, .35), (5610, -4080, (.31, .32, .34), 1, 3.4, 3.3, (.46, .52, .56), .34, WN, .0, .35), (5470, -4090, (.32, .32, .33), 1, 3.2, 3.2, (.44, .48, .52), .3, WN, .0, .3),
 (5813, -4305, (.29, .31, .34), 1, 3.2, 3.6, (.40, .47, .55), .26, WC, .0, .5), (5808, -4169, (.34, .30, .16), 1, 3.6, 3.2, (.56, .54, .38), .28, WN, .0, .2), (5751, -4169, (.34, .30, .16), 1, 3.6, 3.2, (.56, .54, .38), .28, WN, .0, .2),
 (6260, -4723, (.40, .46, .42), 3, 3.9, 2.95, (.30, .42, .38), .20, WN, .42, .3), (6273, -4165, WHITE, 0, 3.8, 3., (.5, .5, .5), .34, WN, .5, .6), (6509, -4158, WHITE, 1, 3.6, 3.1, (.44, .52, .56), .3, WN, .25, .5), (6507, -4234, WHITE, 1, 3.6, 3.1, (.44, .52, .56), .3, WN, .25, .5), (6493, -4317, WHITE, 1, 3.6, 3.1, (.44, .52, .56), .3, WN, .25, .5),
 (6290, -2600, CREAM, 3, 4.2, 3.1, (.5, .5, .5), .33, WW, .85, 1.1), (6171, -2350, ROSE, 0, 4., 2.9, (.5, .5, .5), .34, WW, .6, 1.), (6060, -2830, WHITE, 0, 3.9, 2.9, (.5, .5, .5), .34, (.26, .42, 1.), .55, .8), (6060, -3090, WHITE, 0, 3.9, 2.9, (.5, .5, .5), .34, (1., .42, .40), .45, 1.),
 (5579, -3149, WHITE, 3, 4.6, 3.2, (.46, .5, .5), .34, WN, .9, 1.3), (5718, -3305, WHITE, 3, 4.6, 3.2, (.46, .5, .5), .34, WN, .9, 1.3), (5574, -3294, WHITE, 3, 4.6, 3.2, (.46, .5, .5), .34, WN, .9, 1.3), (5705, -3073, WHITE, 0, 4.2, 3., (.46, .5, .5), .34, WN, .7, 1.), (5606, -3535, CREAM, 0, 4.4, 3.2, (.5, .5, .5), .34, WW, .85, 1.2), (5538, -3776, CREAM, 0, 4.4, 3.2, (.5, .5, .5), .34, WW, .85, 1.2),
 (6157, -3607, CREAM, 3, 4.2, 2.95, (.5, .5, .5), .35, WW, .9, 1.4), (6088, -3872, SAND, 0, 3.9, 2.9, (.5, .5, .5), .34, (.62, .34, 1.), .5, 0.), (5655, -4467, WHITE, 3, 4.1, 2.9, (.5, .5, .5), .34, WN, .85, 1.1), (5700, -4790, (.40, .22, .15), 3, 3.6, 3.1, (.5, .5, .5), .33, WW, .55, 1.1), (5760, -4870, (.30, .33, .36), 3, 3.6, 3.1, (.5, .5, .5), .33, WN, .55, 1.1),
 (5650, -5150, WHITE, 0, 4., 2.8, (.5, .5, .5), .34, WN, .55, .9), (6080, -4640, CREAM, 0, 4., 2.9, (.5, .5, .5), .34, WW, .5, .8), (4710, -3194, (.12, .05, .06), 1, 3.5, 3., (.44, .24, .26), .33, (1., .12, .16), .55, .9), (3611, -3420, WHITE, 2, 4.2, 3., (.46, .5, .54), .3, WN, .2, .5), (6200, -4400, SAND, 0, 4., 2.9, (.5, .5, .5), .3, WW, .3, .5)]
WASH = [WW, WN, WC, (.26, .42, 1.), (1., .42, .40), (.62, .34, 1.), (.22, 1., .46), (1., .12, .16)]
def washed(c, s): return float(int(np.argmin([sum(abs(a-b) for a, b in zip(c, w)) for w in WASH]))+min(max(s, 0.), .99))      # colour number and strength in one value
def look(x, y, h, seed):
    d = [math.hypot(x-l[0], y-l[1]) for l in LOOK]; i = int(np.argmin(d))
    if d[i] < 95: return LOOK[i]
    r = np.random.default_rng(seed+77); c = (CREAM, WHITE, SAND, GRAY, ROSE)[r.integers(5)]; k = int(r.choice(4, p=(.5, .16, .18, .16))) if h > 30 else int(r.choice(3, p=(.62, .10, .28)))
    return (x, y, tuple(np.array(c)*r.uniform(.75, 1.05)), k, r.uniform(3.6, 4.6), r.uniform(2.85, 3.2), (.46, .5, .52), r.uniform(.24, .4), (WW, WN, WC)[r.choice(3, p=(.45, .4, .15))], float(r.choice([0., .25, .5], p=(.45, .35, .2))), r.uniform(.2, .9))
class Soup:
    """Quads and triangles with one material number and one row of numbers a face."""
    def __init__(s): s.V, s.F, s.M, s.UV, s.A, s.C, s.n = [], [], [], [], [], [], 0
    def quads(s, V, mat, uv, a, col):
        """V: n, 4, 3 corners, counter clockwise from outside. uv: n, 4, 2. a: n, 4 numbers. col: n, 3."""
        n = len(V)
        if not n: return
        s.V.append(np.asarray(V, 'f4').reshape(-1, 3)); s.F.append(np.arange(4*n, dtype='i4').reshape(n, 4)+s.n); s.n += 4*n; s.M.append(np.broadcast_to(np.asarray(mat, 'i4'), (n,)).copy()); s.UV.append(np.broadcast_to(np.asarray(uv, 'f4'), (n, 4, 2)).copy()); s.A.append(np.broadcast_to(np.asarray(a, 'f4'), (n, 4)).copy()); s.C.append(np.broadcast_to(np.asarray(col, 'f4'), (n, 3)).copy())
    def tris(s, V, mat, a, col): V = np.asarray(V, 'f4').reshape(-1, 3, 3); s.quads(np.concatenate([V, V[:, 2:]], 1), mat, np.concatenate([V, V[:, 2:]], 1)[..., :2], a, col)
    def out(s): return dict(V=np.concatenate(s.V), M=np.concatenate(s.M), UV=np.concatenate(s.UV), A=np.concatenate(s.A), C=np.concatenate(s.C))
class Pile:
    """Rows collected block by block and turned into faces together, which is a hundred times faster."""
    def __init__(s): s.r = {}
    def add(s, k, *a): s.r.setdefault(k, []).append(a)
    def join(s, k):
        q = s.r.get(k, []); return [np.concatenate([np.asarray(x[i], 'f8') for x in q]) for i in range(len(q[0]))] if q else None
def rep(a, n): return np.tile(np.asarray(a, 'f8'), (n, 1))
@nb.njit(cache=True)
def _weld(K, V, T):
    n = len(K); size = 1
    while size < n*2: size *= 2
    tab = np.full(size, -1, np.int32); F = np.empty(n, np.int32); G = np.empty(n, np.int32); m = 0
    for i in range(n):
        a, b, c = K[i, 0], K[i, 1], K[i, 2]; h = ((a*73856093) ^ (b*19349663) ^ (c*83492791)) & (size-1); g = T[i//4]
        while True:
            j = tab[h]
            if j < 0: tab[h] = m; V[m] = V[i]; K[m] = K[i]; G[m] = g; F[i] = m; m += 1; break
            if G[j] == g and K[j, 0] == a and K[j, 1] == b and K[j, 2] == c: F[i] = j; break
            h = (h+1) & (size-1)
    return F, m
TILE = 750.
def weld(d):
    """Corners on the same centimetre become one, and the faces are put in order by squares of 750 m, each square a mesh of its own, and in it the walls apart by the way they face, so that those no camera of a frame can see need not be loaded."""
    c = np.floor(d['V'][::4, :2]/TILE).astype('i4')+64; q = d['V'].reshape(-1, 4, 3); nx = np.empty(len(q), 'f4'); ny = nx.copy(); nz = nx.copy()
    for i in range(0, len(q), 1000000): n = np.cross(q[i:i+1000000, 2]-q[i:i+1000000, 0], q[i:i+1000000, 3]-q[i:i+1000000, 1]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; nx[i:i+1000000], ny[i:i+1000000], nz[i:i+1000000] = n.T
    side = np.where((np.abs(nz) > .2) | (d['M'] == 7) | (d['M'] == 2), 0, 1+np.floor((np.degrees(np.arctan2(ny, nx))+22.5) % 360/45).astype('i4').clip(0, 7)); T = (c[:, 0]*128+c[:, 1])*16+side; o = np.argsort(T, kind='stable'); V = d['V'].reshape(-1, 4, 3)[o].reshape(-1, 3); T = T[o]; r = dict(M=d['M'][o].astype('u1'), UV=d['UV'][o], A=d['A'][o], C=np.round(np.clip(d['C'][o], 0, 1)*255).astype('u1')); d.clear(); F, m = _weld(np.round(V*100).astype('i4'), V, T); F = F.reshape(-1, 4); k = np.r_[0, np.nonzero(np.diff(T))[0]+1, len(T)]
    v = np.r_[[F[i].min() for i in k[:-1]], m]; return dict(r, V=V[:m].copy(), F=F, tiles=np.c_[k[:-1], k[1:], v[:-1], v[1:], T[k[:-1]] % 16])
def P3(p, z): return np.concatenate([p, z[..., None]], -1)
def cells(L, bw):
    """Where the painted windows of each wall begin and end: whole windows only, and other rooms on every wall."""
    n = np.round(L/bw); o = (np.arange(len(L)) % 89)*139.4; return o, o+np.where(n > 0, n, .1)*bw
def walls_flat(S, p0, p1, zb, zt, mat, a, col, z0=None):
    L = np.hypot(*(p1-p0).T); V = np.stack([P3(p0, zb), P3(p1, zb), P3(p1, zt), P3(p0, zt)], 1); z0 = zb if z0 is None else z0; o = np.zeros(len(L)); m = np.broadcast_to(np.asarray(mat), L.shape); (o, L) = cells(L, np.where(m == 6, 4.1, 3.4)) if m.min() >= 5 and m.max() <= 6 else (o, L); uv = np.stack([np.c_[o, zb-z0], np.c_[L, zb-z0], np.c_[L, zt-z0], np.c_[o, zt-z0]], 1); S.quads(V, mat, uv, a, col)
def fronts(S, K, p0, p1, zb, zt, lk, bid, zg, deep=True):
    """A wall with real windows: every room has its opening, the depth of the wall, a pane, and a balcony where the building has them."""
    _, _, wc, kind, bw, fh, _, lit, wcol, wash, crown = lk; wash = washed(wcol, wash); L = float(np.hypot(*(p1-p0))); H = zt-zb
    if L < 2.2 or H < fh*1.05: walls_flat(S, p0[None], p1[None], np.array([zb]), np.array([zt]), 0, (bid, H, wash, 0.), wc, np.array([zg])); return
    nb_ = max(1, int(round(L/bw))); w = L/nb_; f0 = fh; nf = max(1, int(round((H-1.3)/fh))); fh = (H-1.3)/nf; u = (p1-p0)/L; n = np.array([u[1], -u[0]]); top = zb+nf*fh
    tl = zt-.38 if crown > .01 and zt-top > .6 else zt                    # the light line is a slim cove under the roof edge
    if tl-top > .05: walls_flat(S, p0[None], p1[None], np.array([top]), np.array([tl]), 0, (bid, H, wash, 0.), wc, np.array([zg]))
    if tl < zt: walls_flat(S, p0[None], p1[None], np.array([tl]), np.array([zt]), 0, (bid, H, wash, crown), wc, np.array([zg]))
    b, f = np.meshgrid(np.arange(nb_), np.arange(nf)); b, f = b.ravel(), f.ravel(); N = len(b); mu, m0, m1, r = ((.19, .24, .86, .30), (.035, .05, .93, .07), (.07, .03, .90, .16), (.24, .10, .93, .55))[kind]; ua, ub = w*mu, w*(1-mu); za, zc = fh*m0, fh*m1; o = p0+np.outer(b*w, u); z = zb+f*fh
    q = lambda uu, zz, d=0.: P3(o+u*uu+n*d, z+zz); rnd = np.random.default_rng((int(bid)*7919+int(abs(p0[0]*13+p0[1]*7))) % 2**31).random(N); A = np.c_[np.full(N, bid), z-zg, np.full(N, wash), np.full(N, 0.)]
    uvw = lambda *c: np.stack([np.c_[b*w+x, z-zg+y] for x, y in c], 1)
    J = [(ua, za), (ub, za), (ub, zc), (ua, zc)]
    if kind in (0, 3) and lk[9] >= .45 and nf > 9 and L > 5:                # ledges without light of their own, at the same height all round the house, their ends meeting at the corners
        one = lambda v: np.array([float(v)]); e = u*.3
        for zc_ in ((zg+math.floor(11/f0)*fh,) if zb < zg+4 else ())+(top-3*fh,):
            p0_, p1_ = p0+n*.3-e, p1+n*.3+e; cc = np.array(wc)*1.05; walls_flat(S, p0_[None], p1_[None], one(zc_-.2), one(zc_+.2), 0, (bid, zc_-zg, wash, 0.), cc, one(zg)); S.quads(np.stack([P3(p0_[None], one(zc_+.2)), P3(p1_[None], one(zc_+.2)), P3(p1[None], one(zc_+.2)), P3(p0[None], one(zc_+.2))], 1), 0, np.zeros((1, 4, 2)), (bid, 40., wash, 0.), cc)
    # the wall between the openings: one band over each row of windows, one pier between two windows
    F_ = np.arange(nf); zf = zb+F_*fh; a4 = np.c_[np.full(nf, bid), zf-zg, np.full(nf, wash), np.zeros(nf)]; e0, e1 = np.broadcast_to(p0, (nf, 2)), np.broadcast_to(p1, (nf, 2)); lo = np.where(F_ == 0, zf, zf-fh+zc); K.add('band', e0, e1, lo, zf+za, np.full(nf, zg), a4, rep(wc, nf)); K.add('band', p0[None], p1[None], np.array([top-fh+zc]), np.array([top]), np.array([zg]), a4[-1:], rep(wc, 1))
    pb, pf = np.meshgrid(np.arange(nb_+1), F_); pb, pf = pb.ravel(), pf.ravel(); x0 = np.where(pb == 0, 0, (pb-1)*w+ub); x1 = np.where(pb == nb_, L, pb*w+ua); zp = zb+pf*fh; n_ = len(pb); K.add('band', p0+np.outer(x0, u), p0+np.outer(x1, u), zp+za, zp+zc, np.full(n_, zg), np.c_[np.full(n_, bid), zp-zg, np.full(n_, wash), np.zeros(n_)], rep(wc, n_))
    for k in (() if not deep and kind != 3 else (0, 2) if kind == 1 or not deep else (0, 1, 2, 3)):      # past 520 m the depth of a window is less than two pixels
        k2 = (k+1) % 4; S.quads(np.stack([q(*J[k]), q(*J[k2]), q(*J[k2], -r), q(*J[k], -r)], 1), 0, uvw(J[k], J[k2], J[k2], J[k]), A, np.array(wc)*.8)
    ag = np.c_[rnd, np.full(N, lit+(lk[9] > .2)), np.full(N, w), np.full(N, fh)]; S.quads(np.stack([q(*c, -r) for c in J], 1), 1, np.array([[c[0]/w, c[1]/fh] for c in J], 'f4')[None], ag, lk[6])
    if kind == 2:                                       # balcony: slab and glass rail
        d = 1.35; a0, a1 = w*.03, w*.97
        c = lambda uu, zz, dd: q(uu, zz, dd); sl = .17; G = np.array(wc)*1.1+.05
        S.quads(np.stack([c(a0, 0, d), c(a1, 0, d), c(a1, sl, d), c(a0, sl, d)], 1), 0, uvw((a0, 0), (a1, 0), (a1, sl), (a0, sl)), A, G); S.quads(np.stack([c(a0, sl, d), c(a1, sl, d), c(a1, sl, 0), c(a0, sl, 0)], 1), 0, uvw((a0, 0), (a1, 0), (a1, sl), (a0, sl)), A, G); S.quads(np.stack([c(a0, 0, 0), c(a1, 0, 0), c(a1, 0, d), c(a0, 0, d)], 1), 0, uvw((a0, 0), (a1, 0), (a1, sl), (a0, sl)), A, G)
        S.quads(np.stack([c(a0, sl, d-.03), c(a1, sl, d-.03), c(a1, 1.15, d-.03), c(a0, 1.15, d-.03)], 1), 2, uvw((a0, 0), (a1, 0), (a1, 1), (a0, 1)), A, lk[6])
        for x in (a0, a1): S.quads(np.stack([c(x, 0, 0), c(x, 0, d), c(x, 1.15, d), c(x, 1.15, 0)], 1), 0, uvw((0, 0), (d, 0), (d, 1), (0, 1)), A, G)
def miter(p, d):
    a, b = np.roll(p, 1, 0), np.roll(p, -1, 0); u = p-a; v = b-p; u /= np.maximum(np.hypot(*u.T), 1e-6)[:, None]; v /= np.maximum(np.hypot(*v.T), 1e-6)[:, None]; m = np.c_[-u[:, 1], u[:, 0]]+np.c_[-v[:, 1], v[:, 0]]; k = np.maximum((m**2).sum(1), .5); return p+m*(2*d/k)[:, None]
def blocks(S, PP):
    K = Pile(); full = lambda n, x: np.full(n, float(x))
    B = dict(np.load(DATA+'blocks.npz')); v = B['v']/20.; ro, pr, to, tt = B['ro'], B['pr'], B['to'], B['t']; zi = {int(k): j for j, k in enumerate(B['zi'])}; zoff = np.r_[0, np.cumsum(B['zs'].prod(1))]; spots = []; edges = []; deck = []
    H, BA, Gd, src, kind, bidd = B['h'], B['base'], B['g'], B['src'], B['kind'], B['bid']; first = ro[pr[:-1]]; cen = np.array([v[ro[pr[i]]:ro[pr[i]+1]].mean(0) for i in range(len(H))]); D = dist_path(cen, PP); g0 = np.where(np.isfinite(Gd), Gd, ground(*cen.T))
    zs = {}
    for i in np.nonzero(kind)[0]:                       # measured roofs
        j = zi[i]; Z = (B['z'][zoff[j]:zoff[j+1]]/20.).reshape(B['zs'][j]).astype('f4')
        if H[i] < 24:
            q = np.percentile(Z, (25, 50, 75))
            if q[2]-q[0] < .7 and (np.abs(Z-q[1]) < .8).mean() > .72: kind[i] = 0; H[i] = q[1]; continue      # flat in truth: only trees and gaps at its edge bent the scan. It gets a straight outline
            o = cv2.morphologyEx(Z, cv2.MORPH_OPEN, np.ones((9, 9), 'u1'), borderType=cv2.BORDER_REPLICATE); Z = np.where(Z-o > 4, o, Z)      # masts, trees and the rest of a bell tower that was cut away
        zs[i] = Z
    top = {}
    for i in np.argsort(-H): top.setdefault(int(bidd[i]), i)
    wings = collections.Counter(int(b) for b, h_, a_ in zip(bidd, H, BA) if h_ > 24 and h_-a_ > 12)
    for i in range(len(H)):
        if BA[i] > 100 and math.hypot(cen[i, 0]-6275, cen[i, 1]+4165) < 60: continue      # roof boxes that lie in the form of a T
        R = [v[ro[k]:ro[k+1]] for k in range(pr[i], pr[i+1])]; T = tt[to[i]:to[i+1]].astype(int); h, g, c = float(H[i]), float(g0[i])-.0, cen[i]; b = int(bidd[i]); rnd = np.random.default_rng(abs(b)*31+7); seed = float(rnd.random()); zb = g+float(BA[i]) if BA[i] > 0 else g-1.5; zt = g+h
        area = .5*abs(np.dot(R[0][:, 0], np.roll(R[0][:, 1], 1))-np.dot(R[0][:, 1], np.roll(R[0][:, 0], 1))); home = bool(B['home'][i]); near = D[i] < 2600; close = D[i] < 1500; bridge = b < 0 and h < 22
        lk = look(c[0], c[1], h, abs(b)); tall = h > 24 and zt-zb > 7 and not bridge; low = np.array([(.46, .38, .29), (.52, .46, .38), (.38, .31, .25), (.50, .48, .45), (.42, .30, .23)][rnd.integers(5)])*rnd.uniform(.75, 1.1)
        if kind[i]:                                      # sloped or curved roof: the measured surface, cut to the outline
            j = zi[i]; hh, ww = B['zs'][j]; Z = zs[i]; ox, oy = B['zo'][j]; Z = cv2.medianBlur(Z, 5) if min(Z.shape) > 5 else Z; Z = cv2.bilateralFilter(Z, 9, .9, 3.5) if h < 24 else Z; st = max(1, int(math.ceil(math.sqrt(hh*ww/(5000 if D[i] < 420 else 1600 if D[i] < 1500 else 400))))); Z = Z[::st, ::st]; gy, gx = np.mgrid[0:Z.shape[0], 0:Z.shape[1]]; X = ox+gx*st; Y = oy+gy*st; m = np.zeros(Z.shape, 'u1'); q = lambda r: np.round((r-[ox, oy])/st*16).astype(np.int32); cv2.fillPoly(m, [q(r) for r in R], 1, shift=4)
            zz = g+Z; dr = drop(X, Y); W = to_plan(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape+(2,)); Q = P3(W, zz-dr); k = m[:-1, :-1]&m[1:, 1:]&m[1:, :-1]&m[:-1, 1:]; jj, ii = np.nonzero(k)
            if len(jj): V = np.stack([Q[jj, ii], Q[jj, ii+1], Q[jj+1, ii+1], Q[jj+1, ii]], 1); S.quads(V, 4 if h > 24 else 3, V[..., :2], (seed, h, washed(lk[8], lk[9]), lk[10]), low)
            e = [(a_, b_) for r in R for a_, b_ in zip(r, np.roll(r, -1, 0))]; p0 = np.array([a_ for a_, _ in e]); p1 = np.array([b_ for _, b_ in e]); f = lambda p: g+bil(Z, ox-.5*st, oy+(Z.shape[0]-.5)*st, st, st, p[:, 0], 2*oy+(Z.shape[0]-1)*st-p[:, 1])[0]
            z0, z1 = f(p0), f(p1); d0 = drop(*p0.T); L = np.hypot(*(p1-p0).T); a0, a1 = to_plan(p0), to_plan(p1); zlow = np.where(bridge, np.minimum(z0, z1)-1.6, zb); V = np.stack([P3(a0, zlow-d0), P3(a1, zlow-d0), P3(a1, z1-d0), P3(a0, z0-d0)], 1); o = np.zeros(len(L)); o, L = cells(L, 4.1 if h > 24 and not bridge else 3.4); uv = np.stack([np.c_[o, zlow-g], np.c_[L, zlow-g], np.c_[L, z1-g], np.c_[o, z0-g]], 1); S.quads(V, 6 if h > 24 and not bridge else 5, uv, (seed, 0. if bridge else (lk[7] if h > 24 else (.35 if home or h < 11 else .8)), washed(lk[8], lk[9]), h), lk[2] if h > 24 else low); continue
        if tall and BA[i] > 0 and h-BA[i] < 12: lk = (*lk[:2], tuple(np.array(lk[2])*.55), *lk[3:9], 0., 0.)      # lift houses and plant on the roof: darker, without flood light
        if tall: lk = (*lk[:10], lk[10]*.35*(rnd.random() < .6 if wings[b] < 2 else 0.))      # a house of several wings has no line of light under its roofs: the lines cross each other
        dz = drop(*c); par = .95 if area > 90 and not bridge else 0.; RP = [to_plan(r) for r in R]; zt_ = zt+par
        if bridge: zb = zt-1.8
        for r in RP:
            p0, p1 = r, np.roll(r, -1, 0); L = np.hypot(*(p1-p0).T)
            if tall and close:
                for a_, b_ in zip(p0, p1):
                    if np.hypot(*(b_-a_)) > .05: fronts(S, K, a_, b_, zb-dz, zt_-dz, lk, seed, g-dz, D[i] < 520)
            else: n = len(r); K.add('wall', p0, p1, full(n, zb-dz), full(n, zt_-dz), full(n, 6 if tall else 5), rep((seed, (lk[7] if tall else (.35 if home else .8))*(not bridge), washed(lk[8], lk[9]) if tall else 0., h), n), rep(lk[2] if tall else low, n), full(n, g-dz))
            if par and near:
                q = miter(r, .35); n = len(r); K.add('par', p0, p1, q, np.roll(q, -1, 0), full(n, zt_-dz), full(n, zt-dz), rep((seed, h, 0., 0.), n), rep(np.array(lk[2] if tall else low)*(.7 if tall else 1.05), n))
        A = np.concatenate(RP); n = len(T); K.add('cap', np.stack([P3(A[T[:, k]], full(n, zt-dz)) for k in range(3)], 1), full(n, 4 if h > 24 else 3), rep((seed, h, 0., 0.), n), rep(low, n))
        if near and area > 260 and not home and not bridge:                     # plant on the roof
            bb0, bb1 = R[0].min(0), R[0].max(0); n = int(min(area/85, 170)); q = rnd.uniform(bb0, bb1, (n*2, 2)); ins = np.array([cv2.pointPolygonTest(R[0].astype('f4').reshape(-1, 1, 2), (float(x), float(y)), True) > 3.5 and not any(cv2.pointPolygonTest(r.astype('f4').reshape(-1, 1, 2), (float(x), float(y)), False) > 0 for r in R[1:]) for x, y in q]); q = to_plan(q[ins][:n]) if ins.any() else np.zeros((0, 2)); e = R[0]-np.roll(R[0], 1, 0); th = math.atan2(*e[np.argmax((e**2).sum(1))][::-1])+TURN
            n = len(q)
            if n: K.add('box', q, full(n, zt-dz), rnd.lognormal(.95, .55, n).clip(1.2, 11), rnd.lognormal(.6, .4, n).clip(1., 5), rnd.uniform(.7, 2.3, n), full(n, th), rep((seed, h, 0., 0.), n))
        if src[i] < 2 and h > 45 and top[b] == i: spots.append((*to_plan(R[0].mean(0)), zt-dz+4.5))
        if tall and close and lk[9] > .2: edges += [(*a_, *b_, g-dz+float(BA[i]), 3., D[i], 3.) for a_, b_ in zip(RP[0], np.roll(RP[0], -1, 0)) if np.hypot(*(b_-a_)) > 9]      # lobby, drive and garden lights at the foot of a tower
        if src[i] == 0 and near and not home and not bridge and 4 < h < 24 and area > 700:                     # lamps, bars and pools up on the low roofs of the resorts
            bb0, bb1 = R[0].min(0), R[0].max(0); q = rnd.uniform(bb0, bb1, (int(min((bb1-bb0).prod()/260, 260)), 2)); q = q[[cv2.pointPolygonTest(R[0].astype('f4').reshape(-1, 1, 2), (float(x), float(y)), False) > 0 for x, y in q]]
            if len(q): deck.append(np.c_[to_plan(q), np.full(len(q), zt-dz+2.2)])
        if not home and area > 350 and h < 30 and BA[i] == 0: edges += [(*a_, *b_, g-dz, min(h, 7.), D[i], 1. if h > 12 else .6) for a_, b_ in zip(RP[0], np.roll(RP[0], -1, 0)) if np.hypot(*(b_-a_)) > 9]
    walls_flat(S, *K.join('wall')); p0, p1, q0, q1, z, zr, at, cc = K.join('par'); o4 = np.zeros((len(p0), 4, 2)); S.quads(np.stack([P3(p0, z), P3(p1, z), P3(q1, z), P3(q0, z)], 1), 7, o4, at, cc); S.quads(np.stack([P3(q0, z), P3(q1, z), P3(q1, zr), P3(q0, zr)], 1), 7, o4, at, cc*.8)
    p0, p1, z0, z1, zg, at, cc = K.join('band'); walls_flat(S, p0, p1, z0, z1, 0, at, cc, zg)
    v3, mt, at, cc = K.join('cap'); S.tris(v3, mt, at, cc); q, z, w, l, h_, th, at = K.join('box'); box(S, q, z, w, l, h_, th, 7, at, (.40, .41, .42))
    return np.array(spots), np.array(edges), np.concatenate(deck)
def yards(S):
    """The block walls between the yards, where the lidar found them."""
    w = np.load(DATA+'yards.npz')['w'].astype('f8'); a, b, h = w[:, :2], w[:, 2:4], w[:, 4]; c = (a+b)/2; d = b-a; L = np.hypot(*d.T); th = np.arctan2(d[:, 1], d[:, 0])+TURN; g = np.random.default_rng(12); n = len(w); col = np.array([(.42, .34, .27), (.36, .33, .30), (.48, .42, .35), (.33, .25, .20)])[g.integers(0, 4, n)]*g.uniform(.8, 1.1, n)[:, None]
    box(S, to_plan(c), ground(*c.T)-drop(*c.T)-.3, L+.2, np.full(n, .2), h+.3, th, 7, (0, 0, 0, 0), col)
def box(S, c, z, w, l, h, th, mat, a, col):
    u = np.array([math.cos(th), math.sin(th)]) if np.isscalar(th) else np.stack([np.cos(th), np.sin(th)], 1); n = np.array([-u[1], u[0]]) if np.isscalar(th) else np.stack([-u[:, 1], u[:, 0]], 1); q = [c+u*(sx*w/2)[:, None]+n*(sy*l/2)[:, None] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; o = np.zeros((len(c), 4, 2))
    for k in range(4): p, r = q[k], q[(k+1) % 4]; S.quads(np.stack([P3(p, z), P3(r, z), P3(r, z+h), P3(p, z+h)], 1), mat, o, a, col)
    S.quads(np.stack([P3(p, z+h) for p in q], 1), mat, o, a, col)
def houses(S, PP):
    q = np.load(DATA+'houses.npz'); h, ident = q['h'].astype('f8'), q['id']; x, y, g, th, w, l, e, pit = h.T; g = np.where(np.isfinite(g), g, ground(x, y))-drop(x, y); c = to_plan(np.c_[x, y]); th = th+TURN; D = dist_path(np.c_[x, y], PP); u01 = lambda k: np.modf(np.abs(np.sin(ident*12.9898+k)*43758.5453))[0]; r1, r2, r3 = u01(1.), u01(2.), u01(3.)
    pal = np.array([(.50, .42, .33), (.56, .50, .42), (.44, .35, .27), (.60, .57, .52), (.47, .40, .35), (.40, .33, .28)]); col = pal[(r1*6).astype(int) % 6]*(.8+.35*r2)[:, None]; u = np.stack([np.cos(th), np.sin(th)], 1); n = np.stack([-u[:, 1], u[:, 0]], 1)
    cr = lambda ex: [c+u*(sx*(w/2+ex))[:, None]+n*(sy*(l/2+ex))[:, None] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; Q = cr(0.); ze = g+e; A = np.c_[r3, np.full(len(x), .35), np.zeros(len(x)), e]; sl = pit > 0
    for k in range(4): walls_flat(S, Q[k], Q[(k+1) % 4], g-.8, ze+np.where(sl, 0., .4), 8, A, col, g)
    o4 = np.zeros((len(x), 4, 2)); zf = g+e
    fl = ~sl; V = np.stack([P3(p[fl], zf[fl]) for p in Q], 1); S.quads(V, 3, V[..., :2], A[fl], col[fl])
    E = cr(.45); lo = ze-.45*pit-.05; hw = np.minimum(w, l)/2+.45; zr = lo+hw*pit; al = w >= l; half = np.where(al, w/2, l/2)+.45-hw; ax = np.where(al[:, None], u, n); r0, r1_ = c-ax*half[:, None], c+ax*half[:, None]
    f = [P3(p, lo) for p in E]; a, b = P3(r0, zr), P3(r1_, zr); k = sl
    # long axis along u: sides 0-1 and 2-3 are the long ones. Along n: sides 1-2 and 3-0
    for m, (L1, L2, T1, T2) in ((k&al, ((0, 1, 'b', 'a'), (2, 3, 'a', 'b'), (1, 2, 'b'), (3, 0, 'a'))), (k&~al, ((1, 2, 'b', 'a'), (3, 0, 'a', 'b'), (2, 3, 'b'), (0, 1, 'a')))):
        d = dict(a=a, b=b)
        for i, j, s, t in (L1, L2): V = np.stack([f[i][m], f[j][m], d[s][m], d[t][m]], 1); S.quads(V, 9, V[..., :2], A[m], col[m])
        for i, j, s in (T1, T2): S.tris(np.stack([f[i][m], f[j][m], d[s][m]], 1), 9, A[m], col[m])
    m = sl&(D < 1300)
    for k in range(4): j = (k+1) % 4; V = np.stack([f[k][m]-[0, 0, .2], f[j][m]-[0, 0, .2], f[j][m], f[k][m]], 1); S.quads(V, 7, o4[m], A[m], col[m]*.9)
    return np.c_[c, g, th, w, l, e, r3], D
def sheets():
    """Ground: a 15 m net from the lidar near the flight, wider nets out to the ranges."""
    out = []
    def net(X, Y, keep=None):
        Z = ground(X, Y)-drop(X, Y); p = to_plan(np.c_[X.ravel(), Y.ravel()]); i = np.arange(X.size).reshape(X.shape); f = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1); f = f.reshape(-1, 4) if keep is None else f[keep]; return np.c_[p, Z.ravel()].astype('f4'), f.astype('i4'), np.c_[X.ravel(), Y.ravel()].astype('f4')
    X, Y = np.meshgrid(np.arange(GX0+40, GX1-39, 15.), np.arange(GY1-40, GY0+39, -15.)); out.append(net(X, Y))
    a = np.unique(np.round(np.concatenate([np.arange(-53900, 35900, 90.), np.arange(-27000, -5000, 45.), [GX0+50, GX1-50]]), 1)); b = np.unique(np.round(np.concatenate([np.arange(-29900, 69900, 90.), np.arange(-12000, 14000, 45.), [GY0+50, GY1-50]]), 1))[::-1]; X, Y = np.meshgrid(a, b); cx, cy = (X[:-1, :-1]+X[1:, 1:])/2, (Y[:-1, :-1]+Y[1:, 1:])/2; out.append(net(X, Y, ~((cx > GX0+50)&(cx < GX1-60)&(cy > GY0+60)&(cy < GY1-50))&(cx < 11000)&(cy > -9500))); return out

def make():
    """Builds everything once and keeps it in cache/."""
    import shine as G; PP = path_points(); Q = Soup(); spots, edges, deck = blocks(Q, PP); sg = np.load(DATA+'blocks.npz')['signs']; o = np.argsort(-sg[:, 4]*sg[:, 3]); keep = []
    o = [i for i in o if math.hypot(sg[i, 0]-6435, sg[i, 1]+4552) > 5]      # one board that reads as a T
    for i in o:                                          # boards that stand close together or cross count once
        if all(np.hypot(*(sg[i, :2]-sg[j, :2])) > 22 for j in keep): keep.append(i)
    signs = sg[keep]; hs, HD = houses(Q, PP); yards(Q); d = Q.out(); Q.__init__(); d = weld(d); d.update(spots=spots, edges=edges, signs=signs, deck=deck, hs=hs, HD=HD); R = G.roads(); M = G.light_map(G.lamps(R), edges, R, deck); x = (np.clip(M/20., 0, 1)**.4*255+.5).astype('u1'); p = '.%d' % os.getpid()
    cv2.imwrite(CACHE+'light%s.png' % p, x[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 3]); os.replace(CACHE+'light%s.png' % p, CACHE+'light.png')
    w = cv2.imread(DATA+'ground_wide.jpg'); cv2.imwrite(CACHE+'ground_wide.png', cv2.resize(w, None, fx=2/3, fy=2/3, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_PNG_COMPRESSION, 2])
    for k in d: g = CACHE+'city_%s.npy' % k; np.save(g+p+'.npy', d[k]); os.replace(g+p+'.npy', g)
    open(CACHE+'city.done', 'w').write('ok')
if __name__ == '__main__':
    import sys; sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', '..')]; import town; town.make()
