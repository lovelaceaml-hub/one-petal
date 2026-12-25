"""The Great Wall between Jinshanling and Simatai: mapped line, brick by brick, with towers. Tower places between the mapped ones are estimated."""
from wgio import *
from gen import *
from masonry import *
from scipy.ndimage import gaussian_filter1d as g1
import texprep
UP = np.array([0, 0, 1.])
class Line:
    def __init__(s, L, near):
        W = L['wall']; ws = L['ws']; q = np.arange(0, ws[-1], .5); s.C = np.stack([g1(np.interp(q, ws, W[:, i]), 14) for i in (0, 1)], -1); nx, ny, nh, _, _ = near; s.F2 = Field(L['x'][0], L['y'][0], 2., L['H']); s.F1 = Field(nx[0], ny[0], .5, nh)
        gz = s.ground(s.C[:, 0], s.C[:, 1]); t = np.gradient(s.C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; s.t = t; s.r = np.c_[t[:, 1], -t[:, 0]]
        side = np.maximum(s.ground(*(s.C+s.r*2.6).T), s.ground(*(s.C-s.r*2.6).T)); z = g1(np.maximum(gz, side), 9)+4.3+.7*fbm(q/90, 0, 3, 5); s.zd = g1(z, 6); ds = np.r_[0, np.cumsum(np.sqrt((np.diff(s.C, axis=0)**2).sum(1)+np.diff(s.zd)**2))]
        s.q, s.u = q, ds; s.L = ds[-1]; s.sl = np.gradient(s.zd)/np.maximum(np.hypot(*np.gradient(s.C, axis=0).T), 1e-6)
    def ground(s, x, y): x = np.asarray(x, float); y = np.asarray(y, float); return np.where(s.F1.inside(x, y, 6), s.F1(x, y), s.F2(x, y))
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
UNIT = 2.14
def section(G, P, rng, u0, u1, scale, det):
    """One stretch of wall between towers."""
    L = u1-u0; du = np.arange(u0, u1, .5); x, y, zd, tx, ty, sl = G.at(du); H = 1.72
    for side in (-1, 1):
        gr = G.ground(x+ty*side*2.75, y-tx*side*2.75)-zd; gr = np.minimum(gr, -.6); f = (lambda u, side=side: np.interp(u0+u if side > 0 else u1-u, du, gr)); drains = u0+4+np.arange(0, L, 11.7)
        def stain(u, z, side=side): v = u0+u if side > 0 else u1-u; d = np.abs((v-u0-4+5.85) % 11.7-5.85); return 1-.45*np.exp(-(d/.35)**2)*ss(-z, 0, .5)*ss(z, -4.5, -1)*(side < 0)
        new = lambda u, z, side=side: (fbm(u/9+side*50, z/60, 2, 320) > .22).astype(float)
        lay(P, rng, G.face(side, HW, .055, u0, u1), L, np.floor(gr.min()/CH/scale-3)*CH*scale, 0., 11+side, bottom=lambda u, f=f: f(u)-.45, stone_to=(lambda u, f=f: f(u)+.75+.45*fbm(u/13, side, 2, 7)) if scale == 1 else None, scale=scale, new=new, stain=stain, pockets=.55, thick=BD if scale == 1 else .3)
        # string course at walkway level
        n = int(L/CL/scale); uu = (np.arange(n)+.5)*L/n; p, a, o, up = G.face(side, HW, 0, u0, u1)(uu, np.full(n, .03)); k = rng.random(n) > .06; P.add('brick', (p-o*(.10-.045))[k], np.stack([a, -o, up], -1)[k], (L/n-.012, .2, CH*1.05), tints(rng, uu, uu*0, 33)[k]*.95)
        # parapets
        plain = side < 0; hs = 1.35 if plain else H
        def rel_top(u, v0=u0, inner=False):
            v = np.asarray(u); i = np.floor((v-u0)/UNIT); vm = u0+(i+.62)*UNIT; zz = np.interp(v, du, zd); zm = np.interp(vm, du, zd); s_ = np.interp(vm, du, np.abs(sl)); k = ss(s_, .16, .34)*.85; h = hs*(1+.0*i); r = ruin_of(v+side*31)*(1 if not plain else .9); br = fbm(v/2.1, side*7., 4, 340)+.6*fbm(v/8, side*3., 3, 341); return (h+(zm-zz)*k)*(1-r*np.clip(.42+1.25*br, 0, .97))
        def crenel(v): 
            w = (v-u0) % UNIT; return (w > UNIT-.60) if not plain else np.zeros(np.shape(v), bool)
        def open_v(v, z):
            w = (v-u0) % UNIT; zz = np.interp(v, du, zd); i = np.floor((v-u0)/UNIT); zm = np.interp(u0+(i+.62)*UNIT, du, zd); h = z-(zm-zz)*ss(np.interp(v, du, np.abs(sl)), .16, .34)*.85; hole = (np.abs(w-.9) < .20) & (h > .28) & (h < .52); hi = (np.abs(w-.9) < .20) & (h > 1.0) & (h < 1.24); return hole | (hi & (not plain))
        z0 = -2*CH*scale
        for inner in (False, True):
            fr = G.inner(side, HW-PT, u0, u1) if inner else G.face(side, HW, 0, u0, u1); rev = (side > 0) if not inner else (side < 0); V = (lambda u, rev=rev: u0+u if rev else u1-u)
            iv = np.array([(a_, a_+.60) for a_ in np.arange(u0+UNIT-.60, u1, UNIT)]).reshape(-1, 2); iv = iv-u0 if V(0) == u0 else np.sort(u1-iv, axis=1)[::-1]; ct = None if plain else (iv, .98)
            lay(P, rng, fr, L, z0+(0 if not inner else CH*0), hs+3.2, 50+side*3+inner, open_=lambda u, z, V=V: open_v(V(u), z), top=lambda u, V=V: rel_top(V(u)), scale=scale, new=lambda u, z, V=V, side=side: (fbm(V(u)/9+side*50, z/60, 2, 320) > .22).astype(float), cuts=ct, pockets=.35, relief=.8, thick=.19 if scale == 1 else .195)
        # copings on unbroken merlons
        n = int(L/(.42*scale)); v = u0+(np.arange(n)+.5)*L/n; r = ruin_of(v+side*31); br = fbm(v/2.1, side*7., 4, 340)+.6*fbm(v/8, side*3., 3, 341); ok = (r*np.clip(.42+1.25*br, 0, .97) < .10) & ~crenel(v) & (rng.random(n) > .05); v = v[ok]
        if len(v): h = rel_top(v); h2 = rel_top(v+.05); p, a, o, up = G.face(1, 0, 0, 0, 0)(v, h); p = p+np.c_[o[:, 0], o[:, 1], 0*v]*(side*(HW-PT/2)); tl = (h2-h)/.05; tl = np.clip(tl, -1.2, 1.2); a = a+UP*tl[:, None]*1.; a /= np.linalg.norm(a, axis=1)[:, None]; up2 = np.cross(a, -o); up2 = np.cross(a, np.cross(up, a)); up2 /= np.linalg.norm(up2, axis=1)[:, None]; P.add('cope', p+up2*.05, np.stack([a, np.cross(up2, a), up2], -1), (L/n*1.03, PT+.09, .17), mix(GREY*1.1, LIME*.9, rng.random((len(v), 1))*.5)*np.exp(rng.normal(0, .12, (len(v), 1))))
        # drains: a stone spout under the string course
        if side < 0: v = drains[(drains > u0+1) & (drains < u1-1)]; n = len(v); p, a, o, up = G.face(1, 0, 0, 0, 0)(v, np.full(n, -.12)); o = -o; P.add('stone', p+o*(HW+.28), np.stack([o, np.cross(UP, o), np.tile(UP, (n, 1))], -1), (.95, .26, .2), STONE*1.1)
    # walkway: slabs, or steps where it is steep; soil and grass show where slabs are gone
    v = u0; rows = []
    while v < u1: s_ = abs(np.interp(v, du, sl)); pit = .40*scale if s_ < .17 else max(.24, min(.9, .20/s_*np.sqrt(1+s_*s_)))*(1 if scale == 1 else 2); rows.append((v+pit/2, pit, s_ >= .17)); v += pit
    rows = np.array(rows); V = 2*(HW-PT)-.02; nv = int(V/.40/scale); r_, k = np.meshgrid(np.arange(len(rows)), np.arange(nv+1), indexing='ij'); r_, k = r_.ravel(), k.ravel(); m = (k < nv) | (r_ % 2 == 1); r_, k = r_[m], k[m]          # every other row starts half a block in
    st = rows[r_, 2] > 0; vv = rows[r_, 0]; wv = (k+.5-.5*(r_ % 2))*V/nv-V/2; x_, y_, z_, a_, b_, s_ = G.at(vv); wear = np.exp(-(wv/.75)**2)
    keep = (fbm(vv/3.1, wv/1.4, 4, 360)+.12*rng.standard_normal(len(vv))+.55*(ruin_of(vv)-.55)) < .16; n = len(vv); T = mix(GREY*1.12, TAN, rng.random((n, 1))*.55)*np.exp(rng.normal(0, .13, (n, 1))*np.where(st, .7, 1)[:, None])*(1+.10*wear+.45*fbm(vv/2.6, wv/2.2, 4, 361))[:, None]; c = 1/np.sqrt(1+s_*s_); sg = np.where(st, 0, s_); cg = 1/np.sqrt(1+sg*sg); A0 = np.c_[a_*cg, b_*cg, sg*cg]; A2 = np.c_[-sg*cg*a_, -sg*cg*b_, cg]; A1 = np.cross(A2, A0); ti = rng.normal(0, .014, (n, 2)); A0 = A0+A2*ti[:, :1]; A1 = A1+A2*ti[:, 1:]
    th = np.where(st, .34, .10); pz = z_+np.where(st, .06, 0)-th/2-.02*wear*st+rng.normal(0, .009, n); P_ = np.c_[x_+b_*wv, y_-a_*wv, pz]; Z = np.c_[np.where(st, rows[r_, 1]*c+.05, rows[r_, 1]-.014), V/nv-np.where(st, .004, .012), th]; keep |= st & (rng.random(n) > .04); P.add('brick', P_[keep], np.stack([A0, A1, A2], -1)[keep], Z[keep], T[keep])
    # solid core just behind the bricks
    e = np.arange(u0, u1+.99, 1.); x_, y_, z_, a_, b_, s_ = G.at(e); m = len(e); nn = fbm(e/2, 1., 3, 370)*.05; Q = []
    for off, dz in ((-(HW+.42), -9.), (-(HW-.22), -.10), (-(HW-PT-.02), -.10), (0, -.085), (HW-PT-.02, -.10), (HW-.22, -.10), (HW+.42, -9.)): Q.append(np.c_[x_+b_*off, y_-a_*off, z_+dz+nn])
    Q = np.concatenate(Q); i = np.arange(m-1); F = []
    for r in range(6): p = r*m+i; F += [np.c_[p, p+m, p+m+1], np.c_[p, p+m+1, p+1]]
    col = np.repeat([[.17, .14, .105]], len(Q), 0)*(1+.5*fbm(Q[:, 0]/1.3, Q[:, 1]/1.3, 3, 371))[:, None]; g = ss(fbm(Q[:, 0]/2.2, Q[:, 1]/2.2, 3, 372), -.1, .2)[:, None]; col = mix(col, np.array([.13, .15, .05]), g*.7); return Q, np.concatenate(F), col
def box_mesh(c, ax, size): return c+(BOXV*size)@ax, BOXF
def tower(G, P, rng, u, la, wi, hb, kind, scale, parts):
    x, y, zd, tx, ty, sl = (float(q[0]) for q in G.at(np.array([u]))); t = np.array([tx, ty, 0]); r = np.array([ty, -tx, 0]); c = np.array([x, y, 0]); cs = [(-la/2, wi/2, t, la), (la/2, wi/2, -r, wi), (la/2, -wi/2, -t, la), (-la/2, -wi/2, r, wi)]; sd = int(u); ruined = kind in ('ruin', 'half'); fl = zd+.05; Hb = hb
    zt = lambda off, f=1: np.interp(u+off, G.u, G.zd); zl = min(zt(-la/2), zt(la/2)); gmin = min(float(G.ground(*(c+t*a+r*b)[:2])) for a in (-la/2, 0, la/2) for b in (-wi/2, 0, wi/2))
    for k, (a, b, d, L) in enumerate(cs):
        o = c+t*a+r*b; o[2] = fl; F = plane(o, d); g = lambda uu, o=o, d=d: G.ground(o[0]+d[0]*uu, o[1]+d[1]*uu)-fl; q = np.linspace(0, L, 24); gq = g(q); z0 = np.floor((gq.min()-.8)/CH/scale)*CH*scale; along = k in (0, 2); op = []; nw = 4 if L > 10 else 3; end = 1 if k == 1 else -1
        if along: op += [(L*(i+.5)/nw+(0 if nw == 3 else 0), 2.0, .74, 1.45) for i in range(nw)]
        else: dz = zt(end*(la/2+.3))-fl; op += [(L/2, dz+.0, 1.05, 2.15), (L/2-2.4, 2.0, .72, 1.4), (L/2+2.4, 2.0, .72, 1.4)]
        fs = [arch(*v) for v in op]; fo = lambda uu, z, fs=fs: np.any([f(uu, z) for f in fs], 0)
        if ruined:
            sev = 1. if kind == 'ruin' else (.35 if k in (0, 3) else .95); tp = lambda uu, L=L, sev=sev, k=k: Hb*np.clip(1-sev*(.30+1.15*fbm(uu/2.3+k*9, sd*.37, 4, 400+sd)+.42*np.clip(1-np.minimum(uu, L-uu)/1.6, -1, .3)*-1), .12, 1.0)
        else: tp = None
        lay(P, rng, F, L, z0, Hb, 500+sd+k, open_=fo, top=tp, bottom=lambda uu, g=g: g(uu)-.5, stone_to=(lambda uu, g=g: np.maximum(g(uu)+1.5, -3.)) if scale == 1 else None, scale=scale, pockets=.75 if ruined else .6, thick=BD if scale == 1 else .3)
        if scale == 1:
            for v in op:
                if tp is None or tp(np.array([v[0]]))[0] > v[1]+v[3]+.3: voussoirs(P, rng, F, *v)
        # wall thickness behind the bricks: panels with the openings left out, and the tunnel of each opening
        ce = .16; nu, nz = int(L/ce), int((Hb+2)/ce); U_, Z_ = np.meshgrid((np.arange(nu)+.5)*L/nu, (np.arange(nz)+.5)*(Hb+2)/nz-2); w = ~fo(U_, Z_)
        if tp is not None: w &= Z_ < tp(U_)-.12
        a3 = np.array(d); n3 = np.cross(a3, UP); qv = []; 
        for dep, flip in ((.20, 0), (1.05, 1)):
            uu, zz = U_[w], Z_[w]; hu, hz = L/nu/2*1.01, (Hb+2)/nz/2*1.01
            for du_, dz_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): qv.append(o+np.outer(uu+du_*hu, a3)+np.outer(zz+dz_*hz, UP)-n3*dep)
        m = w.sum(); V = np.stack([np.stack(qv[:4], 1), np.stack(qv[4:], 1)], 0).reshape(-1, 3); parts.append((V, np.arange(len(V)//4)[:, None]*4+np.array([[0, 1, 2, 3]]), np.array([.27, .20, .135])*(1+.5*fbm(V[:, 0]+V[:, 1], V[:, 2]*2, 3, 410))[:, None]))
        for cu, zs, ww, hh in op:
            th = np.linspace(0, np.pi, 11); rr = ww/2; pr = np.r_[[[cu+rr, zs]], np.c_[cu+rr*np.cos(th), zs+hh-rr+rr*np.sin(th)], [[cu-rr, zs]], [[cu+rr, zs]]]; A_ = o+np.outer(pr[:, 0], a3)+np.outer(pr[:, 1], UP); qd = np.stack([A_[:-1]-n3*.12, A_[1:]-n3*.12, A_[1:]-n3*1.06, A_[:-1]-n3*1.06], 1)
            if tp is not None: qd = qd[qd[:, :, 2].max(1) < fl+tp(np.full(len(qd), cu))-.1]
            parts.append((qd.reshape(-1, 3), np.arange(len(qd))[:, None]*4+np.array([[0, 1, 2, 3]]), np.repeat([[.33, .25, .17]], len(qd)*4, 0)))
        if ruined:                                                        # broken top: rubble core and the inner face
            n = int(L/.36); uu = rng.uniform(.1, L-.1, n*5); de = rng.uniform(.25, 1.0, n*5); tt = tp(uu); ok = ~fo(uu, tt-.2); p = o+np.outer(uu, a3)-np.outer(de, n3)+np.outer(tt-.10-rng.random(n*5)*.3, UP); an = rng.uniform(0, 6.28, n*5); A = np.stack([np.c_[np.cos(an), np.sin(an), rng.normal(0, .25, n*5)], np.c_[-np.sin(an), np.cos(an), rng.normal(0, .25, n*5)], np.c_[rng.normal(0, .2, (n*5, 2)), np.ones(n*5)]], -1); P.add('brick', p[ok], A[ok], np.c_[np.full(n*5, .37), np.full(n*5, .18), np.full(n*5, .1)][ok]*rng.uniform(.6, 1.1, (ok.sum(), 1)), tints(rng, uu, tt, 77)[ok]); oi = o+a3*L-n3*1.05; lay(P, rng, plane(oi, -a3), L, .0, Hb, 600+sd+k, open_=lambda uu, z, L=L, fo=fo: fo(L-uu, z), top=lambda uu, L=L, tp=tp: tp(L-uu)-.1, scale=scale, pockets=.8)
        else:
            for j, (pr, dz) in enumerate(((.07, 0), (.14, CH), (.05, 2*CH))):    # projecting courses under the parapet, the middle one with gaps like teeth
                n = int(L/(BD+.02) if j == 1 else L/CL); uu = (np.arange(n)+.5)*L/n; k_ = rng.random(n) > .05
                if j == 1: k_ &= np.arange(n) % 2 == 0
                p, a_, o_, up_ = F(uu, np.full(n, Hb+dz+CH/2)); P.add('brick', (p-o_*(.15-pr))[k_], np.stack([a_, -o_, up_], -1)[k_], (L/n-.012, .3, CH-.01), tints(rng, uu, uu*0+Hb, 88)[k_]*.9)
            z1 = Hb+3*CH; hp = 1.75; un = L/max(3, round(L/2.5)); cr = np.array([(q-.29, q+.29) for q in np.arange(un, L-.6, un)]).reshape(-1, 2); cre = lambda uu: np.any([(uu > a) & (uu < b) for a, b in cr], 0); op2 = lambda uu, z: ((np.abs(uu % un-un/2) < .2) & (z > z1+.3) & (z < z1+.52)); br = lambda uu, k=k: z1+hp*(1-.75*ss(fbm(uu/2.6+k*5, sd*.7, 3, 430), .12, .34)); lay(P, rng, F, L, z1, z1+hp, 700+sd+k, open_=op2, top=br, scale=scale, pockets=.4, cuts=(cr, z1+.95)); lay(P, rng, plane(o+a3*(L-PT)-n3*PT, -a3), L-2*PT, z1-.3, z1+hp, 740+sd+k, open_=lambda uu, z, L=L: op2(L-PT-uu, z), top=lambda uu, L=L: br(L-PT-uu), scale=scale, pockets=.4, cuts=(np.sort(L-PT-cr, axis=1)[::-1], z1+.95))
            n = int(L/.42); uu = (np.arange(n)+.5)*L/n; ok = ~cre(uu) & (br(uu) > z1+hp-.06) & (rng.random(n) > .04); p, a_, o_, up_ = F(uu, np.full(n, z1+hp)); P.add('cope', (p-o_*(PT/2)+up_*.06)[ok], np.stack([a_, -o_, up_], -1)[ok], (L/n*1.02, PT+.09, .17), mix(GREY*1.1, LIME*.9, rng.random((ok.sum(), 1))*.5))
    ax = np.array([t, r*-1, UP]); hz = zd+.05
    if ruined: V, F_ = box_mesh(c+UP*(hz-.4), ax, np.array([la-.6, wi-.6, .8])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.20, .165, .11]], 8, 0)))
    else:
        V, F_ = box_mesh(c+UP*(hz+Hb+.05), ax, np.array([la-.5, wi-.5, .35])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.19, .165, .13]], 8, 0))); V, F_ = box_mesh(c+UP*(hz-.2), ax, np.array([la-.6, wi-.6, .4])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.2, .17, .13]], 8, 0)))
        o = c+UP*(hz+Hb+.29)-t*(la/2-PT)-r*(wi/2-PT); paving(P, rng, lambda a, b: (o+np.outer(a, t)+np.outer(b, r), np.tile(t, (len(a), 1)), np.tile(-r, (len(a), 1)), np.tile(UP, (len(a), 1))), la-2*PT, wi-2*PT, 450+sd, scale=scale, keep=lambda a, b: fbm(a/2, b/2, 3, 451+sd) < .3)
        if kind == 'house': house(P, rng, c+UP*(hz+Hb+.32), t, r, 5.6, 3.5, scale, parts)
    if ruined:                                                            # fallen bricks inside and downhill
        n = 1500; a = rng.uniform(-la/2+1, la/2-1, n); b = rng.uniform(-wi/2+1, wi/2-1, n); p = c+np.outer(a, t)+np.outer(b, r)+UP*(hz)+np.outer(rng.random(n)**2*.7*np.exp(-((np.minimum(la/2-np.abs(a), wi/2-np.abs(b))-1)/1.2)), UP); loose(P, rng, p)
