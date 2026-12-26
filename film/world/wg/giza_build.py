"""Giza plateau: Copernicus GLO-30 ground with the monuments and town taken out, Overture outlines and roads, pyramids laid block by block.
Flat coordinates as for the Wall; the plateau lies 4219 m farther along the route. E, N are metres east and north of the middle pyramid."""
import json, tifffile
from wgio import *
from gen import *
from gen import _beds
from masonry import Pile, plane, block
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
    town = ss(np.maximum.reduce([(EE-640)/120, (NN-560)/90, (-EE-1050)/150, (-NN-1500)/200]), 0, 1); lo = gaussian_filter(minimum_filter(G, 5), 2.2); G = mix(gaussian_filter(G, .75), lo, town); return lambda e, n: map_coordinates(G, [(30-(np.atleast_1d(n)/MY+LAT0))*3600+700, (np.atleast_1d(e)/MX+LON0-31)*3600+500], order=3, mode='nearest')
def plat(E, N, z):
    """Level floors round the pyramids"""
    for e, n, b, H0, H, z0 in PYR.values(): d = np.maximum(np.abs(E-e), np.abs(N-n))-b/2; k = 1-ss(d, 14, 75); z = mix(z, z0-.012*np.maximum(d, 0), k)
    for e, n, b, H, _ in QUEENS: d = np.maximum(np.abs(E-e), np.abs(N-n))-b/2; k = 1-ss(d, 6, 60); z = mix(z, 71.4+.45*(z-71.4), k*.8); z = mix(z, 71.4, 1-ss(d, 0, 9))
    return z
# ---- bedded limestone: level beds of uneven thickness that dip gently, cut by two sets of joints
_t = np.clip(np.random.default_rng(77).lognormal(np.log(.62), .85, 600), .16, 2.6); BEDS = np.r_[0, np.cumsum(_t)]; BEDS -= BEDS[300]
def beds(q, w): return _beds(q.ravel().astype(np.float64), BEDS, w).reshape(q.shape)
def joints(x, y, lx, ly, s): return jblocks(x, y, lx, ly, s)[:2]
# ---- old diggings: square cut quarry floors and tomb shafts (east, north, size east, size north, depth), and spoil heaps along bent ridges
QUARRY = [(-30, -556, 96, 60, 4.6, 2.2), (62, -505, 70, 48, 3.4, .7), (18, -440, 60, 36, 5.0, 1.4), (-140, -640, 52, 40, 2.6, 5.2), (120, -655, 46, 40, 2.8, .2), (60, -800, 56, 34, 2.0, 3.6)]              # the last number is the side that lies open, as an angle
_r = np.random.default_rng(404); SHAFTS = [(_r.uniform(-260, 190), _r.uniform(-880, -415), _r.uniform(1.5, 2.7), _r.uniform(1.5, 2.7), _r.uniform(3, 6)) for _ in range(95)]; SPOIL = [(_r.uniform(-260, 230), _r.uniform(-900, -430), _r.uniform(0, 3.14), _r.uniform(16, 44), _r.uniform(1.0, 2.9), _r.uniform(.35, .7), int(_r.integers(1000))) for _ in range(60)]
def fit_places(droad):
    """Keeps only diggings and heaps that do not touch a road, a pyramid or each other."""
    far = lambda e, n, m: all(max(abs(e-v[0]), abs(n-v[1])) > v[2]/2+m for v in list(PYR.values())+[(q[0], q[1], q[2]) for q in QUEENS]); d = lambda e, n: float(droad(e, n)); ok = lambda q: far(q[0], q[1], max(q[2], q[3])/2+16) and min(d(q[0]+a*q[2]/2, q[1]+b*q[3]/2) for a in (-1, 0, 1) for b in (-1, 0, 1)) > 9
    Q = [q for q in QUARRY if ok(q)]; A = []; H = []
    for q in SHAFTS:
        if far(q[0], q[1], 9) and d(q[0], q[1]) > 7 and all(max(abs(q[0]-p[0])-p[2]/2, abs(q[1]-p[1])-p[3]/2) > 3 for p in Q+A): A.append(q)
    for q in SPOIL:
        R_ = q[3]*.62
        if far(q[0], q[1], R_+5) and d(q[0], q[1]) > R_+4 and all(max(abs(q[0]-p[0])-p[2]/2, abs(q[1]-p[1])-p[3]/2) > R_*.8+1 for p in Q+A) and all(np.hypot(q[0]-p[0], q[1]-p[1]) > (R_+p[3]*.62)*.9 for p in H): H.append(q)
    H = H[:13]; print('quarries', len(Q), 'shafts', len(A), 'spoil heaps', len(H)); return Q, A, H
def spoil(E, N, H):
    """Tipped waste: low flat topped heaps with ragged outlines whose flanks lie at the angle at which loose stone comes to rest. Height above the ground, negative outside."""
    z = np.full(E.shape, -9., np.float32)
    for e, n, a, L, h, f, sd in H:
        q = (np.abs(E-e) < L) & (np.abs(N-n) < L)
        if not q.any(): continue
        x, y = E[q]-e, N[q]-n; u, v = x*np.cos(a)+y*np.sin(a), -x*np.sin(a)+y*np.cos(a); r = np.hypot(u, v/f); ins = (L*.5*(1+.62*fbm(x/15+sd, y/15, 4, 883)+.12*fbm(x/3.3, y/3.3+sd, 3, 886))-r)*(.5+.5*f); top = h*(.72+.55*fbm(x/9, y/9+sd, 4, 884))+.42*fbm(x/2.6, y/2.6, 4, 885); fl = .56*ins+.22*fbm(x/1.6, y/1.6, 3, 887); k = .35; m = np.clip(.5+.5*(top-fl)/k, 0, 1); z[q] = np.maximum(z[q], top+(fl-top)*m-k*m*(1-m))
    return z
def quad_faces(n, k=4): q = np.arange(n)[:, None]*4; return np.concatenate([q+[0, 1, 2], q+[0, 2, 3]])
def nrm3(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rockmesh(seed, sub=2):
    """Boulder: a ball cut by random planes, then roughened"""
    from scipy.spatial import ConvexHull; r = np.random.default_rng(seed); p = (1+5**.5)/2; V = nrm3(np.array([(-1,p,0),(1,p,0),(-1,-p,0),(1,-p,0),(0,-1,p),(0,1,p),(0,-1,-p),(0,1,-p),(p,0,-1),(p,0,1),(-p,0,-1),(-p,0,1)], float)); F = ConvexHull(V).simplices
    for _ in range(sub):
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; T = np.concatenate([np.stack(t, 1) for t in ((A, nrm3(A+B), nrm3(A+C)), (B, nrm3(B+C), nrm3(A+B)), (C, nrm3(A+C), nrm3(B+C)), (nrm3(A+B), nrm3(B+C), nrm3(A+C)))]); V, i = np.unique(np.round(T.reshape(-1, 3), 6), axis=0, return_inverse=True); F = np.ravel(i).reshape(-1, 3)
    n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); fl = (n*V[F[:, 0]]).sum(1) < 0; F[fl] = F[fl][:, ::-1]; U = V.copy()
    for _ in range(11): d = nrm3(r.normal(size=3)); t = r.uniform(.48, .82); s = U@d; k = s > t; U[k] -= np.outer(s[k]-t, d)*.95
    U += V*(.09*fbm(V[:, 0]*3+seed, V[:, 1]*3+V[:, 2]*4, 4, seed))[:, None]; return U*[.62, .5, .40], F
LS = np.array([.585, .480, .345]); LSD = np.array([.430, .330, .220]); LSL = np.array([.70, .615, .485]); GRN = np.array([.262, .186, .138])
def blocks(P, p, A, z, T):
    """Limestone blocks in flat coordinates, each drawn with one of eight shapes made for its proportions"""
    r = z[:, 0]/np.maximum(z[:, 2], .05)
    for kd, a, b in (('limeA', 0, 1.35), ('limeB', 1.35, 2.15), ('limeC', 2.15, 99)): i = (r >= a) & (r < b); P.add(kd, p[i], A[i], z[i], T[i])
def rubble(P, rng, p, s, T, kind='rock', flat=.75):
    """Loose stones lying at points p with sizes s"""
    n = len(p); q = rng.uniform(0, 6.28, n); t = rng.normal(0, .30, (n, 4)); P.add(kind, p+np.c_[np.zeros((n, 2)), s*.22], np.stack([np.c_[np.cos(q), np.sin(q), t[:, 0]], np.c_[-np.sin(q), np.cos(q), t[:, 1]], np.c_[t[:, 2:], np.ones(n)]], -1), s[:, None]*np.c_[rng.uniform(.9, 1.6, n), rng.uniform(.7, 1.2, n), rng.uniform(.5, 1., n)*flat*1.3], T)
