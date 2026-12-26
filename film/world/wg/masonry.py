"""Brick by brick masonry: courses in running bond on flat or curved faces, openings, broken tops, eroded pockets, mortar, copings, paving."""
import numpy as np
from gen import *
from wgio import srgb8
BL, BH, BD, J = .385, .094, .185, .012                                    # Ming brick length, height, depth and joint, metres
CL, CH = BL+J, BH+J
def block(seed, D, r=.005, seg=(3, 1, 1), rough=.0015, chips=1, chip=.03, back=False, uneven=.5):
    """A block of size D (metres) given as a unit cube, centred. Axes: x length, y depth (face at -y), z height. The faces stay flat, only a rim of
    r metres is worn round, and corners are broken off along flat fractures up to chip metres deep."""
    g = np.random.default_rng(seed); D = np.asarray(D, float); ax = []
    for k in range(3): b = min(1.15*r/D[k], .16); b2_ = min(b+chip*.7/D[k], .30) if chips else b; ax.append(np.unique(np.round(np.r_[-.5, -.5+b, np.linspace(-.5+b2_, .5-b2_, seg[k]+1), .5-b, .5], 5)))
    V = []; F = []
    def face(k, sg):
        i, j = [q for q in range(3) if q != k]; A, B = np.meshgrid(ax[i], ax[j]); P = np.zeros(A.shape+(3,)); P[..., i] = A; P[..., j] = B; P[..., k] = .5*sg; n = sum(len(q) for q in V); V.append(P.reshape(-1, 3)); w = A.shape[1]
        a, b = np.meshgrid(np.arange(w-1), np.arange(A.shape[0]-1)); p = (n+b*w+a).ravel(); q = np.concatenate([np.c_[p, p+1, p+w+1], np.c_[p, p+w+1, p+w]]); F.append(q if (sg > 0) == (k != 1) else q[:, ::-1])
    for k, sg in ((1, -1), (0, 1), (0, -1), (2, 1), (2, -1))+(((1, 1),) if back else ()): face(k, sg)
    V = np.concatenate(V); F = np.concatenate(F); u, inv = np.unique(np.round(V*1e5).astype(int), axis=0, return_inverse=True); V = u/1e5; F = np.ravel(inv)[F]; W = V*D; h = D/2
    n1 = fbm(W[:, 0]/.09+seed*3.1, W[:, 1]/.09+W[:, 2]/.07+seed, 3, seed); rr = (r*np.clip(1+uneven*2.2*n1, .35, 2.2))[:, None]; p = np.clip(W, -(h-rr), h-rr); d = W-p; l = np.linalg.norm(d, axis=1, keepdims=True); W = np.where(l > 1e-9, p+d/np.maximum(l, 1e-9)*np.minimum(l, rr), W)
    n2 = fbm(V[:, 0]*D[0]/(.35*D[2]+.02)+seed*1.7, V[:, 2]*2.1+V[:, 1]*3.3+seed*.7, 4, seed+5)*rough*1.6; W += np.where(np.abs(V) > .4999, np.sign(V), 0)*n2[:, None]*(l < rr*1.01)
    for _ in range(g.integers(0, 2*chips+1) if chips else 0):
        c = g.choice([-1., 1.], 3); 
        if not back: c[1] = -1
        d = c*g.uniform(.25, 1, 3)*(1 if g.random() < .6 else np.where(np.arange(3) == g.integers(0, 3), .04, 1)); d /= np.linalg.norm(d); t = (np.abs(d)*h).sum()-g.uniform(.15, 1.)*chip; q = W@d-t+.25*chip*fbm(W[:, 0]/chip, W[:, 1]/chip+W[:, 2]/chip, 3, seed+int(g.integers(99))); k = q > 0; W[k] -= np.outer(q[k], d)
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
NVAR = dict(brick=12, half=6, slab=10, stone=8, mortar=1, cope=5, tile=4)
def protos(S):
    w = np.ones((1, 3)); put = lambda n, m, V, F: S.proto(n, [(V, F, srgb8(np.repeat(w*.92, len(V), 0)), m, False)])
    for i in range(12): put('brick%d' % i, 'brick', *block(i, (BL, BD, BH), .0035+.0006*i, (3, 1, 1), .0016, 1, .012+.004*i))
    for i in range(6): put('half%d' % i, 'brick', *block(20+i, (BD, BD, BH), .004+.0008*i, (2, 1, 1), .0016, 1, .015+.004*i))
    for i in range(10): put('slab%d' % i, 'slab', *block(60+i, (.37, .18, .09), .005+.0003*i, (3, 2, 1), .0012, 1, .012+.003*i, True))          # floor bricks: 5 to 8 mm of wear at the rim, flat within 3 mm
    for i in range(8): put('stone%d' % i, 'granite', *block(40+i, (.80, .40, .32), .010+.002*i, (5, 2, 3), .007, 2, .05))
    S.proto('mortar0', [(BOXV, BOXF, srgb8(np.repeat(w*.95, 8, 0)), 'mortar', False)])
    for i in range(5):                                                     # coping: a brick with a sloped top on both sides
        V, F = block(80+i, (.42, .47, .17), .006+.001*i, (3, 4, 1), .002, 1, .03, True); V = V.copy(); t = V[:, 2] > .2; V[t, 2] -= np.abs(V[t, 1])*1.15; put('cope%d' % i, 'brick', V, F)
    a = np.linspace(0, np.pi, 8); V = np.array([(x, -.5*np.cos(q), -.5+np.sin(q)*(1-.10*(x > 0))) for x in (-.5, .5) for q in a]); F = [(i, i+1, i+9) for i in range(7)]+[(i, i+9, i+8) for i in range(7)]; e = [(8+i, 9+i, 15) for i in range(6)]+[(0, i+1, i) for i in range(1, 7)]; put('tile0', 'brick', V, np.array(F+e)[:, ::-1])
    for i in range(1, 4): put('tile%d' % i, 'brick', V*[1, 1, 1]+np.random.default_rng(i).normal(0, .02, V.shape), np.array(F+e)[:, ::-1])
