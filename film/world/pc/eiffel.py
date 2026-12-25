"""The Eiffel Tower in metres, centre at 0,0, ground at z = 0. Outer profile measured from the open lidar survey; platforms at 57.6, 115.7 and 276 m, top 324 m. Every member is made of flat bars and angles."""
from pcio import *
import shapely
from scipy.interpolate import PchipInterpolator as PI
W = PI([0,6,12,20,30,34,38,42,50,57.6,64,70,80,90,100,110,115.7,130,140,150,160,170,180,190,200,230,260,276,300], [62.5,57.9,54.1,49.6,44.6,42.3,40.3,38.5,35.2,32.7,30.4,28.0,24.7,21.6,19.0,16.8,15.6,13.8,12.8,11.9,11.0,10.2,9.5,8.9,8.2,6.6,5.3,4.9,3.0])      # outer half width
LW = PI([0,30,57.6,90,115.7,150,185,200], [25,20.5,17,13,10.6,8.9,9.0,8.2])      # width of one leg
BROWN = [lin((120,99,78)), lin((129,108,86)), lin((139,118,95))]                  # three browns, darkest at the foot
def paint(z): z = np.asarray(z, float)[..., None]; return np.where(z < 57, BROWN[0], np.where(z < 116, BROWN[1], BROWN[2]))
nrm = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def arr(*A): A = [np.atleast_2d(np.asarray(a, float)) for a in A]; n = max(len(a) for a in A); return [np.broadcast_to(a, (n, 3)).copy() for a in A]
class Iron:
    """Collects flat bars: a, b ends of the centre line, n face normal, w width, t thickness, r offset of the rivet rows from the middle (0: one row)"""
    def __init__(s): s.P = []
    def flat(s, a, b, n, w, t=.014, r=0., k=1.):
        a, b, n = arr(a, b, n); m = len(a); s.P.append(np.c_[a, b, n, *[np.broadcast_to(np.asarray(q, float), m) for q in (w, t, r, k)]])
    def angle(s, a, b, n, e, w=.10, t=.013):
        """L section: one leaf in the plane with normal n reaching towards e, one leaf along n"""
        a, b, n, e = arr(a, b, n, e); s.flat(a+e*w/2, b+e*w/2, n, w, t); s.flat(a-n*w/2, b-n*w/2, e, w, t)
    def girder(s, a, b, n, D, T, mod=.95, ang=.11, lace=.075, double=True):
        """Lattice box girder: four corner angles, laced on both broad faces and battened on the narrow ones"""
        a, b, n = arr(a, b, n); L = np.linalg.norm(b-a, axis=1); d = nrm(b-a); n = nrm(n-d*(n*d).sum(1, keepdims=True)); e = np.cross(d, n)
        for i in range(len(a)):
            m = max(int(round(L[i]/mod)), 2); q = np.linspace(0, L[i], m+1)[:, None]; A, d_, n_, e_ = a[i], d[i], n[i], e[i]
            for se in (-1, 1):
                for sn in (-1, 1): c = A+e_*se*D/2+n_*sn*T/2; s.angle(c, c+d_*L[i], n_*sn, -e_*se, ang)
            for sn in (-1, 1):
                o = A+n_*sn*(T/2+.008); lo, hi = o-e_*(D/2-.05)+d_*q, o+e_*(D/2-.05)+d_*q; alt = np.arange(m) % 2 == 0
                s.flat(np.where(alt[:, None], lo[:-1], hi[:-1]), np.where(alt[:, None], hi[1:], lo[1:]), n_, lace, .010)
                if double: s.flat(np.where(alt[:, None], hi[:-1], lo[:-1])+n_*sn*.011, np.where(alt[:, None], lo[1:], hi[1:])+n_*sn*.011, n_, lace, .010)
            for se in (-1, 1): o = A+e_*se*(D/2+.006); s.flat(o-n_*(T/2-.03)+d_*q, o+n_*(T/2-.03)+d_*q, e_, .13, .010, .035)
    def rafter(s, a, b, n, D):
        """Riveted box: four plates with two rivet rows each, cover plates every few metres"""
        a, b, n = arr(a, b, n); d = nrm(b-a); n = nrm(n-d*(n*d).sum(1, keepdims=True)); e = np.cross(d, n)
        for v in (n, e):
            for q in (-1, 1): s.flat(a+v*q*D/2, b+v*q*D/2, v, D, .018, D/2-.06)
        L = np.linalg.norm(b-a, axis=1); m = 4
        for j in range(m):
            c = a+(b-a)*((j+.5)/m)
            for v in (n, e):
                for q in (-1, 1): s.flat(c+v*q*(D/2+.016)-d*.35, c+v*q*(D/2+.016)+d*.35, v, D*.94, .014, D*.33)
    def gusset(s, c, n, d, w, l): c, n, d = arr(c, n, d); s.flat(c-d*l/2, c+d*l/2, n, w, .016, w*.36)
    def mesh(s):
        """Four long faces of every bar, with metres along and across for the rivets"""
        P = np.concatenate(s.P); a, b, n = P[:, :3], P[:, 3:6], P[:, 6:9]; w, t, r, k = P[:, 9:].T; d = nrm(b-a); n = nrm(n-d*(n*d).sum(1, keepdims=True)); e = np.cross(d, n); L = np.linalg.norm(b-a, axis=1); M = Mesh(); C = paint((a[:, 2]+b[:, 2])/2)*k[:, None]; ident = np.random.default_rng(1).integers(0, 255, len(P)); E, Nn = e*w[:, None]/2, n*t[:, None]/2; z = np.zeros_like(L)
        for sn in (1, -1):
            o = Nn*sn; M.quads(np.stack([a-E+o, b-E+o, b+E+o, a+E+o], 1), C, np.stack([np.stack([z, -w/2, r], -1), np.stack([L, -w/2, r], -1), np.stack([L, w/2, r], -1), np.stack([z, w/2, r], -1)], 1), ident)
            o = E*sn; far = np.stack([z, z+9, z], -1); M.quads(np.stack([a-Nn+o, b-Nn+o, b+Nn+o, a+Nn+o], 1), C*.92, np.stack([far]*4, 1), ident)
        return M
