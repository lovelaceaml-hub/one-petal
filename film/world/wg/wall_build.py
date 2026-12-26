"""The Great Wall between Jinshanling and Simatai: mapped line, brick by brick, with towers. Tower places between the mapped ones are estimated."""
from wgio import *
from gen import *
from masonry import *
from scipy.ndimage import gaussian_filter1d as g1
import texprep
UP = np.array([0, 0, 1.])
class Line:
    def __init__(s, L, near, slope=None):
        W = L['wall']; ws = L['ws']; q = np.arange(0, ws[-1], .5); s.C = np.stack([g1(np.interp(q, ws, W[:, i]), 14) for i in (0, 1)], -1); nx, ny, nh, _, _ = near; s.F2 = Field(L['x'][0], L['y'][0], 2., L['H']); s.F1 = Field(nx[0], ny[0], nx[1]-nx[0], nh); s.Fs = Field(slope[0][0], slope[1][0], 1., slope[2]) if slope else None
        gz = s.ground(s.C[:, 0], s.C[:, 1]); t = np.gradient(s.C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; s.t = t; s.r = np.c_[t[:, 1], -t[:, 0]]
        side = np.maximum(s.ground(*(s.C+s.r*2.6).T), s.ground(*(s.C-s.r*2.6).T)); z = g1(np.maximum(gz, side), 9)+4.3+.7*fbm(q/90, 0, 3, 5); s.zd = g1(z, 6); ds = np.r_[0, np.cumsum(np.sqrt((np.diff(s.C, axis=0)**2).sum(1)+np.diff(s.zd)**2))]
        s.q, s.u = q, ds; s.L = ds[-1]; s.sl = np.gradient(s.zd)/np.maximum(np.hypot(*np.gradient(s.C, axis=0).T), 1e-6)
    def ground(s, x, y): x = np.asarray(x, float); y = np.asarray(y, float); z = s.F2(x, y); z = np.where(s.Fs.inside(x, y, 6), s.Fs(x, y), z) if s.Fs else z; return np.where(s.F1.inside(x, y, 6), s.F1(x, y), z)
    def at(s, u): i = np.interp(u, s.u, np.arange(len(s.u))); g = lambda a: np.interp(i, np.arange(len(a)), a); return g(s.C[:, 0]), g(s.C[:, 1]), g(s.zd), g(s.t[:, 0]), g(s.t[:, 1]), g(s.sl)
    def u_of_s(s, d): return float(np.interp(d, s.q, s.u))
    def face(s, side, off, batter=0., u0=0., u1=None):
        """side +1 right, -1 left (outward). u runs so that outward = along x up. off: distance of the face from the centre line."""
        def f(u, z):
            v = u0+u if side*off_sign > 0 else u1-u; x, y, zd, tx, ty, sl = s.at(v); c = 1/np.sqrt(1+sl*sl); d = 1. if side*off_sign > 0 else -1.; o = np.c_[ty, -tx, 0*tx]*side*off_sign; w = off+np.maximum(-z, 0)*batter; ex = side*w; p = np.c_[x+ty*ex, y-tx*ex, zd+z]; a = np.c_[tx*c, ty*c, sl*c]*d; up = np.c_[-sl*c*tx, -sl*c*ty, c]*c[:, None]; return p, a, o, up
        off_sign = 1.
        return f
    def inner(s, side, off, u0, u1):
        """inside face of a parapet: looks towards the centre line"""
        def f(u, z):
            v = u0+u if side < 0 else u1-u; x, y, zd, tx, ty, sl = s.at(v); c = 1/np.sqrt(1+sl*sl); d = 1. if side < 0 else -1.; o = -np.c_[ty, -tx, 0*tx]*side; p = np.c_[x+ty*side*off, y-tx*side*off, zd+z]; a = np.c_[tx*c, ty*c, sl*c]*d; up = np.c_[-sl*c*tx, -sl*c*ty, c]*c[:, None]; return p, a, o, up
        return f
HW, PT = 2.35, .385                                                       # half width at the walkway, parapet thickness
TOWERS = [  # distance along the flight side of the wall (m), length, width, height above walkway, kind
    (505, 10.5, 10.0, 6.2, 'house'), (742, 9.6, 9.4, 5.6, 'whole'), (883, 9.2, 9.0, 5.8, 'ruin'), (1040, 11.5, 11.0, 7.0, 'whole'), (1196, 9.0, 9.0, 5.5, 'ruin'), (1331, 11.0, 10.5, 7.2, 'whole'), (1478, 9.4, 9.2, 5.6, 'half'), (1620, 9.8, 9.6, 6.0, 'whole'), (1788, 11.0, 10.4, 6.8, 'whole'), (1966, 9.6, 9.4, 5.8, 'ruin'), (2120, 9.6, 9.4, 5.8, 'whole'), (2272, 10.6, 10.2, 6.6, 'whole'), (2450, 9.6, 9.4, 5.6, 'half'), (2660, 9.6, 9.4, 6.0, 'whole'), (2836, 10.6, 10.0, 6.6, 'whole')]
def ruin_of(u): return ss(fbm(u/46, 3.3, 4, 301)+.0002*(u-500), .02, .30)
class Merlons:
    """The battlement of one side, merlon by merlon: no two are the same length or height, one in five is broken, a few runs are rebuilt in newer brick."""
    H = 1.74; SILL = .98
    def __init__(s, G, side):
        r = np.random.default_rng(61+side); n = int(G.L/1.6); s.G = G; s.ln = np.clip(r.normal(1.56, .27, n), 1.0, 2.25); s.gap = np.clip(r.normal(.56, .06, n), .44, .72); s.a = np.r_[0, np.cumsum(s.ln+s.gap)[:-1]]; s.b = s.a+s.ln; m = (s.a+s.b)/2; k = np.interp(m, G.u, np.abs(G.sl)); s.k = ss(k, .14, .30)*.92; s.zm = np.interp(m, G.u, G.zd)
        s.h = s.H*(1+np.clip(r.normal(0, .045, n), -.10, .10)); rn = ruin_of(m+side*31); s.new = np.convolve(r.random(n) < .022, np.ones(5), 'same') > 0; bk = (r.random(n) < .13+.35*rn) & ~s.new; s.fr = np.where(bk, r.uniform(0, .85, n), 1.); s.sl = np.where(bk, r.uniform(-.55, .55, n), 0); s.lean = np.where(r.random(n) < .14, r.normal(0, .055, n), r.normal(0, .010, n)); s.p1 = (r.random(n) < .90) & ~(bk & (s.fr < .1)); s.p2 = (r.random(n) < .78) & (s.fr > .8); s.c1 = m+r.normal(0, .07, n); s.c2 = m+r.normal(0, .05, n); s.w1 = r.uniform(.20, .27, n); s.arch = r.random(n) < .5
    def i(s, v): return np.clip(np.searchsorted(s.a, v, 'right')-1, 0, len(s.a)-1)
    def off(s, v, i=None): i = s.i(v) if i is None else i; return (s.zm[i]-np.interp(v, s.G.u, s.G.zd))*s.k[i]                       # merlons stand level where the walkway climbs
    def top(s, v):
        v = np.asarray(v, float); i = s.i(v); t = (v-s.a[i])/s.ln[i]-.5; h = s.SILL+(s.h[i]-s.SILL)*np.clip(s.fr[i]+s.sl[i]*t+(s.fr[i] < 1)*.55*fbm(v/.45, 2.2, 3, 343), 0, 1); return h+s.off(v, i)
    def leaning(s, v): return s.lean[s.i(v)]
    def holes(s, u0, u1):
        o = []
        for i in np.where((s.a > u0-.05) & (s.b < u1+.05))[0]:
            z = s.off(s.c1[i], i)
            if s.p1[i]: o.append((s.c1[i], .24+z, s.w1[i], .32, False))
            if s.p2[i]: o.append((s.c2[i], 1.03+s.off(s.c2[i], i), .27, .36, bool(s.arch[i])))
        return o
    def gaps(s, u0, u1): q = (s.b > u0) & (s.b+s.gap < u1); return np.c_[s.b[q], (s.b+s.gap)[q]]
def section(G, P, rng, u0, u1, scale, M):
    """One stretch of wall between towers."""
    L = u1-u0; du = np.arange(u0, u1, .5); x, y, zd, tx, ty, sl = G.at(du)
    for side in (-1, 1):
        plain = side < 0; R_ = M[side]; gr = G.ground(x+ty*side*2.75, y-tx*side*2.75)-zd; gr = np.minimum(gr, -.6); V = (lambda u, side=side: u0+u if side > 0 else u1-u); f = (lambda u, V=V: np.interp(V(u), du, gr)); dr = u0+2+np.cumsum(rng.uniform(6.5, 15.5, int(L/7)+2)); dr = dr[dr < u1-1.5]
        def stain(u, z, V=V, dr=dr): return np.ones(len(u)) if not (plain and len(dr)) else 1-.5*np.exp(-(np.min(np.abs(V(u)[:, None]-dr[None]), 1)/(.16+.05*np.maximum(-z, 0)))**2)*ss(-z, 0, .5)*ss(z, -5.5, -1)
        newer = lambda u, V=V, side=side: (fbm(V(u)/9+side*50, 0*u, 2, 320) > .30).astype(float); new = lambda u, z, V=V: newer(u, V)*(z > -2.2)
        lay(P, rng, G.face(side, HW, .055, u0, u1), L, np.floor(gr.min()/CH/scale-3)*CH*scale, 0., 11+side, bottom=lambda u, f=f: f(u)-.45, stone_to=(lambda u, f=f: f(u)+.95+.45*fbm(u/13, side, 2, 7)) if scale == 1 else None, scale=scale, new=new, stain=stain, pockets=.55, thick=BD if scale == 1 else .3)
        n = int(L/CL/scale); uu = (np.arange(n)+.5)*L/n; p, a, o, up = G.face(side, HW, 0, u0, u1)(uu, np.full(n, .03)); k = rng.random(n) > .05; P.add('brick', (p-o*(.10-.045))[k], np.stack([a, -o, up], -1)[k], (L/n-.012, .2, CH*1.05), tints(rng, uu, uu*0, 33)[k]*.95)          # string course at walkway level
        hs = 1.35 if plain else 2.1; z0 = -2*CH*scale; hole = [] if plain or scale != 1 else R_.holes(u0, u1); gp = R_.gaps(u0, u1)
        def rel_top(v, side=side):
            v = np.asarray(v, float); r = ruin_of(v+side*31)*(.9 if plain else 1); br = fbm(v/2.1, side*7., 4, 340)+.6*fbm(v/8, side*3., 3, 341); q = 1-r*np.clip(.42+1.25*br, 0, .97)
            return (1.35 if plain else R_.top(v))*np.where(q > .9, 1, q)
        for inner in (False, True):
            fb = G.inner(side, HW-PT, u0, u1) if inner else G.face(side, HW, 0, u0, u1); rev = (side > 0) if not inner else (side < 0); W_ = (lambda u, rev=rev: u0+u if rev else u1-u)
            def fr(u, z, fb=fb, W_=W_, sg=-1 if inner else 1): p, a, o, up = fb(u, z); return (p if plain else p+o*(sg*R_.leaning(W_(u))*np.maximum(z-.85, 0))[:, None]), a, o, up
            iv = gp-u0 if rev else np.sort(u1-gp, axis=1)[::-1]; hl = [(h[0]-u0 if rev else u1-h[0],)+h[1:] for h in hole]
            lay(P, rng, fr, L, z0, hs+3.2, 50+side*3+inner, top=lambda u, W_=W_: rel_top(W_(u)), scale=scale, new=(lambda u, z, W_=W_: newer(u, W_)) if plain else (lambda u, z, W_=W_: np.maximum(R_.new[R_.i(W_(u))].astype(float), newer(u, W_))), cuts=None if plain else (iv, .98), holes=hl, pockets=.30, relief=.8, thick=.19 if scale == 1 else .195)
            if hl and not inner:                                           # lintels and sills of the loopholes, cut brick
                h = np.array([q[:4] for q in hl]); m = len(h)
                for zz, wd in ((h[:, 1]+h[:, 3]+.045, .20), (h[:, 1]-.045, .12)): p, a, o, up = fr(h[:, 0], zz); P.add('brick', p-o*.10, np.stack([a, -o, up], -1), np.c_[h[:, 2]+wd, np.full(m, .215), np.full(m, .09)], mix(TAN, GREY, .4)*np.exp(rng.normal(0, .14, (m, 1))))
        # copings, only where the top is whole
        n = int(L/(.42*scale)); v = u0+(np.arange(n)+.5)*L/n; r = ruin_of(v+side*31); br = fbm(v/2.1, side*7., 4, 340)+.6*fbm(v/8, side*3., 3, 341); i = R_.i(v); ok = (r*np.clip(.42+1.25*br, 0, .97) < .10) & (rng.random(n) > .05)
        if not plain: ok &= (v < R_.b[i]-.10) & (v > R_.a[i]+.10) & (R_.fr[i] == 1)
        v = v[ok]
        if len(v): h = rel_top(v); h2 = rel_top(v+.05); p, a, o, up = G.face(1, 0, 0, 0, 0)(v, h); ln_ = np.zeros(len(v)) if plain else R_.leaning(v)*(h-.85); p = p+np.c_[o[:, 0], o[:, 1], 0*v]*(side*(HW-PT/2+ln_))[:, None]; tl = np.clip((h2-h)/.05, -1.2, 1.2); a = np.c_[a[:, 0], a[:, 1], 0*v]; a /= np.linalg.norm(a, axis=1)[:, None]; sv = np.interp(v, du, sl); a = a+UP*(tl+sv)[:, None]; a /= np.linalg.norm(a, axis=1)[:, None]; up2 = np.cross(a, np.cross(UP, a)); up2 /= np.linalg.norm(up2, axis=1)[:, None]; P.add('cope', p+up2*.05, np.stack([a, np.cross(up2, a), up2], -1), (L/n*1.03, PT+.09, .17), mix(GREY*1.1, LIME*.9, rng.random((len(v), 1))*.5)*np.exp(rng.normal(0, .12, (len(v), 1))))
        if plain and len(dr): n = len(dr); p, a, o, up = G.face(1, 0, 0, 0, 0)(dr, np.full(n, -.12)); o = -o; ln_ = np.where(rng.random(n) < .28, rng.uniform(.32, .55, n), rng.uniform(.85, 1.02, n)); dn = rng.normal(-.05, .03, n)[:, None]; ax0 = o+UP*dn; P.add('stone', p+o*(HW-.18+ln_/2)[:, None], np.stack([ax0, np.cross(UP, ax0), np.tile(UP, (n, 1))], -1), np.c_[ln_, np.full(n, .25), np.full(n, .19)], STONE*1.1)                # stone spouts, some snapped off
    # walkway: floor bricks where it is gentle, stairs with landings where it is steep
    v = u0; V = 2*(HW-PT); wearf = lambda w: np.exp(-((np.asarray(w)-V/2)/.62)**2); lost = lambda u, w: (fbm(u/3.1, w/1.4, 4, 360)+.55*(ruin_of(u)-.55)) < .16; steep = np.abs(G.sl) > .20; i0 = int(np.searchsorted(G.u, u0))
    while v < u1-.02:
        i = min(int(np.searchsorted(G.u, v)), len(steep)-1); j = i
        while j < len(steep)-1 and steep[j] == steep[i] and G.u[j] < u1: j += 1
        e = min(max(G.u[j], v+1.0), u1); e = u1 if u1-e < 1 else e
        if not steep[i] or scale != 1:
            def fr(u, w, v=v): x_, y_, z_, a_, b_, s_ = G.at(v+u); c = 1/np.sqrt(1+s_*s_); t = np.c_[a_*c, b_*c, s_*c]; r = np.c_[b_, -a_, 0*a_]; return np.c_[x_, y_, z_]+r*(w-V/2)[:, None], t, r*-1, np.cross(t, r*-1)
            if scale == 1: paving(P, rng, lambda u, w, fr=fr: fr(u, V-w), e-v, V, 361, keep=lambda u, w, v=v: lost(v+u, w), wear=lambda u, w: wearf(w))
            else: n = int((e-v)/.8)+1; q = (np.arange(n)+.5)*(e-v)/n; I, K_ = np.meshgrid(q, (np.arange(5)+.5)*V/5); I, K_ = I.ravel(), K_.ravel(); p, a, b, up = fr(I, K_); P.add('slab', p-up*.045, np.stack([a, b, up], -1), ((e-v)/n, V/5, .09), floor_tint(rng, I+v, K_, 361))
        else: stairs(G, P, rng, v, e, V, wearf, lost)
        v = e
    # solid core just behind the bricks
    e = np.arange(u0, u1+.99, 1.); x_, y_, z_, a_, b_, s_ = G.at(e); m = len(e); nn = fbm(e/2, 1., 3, 370)*.05; Q = []; dp = -.16-.30*ss(np.abs(s_), .15, .3)
    for off, dz in ((-(HW+.42), -9.), (-(HW-.22), -.10), (-(HW-PT-.02), -.12), (0, None), (HW-PT-.02, -.12), (HW-.22, -.10), (HW+.42, -9.)): Q.append(np.c_[x_+b_*off, y_-a_*off, z_+(dp if dz is None or abs(off) < HW-.3 else dz)+nn])
    Q = np.concatenate(Q); i = np.arange(m-1); F = []
    for r in range(6): p = r*m+i; F += [np.c_[p, p+m, p+m+1], np.c_[p, p+m+1, p+1]]
    col = np.repeat([[.17, .14, .105]], len(Q), 0)*(1+.5*fbm(Q[:, 0]/1.3, Q[:, 1]/1.3, 3, 371))[:, None]; g = ss(fbm(Q[:, 0]/2.2, Q[:, 1]/2.2, 3, 372), -.1, .2)[:, None]; col = mix(col, np.array([.13, .15, .05]), g*.7); return Q, np.concatenate(F), col
def stairs(G, P, rng, u0, u1, V, wearf, lost):
    """Steps over the full width: straight front edges, rises of 14 to 34 cm, treads of their own depth, a landing now and then."""
    s = np.arange(u0, u1+.24, .25); x, y, z, tx, ty, sl = G.at(s); hx = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; sg = 1 if z[-1] >= z[0] else -1; m = float(np.mean(np.abs(sl))); e = [0.]; n = 0; nl = rng.integers(7, 16)
    while e[-1] < hx[-1]-.05:
        k = float(np.interp(e[-1], hx, np.abs(sl))); d = np.clip(rng.uniform(.17, .27)/max(k, .12), .24, .85)*rng.uniform(.88, 1.14); n += 1
        if n >= nl and k < .55: d = max(d, rng.uniform(.95, 1.5)); n = 0; nl = rng.integers(7, 16)
        e.append(min(e[-1]+d, hx[-1]))
    e = np.array(e); g = lambda a, q: np.interp(q, hx, a); lo, hi = e[:-1], e[1:]; mid = (lo+hi)/2; zt = g(z, mid)+rng.normal(0, .008, len(mid)); fe = lo if sg > 0 else hi; prev = np.r_[zt[0]-.2, zt[:-1]] if sg > 0 else np.r_[zt[1:], zt[-1]-.2]
    A = []; 
    for q in range(len(mid)):
        t = np.array([g(tx, mid[q]), g(ty, mid[q]), 0]); t /= np.linalg.norm(t); r = np.array([t[1], -t[0], 0]); c = np.array([g(x, fe[q]), g(y, fe[q]), 0]); back = t*sg; D = hi[q]-lo[q]; uq = float(np.interp(fe[q], hx, s)); ris = max(zt[q]-prev[q], .08); nr = max(1, int(np.ceil((ris-.02)/.104))); ch = max(.085, min(.104, ris/nr)); nc = int(V/.382); rowd = .192; nd = max(1, int(round(D/rowd))); rd = D/nd
        for k in range(nr):                                                # courses of the front, then the tread behind the top one
            rows = nd if k == 0 else 1
            for d in range(rows):
                sh = rng.random()*.382; a = np.arange(-1, nc+2)*.382+sh; l, h = np.maximum(a, 0), np.minimum(a+.382, V); ok = h-l > .04; l, h = l[ok], h[ok]; w = (l+h)/2; m_ = len(w); wr = wearf(w)*(k == 0); kp = lost(np.full(m_, uq), w) if k == 0 else np.ones(m_, bool); zz = zt[q]-k*ch-.045-.016*wr*(d == 0)-.006*wr+rng.normal(0, .0012, m_); p = c+np.outer(w-V/2, r)+back*((d+.5)*rd-(.012 if d == 0 and k == 0 else 0)); p[:, 2] = zz; T = floor_tint(rng, w+uq*3.1, w*0+uq, 363, wr)*(1.0 if k == 0 else .92); ax = np.tile(np.stack([r, -back if False else np.cross(UP, r), UP], -1), (m_, 1, 1)); A.append((p[kp], ax[kp], np.c_[h-l-.007, np.full(m_, rd-(.006 if rows > 1 else 0)), np.full(m_, ch-.008 if k else .09)][kp], T[kp]))
        P.add('mortar', (c+back*(D/2+.012)+UP*(zt[q]-.062-(ris+.25)/2))[None], np.stack([r, np.cross(UP, r), UP], -1)[None], (V, D-.012, ris+.25), LIME*.85)
    p, a, z_, t = (np.concatenate(k) for k in zip(*A)); P.add('slab', p, a, z_, t)
def box_mesh(c, ax, size): return c+(BOXV*size)@ax, BOXF
def tower(G, P, rng, u, la, wi, hb, kind, scale, parts):
    x, y, zd, tx, ty, sl = (float(q[0]) for q in G.at(np.array([u]))); t = np.array([tx, ty, 0]); r = np.array([ty, -tx, 0]); c = np.array([x, y, 0]); cs = [(-la/2, wi/2, t, la), (la/2, wi/2, -r, wi), (la/2, -wi/2, -t, la), (-la/2, -wi/2, r, wi)]; sd = int(u); ruined = kind in ('ruin', 'half'); fl = zd+.05; Hb = round(hb/CH)*CH
    zt = lambda off, f=1: np.interp(u+off, G.u, G.zd)
    for k, (a, b, d, L) in enumerate(cs):
        o = c+t*a+r*b; o[2] = fl; F = plane(o, d); g = lambda uu, o=o, d=d: G.ground(o[0]+d[0]*uu, o[1]+d[1]*uu)-fl; q = np.linspace(0, L, 24); gq = g(q); z0 = np.floor((gq.min()-.8)/CH/scale)*CH*scale; along = k in (0, 2); op = []; end = 1 if k == 1 else -1; sill = round(2.0/CH)*CH
        if along: nw = 4 if L > 9.9 else 3; op += [(L*(.5+(i-(nw-1)/2)*(.215 if nw == 4 else .27)), sill, .80, 1.62) for i in range(nw)]
        else: dz = np.round((zt(end*(la/2+.3))-fl)/CH)*CH; op += [(L/2, dz, 1.06, 2.2), (L/2-2.5, sill, .78, 1.55), (L/2+2.5, sill, .78, 1.55)]
        fs = [arch(*v) for v in op]; fo = lambda uu, z, fs=fs: np.any([f(uu, z) for f in fs], 0)
        if ruined:
            sev = 1. if kind == 'ruin' else (.35 if k in (0, 3) else .95); tp = lambda uu, L=L, sev=sev, k=k: Hb*np.clip(1-sev*(.30+1.15*fbm(uu/2.3+k*9, sd*.37, 4, 400+sd)+.42*np.clip(1-np.minimum(uu, L-uu)/1.6, -1, .3)*-1), .12, 1.0)
        else: tp = None
        lay(P, rng, F, L, z0, Hb, 500+sd+k, top=tp, bottom=lambda uu, g=g: g(uu)-.5, stone_to=(lambda uu, g=g: np.maximum(g(uu)+2.3, -2.6)) if scale == 1 else None, scale=scale, pockets=.75 if ruined else .45, thick=BD if scale == 1 else .3, holes=[v+(True,) for v in op], corner=k)
        for i, v in enumerate(op):
            if tp is None or tp(np.array([v[0]]))[0] > v[1]+v[3]+.3: opening(P, rng, F, *v, scale=scale, sill=along or i > 0)
        # wall thickness behind the bricks: panels with the openings left out, and the tunnel of each opening
        ce = .16; nu, nz = int(L/ce), int((Hb+2)/ce); U_, Z_ = np.meshgrid((np.arange(nu)+.5)*L/nu, (np.arange(nz)+.5)*(Hb+2)/nz-2); w = ~np.any([(np.abs(U_-v[0]) < v[2]/2+.12) & (Z_ > v[1]-.06) & (Z_ < v[1]+v[3]+.10) for v in op], 0)
        if tp is not None: w &= Z_ < tp(U_)-.12
        a3 = np.array(d); n3 = np.cross(a3, UP); qv = []
        for dep, flip in ((.20, 0), (1.05, 1)):
            uu, zz = U_[w], Z_[w]; hu, hz = L/nu/2*1.01, (Hb+2)/nz/2*1.01
            for du_, dz_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): qv.append(o+np.outer(uu+du_*hu, a3)+np.outer(zz+dz_*hz, UP)-n3*dep)
        Q_ = np.stack([np.stack(qv[:4], 1), np.stack(qv[4:], 1)], 0).reshape(-1, 3); parts.append((Q_, np.arange(len(Q_)//4)[:, None]*4+np.array([[0, 1, 2, 3]]), np.array([.27, .20, .135])*(1+.5*fbm(Q_[:, 0]+Q_[:, 1], Q_[:, 2]*2, 3, 410))[:, None]))
        for cu, zs, ww, hh in op:
            th = np.linspace(0, np.pi, 11); rr = ww/2+(.02 if scale == 1 else 0); pr = np.r_[[[cu+rr, zs-.02]], np.c_[cu+rr*np.cos(th), zs+hh-ww/2+rr*np.sin(th)], [[cu-rr, zs-.02]], [[cu+rr, zs-.02]]]; A_ = o+np.outer(pr[:, 0], a3)+np.outer(pr[:, 1], UP); qd = np.stack([A_[:-1]-n3*.16, A_[1:]-n3*.16, A_[1:]-n3*1.06, A_[:-1]-n3*1.06], 1)
            if tp is not None: qd = qd[qd[:, :, 2].max(1) < fl+tp(np.full(len(qd), cu))-.1]
            parts.append((qd.reshape(-1, 3), np.arange(len(qd))[:, None]*4+np.array([[0, 1, 2, 3]]), np.repeat([[.33, .25, .17]], len(qd)*4, 0)))
        if ruined:                                                        # broken top: rubble core and the inner face
            n = int(L/.36); uu = rng.uniform(.1, L-.1, n*5); de = rng.uniform(.25, 1.0, n*5); tt = tp(uu); ok = ~fo(uu, tt-.2); p = o+np.outer(uu, a3)-np.outer(de, n3)+np.outer(tt-.10-rng.random(n*5)*.3, UP); an = rng.uniform(0, 6.28, n*5); A = np.stack([np.c_[np.cos(an), np.sin(an), rng.normal(0, .25, n*5)], np.c_[-np.sin(an), np.cos(an), rng.normal(0, .25, n*5)], np.c_[rng.normal(0, .2, (n*5, 2)), np.ones(n*5)]], -1); P.add('brick', p[ok], A[ok], np.c_[np.full(n*5, .37), np.full(n*5, .18), np.full(n*5, .1)][ok]*rng.uniform(.6, 1.1, (ok.sum(), 1)), tints(rng, uu, tt, 77)[ok]); oi = o+a3*L-n3*1.05; lay(P, rng, plane(oi, -a3), L, .0, Hb, 600+sd+k, holes=[(L-v[0],)+v[1:]+(True,) for v in op], top=lambda uu, L=L, tp=tp: tp(L-uu)-.1, scale=scale, pockets=.8)
        else:
            for j, (pr, dz) in enumerate(((.06, 0), (.135, CH), (.15, 2*CH), (.09, 3*CH))):       # cornice: a flat course, a course set on edge like saw teeth, two flat courses
                if j == 1 and scale == 1: n = int(L/.262); uu = (np.arange(n)+.5)*L/n; p, a_, o_, up_ = F(uu, np.full(n, Hb+dz+CH/2)); h_ = 2**-.5; P.add('half', p-o_*(.131-pr), np.stack([(a_-o_)*h_, (-o_-a_)*h_, up_], -1), (BD, BD, CH-.010), tints(rng, uu, uu*0+Hb, 88)*.95); P.add('mortar', p-o_*.11, np.stack([a_, -o_, up_], -1), (L/n, .2, CH), LIME*.8); continue
                n = int(L/CL/scale); uu = (np.arange(n)+.5)*L/n; k_ = rng.random(n) > .02; p, a_, o_, up_ = F(uu, np.full(n, Hb+dz+CH/2)); P.add('brick', (p-o_*(.15-pr))[k_], np.stack([a_, -o_, up_], -1)[k_], (L/n-.010, .3, CH-.009), tints(rng, uu, uu*0+Hb, 88)[k_]*.95)
            z1 = Hb+4*CH; hp = round(1.72/CH)*CH; nm = max(3, round(L/2.35)); rg = np.random.default_rng(sd*7+k); ed = np.sort((np.arange(1, nm)+rg.uniform(-.09, .09, nm-1))*L/nm); cr = np.c_[ed-.28, ed+.28]; bd = np.r_[0, ed, L]; cm = (bd[1:]+bd[:-1])/2; fr_ = np.where(rg.random(nm) < .16, rg.uniform(.05, .7, nm), 1.); hh_ = hp*(1+np.clip(rg.normal(0, .03, nm), -.07, .07)); cre = lambda uu: np.any([(uu > a) & (uu < b) for a, b in cr], 0); im = lambda uu: np.clip(np.searchsorted(ed, uu), 0, nm-1); br = lambda uu: z1+np.where(fr_[im(uu)] < 1, .95+(hp-.95)*np.clip(fr_[im(uu)]+.6*fbm(uu/.5+k*5, sd*.7, 3, 430), 0, 1), hh_[im(uu)]); hl = [(v, z1+.27, .24, .32, False) for v in cm]+[(v, z1+1.03, .26, .36, True) for v, f_ in zip(cm, fr_) if f_ == 1]; hl = hl if scale == 1 else []
            lay(P, rng, F, L, z1, z1+hp+.3, 700+sd+k, top=br, scale=scale, pockets=.3, cuts=(cr, z1+.95), holes=hl, corner=k); lay(P, rng, plane(o+a3*(L-PT)-n3*PT, -a3), L-2*PT, z1-.3, z1+hp+.3, 740+sd+k, holes=[(L-PT-h[0],)+h[1:] for h in hl], top=lambda uu, L=L: br(L-PT-uu), scale=scale, pockets=.3, cuts=(np.sort(L-PT-cr, axis=1)[::-1], z1+.95))
            n = int(L/.42); uu = (np.arange(n)+.5)*L/n; ok = ~cre(uu) & (fr_[im(uu)] == 1) & (rng.random(n) > .04); p, a_, o_, up_ = F(uu, br(uu)); P.add('cope', (p-o_*(PT/2)+up_*.06)[ok], np.stack([a_, -o_, up_], -1)[ok], (L/n*1.02, PT+.09, .17), mix(GREY*1.1, LIME*.9, rng.random((ok.sum(), 1))*.5))
    ax = np.array([t, r*-1, UP]); hz = zd+.05
    if ruined: V, F_ = box_mesh(c+UP*(hz-.4), ax, np.array([la-.6, wi-.6, .8])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.20, .165, .11]], 8, 0)))
    else:
        V, F_ = box_mesh(c+UP*(hz+Hb+.03), ax, np.array([la-.5, wi-.5, .35])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.19, .165, .13]], 8, 0))); V, F_ = box_mesh(c+UP*(hz-.2), ax, np.array([la-.6, wi-.6, .4])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.2, .17, .13]], 8, 0)))
        o = c+UP*(hz+Hb+.33)-t*(la/2-PT)+r*(wi/2-PT); T_ = lambda q, n: np.tile(q, (n, 1))
        if scale == 1: paving(P, rng, lambda a, b: (o+np.outer(a, t)-np.outer(b, r), T_(t, len(a)), T_(-r, len(a)), T_(UP, len(a))), la-2*PT, wi-2*PT, 450+sd, keep=lambda a, b: fbm(a/2, b/2, 3, 451+sd) < .3)
        else: V, F_ = box_mesh(c+UP*(hz+Hb+.24), ax, np.array([la-.7, wi-.7, .12])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([FLOOR], 8, 0)))
        if kind == 'house': house(P, rng, c+UP*(hz+Hb+.34), t, r, la*.62, wi*.56, scale, parts)
    if ruined:                                                            # fallen bricks inside and downhill
        n = 1500; a = rng.uniform(-la/2+1, la/2-1, n); b = rng.uniform(-wi/2+1, wi/2-1, n); p = c+np.outer(a, t)+np.outer(b, r)+UP*(hz)+np.outer(rng.random(n)**2*.7*np.exp(-((np.minimum(la/2-np.abs(a), wi/2-np.abs(b))-1)/1.2)), UP); loose(P, rng, p)
