"""Ground, river, trees, cars and bridges of the Paris scene."""
from city import *
import get_tex as gt, plants
def grids(D): return D['ground']/20.+PZ
def sample(G, x, y): from scipy.ndimage import map_coordinates; return map_coordinates(G, [np.asarray(y)+1800-.5, np.asarray(x)+1800-.5], order=1, mode='nearest')
def ground(S, D):
    from scipy.ndimage import gaussian_filter, zoom
    for a, n in (('asph', 'aerial_asphalt_01'), ('pave', 'large_grey_tiles'), ('sand', 'gravel_floor_02'), ('gras', 'aerial_grass_rock')): gt.tex(S, a, n)
    S.mat('ground', 'terrain', .5, 'asph_c', 'asph_h', 14, .012, *gt.tint('aerial_asphalt_01', (.155, .150, .145)), 'pave_c', 'pave_h', 5, .008, *gt.tint('large_grey_tiles', (.40, .37, .33)), 'sand_c', 'sand_h', 4.2, .010, *gt.tint('gravel_floor_02', (.50, .42, .31)), 'gras_c', 'gras_h', 11, .03, *gt.tint('aerial_grass_rock', (.090, .130, .036)))
    G = grids(D); cls = D['cls']; lut = np.array([[255,0,0,0],[205,50,0,0],[0,0,255,0],[0,0,0,255],[0,60,195,0],[0,255,0,0],[0,0,90,165]], np.uint8); tn = np.array([[176,177,180],[232,226,214],[180,180,180],[180,180,180],[150,155,150],[180,180,180],[196,150,160]], np.float32)
    from scipy.ndimage import median_filter
    G = median_filter(G, 3); gy, gx = np.gradient(G); steep = np.repeat(np.repeat(ss(np.hypot(gx, gy), .55, 1.3), 2, 0), 2, 1).astype(np.float32)
    ys_ = slice(370+1800, 585+1800); xs_ = slice(1800-62, 1800+62); med = np.median(G[ys_, xs_], 1); G[ys_, xs_] = np.where(np.abs(G[ys_, xs_]-med[:, None]) < 7, med[:, None], G[ys_, xs_])      # the terraces of the Trocadero run straight across
    xx = np.arange(3600)-1800+.5; c_ = np.abs(xx) < 47; G[566+1800:588+1800, c_] = np.minimum(G[566+1800:588+1800, c_], 31.); G[588+1800:606+1800, c_] = np.maximum(G[588+1800:606+1800, c_], 43.)
    def layer(name, x0, x1, y0, y1, st, gst, inner=None):
        i0, i1, j0, j1 = [int((v+1800)*2) for v in (x0, x1, y0, y1)]; c = cls[j0:j1:st, i0:i1:st]; X, Y = np.meshgrid(x0+(np.arange(c.shape[1])+.5)*st/2, y0+(np.arange(c.shape[0])+.5)*st/2); n = fbm(X/37, Y/37, 4, 3)*.16+fbm(X/6.5, Y/6.5, 3, 9)*.10; g = c == 3; W_ = lut[c]; T = tn[c]*(1-.42*steep[j0:j1:st, i0:i1:st])[..., None]*(1+n[..., None]*np.where(g, .9, .55)[..., None]); wear = np.clip(fbm(X/9, Y/9, 4, 21)*2.2-.45, 0, .7)*g; W_ = W_.astype(np.float32); W_[..., 3] -= 255*wear; W_[..., 2] += 255*wear
        for k in range(4): W_[..., k] = gaussian_filter(W_[..., k], .7)
        H = G[int(y0)+1800:int(y1)+1800:gst, int(x0)+1800:int(x1)+1800:gst].copy(); xs, ys = x0+.5+np.arange(H.shape[1])*gst, y0+.5+np.arange(H.shape[0])*gst
        if inner: a, b, e, f = inner; H[(ys > e+4)[:, None]&(ys < f-4)[:, None] & (xs > a+4)[None]&(xs < b-4)[None]] -= 25
        S.terrain(name, xs[0], ys[0], gst, H, 'ground', np.clip(W_, 0, 255), np.dstack([np.clip(T, 0, 255), np.full(T.shape[:2], 255)]), x0+st/4, y0+st/4, st/2)
    IN = (-1000, 1000, -1500, 1000); layer('g_near', *IN, 1, 1); layer('g_mid', -1798, 1798, -1798, 1798, 4, 2, IN); f = D['far']/10.+PZ; g = np.arange(-7600, 7601, 100.); X, Y = np.meshgrid(g, g); f = f.copy(); f[(abs(X) < 1700) & (abs(Y) < 1700)] -= 45; f[Y < -4300] = -30; n = fbm(X/900, Y/900, 3, 4); W_ = np.zeros(X.shape+(4,)); k = np.clip(.35+1.2*n, .1, .9); W_[..., 0] = 255*(1-k); W_[..., 3] = 255*k*.6; W_[..., 1] = 255*k*.4; S.terrain('g_far', g[0], g[0], 100., f, 'ground', W_, np.full(X.shape+(4,), 170), g[0], g[0], 100.)
