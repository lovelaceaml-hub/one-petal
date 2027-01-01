"""Turns the land arrays into tracer terrain: hills with four scanned ground layers, far hills, the snow range."""
from wgio import *
from gen import *
import texprep
from scipy.ndimage import gaussian_filter, distance_transform_edt, zoom
def load():
    z = np.load(CACHE+'/wall_land.npz'); return {k: z[k] for k in z}
def b2(v): return np.clip(np.sqrt(np.clip(v, 0, 1.99)/2)*255, 0, 255).astype(np.uint8)          # tint maps are stored as square roots, 1.0 -> 180
def weights(*w): w = np.stack(w, -1).astype(np.float32); w /= np.maximum(w.sum(-1, keepdims=True), 1e-4); return np.clip(w*255, 0, 255).astype(np.uint8)
def crag(X, Y, rk, st):
    """Granite broken by joints into separate blocks of 0.3 to 6 m: steps, tilted tops, open cracks. Returns the change of height and the cracks."""
    wx = fbm(X/14, Y/14, 3, 71)*2.4; c, s = np.cos(.5), np.sin(.5); U, V = X*c+Y*s+wx, (-X*s+Y*c)*1.0+wx*.5; H = np.zeros(X.shape, np.float32); K = np.zeros(X.shape, np.float32)
    for lx, ly, amp, ti, cr, sd in ((7.5, 4.8, 3.0, .28, .55, 72), (2.9, 1.9, 1.15, .30, .30, 73), (1.05, .75, .40, .26, .12, 74)):
        if min(lx, ly) < 2.2*st: break
        i, d, u, v = jblocks(U+sd*31, V+.25*U, lx, ly, sd); t1, t2 = np.modf(i*7.13)[0]-.5, np.modf(i*13.7)[0]-.5; k = 1-ss(d, 0, max(.10*ly, st)); H += amp*(i-.42)+ti*2*(t1*u+t2*v)-cr*k; K = np.maximum(K, k*(.9 if ly > 1.5 else .6))
    return H*rk, K*rk
def finer(L, name):
    """Finer land laid over the 2 m survey land: 'slope' at 1 m, 'near' at 0.3 m under the lens. Same hills, with jointed rock, soil lumps and washed runnels."""
    import scipy.ndimage as nd; x0, x1, y0, y1, st = dict(slope=(-660, 700, 24, 1264, 1.), near=(-132, 268, 24, 564, .4))[name]; x = np.arange(x0, x1+.01, st); y = np.arange(y0, y1+.01, st); X, Y = np.meshgrid(x, y); c = [(Y-L['y'][0])/2, (X-L['x'][0])/2]; g = lambda A, o: nd.map_coordinates(A, c, order=o, mode='nearest').astype(np.float32)
    H = g(L['H'], 3); rk = g(L['rock'], 1); d = g(L['d'], 1); q = ss(d, 5, 11); rk = ss(rk+.30*fbm(X/8, Y/8, 4, 70), .30, .52)*q; dh, cr = crag(X, Y, rk, st); H += dh+(1-rk)*q*(.50*fbm(X/7, Y/7, 5, 75)+.10*fbm(X/1.1, Y/1.1, 3, 76)); return x, y, st, H, rk, d, cr
def maps(x, y, H, rock, d, crack=None):
    """layer weights (stony grass, bare earth, granite, dry leaves) and colour map for a height grid"""
    X, Y = np.meshgrid(x, y); st = x[1]-x[0]; gy, gx = np.gradient(H, st); sl = np.hypot(gx, gy); n1 = fbm(X/60, Y/60, 5, 90); n2 = fbm(X/14, Y/14, 4, 91); n3 = fbm(X/3.1, Y/3.1, 3, 89)
    rk = ss(rock+.18*n2, .40, .60); dirt = ss(n1+.35*n2+.25*n3+.5*(sl-.45), .16, .42)*.9; dirt = np.maximum(dirt, .55*ss(6.5-d, 0, 3)); lit = ss(fbm(X/19, Y/19, 4, 92)+.4*n2+.3*n3, .16, .42)*.55; gr = np.clip(1-dirt-lit*.7, .06, 1)
    W = weights(gr*(1-rk), dirt*(1-rk), rk*1.3, lit*(1-rk)*(1-dirt)); hue = fbm(X/90, Y/90, 4, 93); t = np.ones(H.shape+(3,), np.float32); t *= (1+.18*n1+.13*n2+.10*n3)[..., None]; t[..., 0] *= 1+.12*hue; t[..., 2] *= 1-.10*hue
    lich = ss(fbm(X/7, Y/7, 5, 99)+.4*n3, .02, .28); t = mix(t, t*np.array([.66, .72, .78]), (lich*rk*.7)[..., None]); iron = ss(fbm(X/22, Y/22, 4, 94), -.05, .3)*rk; t *= mix(np.ones(3), np.array([1.14, .95, .80]), iron[..., None])
    if crack is not None: t *= (1-.5*crack)[..., None]
    return W, np.dstack([b2(t), np.full(H.shape, 255, np.uint8)])