def corner(sx, sy, i, j, z): w = float(W(z)); l = min(float(LW(z)), w); return np.array([sx*(w-(l if i else 0)), sy*(w-(l if j else 0)), z])
STAGES = [([3.2,13.0,22.8,32.6,42.2,50.5,57.4], .85, .74, .46), ([57.6,66.0,74.5,83.0,91.5,99.5,107.5,115.5], .68, .56, .36), ([115.7,121,129,138,147,156,165,174,183,191], .52, .46, .28)]
def legs(I):
    q = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for Z, RD, GD, GT in STAGES:
        for sx in (-1, 1):
            for sy in (-1, 1):
                cen = lambda z: np.mean([corner(sx, sy, *c, z) for c in q], 0)
                for k, (z0, z1) in enumerate(zip(Z[:-1], Z[1:])):
                    for m, c in enumerate(q):
                        a, b = corner(sx, sy, *c, z0), corner(sx, sy, *c, z1); I.rafter(a, b, [1., 0, 0], RD)
                        c2 = q[(m+1) % 4]; a2, b2 = corner(sx, sy, *c2, z0), corner(sx, sy, *c2, z1); n = nrm(np.cross(a2-a, b-a)); n = n if n@((a+b2)/2-cen((z0+z1)/2)) > 0 else -n; mid = (a+a2+b+b2)/4
                        I.girder([a, a2], [b2, b], n, GD, GT); I.girder(b, b2, n, GD, GT)                      # the two diagonals and the tie of one panel
                        s0, s1 = (a+b)/2, (a2+b2)/2; I.girder(s0, s1, n, GD*.55, GT*.6, .8, .08, .055, False)     # light tie at half height and four short stays
                        I.girder([(a+a2)/2, (a+a2)/2, (b+b2)/2, (b+b2)/2], [(a+mid)/2, (a2+mid)/2, (b+mid)/2, (b2+mid)/2], n, GD*.42, GT*.5, .7, .07, .05, False)
                        for p in (a, a2, b, b2): I.gusset(p+(mid-p)*.09+n*(GT/2+.03), n, nrm(mid-p), GD*1.25, GD*2.2)
                        [I.gusset(mid+n*(GT/2+.03+.01*q_), n, nrm(v_), GD*1.0, GD*2.9) for q_, v_ in enumerate((b2-a, b-a2, s1-s0))]
                    p = [corner(sx, sy, *c, z1) for c in q]; I.girder([p[0], p[1]], [p[2], p[3]], [0, 0, 1.], GD*.6, GT*.6, .9, .08, .06, False)      # stiffening across the leg
                if Z[0] < 60:                                                                                 # inclined lift rails with sleepers
                    z = np.linspace(Z[0], Z[-1], 46); C = np.array([cen(v) for v in z]); d = nrm(C[-1]-C[0]); side = nrm(np.cross(d, [sx, sy, 0.])); up = np.cross(side, d)
                    for o in (-1.9, 1.9): I.girder(C[0]+side*o, C[-1]+side*o, up, .8, .30, .9, .09, .06)
                    I.flat(C-side*2.1, C+side*2.1, up, .18, .02, .05)
