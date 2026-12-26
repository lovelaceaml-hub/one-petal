"""Everything that shines: street lamps, traffic, signals, windows and porch lights as small sources, and the light they throw on the ground as a map."""
import math, os
import numpy as np, cv2, numba as nb
import town as C
from town import DATA, to_plan, drop, ground, TURN
SODIUM, LED, WARM, COOL = np.array([1., .50, .13]), np.array([1., .86, .66]), np.array([1., .64, .32]), np.array([.80, .93, 1.])
LX0, LY0, LX1, LY1, LM = -3600., -7100., 9300., 3600., 2.5; LW, LH = int((LX1-LX0)/LM), int((LY1-LY0)/LM)          # the light map, in the frame of the plan
def roads():
    q = np.load(DATA+'roads.npz'); return {k: q[k] for k in q.files}
def z_of(p, z): return np.where(np.isfinite(z), z, ground(p[:, 0], p[:, 1]))-drop(p[:, 0], p[:, 1])
def lamps(R):
    l = R['lamps'].astype('f8'); p = l[:, :2]; z = z_of(p, l[:, 2]); q = to_plan(p); c = np.where(l[:, 4:5] > .5, LED, SODIUM); r = np.random.default_rng(3); cool = (l[:, 4] > .5) & (r.random(len(l)) < .35); c = np.where(cool[:, None], COOL, c); return np.c_[q, z, l[:, 3], c, l[:, 5]]      # x y z height r g b power
def light_map(L, edges, R, deck=()):
    """Light on level ground in units of the evening sky's own light. Each lamp is spread by the inverse square law with the cut of a street lantern."""
    M = np.zeros((LH, LW, 3), 'f4'); ix = (L[:, 0]-LX0)/LM; iy = (LY1-L[:, 1])/LM; ok = (ix > 1) & (iy > 1) & (ix < LW-2) & (iy < LH-2)
    for h0, h1, hh in ((0, 7.2, 6.5), (7.2, 9.2, 8.), (9.2, 12, 10.), (12, 99, 14.)):
        k = ok & (L[:, 3] >= h0) & (L[:, 3] < h1); A = np.zeros((LH, LW, 3), 'f4'); fx, fy = ix[k]-.5, iy[k]-.5; j, i = np.floor(fy).astype(int), np.floor(fx).astype(int); a, b = fx-i, fy-j
        for dj, di, w in ((0, 0, (1-a)*(1-b)), (0, 1, a*(1-b)), (1, 0, (1-a)*b), (1, 1, a*b)): np.add.at(A, (j+dj, i+di), (L[k, 4:7]*(L[k, 7]*w)[:, None]).astype('f4'))
        n = int(hh*5/LM); g = np.arange(-n, n+1)*LM; X, Y = np.meshgrid(g, g); d2 = X*X+Y*Y; ker = hh**3/(d2+hh*hh)**1.5*1/(1+(np.sqrt(d2)/(2.7*hh))**6); M += cv2.filter2D(A, -1, ker.astype('f4'), borderType=cv2.BORDER_CONSTANT)*2.6*(8/hh)**.4
    # light that spills out of shops and lobbies, and from the traffic itself
    B = np.zeros((LH, LW, 3), 'f4'); r = np.random.default_rng(9)
    for e in edges:
        if r.random() < .30: continue
        c = (WARM, LED, COOL)[r.choice(3, p=(.5, .35, .15))]*r.uniform(.3, 1.3)*e[7]; f = lambda x, y: (int(((x-LX0)/LM-.5)*16), int(((LY1-y)/LM-.5)*16)); cv2.line(B, f(e[0], e[1]), f(e[2], e[3]), tuple(float(v) for v in c), 1, cv2.LINE_AA, 4)
    for x, y, z in deck:
        c = (WARM, LED, COOL)[r.choice(3, p=(.6, .28, .12))]*float(min(r.lognormal(-.7, .9), 4.)); j, i = int((LY1-y)/LM), int((x-LX0)/LM)
        if 0 <= j < LH and 0 <= i < LW: B[j, i] += (c*3.2).astype('f4')
    M += cv2.GaussianBlur(B, (0, 0), 1.2)*1.1+cv2.GaussianBlur(B, (0, 0), 3.5)*1.6
    T = np.zeros((LH, LW, 3), 'f4'); lo, lc = R['lo'], R['lc']; v = to_plan(R['lv'][:, :2]); w = np.array([.9, .5, .42, .3, .26, .02, .05, .0, .0])
    for i in range(len(lo)-1):
        s = w[lc[i]]*(3.4 if R['lstrip'][i] else 1.)
        if s < .04: continue
        P = np.round(np.c_[(v[lo[i]:lo[i+1], 0]-LX0)/LM-.5, (LY1-v[lo[i]:lo[i+1], 1])/LM-.5]*16).astype(np.int32)
        if P.min() < -9999 or P[:, 0].max() < 0 or P[:, 0].min() > LW*16: continue
        cv2.polylines(T, [P], False, tuple(float(q) for q in np.array([1., .80, .62])*s), 1, cv2.LINE_AA, 4)
    M += cv2.GaussianBlur(T, (0, 0), 1.1)*1.3+cv2.GaussianBlur(T, (0, 0), 3.)*.7
    M += cv2.GaussianBlur(cv2.resize(M, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), (0, 0), 3.).repeat(8, 0).repeat(8, 1)[:LH, :LW]*.10 if False else cv2.resize(cv2.GaussianBlur(cv2.resize(M, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), (0, 0), 3.), (LW, LH), interpolation=cv2.INTER_LINEAR)*.10
    return M
