"""Giza plateau: Copernicus GLO-30 ground with the monuments and town taken out, Overture outlines and roads, pyramids laid block by block.
Flat coordinates as for the Wall; the plateau lies 4219 m farther along the route. E, N are metres east and north of the middle pyramid."""
import json, tifffile
from wgio import *
from gen import *
from masonry import Pile, plane
from scipy.ndimage import gaussian_filter, minimum_filter, map_coordinates, distance_transform_edt, binary_dilation
import texprep, fetch
YG = 4219.; GP0 = np.array([166., -995.]); _b = np.radians(318.); GF = np.array([np.sin(_b), np.cos(_b)]); GR = np.array([np.cos(_b), -np.sin(_b)]); LON0, LAT0 = 31.1308, 29.9761; MX, MY = 96490., 110850.
def g2l(E, N): d = np.stack([np.asarray(E, float), np.asarray(N, float)], -1)-GP0; return d@GR, d@GF+YG
def l2g(x, y): x = np.asarray(x, float); y = np.asarray(y, float)-YG; return GP0[0]+x*GR[0]+y*GF[0], GP0[1]+x*GR[1]+y*GF[1]
AX = np.array([[GR[0], GF[0], 0], [GR[1], GF[1], 0], [0, 0, 1.]])               # east, north, up as vectors in flat coordinates (rows)
DATA = os.path.join(HERE, 'data_giza.npz')
def pack_data():
    """Keeps only what the scene needs from the Overture extract: rings and road lines in metres."""
    import duckdb; D = __import__('os').environ.get('WG_OVERTURE', 'overture')+'/'; q = lambda f, c: duckdb.sql("select %s, g from '%s%s.parquet'" % (c, D, f)).fetchall(); m = lambda c: (np.array(c)[:, :2]-[LON0, LAT0])*[MX, MY]; P, H, R, K_ = [], [], [], []
    bad = {r[0] for r in duckdb.sql("select id from '%ssrc.parquet' where ds like 'Google%%'" % D).fetchall()}          # outlines that came from Google are left out; infill() closes the gaps
    for i_, h, fl, cl, nm, g in q('building', 'id, height, num_floors, class, nm'):
        if i_ in bad: continue
        g = json.loads(g)
        if nm and any(w in nm for w in ('ول', 'رم', 'yramid', 'otel', 'Inn', 'useum', 'متحف', 'oat')): continue      # the statue, the museum halls, hotels and the pyramids themselves
        for c in ([g['coordinates'][0]] if g['type'] == 'Polygon' else [p[0] for p in g['coordinates']]): P.append(m(c)); H.append(h or (fl or 0)*3.1)
    for cl, sc, st, sf, g in q('segment', 'class, subclass, subtype, surf'):
        g = json.loads(g)
        if cl in ('steps', 'motorway') or g['type'] != 'LineString' or cl == 'steps': continue
        c = m(g['coordinates']); R.append(c); K_.append(0 if cl in ('path', 'footway', 'track', 'bridleway', 'cycleway') else 2 if cl in ('primary', 'secondary', 'trunk', 'tertiary') else 1)
    f = lambda L: (np.concatenate(L).astype(np.float32), np.cumsum([0]+[len(a) for a in L])); a, b = f(P); c, d = f(R); np.savez_compressed(DATA, bp=a, bi=b, bh=np.array(H, np.float32), rp=c, ri=d, rk=np.array(K_)); print('buildings', len(P), 'roads', len(R))
    fetch.log([('../world/wg/data_giza.npz', 'https://overturemaps.org/ (release 2026-12-16, buildings and transportation; outlines from Google Open Buildings removed)', 'ODbL', 'OpenStreetMap contributors, Microsoft ML Buildings, Overture Maps Foundation'), ('../world/wg/data_wall_line.json', 'https://overturemaps.org/ (infrastructure theme)', 'ODbL', 'OpenStreetMap contributors, Overture Maps Foundation')])
PYR = dict(khufu=(332, 340, 230.3, 146.6, 138.6, 60.5), khafre=(-2, -8, 215.3, 140.2, 137.6, 70.5), menkaure=(-243, -398, 104.0, 65.5, 61.0, 72.5))
QUEENS = [(-232, -497, 44.0, 28.4, 0), (-284, -498, 36.8, 23.0, 4), (-335, -498, 36.8, 21.5, 4)]
def ground():
    """Bare ground: monuments and town removed from the radar surface, then smoothed. Returns a sampler in E, N."""
    A = ASSETS+'/terrain/Copernicus_DSM_COG_10_N%s_00_E031_00_DEM.tif'; Z = np.concatenate([tifffile.imread(A % '30')[-700:], tifffile.imread(A % '29')[:700]]).astype(np.float32); W = np.concatenate([tifffile.imread(A.replace('E031', 'E030') % '30')[-700:, -500:], tifffile.imread(A.replace('E031', 'E030') % '29')[:700, -500:]]).astype(np.float32); Z = np.concatenate([W, Z[:, :1400]], 1); r = np.arange(Z.shape[0]); c = np.arange(Z.shape[1]); N = ((30-(r-700)/3600.)-LAT0)*MY; E = ((31+(c-500)/3600.)-LON0)*MX; EE, NN = np.meshgrid(E, N); m = np.zeros(Z.shape, bool)
    for e, n, b, *_ in list(PYR.values())+[(q[0], q[1], q[2]) for q in QUEENS]: m |= (np.abs(EE-e-22) < b*.5+52) & (np.abs(NN-n+18) < b*.5+48)
    F = np.where(m, np.nan, Z); i = distance_transform_edt(m, return_distances=False, return_indices=True); G = Z[tuple(i)]
    for _ in range(900): S = (np.roll(G, 1, 0)+np.roll(G, -1, 0)+np.roll(G, 1, 1)+np.roll(G, -1, 1))/4; G = np.where(m, S, Z)
    town = ss(np.maximum.reduce([(EE-640)/120, (NN-560)/90, (-EE-1050)/150, (-NN-1500)/200]), 0, 1); lo = gaussian_filter(minimum_filter(G, 5), 2.2); G = mix(gaussian_filter(G, .75), lo, town); return lambda e, n: map_coordinates(G, [(30-(np.asarray(n)/MY+LAT0))*3600+700, (np.asarray(e)/MX+LON0-31)*3600+500], order=3, mode='nearest')
