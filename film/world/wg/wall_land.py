"""Turns the land arrays into tracer terrain: hills with four scanned ground layers, far hills, the snow range."""
from wgio import *
from gen import *
import texprep
from scipy.ndimage import gaussian_filter, distance_transform_edt, zoom
def load():
    z = np.load(CACHE+'/wall_land.npz'); return {k: z[k] for k in z}
def b2(v): return np.clip(np.sqrt(np.clip(v, 0, 1.99)/2)*255, 0, 255).astype(np.uint8)          # tint maps are stored as square roots, 1.0 -> 180
def weights(*w): w = np.stack(w, -1).astype(np.float32); w /= np.maximum(w.sum(-1, keepdims=True), 1e-4); return np.clip(w*255, 0, 255).astype(np.uint8)
def snow_field(L):
    """The snow range placed across the route, crest near y 2450, sunk so that only the high part stands above the cloud."""
    Z = L['SZ']; dx, dy = float(L['sdx']), float(L['sdy']); ny, nx = Z.shape; cr = Z[:, nx//3:2*nx//3].mean(1).argmax(); return Field(-nx*dx/2-300, 2450-cr*dy, 0, Z), dx, dy
def near(L):
    """0.5 m patch round the wall and the closest slopes: finer rock, gullies and soil lumps on top of the 2 m land."""
    F = Field(L['x'][0], L['y'][0], 2., L['H']); x = np.arange(-170, 300.1, .5); y = np.arange(20, 720.1, .5); X, Y = np.meshgrid(x, y); h, w = L['H'].shape
    import scipy.ndimage as nd
    c = [(Y-L['y'][0])/2, (X-L['x'][0])/2]; H = nd.map_coordinates(L['H'], c, order=3, mode='nearest').astype(np.float32); Hb = nd.map_coordinates(L['H'], c, order=1, mode='nearest').astype(np.float32); rk = nd.map_coordinates(L['rock'], c, order=1); d = nd.map_coordinates(L['d'], c, order=1)
    e = np.minimum(np.minimum(X-x[0], x[-1]-X), np.minimum(Y-y[0], y[-1]-Y)); e = ss(e, 0, 14); wx = fbm(X/9, Y/9, 3, 71)*3; w1 = worley((X+wx+.5*Y)/3.4, (Y-.3*X)/2.0, 72); w2 = worley((X+.4*Y)/1.35, (Y+wx)/.9, 73); q = ss(d, 5, 11)
    H += e*q*(rk*(.95*(w1[..., 2]-.4)*ss(w1[..., 1]-w1[..., 0], .02, .16)+.34*(w2[..., 2]-.4)*ss(w2[..., 1]-w2[..., 0], .02, .2)+.5*fbm(X/6, Y/6, 5, 74, 1)-.2)*1.25+(1-rk)*(.55*fbm(X/7, Y/7, 5, 75)+.10*fbm(X/1.1, Y/1.1, 3, 76)))
    return x, y, Hb+.04+(H-Hb)*ss(e, 0, 10), rk, d
def maps(x, y, H, rock, d, flow, seed=0):
    """layer weights (grass and soil, bare earth, granite, dry litter) and colour map for a height grid"""
    X, Y = np.meshgrid(x, y); st = x[1]-x[0]; gy, gx = np.gradient(H, st); sl = np.hypot(gx, gy); n1 = fbm(X/60, Y/60, 5, 90); n2 = fbm(X/14, Y/14, 4, 91); path = np.zeros_like(H)
    rk = ss(rock+.32*n2, .48, .84); dirt = ss(n1+.35*n2+.5*(sl-.45), .16, .42)*.9; dirt = np.maximum(dirt, .55*ss(6.5-d, 0, 3)); lit = ss(fbm(X/33, Y/33, 4, 92)+.3*n2, -.15, .3)*.8; gr = np.clip(1-dirt-lit*.7, .06, 1)
    W = weights(gr*(1-rk), dirt*(1-rk), rk*1.3, lit*(1-rk)*(1-dirt))
    hue = fbm(X/90, Y/90, 4, 93); t = np.ones(H.shape+(3,), np.float32); t *= (1+.22*n1+.16*n2)[..., None]; t[..., 0] *= 1+.12*hue; t[..., 2] *= 1-.10*hue; cw = worley((X+.5*Y+4*fbm(X/9, Y/9, 3, 95))/5.4, (Y-.3*X)/3.3, 96); cr = 1-ss(cw[..., 1]-cw[..., 0], .0, .13); cw2 = worley((X-.3*Y)/15, (Y+.4*X+6*fbm(X/20, Y/20, 3, 97))/9, 98); cr = np.maximum(cr*.7, 1-ss(cw2[..., 1]-cw2[..., 0], .0, .10)); lich = ss(fbm(X/7, Y/7, 5, 99), .02, .28); t *= (1-.55*cr*rk)[..., None]; t = mix(t, t*np.array([.62, .68, .74]), (lich*rk*.75)[..., None]); t *= (1+rk*.35*(cw2[..., 2]-.5))[..., None]; iron = ss(fbm(X/22, Y/22, 4, 94), -.05, .3)*rk; t *= mix(np.ones(3), np.array([1.12, .94, .78]), iron[..., None])
    T = np.dstack([b2(t), np.full(H.shape, 255, np.uint8)]); return W, T
def textures(S):
    for n, s in (('grass', 'aerial_rocks_01'), ('earth', 'aerial_ground_rock'), ('gran', 'rock_face_03'), ('litter', 'forest_leaves_03'), ('cliff', 'marble_cliff_05'), ('snow', 'snow_02'), ('snowr', 'snow_field_aerial')): texprep.add(S, n, s)
    S.mat('hill', 'terrain', 1, 'grass_c', 'grass_h', 17, .45, *texprep.to('aerial_rocks_01', (.205, .168, .095)), 'earth_c', 'earth_h', 11, .30, *texprep.to('aerial_ground_rock', (.240, .175, .118)), 'gran_c', 'gran_h', 6.5, 1.3, *texprep.to('rock_face_03', (.335, .240, .160)), 'litter_c', 'litter_h', 2.6, .10, *texprep.to('forest_leaves_03', (.175, .128, .070)), -2.75)
    S.mat('peak', 'terrain', 1, 'snow_c', 'snow_h', 9, .30, *texprep.to('snow_02', (.86, .87, .89)), 'snowr_c', 'snowr_h', 62, 2.2, *texprep.to('snow_field_aerial', (.72, .73, .76)), 'cliff_c', 'cliff_h', 26, 2.6, *texprep.to('marble_cliff_05', (.225, .205, .190)), 'gran_c', 'gran_h', 17, 2.4, *texprep.to('rock_face_03', (.190, .165, .148)), -1.0)
def build(S):
    L = load(); textures(S); x, y, H = L['x'], L['y'], L['H'].copy(); nx, ny, nh, nr, nd_ = near(L)
    # hide the 2 m land just below the fine patch, leaving a small overlap at the rim
    a = (x > nx[0]+5) & (x < nx[-1]-5); b = (y > ny[0]+5) & (y < ny[-1]-5); H2 = H.copy(); H2[np.ix_(b, a)] -= 6
    W, T = maps(x, y, H, L['rock'], L['d'], L['flow']); S.terrain('hills', x[0], y[0], 2., H2, 'hill', W, T, x[0], y[0], 2.)
    W, T = maps(nx, ny, nh, nr, nd_, None); S.terrain('near', nx[0], ny[0], .5, nh, 'hill', W, T, nx[0], ny[0], .5)
    # far hills on both sides, 14 m, real elevation
    import wall_terrain as wt
    fx = np.arange(-6500, 6501, 14.); fy = np.arange(-500, 3301, 14.); X, Y = np.meshgrid(fx, fy); E = wt.dem(X, Y).astype(np.float32); E += 14*(fbm(X/190, Y/190, 6, 3, 1)-.5)+6*fbm(X/70, Y/70, 4, 5); E = np.minimum(E, 250+.25*(E-250)*(E > 250)+np.where(E > 250, 0, E-250)); E -= ss(Y, 1450, 2100)*170
    m = (X > x[0]+20) & (X < x[-1]-20) & (Y > y[0]+20) & (Y < y[-1]-20); E[m] -= 60; gy, gx = np.gradient(E, 14.); sl = np.hypot(gx, gy); W, T = maps(fx, fy, E, ss(sl+.4*fbm(X/200, Y/200, 4, 8), .75, 1.05), np.full(E.shape, 99.), None); S.terrain('far', fx[0], fy[0], 14., E, 'hill', W, T, fx[0], fy[0], 14.)
    # snow range: real elevation, sharpened with crags and washed gullies; snow lies in the hollows, wind keeps the ribs bare
    F, dx, dy = snow_field(L); Z = F.H; sx = np.arange(-4900, 4901, 3.); sy = np.arange(1500, 3701, 3.); X, Y = np.meshgrid(sx, sy); import scipy.ndimage as nd
    Q = nd.map_coordinates(Z, [(Y-F.y0)/dy, (X-F.x0)/dx], order=3, mode='nearest').astype(np.float32); print('range', Q.min(), Q.max()); Q = Q*.86-35
    gy, gx = np.gradient(gaussian_filter(Q, 6), 3.); st = ss(np.hypot(gx, gy), .12, .55); wx, wy = 60*fbm(X/210, Y/210, 4, 65), 60*fbm(X/210+9, Y/210, 4, 66); rid = np.zeros_like(Q); w_ = np.ones_like(Q)
    for lam, amp, sd in ((190, 13, 301), (88, 9.5, 302), (41, 6.2, 303), (19, 3.4, 304), (9, 1.5, 305)): v = (1-np.abs(fbm((X+wx)/lam, (Y+wy)/lam, 2, sd))*2.6); v = np.clip(v, 0, 1)**2; rid += amp*(v-.42)*w_; w_ = np.clip(.25+v*1.1, 0, 1)
    Q += rid*(.30+.70*st); G = (Q/3).astype(np.float32); G0 = G.copy(); hard = np.clip(.8+.8*fbm(X/50, Y/50, 4, 67), .2, 1.4).astype(np.float32); fl = erode(G, 700000, 8, 70, .20, 2.2, .004, .20, .16, .02, 4., hard); dl = np.clip(gaussian_filter(G-G0, .45), -4, 2.2); Q = ((G0+dl)*3).astype(np.float32); rim = np.minimum(np.minimum(X-sx[0], sx[-1]-X)/900, np.minimum(Y-sy[0], sy[-1]-Y)/260); Q -= 260*(1-ss(rim, 0, 1))
    gy, gx = np.gradient(gaussian_filter(Q, 1.5), 3.); st = ss(np.hypot(gx, gy), .45, .95); c1 = worley((X+.35*Y+wx*.3)/27, (Y-.3*X+wy*.3)/15, 306); c2 = worley((X-.4*Y+wx*.2)/12.5, (Y+wy*.2)/8.5, 307); Q += st*((c1[..., 2]-.5)*7.5*ss(c1[..., 1]-c1[..., 0], .0, .22)+(c2[..., 2]-.5)*3.6*ss(c2[..., 1]-c2[..., 0], .0, .3)-2.2*(1-ss(c1[..., 1]-c1[..., 0], 0, .12)))
    gy, gx = np.gradient(Q, 3.); sl = np.hypot(gx, gy); hp = Q-gaussian_filter(Q, 3); hp2 = Q-gaussian_filter(Q, 11); n = fbm(X/40, Y/40, 5, 63); f1 = fbm(X/7, Y/7, 4, 68); lf = np.clip(gaussian_filter(np.log1p(fl), .8)-1.2, 0, 3)
    rk = ss(sl+.20*hp+.055*hp2+.42*n+.34*f1-.20*lf-.0005*(Q-200), 1.22, 1.42); wind = ss(fbm(X/130, Y/50, 4, 64), .0, .35)*.8; W = weights((1-rk)*(1-wind), (1-rk)*wind, rk*(n > -.05)*1., rk*(n <= -.05)*1.); strata = fbm(X/90+Q/31, Y/140+Q/7.5, 4, 69); t = np.ones(Q.shape+(3,), np.float32)*(1+.05*n)[..., None]; t = mix(t, (1+1.1*strata+.6*f1+.30*(c2[..., 2]-.5))[..., None]*np.array([1.02, 1., .97]), rk[..., None]); low = ss(-Q, -120, 20)*.6; t *= 1-low[..., None]*np.array([.45, .42, .5]); S.terrain('range', sx[0], sy[0], 3., Q, 'peak', W, np.dstack([b2(np.clip(t, .2, 1.95)), np.full(Q.shape, 255, np.uint8)]), sx[0], sy[0], 3.)
    return L, (nx, ny, nh, nr, nd_)
if __name__ == '__main__':
    import sys, look; S = Scene('landtest'); build(S); f = S.write(); fs = []
    for q in map(int, sys.argv[1:]): d = S.dir+'/%d' % q; os.makedirs(d, exist_ok=True); fs.append(look.frame_file(q, 1280, 720, 12, d+'/o.npy', d))
    look.trace(f, fs); from PIL import Image
    for q in map(int, sys.argv[1:]): Image.fromarray(look.finish(np.load(S.dir+'/%d/o.npy' % q), q/24, 1280, 720)).save(__import__('os').environ.get('WG_OUT', '/tmp')+'/land_%d.png' % q)
