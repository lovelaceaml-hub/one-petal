"""Brick by brick masonry: courses in running bond on flat or curved faces, openings, broken tops, eroded pockets, mortar, copings, paving."""
import numpy as np
from gen import *
from wgio import srgb8
BL, BH, BD, J = .385, .094, .185, .012                                    # Ming brick length, height, depth and joint, metres
CL, CH = BL+J, BH+J
def brickmesh(seed, wear=.5, seg=(5, 3, 2)):
    """Unit block (1x1x1, centred) with rounded, chipped edges and a dented face. Axes: x length, y depth (face at -y), z height."""
    r = np.random.default_rng(seed); nx, ny, nz = seg; V = []; F = []
    def face(o, a, b, na, nb):
        k = len(V); 
        for j in range(nb+1):
            for i in range(na+1): V.append(np.array(o, float)+np.array(a, float)*i/na+np.array(b, float)*j/nb)
        for j in range(nb):
            for i in range(na): p = k+j*(na+1)+i; F.extend([(p, p+1, p+na+2), (p, p+na+2, p+na+1)])
    face((-.5,-.5,-.5), (1,0,0), (0,0,1), nx, nz); face((.5,-.5,-.5), (0,1,0), (0,0,1), ny, nz); face((-.5,.5,-.5), (0,-1,0), (0,0,1), ny, nz); face((-.5,-.5,.5), (1,0,0), (0,1,0), nx, ny); face((.5,.5,-.5), (-1,0,0), (0,0,1), nx, nz)
    V = np.array(V); q = np.round(V*1000).astype(int); u, inv = np.unique(q, axis=0, return_inverse=True); inv = np.ravel(inv); V = u/1000.; F = inv[np.array(F)]; D = np.array([.385, .185, .094]); W = V*D       # weld, work in metres
    e = np.minimum(.5-np.abs(V), .5)*D; near = np.sort(e, 1); edge = (near[:, 1] < 1e-4).astype(float); corner = (near[:, 2] < 1e-4).astype(float); s = np.sign(V)
    n = np.array([fbm(p[0]*9+seed*3.1, p[1]*11+p[2]*17+seed, 3, seed) for p in W]).ravel(); W -= s*(e < 1e-4)*((.0035+.006*wear*r.random(len(W)))*edge+(.004+.012*wear*r.random(len(W)))*corner)[:, None]; W[:, 1] += (V[:, 1] < 0)*(.004*n*(1+wear)); c = r.integers(0, len(W)); 
    if r.random() < .55*wear+.1: k = np.where(corner > 0)[0]; k = k[V[k, 1] < 0]; c = r.choice(k); d = np.linalg.norm((W-W[c])/[.10, .05, .05], axis=1); W -= s*D*np.clip(1-d, 0, 1)[:, None]*[.16, .22, .3]
    return W/D, F
BOXV = np.array([(x, y, z) for z in (-.5, .5) for y in (-.5, .5) for x in (-.5, .5)]); BOXF = np.array([(0,1,5),(0,5,4),(1,3,7),(1,7,5),(3,2,6),(3,6,7),(2,0,4),(2,4,6),(4,5,7),(4,7,6)])
class Pile:
    """Collects block placements: centre, three axes (columns) already scaled, tint."""
    def __init__(s): s.d = {}
    def add(s, kind, pos, ax, size, tint):
        n = len(pos)
        if n: s.d.setdefault(kind, []).append((np.asarray(pos, float), np.asarray(ax, float), np.broadcast_to(size, (n, 3)).astype(float).copy(), np.broadcast_to(tint, (n, 3)).astype(float).copy()))
    def flush(s, S, nvar, tag, rng):
        for k, L in s.d.items():
            P, A, Z, T = (np.concatenate(q) for q in zip(*L)); v = rng.integers(0, nvar.get(k, 1), len(P))
            for i in range(nvar.get(k, 1)):
                m = v == i
                if m.any(): S.inst('%s%d' % (k, i), '%s_%s%d' % (tag, k, i), P[m], None, Z[m], T[m], raw=A[m])
        return sum(len(q[0]) for L in s.d.values() for q in L)