TAN = np.array([.405, .278, .168]); RED = np.array([.335, .196, .118]); GREY = np.array([.282, .246, .200]); DARK = np.array([.110, .092, .074]); LIME = np.array([.52, .455, .36]); STONE = np.array([.33, .262, .195]); FLOOR = np.array([.262, .246, .222])
def tints(rng, u, z, seed, new=0., n=None):
    """Brick colour. Every brick has its own firing; patches run along the courses, soot and lime run down with the water."""
    n = len(u); N = lambda: rng.standard_normal(n); f = lambda a, b, k: fbm(u/a, z/b, 4, seed+k); nw = np.reshape(new, (-1, 1))*np.ones((n, 1)); zone = f(11, 1.7, 0)+.45*f(2.8, .42, 9)
    T = mix(TAN, RED, np.clip(.30+.36*N(), 0, 1)[:, None]*.8); T = mix(T, GREY, np.clip(ss(zone+.16*N(), -.10, .30)[:, None]*.86, 0, 1)); T = mix(T, mix(TAN, RED, np.clip(.45+.25*N(), 0, 1)[:, None])*1.05, nw*.8)
    run = ss(f(.55, 5.5, 11)+.55*f(5, 2.4, 6)+.05*N(), .16, .46); T = mix(T, LIME, (np.clip(.50*run+.30*ss(f(3.2, .33, 3)+.10*N(), .20, .5), 0, .75)*(1-.8*nw[:, 0]))[:, None])
    T = mix(T, DARK, (np.clip(.62*ss(f(.42, 6.5, 13)+.55*f(8, 2.2, 15), .16, .46)+.42*ss(f(1.6, .5, 17)+.12*N(), .24, .5), 0, .78)*(1-.75*nw[:, 0]))[:, None])
    return T*np.exp(rng.normal(0, .15, n))[:, None]*np.exp(rng.normal(0, .035, (n, 3)))
def loss(u, z, seed, amount):
    """Where the outer brick has come away: ragged areas of a square metre and more, a few in every fifty metres. 0..1, .5 at the rim."""
    a = fbm(u/4.6, z/1.9, 3, seed+20)+.30*fbm(u/.9, z/.5, 4, seed+21); return ss(a, .47-.27*amount, .53-.27*amount)
