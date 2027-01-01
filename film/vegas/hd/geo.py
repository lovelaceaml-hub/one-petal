"""Mesh tools and the church building, measured from two photographs (looked at only), the county sketch and USGS lidar.
Local axes: x east from the middle of the entrance tower, y north from the main wall (so the street side is minus y), z up from the lot."""
import math, os, sys
import numpy as np
from scipy.interpolate import CubicSpline
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get('ONE_PETAL_ROOT') or os.path.join(HERE, '..', '..'); ROOT = os.path.abspath(os.path.join(ROOT, 'film') if os.path.isdir(os.path.join(ROOT, 'film')) else ROOT); sys.path.insert(0, ROOT)
import spec
EX, EY = spec.CHURCH_ENTRANCE; YWL = EY+2.715; ORG = (EX, YWL, 0.)        # the main wall plane is 2.715 m behind the tower face
A = os.path.join(ROOT, 'assets')+'/'; DATA = os.path.join(HERE, '..', 'data')+'/'; CACHE = os.path.join(HERE, 'cache')+'/'; os.makedirs(CACHE, exist_ok=True)
H = 6.60; XW, XE = -17.37, 26.83; DEP = 32.6
_r = np.random.default_rng(11); _k = _r.normal(size=(26, 3)); _k /= np.linalg.norm(_k, axis=1)[:, None]; _wl = np.geomspace(.09, 1.6, 26); _k *= (2*np.pi/_wl)[:, None]; _ph = _r.uniform(0, 6.28, 26); _am = _wl**.62; _am /= np.sqrt((_am**2).sum()/2)
def wob(p, a=.0022):
    """Hand trowelled unevenness: a sum of long and short waves, metres."""
    p = np.asarray(p, float); o = np.zeros(p.shape[:-1])
    for k, h, m in zip(_k, _ph, _am): o += m*np.sin(p@k+h)
    return a*o
def lines(a, b, r, seg, res):
    n = max(1, int(math.ceil((b-a-2*r)/res))) if res else 1; e = r*np.arange(seg)/seg if r > 0 else np.zeros(0)
    return np.concatenate([a+e, np.linspace(a+r, b-r, n+1), (b-e)[::-1]])
class M:
    """Collects quads. smooth marks curved or plastered parts."""
    def __init__(s, name, mat, smooth=False, weld=True): s.name, s.mat, s.smooth, s.weld = name, mat, smooth, weld; s.V = []; s.F = []; s.A = []; s.n = 0
    def add(s, V, F, a=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, int).reshape(-1, 4); s.V.append(V); s.F.append(F+s.n); s.n += len(V); s.A.append(np.full((len(V), 4), 0. if a is None else 1.) if a is None else np.broadcast_to(np.asarray(a, float), (len(V), 4)).copy()); return s
    def grid(s, P, flip=False, a=None):
        h, w = P.shape[:2]; i = np.arange(h*w).reshape(h, w); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); return s.add(P.reshape(-1, 3), q[:, ::-1] if flip else q, a)
    def rbox(s, x0, x1, y0, y1, z0, z1, r=.002, seg=1, res=0, wb=0, skip='', a=None, xf=None):
        """Box with rounded edges. skip: any of W E S N B T. wb: unevenness in metres."""
        lo = np.array([x0, y0, z0], float); hi = np.array([x1, y1, z1], float); r = min(r, .49*(hi-lo).min()); L = [lines(lo[i], hi[i], r, seg, res) for i in range(3)]
        for ax, sd, nm in ((0, 0, 'W'), (0, 1, 'E'), (1, 0, 'S'), (1, 1, 'N'), (2, 0, 'B'), (2, 1, 'T')):
            if nm in skip: continue
            b, c = [(1, 2), (2, 0), (0, 1)][ax]; U, W = np.meshgrid(L[b], L[c]); P = np.zeros(U.shape+(3,)); P[..., b] = U; P[..., c] = W; P[..., ax] = (hi if sd else lo)[ax]
            q = np.clip(P, lo+r, hi-r); v = P-q; n = v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); P = q+n*r
            if wb: P = P+n*wob(P, wb)[..., None]
            if xf is not None: P = P@xf[0].T+xf[1]
            s.grid(P, flip=not sd, a=a)
        return s
    def rod(s, pts, r, k=12, cap=True, a=None, taper=None):
        pts = np.asarray(pts, float); n = len(pts); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(t[0], (0, 0, 1.)); u = np.cross(t[0], (1., 0, 0)) if np.linalg.norm(u) < 1e-3 else u; u /= np.linalg.norm(u); th = np.arange(k+1)*2*np.pi/k; P = np.zeros((n, k+1, 3))
        for i in range(n):
            u = u-t[i]*np.dot(u, t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); rr = r if taper is None else r*taper[i]; P[i] = pts[i]+rr*(np.cos(th)[:, None]*u+np.sin(th)[:, None]*w)
        s.grid(P, a=a)
        if cap:
            for i, f in ((0, True), (n-1, False)): c = pts[i]; Q = np.stack([np.broadcast_to(c, (k+1, 3)), P[i]]); s.grid(Q, flip=not f, a=a)
        return s
    def lathe(s, prof, org, ax=2, k=32, a=None):
        """prof: list of (radius, height) along the axis."""
        th = np.arange(k+1)*2*np.pi/k; p = np.array(prof, float); P = np.zeros((len(p), k+1, 3)); b, c = [(1, 2), (2, 0), (0, 1)][ax]; P[..., b] = p[:, :1]*np.cos(th); P[..., c] = p[:, :1]*np.sin(th); P[..., ax] = p[:, 1:]; return s.grid(P+np.asarray(org, float), a=a)
    def arrays(s):
        V = np.concatenate(s.V); F = np.concatenate(s.F); C = np.concatenate(s.A)
        if s.weld:
            _, i, inv = np.unique(np.round(V*2e4).astype(np.int64), axis=0, return_index=True, return_inverse=True); V = V[i]; C = C[i]; F = inv.ravel()[F]
            bad = (F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 2] == F[:, 3]) | (F[:, 3] == F[:, 0]) | (F[:, 0] == F[:, 2]) | (F[:, 1] == F[:, 3]); return V, F[~bad], F[bad], C
        return V, F, np.zeros((0, 4), int), C
