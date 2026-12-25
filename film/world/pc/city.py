"""Paris round the tower from the open map: real outlines, heights and roof tops, cut windows, dormers, chimneys, cornices, trees, cars, river walls and bridges. Frame: tower centre, forward = the axis to the Trocadero. Ground at the tower lies PZ above the sea of the globe."""
from pcio import *
from gen import ss, fbm
import shapely, time
PZ = 18.; EYES = np.array([(0, -2400), (0, -1300), (0, -720), (0, -350), (0, -100), (-10, 230)], float); PATHY = (-1400., 260.)
def load(): z = np.load(DATA+'/paris.npz'); return {k: z[k] for k in z}
def dist(x, y): return np.hypot(x, y-np.clip(y, *PATHY))          # distance from the line of flight
class City:
    def __init__(s, D):
        s.D = D; s.C = D['corner']/10.; s.off = D['ring']; s.ro = D['build']; s.base = D['base']/10.+PZ; s.eave = np.maximum(D['eave']/10., 2.6); s.top = D['top']/10.; s.n = len(s.base); f = s.off[s.ro[:-1]]; s.cx = np.add.reduceat(s.C[:, 0], f)/np.maximum(np.diff(np.r_[f, len(s.C)]), 1); s.cy = np.add.reduceat(s.C[:, 1], f)/np.maximum(np.diff(np.r_[f, len(s.C)]), 1); s.d = dist(s.cx, s.cy); s.rng = np.random.default_rng(6)
    def poly(s, i):
        r = [s.C[s.off[k]:s.off[k+1]] for k in range(s.ro[i], s.ro[i+1])]; r = [q for q in r if len(q) > 2]; p = shapely.Polygon(r[0], r[1:]) if r else shapely.Polygon(); p = p if p.is_valid else p.buffer(0)
        if p.geom_type != 'Polygon': p = max(p.geoms, key=lambda g: g.area) if hasattr(p, 'geoms') and len(p.geoms) else shapely.Polygon()
        return shapely.simplify(p, .25 if s.d[i] < 2600 else 1.2)
def cdt(area):
    """Constrained triangles of a polygon as an (n,3,2) array"""
    if area.is_empty: return np.zeros((0, 3, 2))
    t = shapely.constrained_delaunay_triangles(area); c = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]; return c