def loose(P, rng, p):
    n = len(p); an = rng.uniform(0, 6.28, n); A = np.stack([np.c_[np.cos(an), np.sin(an), rng.normal(0, .3, n)], np.c_[-np.sin(an), np.cos(an), rng.normal(0, .3, n)], np.c_[rng.normal(0, .28, (n, 2)), np.ones(n)]], -1); P.add('brick', p, A, np.c_[np.full(n, .37), np.full(n, .18), np.full(n, .095)]*rng.uniform(.4, 1.05, (n, 1)), tints(rng, p[:, 0], p[:, 1], 78))
def house(P, rng, o, t, r, L, W, scale, parts):
    """Small watch house on a tower: brick walls, two pitched tile roof with a plain ridge."""
    H = 2.3; rise = 1.25; cs = [(-L/2, W/2, t, L), (L/2, W/2, -r, W), (L/2, -W/2, -t, L), (-L/2, -W/2, r, W)]
    for k, (a, b, d, l) in enumerate(cs):
        f = [arch(l/2, 0., .95, 1.9)] if k == 2 else ([arch(l/2-1.6, .8, .6, .9), arch(l/2+1.6, .8, .6, .9)] if k == 0 else []); gab = (lambda uu, l=l: H+rise*(1-np.abs(uu-l/2)/(l/2))) if k in (1, 3) else (lambda uu: 0*uu+H); lay(P, rng, plane(o+t*a+r*b, d), l, 0, H+rise, 900+k, open_=(lambda uu, z, f=f: np.any([q(uu, z) for q in f], 0)) if f else None, top=gab, scale=scale, pockets=.2, tint=1.05)
    V, F_ = box_mesh(o+UP*H/2, np.array([t, -r, UP]), np.array([L-.5, W-.5, H])); parts.append((V, np.c_[F_, F_[:, 2]], np.repeat([[.07, .055, .045]], 8, 0)))
    sl = np.hypot(W/2+.55, rise*(1+.55/(W/2))); dz = rise*(1+.55/(W/2)); LL = L+.9
    for sgn in (-1, 1):
        dn = (r*sgn*(W/2+.55)-UP*dz)/sl; nrm = np.cross(t, dn)*(1 if np.cross(t, dn)[2] > 0 else -1); top = o+UP*(H+rise+.14); q = np.array([top-t*LL/2, top+t*LL/2, top+t*LL/2+dn*sl, top-t*LL/2+dn*sl]); parts.append((q-nrm*.05, np.array([[0, 1, 2, 3]]), np.repeat([[.10, .095, .09]], 4, 0))); nu = int(LL/.115); nv = int(sl/.2); I, K_ = np.meshgrid(np.arange(nu), np.arange(nv)); I, K_ = I.ravel(), K_.ravel(); hi = I % 2; cu = (K_+.5)/nv; sag = .14*np.sin(np.pi*cu)
        p = top+np.outer((I+.5)*LL/nu-LL/2, t)+np.outer(cu*sl, dn)+np.outer(hi*.05-sag*.6+rng.normal(0, .006, len(I)), nrm); n = len(I); T = np.array([.235, .225, .21])*np.exp(rng.normal(0, .16, (n, 1)))*(1+.5*fbm(cu*4, I*.05, 3, 95))[:, None]; dt = dn+nrm*.10; P.add('cope' , p, np.stack([np.tile(dt/np.linalg.norm(dt), (n, 1)), np.tile(np.cross(nrm, dn), (n, 1)), np.tile(nrm, (n, 1))], -1), np.c_[np.full(n, sl/nv*1.12), np.where(hi, .10, .15), np.where(hi, .07, .04)], T)
    n = int(LL/.3); a = (np.arange(n)+.5)*LL/n-LL/2; P.add('cope', o+UP*(H+rise+.28)+np.outer(a, t)+np.outer(.10*(2*np.abs(a)/LL)**4, UP), np.tile(np.stack([t, -r, UP], -1), (n, 1, 1)), (LL/n*1.02, .24, .34), np.array([.22, .21, .2]))