def plat(E, N, z):
    """Level floors round the pyramids"""
    for e, n, b, H0, H, z0 in PYR.values(): d = np.maximum(np.abs(E-e), np.abs(N-n))-b/2; k = 1-ss(d, 14, 75); z = mix(z, z0-.012*np.maximum(d, 0), k)
    for e, n, b, H, _ in QUEENS: d = np.maximum(np.abs(E-e), np.abs(N-n))-b/2; k = 1-ss(d, 6, 60); z = mix(z, 71.4+.45*(z-71.4), k*.8); z = mix(z, 71.4, 1-ss(d, 0, 9))
    return z
_r = np.random.default_rng(404); HEAPS = []
for _ in range(900):
    _e, _n, _a = _r.uniform(-820, 420), _r.uniform(-1050, -130), _r.uniform(12, 46)
    if len(HEAPS) < 70 and max(abs(_e+243), abs(_n+398)) > 52+_a*1.5+22 and max(abs(_e+284)-75, abs(_n+498)-20) > _a*1.5+14 and max(abs(_e+2), abs(_n+8)) > 108+_a*1.4+40 and (_n < -470 or _e > -120) and abs(_n+398) > _a*1.3+8 and all(np.hypot(_e-q[0], _n-q[1]) > (_a+q[2])*.72 for q in HEAPS): HEAPS.append((_e, _n, _a, _r.uniform(.6, 1.25), _r.uniform(0, 3.14), _r.uniform(-1, 1), int(_r.integers(1e6))))
def heaps(E, N):
    """Old digging heaps with washed flanks, and the hollows beside them"""
    z = np.zeros(np.shape(E)); m = np.zeros(np.shape(E))
    for e, n, a, f, ph, k, sd in HEAPS:
        q = (np.abs(E-e) < a*2.6) & (np.abs(N-n) < a*2.6)
        if not q.any(): continue
        x, y = E[q]-e, N[q]-n; c, s = np.cos(ph), np.sin(ph); u, v = (x*c+y*s)*f, (-x*s+y*c)/f; r = np.hypot(u, v)/a*(1+1.05*fbm(E[q]/24, N[q]/24, 4, sd % 997))+.10*fbm(E[q]/6, N[q]/6, 3, 883); th = np.arctan2(v, u)+.9*fbm(E[q]/13, N[q]/13, 3, 885); w = np.clip((r-.22)/.8, 0, 1); g = fbm(np.cos(th)*3.4+sd % 91, np.sin(th)*3.4+r*.35, 4, 881); rid = 1-np.abs(g)*3.2; H = a*(.155 if k > -.35 else -.085); p = (1-ss(r, .20, 1.05)); z[q] += H*p*(1+.17*rid*w*(1-w)*4*(k > -.35)); m[q] = np.maximum(m[q], p*(1-p)*4)
    return z, m
def quad_faces(n, k=4): q = np.arange(n)[:, None]*4; return np.concatenate([q+[0, 1, 2], q+[0, 2, 3]])
def blockmesh(seed, wear=1., seg=(5, 4, 4)):
    """Weathered limestone block, unit cube: rounded, dented, chipped corners"""
    from masonry import brickmesh; r = np.random.default_rng(seed); V, F = brickmesh(seed, .2, seg); V = np.clip(V, -.5, .5); q = 2*V; ex = 15-8*wear; L4 = (np.abs(q)**ex).sum(1)**(1/ex); V = V/np.maximum(L4, 1)[:, None]**.9; n = nrm3(V); f = np.stack([fbm(V[:, 0]*2.3+seed*5.7+i*9, V[:, 1]*2.3+V[:, 2]*3.1+seed, 4, seed+i) for i in range(3)], -1); V += f*.10*wear+n*(fbm(V[:, 0]*5+seed, V[:, 1]*4+V[:, 2]*6, 3, seed+9)*.06*wear)[:, None]
    for _ in range(r.integers(2, 5)):                                       # break off corners along planes
        d = nrm3(r.choice([-1, 1], 3)*r.uniform(.35, 1, 3)); s = V@d; t = s.max()-r.uniform(.05, .38)*wear; k = s > t; V[k] -= np.outer(s[k]-t, d)*.92
    return V, F
def nrm3(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rockmesh(seed, sub=2):
    """Boulder: a ball cut by random planes, then roughened"""
    from scipy.spatial import ConvexHull; r = np.random.default_rng(seed); p = (1+5**.5)/2; V = nrm3(np.array([(-1,p,0),(1,p,0),(-1,-p,0),(1,-p,0),(0,-1,p),(0,1,p),(0,-1,-p),(0,1,-p),(p,0,-1),(p,0,1),(-p,0,-1),(-p,0,1)], float)); F = ConvexHull(V).simplices
    for _ in range(sub):
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; T = np.concatenate([np.stack(t, 1) for t in ((A, nrm3(A+B), nrm3(A+C)), (B, nrm3(B+C), nrm3(A+B)), (C, nrm3(A+C), nrm3(B+C)), (nrm3(A+B), nrm3(B+C), nrm3(A+C)))]); V, i = np.unique(np.round(T.reshape(-1, 3), 6), axis=0, return_inverse=True); F = np.ravel(i).reshape(-1, 3)
    n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); fl = (n*V[F[:, 0]]).sum(1) < 0; F[fl] = F[fl][:, ::-1]; U = V.copy()
    for _ in range(11): d = nrm3(r.normal(size=3)); t = r.uniform(.48, .82); s = U@d; k = s > t; U[k] -= np.outer(s[k]-t, d)*.95
    U += V*(.09*fbm(V[:, 0]*3+seed, V[:, 1]*3+V[:, 2]*4, 4, seed))[:, None]; return U*[.62, .5, .40], F