def build(S, part=0, of=1):
    t0 = time.time(); D = load(); c = City(D); rng = np.random.default_rng(16+part); near, mid, far = [np.nonzero(q)[0][part::of] for q in (c.d < 1150, (c.d >= 1150) & (c.d < 2700), c.d >= 2700)]
    st, zi, sl, gl, fa, ot = [Mesh() for _ in range(6)]; W, DM, CH, RL = [], [], [], []; stone = lin((214, 199, 172)); zinc = lin((112, 118, 127)); slate = lin((66, 70, 79)); gravel = lin((140, 134, 126)); tile = lin((150, 92, 66))
    allp = {}; ids = np.nonzero(c.d < 2700)[0]; allp = {int(i): c.poly(i) for i in ids}; keys = np.array(list(allp)); tree = shapely.STRtree([allp[k] for k in keys]); RT = {'zi': [], 'sl': [], 'ot': []}
    def roof(tr, zf, key, col, i):                                     # triangles in plan, height function, and metres along eave and up the slope
        if not len(tr): return
        z = zf(tr); V = np.concatenate([tr, z[..., None]], -1); a, b = V[:, 1]-V[:, 0], V[:, 2]-V[:, 0]; n = np.cross(a, b); fl = n[:, 2] < 0; V[fl] = V[fl][:, ::-1]; n[fl] *= -1; g = -n[:, :2]/np.maximum(n[:, 2:], 1e-6); m = np.linalg.norm(g, axis=1, keepdims=True); up = np.where(m > .02, g/np.maximum(m, 1e-9), [[0., 1.]]); al = np.c_[up[:, 1], -up[:, 0]]; f = np.sqrt(1+m*m); Q = np.stack([(V[..., :2]*al[:, None]).sum(-1), (V[..., :2]*up[:, None]).sum(-1)*f, np.zeros(V.shape[:2])], -1); RT[key].append((V, np.tile(col, (len(V), 1)), Q, np.full(len(V), i % 251)))
    def make(i, lod):
        p = allp[int(i)] if lod < 2 else c.poly(i)
        if p.is_empty or p.area < 8 or (p.area < 34 and c.eave[i] > 7) or (abs(c.cx[i]) < 115 and -430 < c.cy[i] < -60 and c.eave[i] > 5.5): return                            # nothing that would stand there like a monument
        b, e, tp = c.base[i], c.eave[i], c.top[i]; r = rng.random(6); k = c.D['kind'][i]; wc = stone*np.exp(rng.normal(0, .09))*np.array([1, 1+.03*(r[1]-.5), 1+.12*(r[2]-.5)]); wc = lin((222, 218, 208))*(.8+.2*r[4]) if r[0] < .13 else lin((158, 108, 84))*(.8+.3*r[4]) if r[0] < .16 else wc; zw = b+e; tp = np.clip(tp, e+.5, e+9) if tp > 0 else e+(4.6 if 9 < e < 32 else 1.2); tp = min(tp, e+1.+.40*np.sqrt(p.area)); hh = tp-e; mon = abs(c.cx[i]) < 330 and 400 < c.cy[i] < 720 and p.area > 1500; mans = not mon and hh > 2.0 and 8 < e < 34 and p.area > 60 and not k
        ring = [np.array(p.exterior.coords)[:-1]]+[np.array(q.coords)[:-1] for q in p.interiors]
        for h, q in enumerate(ring):
            ar = np.dot(q[:, 0], np.roll(q[:, 1], -1))-np.dot(q[:, 1], np.roll(q[:, 0], -1)); q = q if (ar > 0) == (h == 0) else q[::-1]; n = np.roll(q, -1, 0); L = np.linalg.norm(n-q, axis=1); ok = L > .3; q, n, L = q[ok], n[ok], L[ok]; o = np.c_[(n-q)[:, 1], -(n-q)[:, 0]]/L[:, None]; m = (q+n)/2; vis = ((EYES[None]-m[:, None])*o[:, None]).sum(-1).max(1) > 0
            for a, bb, l, oo, mm, v in zip(q, n, L, o, m, vis): W.append((a[0], a[1], bb[0], bb[1], b, zw, l, oo[0], oo[1], *wc, i, lod, v, mans, mon))
        if lod == 2:
            tr = cdt(p); cc = (zinc if r[3] < .55 else gravel if r[3] < .85 else tile*.9)*np.exp(rng.normal(0, .16)); in_ = p.buffer(-min(3., np.sqrt(p.area)*.2), join_style='mitre') if hh > 1.4 and p.area < 6000 else None
            if in_ is not None and not in_.is_empty: roof(cdt(p.difference(in_)), lambda t, q=in_: np.where(shapely.distance(shapely.points(t), q) < .02, zw+hh*.8, zw), 'ot', cc, i); roof(cdt(in_) if in_.geom_type == 'Polygon' else np.concatenate([cdt(g) for g in in_.geoms]), lambda t: np.full(t.shape[:2], zw+hh*.8), 'ot', cc*1.05, i)
            else: roof(tr, lambda t: np.full(t.shape[:2], zw+(hh if hh < 1.4 else 0)), 'ot', cc, i)
            return
        def zone(A, B, za, zb, key, col):                              # sloping band between the outline A and the inner outline B
            z = A.difference(B)
            if z.is_empty: return
            for g in (z.geoms if hasattr(z, 'geoms') else [z]):
                if g.geom_type == 'Polygon' and g.area > .05: roof(cdt(g), lambda t: np.where(shapely.distance(shapely.points(t), B) < .02, zb, za), key, col, i)
        flat = lambda A, z, key, col: [roof(cdt(g), lambda t: np.full(t.shape[:2], z), key, col, i) for g in (A.geoms if hasattr(A, 'geoms') else [A]) if g.geom_type == 'Polygon' and not g.is_empty]
        zc = zinc*np.exp(rng.normal(0, .13)); 
        if mans:
            d1 = min(1.35+.5*r[4], np.sqrt(p.area)*.16); z1 = zw+min(hh*.74, 4.9); A = p.buffer(-.25, join_style='mitre'); B1 = p.buffer(-d1, join_style='mitre'); d2 = d1+min(4.6, np.sqrt(p.area)*.22); B2 = p.buffer(-d2, join_style='mitre')
            if B1.is_empty: flat(p, zw+.4, 'zi', zc); return
            sk, sc = ('sl', slate*np.exp(rng.normal(0, .12))) if r[5] < .62 else ('zi', zc*.92); flat(p.difference(A), zw+.02, 'zi', zc*.9); zone(A, B1, zw+.02, z1, sk, sc)
            if B2.is_empty: flat(B1, z1, 'zi', zc)
            else: zone(B1, B2, z1, max(zw+hh, z1+.5), 'zi', zc); flat(B2, max(zw+hh, z1+.5), 'zi', zc*1.04)
            if lod == 0 and not B2.is_empty:                             # roof lights, vents, lift housings
                x0, y0, x1, y1 = B2.bounds; ang = np.arctan2(*(ring[0][1]-ring[0][0])[::-1]); zt_ = max(zw+hh, z1+.5)
                for _ in range(int(min(B2.area/22, 26))):
                    x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
                    if B2.contains(shapely.Point(x, y).buffer(.9)): q_ = rng.random(); box(ot, x, y, zt_-.1, *((.55, .4, .28) if q_ < .5 else (.16, .16, rng.uniform(.6, 1.3)) if q_ < .8 else (rng.uniform(.7, 1.3), rng.uniform(.6, 1.1), rng.uniform(.8, 1.9))), ang, lin((58, 64, 72)) if q_ < .5 else lin((168, 160, 148))*rng.uniform(.6, 1.1))
        elif not mon and hh > 1.6 and p.area < 1500 and r[3] < .8:
            B = p.buffer(-min(4.5, np.sqrt(p.area)*.26), join_style='mitre'); kk = ('zi', zc) if r[3] < .5 else ('sl', slate) if r[3] < .68 else ('ot', tile*.8)
            if B.is_empty: flat(p, zw+.3, 'zi', zc)
            else:
                zone(p, B, zw, zw+hh, *kk); flat(B, zw+hh, *kk); x0, y0, x1, y1 = B.bounds; ang = np.arctan2(*(ring[0][1]-ring[0][0])[::-1])
                for _ in range(int(min(B.area/20, 30)) if lod == 0 else 0):
                    x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
                    if B.contains(shapely.Point(x, y).buffer(.8)): q_ = rng.random(); box(ot, x, y, zw+hh-.1, *((.55, .4, .3) if q_ < .45 else (.18, .18, rng.uniform(.7, 1.5)) if q_ < .7 else (rng.uniform(.6, 1.8), .35, rng.uniform(1.1, 2.3))), ang, lin((58, 64, 72)) if q_ < .45 else lin((176, 120, 92))*rng.uniform(.7, 1.1) if q_ > .85 else lin((168, 160, 148))*rng.uniform(.6, 1.1))
        else:                                                          # flat roof with a low wall round it and a few boxes on top
            A = p.buffer(-.35, join_style='mitre'); flat(p.difference(A), zw+.0, 'ot', wc*.85); cc = gravel*np.exp(rng.normal(0, .15)); flat(A, zw-.45, 'ot', cc)
            if not A.is_empty:
                for g in (A.geoms if hasattr(A, 'geoms') else [A]): 
                    for rr in [g.exterior]+list(g.interiors): q = np.array(rr.coords); P4 = np.stack([np.c_[q[:-1], np.full(len(q)-1, zw-.45)], np.c_[q[1:], np.full(len(q)-1, zw-.45)], np.c_[q[1:], np.full(len(q)-1, zw)], np.c_[q[:-1], np.full(len(q)-1, zw)]], 1); ot.quads(P4, wc*.8)
                x0, y0, x1, y1 = A.bounds
                for _ in range(int(min(p.area/38, 34))):
                    x, y = rng.uniform(x0, x1), rng.uniform(y0, y1); w = rng.uniform(.8, 2.4)
                    if A.contains(shapely.Point(x, y).buffer(w*1.3)): box(ot, x, y, zw-.5, w, rng.uniform(.7, 1.6), rng.uniform(.8, 2.6), np.arctan2(*(ring[0][1]-ring[0][0])[::-1]), gravel*rng.uniform(.8, 1.4))
    for i in near: make(i, 0)
    for i in mid: make(i, 1)
    for i in far: make(i, 2)
    for key, M in (('zi', zi), ('sl', sl), ('ot', ot)):
        if RT[key]: V = np.concatenate([q[0] for q in RT[key]]); C = np.concatenate([q[1] for q in RT[key]]); Q = np.concatenate([q[2] for q in RT[key]]); a = np.concatenate([q[3] for q in RT[key]]); M.add(V.reshape(-1, 3), np.arange(len(V)*3), np.repeat(C, 3, 0), Q.reshape(-1, 3), np.repeat(a, 3))
    print(part, 'roofs %.0f s' % (time.time()-t0), flush=True); W = np.array(W); A, B = W[:, :2], W[:, 2:4]; L = W[:, 6]; o = W[:, 7:9]; col = W[:, 9:12]; ident = W[:, 12].astype(int); lod = W[:, 13].astype(int); vis = W[:, 14] > 0; mans = W[:, 15] > 0
    mid_ = (A+B)/2+o*.7; party = np.zeros(len(W), bool); lower = np.zeros(len(W)); j = np.nonzero(lod < 2)[0]; hit = tree.query(shapely.points(mid_[j]), predicate='within'); oi = keys[hit[1]]; party[j[hit[0]]] = True; lower[j[hit[0]]] = np.maximum(lower[j[hit[0]]], c.base[oi]+c.eave[oi])
    P3 = lambda q, z: np.c_[q, z]; z0, z1 = W[:, 4]-2., W[:, 5]
    def wall(m, M, za=None, plain=1.):
        a, b = za if za is not None else (z0, z1); M.quads(np.stack([P3(A[m], a[m]), P3(B[m], a[m]), P3(B[m], b[m]), P3(A[m], b[m])], 1), col[m], np.stack([np.stack([0*L[m], a[m]-W[m, 4], b[m]-W[m, 4] if M is fa else 0*L[m]+plain*0], -1), np.stack([L[m], a[m]-W[m, 4], b[m]-W[m, 4] if M is fa else 0*L[m]], -1), np.stack([L[m], b[m]-W[m, 4], b[m]-W[m, 4] if M is fa else 0*L[m]], -1), np.stack([0*L[m], b[m]-W[m, 4], b[m]-W[m, 4] if M is fa else 0*L[m]], -1)], 1), ident[m] % 251)
    wall(vis & party & (z1 > lower+.3), st, (np.maximum(z0, lower-.5), z1)); wall(vis & ~party & (lod > 0), fa); bays = np.floor((L-.7)/2.55).astype(int); fl = np.floor((z1-W[:, 4]-.7)/3.05).astype(int); mon = W[:, 16] > 0; bays = np.where(mon, np.floor(L/4.2), bays).astype(int); fl = np.where(mon, 1, fl); wk = vis & ~party & (lod == 0); cut = wk & (bays > 0) & (fl > 0); wall(wk & ~cut, st); j = np.nonzero(cut)[0]
    if len(j):                                                         # cut windows
        nb_, nf = bays[j], fl[j]; k = np.repeat(np.arange(len(j)), nb_*nf); q = np.arange(len(k))-np.repeat(np.cumsum(nb_*nf)-nb_*nf, nb_*nf); bi, fi = q % nb_[k], q//nb_[k]; w = j[k]; bw = L[w]/bays[w]; H = z1[w]-W[w, 4]; f0 = np.minimum(H/fl[w]*1.22, 4.4); fh = np.where(fl[w] > 1, (H-f0)/np.maximum(fl[w]-1, 1), H); f0 = np.where(fl[w] > 1, f0, H); va = np.where(fi == 0, -2., f0+(fi-1)*fh); vb = np.where(fi == 0, f0, f0+fi*fh); hw = np.where(fi == 0, np.minimum(.9, bw*.33), .58); sill = np.where(fi == 0, .25, va+np.where(fi == 1, .35, .55)); head = np.where(fi == 0, np.minimum(3.1, vb-.6), np.minimum(sill+np.where(fi >= fl[w]-1, 1.75, 2.15), vb-.35)); mw = mon[w]; hw = np.where(mw, 1.05, hw); sill = np.where(mw, 3.2, sill); head = np.where(mw, H-2.6, head); ua, ub = bi*bw, (bi+1)*bw; uc = (ua+ub)/2; d = (B[w]-A[w])/L[w][:, None]; oo = o[w]; cw = col[w]; idw = ident[w] % 251; idg = rng.integers(0, 255, len(w))
        def quad(M, u0, v0, u1, v1, dep0=0., dep1=0., cc=None, gq=False, side=0, ids=None):
            def p(u, v, de): return np.c_[A[w]+d*np.broadcast_to(u, len(w))[:, None]-oo*np.broadcast_to(de, len(w))[:, None], W[w, 4]+v]
            if side == 0: P4 = [p(u0, v0, dep0), p(u1, v0, dep0), p(u1, v1, dep0), p(u0, v1, dep0)]
            elif side == 1: P4 = [p(u0, v0, dep0), p(u0, v0, dep1), p(u0, v1, dep1), p(u0, v1, dep0)]                              # upright reveal
            else: P4 = [p(u0, v0, dep0), p(u1, v0, dep0), p(u1, v0, dep1), p(u0, v0, dep1)]                                         # sill or head
            z = np.zeros(len(w)); a_, b_ = (u0-uc, u1-uc) if gq else (u0, u1); y0, y1 = (v0-v0, v1-v0) if gq else (v0, v1); ww = (v1-v0) if gq else z+(side > 0); a_, b_, y0, y1, ww = [np.broadcast_to(q, len(w)) for q in (a_, b_, y0, y1, ww)]; M.quads(np.stack(P4, 1), cw if cc is None else cc, np.stack([np.stack([a_, y0, ww], -1), np.stack([b_, y0, ww], -1), np.stack([b_, y1, ww], -1), np.stack([a_, y1, ww], -1)], 1), idw if ids is None else ids)
        rec = .30; quad(st, ua, va, uc-hw, vb); quad(st, uc+hw, va, ub, vb); quad(st, uc-hw, va, uc+hw, sill); quad(st, uc-hw, head, uc+hw, vb); quad(st, uc-hw, sill, 0, head, 0., rec, cw*.95, side=1); quad(st, uc+hw, sill, 0, head, 0., rec, cw*.95, side=1); quad(st, uc-hw, sill, uc+hw, 0, 0., rec, cw*1.05, side=2); quad(st, uc-hw, head, uc+hw, 0, 0., rec, cw*.9, side=2); quad(gl, uc-hw, sill, uc+hw, head, rec, rec, np.where(mw[:, None], .02, lin((200, 200, 200))), True, ids=idg)
        near_ = dist(A[w][:, 0], A[w][:, 1]) < 760; bal = near_ & (fl[w] >= 4) & ((fi == 1) | (fi == fl[w]-1))                     # running balconies on two floors
        w0 = w; keep = {n: v for n, v in dict(ua=ua, ub=ub, va=va, uc=uc, hw=hw, sill=sill).items()}
        def strip(m, u0, u1, v0, v1, dep, cc, M):
            q = w0[m]; dd, on = (B[q]-A[q])/L[q][:, None], o[q]; p = lambda u, v, de: np.c_[A[q]+dd*u[:, None]+on*de, W[q, 4]+v]; M.quads(np.stack([p(u0, v0, dep), p(u1, v0, dep), p(u1, v1, dep), p(u0, v1, dep)], 1), cc)
        irn = lin((38, 38, 40)); m = bal
        if m.any():
            a_, b_, v_ = ua[m], ub[m], va[m]+.12; q = w0[m]; dd, on = (B[q]-A[q])/L[q][:, None], o[q]; p = lambda u, v, de: np.c_[A[q]+dd*u[:, None]+on*de, W[q, 4]+v]
            for de0, de1, v0, v1 in ((.0, .78, 0., 0.), (.0, .78, .16, .16)): ot.quads(np.stack([p(a_, v_+v0, de0), p(b_, v_+v0, de0), p(b_, v_+v1, de1), p(a_, v_+v1, de1)], 1), col[q]*.9)
            strip(m, a_, b_, v_, v_+.16, .78, col[q], ot); [strip(m, a_, b_, v_+z-.025, v_+z+.025, .74, irn, ot) for z in (.26, .72, 1.08)]
            for f_ in np.arange(.06, 1, .125): u = a_+(b_-a_)*f_; strip(m, u-.018, u+.018, v_+.16, v_+1.08, .74, irn, ot)
        m = near_ & (fi > 0) & ~bal                                                                                               # low window rails
        for z in (.12, .5, .92): strip(m, uc[m]-hw[m], uc[m]+hw[m], sill[m]+z-.03, sill[m]+z+.03, .05, irn, ot)
    cn = vis & ~party & (lod < 2) & (dist(A[:, 0], A[:, 1]) < 1700)     # cornices
    for a_, b_, d0, d1 in ((-.42, 0., .34, .34), (-.42, -.42, 0., .34), (0., 0., 0., .34), (-1.0, -.86, .1, .1)): q = lambda p, z, de: np.c_[p[cn]+o[cn]*de, z1[cn]+z]; ot.quads(np.stack([q(A, a_, d0), q(B, a_, d0), q(B, b_, d1), q(A, b_, d1)], 1), np.minimum(col[cn]*1.06, .8))
    j = np.nonzero(cn & mans & (L > 2.2))[0]; nb_ = np.maximum(np.floor((L[j]-.7)/2.55), 1).astype(int); k = np.repeat(np.arange(len(j)), nb_); q = np.arange(len(k))-np.repeat(np.cumsum(nb_)-nb_, nb_); w = j[k]; keep = rng.random(len(w)) < .80; w, u = w[keep], ((q+.5)*(L[w]/nb_[k]))[keep]; d = (B[w]-A[w])/L[w][:, None]; pos = np.c_[A[w]+d*u[:, None]-o[w]*.42, z1[w]+.25]; yaw = np.arctan2(d[:, 1], d[:, 0]); dorm = (pos, yaw)
    j = np.nonzero(party & (lod < 2) & (L > 4) & (z1 > lower-1.) & (W[:, 16] < 1) & (z1-W[:, 4] > 8))[0]; f = rng.uniform(.25, .75, len(j)); pc = A[j]+(B[j]-A[j])*f[:, None]; d = (B[j]-A[j])/L[j][:, None]; tz = z1[j]+np.where(mans[j], np.clip(c.top[ident[j]]-c.eave[ident[j]], 1., 6.), .6); chim = (np.c_[pc, tz-2.4], np.arctan2(d[:, 1], d[:, 0]))
    nm = 'c%d' % part
    for n, M, mt in (('stone', st, 'stone'), ('zinc', zi, 'zinc'), ('slate', sl, 'slate'), ('glass', gl, 'glass'), ('facade', fa, 'facade'), ('other', ot, 'plain')):
        if M.n: S.mesh('%s_%s' % (nm, n), M, mt)
    S.inst('dormer', nm+'_dorm', dorm[0], dorm[1], 1., np.exp(rng.normal(0, .1, (len(dorm[0]), 1)))*np.ones(3)); n = len(chim[0]); t = rng.random(n) < .5
    for v, m in (('stack0', t), ('stack1', ~t)): S.inst(v, nm+'_'+v, chim[0][m], chim[1][m], np.c_[np.ones(m.sum()), np.ones(m.sum()), rng.uniform(.85, 1.25, m.sum())], np.exp(rng.normal(0, .16, (m.sum(), 1)))*np.ones(3))
    print(part, 'done %.0f s' % (time.time()-t0), {k: v for k, v in S.stats.items()}, flush=True)