def mesh(bpy, name, V, F, mat, smooth, T=None, C=None, uv=None, loc=ORG, col=None):
    """Quads F and triangles T (vertex indexes) into an object."""
    F = np.asarray(F, np.int32).reshape(-1, 4); T = np.zeros((0, 3), np.int32) if T is None else np.asarray(T, np.int32).reshape(-1, 3); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); lp = np.concatenate([F.ravel(), T.ravel()]); me.loops.add(len(lp)); me.loops.foreach_set('vertex_index', lp)
    tot = np.concatenate([np.full(len(F), 4, np.int32), np.full(len(T), 3, np.int32)]); st = np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32); me.polygons.add(len(tot)); me.polygons.foreach_set('loop_start', st); me.polygons.foreach_set('loop_total', tot); me.polygons.foreach_set('use_smooth', np.full(len(tot), bool(smooth)))
    if C is not None: at = me.attributes.new('tint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.asarray(C, 'f4').ravel())
    if uv is not None: u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.asarray(uv, 'f4')[lp].ravel())
    if mat: me.materials.append(mat)
    me.update(); me.validate()
    if smooth and 0 < len(V) < 1500000 and len(me.vertices) == len(V):      # shading follows the large faces and not the thin rounded edges, or every flat board would look like a cushion
        V = np.asarray(V, float); N = np.zeros((len(V), 3)); n = np.cross(V[F[:, 2]]-V[F[:, 0]], V[F[:, 3]]-V[F[:, 1]]); [np.add.at(N, F[:, i], n) for i in range(4)]
        if len(T): n = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); [np.add.at(N, T[:, i], n) for i in range(3)]
        q = np.linalg.norm(N, axis=1); N[q < 1e-14] = (0, 0, 1); me.normals_split_custom_set_from_vertices((N/np.maximum(q, 1e-14)[:, None]).astype('f4'))
    o = bpy.data.objects.new(name, me); o.location = loc; (col or bpy.context.scene.collection).objects.link(o); return o
def tri_of(F):
    """Quads with a doubled corner become triangles."""
    out = []
    for q in F:
        u = list(dict.fromkeys(q.tolist()))
        if len(u) == 3: out.append(u)
    return np.array(out, np.int32).reshape(-1, 3)