def traffic(R, t0=33.4, t1=42.):
    """Every car: its lane, where it is at time t0, its speed. It stays on its own piece of road for the whole flight, so none appears or vanishes."""
    lo, lc, vel, st = R['lo'], R['lc'], R['lvel'], R['lstrip']; v = R['lv'][:, :2].astype('f8'); d = np.hypot(*np.diff(v, axis=0).T); s = np.r_[0, np.cumsum(d)]; r = np.random.default_rng(21); out = []; gap = np.array([34., 60., 46., 70., 95., 1100., 700., 520., 900.])
    for i in range(len(lo)-1):
        a, b = lo[i], lo[i+1]-1; L = s[b]-s[a]; g = gap[lc[i]]*(.42 if st[i] else 1.); n = r.poisson(L/g)
        if not n: continue
        slow = st[i] and r.random() < .55 or (lc[i] in (2, 3, 4) and L < 220); sp = vel[i]*r.uniform(.8, 1.12)
        if L < sp*(t1-t0)+25 or slow: sp = 0. if L < 40 or r.random() < .6 else min(sp*.35, max(L-20, 0)/(t1-t0)*.7)
        room = L-sp*(t1-t0)-6.
        if room < 4: continue
        # at rest they stand in a row at the end of the lane, moving they keep their distance
        x = np.sort(r.uniform(3, 3+room, n)) if sp > 1 or r.random() < .4 else L-4-np.cumsum(r.uniform(6.8, 9.5, n)); x = x[(x > 2)]; x = x[np.r_[True, np.abs(np.diff(x)) > 6.4]] if len(x) else x
        out.append(np.c_[np.full(len(x), i), s[a]+x, np.full(len(x), sp)])
    return np.concatenate(out)
class Cars:
    def __init__(self, R):
        self.R = R; self.v = R['lv'][:, :2].astype('f8'); z = R['lv'][:, 2].astype('f8'); self.z = z_of(self.v, z); self.p = to_plan(self.v); self.s = np.r_[0, np.cumsum(np.hypot(*np.diff(self.v, axis=0).T))]; self.c = traffic(R); r = np.random.default_rng(5); n = len(self.c); self.kind = r.random(n); self.b = r.lognormal(0, .7, n); self.led = r.random(n) < .55
    def at(self, t):
        s = self.c[:, 1]+self.c[:, 2]*(t-33.4); i = np.clip(np.searchsorted(self.s, s, 'right')-1, 0, len(self.s)-2); f = ((s-self.s[i])/np.maximum(self.s[i+1]-self.s[i], 1e-6)).clip(0, 1)[:, None]; u = self.p[i+1]-self.p[i]; u /= np.maximum(np.hypot(*u.T), 1e-6)[:, None]; return self.p[i]*(1-f)+self.p[i+1]*f, self.z[i]*(1-f[:, 0])+self.z[i+1]*f[:, 0], u