def lay(P, rng, frame, L, z0, z1, seed, top=None, bottom=None, ruin=0., scale=1., mortar=True, thick=BD, new=None, relief=1., stone_to=None, tint=1., pockets=.5, stain=None, cuts=None, holes=(), corner=None):
    """Lays one face. frame(u, z) -> (point on the face, unit along, unit out, unit up). u in 0..L, courses between z0 and z1.
    holes: openings (centre, sill, width, height, arched); bricks are cut to them. top(u), bottom(u): limits. stone_to(u): height up to which large granite blocks are used.
    corner: number of the face when four faces meet: the end bricks then turn the corner in every other course."""
    cl, ch = CL*scale, CH*scale; nz = int(np.floor((z1-z0)/ch)); nu = int(np.ceil(L/cl))+2; K_, I = np.meshgrid(np.arange(nz), np.arange(nu), indexing='ij'); z = z0+(K_+.5)*ch
    if corner is None: lo = np.maximum((I-.5*(K_ % 2))*cl, 0); hi = np.minimum((I+1-.5*(K_ % 2))*cl, L)
    else: own = (np.round(z0/ch).astype(int)+K_+corner) % 2 == 0; e_ = np.where(own, 0, thick+J*scale); lo = e_+I*cl; hi = np.minimum(lo+cl, L-e_)
    m = hi-lo > .06*scale; lo, hi, z = lo[m], hi[m], z[m]
    if cuts is not None:                                                   # (list of (from, to), lower edge): straight sided gaps, bricks trimmed to them
        iv, zc = cuts; iv = np.asarray(iv, float).reshape(-1, 2)
        if len(iv): j = np.clip(np.searchsorted(iv[:, 1], lo, 'right'), 0, len(iv)-1); a, b = iv[j, 0], iv[j, 1]; on = z > zc; hi2 = np.where(on & (hi > a) & (lo < a), a, hi); lo2 = np.where(on & (lo < b) & (hi > b) & (lo >= a), b, lo); dead = on & (lo >= a) & (hi <= b); m = ~dead & (hi2-lo2 > .05); lo, hi, z = lo2[m], hi2[m], z[m]
    for cu, zs_, wo, ho, arched in holes:
        hw = np.full(len(z), wo/2)
        if arched: t = z-(zs_+ho-wo/2); hw = np.where(t > 0, np.sqrt(np.maximum((wo/2)**2-t*t, 0)), hw)
        k = (z > zs_) & (z < zs_+ho) & (hw > .01) & (hi > cu-hw) & (lo < cu+hw)
        if k.any(): l2, h2, z2, w2 = lo[k], hi[k], z[k], hw[k]; lo, hi, z = np.r_[lo[~k], l2, np.maximum(l2, cu+w2)], np.r_[hi[~k], np.minimum(h2, cu-w2), h2], np.r_[z[~k], z2, z2]; m = hi-lo > .035*scale; lo, hi, z = lo[m], hi[m], z[m]
    u, w = (lo+hi)/2, hi-lo; inhole = lambda u, z: np.any([(np.abs(u-c_) < w_/2+.05) & (z > s_-.05) & (z < s_+h_) for c_, s_, w_, h_, _ in holes], 0) if len(holes) else np.zeros(np.shape(u), bool)
    if bottom is not None: m = z > bottom(u); u, w, z = u[m], w[m], z[m]
    if stone_to is not None:                                               # granite footing in larger blocks
        sl, sh = .92, CH*3.; g = stone_to(u); m = z < z0+np.ceil((g-z0)/sh)*sh; su, sz = u[m], z[m]; r = np.floor((sz-z0)/sh); off = (r % 2)*.4+.13*np.sin(r*7); c = np.floor((su+off)/sl); key = np.unique(np.c_[r, c], axis=0); r, c = key.T; bu = (c+.5)*sl-((r % 2)*.4+.13*np.sin(r*7)); bz = z0+(r+.5)*sh; lo_, hi_ = np.maximum(bu-sl/2, 0), np.minimum(bu+sl/2, L); q = (hi_-lo_ > .1) & ~inhole(bu, bz); bu, bz, bw = ((lo_+hi_)/2)[q], bz[q], (hi_-lo_)[q]; n = len(bu)
        if n: p, a, o, up = frame(bu, bz); f = rng.uniform(.86, 1.0, n); P.add('stone', p-o*(.17-rng.uniform(0, .035, n))[:, None], np.stack([a, -o, up], -1), np.c_[bw-rng.uniform(.012, .03, n), np.full(n, .40), sh-rng.uniform(.010, .022, n)], STONE*np.exp(rng.normal(0, .14, (n, 1)))*np.exp(rng.normal(0, .04, (n, 3)))*tint); P.add('mortar', p-o*.10, np.stack([a, -o, up], -1), np.c_[bw, np.full(n, .16), np.full(n, sh)], LIME*.85*tint)
        u, w, z = u[~m], w[~m], z[~m]
    rec = np.zeros(len(u)); keep = np.ones(len(u), bool)
    if top is not None: t = top(u); exists = z < t+rng.normal(0, .30*ch, len(u)); keep &= exists; edge = ss(z-t, -.4, 0)
    else: edge = 0; exists = keep.copy()
    cav = loss(u, z, seed, pockets+ruin); miss = cav+.10*rng.standard_normal(len(u)) > .5; rim = np.clip(1-np.abs(cav-.42)*2.6, 0, 1)*(cav > .02)*~miss; miss |= rng.random(len(u)) < .0012*relief; rec += relief*(.0045*rng.standard_normal(len(u))+.010*rng.random(len(u))**6+.015*edge*rng.random(len(u))); keep &= ~miss; e = cav
    nw = np.zeros(len(u)) if new is None else new(u, z); T = tints(rng, u, z, seed, nw)*tint; T = mix(T, mix(TAN, LIME, .45)*1.05, (rim*.55)[:, None])                                                   # fresh light edges round the broken places
    if stain is not None: T *= stain(u, z)[:, None]
    p, a, o, up = frame(u, z); i = keep; n = i.sum(); rx = rng.normal(0, .0045*relief, (len(u), 2)); A = np.stack([a+o*rx[:, :1]+up*rx[:, 1:]*.5, -o+a*rx[:, :1], up-a*rx[:, 1:]*.5], -1); jt = J*rng.uniform(.75, 1.35, len(u))*(1 if scale == 1 else .0)
    b_ = w < .62*cl if scale == 1 else np.zeros(len(u), bool)
    for kd, i in (('brick', keep & ~b_), ('half', keep & b_)): P.add(kd, (p-o*(thick/2+rec)[:, None])[i], A[i], np.c_[w-jt, np.full(len(u), thick), np.full(len(u), ch)-jt][i], T[i]/.92)
    if mortar: d = .006+.006*rng.random(len(u))**2+np.maximum(rec, 0)*(rec > .02); q = keep | (exists & (rng.random(len(u)) < .85)); dd = np.where(keep, d, .15+.05*rng.random(len(u))); mt = mix(LIME*1.12, np.array([.40, .345, .275]), ss(fbm(u/3.1, z/1.2, 3, seed+31), -.2, .3)[:, None])*np.where(keep, 1, .60)[:, None]*tint; P.add('mortar', (p-o*((thick+dd)/2+.01)[:, None])[q], np.stack([a, -o, up], -1)[q], np.c_[w, np.maximum(thick-dd, .03), np.full(len(u), ch)][q], mt[q])
    return n