def bed(mort, p, q, D, S, N, L, rng, r, eaves):
    """Cement pushed under the hip caps by hand. It stands as a lumpy face below the cap edge, rides up over the cut tiles, fills the pans, sags, and here and there a piece has cracked out.
    eaves: (left end, right end) of the front eave and of the side eave, seen from outside."""
    dt = .0065; t = np.arange(-.02, L-.02, dt); o = np.concatenate([np.linspace(.062, .100, 5)[:-1], np.linspace(.100, .235, 34)]); low = p[2]-.012
    def rough(c): x = rng.normal(size=int(len(t)*dt/c)+6); return CubicSpline(np.arange(len(x)), x)(t/c+1.5)
    for s in (-1, 1):
        a, b = (np.array(v, float) for v in eaves[0 if s*S[1] < 0 else 1]); W = np.linalg.norm(b-a); U = (b-a)/W; Nf = np.cross(U, D); Nf /= np.linalg.norm(Nf); Nf = Nf*np.sign(Nf[2]); V = np.cross(Nf, U); V = V*np.sign(V[2]); pit = W/int(round(W/PIT)); O, T_ = np.meshgrid(o, t)
        G = p+T_[..., None]*D+(s*O)[..., None]*S; base = -((G-a)@Nf)/float(N@Nf); f = ((G-a)@U)/pit+.05; row = np.mod((((G-a)@V)+.05)/EXPO, 1.); tile = base+(sprof(f)*(1-.08*row)+.010+.024*(1-row))/float(N@Nf)
        lump = .0040*wob(G*2.6, 1.)+.0026*wob(G*8., 1.)+.0011*rng.normal(size=O.shape); k = np.clip(1.25*np.exp(.30*rough(.10)+.22*rough(.032)), .55, 2.6)[:, None]
        face = .071-np.maximum(O-.103, 0)*k-6.*np.maximum(O-.103, 0)**2+lump; ride = np.clip(.030+.014*rough(.07)+.010*rough(.022), .004, .075)[:, None]; over = tile+.007*np.clip(1-(O-.103)/ride, -4, 1)+.55*lump; e = np.where(O < .103+ride, np.maximum(face, over), face); e = np.minimum(e, np.where(O < .103, .074+.3*lump, 9.))
        e = e-np.clip(rough(.23)-1.45, 0, 1)[:, None]*.07*np.clip((O-.098)/.01, 0, 1); e = np.maximum(e, tile-.02)
        P = G+e[..., None]*N; P[..., 2] = np.maximum(P[..., 2], low); ok = (((G-a)@V) > -.03) & (((G-a)@U) > -.02) & (((G-a)@U) < W+.02); i = np.arange(O.size).reshape(O.shape); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[ok[:-1, :-1] & ok[1:, 1:]]; mort.add(P, F[:, ::-1] if s > 0 else F)