def beams(tr, t, cam):
    """Head lamps and tail lamps of the cars at time t. A head lamp is seen from the side its beam goes to."""
    p, z, u = tr.at(t); n = np.stack([-u[:, 1], u[:, 0]], 1); v = cam[:2]-p; v /= np.maximum(np.hypot(*v.T), 1)[:, None]; c = (v*u).sum(1); fr = np.clip(c, 0, 1)**2.2; bk = np.clip(-c, 0, 1); b = tr.b; hc = np.where(tr.led[:, None], [.92, .96, 1.], [1., .80, .55]); brake = np.where(tr.c[:, 2] < 1., 2.2, 1.); o = []
    for s in (-.68, .68): o += [np.c_[p+u*2.2+n*s, z+.72, hc, b*(.9*fr+.02)], np.c_[p-u*2.3+n*s, z+.85, np.tile([1., .05, .02], (len(p), 1)), b*brake*(.30*bk+.01)]]
    return np.concatenate(o)

def street_points(L, r):
    k = np.where(L[:, 4] == 1., np.where(L[:, 5] < .6, 1.5, .62), .55); return np.c_[L[:, :2], L[:, 2]+L[:, 3], L[:, 4:7], L[:, 7]*k*np.minimum(r.lognormal(-.25, .95, len(L)), 4.)]

def fixed(R, L, houses, HD, edges, signs, spots, deck):
    """Small sources that stand still: x y z, colour, strength toward the lens."""
    r = np.random.default_rng(17); o = []
    o.append(street_points(L, r))
    # houses: porch, garage and window light
    n = len(houses); a = r.random(n) < .42; h = houses[a]; th = h[:, 3]; sd = r.integers(0, 4, a.sum()); u = np.where((sd % 2)[:, None] > 0, np.c_[np.cos(th), np.sin(th)], np.c_[-np.sin(th), np.cos(th)])*np.where(sd > 1, 1, -1)[:, None]; e = np.where(sd % 2 > 0, h[:, 4], h[:, 5])/2+.35; w = r.uniform(-.35, .35, len(h))[:, None]*np.minimum(h[:, 4], h[:, 5])[:, None]*np.c_[-u[:, 1], u[:, 0]]
    c = np.array([WARM, LED, SODIUM, COOL])[r.choice(4, len(h), p=(.52, .26, .14, .08))]; o.append(np.c_[h[:, :2]+u*e[:, None]+w, h[:, 2]+r.uniform(1.9, 2.6, len(h)), c, r.lognormal(-2.0, .7, len(h))])
    # shops, lobbies, garages: lamps along the walls
    if len(edges):
        for e in edges:
            ln = math.hypot(e[2]-e[0], e[3]-e[1]); st = e[7] > .9; q = np.arange(r.uniform(2, 9), ln, r.uniform(9, 15) if st else r.uniform(13, 26))
            if r.random() < .35 or not len(q): continue
            f = q[:, None]/ln; d = np.array([e[3]-e[1], e[0]-e[2]])/ln; c = (WARM, LED, COOL, SODIUM)[r.choice(4, p=(.5, .27, .15, .08))]; o.append(np.c_[e[None, :2]*(1-f)+e[None, 2:4]*f+d*.5, np.full(len(q), e[4]+min(e[5], 4.5)), np.tile(c, (len(q), 1)), np.full(len(q), .16 if st else .12)*r.lognormal(0, .4, len(q))])
    s = R['signals'].astype('f8'); z = z_of(s[:, :2], s[:, 2]); g = r.random(len(s)) < .45; o.append(np.c_[to_plan(s[:, :2]), z+5.6, np.where(g[:, None], [.08, 1., .55], [1., .06, .03]), np.full(len(s), .42)])
    k = r.random(len(deck)) < .7; dk = deck[k]; o.append(np.c_[dk, np.array([WARM, LED, COOL])[r.choice(3, len(dk), p=(.6, .28, .12))], .10*r.lognormal(0, .8, len(dk))])
    if len(spots): o.append(np.c_[spots, np.tile([1., .03, .02], (len(spots), 1)), np.full(len(spots), .5)])
    return np.concatenate(o).astype('f8')