def protos(S):
    w = np.ones((1, 3))
    for i in range(10): V, F = brickmesh(i, .25+.08*i); S.proto('brick%d' % i, [(V, F, srgb8(np.repeat(w*.92, len(V), 0)), 'brick', False)])
    for i in range(6): V, F = brickmesh(40+i, 1.0, (6, 3, 4)); S.proto('stone%d' % i, [(V, F, srgb8(np.repeat(w*.92, len(V), 0)), 'granite', False)])
    S.proto('mortar0', [(BOXV, BOXF, srgb8(np.repeat(w*.95, 8, 0)), 'mortar', False)])
    for i in range(4):                                                     # coping: a block with a ridged top, worn
        V, F = brickmesh(70+i, .7, (4, 4, 2)); t = V[:, 2] > .2; V = V.copy(); V[t, 2] -= np.abs(V[t, 1])*1.05; S.proto('cope%d' % i, [(V, F, srgb8(np.repeat(w*.92, len(V), 0)), 'brick', False)])
TAN = np.array([.42, .245, .115]); GREY = np.array([.285, .225, .160]); DARK = np.array([.105, .085, .065]); LIME = np.array([.50, .415, .30]); STONE = np.array([.31, .235, .165])
def tints(rng, u, z, seed, new=0., n=None):
    """Brick colour: tan body, grey patches, soot and water stains, lime bloom; big patches plus brick to brick change."""
    n = len(u); N = lambda: rng.standard_normal(n); f = lambda a, b, k: fbm(u/a, z/b, 4, seed+k); a, big, b, c = f(5.5, 3.0, 0), f(13, 4.5, 9), f(1.7, 2.6, 3), f(.9, 7, 6)
    T = mix(TAN, GREY, np.clip(ss(.65*a+.9*big+.09*N(), -.12, .20)[:, None]*.85+np.reshape(new, (-1, 1))*.6, 0, 1))              # tan body and grey weathered zones, metres across
    T = mix(T, LIME, np.clip(ss(b+.06*N(), .16, .44)*.42+.38*ss(f(.42, 5, 11)+.5*b+.04*N(), .20, .48), 0, .8)[:, None])                # lime bloom and lime washed down in runs
    T = mix(T, DARK, np.clip(ss(c+.07*N(), .18, .46)*.55+.60*ss(f(.36, 6, 13)+.45*c+.4*big, .16, .46), 0, .8)[:, None])               # soot and water running down
    return T*np.clip(1+.70*f(7, 2.2, 15), .5, 1.6)[:, None]*np.exp(rng.normal(0, .115, n))[:, None]*np.exp(rng.normal(0, .03, (n, 3)))