def plane(o, a, up=(0, 0, 1)):
    """A flat face: origin at its lower left as seen from outside, a = direction along it; outward normal = a x up."""
    o = np.asarray(o, float); a = np.asarray(a, float)/np.linalg.norm(a); up = np.asarray(up, float); n = np.cross(a, up)
    def f(u, z): k = len(u); return o+np.outer(u, a)+np.outer(z, up), np.tile(a, (k, 1)), np.tile(n, (k, 1)), np.tile(up, (k, 1))
    return f
def arch(cu, z0, w, h):
    """Arched opening: centre, sill, width, full height"""
    return lambda u, z: (np.abs(u-cu) < w/2+.001) & (z > z0) & (z < z0+h-w/2+np.sqrt(np.maximum((w/2)**2-(u-cu)**2, 0)))
def opening(P, rng, frame, cu, z0, w, h, scale=1., tint=1., sill=True, rings=2):
    """Clean edges of an arched opening, all in brick: jambs laid in turn long and short, a sill, a double arch, and the brick lined tunnel behind."""
    if scale != 1: return
    r = w/2; zs = z0+h-r; nj = int(round((zs-z0)/CH)); z = z0+(np.arange(nj)+.5)*(zs-z0)/nj; ch = (zs-z0)/nj
    for sd in (-1, 1):
        lg = np.where(np.arange(nj) % 2 == 0, BL, BD); u = cu+sd*(r+lg/2); p, a, o, up = frame(u, z); T = mix(TAN, GREY, .35+.25*rng.random((nj, 1)))*np.exp(rng.normal(0, .12, (nj, 1)))*tint; P.add('brick', p-o*(BD/2-.004), np.stack([a, -o, up], -1), np.c_[lg-.010, np.full(nj, BD), np.full(nj, ch-.010)], T)
        for q in range(4): p, a, o, up = frame(np.full(nj, cu+sd*(r+BD/2)), z); off = (.5+q)*.262+.10*(np.arange(nj) % 2); P.add('brick', p-o*(off+.10)[:, None], np.stack([-o, -a*sd, up], -1) if sd > 0 else np.stack([o, -a*sd, up], -1), (.255, BD, ch-.010), T*.92)
    for k in range(rings+0):
        rk = r+(k+.5)*.150; n = max(9, int(round(np.pi*rk/.105))) | 1; th = (np.arange(n)+.5)/n*np.pi; u = cu+rk*np.cos(th); z = zs+rk*np.sin(th); p, a, o, up = frame(u, z); c, s_ = np.cos(th)[:, None], np.sin(th)[:, None]; rad = a*c+up*s_; tan = -a*s_+up*c
        for q in range(4 if k == 0 else 1): P.add('brick', p-o*(BD/2-(.012 if k == 0 else .004)+q*.262), np.stack([rad, -o, tan], -1), np.c_[np.full(n, .143), np.full(n, .25 if q else BD), np.full(n, np.pi*rk/n-.010)], mix(TAN, GREY, .25+.3*rng.random((n, 1)))*np.exp(rng.normal(0, .13, (n, 1)))*tint*(.92 if q else 1))
    if sill: n = int(np.ceil((w+.24)/BD)); u = cu+(np.arange(n)+.5-n/2)*(w+.24)/n; p, a, o, up = frame(u, np.full(n, z0-.045)); P.add('stone', p-o*.15, np.stack([a, -o, up], -1), ((w+.24)/n-.008, .42, .10), STONE*np.exp(rng.normal(0, .08, (n, 1)))*tint)