def terrace(S):
    """The high wall below the palace esplanade: ashlar with tall recessed bays, plinth, cornice, parapet, and the steps before it"""
    M, st = Mesh(), lin((206, 192, 166)); y = 587.; X = np.linspace(-47, 47, 20); z0, z1 = 30.4, 43.3; q = lambda a, b, c, d, y0, y1=None: [(a, y0, c), (b, y0, c), (b, y0 if y1 is None else y1, d), (a, y0 if y1 is None else y1, d)]; uv = lambda a, b, c, d, w=0: [[(a, c, w), (b, c, w), (b, d, w), (a, d, w)]]
    for i, (a, b) in enumerate(zip(X[:-1], X[1:])):
        o0, o1, h0, h1 = a+1.15, b-1.15, z0+1.0, z1-2.2
        for u0, u1, v0, v1 in ((a, o0, z0, z1), (o1, b, z0, z1), (o0, o1, z0, h0), (o0, o1, h1, z1)): M.quads([q(u0, u1, v0, v1, y)], st, uv(u0, u1, v0, v1), 9)
        M.quads([q(o0, o1, h0, h1, y+.8)], st*.30, None, 9); M.quads([[(o0, y, h0), (o0, y+.8, h0), (o0, y+.8, h1), (o0, y, h1)], [(o1, y, h0), (o1, y+.8, h0), (o1, y+.8, h1), (o1, y, h1)], [(o0, y, h1), (o1, y, h1), (o1, y+.8, h1), (o0, y+.8, h1)], [(o0, y, h0), (o1, y, h0), (o1, y+.8, h0), (o0, y+.8, h0)]], st*.85)
    B = Mesh()
    for z, h, d in ((z0-.2, 1.0, .35), (z1-.5, .7, .55), (z1+.2, 1.1, .1)): box(B, 0, y+.3-d/2, z, 47.3, .3+d/2, h, 0, st*1.03)
    for sg in (-1, 1): box(B, sg*47.6, y+9, z0-3, .8, 9.5, z1-z0+4, 0, st)
    for k in range(9): box(B, 0, y-3.2-.42*k, z0-1.5, 30+.5*k, .22, 2.55-.16*k, 0, st*1.05)
    S.mesh('terrace', M, 'stone'); S.mesh('terrace2', B, 'plain')
def sheet(M, x0, x1, y0, y1, z, st, col, a): X, Y = np.meshgrid(np.arange(x0, x1+1, st), np.arange(y0, y1+1, st)); ny, nx = X.shape; i = (np.arange(ny-1)[:, None]*nx+np.arange(nx-1)).ravel(); M.add(np.c_[X.ravel(), Y.ravel(), np.full(X.size, z)], np.concatenate([np.c_[i, i+1, i+nx+1], np.c_[i, i+nx+1, i+nx]]), col, None, a)
def water(S, D):
    import waves
    waves.build(S); S.mat('seine', 'water', .022, .030, .020, .30, .34, 0); S.mat('sea', 'water', .006, .020, .028, 1, 1., 1.); m = Mesh(); riv = np.unpackbits(D['river'])[:7200*7200].reshape(7200, 7200)[::20, ::20]; j, i = np.nonzero(np.maximum.reduce([np.roll(riv, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)])); x, y = i*10-1800., j*10-1800.; z = float(D['water'][0])+PZ; m.quads(np.stack([np.c_[x, y, x*0+z], np.c_[x+10, y, x*0+z], np.c_[x+10, y+10, x*0+z], np.c_[x, y+10, x*0+z]], 1), 0., None, 0); S.mesh('seine', m, 'seine'); m = Mesh(); sheet(m, -26000, 26000, -26000, -3900, 0, 200., 0., 0); S.mesh('sea0', m, 'sea')