def cam_rays(c, W, H, P):
    R, U, F = P.basis(c); f = .5/np.tan(np.radians(c['hfov']/2))*W; return np.array([c['pos'], R, U, F, [f, f, c['s']]])
@nb.njit(cache=True, fastmath=True)
def _vis(x, y, z, cx, cy, cz, hg, x0, y1, m, s0):
    """1 if nothing stands between, 0 if hidden. The last building or tree edge is soft over half a metre."""
    dx, dy, dz = cx-x, cy-y, cz-z; d = math.sqrt(dx*dx+dy*dy)+1e-6; sx, sy, sz = dx/d, dy/d, dz/d; s = s0; st = m*.8; H, W = hg.shape; v = 1.
    while s < d-20:
        zz = z+sz*s
        if zz > 235.: return v
        i = int((y1-(y+sy*s))/m); j = int((x+sx*s-x0)/m)
        if i < 0 or j < 0 or i >= H or j >= W: return v
        q = zz-hg[i, j]
        if q < 0: return 0.
        if q < .8: v = min(v, q/.8)
        s += st; st = min(st*1.012, 6.)
    return v
@nb.njit(cache=True, fastmath=True, parallel=True)
def _aim(L, L2, CA, W, H, hg, x0, y1, m, K, fog, s0, px, py, v, fl):
    """Where each source stands in the picture while the shutter is open, how bright it is, and whether something hides it."""
    nc = CA.shape[0]
    for q in nb.prange(L.shape[0]):
        fl[q] = 0.
        if L[q, 6] <= 0: continue
        ok = True; dm = 0.
        for e in range(nc):
            C = CA[e]; f = e/(nc-1); x = L[q, 0]*(1-f)+L2[q, 0]*f; y = L[q, 1]*(1-f)+L2[q, 1]*f; z = L[q, 2]*(1-f)+L2[q, 2]*f; a, b, c = x-C[0, 0], y-C[0, 1], z-C[0, 2]; Z = a*C[3, 0]+b*C[3, 1]+c*C[3, 2]
            if Z < 25.: ok = False; break
            px[q, e] = W*.5+(a*C[1, 0]+b*C[1, 1]+c*C[1, 2])/Z*C[4, 0]; py[q, e] = H*(.5+C[4, 2])-(a*C[2, 0]+b*C[2, 1]+c*C[2, 2])/Z*C[4, 1]; dm += math.sqrt(a*a+b*b+c*c)/nc
        if not ok or px[q].max() < -6 or px[q].min() > W+6 or py[q].max() < -6 or py[q].min() > H+6 or dm > 26000.: continue
        b_ = K*L[q, 6]*(CA[0, 4, 0]/dm)**2*math.exp(-dm/fog)
        if b_ < .002: continue
        if L[q, 0] < x0+30 or L[q, 0] > x0+hg.shape[1]*m-30 or L[q, 1] > y1-30 or L[q, 1] < y1-hg.shape[0]*m+30:
            # out there no roofs and trees are modelled one by one, yet they hide many lamps from a low eye. The valley floor rises by about two in a hundred toward the ranges, which shows more of it: each lamp has its own angle from which it can be seen
            u = abs(math.sin(L[q, 0]*12.9898+L[q, 1]*78.233)*43758.5453) % 1.; ta = (CA[0, 0, 2]-L[q, 2])/dm+.022; b_ *= min(max((ta/(.05*u+.001)-1.)*3.+.5, 0.), 1.)
            if b_ < .002: continue
        fl[q] = b_
        for e in range(nc-1):
            C0, C1 = CA[e], CA[e+1]; f = (e+.5)/(nc-1); x = L[q, 0]*(1-f)+L2[q, 0]*f; y = L[q, 1]*(1-f)+L2[q, 1]*f; z = L[q, 2]*(1-f)+L2[q, 2]*f
            v[q, e] = _vis(x, y, z, .5*(C0[0, 0]+C1[0, 0]), .5*(C0[0, 1]+C1[0, 1]), .5*(C0[0, 2]+C1[0, 2]), hg, x0, y1, m, s0)