# ---------------------------------------------------------------- walls with openings
def wall(m, x0, x1, z0, z1, y, holes=(), r=.012, dep=.14, res=.04, wb=.0022, seg=3):
    """Street facing plaster wall in the plane y. holes: (x0, x1, z0, z1, depth). Corners of openings are rounded like real plaster returns."""
    def cuts(a, b, i):
        c = {a, b}
        for h in holes:
            sk = h[5] if len(h) > 5 else ''
            for e, sg, q in ((h[i], -1, 'WB'[i//2]), (h[i+1], 1, 'ET'[i//2])):
                if q in sk: c.add(e); continue
                for k in range(seg+1): c.add(round(e+sg*r*k/seg, 6))
        c = sorted(v for v in c if a <= v <= b); o = [c[0]]
        for u, v in zip(c, c[1:]): n = max(1, int(math.ceil((v-u)/res))); o += list(np.linspace(u, v, n+1)[1:])
        return np.array(o)
    X, Z = cuts(x0, x1, 0), cuts(z0, z1, 2); U, W = np.meshgrid(X, Z); P = np.stack([U, np.full(U.shape, y, float), W], -1); off = np.zeros(U.shape)
    for h in holes:
        sk = h[5] if len(h) > 5 else ''; dx = np.maximum(np.maximum(h[0]-U if 'W' not in sk else 0*U, U-h[1] if 'E' not in sk else 0*U), 0); dz = np.maximum(np.maximum(h[2]-W if 'B' not in sk else 0*U, W-h[3] if 'T' not in sk else 0*U), 0); d = np.hypot(dx, dz); k = d < r; off[k] = np.maximum(off[k], r-np.sqrt(np.maximum(0, r*r-(r-d[k])**2)))
    w = wob(P, wb)*np.clip(1-off/r, 0, 1); P[..., 1] += off-w; m_x = (X[:-1]+X[1:])/2; m_z = (Z[:-1]+Z[1:])/2; MX, MZ = np.meshgrid(m_x, m_z); keep = np.ones(MX.shape, bool)
    for h in holes: keep &= ~((MX > h[0]) & (MX < h[1]) & (MZ > h[2]) & (MZ < h[3]))
    i = np.arange(U.size).reshape(U.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[keep]; m.add(P, q)
    for h in holes:
        a, b, c, d = h[:4]; e = h[4] if len(h) > 4 else dep; sk = h[5] if len(h) > 5 else ''; ys = np.linspace(y+r, y+e, max(2, int(e/.04)+1))
        for ln, f in (((a, None), 0), ((b, None), 1), ((None, c), 2), ((None, d), 3)):
            if 'WEBT'[f] in sk: continue
            if f < 2: zz = Z[(Z >= c-1e-6) & (Z <= d+1e-6)]; Q = np.zeros((len(ys), len(zz), 3)); Q[..., 0] = ln[0]; Q[..., 1] = ys[:, None]; Q[..., 2] = zz; m.grid(Q, flip=f == 0)
            else: xx = X[(X >= a-1e-6) & (X <= b+1e-6)]; Q = np.zeros((len(ys), len(xx), 3)); Q[..., 0] = xx; Q[..., 1] = ys[:, None]; Q[..., 2] = ln[1]; m.grid(Q, flip=f == 3)
# ---------------------------------------------------------------- clay tiles
PIT, EXPO, TL = .300, .368, .435
def sprof(u):
    """Height of an S tile across its width, u from 0 to 1."""
    u = np.mod(u, 1.); b = np.clip((u-.40)/.60, 0, 1); p = np.clip(u/.40, 0, 1); return np.where(u > .40, .012+.066*np.sin(np.pi*b)**.80, .012*(1-np.sin(np.pi*p)**.8))
def tile_mesh(rng, nu=22, nv=5):
    """One tile: outer skin, butt end and underside. Returns grid points in (across, up the slope, height)."""
    u = np.concatenate([np.linspace(0, .40, 7)[:-1], .40+.60*(1-np.cos(np.linspace(0, np.pi, nu-6)))/2]); u = np.append(u, 1.10); th = .017
    h = sprof(np.minimum(u, .9999)); h[-1] = .004; h[0] = .012; v = np.linspace(0, TL, nv); return u*PIT-.05*PIT, h, v, th
def roof_tiles(m, mort, a, b, c, d, rng, eave=.05, clip=()):
    """Tiles on the slope whose eave runs from a to b (left to right seen from outside) and top edge from d to c. clip: planes (point, inward normal) for hips."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d)); U = (b-a)/np.linalg.norm(b-a); N = np.cross(U, d-a); N /= np.linalg.norm(N); V = np.cross(N, U); Hs = float(np.dot(d-a, V)); W = np.linalg.norm(b-a); n = int(round(W/PIT)); pit = W/n; nr = int(math.ceil((Hs+eave)/EXPO)); u, h, v, th = tile_mesh(rng)
    for j in range(nr):
        slip = rng.normal(0, .004)
        for i in range(n):
            v0 = -eave+j*EXPO+rng.normal(0, .005)+slip; u0 = i*pit+rng.normal(0, .0035); rot = rng.normal(0, .007); lift = .026+rng.normal(0, .0025); roll = rng.normal(0, .006); ln = min(TL, Hs-v0+.0)
            if ln < .05: continue
            vv = v*ln/TL; tint = np.array([rng.random(), rng.random(), rng.random(), i+j*n]); tilt = lift*(1-vv/TL)+.008
            uu, VV = np.meshgrid(u*pit/PIT, vv); hh = h[None]*(1-.10*vv[:, None]/TL)+tilt[:, None]+roll*(uu-pit/2)+rng.normal(0, .0006, uu.shape); x = u0+uu-rot*VV; y = v0+VV+rot*uu; edge = rng.normal(0, .0016, len(u)); y[0] += edge
            if rng.random() < .10: k0 = rng.integers(2, len(u)-3); y[0, k0:k0+2] += rng.uniform(.006, .02)      # a chip on the butt edge
            P = a+x[..., None]*U+y[..., None]*V+hh[..., None]*N; B = P[0]-th*N+.0*V; I = np.stack([B, P[0]]); under = np.stack([B+(vv[-1]*.6)*V-.01*N, B])
            for G in (P, I, under):
                keep = np.ones(G.shape[:2], bool)
                for q, nn in clip:
                    s_ = (G-np.array(q))@np.array(nn); keep &= s_ > -.17; G = np.where((s_ < 0)[..., None], G-s_[..., None]*np.array(nn), G)
                if keep.all(): m.grid(G, a=tint)
                elif keep.any():
                    i_ = np.arange(keep.size).reshape(keep.shape); q_ = np.stack([i_[:-1, :-1], i_[:-1, 1:], i_[1:, 1:], i_[1:, :-1]], -1).reshape(-1, 4); q_ = q_[keep.ravel()[q_].all(1)]; m.add(G, q_, tint)
    # mortar and bird stops behind the first row
    x = np.linspace(0, W, n*18+1); top = sprof((x/pit+.05) % 1.)+.018+rng.normal(0, .0015, len(x)); P = np.stack([a+x[:, None]*U+(-eave+.035)*V-.03*N, a+x[:, None]*U+(-eave+.035)*V+top[:, None]*N])
    if clip:                                                 # none past the hip, where its edge would hang out below the corner
        ok = np.all([(P[0]-np.array(q))@np.array(nn) > 0 for q, nn in clip], 0); i = np.where(ok)[0]; P = P[:, i[0]:i[-1]+1] if len(i) else P[:, :0]
    if P.shape[1] > 1: mort.grid(P)
def hip(m, mort, p, q, rng, r=.098, eaves=None):
    """Barrel caps running down a hip from the top q to the corner p, bedded in mortar, with a stacked end."""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q-p); D = (q-p)/L; S = np.cross(D, (0, 0, 1.)); S /= np.linalg.norm(S); N = np.cross(S, D); n = int(L/.335); th = np.linspace(-.12, np.pi+.12, 15)
    for j in range(n+1):
        s0 = j*L/(n+.6)-.03; ln = min(.42, L-s0+.02); 
        if ln < .06: continue
        t = np.linspace(0, ln, 5); tint = np.array([rng.random(), rng.random(), rng.random(), 900+j]); wob_ = rng.normal(0, .006); rr = r*(1.03+.10*(1-t/.42)); lift = .062+.024*(1-t/.42)
        P = (p+(s0+t)[:, None]*D)[:, None]+(rr[:, None]*np.cos(th))[..., None]*S+((rr*.92)[:, None]*np.sin(th)+lift[:, None])[..., None]*N+(wob_*t)[:, None, None]*S; m.grid(P, a=tint)
        inn = P[0]-.016*((P[0]-(p+s0*D+lift[0]*N))/r); m.grid(np.stack([inn, P[0]]), a=tint); m.grid(np.stack([inn+.25*D, inn]), a=tint)
    for k in range(4):       # stacked ends of the under layers at the corner
        rr = r*(.97-.13*k); th2 = np.linspace(0, np.pi, 13); o = p-.012*D+(.058-.016*k)*N; R0 = o+rr*np.cos(th2)[:, None]*S+rr*.9*np.sin(th2)[:, None]*N; R1 = o+(rr-.011)*np.cos(th2)[:, None]*S+(rr-.011)*.9*np.sin(th2)[:, None]*N; m.grid(np.stack([R1, R0]), a=(.3+.1*k, .5, .5, 950+k)); m.grid(np.stack([R0, R0+.2*D]), a=(.3, .5, .5, 950)); mort.grid(np.stack([R1+.006*D, np.broadcast_to(o+.006*D, R1.shape)]))
    if eaves is not None: return bed(mort, p, q, D, S, N, L, rng, r, eaves)
    t = np.linspace(0, L, int(L/.03)); b = p+t[:, None]*D; low = p[2]-.010
    for s in (-1, 1):       # the bed ends at the eave line on both sides of the corner and never hangs below it
        w = rng.normal(0, .004, len(t)); room = np.full(len(t), 9.)
        for a in (0, 1):
            if abs(q[a]-p[a]) > .01 and s*S[a]*(q[a]-p[a]) < 0: room = np.minimum(room, np.abs(b[:, a]-p[a])/abs(S[a])+.012)
        rows = [b+(s*np.minimum(o+w*k, room))[:, None]*S+(e+w*j)[:, None]*N for o, k, j, e in ((r*1.05+.050, 1, 0, -.085), (r*1.05+.006, .7, 1, .030), (r*.80, 0, 0, .085))]
        for R_ in rows: R_[:, 2] = np.maximum(R_[:, 2], low)
        mort.grid(np.stack(rows), flip=s > 0)