def lay(P, rng, frame, L, z0, z1, seed, open_=None, top=None, bottom=None, ruin=0., scale=1., mortar=True, thick=BD, new=None, relief=1., stone_to=None, tint=1., pockets=.5, stain=None, cuts=None):
    """Lays one face. frame(u, z) -> (point on the face, unit along, unit out, unit up). u in 0..L, courses between z0 and z1.
    open_(u, z) -> True where there is a hole; top(u), bottom(u) limits; stone_to(u): height up to which big granite blocks are used."""
    cl, ch = CL*scale, CH*scale; nz = int(np.floor((z1-z0)/ch)); nu = int(np.ceil(L/cl))+1; K_, I = np.meshgrid(np.arange(nz), np.arange(nu), indexing='ij'); u = (I-.5*(K_ % 2)+.5)*cl; w = np.full(u.shape, cl); lo, hi = u-cl/2, u+cl/2; lo = np.maximum(lo, 0); hi = np.minimum(hi, L); u = (lo+hi)/2; w = hi-lo; z = z0+(K_+.5)*ch; m = w > .06*scale; u, w, z = u[m], w[m], z[m]
    if cuts is not None:                                                   # (list of (from, to), lower edge): straight sided gaps, bricks trimmed to them
        iv, zc = cuts; iv = np.asarray(iv, float).reshape(-1, 2)
        if len(iv):
            lo, hi = u-w/2, u+w/2; j = np.clip(np.searchsorted(iv[:, 1], lo, 'right'), 0, len(iv)-1); a, b = iv[j, 0], iv[j, 1]; on = z > zc; hi2 = np.where(on & (hi > a) & (lo < a), a, hi); lo2 = np.where(on & (lo < b) & (hi > b) & (lo >= a), b, lo); dead = on & (lo >= a) & (hi <= b); u, w = (lo2+hi2)/2, hi2-lo2; m = ~dead & (w > .05); u, w, z = u[m], w[m], z[m]
    if bottom is not None: m = z > bottom(u); u, w, z = u[m], w[m], z[m]
    if stone_to is not None:                                               # granite footing in larger blocks
        sl, sh = .80, CH*3; g = stone_to(u); m = z < z0+np.ceil((g-z0)/sh)*sh; su, sz = u[m], z[m]; r = np.floor((sz-z0)/sh); off = (r % 2)*.4+.13*np.sin(r*7); c = np.floor((su+off)/sl); key = np.unique(np.c_[r, c], axis=0); r, c = key.T; bu = (c+.5)*sl-((r % 2)*.4+.13*np.sin(r*7)); bz = z0+(r+.5)*sh; q = (bu > 0) & (bu < L); bu, bz = bu[q], bz[q]; n = len(bu)
        if n: p, a, o, up = frame(bu, bz); f = rng.uniform(.86, 1.0, n); P.add('stone', p-o*(.17-rng.uniform(0, .035, n))[:, None], np.stack([a, -o, up], -1), np.c_[sl*f, np.full(n, .40), sh*rng.uniform(.9, .985, n)], STONE*np.exp(rng.normal(0, .14, (n, 1)))*np.exp(rng.normal(0, .04, (n, 3)))*tint); P.add('mortar', p-o*.10, np.stack([a, -o, up], -1), (sl, .14, sh), LIME*.8*tint)
        u, w, z = u[~m], w[~m], z[~m]
    if open_ is not None: m = ~open_(u, z); u, w, z = u[m], w[m], z[m]
    rec = np.zeros(len(u)); keep = np.ones(len(u), bool)
    if top is not None: t = top(u); exists = z < t+rng.normal(0, .35*ch, len(u)); keep &= exists; edge = ss(z-t, -.5, 0)
    else: edge = 0; exists = keep.copy()
    e = fbm(u/1.5, z/.75, 4, seed+20)+.10*rng.standard_normal(len(u)); e += 1.3*np.maximum(fbm(u/2.6, z/.26, 4, seed+24)-.12, 0)*ss(fbm(u/9, z/2.4, 3, seed+25), -.08, .22);          # loose patches, and chains of lost bricks along single courses
    th = .50-.20*pockets-.16*ruin; cav = ss(e, th, th+.10); miss = cav > .55+.3*rng.random(len(u)); P_hole = miss; rec += relief*(.010*rng.random(len(u))**2+.05*cav+.02*edge*rng.random(len(u))); keep &= ~miss
    nw = np.zeros(len(u)) if new is None else new(u, z); T = tints(rng, u, z, seed, nw)*tint
    if stain is not None: T *= stain(u, z)[:, None]
    p, a, o, up = frame(u, z); i = keep; n = i.sum(); rx = rng.normal(0, .008*relief, (len(u), 2)); A = np.stack([a+o*rx[:, :1]+up*rx[:, 1:]*.5, -o+a*rx[:, :1], up-a*rx[:, 1:]*.5], -1); jt = J*rng.uniform(.7, 1.5, len(u))*(scale if scale == 1 else .0)
    P.add('brick', (p-o*(thick/2+rec)[:, None])[i], A[i], np.c_[w-jt, np.full(len(u), thick), np.full(len(u), ch)-jt][i], T[i]/.92)
    if mortar: d = .013+.012*rng.random(len(u))**2+rec*(rec > .02); q = keep | (exists & (rng.random(len(u)) < .85)); dd = np.where(keep, d, .15+.05*rng.random(len(u))); mt = mix(LIME*1.05, np.array([.36, .30, .235]), (ss(e+.2*np.sin(u*.7), -.1, .3)*(1-nw*.8))[:, None])*np.where(keep, 1, .62)[:, None]*tint; P.add('mortar', (p-o*((thick+dd)/2+.01)[:, None])[q], np.stack([a, -o, up], -1)[q], np.c_[w, np.maximum(thick-dd, .03), np.full(len(u), ch)][q], mt[q])
    return n