def loose(P, rng, p):
    n = len(p); an = rng.uniform(0, 6.28, n); A = np.stack([np.c_[np.cos(an), np.sin(an), rng.normal(0, .3, n)], np.c_[-np.sin(an), np.cos(an), rng.normal(0, .3, n)], np.c_[rng.normal(0, .28, (n, 2)), np.ones(n)]], -1); P.add('brick', p, A, np.c_[np.full(n, .37), np.full(n, .18), np.full(n, .095)]*rng.uniform(.4, 1.05, (n, 1)), tints(rng, p[:, 0], p[:, 1], 78))
def house(P, rng, o, t, r, L, W, scale, parts):
    """The watch house on the deck, about 60 percent of its width: brick walls, a hanging curved roof in rows of half round tiles, drip tiles, a stacked ridge."""
    H = round(2.6/CH)*CH; rise = .36*W+.35; ov = .55; cs = [(-L/2, W/2, t, L), (L/2, W/2, -r, W), (L/2, -W/2, -t, L), (-L/2, -W/2, r, W)]
    prof = lambda s: rise*(1-np.clip(s, 0, None))**1.32 if np.ndim(s) == 0 else rise*np.sign(1-s)*np.abs(1-s)**1.32          # height over the wall top at a share s of the half width: steep at the ridge, flatter at the eaves
    for k, (a, b, d, l) in enumerate(cs):
        op = [(l/2, 0., 1.10, 2.05)]+([(l/2-l*.29, .85, .72, 1.05), (l/2+l*.29, .85, .72, 1.05)] if l > 5 else []) if k == 2 else [(l/2-l*.27, .85, .72, 1.05), (l/2+l*.27, .85, .72, 1.05)] if k == 0 else [(l/2, .85, .72, 1.05)]
        gab = (lambda uu, l=l: H+prof(np.abs(uu-l/2)/(l/2))-.10) if k in (1, 3) else (lambda uu: 0*uu+H); F = plane(o+t*a+r*b, d); lay(P, rng, F, l, 0, H+rise, 900+k, holes=[v+(True,) for v in op], top=gab, scale=scale, pockets=.0, tint=1.0, corner=k)
        for i, v in enumerate(op): opening(P, rng, F, *v, scale=scale, sill=not (k == 2 and i == 0), rings=1)
        if k in (0, 2) and scale == 1:                                     # two stepped courses under the eaves
            for j in range(3): n = int(l/CL); uu = (np.arange(n)+.5)*l/n; p, a_, o_, up_ = F(uu, np.full(n, H-(2.5-j)*CH)); P.add('brick', p-o_*(.15-.055*(j+1)), np.stack([a_, -o_, up_], -1), (l/n-.008, .3, CH-.008), tints(rng, uu, uu*0, 91))
    V, F_ = box_mesh(o+UP*(H/2+.02), np.array([t, -r, UP]), np.array([L-1.2, W-1.2, H-.05])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.05, .042, .035]], 8, 0)))
    LL = L+.5; ns = 14; s = np.linspace(0, 1+ov/(W/2), ns); h = prof(s); row = .235; nr = int(LL/row); tl = .28
    for sg in (-1, 1):
        ln = np.r_[0, np.cumsum(np.hypot(np.diff(s)*W/2, np.diff(h)))]; e = o+np.outer(s*W/2*sg, r)+np.outer(H+h+.10, UP); q = np.stack([e[:-1]-t*LL/2, e[1:]-t*LL/2, e[1:]+t*LL/2, e[:-1]+t*LL/2], 1); parts.append((q.reshape(-1, 3), np.arange(ns-1)[:, None]*4+np.array([[0, 1, 2, 3]]), np.repeat([[.085, .082, .080]], 4*(ns-1), 0))); q2 = q-UP*.12; parts.append((q2.reshape(-1, 3), np.arange(ns-1)[:, None]*4+np.array([[0, 1, 2, 3]]), np.repeat([[.10, .07, .05]], 4*(ns-1), 0)))
        nt = int(ln[-1]/tl); I, K_ = np.meshgrid(np.arange(nr+1), np.arange(nt)); I, K_ = I.ravel(), K_.ravel(); lm = (K_+.5)*ln[-1]/nt; g = lambda A, l_: np.interp(l_, ln, A); dy, dz = (g(s, lm+.05)-g(s, lm-.05))*W/2, g(h, lm+.05)-g(h, lm-.05); dl = np.hypot(dy, dz); dn = np.outer(dy/dl*sg, r)+np.outer(dz/dl, UP); nm = np.cross(np.tile(t, (len(lm), 1)), dn); nm *= np.sign(nm[:, 2:]); base = o+np.outer(g(s, lm)*W/2*sg, r)+np.outer(H+g(h, lm)+.10, UP); T = np.array([.215, .212, .205])*np.exp(rng.normal(0, .20, (len(lm), 1)))*(1+.5*fbm(lm, I*.4, 3, 95))[:, None]; T = mix(T, np.array([.17, .19, .10]), (.6*ss(fbm(lm*.8, I*.3, 3, 96), .15, .4))[:, None]); al = (I*LL/nr-LL/2)[:, None]*t
        P.add('tile', base+al+nm*.045, np.stack([dn, np.cross(nm, dn), nm], -1), np.c_[np.full(len(lm), ln[-1]/nt*1.03), np.full(len(lm), .15), np.full(len(lm), .085)], T)          # round cover tiles
        j = I < nr; P.add('half', (base+al+t*(LL/nr/2)-nm*.012+dn*.02)[j], np.stack([dn, np.cross(nm, dn), nm], -1)[j]+0, np.c_[np.full(len(lm), ln[-1]/nt*1.06), np.full(len(lm), .125), np.full(len(lm), .03)][j], T[j]*.72)          # pan tiles between them
        n = nr+1; p = o+np.outer(np.full(n, s[-1]*W/2*sg), r)+np.outer(np.full(n, H+h[-1]+.115), UP)+np.outer(np.arange(n)*LL/nr-LL/2, t); P.add('half', p+r*sg*.02, np.tile(np.stack([t, -r, UP], -1), (n, 1, 1)), (.145, .03, .145), np.array([.24, .235, .225])); n = nr; P.add('half', p[:n]+t*LL/nr/2+r*sg*.015-UP*.045, np.tile(np.stack([t, -r, UP], -1), (n, 1, 1)), (.14, .025, .09), np.array([.21, .205, .195]))          # end discs and drip tiles
    top = o+UP*(H+rise+.10); n = int(LL/.36); a = (np.arange(n)+.5)*LL/n-LL/2; lift = .16*(2*np.abs(a)/LL)**5; B = np.tile(np.stack([t, -r, UP], -1), (n, 1, 1)); g_ = np.array([.205, .20, .192])
    for wd, zz, hh in ((.30, .05, .10), (.20, .14, .08), (.26, .21, .06), (.18, .29, .10)): P.add('brick', top+np.outer(a, t)+np.outer(zz+lift, UP), B, (LL/n-.006, wd, hh), g_*np.exp(rng.normal(0, .10, (n, 1))))
    P.add('tile', top+np.outer(a, t)+np.outer(.37+lift, UP), np.tile(np.stack([t, -r, UP], -1), (n, 1, 1)), (LL/n, .18, .09), g_)
    for sg in (-1, 1):                                                     # plain upturned ends of the ridge
        for q, (dx, dz, w, hh, an) in enumerate(((.0, .34, .34, .22, .25), (.09, .52, .30, .18, .75), (.13, .69, .22, .13, 1.25))): d = t*sg*np.cos(an)+UP*np.sin(an); P.add('brick', (top+t*sg*(LL/2-.12+dx)+UP*(dz+.10))[None], np.stack([d, np.cross(np.cross(d, r), d), np.cross(d, r)], -1)[None], (w, .15, hh), g_)
        for sd in (-1, 1): n = 7; q = (np.arange(n)+.5)/n*s[-1]; hh = np.interp(q, s, h); dq = np.gradient(hh, q*W/2); d = r*sd+UP*dq[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]; nm = np.cross(np.tile(t, (n, 1)), d); nm *= np.sign(nm[:, 2:]); P.add('brick', o+np.outer(np.full(n, sg*(LL/2-.10)), t)+np.outer(q*W/2*sd, r)+np.outer(H+hh+.10, UP)+nm*.12, np.stack([d, np.cross(nm, d), nm], -1), (s[-1]*W/2/n*1.10, .17, .20), g_)          # raised verges down the gables