def stone_tint(rng, n, k=None): k = rng.random(n) if k is None else k; return mix(LSD, LSL, np.clip(k, 0, 1)[:, None])*np.exp(rng.normal(0, .10, (n, 1)))*np.exp(rng.normal(0, .02, (n, 3)))
def pyramid(P, rng, e, n, base, H0, H, z0, seed, name, cores):
    """Every visible block. Courses are level and step back evenly, so each shows its ledge; blocks are sharp and 1.3 to 3.3 times as long as high.
    Damage takes whole areas: their blocks are gone, the courses lie farther back, and stones have run down in chutes below."""
    zc = [0.]; k = 0; hb, ht = dict(khufu=(1.42, .56), khafre=(1.06, .60), menkaure=(1.02, .72)).get(name, (.82, .60)); rz = np.random.default_rng(seed)
    while zc[-1] < H-.3: f = zc[-1]/H; h = mix(hb, ht, f**.55)*(1+.20*max(0, np.sin(k*.33))**6)*rz.uniform(.90, 1.12); zc.append(min(zc[-1]+h, H)); k += 1
    zc = np.array(zc); nc = len(zc)-1; tot = 0; O = []; wear_ = dict(khafre=.75, khufu=.55, menkaure=.95).get(name, 1.)
    def hw(z): return base/2*(1-z/H0)
    if name == 'step':
        tier = H/4; st = base/2*.205
        def hw(z): i = np.floor(np.clip(z, 0, H-.01)/tier); return base/2-i*st-(z-i*tier)*.30
    sides = [np.array(s, float) for s in ((0, -1), (1, 0), (0, 1), (-1, 0))]            # south, east, north, west
    def damage(c, z, si, w):
        """0..1: how far this place has slumped. Large areas with ragged rims, and narrow chutes that run down from them."""
        a = fbm(c/19+si*31, z/13+0*c, 5, seed+20)+.35*fbm(c/4.2+si*7, z/3.1+0*c, 4, seed+21); ch = fbm(c/5.5+si*13+.25*fbm(c/9, z/9+0*c, 2, seed+24), z/70+0*c, 3, seed+22); ed = np.clip(1-(w-np.abs(c))/4.5, 0, 1); return np.clip(ss(a+.10*ed, .22-.10*wear_, .34-.10*wear_), 0, 1), ss(ch, .24, .40)*wear_
    for k in range(nc):
        h = zc[k+1]-zc[k]; zm = (zc[k]+zc[k+1])/2; w = float(hw(zc[k])); f = zm/H; cb = np.exp(rng.normal(0, .045))*(1+.10*np.sin(k*.61+1)); led = max(w-float(hw(zc[k+1])), .15) if name != 'step' else .3
        for si, o in enumerate(sides):
            a = np.array([-o[1], o[0]]); own = (k+si) % 2 == 0; end = 0. if own else .95*max(h, .8); m = int(2*w/(h*1.3))+6; ln = np.clip(h*np.clip(rng.lognormal(np.log(1.95), .33, m), 1.05, 3.6), .75, 3.6); t = np.cumsum(ln)-ln[0]*rng.random(); lo, hi = np.r_[t[0]-ln[0], t[:-1]]-w, t-w; lo, hi = np.maximum(lo, -w+end), np.minimum(hi, w-end); q = hi-lo > .22; c, ln = ((lo+hi)/2)[q], (hi-lo)[q]
            if not len(c): continue
            nn = len(c); A0 = np.r_[a, 0]; O0 = np.r_[o, 0]; D_, Ch = damage(c, zm, si, w); D2, _ = damage(c, zm+2.5*h, si, w); cased = np.zeros(nn, bool)
            if name == 'khafre': cased = zm > 100+7*fbm(c/16+si*7, 1., 4, seed+9)*1.6+3.5*fbm(c/3.1+si*7, zm/6+0*c, 3, seed+11)
            if name == 'menkaure': cased = zm < (5.5, 2.5, 13, 12)[si]*(1+1.6*fbm(c/14+si*5, 2., 3, seed+9))-3*np.abs(fbm(c/2.4, zm/2+0*c, 3, seed+12))
            back = D_*(led*.9+.9*np.abs(fbm(c/3.1+si*9, zm/2.2+0*c, 3, seed+23)))                                                          # the slumped area lies farther in
            rec = np.abs(rng.normal(0, .045, nn))+rng.normal(0, .03)+.42*led*(rng.random(nn) < .10)*rng.random(nn)+back; gone = rng.random(nn) < .012+.05*Ch+.30*D_*(rng.random(nn) < .7)+.05*(np.abs(c) > w-1.5*h); short = (rng.random(nn) < .05+.30*D_); hh = h*np.where(short, rng.uniform(.55, .93, nn), 1.); dep = np.maximum(led+.75+rng.uniform(0, .5, nn), ln*0+.9); top = rng.normal(0, .009, nn); loose_ = rng.random(nn) < .012+.16*D_; ang = np.where(loose_[:, None], rng.normal(0, .13, (nn, 3)), rng.normal(0, .0045, (nn, 3)))
            ax = np.stack([A0+np.outer(ang[:, 0], O0)+np.outer(ang[:, 1], UP_), -O0+np.outer(ang[:, 0], A0)+np.outer(ang[:, 2], UP_), UP_-np.outer(ang[:, 1], A0)+np.outer(ang[:, 2], O0)], -1); g = ss(fbm(c/11+si*31, zm/7+0*c, 4, seed)+.55*fbm(c/2.9+si*3, zm/1.6+0*c, 3, seed+5)+.16*rng.standard_normal(nn), -.42, .42); T = mix(LSD, LS, g[:, None]); T = mix(T, LSL, (.75*np.clip(D_+.35*(rng.random(nn) < .10), 0, 1))[:, None]); T = T*np.array([.80, .775, .755])*np.exp(rng.normal(0, .095, (nn, 1)))*np.exp(rng.normal(0, .018, (nn, 3)))*cb
            place = lambda i, off, z: np.c_[e+a[0]*c[i]+o[0]*(w-off[i]), n+a[1]*c[i]+o[1]*(w-off[i]), z[i]]; keep = ~gone & ~(cased & (name == 'khafre'))
            sz = np.c_[ln-rng.uniform(.010, .035, nn), dep, hh-.012]; O.append((place(keep, dep/2+rec, z0+zc[k]+hh/2+top), ax[keep], sz[keep], T[keep], 'b')); j = gone & ~cased
            if j.any(): O.append((place(j, dep/2+rec+led+.35, np.full(nn, z0+zm)), ax[j], np.c_[ln*1.01, dep, np.full(nn, h*.98)][j], T[j]*.86, 'b'))
            nr = rng.poisson((.10+1.9*D_+2.4*Ch+1.0*D2)*ln*(~cased)*(1.1 if name != 'step' else 1.8)); i = np.repeat(np.arange(nn), nr); nr = len(i)                 # broken pieces lying on the ledges, thick in the chutes
            if nr: s_ = np.clip(rng.lognormal(np.log(.15), .55, nr), .05, .75); u_ = c[i]+rng.uniform(-.5, .5, nr)*ln[i]; of = led*rng.uniform(-.98, .05, nr)+rec[i]; p = np.c_[e+a[0]*u_+o[0]*(w-of-led), n+a[1]*u_+o[1]*(w-of-led), np.full(nr, z0+zc[k+1])]; x, y = g2l(p[:, 0], p[:, 1]); rubble(P, rng, np.c_[x, y, p[:, 2]], s_, stone_tint(rng, nr, .35+.75*rng.random(nr))); tot += nr
            if cased.any() and name == 'khafre':                             # smooth casing: sloping slabs flush with each other, broken off in steps along its lower edge
                sl = np.arctan2(H0, base/2); on = O0*np.sin(sl)+np.array([0, 0, np.cos(sl)]); ou = -O0*np.cos(sl)+np.array([0, 0, np.sin(sl)]); ww = float(hw(zm)); lm = np.clip(rng.lognormal(np.log(1.55), .22, int(2*ww/1.1)+4), .9, 2.6); t = np.cumsum(lm)-ww-rng.random(); lo, hi = np.maximum(t-lm, -ww), np.minimum(t, ww); q = hi-lo > .12; cc, lw = ((lo+hi)/2)[q], (hi-lo)[q]; zz = zm > 100+7*fbm(cc/16+si*7, 1., 4, seed+9)*1.6+3.5*fbm(cc/3.1+si*7, zm/6+0*cc, 3, seed+11); cc, lw = cc[zz], lw[zz]; nn_ = len(cc)
                if nn_: off = 1.05+rng.normal(0, .010, nn_)-.12*np.maximum(fbm(cc/2.2, zm/2+0*cc, 3, 77), 0)-.25*(rng.random(nn_) < .02); dirt = ss(fbm(cc/7+si*3, zm/11+0*cc, 4, 79)+.10*rng.standard_normal(nn_), -.15, .3)[:, None]; p = np.array([e, n, z0+zm])+np.outer(cc, A0)+np.outer(np.full(nn_, ww), O0)+np.outer(off-.45, on); O.append((p, np.tile(np.stack([A0, -on, ou], -1), (nn_, 1, 1)), np.c_[lw-.012, np.full(nn_, .9), np.full(nn_, h/np.sin(sl)-.012)], mix(np.array([.60, .52, .40]), np.array([.42, .335, .24]), dirt)*np.exp(rng.normal(0, .05, (nn_, 1))), 'b'))
            if cased.any() and name == 'menkaure': i = cased; O.append((place(i, np.full(nn, .15)+rng.normal(0, .06, nn), np.full(nn, z0+zm)), ax[i], np.c_[ln-.02, np.full(nn, .9), np.full(nn, h-.015)][i], GRN*np.exp(rng.normal(0, .14, (i.sum(), 1))), 'b'))
        cores.append((e, n, max(w-led-1.15, .2), z0+zc[k]-.05, z0+zc[k+1]-.05))
    p, A, s, T = (np.concatenate(q) for q in list(zip(*O))[:4]); x, y = g2l(p[:, 0], p[:, 1]); blocks(P, np.c_[x, y, p[:, 2]], np.einsum('ij,njk->nik', AX.T, A), s, T); return tot+len(p), zc
UP_ = np.array([0, 0, 1.])
def rings(cores):
    """solid stepped heart behind the blocks"""
    V = []; c4 = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])
    for e, n, w, a, b in cores:
        p = np.array([e, n])+c4*w; x, y = g2l(p[:, 0], p[:, 1])
        for i in range(4): j = (i+1) % 4; V.append([(x[i], y[i], a), (x[j], y[j], a), (x[j], y[j], b), (x[i], y[i], b)])
        V.append([(x[i], y[i], b) for i in range(4)])
    return np.array(V).reshape(-1, 3)
def raster_lines(X0, Y0, d, shape, lines):
    """distance to line sets on a grid, metres"""
    import cv2; m = np.zeros(shape, np.uint8)
    for c in lines: q = np.round(np.c_[(c[:, 0]-X0)/d, (c[:, 1]-Y0)/d]*16).astype(np.int32); cv2.polylines(m, [q[:, None]], False, 255, 1, cv2.LINE_8, 4)
    return (distance_transform_edt(m == 0)*d).astype(np.float32) if m.any() else np.full(shape, 1e3, np.float32)