def snow(sx, sy, Q, st, rough, seed=0):
    """Where snow lies on the range: flat and hollow places, shaded sides and lee slopes hold it; steep ribs, wind edges and sunny rock are bare. Patches down to a metre."""
    X, Y = np.meshgrid(sx, sy); g = lambda s: gaussian_filter(Q, s/st); gy, gx = np.gradient(g(1.0), st); sl = np.hypot(gx, gy); G4, G14, G45 = g(4), g(14), g(45); c1, c2, c3 = g(.8)-G4, G4-G14, G14-G45; nrm = np.sqrt(1+sl*sl); sun = (gx*.80+gy*.10)/nrm; wind = (gx*-.45+gy*-.75)/nrm
    down = np.arctan2(gaussian_filter(gy, 6/st), gaussian_filter(gx, 6/st)); a, b = X*np.cos(down)+Y*np.sin(down), -X*np.sin(down)+Y*np.cos(down); flute = fbm(b/5.5, a/60, 3, 61+seed)*ss(sl, .75, 1.2); n1, n2, n3 = fbm(X/46, Y/46, 4, 63), fbm(X/11, Y/11, 4, 64), fbm(X/2.6, Y/2.6, 4, 68)
    bare = 1.05*(sl-.98)+.20*c1+.055*c2+.016*c3-.30*sun-.26*wind+.75*np.clip(rough, 0, 1.6)+.42*n1+.30*n2+.36*n3-.55*flute-.00055*(Q-150); rk = ss(bare, .20, .34); dust_ = ss(bare, -.10, .24)*(1-rk)
    scree = ss(sl, .48, .62)*(1-ss(sl, .80, .95))*ss(-c3, -4, 4)*ss(fbm(b/16, a/90, 4, 62)+.5*n2, -.02, .22)*(1-np.clip(rough, 0, 1)); return rk, dust_, scree, flute, sl, (n1, n2, n3)
def range_maps(sx, sy, Q, st, rough, cr=None):
    X, Y = np.meshgrid(sx, sy); rk, dst, scree, flute, sl, (n1, n2, n3) = snow(sx, sy, Q, st, rough); sn = (1-rk)*(1-scree*.75); W = weights(sn*(1-.5*dst), sn*.0+1e-3, rk, (1-rk)*scree*.75+sn*dst*.30); bed = (Q-.10*X+.05*Y+7*fbm(X/160, Y/160, 3, 69)); strat = fbm(bed/17, X/420, 4, 60)*.8+.5*fbm(bed/4.2, X/170, 3, 59); t = np.ones(Q.shape+(3,), np.float32)*(1+.035*n1+.05*flute)[..., None]
    rc = (1+.95*strat+.30*n2+.25*n3)[..., None]*mix(np.array([1.0, 1.0, 1.0]), np.array([1.20, 1.0, .80]), ss(strat+.5*n1, -.05, .3)[..., None]); t = mix(t, rc, rk[..., None]); t *= (1+.45*n3*scree*(1-rk))[..., None]
    if cr is not None: t *= (1-.45*cr*rk)[..., None]
    return W, np.dstack([b2(np.clip(t, .2, 1.95)), np.full(Q.shape, 255, np.uint8)]), rk