@nb.njit(cache=True, fastmath=True, parallel=True)
def _draw(out, col, px, py, v, fl, sig, bands):
    """Every band of rows is drawn by one thread, so one picture is enough for all and the result does not depend on their number."""
    H, W = out.shape[:2]; n, nc = px.shape; r = int(sig*3+1)
    for t in nb.prange(bands):
        j0, j1 = H*t//bands, H*(t+1)//bands
        for q in range(n):
            if py[q].max() < j0-r-1 or py[q].min() > j1+r+1: continue
            for e in range(nc-1):
                if v[q, e] <= 0: continue
                dx, dy = px[q, e+1]-px[q, e], py[q, e+1]-py[q, e]; ln = math.sqrt(dx*dx+dy*dy); k = min(int(ln/(sig*.9))+1, 300); nrm = v[q, e]*fl[q]/((nc-1)*k)/(2*math.pi*sig*sig)
                for i in range(k):
                    g = (i+.5)/k; X = px[q, e]+dx*g-.5; Y = py[q, e]+dy*g-.5; ix, iy = int(math.floor(X+.5)), int(math.floor(Y+.5))
                    if ix < -r or ix >= W+r: continue
                    for jy in range(max(j0, iy-r), min(j1, iy+r+1)):
                        gy = math.exp(-(jy-Y)**2/(2*sig*sig))*nrm
                        for jx in range(max(0, ix-r), min(W, ix+r+1)): w = gy*math.exp(-(jx-X)**2/(2*sig*sig)); out[jy, jx, 0] += w*col[q, 0]; out[jy, jx, 1] += w*col[q, 1]; out[jy, jx, 2] += w*col[q, 2]
def splat(L, L2, CA, W, H, hg, x0, y1, m, K, sig, fog, nt, s0):
    """L, L2: sources at shutter open and close. CA: cameras through the open shutter. Light arrives by the inverse square law and is spread by the lens over sig pixels; what moves draws its true path."""
    n, nc = len(L), len(CA); px, py, v, fl = np.zeros((n, nc), 'f4'), np.zeros((n, nc), 'f4'), np.zeros((n, nc-1), 'f4'), np.zeros(n, 'f4'); _aim(L, L2, CA, W, H, hg, x0, y1, m, K, fog, s0, px, py, v, fl); k = fl > 0; out = np.zeros((H, W, 3), 'f4'); _draw(out, L[k, 3:6].astype('f4'), px[k], py[k], v[k], fl[k], sig, 24); return out

def road_glow(shot, t, w, h, path, shutter):
    """Keep the Strip's traffic and lamp positions on the approach to the church.
    Project through the church camera with its own roof and tree occlusion.
    Only distant roads pass from one set to the other."""
    if not hasattr(shot, '_road'):
        R = roads()
        shot._road = Cars(R), street_points(lamps(R), np.random.default_rng(17))
    tr, lamps0 = shot._road
    ts = np.linspace(t-shutter/2, t+shutter/2, 6)
    rays = np.stack([cam_rays(path.cam(x), w, h, path) for x in ts])
    c = path.cam(t)['pos']
    lights = [np.concatenate([lamps0, beams(tr, u, c)]).astype('f8') for u in (ts[0], ts[-1])]
    d = np.linalg.norm(lights[0][:, :2]-c[:2], axis=1)
    fade = path.smooth(d, 200., 510.)*(1 - .30*path.smooth(d, 240., 1800.))
    for a in lights: a[:, 6] *= fade
    sig = max(.62*w/3840*1.15, .50)
    return splat(*lights, rays, w, h, *shot.hg[:4], 13.5, sig, 8500., shot.nt, 4.)