def tapered(I):
    """Above 191 m the four legs are one mast"""
    z = np.linspace(191, 276, 21)
    for z0, z1 in zip(z[:-1], z[1:]):
        w0, w1 = float(W(z0)), float(W(z1)); q = np.array([(-1,-1),(1,-1),(1,1),(-1,1)], float); A = np.c_[q*w0, np.full(4, z0)]; B = np.c_[q*w1, np.full(4, z1)]
        for i in range(4):
            j = (i+1) % 4; n = np.array([q[i, 0]+q[j, 0], q[i, 1]+q[j, 1], 0.])/2; I.rafter(A[i], B[i], [1., 0, 0], .60); m0, m1 = (A[i]+A[j])/2, (B[i]+B[j])/2
            for a0, a1, b0, b1 in ((A[i], m0, B[i], m1), (m0, A[j], m1, B[j])): I.girder([a0, a1], [b1, b0], n, .44, .30, .55, .09, .07)
            I.girder(B[i], B[j], n, .50, .30, .55, .09, .07); I.rafter(m0, m1, n, .30)
def sides(): return [(np.array([np.cos(a), np.sin(a), 0]), np.array([np.sin(a), -np.cos(a), 0])) for a in np.arange(4)*np.pi/2]      # along the side, outward
ZC, RI, RO = 3.4, 37.0, 40.55                                                    # centre height and radii of the decorative arches
def arches(I, M):
    """Decorative arch on each side as in the photographs: two moulded ribs, paired posts, a fan of rays with a small bow in every cell, and riveted spandrel plates with a row of round headed openings"""
    for u, o in sides():
        on = lambda x, z, off=0.: np.asarray(x)[..., None]*u+(W(np.clip(z, 0, 60))+.12+off)[..., None]*o+np.asarray(z)[..., None]*np.array([0, 0, 1.]); pt = lambda r, th, off=0.: on(r*np.cos(th), ZC+r*np.sin(th), off); th = np.linspace(.06, np.pi-.06, 48); fine = np.linspace(.06, np.pi-.06, 189)
        for r, d, dep in ((RI, .34, 1.25), (RO, .30, 1.05), (RI+.42, .10, .3), (RO-.36, .10, .3)):
            for off in (.10, .10-dep): q = pt(r, fine, off); I.flat(q[:-1], q[1:], o, d, .02, d/2-.05 if d > .2 else 0.)
            q = pt(r, fine, .10-dep/2); I.flat(q[:-1], q[1:], nrm(q[:-1]-ZC*np.array([0, 0, 1.])-o*W(20.)), dep, .02, dep/2-.08)       # the soffit, seen from below
        for off in (.10, -1.1):
            for dt in (-.0042, .0042): I.flat(pt(RI, th+dt, off), pt(RO, th+dt, off), o, .11, .016)
        tm = (th[:-1]+th[1:])/2; hc = (th[1]-th[0])/2; base = pt(RI+.55, tm, .06); ring = np.linspace(-1, 1, 9); arc = [pt(RI+1.0+1.62*np.sqrt(max(1-(k*.96)**2, 0)), tm+k*hc*.80, .06) for k in ring]
        for p, q in zip(arc[:-1], arc[1:]): I.flat(p, q, o, .085, .02)
        for k in (0, 2, 4, 6, 8): I.flat(base, arc[k], o, .065, .02)
        for sg in (-1, 1):                                                 # scrolls in the upper corners
            c, e1 = pt(RI+2.75, tm+sg*hc*.60, .06), sg*hc; a = np.linspace(0, 5.2, 9); S_ = [pt(RI+2.75+.30*(1-v/9)*np.sin(v), tm+sg*hc*.60+.30*(1-v/9)*np.cos(v)/RO, .06) for v in a]
            for p, q in zip(S_[:-1], S_[1:]): I.flat(p, q, o, .05, .016)
        x = np.linspace(-29, 29, 117); zo = ZC+np.sqrt(RO**2-x*x)+.12; edge = lambda z: float(W(z)-LW(z)); zz = np.linspace(20, 44.5, 60); xe = np.array([edge(z) for z in zz]); R_ = shapely.Polygon(np.r_[np.c_[x, zo], [(29, 44.9), (-29, 44.9)]]).buffer(0); leg = shapely.Polygon(np.r_[np.c_[xe+.25, zz], np.c_[-xe[::-1]-.25, zz[::-1]]]).buffer(0); R_ = R_.intersection(leg); hol = []
        for i in range(7):
            for sg in (-1, 1): xc = sg*(9.4+2.72*i); zb = ZC+np.sqrt(RO**2-(abs(xc)-1.0)**2)+.55; L = shapely.LineString([(xc, zb+.95), (xc, 42.55)]) if zb+.95 < 42.55 else shapely.Point(xc, max(zb+.6, 42.5)); hol.append(L.buffer(1.0 if zb+.95 < 42.55 else max((43.3-zb)/2, .25)).intersection(R_.buffer(-.38)))
        pl = R_.difference(shapely.union_all(hol)); c = shapely.get_coordinates(shapely.constrained_delaunay_triangles(pl.segmentize(1.5))).reshape(-1, 4, 2)[:, :3]
        for off in (.02, -.03, -1.0, -1.05): v = on(c[..., 0], c[..., 1], off).reshape(-1, 3); M.add(v, np.arange(len(v)), paint(v[:, 2])*.98)
        for g in (pl.geoms if hasattr(pl, 'geoms') else [pl]):
            for q in g.interiors: q = np.array(q.segmentize(.5).coords); P0, P1 = on(q[:, 0], q[:, 1], .07), on(q[:, 0], q[:, 1], -1.05); M.quads(np.stack([P0[:-1], P0[1:], P1[1:], P1[:-1]], 1), paint(P0[:-1, 2])*.95)
