"""Plants built twig by twig and leaf by leaf, three levels of leaf count, and their placement on the hills."""
from wgio import *
from gen import *
def nrm(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def tubes(A, B, ra, rb, k=4):
    d = nrm(B-A); h = np.where(np.abs(d[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); x = nrm(np.cross(d, h)); y = np.cross(d, x); n = len(A); V = []; 
    for P, r in ((A, ra), (B, rb)):
        for i in range(k): a = 2*np.pi*i/k; V.append(P+(x*np.cos(a)+y*np.sin(a))*np.asarray(r).reshape(-1, 1))
    V = np.stack(V, 1).reshape(-1, 3); q = np.arange(n)[:, None]*2*k; F = []
    for i in range(k): j = (i+1) % k; F += [q+[i, j, k+j], q+[i, k+j, k+i]]
    return V, np.concatenate(F)
def leaves(P, D, size, rng, up=.5, aspect=.55, fold=.25):
    """Two triangles per leaf, folded along the middle. D: direction the leaf points"""
    n = len(P); D = nrm(D+rng.normal(0, .55, (n, 3))); N = nrm(rng.normal(0, 1, (n, 3))+[0, 0, up*2]); S = nrm(np.cross(D, N)); N = np.cross(S, D); s = np.asarray(size).reshape(-1, 1)*np.exp(rng.normal(0, .22, (n, 1))); V = np.stack([P, P+D*s*.55+S*s*aspect*.5+N*s*fold*.3, P+D*s, P+D*s*.55-S*s*aspect*.5+N*s*fold*.3], 1).reshape(-1, 3); q = np.arange(n)[:, None]*4; return V, np.concatenate([q+[0, 1, 2], q+[0, 2, 3]])
def grow(rng, base, dirs, L, r, depth, kids, spread, gravity, shrink=.62, segs=3):
    """Recursive branches. Returns segments and the points along the last two orders where leaves sit."""
    A, B, RA, RB, TP, TD = [], [], [], [], [], []; F = [(np.array(b, float), nrm(np.array(d, float)), l, rr, depth) for b, d, l, rr in zip(base, dirs, L, r)]
    while F:
        p, d, l, rr, k = F.pop(); pts = [p]; st = l/segs
        for s in range(segs): d = nrm(d+rng.normal(0, .16, 3)+np.array([0, 0, gravity*st])); q = p+d*st; r0 = rr*(1-.7*s/segs); r1 = rr*(1-.7*(s+1)/segs); A.append(p); B.append(q); RA.append(r0); RB.append(r1); p = q; pts.append(p)
        if k > 0:
            for c in range(kids[depth-k]): t = rng.uniform(.25, 1)*segs; i = min(int(t), segs-1); b = pts[i]+(pts[i+1]-pts[i])*(t-i); e = nrm(d+rng.normal(0, spread, 3)); F.append((b, e, l*shrink*rng.uniform(.7, 1.25), rr*.5, k-1))
        if k <= 1: m = 3 if k == 0 else 2; t = rng.uniform(.2, 1, m)*segs; i = np.minimum(t.astype(int), segs-1); a = np.array(pts); TP += list(a[i]+(a[i+1]-a[i])*(t-i)[:, None]); TD += [d]*m
    return np.array(A), np.array(B), np.array(RA), np.array(RB), np.array(TP), np.array(TD)
def col(rng, n, c, s=.16, hue=.06, rep=4): return np.repeat(np.clip(np.array(c)*np.exp(rng.normal(0, s, (n, 1)))*np.exp(rng.normal(0, hue, (n, 3))), 0, 1), rep, 0)
GREENS = dict(fresh=(.205, .232, .076), mid=(.124, .154, .058), olive=(.165, .160, .086), oak=(.186, .202, .078), dark=(.076, .098, .044), red=(.215, .150, .070), pine=(.052, .082, .030), straw=(.42, .35, .20), blossom=(.80, .62, .64))
BARK = (.13, .105, .085)
def parts(rng, seg, P, D, n, size, c, kind='leaf', bark=BARK, minr=0., jit=.10, k=4, **kw):
    A, B, RA, RB = seg; m = RA > minr; o = []
    if m.any(): V, F = tubes(A[m], B[m], np.maximum(RA[m], .0035), np.maximum(RB[m], .0025), k); o.append((V, F, srgb8(col(rng, m.sum(), bark, .2, .04, 2*k)), 'bark', False))
    if n: i = rng.integers(0, len(P), n); V, F = leaves(P[i]+rng.normal(0, jit, (n, 3)), D[i], size, rng, **kw); o.append((V, F, srgb8(col(rng, n, c)), kind, False))
    return o
def shrub(rng, kind, lod):
    """Many stemmed shrubs. Each model has its own width, height and lean; young leaves at the tips are lighter."""
    g = GREENS; w, h, n_, s, c, c2, dn = dict(bare=(.9, 1.05, 900, .036, 'fresh', 'red', 2), thorn=(1.05, .85, 3000, .036, 'olive', 'olive', 2), mid=(1., 1., 5600, .055, 'mid', 'fresh', 2), dark=(1.1, .9, 5600, .050, 'dark', 'mid', 2), fresh=(1., 1.1, 4800, .052, 'fresh', 'fresh', 2), low=(1.35, .42, 3000, .034, 'olive', 'mid', 1), bush=(1.0, 1.25, 7600, .062, 'mid', 'oak', 2))[kind]
    w *= rng.uniform(.8, 1.25); h *= rng.uniform(.8, 1.25); n = rng.integers(8, 14); an = rng.uniform(0, 6.28, n); tl = rng.uniform(.10, 1.12, n); d = np.c_[np.cos(an)*np.sin(tl)*w, np.sin(an)*np.sin(tl)*w, np.cos(tl)*h]+np.r_[rng.normal(0, .12, 2), 0]; ln = np.linalg.norm(d, axis=1)*rng.uniform(.62, 1.05, n); b = np.c_[d[:, :2]*.16, np.full(n, -.1)]; A, B, RA, RB, TP, TD = grow(rng, b, d, ln, np.full(n, .016), 2, (6, 4), .60, .10 if kind != 'low' else -.05); q = (1, .30, .085)[lod]; sz = (1, 1.75, 3.0)[lod]
    bk = (.20, .165, .13) if kind in ('bare', 'thorn') else BARK; mr = (0, .0045, .0075)[lod]; f = (1, 1.5, 2.2)[lod]; m = int(n_*q); o = parts(rng, (A, B, RA*f, RB*f), TP, TD, m, s*sz, g[c], bark=bk, minr=mr*f, jit=.075, k=(4, 3, 3)[lod]); r = np.linalg.norm(TP-[0, 0, .2], axis=1); tip = np.argsort(r)[len(r)//2:]; o += parts(rng, (A[:0], B[:0], RA[:0], RB[:0]), TP[tip], TD[tip], m//3, s*sz*.9, g[c2], jit=.07); return o
def apricot(rng, lod):
    n = 4; an = np.arange(n)*1.57+rng.uniform(0, 1, n); tl = rng.uniform(.25, .6, n); d = np.c_[np.cos(an)*np.sin(tl), np.sin(an)*np.sin(tl), np.cos(tl)]; A, B, RA, RB, TP, TD = grow(rng, np.c_[d[:, :2]*.1, np.full(n, -.1)], d, rng.uniform(1.3, 1.8, n), np.full(n, .05), 3, (5, 5, 3), .5, .05); q = (1, .3, .08)[lod]; return parts(rng, (A, B, RA, RB), TP, TD, int(9000*q), .045*(1, 1.75, 3.2)[lod], GREENS['blossom'], bark=(.07, .055, .05), minr=(0, .008, .02)[lod], jit=.05, aspect=.95, k=(4, 3, 3)[lod])
def oak(rng, lod):
    h = 1.6; A0 = np.array([[0, 0, -.2], [.05, .02, .8]]); B0 = np.array([[.05, .02, .8], [.08, .1, h+.3]]); n = 7; an = np.arange(n)*2.4+rng.uniform(0, 1, n); tl = rng.uniform(.35, 1.15, n); d = np.c_[np.cos(an)*np.sin(tl), np.sin(an)*np.sin(tl), np.cos(tl)]; b = np.c_[np.zeros((n, 2))+[.07, .06], rng.uniform(.9, h+.25, n)]; A, B, RA, RB, TP, TD = grow(rng, b, d, rng.uniform(1.7, 2.6, n), np.full(n, .07), 3, (5, 5, 3), .55, .06); q = (1, .25, .06)[lod]
    return parts(rng, (np.r_[A0, A], np.r_[B0, B], np.r_[[.15, .13], RA], np.r_[[.13, .10], RB]), TP, TD, int(19000*q), .085*(1, 1.9, 3.7)[lod], GREENS['oak'], bark=(.12, .10, .085), minr=(.004, .012, .03)[lod], jit=.13, k=(5, 4, 3)[lod])
def pine(rng, lod):
    h = rng.uniform(5.2, 6.4); z = np.linspace(-.3, h, 8); x = np.cumsum(rng.normal(0, .07, (8, 2)), 0); T = np.c_[x, z]; ra = np.linspace(.16, .035, 8); A, B, RA, RB = [T[:-1]], [T[1:]], [ra[:-1]], [ra[1:]]; b, d, l = [], [], []
    for q in np.linspace(.28, .98, 11): m = 5; a = rng.uniform(0, 6.28)+np.arange(m)*1.257+rng.normal(0, .2, m); e = rng.uniform(-.05, .30, m)+.5*(q > .9); b += [np.array([np.interp(q*h, z, T[:, 0]), np.interp(q*h, z, T[:, 1]), q*h])]*m; d += list(np.c_[np.cos(a), np.sin(a), e]); l += list((2.35*(1-q)**.55+.55)*rng.uniform(.65, 1.1, m))
    a_, b_, r1, r2, TP, TD = grow(rng, b, d, l, np.full(len(b), .035), 1, (9,), .42, .10, .42, 3); A.append(a_); B.append(b_); RA.append(r1); RB.append(r2); k = (1, .3, .08)[lod]; n = int(30000*k); i = rng.integers(0, len(TP), n); w = (1, 1.7, 3.2)[lod]; P = TP[i]+rng.normal(0, .06, (n, 3))*[1, 1, .6]+[0, 0, .03]; o = parts(rng, tuple(np.concatenate(v) for v in (A, B, RA, RB)), TP, TD, 0, 0, None, bark=(.17, .11, .075), minr=(.004, .012, .025)[lod], k=(5, 4, 3)[lod]); V, F = leaves(P, TD[i]*.5+[0, 0, .75]+rng.normal(0, .35, (n, 3)), .125*np.sqrt(w), rng, up=.1, aspect=.13*w**1.5, fold=.1); o.append((V, F, srgb8(col(rng, n, GREENS['pine'], .26)), 'needle', False)); return o
def grass(rng, lod):
    n = (190, 70, 26)[lod]; w = (.8, 1.35, 2.2)[lod]; an = rng.uniform(0, 6.28, n); r = rng.uniform(.14, .34)*np.sqrt(rng.random(n)); P = np.c_[r*np.cos(an), r*np.sin(an), np.full(n, -.03)]; h = rng.uniform(.16, .52, n)*rng.uniform(.7, 1.1); lean = np.c_[np.cos(an), np.sin(an)]*rng.uniform(.1, .75, (n, 1))+rng.normal(0, .15, (n, 2)); S = np.c_[-np.sin(an+rng.normal(0, .6, n)), np.cos(an), 0*an]*.007*w; M = P+np.c_[lean*h[:, None]*.4, h*.62]; T = P+np.c_[lean*h[:, None], h*.9]; V = np.stack([P-S, P+S, M+S*.8, M-S*.8, T], 1).reshape(-1, 3); q = np.arange(n)[:, None]*5; F = np.concatenate([q+[0, 1, 2], q+[0, 2, 3], q+[3, 2, 4]]); g = rng.random(n) < rng.uniform(.25, .85); c = np.where(g[:, None], GREENS['fresh'], GREENS['straw'])*np.exp(rng.normal(0, .18, (n, 1))); return [(V, F, srgb8(np.repeat(np.clip(c, 0, 1), 5, 0)), 'leaf', False)]
KINDS = dict(fresh=(lambda r, l: shrub(r, 'fresh', l), 6), mid=(lambda r, l: shrub(r, 'mid', l), 6), dark=(lambda r, l: shrub(r, 'dark', l), 5), thorn=(lambda r, l: shrub(r, 'thorn', l), 5), bare=(lambda r, l: shrub(r, 'bare', l), 4), low=(lambda r, l: shrub(r, 'low', l), 6), bush=(lambda r, l: shrub(r, 'bush', l), 6), apricot=(apricot, 4), oak=(oak, 6), pine=(pine, 6), grass=(grass, 8))
def protos(S, kinds=KINDS, lods=(0, 1, 2)):
    S.mat('leaf', 'leaf', .55, .5, .04); S.mat('needle', 'leaf', .42, .5, .04); S.mat('bark', 'vcol', .9, .01)
    for k in kinds:
        f, n = KINDS[k]
        for l in lods:
            for i in range(n): S.proto('%s_%d_%d' % (k, l, i), f(np.random.default_rng(hash_(k)*100+i), l))
def hash_(s): return sum(ord(c)*(i+3) for i, c in enumerate(s)) % 9973
@nj(parallel=True)
def visible(H, x0, y0, d, px, py, pz, cams, slack):
    """Marks points that some camera on the path can see over the land."""
    n = px.size; out = np.zeros(n, np.bool_); h, w = H.shape
    for q in nb.prange(n):
        for c in range(cams.shape[0]):
            dx = px[q]-cams[c, 0]; dy = py[q]-cams[c, 1]; D = np.sqrt(dx*dx+dy*dy)
            if dy < 20: continue
            m = int(D/6)+1; ok = True
            for s in range(1, m):
                t = 1-s/m
                if (1-t)*D < 5: continue
                a = (cams[c, 0]+dx*t-x0)/d; b = (cams[c, 1]+dy*t-y0)/d
                if a < 0 or b < 0 or a > w-2 or b > h-2: continue
                g = H[int(b), int(a)]; z = cams[c, 2]+(pz[q]+slack-cams[c, 2])*t
                # the globe falls away under a straight line of sight
                if g > z+(D*D*t*(1-t))/(2*50000.)*-1+slack*.2: ok = False; break
            if ok: out[q] = True; break
    return out
def place(S, G, L, near, slope=None, quick=False):
    """G: the wall line. Shrubs, trees and grass on the hills by slope, gully, height and distance."""
    rng = np.random.default_rng(12); import path as P; F2, F1 = G.F2, G.F1; Zr = np.load(CACHE+'/wall_near.npz'); Rk = Field(L['x'][0], L['y'][0], 2., L['rock']); Rs = Field(Zr['sx'][0], Zr['sy'][0], 1., gaussian(Zr['srk'], 1.2)); Dw = Field(L['x'][0], L['y'][0], 2., L['d']); Fl = Field(L['x'][0], L['y'][0], 2., gaussian(np.log1p(L['flow'])))
    cams = np.array([(0, float(P.local(P.A_WALL, t)[1]), float(P.height(t))) for t in np.linspace(22.75, 25.0, 8)]); H = L['H']; gy, gx = np.gradient(gaussian(H, 3), 2.); Sx = Field(L['x'][0], L['y'][0], 2., gx); Sy = Field(L['x'][0], L['y'][0], 2., gy); tot = 0
    fm = np.median(Fl.H[::7, ::7]); fs = Fl.H.std()
    def pts(step, y0, y1, seed):
        x = np.arange(-1480, 1680, step); y = np.arange(y0, y1, step); X, Y = np.meshgrid(x, y); X = X.ravel(); Y = Y.ravel(); m = np.abs(X+.08*Y) < .80*Y+45; X, Y = X[m], Y[m]; X = X+rng.uniform(-.75, .75, len(X))*step; Y = Y+rng.uniform(-.75, .75, len(Y))*step; k = rng.random(len(X)); return X, Y, k
    def info(X, Y):
        z = G.ground(X, Y); sx, sy = Sx(X, Y), Sy(X, Y); wet = np.clip((Fl(X, Y)-fm)/fs, -1.5, 2.5); north = np.clip((sx*-.63+sy*-.78)*-1.6, -1, 1); return z, np.hypot(sx, sy), wet, north, np.where(Rs.inside(X, Y, 2), Rs(X, Y), ss(Rk(X, Y), .35, .6)), Dw(X, Y)
    def put(kind, X, Y, z, sc, tint, tag, squash=None):
        nonlocal tot; D = np.min([np.sqrt((X-c[0])**2+(Y-c[1])**2+(z-c[2])**2)+(Y-c[1] < 25)*1e5 for c in cams], 0); see = visible(H, L['x'][0], L['y'][0], 2., X, Y, z.astype(np.float64), cams, 2.5 if kind not in ('oak', 'pine') else 6.); q = {'grass': (95, 210), 'oak': (330, 800), 'pine': (330, 800), 'bush': (260, 640), 'low': (150, 360)}.get(kind, (210, 520)); lod = np.digitize(D, q); n = KINDS[kind][1]; v = rng.integers(0, n, len(X)); yaw = rng.uniform(0, 6.28, len(X)); sl = np.c_[-Sx(X, Y), -Sy(X, Y)]*.35+rng.normal(0, .07, (len(X), 2))
        if quick: see &= rng.random(len(X)) < 1
        for l in range(3):
            for i in range(n):
                m = see & (lod == l) & (v == i); tot += m.sum(); s3 = sc[m][:, None]*np.exp(rng.normal(0, .10, (m.sum(), 3)))
                if m.any(): S.inst('%s_%d_%d' % (kind, l, i), '%s_%s_%d_%d' % (tag, kind, l, i), np.c_[X[m], Y[m], z[m]], yaw[m], s3, tint[m], sl[m] if kind != 'pine' else sl[m]*.2)
    def tint_of(X, Y, seed, amp=.22): a = fbm(X/75, Y/75, 4, seed); b = fbm(X/11, Y/11, 3, seed+4); r = rng.standard_normal(len(X)); k = 1+amp*(1.1*a+.8*b)+.14*r; h = .5*fbm(X/40, Y/40, 3, seed+7)+.10*rng.standard_normal(len(X)); return np.clip(np.stack([k*(1+.42*h), k, k*(1-.35*h)], -1), .25, 2.5)
    # low scrub and shrubs from 0.3 to 4 m, in clumps that follow gullies, slope and aspect; crowns touch over most of the ground, ridges and rock stay open
    dens_ = lambda X, Y, wet, nor, sl: .62*fbm(X/52, Y/44, 5, 210)+.34*fbm(X/11, Y/10, 4, 214)+.13*wet+.15*nor-.10*(sl > 1.0)
    for step, y0, y1, tag in ((1.05, 45, 480, 'a'), (1.45, 480, 1000, 'b'), (2.2, 1000, 1850, 'c')):
        X, Y, k = pts(step, y0, y1, 1); z, sl, wet, nor, rk, dw = info(X, Y); g = dens_(X, Y, wet, nor, sl); cover = np.clip(.80+1.1*g, .16, .97)*(1-ss(rk, .25, .6)*.93)*ss(dw, 2.9, 4.6); m = k < cover; X, Y, z, wet, nor, g, dw, sl = (a[m] for a in (X, Y, z, wet, nor, g, dw, sl)); n = len(X); r = rng.random(n)
        sp = fbm(X/26, Y/26, 4, 220)+.12*nor+.10*wet+.16*rng.standard_normal(n); lowk = (r < np.clip(.42-1.1*g, .10, .85)); kd = np.where(lowk, np.where(r*7 % 1 < .7, 'low', 'thorn'), np.where(sp > .30, 'dark', np.where(sp > .10, 'mid', np.where(sp > -.12, 'fresh', np.where(sp > -.26, 'thorn', 'bare'))))); big = ~lowk & (rng.random(n) < np.clip(.05+.55*g+.05*wet, .01, .34)) & (dw > 8); kd = np.where(big, 'bush', kd)
        sc = np.where(big, np.clip(rng.lognormal(np.log(1.55), .30, n), .9, 2.7), np.where(lowk, np.clip(rng.lognormal(np.log(.70), .38, n), .28, 1.4), np.clip(rng.lognormal(np.log(.92+.35*np.clip(g, -.3, .6)), .42, n), .32, 2.1)))*np.interp(step, [1.05, 2.2], [.95, 1.35])*(.55+.45*ss(dw, 3, 12)); T = tint_of(X, Y, 230, .26)
        for q in ('dark', 'mid', 'fresh', 'thorn', 'bare', 'low', 'bush'): j = kd == q; put(q, X[j], Y[j], z[j], sc[j], T[j], tag)
    # grass in the gaps, 0.2 to 0.6 m
    for step, y0, y1, sc0, tag in ((.62, 45, 330, 0., 'g'), (1.0, 330, 620, .10, 'h')): X, Y, k = pts(step, y0, y1, 2); z, sl, wet, nor, rk, dw = info(X, Y); g = dens_(X, Y, wet, nor, sl); m = (k < np.clip(.62-.9*g+.30*fbm(X/4, Y/4, 3, 215), .10, .95)*(1-.85*ss(rk, .2, .6))*ss(dw, 2.7, 3.2)); X, Y, z = X[m], Y[m], z[m]; put('grass', X, Y, z, np.clip(np.exp(rng.normal(sc0-.05, .26, len(X))), .45, 1.45), tint_of(X, Y, 240, .3), tag)
    # trees: oaks in gullies and on shaded slopes, pines in stands, apricots scattered on sunny shoulders
    X, Y, k = pts(4.4, 50, 1850, 4); z, sl, wet, nor, rk, dw = info(X, Y); g = fbm(X/95, Y/95, 4, 250); m = (k < np.clip(-.08+.85*g+.26*wet+.28*nor, 0, .8)) & (dw > 13) & (rk < .4); put('oak', X[m], Y[m], z[m], np.clip(rng.lognormal(-.22, .30, m.sum()), .4, 1.5), tint_of(X[m], Y[m], 260, .30), 't')
    g = fbm(X/120+7, Y/120, 4, 270)+.3*fbm(X/22, Y/22, 3, 274); m2 = (k > .35) & ((g > .27) | (k > .992)) & (dw > 14) & (rk < .55) & ~m; put('pine', X[m2], Y[m2], z[m2], np.clip(rng.lognormal(-.14, .30, m2.sum()), .4, 1.45), tint_of(X[m2], Y[m2], 280, .22), 't')
    X, Y, k = pts(6.5, 50, 1300, 5); z, sl, wet, nor, rk, dw = info(X, Y); g = fbm(X/55, Y/55, 4, 290); m = (k < np.clip(-.05+.6*g-.1*nor, 0, .5)*.55) & (dw > 7) & (rk < .7); put('apricot', X[m], Y[m], z[m], np.clip(rng.lognormal(-.15, .30, m.sum()), .4, 1.4), np.exp(rng.normal(0, .06, (m.sum(), 3))), 't')
    rocks(S, G, L, Zr, cams, rng)
    # plants rooted in the wall: on ruined walkway, in cracks at the foot
    n = 9000; u = rng.uniform(G.u_of_s(330), G.u_of_s(1300), n); from_wall = __import__('wall_build'); r = from_wall.ruin_of(u); w = rng.uniform(-1.85, 1.85, n); e = np.abs(w) > 1.35; ok = rng.random(n) < .05+.75*r*(.35+.65*e)*(fbm(u/3.1, w/1.4, 4, 360) > -.05); x, y, zd, tx, ty, _ = G.at(u[ok]); w = w[ok]; X, Y = x+ty*w, y-tx*w; q = rng.random(len(X)); a = q < .86; put('grass', X[a], Y[a], zd[a]-.06, np.exp(rng.normal(-.25, .3, a.sum())), tint_of(X[a], Y[a], 240, .3), 'w'); a = ~a; put('fresh', X[a], Y[a], zd[a]-.08, np.exp(rng.normal(-.95, .3, a.sum())), tint_of(X[a], Y[a], 230), 'w')
    print('plants', tot)
def rocks(S, G, L, Zr, cams, rng):
    """Granite: separate jointed blocks standing on the outcrops and fallen below them, and pebbles and dry twigs close to the lens."""
    from masonry import block; from giza_build import rockmesh, nrm3; wh = lambda V: srgb8(np.full((len(V), 3), .92)); C = np.array([.345, .250, .170]); D2 = lambda X, Y: np.sqrt(np.min([(X-c[0])**2+(Y-c[1])**2+1e9*(Y < c[1]+20) for c in cams], 0))
    def broken(V, r):                                                       # split along old joints: corners and edges are gone, no face is square to another
        V = V.copy(); h = np.abs(V).max(0)
        for _ in range(r.integers(4, 8)):
            d = nrm3(r.choice([-1, 1], 3)*np.array([1, 1, 1.])*r.uniform(.15, 1, 3)); t = r.uniform(.52, .80)*(np.abs(d)*h).sum(); s_ = V@d; j = s_ > t; V[j] -= np.outer(s_[j]-t, d)*.97
        return V+nrm3(V+1e-6)*(.030*fbm(V[:, 0]*4+V[:, 2]*3, V[:, 1]*4-V[:, 2]*2, 4, int(r.integers(1, 999))))[:, None]
    for i in range(16):                                                    # three skewed joint directions, broken corners, a few open cracks
        r = np.random.default_rng(300+i); V, F = block(300+i, (1.5, 1.1, .95), .035+.006*i % .04, (9, 7, 6), .045, 4, .42, True, 1.); M = np.eye(3)+np.array([[0, r.uniform(-.45, .45), r.uniform(-.45, .45)], [0, 0, r.uniform(-.40, .40)], [0, 0, 0]]); S.proto('gran%d' % i, [(broken(V@M.T, r), F, wh(V), 'granite', False)])
    for i in range(8): V, F = rockmesh(60+i, 1); S.proto('peb%d' % i, [(V, F, wh(V), 'granite', False)])
    for i in range(4): r = np.random.default_rng(330+i); n = 7; a = r.normal(0, .22, (n, 3))*[1, 1, .08]+[0, 0, .01]; d = r.normal(0, .16, (n, 3))*[1, 1, .10]; V, F = tubes(a-d, a+d, np.full(n, .0045), np.full(n, .0025), 3); S.proto('twig%d' % i, [(V, F, srgb8(np.repeat([[.26, .205, .15]], len(V), 0)), 'bark', False)])
    def put(kind, nv, p, sc, T, tag, tilt=.25):
        v = rng.integers(0, nv, len(p)); n = len(p); q = rng.uniform(0, 6.28, n); up = nrm3(np.c_[rng.normal(0, tilt, (n, 2)), np.ones(n)]); a = nrm3(np.cross(np.c_[-np.sin(q), np.cos(q), 0*q], up)); A = np.stack([a, np.cross(up, a), up], -1)
        for i in range(nv):
            m = v == i
            if m.any(): S.inst('%s%d' % (kind, i), '%s_%s%d' % (tag, kind, i), p[m], None, sc[m], T[m], raw=A[m])
    tint = lambda X, Y: C/.92*(1+.35*fbm(X/9, Y/9, 4, 311))[:, None]*np.exp(rng.normal(0, .16, (len(X), 1)))*np.exp(rng.normal(0, .035, (len(X), 3)))
    sx, sy, rk = Zr['sx'], Zr['sy'], Zr['srk']; y, x = np.meshgrid(sy, sx, indexing='ij'); c = np.flatnonzero((rk > .45).ravel()); X, Y = x.ravel()[c], y.ravel()[c]; k = rng.random(len(c)) < .10*np.clip(500/(D2(X, Y)+60), .25, 1.6); X, Y = X[k]+rng.uniform(-.5, .5, k.sum()), Y[k]+rng.uniform(-.5, .5, k.sum()); n = len(X); s = np.clip(rng.lognormal(np.log(.62), .55, n), .18, 1.9); put('gran', 16, np.c_[X, Y, G.ground(X, Y)+s*.10], s[:, None]*np.c_[rng.uniform(.8, 1.5, n), rng.uniform(.7, 1.2, n), rng.uniform(.6, 1.15, n)], tint(X, Y), 'o', .16)
    gy, gx = np.gradient(gaussian(Zr['sh'], 6), 1.); l = np.maximum(np.hypot(gx, gy), .05); k = np.flatnonzero((rk > .5).ravel()); k = k[rng.random(len(k)) < .16]; t = rng.gamma(1.5, 6., len(k)); X, Y = x.ravel()[k]-(gx/l).ravel()[k]*t+rng.normal(0, 1.5, len(k)), y.ravel()[k]-(gy/l).ravel()[k]*t+rng.normal(0, 1.5, len(k)); ok = (np.interp(D2(X, Y), [100, 700], [1, .3]) > rng.random(len(k))) & (Field(L['x'][0], L['y'][0], 2., L['d'])(X, Y) > 4); X, Y = X[ok], Y[ok]; n = len(X); s = np.clip(rng.lognormal(np.log(.30), .7, n), .08, 1.7); put('gran', 16, np.c_[X, Y, G.ground(X, Y)+s*.12], s[:, None]*rng.uniform(.75, 1.35, (n, 3)), tint(X, Y), 'f', .35); print('granite blocks', n)
    n = 2600000; X, Y = rng.uniform(-125, 262, n), rng.uniform(30, 420, n); d = D2(X, Y); k = (rng.random(n) < np.clip(1.6*np.exp(-(d/95.)**2), 0, 1)*np.clip(.30+1.1*fbm(X/3, Y/3, 4, 312)+.4*fbm(X/16, Y/16, 3, 313), .02, 1)) & (Field(L['x'][0], L['y'][0], 2., L['d'])(X, Y) > 2.6); X, Y = X[k], Y[k]; m = len(X); s = np.clip(rng.lognormal(np.log(.045), .6, m), .015, .32); put('peb', 8, np.c_[X, Y, G.ground(X, Y)+s*.1], s[:, None]*rng.uniform(.8, 1.5, (m, 3)), tint(X, Y)*.95, 'p', .5)
    n = 160000; X, Y = rng.uniform(-125, 262, n), rng.uniform(30, 420, n); k = (rng.random(n) < np.clip(1.4*np.exp(-(D2(X, Y)/85.)**2), 0, 1)*(fbm(X/6, Y/6, 3, 314) > -.05)) & (Field(L['x'][0], L['y'][0], 2., L['d'])(X, Y) > 2.6); X, Y = X[k], Y[k]; m2_ = len(X); put('twig', 4, np.c_[X, Y, G.ground(X, Y)+.01], rng.uniform(.7, 1.7, m2_), np.exp(rng.normal(0, .2, (m2_, 1)))*np.ones((1, 3)), 'q', .15); print('pebbles', m, 'twigs', m2_)
def gaussian(a, s=2.):
    from scipy.ndimage import gaussian_filter; return gaussian_filter(np.asarray(a, np.float32), s)