def bridges(S, D):
    st, bt = Mesh(), Mesh(); o = 0; riv = np.unpackbits(D['river'])[:7200*7200].reshape(7200, 7200).astype(bool); zw = float(D['water'][0])+PZ; stone = lin((196, 184, 162)); rng = np.random.default_rng(5)
    ALL = [(D['bn_xy'][a:a+n]/10., z, True) for a, n, z in zip(np.r_[0, np.cumsum(D['bn_n'])[:-1]], D['bn_n'], D['bn_z'])]+[(D['br_xy'][a:a+n]/10., z, False) for a, n, z in zip(np.r_[0, np.cumsum(D['br_n'])[:-1]], D['br_n'], D['br_z'])]
    for q, zt, real in ALL:
        p = shapely.Polygon(q).buffer(0); zt = zt+PZ
        if p.is_empty: continue
        p = max(p.geoms, key=lambda g: g.area) if hasattr(p, 'geoms') else p; big = real; r = p.minimum_rotated_rectangle; e = np.array(r.exterior.coords)[:4]; l0, l1 = np.linalg.norm(e[1]-e[0]), np.linalg.norm(e[2]-e[1]); u, v, c0, L, Wd = ((e[1]-e[0])/l0, (e[2]-e[1])/l1, (e[0]+e[3])/2, l0, l1) if l0 > l1 else ((e[2]-e[1])/l1, (e[1]-e[0])/l0, (e[0]+e[1])/2, l1, l0)
        if big:                                                                # deck, parapets, round arches on piers
            c0, L = c0-u*22, L+44; Wd = min(p.area/(L-44)*1.04, Wd); mid = c0+np.array(0.)*u; mid = mid+v*0; ns = max(int(round((L-44)/30)), 1); f = lambda s, w, z: np.r_[c0+u*s+v*w, z]; h = Wd/2; k = stone*rng.uniform(.9, 1.05)
            for w0, w1, z0, z1, cc in ((-h, h, zt, zt, lin((120, 118, 114))), (-h, -h, zt, zt+1., k), (h, h, zt, zt+1., k), (-h+.4, -h+.4, zt, zt+1., k), (h-.4, h-.4, zt, zt+1., k), (-h, -h+.4, zt+1., zt+1., k), (h-.4, h, zt+1., zt+1., k)): st.quads([[f(0, w0, z0), f(L, w0, z0), f(L, w1, z1), f(0, w1, z1)]], cc)
            sp = (L-44)/ns; a = np.linspace(0, np.pi, 15)
            for i in range(ns):
                sc = 22+(i+.5)*sp; R_ = sp/2-1.6; x, z = sc-np.cos(a)*R_, zw-.6+np.sin(a)*min(zt-1.3-zw+.6, R_*.62)
                for w in (-h, h): st.quads([[f(x[j], w, z[j]), f(x[j+1], w, z[j+1]), f(x[j+1], w, zt), f(x[j], w, zt)] for j in range(14)], k*.96); 
                st.quads([[f(x[j], -h, z[j]), f(x[j+1], -h, z[j+1]), f(x[j+1], h, z[j+1]), f(x[j], h, z[j])] for j in range(14)], k*.85)
            for w0, w1 in ((-h+.4, -h+3.6), (h-3.6, h-.4)): st.quads([[f(0, w0, zt+.10), f(L, w0, zt+.10), f(L, w1, zt+.10), f(0, w1, zt+.10)]], lin((186, 180, 168)))      # pavements, and lane marks on the wide ones
            if Wd > 18:
                sm = np.arange(2, L-3, 6.5)
                for w in (-(h-3.6)/2, .12, -.12, (h-3.6)/2): st.quads([[f(a, w-.08, zt+.02), f(a+(3 if abs(w) > 1 else 6.5), w-.08, zt+.02), f(a+(3 if abs(w) > 1 else 6.5), w+.08, zt+.02), f(a, w+.08, zt+.02)] for a in sm], lin((214, 212, 204)))
            for i in range(ns+1): s = 22+i*sp; [st.quads([[f(s-1.6, w, zw-3), f(s+1.6, w, zw-3), f(s+1.6, w, zt), f(s-1.6, w, zt)]], k) for w in (-h, h)]
        elif p.area > 60:                                                      # moored barges and landing stages
            z1 = min(zt, zw+3.4); cc = [lin((226, 224, 216)), lin((60, 66, 74)), lin((112, 74, 52)), lin((150, 154, 156))][rng.integers(4)]*rng.uniform(.8, 1.1); a = np.array(p.exterior.coords); a = a if p.exterior.is_ccw else a[::-1]; bt.quads(np.stack([np.c_[a[:-1], np.full(len(a)-1, zw-1)], np.c_[a[1:], np.full(len(a)-1, zw-1)], np.c_[a[1:], np.full(len(a)-1, z1)], np.c_[a[:-1], np.full(len(a)-1, z1)]], 1), cc); t = cdt(p); bt.add(np.c_[t.reshape(-1, 2), np.full(len(t)*3, z1)], np.arange(len(t)*3), lin((168, 160, 146))*rng.uniform(.6, 1.1))
    S.mesh('bridge', st, 'plain'); S.mesh('boats', bt, 'plain')