def belts(I, M):
    """Deep lattice girders under each platform with broad crossed bars, the smaller belt on the legs, the panelled fascia on its brackets"""
    for zb, zt, zf, gal, cell, wd in ((44.9, 51.2, 57.6, 35.35, 3.05, .30), (105.6, 109.9, 115.7, 20.75, 2.1, .20)):
        for u, o in sides():
            on = lambda x, z, off=0.: np.asarray(x, float)[:, None]*u+(W(np.asarray(z, float))+off)[:, None]*o+np.asarray(z, float)[:, None]*np.array([0, 0, 1.]); h = zt-zb
            for off in (.10, -1.25):
                w0, w1 = float(W(zb)), float(W(zt)); I.flat(on([-w0], [zb], off), on([w0], [zb], off), o, .62, .02, .24); I.flat(on([-w1], [zt], off), on([w1], [zt], off), o, .55, .02, .21); n = int(w0/cell)+1; x = np.arange(-n-3, n+4)*cell
                for sg in (-1, 1):                                          # diagonals at 45 degrees, cut at the edges of the tower
                    for x0 in x:
                        t = np.linspace(0, 1, 25); X_, Z_ = x0+sg*h*t, zb+h*t; k = np.abs(X_) <= W(Z_)
                        if k.sum() > 1: i, j = np.nonzero(k)[0][[0, -1]]; I.flat(on([X_[i]], [Z_[i]], off+.012*sg), on([X_[j]], [Z_[j]], off+.012*sg), o, wd, .018, wd/2-.06)
                v = x[np.abs(x) < w1-.3]; I.flat(on(v, 0*v+zb, off+.03), on(v, 0*v+zt, off+.03), o, wd*.95, .018, wd/2-.07)
            v = np.arange(-n, n+1)*cell; v = v[np.abs(v) < w1-.3]; I.girder(on(v, 0*v+zb+.2, -1.2), on(v, 0*v+zb+.2, .05), [0, 0, 1.], .3, .2, .6, .06, .05, False); I.girder(on(v, 0*v+zt-.2, -1.2), on(v, 0*v+zt-.2, .05), [0, 0, 1.], .3, .2, .6, .06, .05, False)
            r0, r1, z0, z1 = float(W(zt))+.35, gal-.25, zt+.35, zf-.25; prof = np.array([(r0, z0), (r0+.12, z0+.5*(z1-z0)), (r0+.35*(r1-r0), z0+.80*(z1-z0)), (r1, z1)]); c = paint(zf-1.)
            for (ra, za), (rb, zz_) in zip(prof[:-1], prof[1:]): M.quads([[-ra*u+ra*o+[0, 0, za], ra*u+ra*o+[0, 0, za], rb*u+rb*o+[0, 0, zz_], -rb*u+rb*o+[0, 0, zz_]]], c)
            nb_ = 18 if gal > 30 else 12; s = np.linspace(-1, 1, nb_+1)[:, None]*(gal-.6)
            for (ra, za), (rb, zz_) in zip(prof[:-1], prof[1:]): I.flat(s*u*(ra/gal)+(ra+.14)*o+[0, 0, za], s*u*(rb/gal)+(rb+.14)*o+[0, 0, zz_], o, .42, .26, 9.)
            for z, r, w in ((z0, r0+.12, .34), (z0+.48*(z1-z0), r0+.16, .16), (z1-.05, r1+.18, .40), (z1+.30, r1+.30, .22)): I.flat([-r*u+r*o+[0, 0, z]], [r*u+r*o+[0, 0, z]], o, w, .16, 9.)
            m = (s[:-1]+s[1:])/2; dx = (s[1]-s[0])[0]/2-.45                                                                          # raised frames on the panels, left blank
            for zz_ in (z0+.75, z0+.42*(z1-z0)): I.flat((m-dx)*u*(r0/gal)+(r0+.10)*o+[0, 0, zz_], (m+dx)*u*(r0/gal)+(r0+.10)*o+[0, 0, zz_], o, .09, .05, 9.)
    for sx in (-1, 1):                                                         # smaller lattice belt round each leg
        for u, o in sides():
            xs = np.arange(0, 19.1, 1.27); h = 2.45
            for sg in (-1, 1):
                for x in xs[:-2]:
                    p = lambda x, z: sx*(float(W(z)-LW(z))+x*float(LW(z))/19.1)*u+(float(W(z))+.1)*o+np.array([0, 0, z]); a, b = (x, x+2.54) if sg > 0 else (x+2.54, x); I.flat(p(a, 42.2), p(b, 42.2+h), o, .16, .016)
            for z in (42.2, 42.2+h): I.flat(p(0, z), p(19.1, z), o, .30, .018, .10)