LS = np.array([.56, .42, .27]); LSD = np.array([.40, .28, .165]); LSL = np.array([.66, .53, .37]); GRN = np.array([.262, .186, .138])
def pyramid(P, rng, e, n, base, H0, H, z0, seed, name, cores):
    """Every visible block: courses with their real change of height, uneven setting, gaps, casing where it is still there."""
    zc = [0.]; k = 0; hb, ht = dict(khufu=(1.42, .56), khafre=(1.10, .62), menkaure=(1.05, .72)).get(name, (.85, .6))
    while zc[-1] < H-.3: f = zc[-1]/H; h = mix(hb, ht, f**.6)*(1+.16*np.sin(k*.37)*np.exp(-f*2))*rng.uniform(.9, 1.1); zc.append(min(zc[-1]+h, H)); k += 1
    zc = np.array(zc); nc = len(zc)-1; tot = 0
    def hw(z): return base/2*(1-z/H0)
    if name == 'step':
        tier = H/4; st = base/2*.205
        def hw(z): i = np.floor(np.clip(z, 0, H-.01)/tier); return base/2-i*st-(z-i*tier)*.30
    sides = [np.array(s, float) for s in ((0, -1), (1, 0), (0, 1), (-1, 0))]            # south, east, north, west
    for k in range(nc):
        h = zc[k+1]-zc[k]; zm = (zc[k]+zc[k+1])/2; w = float(hw(zc[k])); w2 = float(hw(zc[k+1])) if name != 'step' else w-.3; f = zm/H; L = []; LC = []; cb = np.exp(rng.normal(0, .07)); cr = max(rng.normal(0, .16), -.12)
        for si, o in enumerate(sides):
            a = np.array([-o[1], o[0]]); m = int(2*w/(h*1.05+.35))+6; ln = np.clip(rng.lognormal(np.log(h*1.18+.12), .24, m), .55, 2.6); t = np.cumsum(ln); t = t-t[0]-rng.random()*ln[0]; c = t+ln/2-w; q = (c-ln/2 > -w-.25) & (c+ln/2 < w+.25); c, ln = c[q], ln[q]
            if not len(c): continue
            v = fbm(c/13+si*31, zm/9+0*c, 4, seed); v2 = fbm(c/3.6+si*17, zm/2.7+0*c, 4, seed+5); d = np.minimum(w-np.abs(c), 9)/9; loose_ = dict(khafre=.62, khufu=.34, menkaure=.55).get(name, .6); edge = np.clip(1-(w-np.abs(c))/3.0, 0, 1); ero = np.clip(ss(fbm(c/8.5+si*31, zm/5.5+0*c, 5, seed+20)+.45*v+.30*v2, .0, .26)*dict(khafre=1., khufu=.62, menkaure=.85).get(name, .85)*(1-.75*(zm < 7)), 0, 1); hol = np.abs(fbm(c/2.6+si*9, zm/1.7+0*c, 3, seed+21))
            rec = cr+loose_*(.75*np.maximum(v+.10, 0)+1.25*np.maximum(v2+.02, 0))+.55*edge*rng.random(len(c))+rng.exponential(.10, len(c))+ero*(.35+2.4*hol+rng.exponential(.28, len(c))); gone = rng.random(len(c)) < 0.045+.42*loose_*ss(v+.7*v2, .12, .50)+.25*edge*ss(v2, -.1, .3)+.30*ero; dep = rng.uniform(1.0, 1.9, len(c))*(1 if h > .7 else .85); top = rng.normal(0, .018, len(c)); shr = np.where(rng.random(len(c)) < .22+.5*ero, rng.uniform(.62, .95, len(c)), 1.)
            cased = np.zeros(len(c), bool)
            if name == 'khafre': cased = zm > 100+7*fbm(c/16+si*7, 1., 4, seed+9)*1.6+3.5*fbm(c/3.1+si*7, zm/6+0*c, 3, seed+11)
            if name == 'menkaure': cased = zm < (5.5, 2.5, 13, 12)[si]*(1+1.6*fbm(c/14+si*5, 2., 3, seed+9))-3*np.abs(fbm(c/2.4, zm/2+0*c, 3, seed+12))
            keep = ~gone & ~(cased & (name == 'khafre')); y_ = np.maximum(dep/2+rec, 0); ps = lambda i, off, z: np.c_[e+a[0]*c[i]+o[0]*(w-off), n+a[1]*c[i]+o[1]*(w-off), np.full(i.sum(), z)]; rot = rng.normal(0, .045, (len(c), 3))*(1+1.5*loose_*(rec > .3)+2.2*ero)[:, None]; A0 = np.r_[a, 0]; O0 = np.r_[o, 0]
            ax = np.stack([A0+np.outer(rot[:, 0], O0)+np.outer(rot[:, 1], [0, 0, 1]), -O0+np.outer(rot[:, 0], A0)+np.outer(rot[:, 2], [0, 0, 1]), np.array([0, 0, 1.])-np.outer(rot[:, 1], A0)+np.outer(rot[:, 2], O0)], -1); g = ss(.8*v+.5*v2-.25*ero+.09*rng.standard_normal(len(c)), -.25, .3)[:, None]; T = mix(LSD, LS, g); T = mix(T, LSL, (rng.random(len(c)) < .09)[:, None]*.45); band = 1+.10*np.sin(k*1.9)+.08*np.sin(k*.61+1); T = T*np.exp(rng.normal(0, .07, (len(c), 1)))*np.exp(rng.normal(0, .018, (len(c), 3)))*band*cb
            if keep.any(): L.append((ps(keep, y_[keep], z0+zc[k]+h*shr[keep]/2+top[keep]), ax[keep], np.c_[ln*(rng.uniform(.88, 1.02, len(c))-ero*rng.uniform(0, .38, len(c))), dep, h*shr*rng.uniform(.95, 1.04, len(c))][keep], T[keep]))
            if name != 'step' or True:                                       # broken pieces and dust lying on the ledges
                nr = rng.poisson((.25+2.3*ero)*ln*(~cased)); ri_ = np.repeat(np.arange(len(c)), nr); nr = len(ri_)
                if nr: sz = np.clip(rng.lognormal(np.log(.17), .5, nr), .06, .62); u_ = c[ri_]+rng.uniform(-.5, .5, nr)*ln[ri_]; of = rec[ri_]*rng.uniform(.1, 1., nr)+rng.uniform(-.05, .6, nr); q_ = rng.uniform(0, 6.28, nr); p = np.c_[e+a[0]*u_+o[0]*(w-of), n+a[1]*u_+o[1]*(w-of), np.full(nr, z0+zc[k])+np.where(of > rec[ri_], h*shr[ri_], 0)+sz*.3]; x, y = g2l(p[:, 0], p[:, 1]); P.add('rock', np.c_[x, y, p[:, 2]], np.stack([np.c_[np.cos(q_), np.sin(q_), rng.normal(0, .4, nr)], np.c_[-np.sin(q_), np.cos(q_), rng.normal(0, .4, nr)], np.c_[rng.normal(0, .4, (nr, 2)), np.ones(nr)]], -1), (sz*2)[:, None]*rng.uniform(.7, 1.3, (nr, 3)), mix(LSD, LSL, rng.random((nr, 1))*.7)*np.exp(rng.normal(0, .1, (nr, 1)))); tot += nr
            j = gone & ~cased                                                # deeper block seen in the gap
            if j.any(): L.append((ps(j, (dep+1.0)[j], z0+zm), ax[j], np.c_[ln*1.02, dep, np.full(len(c), h)][j], T[j]*.82))
            if cased.any() and name == 'khafre':                             # smooth casing: sloping slabs flush with each other
                sl = np.arctan2(H0, base/2); on = O0*np.sin(sl)+np.array([0, 0, np.cos(sl)]); ou = -O0*np.cos(sl)+np.array([0, 0, np.sin(sl)]); lm = 1.55; mm = int(2*w/lm)+3; cc = (np.arange(mm)-mm/2+.5*(k % 2)+rng.uniform(-.1, .1, mm))*lm; ww = float(hw(zm)); lo, hi = np.maximum(cc-lm/2, -ww), np.minimum(cc+lm/2, ww); q = hi-lo > .12; cc = ((lo+hi)/2)[q]; lw = (hi-lo)[q]; zz = zm > 100+7*fbm(cc/16+si*7, 1., 4, seed+9)*1.6+3.5*fbm(cc/3.1+si*7, zm/6+0*cc, 3, seed+11); cc, lw = cc[zz], lw[zz]; nn_ = len(cc)
                if nn_: off = 1.05+rng.normal(0, .007, nn_)-.10*np.maximum(fbm(cc/2.2, zm/2+0*cc, 3, 77), 0); dirt = ss(fbm(cc/7+si*3, zm/11+0*cc, 4, 79)+.10*rng.standard_normal(nn_), -.15, .3)[:, None]; p = np.array([e, n, z0+zm])+np.outer(cc, A0)+np.outer(np.full(nn_, ww), O0)+np.outer(off-.45, on); LC.append((p, np.tile(np.stack([A0, -on, ou], -1), (nn_, 1, 1)), np.c_[lw-.003, np.full(nn_, .9), np.full(nn_, h/np.sin(sl)-.002)], mix(np.array([.55, .45, .33]), np.array([.38, .285, .195]), dirt)*np.exp(rng.normal(0, .035, (nn_, 1)))))
            if cased.any() and name == 'menkaure': i = cased; L.append((ps(i, np.full(i.sum(), .15)+rng.normal(0, .05, i.sum()), z0+zm), ax[i], np.c_[ln*.99, np.full(len(c), .9), np.full(len(c), h*.99)][i], GRN*np.exp(rng.normal(0, .14, (i.sum(), 1)))))
        for kd, Q_ in (('lime', L), ('cas', LC)):
            for p, A, s, T in Q_: x, y = g2l(p[:, 0], p[:, 1]); P.add(kd, np.c_[x, y, p[:, 2]], np.einsum('ij,njk->nik', AX.T, A), s, T); tot += len(p)
        wi = max(w-1.25 if name != 'khafre' or zm < 112 else w-1.0, .2); cores.append((e, n, wi, z0+zc[k]-.05, z0+zc[k+1]-.04))
    return tot, zc