def plane(o, a, up=(0, 0, 1)):
    """A flat face: origin at its lower left as seen from outside, a = direction along it; outward normal = a x up."""
    o = np.asarray(o, float); a = np.asarray(a, float)/np.linalg.norm(a); up = np.asarray(up, float); n = np.cross(a, up)
    def f(u, z): k = len(u); return o+np.outer(u, a)+np.outer(z, up), np.tile(a, (k, 1)), np.tile(n, (k, 1)), np.tile(up, (k, 1))
    return f
def arch(cu, z0, w, h):
    """Arched opening: centre, sill, width, full height"""
    r = w/2; zs = z0+h-r
    return lambda u, z: (np.abs(u-cu) < r) & (z > z0) & ((z < zs) | ((u-cu)**2+(z-zs)**2 < r*r))
def voussoirs(P, rng, frame, cu, z0, w, h, rings=2, proud=.02, tint=1.):
    r0 = w/2; zs = z0+h-r0
    for k in range(rings):
        r = r0+(k+.5)*.13; n = max(7, int(np.pi*r/(CH*1.05))); th = (np.arange(n)+.5)/n*np.pi; u = cu+r*np.cos(th); z = zs+r*np.sin(th); p, a, o, up = frame(u, z); c, s = np.cos(th)[:, None], np.sin(th)[:, None]; rad = a*c+up*s; tan = -a*s+up*c; P.add('brick', p-o*(BD/2-proud), np.stack([rad, -o, tan], -1), np.c_[np.full(n, .125), np.full(n, BD+.02), np.full(n, np.pi*r/n-.012)], mix(TAN, LIME, .35)*np.exp(rng.normal(0, .12, (n, 1)))*tint)
def paving(P, rng, frame, L, W, seed, scale=1., tint=1., keep=None):
    """Slabs on a floor: frame(u, v) -> (point, along, across, up)"""
    c = .40*scale; nu, nv = int(L/c), int(W/c); I, K_ = np.meshgrid(np.arange(nu), np.arange(nv)); v = (K_+.5)*W/nv; u = (I+.5+.5*(K_ % 2))*L/nu; m = u < L; u, v = u[m], v[m]
    if keep is not None: m = keep(u, v); u, v = u[m], v[m]
    n = len(u); p, a, b, up = frame(u, v); T = mix(GREY*1.05, TAN*.9, rng.random((n, 1))*.6)*np.exp(rng.normal(0, .14, (n, 1)))*(1+.5*fbm(u/2.5, v/2.5, 4, seed))[:, None]*tint; ti = rng.normal(0, .012, (n, 2)); A = np.stack([a+up*ti[:, :1], b+up*ti[:, 1:], up-a*ti[:, :1]-b*ti[:, 1:]], -1); P.add('brick', p+up*(rng.normal(0, .008, n)-.05)[:, None], A, np.c_[np.full(n, L/nu-.014), np.full(n, W/nv-.014), np.full(n, .10)], T)