def trees(S, D):
    plants.mats(S); T = D['tree']/10.; x, y, z, h, r = T.T; z = z+PZ; d = dist(x, y); rng = np.random.default_rng(12); k = (d < 7300) & ~((abs(x) < 63) & (abs(y) < 63)) & ~((abs(x) < 17) & (y < -60) & (y > -960)); x, y, z, h, r, d = [q[k] for q in (x, y, z, h, r, d)]; lod = np.digitize(d+rng.uniform(-25, 25, len(d)), (230, 620, 1500)); va = rng.integers(0, 3, len(x))
    for v in range(3):
        for l in range(4):
            m = (va == v) & (lod == l); nm = 'tree%d_%d' % (v, l)
            if not m.any(): continue
            S.proto(nm, plants.broadleaf(40+v, l, [(.080, .118, .034), (.095, .125, .040), (.066, .108, .036)][v])); n = m.sum(); s = h[m]/10.*1.02; w = np.clip(r[m]*2.6/8., .62*s, 1.35*s); S.inst(nm, nm, np.c_[x[m], y[m], z[m]-.1], rng.uniform(0, 6.28, n), np.c_[w, w, s], np.exp(rng.normal(0, .17, (n, 1)))*np.exp(rng.normal(0, .07, (n, 3)))*np.array([1.06, 1, .95]))
def car(col, long=0):
    """Plain car: lofted body, dark glass band, wheels. No marks, no plates"""
    M, G = Mesh(), Mesh(); L = 2.1+.25*long; X = np.array([-L, -L+.12, -L*.62, -L*.42, .05, L*.38, L*.80, L-.08, L]); B0 = np.array([.45, .30, .26, .26, .26, .26, .27, .32, .45]); Z1 = np.array([.62, .92, .96, .98, .97, .95, .86, .70, .58]); W_ = np.array([.66, .82, .88, .89, .89, .89, .87, .78, .62]); R_ = np.array([0, 0, .0, .46+.1*long, .50+.1*long, .36, .0, 0, 0])
    def ring(i): w, a, b = W_[i], B0[i], Z1[i]; return np.array([(X[i], -w*.94, a), (X[i], -w, (a+b)/2), (X[i], -w*.93, b), (X[i], w*.93, b), (X[i], w, (a+b)/2), (X[i], w*.94, a)])
    for i in range(len(X)-1): p, q = ring(i), ring(i+1); M.quads([[p[k], q[k], q[k+1], p[k+1]] for k in range(5)], col)
    for i in (0, len(X)-1): p = ring(i); M.quads([[p[0], p[1], p[4], p[5]], [p[1], p[2], p[3], p[4]]], np.asarray(col)*.8)
    cx = [(-L*.60, .96, .80), (-L*.36, 1.44+.12*long, .66), (.10, 1.48+.12*long, .67), (L*.42, .94, .80)]
    for i in range(3): (a, z, w), (b, y, v) = cx[i], cx[i+1]; (M if i == 1 else G).quads([[(a, -w, z), (b, -v, y), (b, v, y), (a, w, z)]], col if i == 1 else .03); [G.quads([[(a, s*w, .95), (b, s*v, .95), (b, s*v, y), (a, s*w, z)]], .03) for s in (-1, 1)]
    a = np.linspace(0, 2*np.pi, 11)
    for x in (-L*.62, L*.62):
        for s in (-1, 1): c = np.c_[x+np.cos(a)*.32, np.full(11, s*.90), .32+np.sin(a)*.32]; M.quads(np.stack([c[:-1], c[1:], np.tile([x, s*.90, .32], (10, 1)), np.tile([x, s*.90, .32], (10, 1))], 1), .03); e = c.copy(); e[:, 1] -= s*.22; M.quads(np.stack([c[:-1], c[1:], e[1:], e[:-1]], 1), .02)
    return [(M, 'carpaint', False), (G, 'carglass', False)]