def floors(I, M):
    """Decks with an open middle, joists and main trusses seen from below, gallery with posts and roof, railings"""
    for zf, half, hole, tr, roofz, rin in ((57.6, 35.35, 13.5, 1.9, 62.0, 31.2), (115.7, 20.75, 5.2, 1.2, 119.9, 16.6), (276.1, 8.6, 0., .6, 0, 0)):
        dk = paint(zf)*2.5; P = lambda u, o, a, b, z: a*u+b*o+np.array([0, 0, z])
        for u, o in sides():
            f = lambda a, b, z: P(u, o, a, b, z)
            for z, c in ((zf-.38, dk*.95), (zf, lin((128, 118, 106)))): M.quads([[f(-half, half, z), f(half, half, z), f(hole, hole, z), f(-hole, hole, z)]], c)
            for b in np.arange(hole+.4, half-.9, 1.45): I.girder(f(-b, b, zf-.62), f(b, b, zf-.62), [0, 0, 1.], .18, .36, 1.1, .08, .05, False)
            x = np.arange(-half+3, half-2.9, 3.05); lo = np.maximum(np.abs(x), hole); k = lo < half-1.5; I.flat(x[k][:, None]*u+lo[k][:, None]*o+[0, 0, zf-1.05], x[k][:, None]*u+(half-1.2)*o+[0, 0, zf-1.05], u, .62, .03, .24)
            if hole:
                for b in (hole, (hole+half)*.40, (hole+half)*.56): I.girder(f(-half+2.5, b, zf-.95-tr/2), f(half-2.5, b, zf-.95-tr/2), o, tr, .5, 1.5, .15, .11)
                M.quads([[f(-hole, hole, zf-1.0), f(hole, hole, zf-1.0), f(hole, hole, zf+.3), f(-hole, hole, zf+.3)]], dk)
            for e in ([half-.12]+([hole+.1] if hole else [])):
                x = np.arange(-e, e+.01, .14); base = x[:, None]*u+e*o; I.flat(base+[0, 0, zf], base+[0, 0, zf+1.12], o, .024, .02, 9.); I.flat([f(-e, e, zf+1.14), f(-e, e, zf+.12)], [f(e, e, zf+1.14), f(e, e, zf+.12)], o, .07, .05, 9.)
            if roofz:                                                          # gallery roof on slim posts, halls set back behind glass
                n = 18 if half > 30 else 12; s = np.linspace(-1, 1, n+1)[:, None]*(half-.35); I.flat(s*u+(half-.35)*o+[0, 0, zf], s*u+(half-.35)*o+[0, 0, roofz-.4], o, .16, .16, 9.); M.quads([[f(-half, half, roofz-.38), f(half, half, roofz-.38), f(half, half, roofz), f(-half, half, roofz)], [f(-half, half, roofz), f(half, half, roofz), f(rin, rin, roofz+.25), f(-rin, rin, roofz+.25)], [f(-half, half, roofz-.38), f(half, half, roofz-.38), f(rin, rin, roofz-.38), f(-rin, rin, roofz-.38)]], dk)
                g = half*.42; M.quads([[f(-g, rin-1, zf), f(g, rin-1, zf), f(g, rin-1, roofz-.4), f(-g, rin-1, roofz-.4)]], .035); y = np.linspace(-g, g, int(g/1.1))[:, None]; I.flat(y*u+(rin-.95)*o+[0, 0, zf], y*u+(rin-.95)*o+[0, 0, roofz-.4], o, .10, .06, 9.)