def prune(L, tol=9.):
    """Takes away road pieces that end in the open: every end left over meets another road or leaves the area."""
    L = [np.asarray(c, float) for c in L]; L = [c for c in L if np.hypot(*(c[0]-c[-1])) > 15 or np.hypot(*np.diff(c, axis=0).T).sum() > 300]; inside = lambda p: abs(p[0]) < 1450 and YG-850 < p[1] < YG+2500
    for _ in range(12):
        out = []; hit = False
        for i, c in enumerate(L):
            o = np.concatenate([q for j, q in enumerate(L) if j != i])
            near = [np.hypot(*(o-c[k]).T).min() < tol or not inside(c[k]) for k in (0, -1)]
            if all(near) or (any(near) and max(c[k][1] for k, v in zip((0, -1), near) if not v) < YG+110): out.append(c); continue
            hit = True; d = np.array([np.hypot(*(o-p).T).min() for p in c]); j = np.where(d < tol)[0]                              # keep the part between the first and last junction along it
            if len(j) > 1 and j[-1]-j[0] > 3: out.append(c[j[0]:j[-1]+1])
        L = out
        if not hit: break
    n = len(L); g = list(range(n)); far = [np.concatenate([[True], np.hypot(*np.diff(c, axis=0).T) > 0]) for c in L]; L = [c[k] for c, k in zip(L, far)]          # scraps that only meet each other are not a road network
    def top(i):
        while g[i] != i: i = g[i]
        return i
    for i in range(n):
        for j in range(n):
            if i != j and min(np.hypot(*(L[j]-L[i][k]).T).min() for k in (0, -1)) < tol: g[top(i)] = top(j)
    size = {}; out_ = {}
    for i, c in enumerate(L): t = top(i); size[t] = size.get(t, 0)+np.hypot(*np.diff(c, axis=0).T).sum(); out_[t] = out_.get(t, False) or not (inside(c[0]) and inside(c[-1]))
    print('road groups', sorted((round(v), out_[t]) for t, v in size.items())); return [c for i, c in enumerate(L) if out_[top(i)] or size[top(i)] > 600]
def tracks(rng, bad):
    """Tracks of cars and camels along a smooth field of directions, so that they run side by side and never cross."""
    ang = lambda p: 1.15+.9*fbm(p[:, 0]/520, p[:, 1]/520, 3, 640)+.25*fbm(p[:, 0]/90, p[:, 1]/90, 2, 641); S0 = np.c_[rng.uniform(-420, 560, 150), rng.uniform(YG-40, YG+900, 150)]; out = []; occ = np.zeros((520, 520), bool); g = lambda p: (np.clip(((p[:, 1]-YG+140)/2.5).astype(int), 0, 519), np.clip(((p[:, 0]+520)/2.5).astype(int), 0, 519))
    for s in S0:
        c = [s]; 
        for sg in (1, -1):
            p = s[None].copy(); q = []
            for _ in range(90):
                a = ang(p)[0]; p = p+sg*np.array([[np.cos(a), np.sin(a)]])*4.
                if occ[g(p)][0] or bad(p)[0]: break
                q.append(p[0].copy())
            c = c+q if sg > 0 else q[::-1]+c
        c = np.array(c)
        if len(c) < 14 or occ[g(c)].any() or bad(c).any(): continue
        out.append(c); y, x = g(dens(c, 1.5))
        for dy in range(-6, 7):
            for dx in range(-6, 7): occ[np.clip(y+dy, 0, 519), np.clip(x+dx, 0, 519)] = True
        if len(out) > 22: break
    return out
def carmesh(V, Fq, C, p, d, g, rng, bus=False):
    """A parked car or coach: body, cabin with dark glass, no plates"""
    L, W, h0, h1 = (11.5, 2.5, 3.1, 0) if bus else (rng.uniform(4.0, 4.8), 1.78, .82, 1.46); r = np.array([d[1], -d[0]]); col = np.array([(.55, .55, .54), (.30, .31, .32), (.07, .07, .075), (.42, .40, .36), (.30, .06, .05), (.07, .12, .22)])[rng.choice(6, p=(.42, .2, .14, .12, .06, .06))]*rng.uniform(.8, 1.1); col = np.array([.6, .6, .58])*rng.uniform(.7, 1) if bus else col
    def box(a0, a1, w0, w1, z0, z1, c0, c1, t0, t1):
        k = len(V)*1; q = []
        for z, aa, ab, w in ((z0, a0, a1, w0), (z1, t0, t1, w1)): q += [(*(p+d*a+r*b), g+z) for a, b in ((aa, -w/2), (ab, -w/2), (ab, w/2), (aa, w/2))]
        V.extend(q); C.extend([c0]*4+[c1]*4); Fq.extend([(k+i, k+j, k+4+j) for i, j in ((0, 1), (1, 2), (2, 3), (3, 0))]+[(k+i, k+4+j, k+4+i) for i, j in ((0, 1), (1, 2), (2, 3), (3, 0))]+[(k+4, k+5, k+6), (k+4, k+6, k+7)])
    dk = np.array([.03, .033, .036]); box(-L/2, L/2, W, W*.96, .25, h0 if not bus else 1.4, col, col, -L/2, L/2)
    if bus: box(-L/2, L/2, W, W, 1.4, 2.5, dk, dk, -L/2, L/2); box(-L/2, L/2, W, W*.96, 2.5, 3.2, col, col, -L/2, L/2)
    else: box(-L*.33, L*.26, W*.93, W*.80, h0, h1, dk, dk, -L*.24, L*.12); box(-L*.24, L*.12, W*.80, W*.78, h1, h1+.05, col, col, -L*.235, L*.115)
def palm(seed):
    """Date palm: leaning trunk with frond stumps, some fifty arched fronds"""
    import plants; r = np.random.default_rng(seed); h = r.uniform(6, 11); z = np.linspace(-.3, h, 9); T = np.c_[np.cumsum(r.normal(0, .09, (9, 2)), 0), z]; V, F = plants.tubes(T[:-1], T[1:], np.linspace(.26, .19, 8), np.linspace(.25, .18, 8), 6); o = [(V, F, srgb8(np.repeat([[.20, .155, .11]], len(V), 0)), 'bark', False)]; n = 54; P = []; D = []
    for i in range(n):
        a = i*2.4+r.uniform(-.2, .2); e = r.uniform(-.5, 1.35); L = r.uniform(2.6, 3.6); s = np.linspace(.12, 1, 22); y = np.sin(e)*s*L-1.15*s**2.3*L*.55*np.cos(e); x = np.cos(e)*s*L; c = T[-1]+np.c_[np.cos(a)*x, np.sin(a)*x, y]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; sd = np.array([-np.sin(a), np.cos(a), 0])
        for sg in (-1, 1): P.append(c); D.append(t*.55+sd*sg*.8+[0, 0, .12])
    P, D = np.concatenate(P), np.concatenate(D); V, F = plants.leaves(P, D, .62, r, up=.4, aspect=.13, fold=.2); o.append((V, F, srgb8(plants.col(r, len(P), (.085, .105, .045), .18)), 'leaf', False)); return o
def houses(town, gz, rng, cam):
    """Flat roofed houses: parapets, stair heads, tanks, dishes, columns left standing for the next floor, balconies, lots of dust."""
    V = []; Fq = []; C = []
    def add(v, f, c): k = len(V); V.extend(v); C.extend(c); Fq.extend([(k+a, k+b, k+d) for a, b, d in f])
    def box(m, t, w, l, z0, z1, c): r = np.array([t[1], -t[0]]); q = [m+t*a*l/2+r*b*w/2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; add([(*p, z) for z in (z0, z1) for p in q], [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 6), (4, 6, 7)], [c]*8)
    pal = np.array([(.300, .150, .085), (.335, .185, .110), (.42, .345, .25), (.50, .435, .335), (.36, .335, .30), (.46, .37, .25), (.52, .48, .41)]); pr = np.array([.30, .20, .14, .12, .12, .08, .04])
    for c, ar, h, m in town:
        if .5*(np.dot(c[:, 0], np.roll(c[:, 1], 1))-np.dot(c[:, 1], np.roll(c[:, 0], 1))) > 0: c = c[::-1]
        p = np.stack(g2l(c[:, 0], c[:, 1]), -1); q = len(p); mm = p.mean(0); g = float(gz(mm[0], mm[1])); D = np.hypot(*(mm-cam)); fl = (h/3.05 if h and h < 60 else np.clip(rng.normal(1.9+ar**.5*.15, 1.5), 1, 11)); hh = 3.05*max(1, round(fl)); base = pal[rng.choice(7, p=pr)]*np.exp(rng.normal(0, .10)); zt = g+hh; dust = np.array([.44, .365, .265])
        front = rng.integers(0, q); pw = .9+.35*rng.random(); s = p[(np.arange(q)+1) % q]-p; ln = np.hypot(*s.T); t = s/np.maximum(ln, 1e-6)[:, None]
        for i in range(q):
            j = (i+1) % q; w = base if (i != front or rng.random() < .5) else pal[rng.choice(7, p=(.02, .04, .25, .3, .1, .2, .09))]; add([(*p[i], g-5), (*p[j], g-5), (*p[j], zt+pw), (*p[i], zt+pw)], [(0, 1, 2), (0, 2, 3)], [w*.96, w*.96, mix(w, dust, .18), mix(w, dust, .18)])
        if q > 14: add([(*mm, zt+.2)]+[(*a, zt+.2) for a in p], [(0, i+1, (i+1) % q+1) for i in range(q)], [mix(dust, base, .3)]*(q+1)); continue
        k = np.clip(1-.42/np.maximum(np.hypot(*(p-mm).T), .6), .6, 1)[:, None]; pi = mm+(p-mm)*k; rc = mix(dust, np.array([.33, .315, .29]), rng.random())*np.exp(rng.normal(0, .12))
        for i in range(q): j = (i+1) % q; add([(*p[i], zt+pw), (*p[j], zt+pw), (*pi[j], zt+pw), (*pi[i], zt+pw)], [(0, 1, 2), (0, 2, 3)], [mix(base, dust, .45)]*4); add([(*pi[j], zt), (*pi[i], zt), (*pi[i], zt+pw), (*pi[j], zt+pw)], [(0, 1, 2), (0, 2, 3)], [base*.9]*4)
        add([(*a, zt) for a in pi], [(0, i, i+1) for i in range(1, q-1)], [rc*rng.uniform(.8, 1.2) for _ in range(q)])
        if ar < 28 or D > 3400: continue
        e = int(ln.argmax()); d = t[e]; r = np.array([d[1], -d[0]]); L, W = np.ptp((p-mm)@d), np.ptp((p-mm)@r); at = lambda a, b: mm+d*a*L*.36+r*b*W*.36
        if fl > 1.6: box(at(rng.choice([-1, 1])*rng.uniform(.4, 1), rng.choice([-1, 1])*rng.uniform(.4, 1)), d, 2.6, 3.6, zt, zt+2.5, base*rng.uniform(.8, 1.1))
        for _ in range(rng.integers(0, 4)): u = at(*rng.uniform(-1, 1, 2)); w = rng.uniform(.9, 1.3); box(u, d, w*.8, w*.8, zt, zt+.8, rc*.7); box(u, d, w, w, zt+.8, zt+.8+w, np.array([.55, .53, .49])*rng.choice([.35, 1., 1.1]))
        if D < 2600:
            for _ in range(rng.poisson(1.6)): u = at(*rng.uniform(-1.1, 1.1, 2)); n_ = 8; an = np.arange(n_)*.785; f = np.array([.45, .60, .66]); s1 = np.array([.80, -.60, 0]); s2 = np.cross(f, s1); z0 = zt+rng.uniform(.8, 1.5); add([(*(np.array([*u, z0])+(s1*np.cos(q_)+s2*np.sin(q_))*.62),) for q_ in an]+[(*u, z0-.18)], [(8, i, (i+1) % 8) for i in range(8)], [np.array([.56, .55, .53])]*9)          # dishes
            for _ in range(rng.poisson(3.5)): box(at(*rng.uniform(-1.15, 1.15, 2)), d, rng.uniform(.4, 2.2), rng.uniform(.4, 2.6), zt, zt+rng.uniform(.15, .9), rc*rng.uniform(.4, 1.3))
            if rng.random() < .38:                                          # the next floor waits: columns, half built walls
                ch = rng.uniform(1.4, 3.0)
                for a in np.linspace(-1.25, 1.25, max(2, int(L/3.6)+1)):
                    for b in np.linspace(-1.25, 1.25, max(2, int(W/3.8)+1)): box(at(a, b), d, .32, .32, zt, zt+ch*rng.uniform(.8, 1.1), np.array([.37, .355, .33]))
                if rng.random() < .5: box(at(0, 1.3), d, .16, L*.75, zt, zt+ch*.8, pal[0])
            if rng.random() < .55 and fl > 1.5:
                bx = rng.uniform(-.25, .25)*ln[front]; o_ = (p[front]+p[(front+1) % q])/2; tf = t[front]; nf = np.array([tf[1], -tf[0]]); nf = nf*(1 if (o_-mm)@nf > 0 else -1); bl = min(rng.uniform(2.2, 4.4), ln[front]*.8)
                for z in range(1, int(round(fl))): box(o_+tf*bx+nf*.5, tf, 1.1, bl, g+z*3.05-.1, g+z*3.05+.95, mix(base, dust, .5*rng.random()))
    return np.array(V), np.array(Fq), np.clip(np.array(C), 0, 1)