def cars(S, D):
    S.mat('carpaint', 'uv', 'pave', .3, .06, .06, '-', 1, 0); S.mat('carglass', 'vcol', .12, .10); G = grids(D); rng = np.random.default_rng(9); o = 0; P, Y, K = [], [], []; water = D['cls'] == 4
    for n, w in zip(D['road_n'], D['road_w']):
        q = D['road_xy'][o:o+n]/10.; o += n; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        if s[-1] < 12: continue
        for side in (-1, 1):
            for row, gap, fill in ((w/2+.6, 5.6, .80), (w/4 if w > 6 else .0, 13., .42)):
                t = np.arange(rng.uniform(3, 8), s[-1]-4, gap); t = t[rng.random(len(t)) < fill]+0.; t = t+rng.uniform(-.35, .35, len(t))*(1 if gap < 6 else 6); x, y = np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1]); i = np.clip(np.searchsorted(s, t)-1, 0, n-2); d = q[i+1]-q[i]; d = d/np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); P.append(np.c_[x+d[:, 1]*row*side, y-d[:, 0]*row*side]); Y.append(np.arctan2(d[:, 1], d[:, 0])+(np.pi if side < 0 else 0)+rng.normal(0, .015, len(t)))
    P, Y = np.concatenate(P), np.concatenate(Y); k = (dist(P[:, 0], P[:, 1]) < 1500) & (np.abs(P) < 1795).all(1); P, Y = P[k], Y[k]; k = ~water[((P[:, 1]+1800)*2).astype(int), ((P[:, 0]+1800)*2).astype(int)]; P, Y = P[k], Y[k]; key = np.unique(np.floor(P/2.2).astype(int), axis=0, return_index=True)[1]; P, Y = P[key], Y[key]
    from scipy.spatial import cKDTree
    dead = np.zeros(len(P), bool)                                          # where streets cross, only the cars of one street stay
    for i, j in cKDTree(P).query_pairs(7.5):
        if dead[i] or dead[j]: continue
        dv = P[j]-P[i]; turn = abs(np.sin(Y[i]-Y[j])); al = abs(dv@[np.cos(Y[i]), np.sin(Y[i])]); ac = abs(dv@[-np.sin(Y[i]), np.cos(Y[i])])
        if turn > .25 or (al < 4.9 and ac < 2.0): dead[max(i, j)] = True
    P, Y = P[~dead], Y[~dead]
    C = [lin(c) for c in ((214, 216, 216), (38, 40, 44), (120, 124, 128), (70, 74, 80), (30, 48, 84), (122, 30, 30), (176, 170, 156), (18, 18, 20))]; pick = rng.choice(16, len(P), p=np.repeat([.21, .17, .16, .14, .09, .05, .08, .10], 2)*np.tile([.7, .3], 8))
    for v in range(16): m = pick == v; S.proto('car%d' % v, car(C[v//2], v % 2)); S.inst('car%d' % v, 'car%d' % v, np.c_[P[m], sample(G, P[m, 0], P[m, 1])+.02], Y[m])
if __name__ == '__main__':
    t0 = time.time(); D = load(); S = Scene('paris'); mats(S); ground(S, D); water(S, D); bridges(S, D); terrace(S); cars(S, D); S.save('land'); S = Scene('paris'); trees(S, D); S.save('trees'); print('%.0f s' % (time.time()-t0), S.stats); join('paris', ['city0', 'city1', 'city2', 'city3', 'tower', 'land', 'trees'])