def top(I, M):
    c = paint(290.); wa, wb = float(W(268.)), 8.35                       # the shaft flares into the summit platform on brackets
    for u, o in sides():
        prof = [(wa+.1, 268.), (wa+.5, 271.), (wa+1.6, 273.3), (wb, 274.9)]
        for (ra, za), (rb, zz) in zip(prof[:-1], prof[1:]):
            M.quads([[-ra*u+ra*o+[0, 0, za], ra*u+ra*o+[0, 0, za], rb*u+rb*o+[0, 0, zz], -rb*u+rb*o+[0, 0, zz]]], c*.85); v = np.linspace(-1, 1, 7)[:, None]; I.flat(v*ra*u+(ra+.1)*o+[0, 0, za], v*rb*u+(rb+.1)*o+[0, 0, zz], o, .22, .2, 9.)
    for z0, z1, w0, w1 in ((276.1, 279.6, 7.2, 7.2), (279.6, 283.2, 5.6, 5.2), (283.2, 290., 3.4, 3.0), (290., 296., 2.2, 1.7)):
        q = np.array([(-1,-1),(1,-1),(1,1),(-1,1)], float); A, B = np.c_[q*w0, np.full(4, z0)], np.c_[q*w1, np.full(4, z1)]
        for i in range(4): j = (i+1) % 4; I.rafter(A[i], B[i], [1., 0, 0], .22); n = np.r_[(q[i]+q[j])/2, 0]; I.girder([A[i], B[i]], [A[j], B[j]], n, .3, .2, .7, .06, .045, False); I.flat([A[i], A[j]], [B[j], B[i]], n, .12)
        M.quads([[*np.c_[q*w1, np.full(4, z1)]]], c*.9)
    I.rafter([0, 0, 296.], [0, 0, 324.], [1., 0, 0], .42)