def textures(S):
    for n, s in (('grass', 'aerial_rocks_01'), ('earth', 'gravelly_sand'), ('gran', 'rock_face_03'), ('litter', 'forest_leaves_03'), ('cliff', 'marble_cliff_05'), ('snow', 'sandy_gravel')): texprep.add(S, n, s)
    S.mat('hill', 'terrain', 1, 'grass_c', 'grass_h', 12, .40, *texprep.to('aerial_rocks_01', (.190, .172, .092)), 'earth_c', 'earth_h', 2.7, .16, *texprep.to('gravelly_sand', (.262, .192, .125)), 'gran_c', 'gran_h', 4.2, .8, *texprep.to('rock_face_03', (.345, .250, .170)), 'litter_c', 'litter_h', 1.3, .06, *texprep.to('forest_leaves_03', (.165, .128, .072)), 0, 1.9, 5, .8, .75)
    S.mat('peak', 'terrain', 1, 'snow_c', 'snow_h', 7, .22, *texprep.to('sandy_gravel', (.86, .875, .90)), 'snow_c', 'snow_h', 31, .6, *texprep.to('sandy_gravel', (.80, .82, .86)), 'cliff_c', 'cliff_h', 21, 1.6, *texprep.to('marble_cliff_05', (.205, .190, .180)), 'gran_c', 'gran_h', 9, 1.2, *texprep.to('rock_face_03', (.215, .190, .172)), 0, 6.5, 4, .38, .95)
def nest(child, parent, k0, k1, stc, sth):
    """Lets a finer tile take on the height, layers and colour of the coarser one along its rim. child, parent: [x, y, H, W, T]"""
    x, y, H, W, T = child; X, Y = np.meshgrid(x, y); e = np.minimum(np.minimum(X-x[0], x[-1]-X), np.minimum(Y-y[0], y[-1]-Y)); f = lambda A: Field(parent[0][0], parent[1][0], parent[0][1]-parent[0][0], A.astype(np.float32))(X, Y); k = ss(e, k0, k1); H = mix(f(parent[2])+.012, H, k); k = ss(e, 0, k1)[..., None]
    return [x, y, H.astype(np.float32), np.clip(mix(np.dstack([f(parent[3][..., i]) for i in range(4)]), W, k), 0, 255).astype(np.uint8), np.clip(mix(np.dstack([f(parent[4][..., i]) for i in range(4)]), T, k), 0, 255).astype(np.uint8)]
def sink(g, h, m, dz):
    H = g[2].copy(); H[np.ix_((g[1] > h[1][0]+m) & (g[1] < h[1][-1]-m), (g[0] > h[0][0]+m) & (g[0] < h[0][-1]-m))] -= dz; return H
def range_tiles():
    import wall_terrain as wt, scipy.ndimage as nd
    Zw, dw, Zc, dc, zb = wt.snow_range(); lift = lambda z: (z*wt.SK-zb)*.86-35
    def tile(x0, x1, y0, y1, st, F, amp):
        gx_, gy_ = np.arange(x0, x1+.01, st), np.arange(y0, y1+.01, st); X, Y = np.meshgrid(gx_, gy_); Q = nd.map_coordinates(F[0], [(Y-F[2])/F[4], (X-F[1])/F[3]], order=3, mode='nearest').astype(np.float32); Q = lift(Q); hi = Q-gaussian_filter(Q, 3.5/st); rough = np.sqrt(gaussian_filter(hi*hi, 5/st)); rough = ss(rough, .22, .95); gy, gx = np.gradient(gaussian_filter(Q, 1.5/st), st); steep = ss(np.hypot(gx, gy), .75, 1.25)
        wx = fbm(X/30, Y/30, 3, 71)*5; dh = np.zeros_like(Q); K = np.zeros_like(Q); m = np.clip(.35*rough+.75*steep, 0, 1)                # layered rock: beds that step the slope, cut by joints
        for lx, ly, a, sd in ((15, 8.5, 5.5, 81), (6.2, 3.6, 2.3, 82), (2.6, 1.7, .9, 83)):
            if ly < 2.2*st: break
            i, d, u, v = jblocks(X+wx+.3*Y+sd*17, Y*.7+Q*.9+wx*.6, lx, ly, sd); k = 1-ss(d, 0, max(.14*ly, st)); dh += a*(i-.5)-.30*a*k; K = np.maximum(K, k)
        Q = Q+amp*dh*m; return gx_, gy_, Q, rough+.25*m*fbm(X/7, Y/7, 3, 84), K*m
    return Zw+(lift,), Zc+(lift,), tile
