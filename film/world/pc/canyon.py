"""Grand Canyon from the survey, the river, junipers and scrub, the ocean before it and the dark desert after it. Frame: P.A_CANYON; 1 unit = 3.6 real metres."""
from pcio import *
from gen import fbm, ss
import get_tex as gt, plants, zstandard, cv2, time
SC = 3.6
def unpack(b, sh, st, wide=False):
    r = np.frombuffer(zstandard.ZstdDecompressor().decompress(b.tobytes()), np.uint8).reshape(2, -1, sh[1]); d = ((r[0].astype(np.uint16) << 8) | r[1]).view(np.int16) if r.shape[1] == sh[0] else None; return np.cumsum(np.cumsum(d.astype(np.int32), 1), 0).astype(np.float32)*st
WARM = np.stack([srgb8(np.repeat((lin(np.arange(256.))*w)[:, None], 3, 1))[:, 0] for w in (1.42, 1.0, .64)], -1)          # the light was taken out as neutral grey: this puts the mean colour of the sunlit rock back
def lift(c, s):
    """Takes what is left of the photograph's own shadows out: patches much darker than their surroundings are raised, their colour kept"""
    f = c.astype(np.float32)+1; l = f.mean(-1); sm = cv2.resize(cv2.GaussianBlur(l, (0, 0), 2.5), None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA); w = cv2.resize(cv2.GaussianBlur(sm, (0, 0), s/8), l.shape[::-1], interpolation=cv2.INTER_LINEAR); b = cv2.GaussianBlur(l, (0, 0), 3.); q = b/w; t = np.where(q < .92, .92-(.92-q)*.15, q); m = cv2.GaussianBlur(t/q, (0, 0), 1.2); d = l/b; m = m*np.where(d < .8, (.8-(.8-d)*.4)/d, 1); f3 = cv2.resize(cv2.GaussianBlur(cv2.resize(f, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), (0, 0), s/8), l.shape[::-1], interpolation=cv2.INTER_LINEAR); cool = f[..., 2]/f[..., 0]-f3[..., 2]/f3[..., 0]; g = cv2.GaussianBlur(np.clip((.95-q)/.22, 0, 1)*np.clip(cool/.05+.3, 0, 1), (0, 0), 2.)[..., None]; out = f*m[..., None]; lo = out.mean(-1, keepdims=True); return np.clip(out*(1-g)+f3/f3.mean(-1, keepdims=True)*lo*g, 0, 255).astype(np.uint8)