def tombs(P, rng, tomb, gz):
    """Solid bench tombs: battered sides of cut stone with broken corners, a rubble top, shafts going down, a door or two on the side to the sunrise."""
    import cv2; V = []; Q = []; C = []; tot = 0; stones = []
    def quads(v, c): k = len(V)*1; V.extend(v); C.extend(c); Q.extend([(k+4*i+a, k+4*i+b, k+4*i+d) for i in range(len(v)//4) for a, b, d in ((0, 1, 2), (0, 2, 3))])
    for c, ar in tomb:
        x, y = g2l(c[:, 0], c[:, 1]); (cx, cy), (L, W), an = cv2.minAreaRect(np.c_[x, y].astype(np.float32)); a = np.radians(an); d = np.array([np.cos(a), np.sin(a)])
        if L < W: L, W, d = W, L, np.array([-d[1], d[0]])
        r = np.array([d[1], -d[0]]); m = np.array([cx, cy]); L, W = L*min(1, (ar/(L*W))**.3), W*min(1, (ar/(L*W))**.3)
        if min(L, W) < 3: continue
        h = float(np.clip(1.6+.17*W, 1.8, 5.2))*rng.uniform(.6, 1.15); bat = .16; q = np.array([m+d*u*L/2+r*v*W/2 for u in (-1, 0, 1) for v in (-1, 0, 1)]); gg = gz(q[:, 0], q[:, 1]); g0, gm = float(np.median(gg)), float(gg.min()); sd = int(rng.integers(1e6)); wr = rng.uniform(.25, 1.)
        prof = lambda s, l, k: h*np.clip(1-wr*(.95*np.maximum(fbm(s/3.4+k*9, sd*.013, 4, 760), 0)*1.6+.55*np.exp(-(l/2-np.abs(s))/1.3)*(fbm(k*3.1+np.sign(s)*7, sd*.017, 1, 761)+.3)), .22, 1)
        nu, nv = max(3, int(L/1.1)), max(3, int(W/1.1)); us, vs = np.linspace(-L/2+.9, L/2-.9, nu+1), np.linspace(-W/2+.9, W/2-.9, nv+1); U, Vv = np.meshgrid(us, vs); ed = np.minimum(prof(U.ravel(), L, 0+(Vv.ravel() > 0)), prof(Vv.ravel(), W, 2+(U.ravel() > 0))).reshape(U.shape); e_ = np.minimum(L/2-np.abs(U), W/2-np.abs(Vv)); top = g0+mix(ed-.12, h*.93, ss(e_, .8, 2.6))+.22*fbm(U/1.7+sd % 97, Vv/1.7, 4, 762); hole = np.zeros((nv, nu), bool); col = mix(LSD, LSL, np.clip(.45+fbm(U/2.5, Vv/2.5+sd % 89, 4, 763), 0, 1)[..., None])*.95
        for _ in range(1+(L*W > 160)+(L*W > 420)+(rng.random() < .4)):
            i, j = rng.integers(1, nv-1), rng.integers(1, nu-1); hole[i, j] = True; w = [(us[j], vs[i]), (us[j+1], vs[i]), (us[j+1], vs[i+1]), (us[j], vs[i+1])]; zz = float(top[i, j]); v = []
            for n in range(4): p0, p1 = w[n], w[(n+1) % 4]; f = lambda p, z: (*(m+d*p[0]+r*p[1]), z); v += [f(p0, zz+.1), f(p1, zz+.1), f(p1, zz-7), f(p0, zz-7)]
            quads(v, [LSD*.8]*len(v)); n = 9; b_ = np.array([(us[j]+(us[1]-us[0])*(.5+.62*np.cos(t_)), vs[i]+(vs[1]-vs[0])*(.5+.62*np.sin(t_))) for t_ in np.arange(n)*.7]); pp = m+np.outer(b_[:, 0], d)+np.outer(b_[:, 1], r); rubble(P, rng, np.c_[pp, np.full(n, zz)], rng.uniform(.2, .55, n), stone_tint(rng, n))
        X_, Y_ = m[0]+d[0]*U+r[0]*Vv, m[1]+d[1]*U+r[1]*Vv; G_ = np.stack([X_, Y_, top], -1); q4 = np.stack([G_[:-1, :-1], G_[:-1, 1:], G_[1:, 1:], G_[1:, :-1]], 2)[~hole]; c4 = np.stack([col[:-1, :-1], col[:-1, 1:], col[1:, 1:], col[1:, :-1]], 2)[~hole]; quads(list(map(tuple, q4.reshape(-1, 3))), list(c4.reshape(-1, 3)))
        rim = np.concatenate([G_[0], G_[1:, -1], G_[-1, ::-1][1:], G_[::-1, 0][1:]]); v = []
        for n in range(len(rim)-1): A_, B_ = rim[n], rim[n+1]; v += [tuple(A_), tuple(B_), (B_[0], B_[1], gm-1.5), (A_[0], A_[1], gm-1.5)]
        quads(v, [LSD*.75]*len(v))
        for k, (o_, a_, l, w) in enumerate(((r, d, L, W), (-r, d, L, W), (d, r, W, L), (-d, r, W, L))):       # the four faces, course by course
            ch = .55*rng.uniform(.8, 1.35); nc = int((h+g0-gm+.4)/ch)+1; O0, A0 = np.r_[o_, 0], np.r_[a_, 0]; east = (AX[0, :2]@o_) > .75; dr = rng.uniform(-.35, .35)*l if east and l > 5 else 1e9
            for n in range(nc):
                z0 = gm-.4+n*ch; zr = z0+ch/2-g0; ofs = -max(zr, 0)*bat; ln = np.clip(rng.lognormal(np.log(ch*1.9), .32, int(l/ch)+4), .6, 2.8); t = np.cumsum(ln)-rng.random()*ln[0]-l/2; lo, hi = np.maximum(t-ln, -l/2-ofs*1+.0), np.minimum(t, l/2+ofs); ok = (hi-lo > .25) & (zr+ch*.3 < prof((lo+hi)/2, l, k)) & (rng.random(len(ln)) > .03+.04*wr) & ~((np.abs((lo+hi)/2-dr) < .75) & (zr < 1.9)); lo, hi = lo[ok], hi[ok]; u = (lo+hi)/2; nn = len(u)
                if not nn: continue
                rec = np.abs(rng.normal(0, .05, nn))+.35*(rng.random(nn) < .07)*rng.random(nn); p = np.c_[m+np.outer(u, a_)+np.outer(w/2+ofs-.45-rec, o_), np.full(nn, z0+ch/2)]; an_ = rng.normal(0, .012, nn); ax = np.stack([A0+np.outer(an_, O0), np.cross(UP_, A0)-np.outer(an_, A0)*np.sign(np.cross(UP_, A0)@O0), np.tile(UP_, (nn, 1))], -1); blocks(P, p, ax, np.c_[hi-lo-.02, np.full(nn, .9), np.full(nn, ch-.015)], mix(LSD, LS, np.clip(.55+.8*fbm(u/3+k*7, z0/1.1+sd % 53, 4, 764)+.18*rng.standard_normal(nn), 0, 1)[:, None])*np.exp(rng.normal(0, .07, (nn, 1)))); tot += nn
            nr = int(l*2.2*(.5+wr)); u = rng.uniform(-l/2-1, l/2+1, nr); of = w/2+rng.gamma(1.2, .8, nr); p = m+np.outer(u, a_)+np.outer(of, o_); s = np.clip(rng.lognormal(np.log(.20), .6, nr), .06, 1.1); rubble(P, rng, np.c_[p, gz(p[:, 0], p[:, 1])], s, stone_tint(rng, nr))
        nr = int(L*W*.7); u, v_ = rng.uniform(-.46, .46, nr)*L, rng.uniform(-.46, .46, nr)*W; i, j = np.clip(((v_-vs[0])/(vs[1]-vs[0])).astype(int), 0, nv-1), np.clip(((u-us[0])/(us[1]-us[0])).astype(int), 0, nu-1); k = ~hole[i, j]; u, v_, i, j = u[k], v_[k], i[k], j[k]; p = m+np.outer(u, d)+np.outer(v_, r); s = np.clip(rng.lognormal(np.log(.14), .6, len(u)), .05, .7); rubble(P, rng, np.c_[p, top[i, j]], s, stone_tint(rng, len(u)))
    print('tomb blocks', tot); return np.array(V), np.array(Q), np.clip(np.array(C), 0, 1)
def megaliths(P, rng, gz, W):
    """Walls of very large blocks, one block thick, two or three courses, with a broken top."""
    for e0, n0, e1, n1, h, th, st in W:
        p0, p1 = np.array(g2l(e0, n0)), np.array(g2l(e1, n1)); L = np.hypot(*(p1-p0)); d = (p1-p0)/L; o = np.array([d[1], -d[0]]); ch = np.clip(h/round(h/1.35+.3), .5, 1.9) if h > 2 else .5; big = h > 2
        for k in range(max(1, int(round(h/ch)))):
            ln = np.clip(rng.lognormal(np.log(3.1 if big else 1.1), .30, int(L/(1.2 if big else .5))+3), .7, 5.4 if big else 2.4); t = np.cumsum(ln)-rng.random()*ln[0]; lo, hi = np.maximum(t-ln, 0), np.minimum(t, L); q = hi-lo > .35; lo, hi = lo[q], hi[q]; u = (lo+hi)/2; q = h*(st+.85*fbm(u/9, e0*.1+n0*.07, 4, 830)) > (k+.35)*ch; u, lo, hi = u[q], lo[q], hi[q]; m = len(u)
            if not m: continue
            p = p0+np.outer(u, d)+np.outer(rng.normal(0, .06, m), o); z = gz(p[:, 0], p[:, 1]); z = np.median(z)*.0+z; r = rng.normal(0, .012 if big else .03, m); A = np.stack([np.r_[d, 0]+np.outer(r, np.r_[o, 0]), np.cross(UP_, np.r_[d, 0])+np.outer(r, np.r_[d, 0])*0, np.tile(UP_, (m, 1))], -1); blocks(P, np.c_[p, z+(k+.42)*ch], A, np.c_[hi-lo-.03, th*rng.uniform(.88, 1.06, m), np.full(m, ch-.02)*(1 if big else rng.uniform(.8, 1.1, m))], mix(LSD, LS, np.clip(.45+fbm(u/6, k*1.7+e0, 3, 831)+.2*rng.standard_normal(m), 0, 1)[:, None])*np.exp(rng.normal(0, .08, (m, 1))))
        n = int(L*(1.6 if big else 1.0)); u = rng.uniform(0, L, n); s = np.clip(rng.lognormal(np.log(.24), .65, n), .07, 1.6); p = p0+np.outer(u, d)+np.outer(rng.normal(0, th*.8+.8, n), o); rubble(P, rng, np.c_[p, gz(p[:, 0], p[:, 1])], s, stone_tint(rng, n))
def slabs(P, rng, gz, e0, n0, e1, n1, z):
    """Paved floor of large uneven limestone slabs"""
    t = n0
    while t < n1-.4:
        w = min(rng.uniform(1.1, 2.4), n1-t); ln = rng.uniform(1.2, 3.4, int((e1-e0)/1.2)+3); a = np.cumsum(ln)+e0-ln[0]*rng.random(); lo, hi = np.maximum(a-ln, e0), np.minimum(a, e1); q = (hi-lo > .3) & (rng.random(len(ln)) > .07); lo, hi = lo[q], hi[q]; x, y = g2l((lo+hi)/2, np.full(len(lo), t+w/2)); m = len(x); blocks(P, np.c_[x, y, np.full(m, z)-.16+rng.normal(0, .008, m)], np.tile(AX.T, (m, 1, 1)), np.c_[hi-lo-.03, np.full(m, w-.03), np.full(m, .34)], mix(LS, LSL, rng.random((m, 1)))*np.exp(rng.normal(0, .09, (m, 1)))); t += w
TEMPLE = ((112, 222, -34, 14), (-190, -138, -424, -372))                     # floors of the two pyramid temples: east from, to, north from, to
def walls():
    """Remains whose places are known: the two pyramid temples and causeways, enclosure walls of field stone (plans simplified)."""
    W = [(-189, N0, -138, N0, 4.4, 3.2, .85) for N0 in (-424, -372)]+[(-138, -424, -138, -404, 4.2, 3.2, .8), (-138, -392, -138, -372, 4.2, 3.2, .8), (-170, -424, -170, -404, 3.6, 2.4, .7), (-170, -392, -170, -372, 3.6, 2.4, .7), (-155, -410, -141, -410, 3.1, 2.2, .6), (-155, -386, -141, -386, 3.1, 2.2, .6)]
    W += [(112, q, 222, q, 5.6, 3.6, .85) for q in (-34, 14)]+[(222, -34, 222, -14, 5., 3.4, .8), (222, -4, 222, 14, 5., 3.4, .8)]+[(e, a, e, b, 4.4, 2.6, .65) for e, a, b in ((128, -34, -16), (128, -6, 14), (146, -34, -12), (166, -8, 14), (190, -34, -14), (206, -6, 14))]
    W += [(-136, -401.5, 210, -401.5, .9, 1.3, .55), (-136, -394.5, 210, -394.5, .9, 1.3, .5), (222, -14, 640, -112, 1.0, 1.6, .5), (222, -7, 640, -105, 1.0, 1.6, .5)]
    return W+[(-375, -532, -200, -532, 1.7, 1.5, .6), (-375, -532, -375, -330, 1.7, 1.5, .6), (-375, -330, -180, -330, 1.8, 1.5, .65), (-200, -532, -200, -470, 1.6, 1.5, .4), (-135, -145, 125, -145, 1.6, 2., .5), (-135, -145, -135, 128, 1.8, 2., .6), (-135, 128, 130, 128, 1.6, 1.8, .5)]
def build(S):
    if not os.path.exists(DATA): pack_data()
    D = np.load(DATA); rng = np.random.default_rng(21); Zg = ground(); bp, bi, bh = D['bp'], D['bi'], D['bh']; rp, ri, rk = D['rp'], D['ri'], D['rk']; roads = [rp[ri[i]:ri[i+1]] for i in range(len(rk))]; flat = lambda c, st: np.stack(g2l(*dens(c, st).T), -1)
    near_ = prune([flat(c, 3.) for c, q in zip(roads, rk) if q and near_plateau(c) and len(c) > 1]); asph = [flat(c, 6.) for c, q in zip(roads, rk) if q and len(c) > 1 and not near_plateau(c)]+near_; asph = [c for c in asph if len(c) > 1]
    st = 2.; bx, by = np.arange(-1500, 1501, st), np.arange(YG-900, YG+2901, st); near_m = near_
    dr = Field(bx[0], by[0], st, raster_lines(bx[0], by[0], st, (len(by), len(bx)), near_m)); QU, SH_, SP = fit_places(lambda e, n: dr(*g2l(e, n)))
    def survey(x, y):
        E, N = l2g(x, y); op = 1-ss(np.maximum.reduce([(E-560)/150, (N-560)/120, (-E-1300)/300]), 0, 1); z = Zg(E.ravel(), N.ravel()).reshape(E.shape)+op*(.85*fbm(x/118, y/103, 4, 602)+.30*fbm(x/29, y/26, 4, 604)); return plat(E, N, z).astype(np.float32), op.astype(np.float32), E, N
    # height of the road bed: the survey smoothed along the roads only, so that it is level across and steady along
    X, Y = np.meshgrid(bx, by); zs, _, _, _ = survey(X, Y); m = (dr.H < 7).astype(np.float32); bed = Field(bx[0], by[0], st, gaussian_filter(zs*m, 9)/np.maximum(gaussian_filter(m, 9), 1e-4)); del X, Y, m, zs
    pp = [c for c in (flat(c, 2.) for c, q in zip(roads, rk) if q == 0 and near_plateau(c) and len(c) > 1) if len(c) > 12]; pp.sort(key=len, reverse=True); occ = []; paths = []
    for c in pp:                                                             # mapped foot paths; where two would cross, the shorter one stops short, so no crossing is drawn
        k = np.ones(len(c), bool) if not occ else cKD(np.concatenate(occ)).query(c)[0] > 12; k &= dr(c[:, 0], c[:, 1]) > 6; e = np.flatnonzero(np.diff(np.r_[0, k.astype(int), 0])); L = [(b-a, a, b) for a, b in zip(e[::2], e[1::2])]
        if L and max(L)[0] > 14: _, a, b = max(L); c = c+3.2*np.stack([fbm(c[:, 0]/38, c[:, 1]/38, 3, 642), fbm(c[:, 0]/38+9, c[:, 1]/38, 3, 643)], -1); paths.append(c[a:b]); occ.append(c[a:b])
    pd = cKD(np.concatenate(paths)); QX = [(q[0], q[1], max(q[2], q[3])/2+6) for q in QU]+[(q[0], q[1], q[3]*.6+3) for q in SP]
    def bad(p): e, n = l2g(p[:, 0], p[:, 1]); return (dr(p[:, 0], p[:, 1]) < 9) | (pd.query(p)[0] < 11) | np.any([np.hypot(e-a, n-b) < r_ for a, b, r_ in QX], 0) | np.any([np.maximum(np.abs(e-v[0]), np.abs(n-v[1])) < v[2]/2+14 for v in list(PYR.values())+[(q[0], q[1], q[2]) for q in QUEENS]], 0)
    ruts = tracks(np.random.default_rng(5), bad); print('roads', len(near_), 'paths', len(paths), 'tracks', len(ruts))
    def height(x0, y0, sh, st):
        """Ground with its rock, diggings, heaps, roads and ruts. Also returns the maps that the colours are made from."""
        X, Y = np.meshgrid(x0+np.arange(sh[1])*st, y0+np.arange(sh[0])*st); z0, op, E, N = survey(X, Y); M = dict(op=op); fine = st <= 1.01
        dk = np.full(sh, 1e3, np.float32)
        for e, n, b, *_ in list(PYR.values())+[(q[0], q[1], q[2]) for q in QUEENS]: dk = np.minimum(dk, np.maximum(np.abs(E-e), np.abs(N-n))-b/2)
        M['dk'] = dk; gy, gx = np.gradient(gaussian_filter(z0, 6/st), st); sl = np.hypot(gx, gy); expo = ss(.62*fbm(X/150, Y/130, 4, 607)+.42*fbm(X/47, Y/41, 4, 608)+.9*(sl-.06), .03, .24)*op*ss(dk, 3, 22); M['expo'] = expo
        w0 = 2.2*fbm(X/11, Y/11, 4, 603)+8*fbm(X/52, Y/44, 3, 604); c, s = np.cos(.66), np.sin(.66); U, V = X*c+Y*s+w0, -X*s+Y*c+w0*.6; dip = .050*U-.012*V+.8*fbm(X/190, Y/190, 2, 606)+1.15*fbm(X/74, Y/63, 3, 636); rock = z0.copy(); crack = np.zeros(sh, np.float32)
        if fine:
            U2, V2 = U+15*fbm(X/75, Y/68, 3, 602), V+15*fbm(X/66, Y/77, 3, 598); i1, d1 = joints(U2, V2, 17., 9.5, 11); i2, d2 = joints(U2, V2, 3.6, 2.1, 12); br = ss(fbm(X/19, Y/16, 4, 616), .10, .34); on = ss(fbm(X/9, Y/11, 3, 605), -.05, .22); jit = .13*(i1-.5)+(.02+.34*br)*(i2-.5)+.10*fbm(X/6, Y/6, 3, 601); rock = beds(z0-dip+jit+.30*fbm(X/8, Y/7, 4, 637), .045 if st < .51 else .16)+dip-.55*jit; crack = np.maximum((.45*on+.55*br)*(1-ss(d1, .0, .10+st*.4)), br*.6*(1-ss(d2, 0, .08+st*.4))); rock -= .11*crack+.05*np.abs(fbm(X/1.3, Y/1.3, 4, 612))+.03*(i2-.5)*br-.10*fbm(X/5, Y/5, 3, 617)
        sand = z0-.16*expo+.42*(1-expo)+.75*fbm(X/24, Y/19, 5, 609)+.16*fbm(X/6, Y/7, 3, 600)+(.035*fbm(X/3.1, Y/3.1, 4, 611)+.012*fbm(X/.8, Y/.8, 3, 613) if st < 1.1 else 0); face = np.zeros(sh, np.float32); floor = np.zeros(sh, np.float32)
        if fine: sand += .90*ss(.66*fbm(X/52, Y/43, 3, 638)+.40*fbm(X/21, Y/18, 2, 639), -.20, .30)      # sand blown over parts of every ledge, so that none runs on unbroken
        if fine:
            for e, n, a, b, dp, *oa in QU+[q for q in SH_]:                       # sawn down with upright faces; big ones have floors at several levels
                big = a > 5; R_ = max(a, b)/2+(9 if big else 4); q = (np.abs(E-e) < R_) & (np.abs(N-n) < R_)
                if not q.any(): continue
                u, v = E[q]-e, N[q]-n
                if big: i3, _ = joints(u+90, v+90, 7.5, 5.2, int(a*7)); w4 = 7*fbm(u/21, v/21+a, 3, 618); jag = 3.4*(i3-.5)+w4; ins = np.minimum(a/2-np.abs(u+jag), b/2-np.abs(v+jag*.8-w4*.4)); op_ = ss((u*np.cos(oa[0])+v*np.sin(oa[0]))/(.5*min(a, b)), -.1, 1.05); lv = np.floor(i3*3.2)/3*dp*.45*(ins < min(a, b)*.16); dd = (dp-lv)*(1-op_)
                else: ins = np.minimum(a/2-np.abs(u), b/2-np.abs(v)); dd = dp
                k = ss(ins, -.10, .16); rock[q] -= k*dd; fl = z0[q]-dd+(.30+.55*fbm(u/7, v/7, 4, 614)+1.1*np.exp(-np.maximum(ins, 0)/1.7)*np.clip(.5+1.6*fbm(u/6, v/6, 3, 619), 0, 1.3) if big else .15); sand[q] = np.where(ins > 0, np.minimum(sand[q], fl), sand[q]-.35*np.exp(np.minimum(ins, 0)/1.5)); face[q] = np.maximum(face[q], np.exp(-np.abs(ins)/1.2)); floor[q] = np.maximum(floor[q], (ins > 0)*1.)
        z = np.maximum(rock, sand); rk_ = ss(rock-sand, -.03, .07) if fine else expo*.6; M['crack'] = crack*rk_; M['floor'] = floor
        if len(SP) and st < 5: hz = spoil(E, N, SP)+z0; k = ss(hz-z, -.05, .10); z = np.maximum(z, hz); rk_ = rk_*(1-k); M['spoil'] = k
        else: M['spoil'] = np.zeros(sh, np.float32)
        ap = np.exp(-np.maximum(dk, 0)/7.)*(dk > -3)*np.clip(.55+1.3*fbm(X/11, Y/11, 4, 615), 0, 1.4); z = z+1.5*ap*ss(dk, -3, 0); rk_ = rk_*(1-np.clip(ap*1.6, 0, 1)); M['apron'] = ap
        d = dr(X, Y) if st >= 2 else raster_lines(x0, y0, st, sh, near_); wob = .22*fbm(X/2.3, Y/2.3, 3, 620)+.12*fbm(X/11, Y/11, 2, 621); d = d+wob; k = 1-ss(d, 3.7, 7.6); z = mix(z, bed(X, Y)+.07-.018*np.minimum(d, 3.6)-.10*ss(d, 3.4, 3.75), k); rk_ = rk_*(1-ss(k, .1, .6)); M['crack'] = M['crack']*(1-ss(k, .1, .6)); M['tar'] = 1-ss(d, 3.15, 3.55); M['road'] = d
        dp = raster_lines(x0, y0, st, sh, paths)+.35*fbm(X/3.7, Y/3.7, 3, 622); de = raster_lines(x0, y0, st, sh, ruts)+.10*fbm(X/6, Y/6, 2, 623); wr = np.clip(.65+1.2*fbm(X/26, Y/26, 3, 624), 0, 1); M['path'] = .85*(1-ss(dp, .7, 2.6)); M['rut'] = (np.exp(-((de-.78)/.17)**2)*wr).astype(np.float32); M['lane'] = .55*(1-ss(de, .9, 1.9))*wr
        if st < .5: free = 1-rk_; z -= free*(.055*M['rut']-.035*(np.exp(-((de-.44)/.10)**2)+np.exp(-((de-1.14)/.10)**2))*wr)+free*.05*M['path']
        M['rock'] = rk_.astype(np.float32); M['z0'] = z0; return z.astype(np.float32), M, X, Y, E, N
    for n_, s in (('sand', 'sandy_gravel'), ('ripple', 'aerial_beach_01'), ('ledge', 'rock_boulder_dry'), ('pan', 'gravelly_sand'), ('dry', 'rock_boulder_dry')): texprep.add(S, n_, s)
    S.mat('desert', 'terrain', 1, 'sand_c', 'sand_h', 2.6, .10, *texprep.to('sandy_gravel', (.455, .345, .220)), 'ripple_c', 'ripple_h', 15, .20, *texprep.to('aerial_beach_01', (.470, .340, .208)), 'ledge_c', 'ledge_h', 4.6, .42, *texprep.to('rock_boulder_dry', (.530, .432, .312)), 'pan_c', 'pan_h', 3.3, .16, *texprep.to('gravelly_sand', (.450, .360, .252)), 1.0, 1.5, 5, .55, .38); S.mat('leaf', 'leaf', .55, .5, .04); S.mat('bark', 'vcol', .9, .01); S.mat('lime', 'brick', 'dry_c', 'dry_h', 2.6, .05, .75, .92, .015); S.mat('town', 'city'); S.mat('car', 'vcol', .25, .05); S.mat('hearts', 'vcol', .95, 0.)
    def paint(M, X, Y, E, N, z, st):
        n1 = fbm(X/85, Y/85, 5, 630); n2 = fbm(X/13, Y/13, 4, 631); n3 = fbm(X/3.3, Y/3.3, 3, 632); rk = M['rock']; dk = M['dk']; chip = np.clip((1-ss(dk, 6, 74+60*n1))*np.clip(.74+1.4*n2+.8*n1, 0, 1)+M['apron'], 0, 1); hol = ss(gaussian_filter(M['z0'], 14/st)-M['z0'], .0, .30) if st < 5 else 0*n1; stony = np.clip(.75*ss(n1+.55*n2, .02, .30)+.9*chip+M['spoil']+.45*M['floor']+.35*M['expo'], 0, 1); rip = ss(hol+.5*n1-.3*n2, .42, .80)*(1-stony)*(1-M['lane'])*.9; sand = np.clip(1-rip-stony, .06, 1)
        W = np.stack([sand*(1-rk), rip*(1-rk), rk, stony*(1-rk)], -1); W /= W.sum(-1, keepdims=True); t = np.ones(X.shape+(3,), np.float32)*(1+.16*n1+.12*n2+.07*n3)[..., None]; t *= mix(np.ones(3), np.array([1.05, .97, .88]), ss(fbm(X/210, Y/160, 4, 633), -.15, .25)[..., None]*(1-rk[..., None]))
        t = mix(t, np.array([1.46, 1.64, 1.94])*(1+.12*n2+.08*n3)[..., None], (np.clip(.95*chip+.30*M['spoil']+.35*M['floor'], 0, .92)*(1-rk))[..., None])                                             # pale limestone waste round the monuments and on the heaps
        t *= (1+(.20*np.maximum(M['path'], M['lane'])+.16*M['rut'])*(1-rk))[..., None]; band = fbm(z/.55, X/160, 3, 634); t = mix(t, (1+.30*band+.18*n3+.14*n1)[..., None]*mix(np.ones(3), np.array([1.06, .98, .86]), ss(n2, -.1, .3)[..., None]), (rk*.85)[..., None]); t *= (1-.42*M['crack'])[..., None]
        gd = 1-M['op']; t = mix(t, np.array([.56, .57, .60])*(1+.35*n2+.2*n3)[..., None], (gd*.85)[..., None]); tar = M['tar']; from wall_land import b2; return np.clip(W*255, 0, 255).astype(np.uint8), np.dstack([b2(np.clip(t, .1, 1.95)), np.clip(255*(1-tar), 0, 255).astype(np.uint8)])
    # ---- four nested ground tiles. Along its rim each takes on the height, layers and colour of the next coarser one, over 40 m
    G = []; T_ = [('g_far', -9000, 9000, 3500, 13200, 30., 10.), ('g_mid', -1500, 1500, YG-900, YG+2900, 4., 2.), ('g_near', -560, 640, YG-20, YG+1160, 1., 1.), ('g_fine', -250, 400, YG+50, YG+760, .25, .25)]
    for q, (name, x0, x1, y0, y1, st, mt) in enumerate(T_):
        sh = lambda s: (int(round((y1-y0)/s))+1, int(round((x1-x0)/s))+1); z, M, X, Y, E, N = height(x0, y0, sh(st), st); mx = (X, Y)
        if mt != st: zm, M, X, Y, E, N = height(x0, y0, sh(mt), mt)
        else: zm = z
        if q < 2: M['tar'] = 1-ss(raster_lines(x0, y0, mt, sh(mt), asph), 3.2-mt*.2, 3.6+mt*.6)*1. if q == 1 else M['tar']*0
        W, T = paint(M, X, Y, E, N, zm, mt); rim = lambda X, Y: np.minimum(np.minimum(X-x0, x1-X), np.minimum(Y-y0, y1-Y))
        if q:
            g = G[-1]; k = ss(rim(*mx), g[6]*.5, 40 if q > 1 else 120); z = mix(Field(g[1], g[2], g[6], g[3])(*mx)+.012, z, k); k = ss(rim(X, Y), 0, 40)[..., None]; W = mix(np.dstack([Field(g[1], g[2], g[7], g[4][..., i].astype(np.float32))(X, Y) for i in range(4)]), W, k); T = mix(np.dstack([Field(g[1], g[2], g[7], g[5][..., i].astype(np.float32))(X, Y) for i in range(4)]), T, k)
        G.append([name, x0, y0, z.astype(np.float32), np.clip(W, 0, 255).astype(np.uint8), np.clip(T, 0, 255).astype(np.uint8), st, mt, x1, y1, M if q == 3 else None]); print(name, z.shape, z.min(), z.max(), flush=True)
    F_ = [Field(g[1], g[2], g[6], g[3].copy()) for g in G]
    def gz(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float); o = F_[0](x, y)
        for f, m in ((F_[1], 10), (F_[2], 3), (F_[3], 1)): o = np.where(f.inside(x, y, m), f(x, y), o)
        return o
    for a in range(3):                                                       # the coarse ground dips under the finer one, two of its cells inside the rim
        g, h = G[a], G[a+1]; xs, ys = g[1]+np.arange(g[3].shape[1])*g[6], g[2]+np.arange(g[3].shape[0])*g[6]; m = 2*g[6]; g[3][np.ix_((ys > h[2]+m) & (ys < h[9]-m), (xs > h[1]+m) & (xs < h[8]-m))] -= 14 if a == 0 else 9
    for g in G: S.terrain(g[0], g[1], g[2], g[6], g[3], 'desert', g[4], g[5], g[1], g[2], g[7])
    # ---- stone shapes
    dims = dict(limeA=(1.05, 1.1, .95), limeB=(1.75, 1.15, .95), limeC=(2.75, 1.2, .95)); wh = lambda V: srgb8(np.full((len(V), 3), .92))
    for k, (kd, d) in enumerate(dims.items()):
        for i in range(8): V, F = block(200+k*20+i, d, .020+.003*i, (4+3*k, 3, 4), .022+.003*i, 1+(i > 2)+(i > 5), .10+.045*i, True, .8); S.proto('%s%d' % (kd, i), [(V, F, wh(V), 'lime', False)])
    for i in range(14): V, F = rockmesh(i); S.proto('rock%d' % i, [(V, F, wh(V), 'lime', False)])
    for i in range(8): V, F = rockmesh(40+i, 1); S.proto('chip%d' % i, [(V, F, wh(V), 'lime', False)])
    P = Pile(); cores = []
    for k, (e, n, b, H0, H, z0) in PYR.items(): t, zc = pyramid(P, rng, e, n, b, H0, H, z0, 700+len(k), k, cores); print(k, 'blocks', t, 'courses', len(zc)-1, flush=True)
    for i, (e, n, b, H, st) in enumerate(QUEENS): t, _ = pyramid(P, rng, e, n, b, H*1.04 if not st else H, H, 71.3, 740+i, 'step' if st else 'queen', cores); print('small', t)
    # ---- tombs, temples and enclosure walls
    tomb = []; town = []; low = []
    for i in range(len(bh)):
        c = bp[bi[i]:bi[i+1]]; c = c[:-1] if np.allclose(c[0], c[-1]) else c
        if len(c) < 3: continue
        m = c.mean(0); ar = abs(.5*(np.dot(c[:, 0], np.roll(c[:, 1], 1))-np.dot(c[:, 1], np.roll(c[:, 0], 1))))
        if -470 < m[0] < 780 and -470 < m[1] < 720 and not (m[0] > 560 and m[1] < 30):
            if 14 < ar < 5200 and not (-160 < m[0] < 60 and -500 < m[1] < -330):
                if ar < 1500: tomb.append((c, ar))
                else: low += [(*c[j], *c[(j+1) % len(c)], 1.6, 1.6, .55) for j in range(len(c)) if np.hypot(*(c[j]-c[(j+1) % len(c)])) > 3]
        elif m[0] > 860 or m[1] > 760 or (m[0] < -1250) or (m[0] > 620 and m[1] < 20):
            if ar > 25: town.append((c, ar, bh[i], m))
    nm_ = len(town); more_, free_ = infill(town, roads, rk, np.random.default_rng(31)); town += more_; print('tombs', len(tomb), 'town', nm_, 'and made up', len(town)-nm_, flush=True); tV, tQ, tC = tombs(P, rng, tomb, gz); megaliths(P, rng, gz, walls()+low)
    for t in TEMPLE: x, y = g2l(np.linspace(t[0], t[1], 9), np.linspace(t[2], t[3], 9)); slabs(P, rng, gz, *(t[0], t[2], t[1], t[3]), float(np.median(gz(x, y)))+.10)
    # ---- kerbs of low stones along the tar, some missing or sunk
    n_ = 0
    for c in near_:
        p = np.stack([np.interp(q := np.arange(0, (L_ := np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))])[-1], 1.02), L_, c[:, i]) for i in (0, 1)], -1)
        if len(p) < 4: continue
        t = nrm3(np.gradient(p, axis=0)); o = np.c_[t[:, 1], -t[:, 0]]
        for sd in (-1, 1): a = p+o*sd*3.62; k = (dr(a[:, 0], a[:, 1]) > 2.4) & (fbm(a[:, 0]/14, a[:, 1]/14+sd*9, 3, 798) > -.10) & (rng.random(len(a)) > .05) & (np.abs(a[:, 0]) < 900); a, t_, o_ = a[k], t[k], o[k]; m = len(a); r = rng.normal(0, .012, m)[:, None]; A = np.stack([np.c_[t_+o_*r, 0*r], np.c_[-(o_-t_*r), 0*r], np.tile(UP_, (m, 1))], -1); P.add('limeC', np.c_[a, bed(a[:, 0], a[:, 1])+.035+rng.normal(0, .012, m)], A, np.c_[np.full(m, .98), np.full(m, .22), np.full(m, .24)], stone_tint(rng, m, .3+.4*rng.random(m))); n_ += m
    print('kerb stones', n_)
    # ---- loose stone: thick aprons at the bases, fallen blocks under the rock steps, stones and chips over the open ground
    gzr = lambda E, N: np.c_[g2l(E, N)[0], g2l(E, N)[1], gz(*g2l(E, N))]
    for (e, n, b, *_), cnt in zip(list(PYR.values())+[(q[0], q[1], q[2]) for q in QUEENS], (16000, 30000, 30000, 14000, 14000, 14000)): sd = rng.integers(0, 4, cnt); u = rng.uniform(-b/2-5, b/2+5, cnt); d = rng.gamma(1.2, 4.0, cnt)-.8; k = fbm(u/9+sd*13, d/7, 3, 770)+.12*rng.standard_normal(cnt) > -.16; sd, u, d = sd[k], u[k], d[k]; o = np.array([(0, -1), (1, 0), (0, 1), (-1, 0)])[sd]; a = np.c_[-o[:, 1], o[:, 0]]; p = np.array([e, n])+a*u[:, None]+o*(b/2+d)[:, None]; rubble(P, rng, gzr(p[:, 0], p[:, 1]), np.clip(rng.lognormal(np.log(.20), .68, len(u)), .05, 1.5), stone_tint(rng, len(u), .4+.6*rng.random(len(u))))
    g = G[3]; M = g[10]; H_ = g[3]; st = g[6]; gy, gx = np.gradient(gaussian_filter(H_, 1.), st); sl = np.hypot(gx, gy); cand = np.flatnonzero((sl > .75).ravel() & (M['road'] > 6).ravel()); r_ = rng.choice(cand, min(26000, len(cand)), False); j, i = np.unravel_index(r_, sl.shape); dn = -np.c_[gx[j, i], gy[j, i]]/sl[j, i][:, None]; p = np.c_[g[1]+i*st, g[2]+j*st]+dn*rng.gamma(1.4, .75, len(i))[:, None]; s = np.clip(rng.lognormal(np.log(.30), .62, len(i)), .08, 1.7); hp = rng.choice(c_, min(60000, len(c_)), False) if len(c_ := np.flatnonzero((M['spoil'] > .5).ravel())) else c_; hj, hi = np.unravel_index(hp, sl.shape); hx, hy = g[1]+(hi+rng.random(len(hi)))*st, g[2]+(hj+rng.random(len(hi)))*st; rubble(P, rng, np.c_[hx, hy, gz(hx, hy)], np.clip(rng.lognormal(np.log(.17), .62, len(hx)), .05, 1.1), stone_tint(rng, len(hx), .15+.8*rng.random(len(hx)))); big = s > .42; T0 = stone_tint(rng, len(i), .2+.7*rng.random(len(i))); z = np.c_[p, gz(p[:, 0], p[:, 1])]; rubble(P, rng, z[~big], s[~big], T0[~big]); b_ = z[big]; m = len(b_); q = rng.uniform(0, 6.28, m); ti = rng.normal(0, .22, (m, 2)); up = nrm3(np.c_[ti, np.ones(m)]); a = nrm3(np.cross(np.c_[-np.sin(q), np.cos(q), 0*q], up)); blocks(P, b_+[0, 0, .12], np.stack([a, np.cross(up, a), up], -1), s[big][:, None]*np.c_[rng.uniform(1., 2.2, m), rng.uniform(.8, 1.3, m), rng.uniform(.5, .9, m)], T0[big])
    cam = np.array([(0, 4040), (0, 4190), (0, 4320), (0, 4450), (0, 4560), (-3, 4700)], float); n = 9000000; tot = 0
    for part in range(6):                                                    # chips and stones, thick on heaps, aprons and in hollows, none on rock faces or tar
        x, y = rng.uniform(-245, 395, n//6), rng.uniform(YG+55, YG+755, n//6); i, j = ((x-g[1])/st).astype(int), ((y-g[2])/st).astype(int); dist = np.sqrt(np.min([(x-c[0])**2+(y-c[1])**2*(y > c[1]+40)+1e9*(y <= c[1]+40) for c in cam], 0)+95**2); w = g[4][j, i].astype(float)/255; den = np.clip(.10+.75*w[:, 3]*(.45+1.1*np.maximum(fbm(x/5, y/5, 3, 780)+.15, 0))+.35*M['floor'][j, i]+.8*M['spoil'][j, i]-.35*w[:, 1], 0, 1)*(M['tar'][j, i] < .05)*(1-.7*M['lane'][j, i])*(1-.8*M['path'][j, i])*(1-.75*w[:, 2])*np.clip(1.25-dist/330, .06, 1); k = rng.random(n//6) < den; x, y = x[k], y[k]; s = np.clip(rng.lognormal(np.log(.085), .62, len(x)), .035, .9); rubble(P, rng, np.c_[x, y, gz(x, y)], s, stone_tint(rng, len(x), .15+.85*rng.random(len(x)))*mix(1., .82, rng.random((len(x), 1))), 'chip'); tot += len(x)
    print('chips', tot, flush=True); n = 420000; E = rng.uniform(-760, 520, n); N = rng.uniform(-960, 160, n); x, y = g2l(E, N); k = ~F_[3].inside(x, y) & (fbm(x/70, y/70, 4, 780)+.6*fbm(x/11, y/11, 4, 784)+.18*rng.standard_normal(n) > .16) & (dr(x, y) > 4.5); rubble(P, rng, np.c_[x[k], y[k], gz(x[k], y[k])], np.clip(rng.lognormal(np.log(.16), .7, k.sum()), .06, 1.5), stone_tint(rng, k.sum()))
    n = P.flush(S, dict(limeA=8, limeB=8, limeC=8, rock=14, chip=8), 'giza', rng); print('stones and blocks', n, flush=True)
    # ---- town, its streets, cars and trees
    V, Fq, C = houses(town, gz, np.random.default_rng(8), np.array([0, 4400.])); S.mesh('town', V, Fq, srgb8(C), 'town'); print('town faces', len(Fq), flush=True); V = []; Fq = []; C = []; rc = np.random.default_rng(9)
    for c, q in zip(roads, rk):
        if q == 0 or len(c) < 2: continue
        p = flat(c, 5.8); t = np.gradient(p, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; pl = near_plateau(c)
        for i in np.where((rc.random(len(p)) < (.012 if pl else .34)) & (np.abs(p[:, 0]) < 2600) & (p[:, 1] < YG+2800))[0]:
            sd = rc.choice([-1, 1]); a = p[i]+np.array([t[i, 1], -t[i, 0]])*sd*(1.5 if pl else 2.7)+t[i]*rc.uniform(-1, 1); carmesh(V, Fq, C, a, t[i]*sd, float(bed(a[0], a[1]) if pl else gz(a[0], a[1]))+.06, rc, pl and rc.random() < .35)
    S.mesh('cars', np.array(V), np.array(Fq), srgb8(np.array(C)), 'car'); print('car faces', len(Fq))
    import plants; n = 420000; E = rng.uniform(-4200, 3600, n); N = rng.uniform(-3000, 5600, n); x, y = g2l(E, N); g_ = fbm(x/310, y/310, 4, 850)+.45*fbm(x/45, y/45, 4, 851); golf = 1-ss(np.hypot((E-560)/420, (N-1050)/330), .75, 1.); k = ((E > 830) | (N > 800)) & (y > YG-700) & free_(E, N) & (rng.random(n) < .10+.9*ss(g_, .06, .28)+golf*.35); x, y = x[k], y[k]; print('town trees', len(x)); v = rng.choice(6, len(x), p=(.14, .13, .13, .2, .2, .2))
    for i in range(6): j = v == i; m = j.sum(); S.proto('gtree%d' % i, palm(120+i) if i < 3 else plants.oak(np.random.default_rng(90+i), 2)); S.inst('gtree%d' % i, 'gt%d' % i, np.c_[x[j], y[j], gz(x[j], y[j])], rng.uniform(0, 6.28, m), rng.uniform(.8, 1.35, m)*(1 if i < 3 else 1.35), (np.ones(3) if i < 3 else np.array([.52, .60, .62]))*np.exp(rng.normal(0, .2, (m, 1))))
    V = rings(cores); C = np.repeat(LSD[None]*.8, len(V), 0)*(1+.4*fbm(V[:, 0]/2, V[:, 1]/2+V[:, 2], 3, 790))[:, None]; S.mesh('hearts', np.r_[V, tV], np.r_[quad_faces(len(V)//4), tQ+len(V)], srgb8(np.clip(np.r_[C, tC], 0, 1)), 'hearts')
def cKD(p):
    from scipy.spatial import cKDTree; return cKDTree(p)
def infill(town, roads, rk, rng):
    """Made up houses wall to wall along the mapped streets, only where no mapped building stands"""
    import cv2; d = 2.; e0, n0 = -5600., -3100.; sh = (int(10400/d), int(9200/d)); occ = np.zeros(sh, np.uint8); px = lambda c: np.round((np.asarray(c)-[e0, n0])/d).astype(np.int32)
    for c, *_ in town: cv2.fillPoly(occ, [px(c)], 1)
    for c, k in zip(roads, rk): cv2.polylines(occ, [px(c)[:, None]], False, 1, 4 if k < 2 else 6)
    out = []
    for c, k in zip(roads, rk):
        if len(c) < 2: continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; at = lambda q: np.stack([np.interp(q, s, c[:, i]) for i in (0, 1)], -1)
        for sd in (-1, 1):
            q = rng.uniform(0, 4); setb = 6.2 if k == 2 else 4.4
            while q < s[-1]-5:
                w = rng.uniform(7.5, 15); m0 = at(np.array([q, min(q+w, s[-1])])); t = m0[1]-m0[0]; l = np.hypot(*t); q += w+(rng.random() < .07)*rng.uniform(1.5, 6)
                if l < 5: continue
                t = t/l; o = np.array([t[1], -t[0]])*sd; off = setb+rng.uniform(0, .6)*(rng.random() < .4)
                for row in range(4):
                    dp = rng.uniform(9, 15); r = np.array([m0[0]+o*off, m0[1]+o*off, m0[1]+o*(off+dp), m0[0]+o*(off+dp)]); m = r.mean(0); off += dp+(rng.uniform(1.2, 4.) if row % 2 else .02)
                    if not (m[0] > 880 or m[1] > 780 or m[0] < -1300) or not (6 < (m[0]-e0)/d < sh[1]-8 and 6 < (m[1]-n0)/d < sh[0]-8): break
                    T = np.zeros((14, 14), np.uint8); c0 = px(m)-7; cv2.fillPoly(T, [px(m+(r-m)*.86)-c0], 1); Z = occ[c0[1]:c0[1]+14, c0[0]:c0[0]+14]
                    if Z.shape != T.shape or (Z & T).any() or rng.random() > .94: break
                    cv2.fillPoly(occ, [px(m+(r-m)*.90)], 1); out.append((r if sd > 0 else r[::-1], l*dp, 0., m))
    return out, lambda e, n: occ[np.clip(((np.asarray(n)-n0)/d).astype(int), 0, sh[0]-1), np.clip(((np.asarray(e)-e0)/d).astype(int), 0, sh[1]-1)] == 0
def near_plateau(c): return (c[:, 0].min() < 780) and (c[:, 0].max() > -1300) and (c[:, 1].min() < 700) and (c[:, 1].max() > -1700)
def dens(c, st): d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; d = d+np.arange(len(d))*1e-6; q = np.linspace(0, d[-1], max(2, int(d[-1]/st)+1)); return np.stack([np.interp(q, d, c[:, i]) for i in (0, 1)], -1)