def build(S, L, near, umax=3100., fine=560., quick=False):
    S.mat('brick', 'brick', 'gran_c', 'gran_h', 1.1, .010, .55, .85, .02); S.mat('granite', 'brick', 'gran_c', 'gran_h', 2.1, .03, .8, .85, .02); S.mat('mortar', 'vcol', .95, .0); S.mat('core', 'vcol', .95, 0.)
    protos(S); G = Line(L, near); rng = np.random.default_rng(3); P = Pile(); parts = []; T = [(G.u_of_s(s), la, wi, h, k) for s, la, wi, h, k in TOWERS]; u = G.u_of_s(318); base = G.u_of_s(300); cores = []; sc = lambda v: 1 if v-base < fine else 3
    for q in T+[(min(umax, G.L-2), 0, 0, 0, None)]:
        e = q[0]-q[1]/2
        while u < e-.5:                                                    # cut long runs so that the change of block size falls between runs
            v = min(e, u+90); cores.append(section(G, P, rng, u, v, sc(u), True)); u = v
        if q[4]: tower(G, P, rng, *q, sc(q[0]), parts); u = q[0]+q[1]/2
    # fallen bricks and stones at the foot of the wall
    n = 26000; v = rng.uniform(G.u_of_s(318), G.u_of_s(1000), n); k = rng.random(n) < .12+.88*ruin_of(v); v = v[k]; n = len(v); sd = np.where(rng.random(n) < .6, -1, 1); d = 2.6+rng.gamma(1.6, 1.3, n); x, y, _, tx, ty, _ = G.at(v); px, py = x+ty*sd*d, y-tx*sd*d; cl = fbm(px/2.5, py/2.5, 3, 480) > .02; px, py = px[cl], py[cl]; loose(P, rng, np.c_[px, py, G.ground(px, py)+.03])
    V = []; F = []; C = []; k = 0
    for q, f, c in cores: V.append(q); F.append(f+k); C.append(c); k += len(q)
    for q, f, c in parts: V.append(q); F += [f[:, [0, 1, 2]]+k, f[:, [0, 2, 3]]+k]; C.append(c); k += len(q)
    S.mesh('core', np.concatenate(V), np.concatenate(F), srgb8(np.clip(np.concatenate(C), 0, 1)), 'core'); n = P.flush(S, dict(brick=10, stone=6, mortar=1, cope=4), 'wall', rng); print('blocks', n); return G