def load():
    z = np.load(DATA+'/canyon.npz'); o = {}
    for k, s, q in (('h1', 's1', .1), ('h4', 's4', .1), ('hf', 'sf', .5)): o[k] = unpack(z[k], z[s], q)/SC
    for k, s in (('1', 's1'), ('4', 's4')): o['c'+k] = cv2.cvtColor(cv2.imdecode(z['c'+k], cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB); o['raw'+k] = WARM[o['c'+k], np.arange(3)]; o['c'+k] = WARM[lift(o['c'+k], 130 if k == '1' else 36), np.arange(3)]; o['r'+k] = np.unpackbits(z['r'+k])[:int(np.prod(z[s]))].reshape(z[s]).astype(bool)
    for k in ('core', 'mid', 'far'): o[k] = z[k]
    return o
def bush(seed, lod, col, h=1., open_=0.):
    """Juniper or desert shrub, about 1 high and 1.3 wide: stems from the ground, leaf sprays outside"""
    rng = np.random.default_rng(seed); n = 11; an = np.arange(n)*2.4+rng.uniform(0, .6, n); tl = np.linspace(.15, 1.25, n); d = np.c_[np.cos(an)*np.sin(tl), np.sin(an)*np.sin(tl), np.cos(tl)]; A, B, RA, RB, TP, TD = plants.grow(rng, np.c_[d[:, :2]*.05, np.full(n, -.03)], d, rng.uniform(.42, .60, n), np.full(n, .022), 2, (5, 4), .55, .12); W, F = Mesh(), Mesh(); m = RA > (.004, .012)[lod]; V, f = plants.tubes(A[m], B[m], RA[m], np.maximum(RB[m], .003), 3); W.add(V, f, plants.jitter(rng, m.sum(), (.15, .12, .09), .12, .03, 6)); N = int((1500, 240)[lod]*(1-open_)); i = rng.integers(0, len(TP), N); P_ = TP[i]+rng.normal(0, .05, (N, 3)); P_[:, 2] = np.maximum(P_[:, 2], .03); V, f = plants.leaves(P_, TD[i], (.085, .20)[lod], rng, up=.6, aspect=.9, fold=.2); r = np.linalg.norm(P_, axis=1); F.add(V, f, plants.jitter(rng, N, col, .2, .06, 4)*np.repeat((.5+.65*np.clip(r, 0, 1))[:, None], 4, 0)); return [(W, 'bark', False), (F, 'leaf', False)]
def land(S, D):
    for a, n in (('rk0', 'cliff_side'), ('rk1', 'rock_face_03'), ('soil', 'aerial_rocks_02')): gt.tex(S, a, n)
    S.mat('canyon', 'canyon', SC, .55, 'rk0_c', 'rk0_h', 38, 'rk1_c', 'rk1_h', 9, 'soil_c', 'soil_h', 14); one = np.zeros((2, 2, 4), np.uint8)
    def put(name, H, x0, y0, st, C, riv, cst, low=None):
        H = H.copy()
        if low: a, b, e, f = low; y = y0+np.arange(H.shape[0])*st; x = x0+np.arange(H.shape[1])*st; H[np.ix_((y > e) & (y < f), (x > a) & (x < b))] -= 7
        if riv is not None: k = riv.astype(np.uint8)*255; k = cv2.GaussianBlur(k, (0, 0), 1.1)
        else: k = np.zeros(C.shape[:2], np.uint8)
        S.terrain(name, x0, y0, st, H, 'canyon', one, one, 0, 0, 1); S.line('tcol', S.arr(np.dstack([C, k]), name+'_k'), '%.9g %.9g %.9g' % (x0, y0, cst))
    c, m, f = D['core'], D['mid'], D['far']; h1 = D['h1']; r1 = D['r1']
    k_ = cv2.morphologyEx(r1.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))) > 0; near = cv2.boxFilter(np.where(r1, h1, 0), -1, (81, 81))/np.maximum(cv2.boxFilter(r1.astype(np.float32), -1, (81, 81)), 1e-3); r1 = r1 | (k_ & (h1 < near+1.6/SC)); D['r1'] = r1                    # gaps in the water mask
    if r1.any(): lo = cv2.boxFilter(np.where(r1, h1, 0), -1, (41, 41))/np.maximum(cv2.boxFilter(r1.astype(np.float32), -1, (41, 41)), 1e-3); h1 = np.where(r1, lo, h1)
    put('core', h1, c[0], c[2], 1/SC, D['c1'], r1, 1/SC); put('mid', D['h4'], m[0], m[2], 1., D['c4'], D['r4'], 1., (c[0]+4, c[1]-4, c[2]+4, c[3]-4))
    ic = lin(D['c4'][::6, ::6]).reshape(-1, 3); iz = D['h4'][::6, ::6].ravel(); b = np.arange(-10, 640, 12.); k = np.digitize(iz, b); tab = np.array([ic[k == i].mean(0) if (k == i).sum() > 30 else [np.nan]*3 for i in range(len(b)+1)]); ok = np.isfinite(tab[:, 0]); tab = np.stack([np.interp(np.arange(len(tab)), np.nonzero(ok)[0], tab[ok, i]) for i in range(3)], -1); D['tab'] = (b, tab)
    def colour(H, X, Y): q = np.stack([np.interp(H+4*fbm(X/60, Y/60, 3, 8), b-6, tab[:-1, i]) for i in range(3)], -1)*(1+.35*fbm(X/45, Y/45, 4, 5)[..., None]); return srgb8(q.reshape(-1, 3))[:, :3].reshape(q.shape)
    hf = D['hf']; X, Y = np.meshgrid(f[0]+np.arange(hf.shape[1])*8., f[2]+np.arange(hf.shape[0])*8.); hf = hf.copy(); hf -= 900*ss(-Y+260*fbm(X/700, Y/700, 4, 77), 1900, 2500); put('far', hf, f[0], f[2], 8., colour(hf, X, Y), None, 8., (m[0]+10, m[1]-10, m[2]+10, m[3]-10))
    g = np.arange(-16000, 16001, 80.); X, Y = np.meshgrid(g, g[g > -2700]); base = float(np.median(D['h4'][-300:])); H = base+70*fbm(X/2600, Y/2600, 5, 31)+26*fbm(X/520, Y/520, 4, 32, 1)+150*ss(Y, 5200, 9000)*np.clip(fbm(X/2100, Y/1500, 5, 35, 1)-.45, 0, 1); inside = (abs(X) < 3560) & (Y < 4160); H = np.where(inside, -400, H); H -= 1200*ss(-Y+260*fbm(X/700, Y/700, 4, 77), 1500, 2200); put('far2', H, g[0], Y[0, 0], 80., colour(np.maximum(H, base-30), X, Y), None, 80.)