def feet(M):
    """Masonry: one sloping block under each rafter on a common stone plinth"""
    st = lin((186, 170, 142))
    for sx in (-1, 1):
        for sy in (-1, 1):
            def block(c, h0, h1, z0, z1, k):
                q = np.array([(-1,-1),(1,-1),(1,1),(-1,1)], float); lo, hi = np.c_[c+q*h0, np.full(4, z0)], np.c_[c+q*h1, np.full(4, z1)]
                for i in range(4): j = (i+1) % 4; M.quads([[lo[i], lo[j], hi[j], hi[i]]], st*k, [[[0, z0, 0], [2*h0, z0, 0], [2*h1, z1, 0], [0, z1, 0]]], 40+i)
                M.quads([[*hi]], st*k*1.05, [[[0, 0, 1], [2*h1, 0, 1], [2*h1, 2*h1, 1], [0, 2*h1, 1]]], 50)
            c = np.mean([corner(sx, sy, i, j, 0.)[:2] for i in (0, 1) for j in (0, 1)], 0); block(c, 15.2, 15.0, -2., 1.1, .95)
            for i in (0, 1):
                for j in (0, 1): p = corner(sx, sy, i, j, 1.5)[:2]; block(p, 2.9, 1.7, 1.0, 3.5, 1.)
def build(S, z0=0.):
    I, D, B = Iron(), Mesh(), Mesh(); legs(I); tapered(I); arches(I, D); belts(I, D); floors(I, D); top(I, D); feet(B); S.mat('iron', 'uv', 'metal', .5, .05, .05, '-', 1, 0); S.mat('deck', 'vcol', .7, .04); S.mat('foot', 'uv', 'stone', .8, .03, .03, '-', 1, 0)
    for n, m, mt in (('iron', I.mesh(), 'iron'), ('deck', D, 'deck'), ('foot', B, 'foot')): V, F, C, Q = m.get(); V = V.astype(float); V[:, 2] += z0; S.mesh('tower_'+n, (V, F, C, Q), mt)
if __name__ == '__main__':
    import time; t = time.time(); S = Scene('paris'); build(S, 18.); S.save('tower'); print(S.stats, '%.1f s' % (time.time()-t))