def build(S):
    L = load(); textures(S); x, y, H = L['x'], L['y'], L['H'].copy(); sx_, sy_, s_, sh, srk, sd, scr = finer(L, 'slope'); nx, ny, n_, nh, nrk, nd_, ncr = finer(L, 'near')
    A = [x, y, H, *maps(x, y, H, L['rock'], L['d'])]; B = nest([sx_, sy_, sh, *maps(sx_, sy_, sh, srk, sd, scr)], A, 1, 16, 2, 1); C = nest([nx, ny, nh, *maps(nx, ny, nh, nrk, nd_, ncr)], B, .6, 14, 1, .4)
    for n, g, h, st in (('hills', A, B, 2.), ('slope', B, C, 1.), ('near', C, None, .4)): S.terrain(n, g[0][0], g[1][0], st, sink(g, h, 2*st, 7) if h else g[2], 'hill', g[3], g[4], g[0][0], g[1][0], st)
    np.savez(CACHE+'/wall_near.npz', sx=sx_, sy=sy_, sh=B[2], srk=srk, nx=nx, ny=ny, nh=C[2], nrk=nrk)
    out = L, (nx, ny, C[2], nrk, nd_), (sx_, sy_, B[2])
    # far hills on both sides, 14 m, real elevation
    import wall_terrain as wt, scipy.ndimage as nd
    fx = np.arange(-6500, 6501, 14.); fy = np.arange(-500, 3301, 14.); X, Y = np.meshgrid(fx, fy); E = wt.dem(X, Y).astype(np.float32); E += 14*(fbm(X/190, Y/190, 6, 3, 1)-.5)+6*fbm(X/70, Y/70, 4, 5); E = np.minimum(E, 250+.25*(E-250)*(E > 250)+np.where(E > 250, 0, E-250)); E -= ss(Y, 1450, 2100)*170
    m = (X > x[0]+20) & (X < x[-1]-20) & (Y > y[0]+20) & (Y < y[-1]-20); E[m] -= 60; gy, gx = np.gradient(E, 14.); sl = np.hypot(gx, gy); W, T = maps(fx, fy, E, ss(sl+.4*fbm(X/200, Y/200, 4, 8), .75, 1.05), np.full(E.shape, 99.)); S.terrain('far', fx[0], fy[0], 14., E, 'hill', W, T, fx[0], fy[0], 14.)
    # ---- snow range: survey heights throughout, 1.6 m data (0.46 m at the size used here) for the middle 3 km, 8 m data for the wings
    Zw, Zc, tile = range_tiles(); print('range top', float(Zc[5](Zc[0].max())))
    ex = lambda x, y, x0, x1, y0, y1, a, b: 260*(1-ss(np.minimum(np.minimum(x-x0, x1-x)/a, np.minimum(y-y0, y1-y)/b), 0, 1)); gx_, gy_, Q, rg, K = tile(-3700, 4900, 1500, 3700, 3., Zw, 1.); X, Y = np.meshgrid(gx_, gy_); Q -= ex(X, Y, -3700, 4900, 1500, 3700, 500, 260); W, T, _ = range_maps(gx_, gy_, Q, 3., rg, K); A = [gx_, gy_, Q, W, T]
    cx, cy, Qc, rg, K = tile(-1530, 1520, 2085, 3100, .8, Zc, 1.); X, Y = np.meshgrid(cx, cy); Qc -= ex(X, Y, -3700, 4900, 1500, 3700, 500, 260); W, T, rk = range_maps(cx, cy, Qc, .8, rg, K); print('bare rock on the range', float(rk.mean())); B = nest([cx, cy, Qc, W, T], A, 2, 45, 3, .8)
    S.terrain('range', gx_[0], gy_[0], 3., sink(A, B, 6, 14), 'peak', A[3], A[4], gx_[0], gy_[0], 3.); S.terrain('crest', cx[0], cy[0], .8, B[2], 'peak', B[3], B[4], cx[0], cy[0], .8)
    return out
if __name__ == '__main__':
    import sys, look; S = Scene('landtest'); build(S); f = S.write(); fs = []
    for q in map(int, sys.argv[1:]): d = S.dir+'/%d' % q; os.makedirs(d, exist_ok=True); fs.append(look.frame_file(q, 1280, 720, 12, d+'/o.npy', d))
    look.trace(f, fs); from PIL import Image
    for q in map(int, sys.argv[1:]): Image.fromarray(look.finish(np.load(S.dir+'/%d/o.npy' % q), q/24, 1280, 720)).save(__import__('os').environ.get('WG_OUT', '/tmp')+'/land_%d.png' % q)