def rings(cores):
    """solid stepped heart behind the blocks"""
    V = []; c4 = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])
    for e, n, w, a, b in cores:
        p = np.array([e, n])+c4*w; x, y = g2l(p[:, 0], p[:, 1])
        for i in range(4): j = (i+1) % 4; V.append([(x[i], y[i], a), (x[j], y[j], a), (x[j], y[j], b), (x[i], y[i], b)])
        V.append([(x[i], y[i], b) for i in range(4)])
    return np.array(V).reshape(-1, 3)
def raster_lines(X0, Y0, d, shape, lines, width):
    """distance to line sets on a grid, limited to width*4"""
    import cv2; m = np.zeros(shape, np.uint8)
    for c in lines: q = np.round(np.c_[(c[:, 0]-X0)/d, (c[:, 1]-Y0)/d]*16).astype(np.int32); cv2.polylines(m, [q[:, None]], False, 255, 1, cv2.LINE_8, 4)
    return distance_transform_edt(m == 0)*d
def build(S):
    if not os.path.exists(DATA): pack_data()
    D = np.load(DATA); rng = np.random.default_rng(21); Zg = ground(); bp, bi, bh = D['bp'], D['bi'], D['bh']; rp, ri, rk = D['rp'], D['ri'], D['rk']; roads = [rp[ri[i]:ri[i+1]] for i in range(len(rk))]
    lin = lambda k: [np.stack(g2l(*dens(c, 6.).T), -1) for c, q in zip(roads, rk) if q == k and near_plateau(c)]
    paths, asph = lin(0), [c for k in (1, 2) for c in lin(k)]; ex = []                       # and the wandering tracks of camels, horses and cars
    for i in range(60): a = rng.uniform([-700, -1050], [350, -200]); h = rng.uniform(0, 6.28); w = np.cumsum(np.cumsum(rng.normal(0, .035, 60))*.5+rng.normal(0, .05, 60))+h; c = a+np.cumsum(np.c_[np.cos(w), np.sin(w)]*14, 0); ex.append(np.stack(g2l(c[:, 0], c[:, 1]), -1))
    def height(x, y, fine):
        E, N = l2g(x, y); z = Zg(E, N).astype(np.float64); wx = fbm(x/260, y/260, 3, 601)*70; open_ = 1-ss(np.maximum.reduce([(E-560)/150, (N-560)/120, (-E-1300)/300]), 0, 1); z += open_*(5.5*fbm((x+wx)/210, y/150, 5, 602)+1.9*fbm(x/47, (y+wx)/39, 5, 604)+1.5*np.maximum(fbm(x/15, (y+wx*.3)/12, 5, 605), 0)*ss(fbm(x/110, y/110, 4, 613), -.05, .25)); st = 2.3; q = z/st+1.1*fbm(x/60, y/60, 5, 606); fr = q-np.floor(q); sl = 1.; ter = (np.floor(q)+ss(fr, .32, .62))*st-1.1*fbm(x/60, y/60, 5, 606)*st; rockz = ss(fbm(x/230, y/230, 4, 607)+.25*ss(-(N+620)/200, 0, 1), .05, .25)*open_; brk = ss(fbm(x/48, y/48, 4, 615), -.12, .22); z = mix(z, ter, rockz*.42*brk)                      # limestone ledges
        dune = ss(fbm(x/420+5, y/420, 3, 608), .0, .3)*open_; z += dune*2.6*(1-np.abs(fbm((x*.8+y*.6+wx*.6)/62, (y*.8-x*.6)/150, 3, 609))*1.8)
        hz_, hm_ = heaps(E, N); z += hz_; z += open_*.55*np.abs(fbm(x/19, y/16, 5, 616))*ss(fbm(x/150, y/150, 4, 617), -.05, .2)*3
        if fine: z += (.16*fbm(x/3.1, y/3.1, 5, 611)+.05*fbm(x/.9, y/.9, 3, 612))*open_
        z = plat(E, N, z); return z.astype(np.float32), rockz.astype(np.float32), dune.astype(np.float32), open_, E, N
    for n_, s in (('sand', 'gravelly_sand'), ('ripple', 'aerial_beach_01'), ('ledge', 'marble_cliff_05'), ('pan', 'dirt_aerial_03'), ('dry', 'rock_boulder_dry')): texprep.add(S, n_, s)
    S.mat('desert', 'terrain', 1, 'sand_c', 'sand_h', 3.1, .16, *texprep.to('gravelly_sand', (.425, .292, .165)), 'ripple_c', 'ripple_h', 17, .28, *texprep.to('aerial_beach_01', (.470, .322, .178)), 'ledge_c', 'ledge_h', 12, 1.0, *texprep.to('marble_cliff_05', (.43, .335, .225)), 'pan_c', 'pan_h', 21, .30, *texprep.to('dirt_aerial_03', (.490, .355, .210)), 1.0); S.mat('leaf', 'leaf', .55, .5, .04); S.mat('bark', 'vcol', .9, .01); S.mat('lime', 'brick', 'dry_c', 'dry_h', 2.6, .05, .75, .92, .015); S.mat('road', 'vcol', .8, .03); S.mat('town', 'city'); S.mat('hearts', 'vcol', .95, 0.)
    def paint(x, y, H, rz, dune, op, E, N, step):
        st_ = step
        sh = H.shape; X, Y = np.meshgrid(x, y); gy, gx = np.gradient(H, step); sl = np.hypot(gx, gy); n1 = fbm(X/85, Y/85, 5, 620); n2 = fbm(X/13, Y/13, 4, 621); dp = raster_lines(x[0], y[0], step, sh, paths, 3); de = raster_lines(x[0], y[0], step, sh, ex, 1.5); da = raster_lines(x[0], y[0], step, sh, asph, 4); wob = 1+.6*n2; tr = np.maximum.reduce([.9*(1-ss(dp, .8*wob, 3.6*wob)), .8*np.maximum((1-ss(np.abs(de-.95), .18, .55))*(st_ <= 1.5), .55*(1-ss(de, .6, 2.6*wob))), .85*(1-ss(da, 5, 11*wob))])
        for off in (5.5, 9.): tr = np.maximum(tr, .35*(1-ss(np.abs(dp-off*(1+.35*n1)), .25, .9))*(fbm(X/30, Y/30, 3, 622+int(off)) > .05))
        dk = np.full(sh, 1e3)
        for e, n, b, *_ in list(PYR.values())+[(q[0], q[1], q[2]) for q in QUEENS]: dk = np.minimum(dk, np.maximum(np.abs(E-e), np.abs(N-n))-b/2)
        chip = 1-ss(dk, 5, 34+30*n1+26*(np.maximum(np.abs(E+2), np.abs(N+8)) < 180)); ledge = np.clip(ss(sl+.18*n2, .20, .42)*(.35+.9*rz)+.35*rz*ss(n2+.4*n1, .05, .3), 0, 1); rip = np.clip(ss(dune+.7*n1, .15, .6), 0, 1)*(1-ledge); pan = np.clip(np.maximum(tr*.8, ss(n1+.3*n2, .05, .3)*.8), 0, 1)*(1-ledge*.8); sand = np.clip(1-rip-pan*.8, .08, 1)*(1-ledge); W = np.stack([sand, rip*(1-tr), ledge, pan], -1); W /= W.sum(-1, keepdims=True); n0 = fbm(X/330, Y/330, 4, 630); gv = ss(fbm(X/140, Y/140, 5, 631)+.35*n2, .06, .30)*(1-tr); t = np.ones(sh+(3,), np.float32)*(1+.30*n1+.22*n0+.16*n2)[..., None]; t *= mix(np.ones(3), np.array([.76, .74, .73]), (gv*.75)[..., None]); t[..., 2] *= 1-.18*n1; t *= 1+(.26*tr*(.55+.9*np.clip(.5+n2+.6*n1, 0, 1)))[..., None]; hz_, hm_ = heaps(E, N); t *= (1-.10*hm_*(1+2*n2))[..., None]; t = mix(t, np.array([1.62, 1.72, 1.86])*(1+.25*n2)[..., None], (.80*chip*np.clip(.75+1.6*n2+.8*n1, 0, 1))[..., None]); gd = 1-op; t = mix(t, np.array([.40, .39, .37])*(1+.5*n2)[..., None], (gd*.85)[..., None]); from wall_land import b2; return np.clip(W*255, 0, 255).astype(np.uint8), np.dstack([b2(t), np.full(sh, 255, np.uint8)])
    G = []
    for name, x0, x1, y0, y1, st in (('g_far', -9000, 9000, 3560, 13200, 30.), ('g_mid', -1500, 1500, YG-900, YG+2900, 4.), ('g_near', -420, 560, YG+90, YG+1010, 1.)):
        x = np.arange(x0, x1+.1, st); y = np.arange(y0, y1+.1, st); X, Y = np.meshgrid(x, y); z, rz, du, op, E, N = height(X, Y, st < 2); W, T = paint(x, y, z, rz, du, op, E, N, st); G.append([name, x, y, z, W, T, st]); print(name, z.shape, z.min(), z.max(), flush=True)
    for a, b in ((0, 1), (1, 2)):                                        # sink the coarse ground under the finer one, and meet it at the rim
        x, y, z = G[b][1:4]; Fz = Field(G[a][1][0], G[a][2][0], G[a][6], G[a][3].copy()); X, Y = np.meshgrid(x, y); e = np.minimum(np.minimum(X-x[0], x[-1]-X), np.minimum(Y-y[0], y[-1]-Y)); G[b][3] = Fz(X, Y)+.05+(z-Fz(X, Y))*ss(e, 0, 3*G[a][6]); m = np.ix_((G[a][2] > y[0]+2*G[a][6]) & (G[a][2] < y[-1]-2*G[a][6]), (G[a][1] > x[0]+2*G[a][6]) & (G[a][1] < x[-1]-2*G[a][6])); G[a][3][m] -= 9 if a else 14
    for name, x, y, z, W, T, st in G: S.terrain(name, x[0], y[0], st, z, 'desert', W, T, x[0], y[0], st)
    F_ = [Field(g[1][0], g[2][0], g[6], g[3]) for g in G]
    def gz(x, y): x = np.asarray(x, float); y = np.asarray(y, float); return np.where(F_[2].inside(x, y, 3), F_[2](x, y), np.where(F_[1].inside(x, y, 10), F_[1](x, y), F_[0](x, y)))
    # ---- pyramids
    for i in range(14): V, F = blockmesh(i, .16+.047*i, (7, 5, 5)); S.proto('lime%d' % i, [(V, F, srgb8(np.full((len(V), 3), .92)), 'lime', False)])
    for i in range(10): V, F = rockmesh(i); S.proto('rock%d' % i, [(V, F, srgb8(np.full((len(V), 3), .92)), 'lime', False)])
    q_ = np.array([(a, b, c) for c in (-.5, .5) for b in (-.5, .5) for a in (-.5, .5)]); from scipy.spatial import ConvexHull; f_ = ConvexHull(q_).simplices; fn = np.cross(q_[f_[:, 1]]-q_[f_[:, 0]], q_[f_[:, 2]]-q_[f_[:, 0]]); fl_ = (fn*q_[f_[:, 0]]).sum(1) < 0; f_[fl_] = f_[fl_][:, ::-1]; S.proto('cas0', [(q_, f_, srgb8(np.full((8, 3), .92)), 'lime', False)])
    P = Pile(); cores = []; tops = {}
    for k, (e, n, b, H0, H, z0) in PYR.items(): t, tops[k] = pyramid(P, rng, e, n, b, H0, H, z0, 700+len(k), k, cores); print(k, 'blocks', t, 'courses', len(tops[k])-1, flush=True)
    for i, (e, n, b, H, st) in enumerate(QUEENS): t, _ = pyramid(P, rng, e, n, b, H*1.04 if not st else H, H, 71.3, 740+i, 'step' if st else 'queen', cores); print('small', t)
    # ---- tombs, temples and enclosure walls from the mapped outlines: rough stone courses, sand and rubble inside
    tomb = []; town = []
    for i in range(len(bh)):
        c = bp[bi[i]:bi[i+1]]; c = c[:-1] if np.allclose(c[0], c[-1]) else c
        if len(c) < 3: continue
        m = c.mean(0); ar = abs(.5*(np.dot(c[:, 0], np.roll(c[:, 1], 1))-np.dot(c[:, 1], np.roll(c[:, 0], 1))))
        if -470 < m[0] < 780 and -470 < m[1] < 720 and not (m[0] > 560 and m[1] < 30):
            if 14 < ar < 5200 and not (-160 < m[0] < 60 and -500 < m[1] < -330): tomb.append((c, ar))
        elif m[0] > 860 or m[1] > 760 or (m[0] < -1250) or (m[0] > 620 and m[1] < 20): 
            if ar > 25: town.append((c, ar, bh[i], m))
    nm_ = len(town); more_, free_ = infill(town, roads, rk, np.random.default_rng(31)); town += more_; print('tombs', len(tomb), 'town', nm_, 'and made up', len(town)-nm_); nb_ = 0; tv = []; tc = []; tstone = []
    for c, ar in tomb:
        if .5*(np.dot(c[:, 0], np.roll(c[:, 1], 1))-np.dot(c[:, 1], np.roll(c[:, 0], 1))) > 0: c = c[::-1]                                  # clockwise or not: outward side
        h = min(5.0, 1.1+.11*ar**.5)*rng.uniform(.55, 1.15); x, y = g2l(c[:, 0], c[:, 1]); g0 = float(np.median(gz(x, y))); sd = rng.integers(1e6)
        for j in range(len(c)):
            a = np.array([x[j], y[j], 0]); b = np.array([x[(j+1) % len(c)], y[(j+1) % len(c)], 0]); L = np.linalg.norm(b-a)
            if L < 1: continue
            d = (b-a)/L; ch = .62; nz = max(1, int(h/ch)); nu = max(1, int(L/1.05)); I, K_ = np.meshgrid(np.arange(nu), np.arange(nz)); I, K_ = I.ravel(), K_.ravel(); u = (I+.5+rng.uniform(-.12, .12, len(I))+.5*(K_ % 2)-.25)*L/nu; t = h*(1-.75*np.maximum(fbm(u/4+j*9, sd*.01, 3, 760), 0)*1.8); m = (K_+.6)*ch < t; u, K_ = u[m], K_[m]; n_ = len(u)
            if n_: nn_ = np.cross(d, [0, 0, 1.]); p = a+np.outer(u, d)-np.outer(.45+.10*K_+rng.exponential(.06, n_), nn_)*0-np.outer(.4+.08*K_+rng.exponential(.08, n_), nn_)*sgn_in(c); p[:, 2] = g0+(K_+.35)*ch; ro = rng.normal(0, .05, n_); A = np.stack([d+np.outer(ro, nn_), -nn_+np.outer(ro, d), np.tile([0, 0, 1.], (n_, 1))], -1); P.add('lime', p, A, np.c_[L/nu*rng.uniform(.8, 1.02, n_), rng.uniform(.7, 1.1, n_), ch*rng.uniform(.85, 1.05, n_)], mix(LSD, LSL, rng.random((n_, 1)))*np.exp(rng.normal(0, .12, (n_, 1)))); nb_ += n_
        m = np.array([x.mean(), y.mean()]); q = m+(np.c_[x, y]-m)*.93; k = len(tv); tp = np.c_[q, np.full(len(q), g0+h*.50)]; ce = np.r_[m, g0+h*.58]; nq = int(min(160, 6+ar*.12)); fq = rng.dirichlet(np.ones(len(c)), nq)@c; tstone.append(np.c_[fq, np.full(nq, h*.55)])
        for j in range(len(q)): tv.append([ce, tp[j], tp[(j+1) % len(q)]]); tc.append(np.array([.47, .35, .22])*rng.uniform(.85, 1.1))
    print('tomb blocks', nb_)
    # ---- rubble round the bases, on the ledges, and stones over the open ground
    def stones(E, N, s, zoff=0., tint=1.): x, y = g2l(E, N); n = len(x); q = rng.uniform(0, 6.28, n); A = np.stack([np.c_[np.cos(q), np.sin(q), rng.normal(0, .3, n)], np.c_[-np.sin(q), np.cos(q), rng.normal(0, .3, n)], np.c_[rng.normal(0, .3, (n, 2)), np.ones(n)]], -1); P.add('rock', np.c_[x, y, gz(x, y)+zoff+s*.12], A, (s*2)[:, None]*rng.uniform(.75, 1.25, (n, 3)), mix(LSD, LSL, rng.random((n, 1)))*np.exp(rng.normal(0, .12, (n, 1)))*tint)
    for (e, n, b, *_), cnt in zip(list(PYR.values())+[(q[0], q[1], q[2]) for q in QUEENS], (9000, 16000, 12000, 5000, 6000, 6000)):
        sd = rng.integers(0, 4, cnt); u = rng.uniform(-b/2-5, b/2+5, cnt); d = rng.gamma(1.25, 3.4, cnt)-.8; k = fbm(u/9+sd*13, d/7, 3, 770)+.12*rng.standard_normal(cnt) > -.12; sd, u, d = sd[k], u[k], d[k]; o = np.array([(0, -1), (1, 0), (0, 1), (-1, 0)])[sd]; a = np.c_[-o[:, 1], o[:, 0]]; p = np.array([e, n])+a*u[:, None]+o*(b/2+d)[:, None]; stones(p[:, 0], p[:, 1], np.clip(rng.lognormal(np.log(.24), .62, len(u)), .06, 1.3), .5*np.exp(-np.maximum(d, 0)/2.2)*rng.random(len(u)))
    n = 330000; E = rng.uniform(-760, 420, n); N = rng.uniform(-960, 60, n); x, y = g2l(E, N); k = fbm(x/70, y/70, 4, 780)+.6*fbm(x/11, y/11, 4, 784)+.18*rng.standard_normal(n) > .20; E, N, x, y = E[k], N[k], x[k], y[k]; stones(E, N, np.clip(rng.lognormal(np.log(.115), .72, len(E)), .04, 1.5), 0, .95)
    ts = np.concatenate(tstone); stones(ts[:, 0], ts[:, 1], np.clip(rng.lognormal(np.log(.2), .5, len(ts)), .08, .8), ts[:, 2]); walls(P, rng, gz)
    n = P.flush(S, dict(lime=14, rock=10, cas=1), 'giza', rng); print('stones and blocks', n)
    # ---- town: flat roofed blocks, only where it really stands
    V = []; Fq = []; C = []; k = 0
    for c, ar, h, m in town:
        if .5*(np.dot(c[:, 0], np.roll(c[:, 1], 1))-np.dot(c[:, 1], np.roll(c[:, 0], 1))) > 0: c = c[::-1]
        x, y = g2l(c[:, 0], c[:, 1]); q = len(x); g = float(gz(x.mean(), y.mean())); r = rng.random(); hh = float(h) if h and h < 60 else min(3.05*np.clip(rng.normal(1.6+ar**.5*.135, 1.5), 1, 9), 30)+.8; col = mix(np.array([.36, .235, .145]), np.array([.47, .385, .28]), r)*np.exp(rng.normal(0, .16)); zt = g+hh
        for i in range(q): j = (i+1) % q; V += [(x[i], y[i], g-6), (x[j], y[j], g-6), (x[j], y[j], zt), (x[i], y[i], zt)]; Fq += [(k, k+1, k+2), (k, k+2, k+3)]; C += [col]*4; k += 4
        if q <= 12:
            for i in range(q): V.append((x[i], y[i], zt)); C.append(col*rng.uniform(.75, 1.15))
            for i in range(1, q-1): Fq.append((k, k+i, k+i+1))
            k += q
            if ar > 70 and hh > 8:                                          # stair head and water tanks on the roof
                for _ in range(rng.integers(1, 4)): f = rng.uniform(.25, .75); px, py = x.mean()+(x[0]-x.mean())*(f-.5), y.mean()+(y[0]-y.mean())*(f-.5); w_ = rng.uniform(.8, 2.2); hz = rng.uniform(1.5, 3.2); B = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])*w_+[px, py]; s0 = k
                for z in (zt, zt+hz): V += [(*b, z) for b in B]
                C += [col*.95]*8; Fq += [(s0+a, s0+b, s0+b+4) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]+[(s0+a, s0+b+4, s0+a+4) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]+[(s0+4, s0+5, s0+6), (s0+4, s0+6, s0+7)]; k += 8
    import plants; n = 420000; E = rng.uniform(-4200, 3600, n); N = rng.uniform(-3000, 5600, n); x, y = g2l(E, N); g_ = fbm(x/310, y/310, 4, 850)+.45*fbm(x/45, y/45, 4, 851); golf = 1-ss(np.hypot((E-560)/420, (N-1050)/330), .75, 1.); k = ((E > 830) | (N > 800)) & (y > YG-700) & free_(E, N) & (rng.random(n) < .10+.9*ss(g_, .06, .28)+golf*.35); x, y = x[k], y[k]; print('town trees', len(x))
    for i in range(3): S.proto('gtree%d' % i, plants.oak(np.random.default_rng(90+i), 2)); j = np.arange(len(x)) % 3 == i; m = j.sum(); S.inst('gtree%d' % i, 'gt%d' % i, np.c_[x[j], y[j], gz(x[j], y[j])], rng.uniform(0, 6.28, m), rng.uniform(1.0, 2.1, m), np.array([.52, .60, .62])*np.exp(rng.normal(0, .2, (m, 1))))
    S.mesh('town', np.array(V), np.array(Fq), srgb8(np.clip(np.array(C), 0, 1)), 'town')
    V = rings(cores); C = np.repeat(LSD[None]*.8, len(V), 0)*(1+.4*fbm(V[:, 0]/2, V[:, 1]/2+V[:, 2], 3, 790))[:, None]; tv = np.array(tv).reshape(-1, 3); S.mesh('hearts', np.r_[V, tv], np.r_[quad_faces(len(V)//4), np.arange(len(tv)).reshape(-1, 3)+len(V)], srgb8(np.clip(np.r_[C, np.repeat(np.array(tc), 3, 0)], 0, 1)), 'hearts')
    # ---- tarred roads with sand blown over the edges
    V = []; Fq = []; C = []; k = 0
    for c, q in zip(roads, rk):
        if q == 0 or not near_plateau(c) or len(c) < 2: continue
        p = np.stack(g2l(*dens(c, 4.).T), -1)
        if len(p) < 3: continue
        t = nrm3(np.gradient(p, axis=0)); o = np.c_[t[:, 1], -t[:, 0]]; m = len(p); W2 = (3.2, 4.2)[int(q)-1]; off = np.array([-1.22, -1, -.5, 0, .5, 1, 1.22])*W2
        for f in off: s = p+o*f*(1+.05*fbm(p[:, 0]/3+f, p[:, 1]/3, 3, 795)[:, None]); V.append(np.c_[s, gz(s[:, 0], s[:, 1])+(.10 if abs(f) < W2*1.1 else -.10)]); d_ = ss(fbm(s[:, 0]/7, s[:, 1]/7, 4, 796)+.55*(abs(f)/W2)**3, .25, .6)[:, None]; C.append(mix(np.array([.105, .10, .095])*(1+.2*fbm(s[:, 0]/2, s[:, 1]/9, 3, 797))[:, None], np.array([.46, .35, .22]), d_))
        for r in range(6): i = k+r*m+np.arange(m-1); Fq += [np.c_[i, i+m, i+m+1], np.c_[i, i+m+1, i+1]]
        k += 7*m
    S.mesh('roads', np.concatenate(V), np.concatenate(Fq), srgb8(np.clip(np.concatenate(C), 0, 1)), 'road')
def walls(P, rng, gz):
    """Low remains whose places are known: Menkaure's temple and causeway, enclosure walls of field stone, Khafre's temple rooms (plan simplified)."""
    W = []                                                                 # E0, N0, E1, N1, height, thickness, share still standing
    for N0 in (-424, -372): W.append((-189, N0, -138, N0, 4.2, 3.2, .85))
    W += [(-138, -424, -138, -404, 4., 3.2, .8), (-138, -392, -138, -372, 4., 3.2, .8), (-170, -424, -170, -404, 3.4, 2.2, .7), (-170, -392, -170, -372, 3.4, 2.2, .7), (-155, -410, -141, -410, 3., 2., .6), (-155, -386, -141, -386, 3., 2., .6)]
    W += [(-136, -401.5, 210, -401.5, .9, 1.3, .55), (-136, -394.5, 210, -394.5, .9, 1.3, .5)]
    W += [(-375, -532, -200, -532, 1.7, 1.6, .7), (-375, -532, -375, -330, 1.7, 1.6, .7), (-375, -330, -180, -330, 1.8, 1.6, .75), (-200, -532, -200, -470, 1.6, 1.6, .5)]
    W += [(-135, -145, 125, -145, 1.6, 2.2, .6), (-135, -145, -135, 128, 1.8, 2.2, .7), (-135, 128, 130, 128, 1.6, 2., .6)]
    for q in (-34, 14): W.append((112, q, 222, q, 5.2, 3., .85))
    W += [(222, -34, 222, 14, 4.6, 3., .8)]+[(e, -34, e, 14, 4., 2., .6) for e in (128, 146, 166, 190, 206)]+[(222, -14, 640, -112, 1.0, 1.6, .5), (222, -7, 640, -105, 1.0, 1.6, .5)]
    for e0, n0, e1, n1, h, th, st in W:
        a = np.array([e0, n0, 0.]); d = np.array([e1-e0, n1-n0, 0.]); L = np.hypot(*d[:2]); d /= L; o = np.array([d[1], -d[0], 0]); ch = .62 if h > 2.5 else .42; ln = 1.25 if h > 2.5 else .8
        for k in range(max(1, int(round(h/ch)))):
            for side in ((-1, 1) if th > 1.4 else (0,)):
                n = int(L/ln); u = (np.arange(n)+.5+.5*(k % 2)+rng.uniform(-.15, .15, n))*ln; q = h*(st+.9*fbm(u/9, e0*.1+side*3, 4, 830))-k*ch > rng.uniform(0, .3, n); u = u[q]; m = len(u)
                if not m: continue
                p = a+np.outer(u, d)+np.outer(side*(th/2-.45)-side*.05*k+rng.normal(0, .07, m), o); x, y = g2l(p[:, 0], p[:, 1]); r = rng.normal(0, .06, m); A = np.stack([d+np.outer(r, o), o-np.outer(r, d), np.tile([0, 0, 1.], (m, 1))], -1); P.add('lime', np.c_[x, y, gz(x, y)+(k+.35)*ch], np.einsum('ij,njk->nik', AX.T, A), np.c_[ln*rng.uniform(.8, 1.05, m), rng.uniform(.8, 1.2, m)*(1 if side else th), ch*rng.uniform(.85, 1.1, m)], mix(LSD, LSL, rng.random((m, 1))*.8)*np.exp(rng.normal(0, .1, (m, 1))))
        n = int(L*1.5); u = rng.uniform(0, L, n); s_ = np.clip(rng.lognormal(np.log(.22), .5, n), .07, .9); p = a+np.outer(u, d)+np.outer(rng.normal(0, th*.9+.6, n), o); x, y = g2l(p[:, 0], p[:, 1]); q = rng.uniform(0, 6.28, n); A = np.stack([np.c_[np.cos(q), np.sin(q), rng.normal(0, .3, n)], np.c_[-np.sin(q), np.cos(q), rng.normal(0, .3, n)], np.c_[rng.normal(0, .3, (n, 2)), np.ones(n)]], -1); P.add('rock', np.c_[x, y, gz(x, y)+s_*.1], A, (s_*2)[:, None], mix(LSD, LSL, rng.random((n, 1))))
def sgn_in(c): return 1. if .5*(np.dot(c[:, 0], np.roll(c[:, 1], 1))-np.dot(c[:, 1], np.roll(c[:, 0], 1))) < 0 else -1.
def infill(town, roads, rk, rng):
    """Made up houses in rows along the mapped streets, only where no mapped building stands"""
    import cv2; d = 3.; e0, n0 = -5600., -3100.; sh = (int(10400/d), int(9200/d)); occ = np.zeros(sh, np.uint8); px = lambda c: np.round((np.asarray(c)-[e0, n0])/d).astype(np.int32)
    for c, *_ in town: cv2.fillPoly(occ, [px(c)], 1)
    for c, k in zip(roads, rk): cv2.polylines(occ, [px(c)[:, None]], False, 1, 2 if k < 2 else 4)
    out = []
    for c, k in zip(roads, rk):
        if len(c) < 2: continue
        p = dens(c, 13.6); t = np.gradient(p, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; o = np.c_[t[:, 1], -t[:, 0]]
        for i in range(len(p)):
            for sd in (-1, 1):
                for row in range(5):
                    m = p[i]+o[i]*sd*((13 if k == 2 else 9.5)+row*14.6); q = ((m-[e0, n0])/d).astype(int)
                    if not (6 < q[0] < sh[1]-6 and 6 < q[1] < sh[0]-6) or not (m[0] > 880 or m[1] > 780 or m[0] < -1300): continue
                    if occ[q[1]-2:q[1]+3, q[0]-2:q[0]+3].any() or rng.random() > .90: continue
                    a, b = rng.uniform(5.6, 6.7), rng.uniform(5.8, 7.2); occ[q[1]-1:q[1]+2, q[0]-1:q[0]+2] = 1; r = m+np.array([(-a, -b), (a, -b), (a, b), (-a, b)])@np.stack([t[i], o[i]]); out.append((r, 4*a*b, 0., m))
    return out, lambda e, n: occ[np.clip(((np.asarray(n)-n0)/d).astype(int), 0, sh[0]-1), np.clip(((np.asarray(e)-e0)/d).astype(int), 0, sh[1]-1)] == 0
def near_plateau(c): return (c[:, 0].min() < 780) and (c[:, 0].max() > -1300) and (c[:, 1].min() < 700) and (c[:, 1].max() > -1700)
def dens(c, st): d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; d = d+np.arange(len(d))*1e-6; q = np.linspace(0, d[-1], max(2, int(d[-1]/st)+1)); return np.stack([np.interp(q, d, c[:, i]) for i in (0, 1)], -1)