def build(S, L, near, slope=None, umax=3100., fine=560., quick=False):
    S.mat('brick', 'brick', 'gran_c', 'gran_h', 1.1, .006, .42, .85, .02); S.mat('slab', 'brick', 'gran_c', 'gran_h', 1.3, .003, .40, .80, .025); S.mat('granite', 'brick', 'gran_c', 'gran_h', 2.1, .03, .8, .85, .02); S.mat('mortar', 'vcol', .95, .0); S.mat('core', 'vcol', .95, 0.)
    protos(S); G = Line(L, near, slope); rng = np.random.default_rng(3); P = Pile(); parts = []; T = [(G.u_of_s(s), la, wi, h, k) for s, la, wi, h, k in TOWERS]; u = G.u_of_s(318); base = G.u_of_s(300); M = {q: Merlons(G, q) for q in (-1, 1)}; cores = []; sc = lambda v: 1 if v-base < fine else 3
    for q in T+[(min(umax, G.L-2), 0, 0, 0, None)]:
        e = q[0]-q[1]/2
        while u < e-.5:                                                    # cut long runs so that the change of block size falls between runs
            v = min(e, u+90); cores.append(section(G, P, rng, u, v, sc(u), M)); u = v
        if q[4]: tower(G, P, rng, *q, sc(q[0]), parts); u = q[0]+q[1]/2
    # fallen bricks and stones at the foot of the wall
    n = 26000; v = rng.uniform(G.u_of_s(318), G.u_of_s(1000), n); k = rng.random(n) < .12+.88*ruin_of(v); v = v[k]; n = len(v); sd = np.where(rng.random(n) < .6, -1, 1); d = 2.6+rng.gamma(1.6, 1.3, n); x, y, _, tx, ty, _ = G.at(v); px, py = x+ty*sd*d, y-tx*sd*d; cl = fbm(px/2.5, py/2.5, 3, 480) > .02; px, py = px[cl], py[cl]; loose(P, rng, np.c_[px, py, G.ground(px, py)+.03])
    V = []; F = []; C = []; k = 0
    for q, f, c in cores: V.append(q); F.append(f+k); C.append(c); k += len(q)
    for q, f, c in parts: V.append(q); F += [f[:, [0, 1, 2]]+k, f[:, [0, 2, 3]]+k]; C.append(c); k += len(q)
    S.mesh('core', np.concatenate(V), np.concatenate(F), srgb8(np.clip(np.concatenate(C), 0, 1)), 'core'); n = P.flush(S, NVAR, 'wall', rng); print('blocks', n); return G