def paving(P, rng, frame, L, W, seed, tint=1., keep=None, wear=None):
    """Floor bricks 37 x 18 cm laid lengthwise in broken bond with light joints. frame(u, v) -> (point, along, across, up). keep, wear: functions of (u, v)"""
    c, w = .382, .192; nu, nv = int(L/c)+2, max(1, int(round(W/w))); w = W/nv; I, K_ = np.meshgrid(np.arange(nu), np.arange(nv)); sh = .5*(K_ % 2)+.06*np.sin(K_*2.7); lo, hi = np.maximum((I-sh)*c, 0), np.minimum((I+1-sh)*c, L); m = hi-lo > .05; lo, hi, v = lo[m], hi[m], ((K_+.5)*w)[m]; u = (lo+hi)/2
    n = len(u); wr = np.zeros(n) if wear is None else wear(u, v); p, a, b, up = frame(u, v); sink = .016*np.maximum(fbm(u/1.7, v/1.1, 3, seed+3)-.15, 0); T = floor_tint(rng, u, v, seed, wr)*tint; ti = rng.normal(0, .0022, (n, 2)); A = np.stack([a+up*ti[:, :1], b+up*ti[:, 1:], up-a*ti[:, :1]-b*ti[:, 1:]], -1); k = np.ones(n, bool) if keep is None else keep(u, v)
    P.add('slab', (p+up*(rng.normal(0, .0011, n)-.045-sink-.010*wr)[:, None])[k], A[k], np.c_[hi-lo-.009, np.full(n, w-.009), np.full(n, .09)][k], T[k]); q = k | (rng.random(n) < .5); P.add('mortar', (p-up*(.055+sink+.012*wr)[:, None])[q], np.stack([a, b, up], -1)[q], np.c_[hi-lo+.002, np.full(n, w+.002), np.full(n, .10)][q], LIME*.92*tint*np.where(k, 1, .5)[q, None])
def floor_tint(rng, u, v, seed, wr=0.):
    n = len(u); T = mix(FLOOR, GREY*1.05, np.clip(.25+.3*rng.standard_normal(n), 0, 1)[:, None]*.7); T = T*np.exp(rng.normal(0, .12, (n, 1)))*(1+.38*fbm(u/2.7, v/1.3, 4, seed))[:, None]; T = mix(T, DARK*1.25, (.55*ss(fbm(u/1.1, v/.8, 4, seed+7), .12, .42))[:, None]); return T*(1+.16*np.asarray(wr))[:, None] if np.ndim(wr) else T