def scrub(S, D):
    plants.mats(S); rng = np.random.default_rng(4); c = D['core']; C = lin(D['raw1'].astype(np.float32)); L = C.mean(-1).astype(np.float32); bg = cv2.GaussianBlur(L, (0, 0), 9); dark = np.clip(1-L/np.maximum(bg, .01), 0, 1); dark = cv2.GaussianBlur(dark, (0, 0), 1.0); gy, gx = np.gradient(D['h1'], 1/SC); sl = np.hypot(gx, gy); green = C[..., 1] > C[..., 0]*.53; pk = (dark == cv2.dilate(dark, np.ones((5, 5)))) & (dark > .16) & (sl < 1.5) & green & ~D['r1']; j, i = np.nonzero(pk); k = rng.random(len(j)) < .85; j, i = j[k], i[k]; h = D['h1'][j, i]; x, y = c[0]+i/SC, c[2]+j/SC; big = np.clip(dark[j, i]*rng.uniform(.8, 1.25, len(j)), .1, .6); hi = ss(h, 190, 330); r = (1.1+big*(3.+6.5*hi))/SC
    n2 = 420000; x2, y2 = rng.uniform(c[0], c[1], n2), rng.uniform(c[2], c[3], n2); jj, ii = np.minimum(((y2-c[2])*SC).astype(int), pk.shape[0]-1), np.minimum(((x2-c[0])*SC).astype(int), pk.shape[1]-1); k = (sl[jj, ii] < .85) & ~D['r1'][jj, ii] & (fbm(x2/30, y2/30, 3, 9)+.18 > rng.random(n2)*.55); x2, y2, h2 = x2[k], y2[k], D['h1'][jj, ii][k]; r2 = rng.uniform(.45, 1.15, len(x2))/SC
    X = np.r_[x, x2]; Y = np.r_[y, y2]; Z = np.r_[h, h2]; R_ = np.r_[r, r2]; kind = np.r_[np.where(h > 200, 0, 1), np.full(len(x2), 1)]; import path as P_; T = np.array([P_.local(P_.A_CANYON, t)[:2] for t in np.arange(31.6, 34.2, .05)]); d = np.sqrt(((np.c_[X, Y][:, None]-T[None, ::4])**2).sum(-1).min(1)); lod = (d+rng.uniform(-20, 20, len(d)) > 260).astype(int); print('bushes', len(x), len(x2))
    for v in range(2):
        for q in (0, 1):
            for l in (0, 1):
                m = (kind == q) & (lod == l) & (np.arange(len(X)) % 2 == v); nm = 'b%d%d%d' % (q, v, l); S.proto(nm, bush(60+v+10*q, l, ((.052, .062, .028), (.110, .108, .050))[q], open_=.35*q)); n = m.sum(); s = R_[m]*1.55; S.inst(nm, nm, np.c_[X[m], Y[m], Z[m]-.03], rng.uniform(0, 6.28, n), np.c_[s, s, s*rng.uniform(.8, 1.25, n)], np.exp(rng.normal(0, .2, (n, 1)))*np.ones(3))
def ocean(S):
    import waves; from land import sheet
    waves.build(S); S.mat('sea', 'water', .004, .016, .024, 1, 1., 1.); m = Mesh(); sheet(m, -22000, 22000, -24000, 9000, 0, 160., 0., 0); S.mesh('sea', m, 'sea')
if __name__ == '__main__':
    t = time.time(); D = load(); S = Scene('west'); land(S, D); S.save('land'); print('land %.0f s' % (time.time()-t), flush=True); S = Scene('west'); scrub(S, D); S.save('scrub'); S = Scene('west'); ocean(S); S.save('ocean'); join('west', ['land', 'scrub', 'ocean']); S = Scene('sea'); ocean(S); S.save('ocean'); join('sea', ['ocean']); print('%.0f s' % (time.time()-t))