def box(M, x, y, z, hx, hy, h, yaw, col, topc=None, Q=False):
    c, s = np.cos(yaw), np.sin(yaw); q = np.array([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)])@np.array([[c, s], [-s, c]])+[x, y]; lo, hi = np.c_[q, np.full(4, z)], np.c_[q, np.full(4, z+h)]
    for i in range(4): j = (i+1) % 4; l = 2*(hx if i % 2 == 0 else hy); M.quads([[lo[i], lo[j], hi[j], hi[i]]], col, [[[0, z, 1], [l, z, 1], [l, z+h, 1], [0, z+h, 1]]])
    M.quads([hi], col if topc is None else topc)
def protos(S):
    zinc = lin((112, 118, 126)); d, g, b = Mesh(), Mesh(), Mesh()                                        # dormer window: cheeks, front with frame, curved zinc roof
    box(d, 0, .75, 0, .72, .75, 1.75, 0, zinc*.95); g.quads([[(-.5, -.03, .22), (.5, -.03, .22), (.5, -.03, 1.62), (-.5, -.03, 1.62)]], lin((200, 200, 200)), [[[-.5, 0, 1.4], [.5, 0, 1.4], [.5, 1.4, 1.4], [-.5, 1.4, 1.4]]]); a = np.linspace(0, np.pi, 9); X, Z = -np.cos(a)*.84, 1.72+np.sin(a)*.42
    d.quads([[(X[i], -.16, Z[i]), (X[i+1], -.16, Z[i+1]), (X[i+1], 1.7, Z[i+1]), (X[i], 1.7, Z[i])] for i in range(8)], zinc); b.quads([[(X[i], -.16, Z[i]), (X[i+1], -.16, Z[i+1]), (0, -.16, 1.72), (0, -.16, 1.72)] for i in range(8)], lin((196, 186, 168)))
    for x in (-.6, .6): box(b, x, -.02, .1, .1, .06, 1.62, 0, lin((206, 196, 176)))
    box(b, 0, -.04, .02, .72, .1, .16, 0, lin((206, 196, 176))); S.proto('dormer', [(d, 'plain', False), (g, 'glass', False), (b, 'plain', False)])
    rng = np.random.default_rng(3)
    for v, (l, n) in enumerate(((1.5, 5), (2.6, 9))):                                                    # chimney wall with clay pots
        m, p = Mesh(), Mesh(); cc = lin((196, 178, 150)) if v else lin((176, 128, 100)); box(m, 0, 0, -7., l, .30, 10.2, 0, cc); box(m, 0, 0, 3.2, l+.08, .38, .16, 0, cc*.9)
        for i, x in enumerate(np.linspace(-l+.3, l-.3, n)):
            r, h = rng.uniform(.10, .14), rng.uniform(.45, .95); a = np.linspace(0, 2*np.pi, 9); q = np.c_[np.cos(a), np.sin(a)]; lo, hi = np.c_[q*r*1.1+[x, 0], np.full(9, 3.35)], np.c_[q*r+[x, 0], np.full(9, 3.35+h)]; p.quads(np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1), lin((178, 98, 66))*rng.uniform(.7, 1.15)); p.quads(np.stack([hi[:-1], hi[1:], np.tile([x, 0, 3.35+h-.05], (8, 1)), np.tile([x, 0, 3.35+h-.05], (8, 1))], 1), .02)
        S.proto('stack%d' % v, [(m, 'plain', False), (p, 'plain', False)])
def mats(S):
    S.mat('stone', 'uv', 'stone', .85, .03, .03, '-', 1, 0); S.mat('zinc', 'uv', 'zinc', .5, .22, .22, '-', 1, 0); S.mat('slate', 'uv', 'slate', .5, .06, .06, '-', 1, 0); S.mat('glass', 'uv', 'glass', .1, .08, .08, '-', 1, 0); S.mat('facade', 'uv', 'facade', .8, .03, .03, '-', 1, 0); S.mat('plain', 'vcol', .75, .03)
if __name__ == '__main__':
    p, n = int(sys.argv[1]), int(sys.argv[2]); S = Scene('paris'); mats(S)
    if p == 0: protos(S)
    build(S, p, n); S.save('city%d' % p)
