"""Everything around the church: lots, beds, walks, avenue, neighbours, trees, cars, poles, roof plant. World metres.
Layout, colours, heights, cars and lamps come from the same survey (USGS lidar) and photograph (USDA NAIP 2024), both public domain, that the next part of the film uses: data/block.npz, block_wide.npz, town.npz, night_lamps.npz."""
import math, os
import numpy as np, cv2, bpy, shapely
from geo import *
import mats, maps
from maps import noise, fbm, ss, crack
import scene as S
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
SX0, SX1, SY0, SY1, SM = -158., 110., -143., 113., .05      # the painted lines and cracks, 5 cm a pixel
BH, BW = 240., 640.                                        # half widths of the block at a quarter metre and of the wider survey at half a metre
REAL = 172.                                              # every lamp nearer to the church than this stands there as a lamp
rs = np.random.default_rng
def rnd(p, r): return Polygon(p).buffer(-r).buffer(r*2).buffer(-r)          # rounded corners like real curb returns
GRAVEL = [rnd(p, r) for p, r in (
 ([(-41.6, -10), (-32.2, -10.2), (-31.2, -14), (-31.4, -22), (-34.8, -28), (-35.6, -45), (-36.6, -57.5), (-41, -57.8), (-41.6, -47)], .8), ([(-160, -70.2), (-41, -70.2), (-37.6, -66), (-36.4, -68), (-36.4, -73.5), (-39.5, -75.6), (-160, -75.6)], 1.2),
 ([(-27.6, -70.5), (-26, -73.4), (-23, -75.6), (37.4, -75.6), (40.2, -73), (40.4, -52), (35, -52), (34, -64), (26, -69), (4, -69.4), (-26, -69.4)], 1.), ([(33, -31.6), (36.6, -30.2), (39.2, -33), (40.2, -52), (33.8, -52)], .9), ([(32.8, 14), (35, 19.8), (38.2, 19), (38.6, -18.2), (36.2, -19.8), (31.4, -19.4), (33, -8)], .8),
 ([(-29.4, -30.6), (-26.4, -30.6), (-26.4, -36.6), (-29.4, -36.6)], .7), ([(-28.6, -46.6), (-25.2, -46.6), (-25.2, -52), (-28.6, -56)], .7), ([(-28.2, -61.6), (-24.6, -61.6), (-24.6, -67.4), (-28.2, -67.4)], .7), ([(-9.6, -46.8), (-6.8, -46.8), (-6.8, -56), (-9.6, -56)], .7), ([(-46, 24), (-43.8, 24), (-43.8, 14.6), (-46, 14.6)], .5), ([(-46.6, 5.6), (-44.4, 5.6), (-44.4, -2.6), (-46.6, -2.6)], .5), ([(-70, 5.6), (-67.6, 5.6), (-67.6, -2.6), (-70, -2.6)], .5), ([(-80, 6), (-77.6, 6), (-77.6, -3), (-80, -3)], .5),
 ([(-160, -97.4), (-88, -96), (-80, -93.2), (-60, -92.4), (-5, -92.6), (36.6, -93.4), (39, -94.4), (36.6, -95.6), (5, -96.3), (-20, -98.8), (-60, -99.6), (-160, -99.6)], .4), ([(68, -97.6), (74, -96.6), (160, -96.6), (160, -99.6), (74, -99.6), (68, -98.8)], .4), ([(43.6, 14), (45, 16), (47, 14.4), (49.4, -16), (48.4, -19), (46.6, -18), (44, -8)], .5), ([(48.4, -47), (50, -46.4), (51.4, -48), (53.4, -70), (52.4, -73.4), (50.8, -73.4), (48.4, -52)], .5),
 ([(-160, -117), (37.6, -117), (40.6, -120), (40.6, -123.2), (-160, -123.2)], .8), ([(62.4, -118), (64, -117), (160, -117), (160, -127), (62.4, -127)], .8), ([(-110, 34.2), (-30, 34.2), (35.6, 33.6), (35.6, 29.6), (24, 30.6), (4, 32.4), (-30, 32.6), (-110, 32.6)], .5), ([(-41, 24.6), (-32, 24.8), (-32, 22), (-38, 20), (-39.4, 12), (-41, 12)], .8),
 ([(53.6, 16.6), (58, 19), (59, -29.4), (56.6, -31), (54.6, -24)], .8))]
WALK = [rnd(p, r) for p, r in (([(-160, -75.7), (-40, -75.7), (-37.6, -77.4), (-38.4, -78.6), (-160, -78.6)], .5), ([(-24, -75.7), (37.4, -75.7), (41.2, -72), (41.4, -30), (40.8, -28.4), (42.4, -29.6), (43, -74), (38.4, -78.6), (-24.4, -78.6), (-26, -77)], .7), ([(-160, -113.9), (38.5, -113.9), (43.6, -118.6), (44.4, -140), (42.4, -140), (41.6, -120), (38, -116.9), (-160, -116.9)], .7), ([(38.7, 20), (40.6, 20), (40.9, -19), (38.9, -20)], .5), ([(64.4, -113.9), (160, -113.9), (160, -116.9), (65, -116.9), (62.2, -119.4), (62.2, -140), (60, -140), (60, -118)], .7), ([(58, -73), (63, -78.6), (160, -78.6), (160, -75.7), (65.4, -75.7), (59, -71)], .7))]
ROAD = [Polygon([(-160, -78.4), (160, -78.4), (160, -114.1), (-160, -114.1)]), Polygon([(40, 60), (55, 60), (58, -78), (42.6, -78)]), Polygon([(43, -112), (61, -112), (61, -150), (44, -150)])]
def raster(polys, ss_=2, w=int((SX1-SX0)/SM), h=int((SY1-SY0)/SM)):
    im = np.zeros((h, w), 'u1')
    for p in (polys if isinstance(polys, (list, tuple)) else [polys]):
        for q in (p.geoms if hasattr(p, 'geoms') else [p]):
            if q.is_empty: continue
            f = lambda c: np.round(np.stack([(np.array(c)[:, 0]-SX0)/SM, (SY1-np.array(c)[:, 1])/SM], 1)*16).astype(np.int32); cv2.fillPoly(im, [f(q.exterior.coords)], 255, cv2.LINE_AA, 4)
    return im.astype('f4')/255
def blur(a, w, s):
    """Blur that only counts cells where w is 1, falling back to wider and wider surroundings where there are none."""
    G = lambda q, s_: cv2.GaussianBlur(q, (0, 0), s_); o = None; k = np.zeros(a.shape[:2], 'f4')
    for s_ in (s, s*4, s*14, s*40):
        b = G(w, s_); q = G(a*w[..., None], s_)/np.maximum(b, 1e-5)[..., None]; r = np.clip((b-.04)/.2, 0, 1)*(1-k); o = q*r[..., None] if o is None else o+q*r[..., None]; k += r
    return o+(1-k)[..., None]*q
def block_maps():
    """Colour of the bare ground in four kinds, each cleaned of cars, painted lines and shadows, and what kind lies where: concrete, soil and gravel, anything else such as lawn, water or paint."""
    b = np.load(DATA+'block.npz'); al = (b['al'].astype('f4')/255)**2; h = b['h'].astype('f4')/100; k = b['kind']; n = al.shape[0]; m = .25; l = al.mean(-1); s = al.sum(-1); t = (al[..., 0]-al[..., 2])/s; g = (2*al[..., 1]-al[..., 0]-al[..., 2])/s; X = -BH+(np.arange(n)+.5)*m; Y = BH-(np.arange(n)+.5)*m; G = lambda q, s_: cv2.GaussianBlur(np.asarray(q, 'f4'), (0, 0), s_)
    pt = lambda x, y: ((x+BH)/m, (BH-y)/m); car = np.zeros((n, n), 'u1')
    for x, y, a in b['cars'][:, :3]: cv2.fillPoly(car, [np.round(cv2.boxPoints((pt(x, y), (6.6/m, 3.8/m), float(-np.degrees(a))))).astype(np.int32)], 1)
    tr = cv2.dilate((k == 2).astype('u1'), np.ones((3, 3), 'u1')); bl = cv2.dilate((k == 1).astype('u1'), np.ones((5, 5), 'u1')); free = (tr == 0) & (bl == 0); clean = free & (car == 0); T_ = G(t, 1.6)
    lawn = ((G(g, 2.) > .17) | (np.abs(t) > .30)) & free; vivid = cv2.morphologyEx(lawn.astype('u1'), cv2.MORPH_OPEN, np.ones((9, 9), 'u1')) > 0; soil = (T_ > .088) & (G(l, 1.2) > .10) & free & ~vivid; soil = cv2.morphologyEx(cv2.morphologyEx(soil.astype('u1'), cv2.MORPH_CLOSE, np.ones((5, 5), 'u1')), cv2.MORPH_OPEN, np.ones((5, 5), 'u1')) > 0; conc = (G(l, 1.) > .305) & (T_ < .10) & clean & ~vivid & ~soil; conc = cv2.morphologyEx(conc.astype('u1'), cv2.MORPH_OPEN, np.ones((7, 7), 'u1')) > 0
    XX, YY = np.meshgrid(X, Y); hand = (XX > -157) & (XX < np.where(YY > -31, 59.2, 56.4)) & (YY > -122) & (YY < 34.3); gp, wp, rp = [shapely.contains_xy(unary_union(q), XX, YY) for q in (GRAVEL, WALK, ROAD)]; rp |= (np.abs(YY+96.2) < 17.8) | ((XX > 41) & (XX < 56.5) & (YY > -80)); soil = np.where(hand, gp, soil & ~rp); conc = np.where(hand, wp | (conc & ~gp & ~rp), wp | (conc & ~rp)); vivid &= ~(hand | rp); tar = clean & ~soil & ~conc & ~vivid
    er = lambda q, r=5: cv2.erode(q.astype('u1'), np.ones((r, r), 'u1')) > 0; wt = (er(tar, 3) & (l < .34) & (l > .035) & (np.abs(t) < .14)).astype('f4')
    small = cv2.resize(blur(al, wt, 1.2), (n//4, n//4), interpolation=cv2.INTER_AREA); md = np.stack([cv2.medianBlur((np.sqrt(np.clip(small[..., c], 0, 1))*255).astype('u1'), 15) for c in range(3)], -1); md = cv2.resize(cv2.GaussianBlur(md.astype('f4')/255, (0, 0), 1.6), (n, n), interpolation=cv2.INTER_CUBIC)**2; lo, hi = np.where(rp, .86, .80)[..., None], np.where(rp, 1.07, 1.12)[..., None]
    ga = np.where(rp, .9, .7).astype('f4'); A = np.clip(blur(al, wt, 1.7), md*lo, md*hi); A = np.stack([G(A[..., c], 1.6) for c in range(3)], -1)
    sm = lambda w, s_, q: np.clip(blur(al, w.astype('f4'), s_), q[0], q[1]); D = sm(er(soil & clean) & (l > .17), 2.2, (.12, .42)); C = sm(er(conc & clean, 3) & (l > .2), 2., (.22, .50)); O = np.stack([G(al[..., c], .8) for c in range(3)], -1)
    rng = rs(1); k_ = np.stack([conc, soil & ~conc, vivid], -1).astype('f4'); k_ = cv2.resize(cv2.GaussianBlur(k_, (0, 0), 1.), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); f = lambda q: (np.sqrt(np.clip(q, 0, 1))+rng.uniform(-.5, .5, q.shape)/255).astype('f4')
    for nm, q in (('blk_tar', A), ('blk_soil', D), ('blk_con', C), ('blk_any', O)): maps.save(nm, f(q))
    # crisp kinds: at 10 cm the hand drawn outlines again
    w = k_.shape[1]; q2 = np.zeros((w, w, 2), 'u1'); P2 = lambda c: np.round(np.stack([(np.array(c)[:, 0]+BH)*w/480, (BH-np.array(c)[:, 1])*w/480], 1)*16).astype(np.int32)
    for i, L in ((0, WALK), (1, GRAVEL)):
        c = np.zeros((w, w), 'u1')
        for p in L: cv2.fillPoly(c, [P2(p.exterior.coords)], 255, cv2.LINE_AA, 4)
        q2[..., i] = c
    hh = cv2.resize(hand.astype('u1'), (w, w), interpolation=cv2.INTER_NEAREST) > 0; k_[..., 1] = np.where(hh, q2[..., 1]/255., k_[..., 1]); k_[..., 0] = np.where(hh, np.maximum(q2[..., 0]/255., k_[..., 0]*(1-q2[..., 1]/255.)), np.maximum(k_[..., 0], q2[..., 0]/255.)); maps.save('blk_kind', np.clip(k_, 0, 1))
    b = np.load(DATA+'block_wide.npz'); al = (b['al'].astype('f4')/255)**2; ok = b['ok']; im = cv2.imread(DATA+'naip_2024.jpg')[..., ::-1]; q = (np.arange(2560)+.5)*.5-BW; X, Y = np.meshgrid(q, -q); xf = np.load(DATA+'map_to_plan.npz'); p = (np.stack([X.ravel(), Y.ravel()], 1)-xf['t'])@xf['R']; na = cv2.remap(np.asarray(im[1000:5000, 1000:5000]).astype('f4'), ((p[:, 0]+1500)/.5-.5-1000).reshape(X.shape).astype('f4'), ((1500-p[:, 1])/.5-.5-1000).reshape(X.shape).astype('f4'), cv2.INTER_CUBIC)/255.; na = np.clip(na, 0, 1)**2.2*.62; w = cv2.GaussianBlur(cv2.erode(ok, np.ones((61, 61), 'u1')).astype('f4'), (0, 0), 15)[..., None]; maps.save('blk_wide', f(al*w+na*(1-w))); cv2.imwrite(CACHE+'naip_1m.jpg', cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
def stall_rows():
    """Parking stalls as drawn on the ground: first and last line, both ends, spacing, line direction (0 lines run north, 1 east)."""
    R = [(-23, 1.5, -30.4, -36), (-23, 1.5, -36, -41.6), (-22.6, -10.4, -47, -52), (-22.6, -10.4, -52, -57), (-22.6, 1.6, -64.2, -69.3), (6, 24, -33.4, -38.2), (16, 34, -64, -69), (-108, -47, 24.4, 19.2), (-108, -47, 19.2, 14), (-108, -80, 6.4, 1.6), (-108, -80, 1.6, -3.4), (-67, -47, 6.4, 1.6), (-67, -47, 1.6, -3.4), (-82, -52, -62.6, -68), (-60, -38, 34.8, 40.2), (0, 30, 51.8, 57), (-140, 40, -123.6, -128.8)]
    return [(*r, 2.72, 0) for r in R]+[(-14, 19, 15.4, 20.6, 2.72, 1), (-14, 19, 27.8, 33, 2.72, 1), (-46, -20, -72, -66.6, 2.72, 1), (-46, -20, -83, -77.6, 2.72, 1)]
def site_maps():
    """Paint, cracks, oil, tyre marks for the whole block at 5 cm: red wear (.5 none), green white paint, blue cracks. The colour of the ground itself comes from the photograph."""
    w, h = int((SX1-SX0)/SM), int((SY1-SY0)/SM); m = SM; rng = rs(5); P = lambda x, y: ((x-SX0)/m, (SY1-y)/m); gr, wk, rd = raster(GRAVEL), raster(WALK), raster(ROAD); pt = np.zeros((h, w), 'f4'); ye = np.zeros((h, w), 'f4'); oil = np.zeros((h, w), 'f4'); tyre = np.zeros((h, w), 'f4')
    def bar(im, a, b, wd=.10, v=1.): a, b = np.array(a, float), np.array(b, float); t = (b-a)/np.linalg.norm(b-a); n = np.array([-t[1], t[0]])*wd/2; cv2.fillPoly(im, [np.round(np.array([P(*q) for q in (a+n, b+n, b-n, a-n)])*16).astype(np.int32)], v, cv2.LINE_AA, 4)
    def drip(x, y, r, v): 
        for _ in range(int(rng.integers(4, 13))): a, d = rng.uniform(0, 6.3), abs(rng.normal(0, r)); cv2.ellipse(oil, tuple(int(q) for q in P(x+d*math.cos(a), y+d*math.sin(a))), (max(1, int(rng.uniform(.04, .30)*r/.4/m)), max(1, int(rng.uniform(.04, .22)*r/.4/m))), float(rng.uniform(0, 180)), 0, 360, float(v*rng.uniform(.3, 1.)), -1, cv2.LINE_AA)
    for a0, a1, b0, b1, p, d in stall_rows():
        F = (lambda u, v: (u, v)) if d == 0 else (lambda u, v: (v, u)); us = np.arange(a0, a1+.1, p); sgn = 1 if b1 > b0 else -1
        for u in us: bar(pt, F(u, b0), F(u, b1))
        for u in us[:-1]+p/2:
            u += rng.normal(0, .15); nose = b0+sgn*(rng.choice([1.35, abs(b1-b0)-1.35])+rng.normal(0, .3))
            if rng.random() < .8: drip(*F(u, nose), rng.uniform(.18, .5), rng.uniform(.35, 1.))
            for o in (-.78, .78):                      # tyres come to rest at the same two places and scrub when they turn out
                for e in (.95, abs(b1-b0)-.95): x, y = F(u+o, b0+sgn*(e+rng.normal(0, .15))); bar(tyre, F(u+o, b0+sgn*(e-.5)), F(u+o+rng.normal(0, .08), b0+sgn*(e+.5)), .22, float(rng.uniform(.1, .5)))
    def arc(c, r, a0, a1, v, wd=.20):
        q = np.radians(np.linspace(a0, a1, 60)); L = np.round(np.stack(P(c[0]+r*np.cos(q), c[1]+r*np.sin(q)), 1)*16).astype(np.int32); lay = np.zeros((h, w), 'u1'); cv2.polylines(lay, [L], False, 255, int(wd/m), cv2.LINE_AA, 4); np.maximum(tyre, lay.astype('f4')/255*v, out=tyre)
    for c, r, a0, a1, v in (((-20.6, -34.5), 9.4, 95, 178, .5), ((-20.9, -34.2), 11.0, 92, 180, .42), ((6, -26.), 8.2, 20, 85, .35), ((24, -24.), 7.4, 200, 268, .4), ((24.2, -24.2), 9., 198, 262, .32), ((-37., -72.), 12., 5, 80, .5), ((-37.4, -72.), 13.6, 8, 78, .4), ((-49, -7.), 8.5, 270, 356, .55), ((-49, -7.), 10.1, 272, 354, .45), ((25, 24), 7., 280, 350, .35), ((14., -56.), 9., 300, 380, .55), ((14., -56.), 10.6, 302, 376, .45)): arc(c, r, a0, a1, v)
    for y in (-81.7, -85.2, -88.8, -103.2, -106.8, -110.4):                    # lanes of the avenue: broken lines, edge lines
        for x in np.arange(-157, 38, 12.2): bar(pt, (x, y), (x+3.05, y), .12)
        for x in np.arange(64, 110, 12.2): bar(pt, (x, y), (x+3.05, y), .12)
    for a, b in (((-157, -92.0), (36, -92.8)), ((-157, -100.2), (36, -96.8))): bar(ye, a, b, .12)
    for x in (41.4, 60.6):
        for y0, y1 in ((-79.2, -91.6), (-100.6, -113.4)): bar(pt, (x, y0), (x, y1), .32)
    for y in np.arange(-70, 110, 12.2): bar(ye, (50.2, y), (50., y+3.05), .10)
    for x in (47, 50.4, 53.8): bar(pt, (x-3, -76.8), (x-.2, -76.8), .3)
    ck = np.zeros((h, w), 'f4')
    for _ in range(760): crack(ck, rng.uniform(0, w), rng.uniform(0, h), rng.choice([0, math.pi/2, rng.uniform(0, 6.3)]), rng.uniform(2, 14)/m, rng.uniform(.4, .8), rng, .45, .07, 9, True, 0, True)
    for y in (-83.4, -87, -101.8, -108.6): crack(ck, 0, P(0, y)[1], .0, w, .9, rng, .12, .03, 9, False)
    tn = .035*fbm(h, w, 14, 2, 3)
    for yy in (-80.0, -83.4, -87., -90.4, -101.8, -105., -108.6, -112.2):       # oil line in the middle of each lane, worn wheel paths
        yy_ = (SY1-yy)/m; g = np.exp(-((np.arange(h)[:, None]-yy_)/(.42/m))**2); tn -= .10*g*rd*(1+.3*noise(1, w, 200, int(-yy*10))[0][None])
        for s in (-.9, .9): g = np.exp(-((np.arange(h)[:, None]-yy_-s/m)/(.24/m))**2); tn += .05*g*rd
    dots = np.zeros((h, w), 'f4')
    for _ in range(9000): cv2.circle(dots, (int(rng.uniform(0, w)), int(rng.uniform(0, h))), int(abs(rng.normal(0, 1.2))), float(rng.uniform(.25, .8)), -1, cv2.LINE_AA)
    bl = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); tex_ = 1+.5*fbm(h, w, 5, 21, 3); tn -= (.35*dots+.42*bl(oil, 1.3)*np.clip(tex_, .2, 1.6)+.20*bl(tyre, 1.4)*np.clip(tex_, .1, 1.7))*(1-gr); wear = .42+.30*fbm(h, w, 30, 7)+.36*fbm(h, w, 4, 8, 2); pt *= 1-ss(wear, .6, 1.2)*.85; ye *= 1-ss(wear, .7, 1.3)*.8; k = np.clip(1-gr-wk, 0, 1)
    a = np.stack([np.clip(ck, 0, 1)*k, pt*k, np.clip(.5+tn*.5, .01, 1), 1/255+ye*k*.99], -1); cv2.imwrite(CACHE+'site_tone.png', np.round(a*255).astype('u1')); block_maps()      # alpha holds the yellow paint and says where the map ends
# ---------------------------------------------------------------- materials for the surroundings
def site_mats(MT, PAR):
    t = mats.T(bpy, 'ground'); P = t.P; x, y, z = t.sep(P)
    lin_ = lambda q, a, b: t.m('DIVIDE', t.sub(q, a), b-a); uv = t.vec(lin_(x, SX0, SX1), lin_(y, SY0, SY1)); q = t.tex(CACHE+'site_tone.png', uv, ext='CLIP'); q.node.image.alpha_mode = 'CHANNEL_PACKED'; r, g, b = t.rgb(q); ye = q.node.outputs[1]; r = t.rgb(t.mix(t.m('LESS_THAN', ye, .001), t.vec(r, r, r), (.5, .5, .5)))[0]
    ub = t.vec(lin_(x, -BH, BH), lin_(y, -BH, BH)); nz = t.n('TexNoise', None, Vector=P, Scale=2.2, Detail=6., Roughness=.72).outputs[1]; off = t.n('VectorMath', dict(operation='SCALE'), i0=t.n('VectorMath', dict(operation='SUBTRACT'), i0=nz, i1=(.5, .5, .5)).outputs[0], Scale=.55/480).outputs[0]; ur = t.n('VectorMath', dict(operation='ADD'), i0=ub, i1=off).outputs[0]
    sq = lambda f, u: (lambda q: t.mix(1., q, q, 'MULTIPLY'))(t.tex(CACHE+f+'.png', u, ext='EXTEND', cubic=True)); wk = t.rgb(t.tex(CACHE+'blk_kind.png', ub, ext='EXTEND'))[0]; _, gr, vv = t.rgb(t.tex(CACHE+'blk_kind.png', ur, ext='EXTEND')); wk, gr, vv = [t.mr(q, .36, .62) for q in (wk, gr, vv)]
    lx = t.sub(x, EX); ly = t.sub(YWL, y); luv = t.vec(t.m('DIVIDE', t.sub(lx, maps.LX0), maps.LX1-maps.LX0), t.sub(1., t.m('DIVIDE', t.sub(ly, maps.LD0), maps.LD1-maps.LD0))); r1, g1, c1, c2, c3 = maps.lot_tex(t, luv); inside = t.mul(t.mul(t.mr(lx, maps.LX0, maps.LX0+3.), t.mr(lx, maps.LX1-3., maps.LX1, 1., 0.)), t.mul(t.mr(ly, 1., 1.2), t.mr(ly, 13.6, 19.4, 1., 0.))); sel = lambda a, b_: t.m('MULTIPLY_ADD', t.sub(b_, a), inside, a); r, g, b = sel(r, r1), sel(g, g1), sel(b, c1)
    A4 = mats.PH+'asphalt_04/Diffuse.jpg'; a = t.tex(A4, t.mapv(P, 1/4.04), True); a2 = t.tex(A4, t.mapv(P, 1/3.7, (0, 0, 1.1), (.3, .6, 0)), True); a = t.mix(t.mr(t.noise(P, .45, 5), .44, .56), a, a2); a = t.scale(t.hsv(a, .5, .55, 1.), 4.1)
    lot = t.scale(t.mix(PAR['lotk'](t), (.262, .252, .240), (.180, .180, .164)), t.mul(r1, 2.4));      # from the colour the ground camera sees to the colour in the photograph from the air
    tar = t.mix(1., a, t.mix(inside, sq('blk_tar', ub), lot), 'MULTIPLY'); tar = t.scale(tar, t.mix(inside, t.vec(*(t.mul(r, 2.),)*3), (1., 1., 1.))); c = tar; c = t.mix(b, c, (.024, .021, .018)); c = t.mix(t.mul(g, .85), c, (.50, .495, .47)); c = t.mix(t.mul(ye, .85), c, (.50, .30, .03)); c = t.mix(t.mul(t.mul(c3, inside), .85), c, (.05, .16, .30))
    con = t.scale(sq('blk_con', ub), t.mul(t.mr(t.noise(P, .9, 7, .65), .3, .7, .84, 1.12), t.mr(t.noise(P, 40., 4), .3, .7, .92, 1.06))); jx = t.m('PINGPONG', x, .762); jy = t.m('PINGPONG', y, .762); j = t.m('MINIMUM', t.m('GREATER_THAN', jx, .007), t.m('GREATER_THAN', jy, .007)); con = t.scale(con, t.m('MULTIPLY_ADD', j, .5, .5)); c = t.mix(wk, c, con)
    gv = t.tex(mats.PH+'gravel_floor_02/Diffuse.jpg', t.mapv(P, 1/2.), True); gl = t.n('RGBToBW', i0=gv).outputs[0]; st_ = t.mr(t.noise(P, 6., 5, .7), .60, .70); gc = t.scale(sq('blk_soil', ub), t.mul(t.mr(gl, .1, .75, .50, 1.55, False), t.mul(t.mr(t.noise(P, .7, 6, .7), .3, .7, .78, 1.2), t.mr(st_, 0., 1., 1., .72, False)))); c = t.mix(gr, c, gc); c = t.mix(vv, c, t.scale(sq('blk_any', ub), t.mr(t.noise(P, 9., 6, .8), .3, .7, .7, 1.3)))
    h = t.add(t.mul(t.tex(CACHE+'asphalt_floor_height.png', t.mapv(P, 1/2.35, (0, 0, .347))), .6), t.mul(t.tex(mats.PH+'gravel_floor_02/Displacement.png', t.mapv(P, 1/2.)), t.mul(gr, 5.))); MT['ground'] = t.out(t.bsdf(c, .88, t.bump(h, .0045), spec=.3), (.20, .175, .15))
    def st(name, col, rough=.9, bump=.004, tile=True, dirt=.18):
        t = mats.T(bpy, name); P = t.P; n1 = t.noise(P, .8, 6, .6); n2 = t.noise(t.mapv(P, (1, 1, .15)), 3., 5, .6); c = t.scale(col, t.mul(t.mr(n1, .3, .7, .88, 1.06), t.mr(n2, .3, .7, .92, 1.04))); c = t.mix(t.mr(t.noise(P, 7., 6, .7), .5, .8, 0., dirt), c, (.2, .16, .11)); MT[name] = t.out(t.bsdf(c, rough, t.bump(t.tex(CACHE+'plaster_drag.png', t.mapv(P, 1/3.3), box=.2), bump) if tile else None, spec=.3), np.array(col)*.9)
    st('s_tan', (.50, .40, .29)); st('s_tan2', (.55, .46, .36)); st('s_grey', (.47, .46, .45)); st('s_white', (.62, .60, .56)); st('s_brown', (.24, .15, .10)); st('s_yel', (.60, .40, .035), .7, .001, False, .35); st('s_block', (.40, .31, .235), .95, .003); st('s_roof', (.60, .60, .58), .8, .002, True, .55); st('s_rooft', (.46, .43, .39), .9, .002, True, .4); st('s_curb', (.42, .39, .34), .9, .002, False, .45); st('s_red', (.36, .075, .035), .7, .001, False, .2)
    def tiles(name, at):
        """Clay or concrete tile seen from any side: rows run across the slope, barrels down it. Colour from the photograph."""
        t = mats.T(bpy, name); P = t.P; x, y, z = t.sep(P); N = t.n('NewGeometry').outputs['True Normal']; nx, ny, nz = t.sep(N); L = t.m('SQRT', t.m('MAXIMUM', t.add(t.mul(nx, nx), t.mul(ny, ny)), 1e-5)); cx, cy_ = t.m('DIVIDE', nx, L), t.m('DIVIDE', ny, L); u = t.sub(t.mul(x, cy_), t.mul(y, cx)); v = t.mul(t.add(t.mul(x, cx), t.mul(y, cy_)), 1.06); row = t.m('DIVIDE', v, .345); fr = t.m('FRACT', row); ro = t.m('FLOOR', row); col_ = t.m('FLOOR', t.m('DIVIDE', u, .30)); w = t.m('SINE', t.mul(u, 2*math.pi/.30)); rn = t.n('TexWhiteNoise', dict(noise_dimensions='2D'), Vector=t.vec(ro, col_)).outputs[0]
        ht = t.add(t.mul(w, .5), t.mul(fr, .9)); c = t.n('Attribute', dict(attribute_name='tint')).outputs['Color'] if at else (.42, .25, .15); c = t.scale(c, t.mul(t.mul(t.mr(rn, 0., 1., .74, 1.22, False), t.mr(t.noise(P, .35, 6, .7), .3, .7, .84, 1.12)), t.mul(t.mr(w, -1., .2, .66, 1.08), t.mr(fr, .0, .16, .50, 1.)))); c = t.mix(t.mr(t.noise(P, 3., 6, .7), .55, .8, 0., .3), c, (.16, .12, .085)); MT[name] = t.out(t.bsdf(c, .85, t.bump(ht, .03), spec=.3), (.40, .30, .21))
    tiles('s_rtile', True)
    def flatroof(name):
        t = mats.T(bpy, name); P = t.P; x, y, z = t.sep(P); c = t.n('Attribute', dict(attribute_name='tint')).outputs['Color']; n = t.noise(P, .16, 6, .6); s_ = t.m('PINGPONG', y, 1.52); s2 = t.m('PINGPONG', t.add(x, t.mul(t.m('FLOOR', t.m('DIVIDE', y, 3.04)), 4.3)), 7.6); ed = t.m('MINIMUM', s_, s2); c = t.scale(c, t.mul(t.mr(n, .3, .7, .90, 1.07), t.mr(t.noise(P, 2.4, 7, .7), .3, .75, 1.04, .90))); c = t.scale(c, t.mr(ed, .03, .10, 1.07, 1.)); c = t.scale(c, t.m('MULTIPLY_ADD', t.m('GREATER_THAN', ed, .012), .28, .72)); MT[name] = t.out(t.bsdf(c, .75, t.bump(t.noise(P, 22., 5), .003), spec=.3), (.38, .38, .36))
    flatroof('s_flat')
    def wall(name):
        t = mats.T(bpy, name); P = t.P; x, y, z = t.sep(P); c = t.n('Attribute', dict(attribute_name='tint')).outputs['Color']; c = t.scale(c, t.mul(t.mr(t.noise(P, .5, 6, .6), .3, .7, .92, 1.05), t.mr(t.noise(t.mapv(P, (1, 1, .12)), 2.6, 5, .6), .35, .75, 1.03, .90))); MT[name] = t.out(t.bsdf(c, .92, t.bump(t.noise(P, 26., 5, .7), .006), spec=.25), (.42, .34, .26))
    wall('s_wall')
    t = mats.T(bpy, 's_glass'); P = t.P; x, y, z = t.sep(P); g_ = t.n('NewGeometry').outputs; nx, ny, _ = t.sep(g_['True Normal']); al_ = t.sub(t.mul(x, ny), t.mul(y, nx)); fr = t.n('Fresnel', None, IOR=1.5).outputs[0]; at = t.n('Attribute', dict(attribute_name='tint')); a, b, c_ = t.rgb(at.outputs['Color'])      # a how bright the room is, b its colour, c kind of blind
    slat = t.m('PINGPONG', t.m('DIVIDE', z, .05), .5); vert = t.m('PINGPONG', t.m('DIVIDE', al_, .09), .5); hs = t.mr(slat, .06, .3, .55, 1.); vs_ = t.mr(vert, .05, .25, .5, 1.); bl = t.mix(t.m('GREATER_THAN', c_, .45), t.vec(hs, hs, hs), t.vec(vs_, vs_, vs_)); cur = t.mr(t.noise(t.mapv(P, (7., 7., .2)), 1., 3), .3, .7, .6, 1.15); bl = t.mix(t.m('GREATER_THAN', c_, .8), bl, t.vec(cur, cur, cur)); room = t.mr(t.noise(t.mapv(P, (1., 1., 1.3)), .8, 4, .5), .28, .72, .45, 1.3); hue = t.mix(t.mr(b, .55, .62), t.mix(t.mr(b, 0., .5, 0., 1., False), (1., .56, .26), (1., .74, .48)), t.mix(t.mr(b, .86, .88), (.92, .96, 1.), (.34, .52, 1.))); hue = t.mix(1., hue, bl, 'MULTIPLY')
    e = t.n('Emission', None, Color=hue, Strength=t.mul(t.mul(a, room), t.mul(PAR['city'](t), 1.))).outputs[0]; dk = t.n('AddShader', None, i0=t.n('BsdfDiffuse', None, Color=t.scale(bl, .10)).outputs[0], i1=e).outputs[0]; MT['s_glass'] = t.out(t.n('MixShader', None, i0=t.m('ADD', t.mul(fr, 1.3), .01, clamp=True), i1=dk, i2=t.n('BsdfGlossy', None, Roughness=.03).outputs[0]).outputs[0])
    for n, c, k in (('s_warm', (1., .66, .36), 14.), ('s_led', (1., .86, .68), 26.), ('s_pack', (1., .76, .50), 22.), ('s_redl', (1., .06, .03), 6.), ('s_head', (1., .93, .80), 60.), ('s_green', (.10, 1., .55), 12.)): t = mats.T(bpy, n); MT[n] = t.out(t.n('Emission', None, Color=c, Strength=t.mul(PAR['street'](t), k)).outputs[0])
    t = mats.T(bpy, 's_packw'); MT['s_packw'] = t.out(t.n('Emission', None, Color=(1., .76, .50), Strength=t.mul(PAR['west'](t), 17.)).outputs[0])
    M_ = lambda n, c, r, m=0., s=.5: MT.__setitem__(n, (lambda t: t.out(t.bsdf(c, r, None, m, s)))(mats.T(bpy, n)))
    M_('s_pole', (.23, .225, .21), .5, .6); M_('s_dark', (.03, .03, .032), .5); M_('s_metal', (.52, .53, .53), .42, .7); M_('s_tyre', (.018, .018, .019), .85); M_('s_rim', (.45, .46, .47), .3, .9); M_('s_duct', (.55, .555, .55), .5, .35); M_('s_chrome', (.6, .6, .6), .15, 1.); M_('s_lens', (.42, .43, .45), .12); M_('s_tail', (.22, .010, .008), .15); M_('s_plastic', (.05, .05, .052), .6)
    t = mats.T(bpy, 's_cglass'); fr = t.n('Fresnel', None, IOR=1.5).outputs[0]; dust = t.mr(t.noise(t.P, 5., 6, .7), .42, .8, .02, .16); inner = t.n('MixShader', None, i0=dust, i1=t.n('BsdfTransparent', None, Color=(.36, .38, .375)).outputs[0], i2=t.n('BsdfDiffuse', None, Color=(.30, .26, .21)).outputs[0]).outputs[0]; MT['s_cglass'] = t.out(t.n('MixShader', None, i0=t.m('ADD', t.mul(fr, 1.25), .01, clamp=True), i1=inner, i2=t.n('BsdfGlossy', None, Roughness=.012).outputs[0]).outputs[0])
    t = mats.T(bpy, 's_part'); c = t.n('Attribute', dict(attribute_name='fcol')).outputs['Color']; MT['s_part'] = t.out(t.bsdf(t.mix(t.mr(t.noise(t.P, 9., 5, .7), .4, .8, 0., .2), c, (.22, .18, .14)), .42, spec=.45))
    t = mats.T(bpy, 's_paint'); oi = t.n('ObjectInfo'); c = oi.outputs['Color']; P = t.P; d = t.mr(t.noise(P, 3., 6, .7), .4, .8, 0., .25); MT['s_paint'] = t.out(t.bsdf(t.mix(d, c, (.25, .20, .15)), .28, None, .15, .5, Coat_Weight=.8, Coat_Roughness=.06))
    # palms: bark, live and dead fronds
    t = mats.T(bpy, 'p_bark'); t.up, t.side = 0., .22; P = t.P; x, y, z = t.sep(P); rg = t.m('SINE', t.add(t.mul(z, 42.), t.mul(t.noise(P, 4., 3), 5.))); n = t.noise(t.mapv(P, (6, 6, 1.2)), 3., 5, .65); MT['p_bark'] = t.out(t.bsdf(t.scale((.255, .19, .135), t.mul(t.mr(n, .3, .7, .6, 1.25), t.mr(rg, -1., 1., .80, 1.05))), .95, t.bump(t.add(n, t.mul(rg, .2)), .03), spec=.2))
    def leaf(name, c, c2):
        t = mats.T(bpy, name); t.up, t.side = 0., .07;      # crowns stand above most lamps
        n = t.noise(t.P, 2., 4); c_ = t.mix(n, c, c2); d = t.bsdf(c_, .55, spec=.35); tr = t.n('BsdfTranslucent', None, Color=t.scale(c_, 1.5)).outputs[0]; MT[name] = t.out(t.n('MixShader', None, i0=.32, i1=d, i2=tr).outputs[0])
    leaf('p_green', (.050, .085, .026), (.085, .115, .036)); leaf('p_dead', (.26, .185, .10), (.17, .115, .065))
# ---------------------------------------------------------------- plants
def palm_crown(rng, kind=0):
    """Fan palm crown from the spear in the middle to the skirt of dead leaves that hangs down the trunk. kind sets how full, how shaggy and how wind blown it is."""
    g, d = M('g', 'p_green'), M('d', 'p_dead'); full, shag, lean = ((1., 1., .10), (.85, .35, .22), (1.15, 1.8, .06), (.75, .15, .30), (1.05, 2.4, .12), (.95, .7, -.2))[kind % 6]
    def fan(m, az, el, L, R, droop, n=26, z0=0., fold=0.):
        ca, sa = math.cos(az), math.sin(az); out = np.array([ca, sa, 0]); up = np.array([0, 0, 1.]); D = out*math.cos(el)+up*math.sin(el); side = np.array([-sa, ca, 0]); N = np.cross(side, D); s = np.linspace(0, 1, 6); b0 = np.array([0, 0, z0])+out*.10; pt = b0+(s*L)[:, None]*D-(s**2*L*.16)[:, None]*up; m.add(np.concatenate([pt-side*.012, pt+side*.012]), [(i, i+1, i+7, i+6) for i in range(5)]); o = pt[-1]; tw = rng.normal(0, .35)
        for k in range(n):
            a = (k/(n-1)-.5)*4.1*(1-fold)+rng.normal(0, .04); dr = D*math.cos(a)+(side*math.cos(tw)+N*math.sin(tw))*math.sin(a); l = R*(.80+.20*math.cos(a*.8))*rng.uniform(.88, 1.08); w = .028*R/.8; q = np.cross(dr, N); q /= max(np.linalg.norm(q), 1e-6); s = np.array([0, .35, .62, .84, 1.]); ww = np.array([.35, 1, .9, .55, .06])*w; dz = -droop*(s**2.6)*l*rng.uniform(.6, 1.3); p = o+(s*l)[:, None]*dr+dz[:, None]*up; m.add(np.concatenate([p-q*ww[:, None], p+q*ww[:, None]]), [(i, i+1, i+6, i+5) for i in range(4)])
    n = int(50*full)
    for i in range(n): f = i/(n-1); fan(g, i*2.39996+rng.normal(0, .2), math.radians(86-118*f**.85)+rng.normal(0, .09)+lean*math.cos(i*2.4), rng.uniform(.55, .9) if f < .25 else rng.uniform(.9, 1.4), rng.uniform(.60, .95), .18+.45*f, 26, .10*(1-f))
    for i in range(7): fan(g, i*2.4, math.radians(80)+rng.normal(0, .06), rng.uniform(.35, .7), rng.uniform(.5, .7), .05, 14, .15, .75)      # young leaves still folded round the spear
    for i in range(int(26+42*shag)): z = -abs(rng.normal(0, .55))*shag; fan(d, i*2.39996+rng.normal(0, .3), math.radians(-52-34*rng.random()), rng.uniform(.45, .95), rng.uniform(.5, .8), .4, 16, z, .25)
    return g, d
def flat(m): return np.concatenate(m.V), np.concatenate(m.F)
def inst(ob, loc, rz=0., s=1., col=None, color=None, tilt=(0, 0)): o = bpy.data.objects.new(ob.name+'_i', ob.data); o.location = loc; o.rotation_euler = (tilt[0], tilt[1], rz); o.scale = (s,)*3 if np.isscalar(s) else s; col.objects.link(o); o.color = (*color, 1) if color is not None else (1, 1, 1, 1); return o
def ph(name, pick):
    """Load chosen Poly Haven meshes with their materials."""
    f = mats.PH+name+'/'+name+'.blend'
    with bpy.data.libraries.load(f) as (a, b): b.objects = [o for o in a.objects if o in pick]
    for o in b.objects:
        for ms in o.modifiers[:]: o.modifiers.remove(ms)
        o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.parent = None
    for m in {m for o in b.objects for m in o.data.materials if m}:          # seen from far off: colour and leaf shape are kept, the heavy normal and roughness scans are not
        for n in m.node_tree.nodes[:]:
            if n.type in ('NORMAL_MAP', 'DISPLACEMENT') or (n.type == 'TEX_IMAGE' and n.image and any(k in n.image.name for k in ('_nor_', '_rough', '_disp'))): m.node_tree.nodes.remove(n)
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = .62
    return {o.name.split('.')[0]: o for o in b.objects if o}
CARS = dict(suv=.42, sedan=.24, sedan80=.04, sedan83=.08, crew=.13, pickup=.09)
def real_car(name, MT, col, D=[None]):
    """One of the unmarked cars of data/cars.npz. Slots: paint, glass, coloured parts, red lamps, white lamps, chrome. The nose points to +x."""
    if D[0] is None: D[0] = np.load(DATA+'cars.npz')
    V, F, C, K = (D[0][name+'_'+k] for k in 'vtck'); V = V.astype('f8')/8000; C = C/255.; out_ = (K == 1) & (np.abs(V[F].mean(1)[:, 1]) > .84); K = np.where(out_, 4, K); lampc = K == 3; red = lampc & (C[:, 0] > .35) & (C[:, 1] < .45*C[:, 0]); white = lampc & (C.min(1) > .45) & (V[F].mean(1)[:, 0] > 0); slot = np.select([K == 0, K == 1, red, white, K == 4], [0, 1, 3, 4, 5], 2); C = np.where(C <= .04045, C/12.92, ((C+.055)/1.055)**2.4); C = C/(1+.9*C)
    o = mesh(bpy, 'car_'+name, V, np.zeros((0, 4), int), None, True, F, loc=(0, 0, -500), col=col); me = o.data; assert len(me.polygons) == len(F), (name, len(me.polygons), len(F))
    a = me.attributes.new('fcol', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', np.concatenate([C, np.ones((len(C), 1))], 1).astype('f4').ravel())
    for k in ('s_paint', 's_cglass', 's_part', 's_tail', 's_lens', 's_chrome'): me.materials.append(MT[k])
    me.polygons.foreach_set('material_index', slot.astype(np.int32)); me.set_sharp_from_angle(angle=math.radians(34)); return o
# ---------------------------------------------------------------- the build
KIND = ('suv', 'sedan', 'sedan80', 'sedan83', 'crew', 'pickup')
def town():
    """The buildings of data/town.npz, with the few outlines next to the church squared up by hand from the photograph."""
    L = [dict(o, g=Polygon(o['p'])) for o in np.load(DATA+'town.npz', allow_pickle=True)['parts']]
    def notched(x0, x1, y0, y1, sides, at, w=1.3, d=3.6):
        g = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        for s in sides: q = {'S': (at-w/2, at+w/2, y0-1, y0+d), 'N': (at-w/2, at+w/2, y1-d, y1+1), 'W': (x0-1, x0+d, at-w/2, at+w/2), 'E': (x1-d, x1+1, at-w/2, at+w/2)}[s]; g = g.difference(Polygon([(q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3])]))
        return g
    for g in (notched(-74.6, -58.4, 53.1, 79.0, 'NS', -66.5), notched(-49.4, -31.8, 52.7, 78.6, 'NS', -40.5), notched(-24.2, -5.8, 52.7, 78.6, 'NS', -15.5), notched(-74., -53.4, 83.8, 99.6, 'WE', 93.2, 2.4, 2.8)):
        c = [o for o in L if o['kind'] == 1 and o['g'].intersection(g).area > .5*g.area]
        if c: c[0]['g'] = g; c[0]['p'] = np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]
        L = [o for o in L if (c and o is c[0]) or o['g'].intersection(g).area < .4*o['g'].area]
    for o in L: o['g'] = shapely.geometry.polygon.orient(o['g']); o['p'] = np.array(o['g'].exterior.coords)[:-1]
    return L
CHURCH = Polygon([(EX+XW, YWL-.1), (EX+XE, YWL-.1), (EX+XE, YWL+DEP), (EX+XW, YWL+DEP)])
def zroof(o, x, y):
    """Height of a roof above the ground at plan points."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if o['lab'] is None: return np.full(x.shape, o['top'])
    h, w = o['lab'].shape; c, r = (x-o['x0'])/.25-.5, (o['y1']-y)/.25-.5; l = o['lab'][np.clip(np.round(r), 0, h-1).astype(int), np.clip(np.round(c), 0, w-1).astype(int)].astype(int)-1; q = o['pl'][l]; return q[..., 0]*c+q[..., 1]*r+q[..., 2]
def ridges(o):
    """Lines where two roof planes meet, as (a, b, convex)."""
    if o['lab'] is None or len(o['pl']) < 2: return []
    l = o['lab'].astype(int); R = {}
    for A, B, d in ((l[:, :-1], l[:, 1:], (0, .5)), (l[:-1], l[1:], (.5, 0))):
        for r, c in zip(*np.nonzero(A != B)): i, j = sorted((A[r, c], B[r, c])); R.setdefault((i, j), []).append((c+d[1], r+d[0]))
    out = []
    for (i, j), q in R.items():
        if len(q) < 7: continue
        p, s = o['pl'][i-1], o['pl'][j-1]; n = p[:2]-s[:2]; k = np.linalg.norm(n)
        if k < .03: continue
        n = n/k; e = (p[2]-s[2])/k; q = np.array(q, float); t = np.array([-n[1], n[0]]); dist = q@n+e; ok = np.abs(dist) < 3.
        if ok.sum() < 6: continue
        u = q[ok]@t; u0, u1 = np.percentile(u, 2), np.percentile(u, 98); P = np.stack([t*v-n*e for v in (u0-.5, u1+.5)]); z = P@p[:2]+p[2]; xy = np.stack([o['x0']+(P[:, 0]+.5)*.25, o['y1']-(P[:, 1]+.5)*.25, z], 1); m = q[ok].mean(0); side = ((l == i)*(np.stack(np.meshgrid(np.arange(l.shape[1]), np.arange(l.shape[0])), -1)@n+e)).sum(); conv = side*1. < 0      # plane i falls away on its own side
        c_ = LineString(xy[:, :2]).intersection(o['g'].buffer(.03))
        if c_.is_empty or c_.geom_type != 'LineString' or c_.length < 1.: continue
        e_ = np.array(c_.coords)[[0, -1]]; w = np.linalg.norm(e_-xy[0, :2], axis=1)/np.linalg.norm(xy[1, :2]-xy[0, :2]); out.append((*np.c_[e_, xy[0, 2]+(xy[1, 2]-xy[0, 2])*w], conv))
    return out
def fill(g, pts=None, area=None):
    """Triangles of a polygon, with optional extra points and a largest size."""
    import triangle as tr
    P, seg, holes = [], [], []
    for r in [g.exterior, *g.interiors]: c = np.array(r.coords)[:-1]; n = len(P); P += list(c); seg += [(n+i, n+(i+1) % len(c)) for i in range(len(c))]
    for r in g.interiors: holes.append(tuple(Polygon(r).representative_point().coords[0]))
    if pts is not None and len(pts): k = shapely.contains_xy(g.buffer(-.05), pts[:, 0], pts[:, 1]); P += list(pts[k])
    d = dict(vertices=np.array(P), segments=np.array(seg)); d.update(dict(holes=holes) if holes else {}); q = tr.triangulate(d, 'p'+('qa%.3f' % area if area else '')); V, T_ = q['vertices'], q['triangles']; a, b = V[T_[:, 1]]-V[T_[:, 0]], V[T_[:, 2]]-V[T_[:, 0]]; f = a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0] < 0; T_[f] = T_[f][:, ::-1]; return V, T_
def tri(m, V, T_, a=None): m.add(V, np.concatenate([T_, T_[:, 2:]], 1), a)
# Three lamps of the shared list stand in the driving lanes. The photograph shows the two real poles on their yellow bases, and the third belongs in the bed by the corner. They stand where they really are until the camera leaves the wall, then
# their light crosses over to the places the next part of the film has painted, so nothing doubles in the join. list x, y, true x, y
# The first one really stands at -11.7, -34.7, two metres beside the camera's way: there it would cover the name for two seconds and cross the roof line, so it stands at the end of the same row.
STAND = [(-29.64, -35.10, -22.93, -34.7), (-5.30, -43.24, -16.2, -52.1), (25.23, -24.42, 38., -33.)]
def real_lamps():
    """Lamps close to the church that stand there as lamps: x, y, height, light r g b in kilolumens, kind. The front of the church has its own."""
    L = np.load(DATA+'night_lamps.npz')['L'].astype('f8'); import far; L[:, :2] = far.to_plan(L[:, :2]); L = far.calm(L); d = np.hypot(L[:, 0]-EX, L[:, 1]-EY); k = (d < REAL) & (L[:, 6] < 4); L = L[k]
    front = (L[:, 6] >= 2) & (L[:, 0] > EX+XW-2) & (L[:, 0] < EX+XE+1) & (L[:, 1] < YWL+2) & (L[:, 1] > EY-7); dim = (L[:, 6] < 2) & (L[:, 0] > 30) & (L[:, 0] < 85) & (L[:, 1] < -112); return L[~front & ~dim]
def build(MT, PAR, trees=True):
    if not os.path.exists(CACHE+'blk_wide.png'): site_maps()
    import far; site_mats(MT, PAR); col = S.coll('site'); lib = S.coll('site_lib'); rng = rs(4); gz0 = S.gz; G_ = far.ground()[1]
    def gz(x, y):
        """Ground height anywhere in the block: the fine survey near the church, the wide one further out."""
        x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.clip((BW-y)*2-.5, 0, 2558.9), np.clip((x+BW)*2-.5, 0, 2558.9); a, b = i.astype(int), j.astype(int); u, v = i-a, j-b; w = (G_[a, b]*(1-v)+G_[a, b+1]*v)*(1-u)+(G_[a+1, b]*(1-v)+G_[a+1, b+1]*v)*u; k = np.clip(np.minimum(np.minimum(x+139, 111-x), np.minimum(y+144, 114-y))/6, 0, 1); return gz0(x, y)*k+w*(1-k)
    # ground sheet, beds and walks raised behind their curbs
    fan = getattr(build, 'fan', False); allp = unary_union([p.buffer(-.28) for p in GRAVEL+WALK]); sm = lambda q, a, b: np.clip((q-a)/(b-a), 0, 1)
    def sheet(name, xs, ys, cut_):
        X, Y = np.meshgrid(xs, ys); up = shapely.contains_xy(allp, X, Y)*.13; Z = gz(X, Y)+up; ld = YWL-Y; rim = np.where(ld < 25.7, S.lot_half(ld)-np.abs(X-EX), 0); Z = Z-.09*sm(rim, .05, .5)*(ld > 2.)*fan; i = np.arange(X.size).reshape(X.shape); q = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1); a, b = X[:-1, :-1], Y[:-1, :-1]; mesh(bpy, name, np.stack([X, Y, Z], -1).reshape(-1, 3), q[~cut_(a, b)], MT['ground'], True, loc=(0, 0, 0), col=col)
    bx = far.BOX; inner = lambda a, b: (a > EX+XW+.6) & (a < EX+XE-1) & (b > YWL+.6) & (b < YWL+DEP-1); sheet('ground', np.arange(bx[0]-2, bx[1]+2.1, .5), np.arange(bx[3]+2, bx[2]-2.1, -.5), inner); sheet('ground2', np.arange(-BH, BH+.1, 1.), np.arange(BH, -BH-.1, -1.), lambda a, b: (a > bx[0]-1.9) & (a < bx[1]+1.1) & (b < bx[3]+1.1) & (b > bx[2]-1.9))
    P = {k: M(k, k, k in ('s_tyre', 's_rim', 's_pole')) for k in ('s_tan', 's_tan2', 's_grey', 's_white', 's_brown', 's_block', 's_curb', 's_rtile', 's_flat', 's_wall', 's_glass', 's_warm', 's_led', 's_pack', 's_packw', 's_redl', 's_pole', 's_dark', 's_metal', 's_duct', 's_plastic')}
    for p in GRAVEL+WALK:                                 # curbs round every bed and walk
        L = p.length; n = max(8, int(L/.7)); pts = np.array([p.exterior.interpolate(k*L/n).coords[0] for k in range(n+1)]); t = np.roll(pts[:-1], -1, 0)-np.roll(pts[:-1], 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.stack([t[:, 1], -t[:, 0]], 1); sg = 1 if p.exterior.is_ccw else -1; nn = np.vstack([nn, nn[:1]])*sg; g_ = gz(pts[:, 0], pts[:, 1]); G = [np.concatenate([pts+nn*o, (g_+z)[:, None]], 1) for o, z in ((.02, -.10), (.0, .11), (-.03, .145), (-.15, .148), (-.16, .05))]; P['s_curb'].grid(np.array(G), flip=sg < 0)
    # ---- buildings ----
    TW = town(); tree_ = shapely.STRtree([o['g'] for o in TW]); solid = [o['g'] for o in TW if o['kind'] != 2]+[CHURCH.buffer(.3)]; solid_u = prep(unary_union(solid))
    def frame_(a, b, z): L = np.linalg.norm(b-a); d = (b-a)/L; n_ = np.array([d[1], -d[0]]); return L, d, n_, (np.array([[d[0], -n_[0], 0], [d[1], -n_[1], 0], [0, 0, 1]]), np.array([*a, z]))
    def pane_(xf, x0, x1, z0, z1, a, off=.04, bars=1, trim='s_white'):
        P['s_glass'].rbox(x0, x1, -off, .02, z0, z1, r=0, a=(*a, 1), xf=xf, skip='N'); f = .06
        for q in ((x0-f, x0, z0-f, z1+f), (x1, x1+f, z0-f, z1+f), (x0-f, x1+f, z1, z1+f), (x0-f, x1+f, z0-f, z0)): P[trim].rbox(q[0], q[1], -off-.045, .02, q[2], q[3], r=0, xf=xf)
        for k in range(1, bars+1): u = x0+(x1-x0)*k/(bars+1); P[trim].rbox(u-.02, u+.02, -off-.02, .0, z0, z1, r=0, xf=xf)
    def mood(p=.42, s=1.):
        """One room behind a window: dark or lit, how it is lit, and what hangs in front of the glass."""
        on = rng.random() < p; tv = rng.random() < .10; hue = rng.uniform(.9, 1.) if tv else (rng.uniform(0, .5) if rng.random() < .78 else rng.uniform(.62, .85)); return ((rng.uniform(.10, .75)**1.2*(.35 if tv else 1.)*s if on else 0.), hue, rng.random())
    def apartment(o, z0):
        p = np.array(o['g'].buffer(-.45, join_style=2).exterior.coords)[:-1]; p = p if Polygon(p).exterior.is_ccw else p[::-1]
        for a, b in zip(p, np.roll(p, -1, 0)):
            L, d, n_, xf = frame_(a, b, z0)
            if L < 2.2 or solid_u.contains(Point(*((a+b)/2+n_*1.6))): continue
            top = float(np.min(zroof(o, *(a+(b-a)*np.linspace(.1, .9, 7)[:, None]).T))); fl = max(1, int((top+.2)//2.7)); x = rng.uniform(.5, .9); plan = []
            while x < L-1.3: w = rng.choice([1.5, 1.2, .9, 2.4], p=[.4, .25, .1, .25]); w = min(w, L-x-.4); plan.append((x, w)); x += w+rng.uniform(1.1, 2.3)
            for f in range(fl):
                for x, w in plan:
                    zb = f*2.75+.3
                    if w > 2.:                                # sliding door with a balcony or a patio
                        pane_(xf, x, x+w, zb+.05, zb+2.1, mood(.5)); P['s_wall'].rbox(x-.35, x+w+.35, -1.45, 0, zb-.18, zb, r=0, a=(*o['wall'], 1), xf=xf)
                        for u in (x-.3, x+w+.3): P['s_white'].rbox(u-.06, u+.06, -1.42, -1.30, 0 if f else zb, zb+(1.05 if f == fl-1 else 2.6), r=0, xf=xf)
                        if f:
                            P['s_dark'].rbox(x-.3, x+w+.3, -1.40, -1.35, zb+1.0, zb+1.05, r=0, xf=xf)
                            for u in np.arange(x-.2, x+w+.3, .14): P['s_dark'].rbox(u-.009, u+.009, -1.385, -1.365, zb, zb+1.0, r=0, xf=xf)
                    else: h_ = 1.25 if w > 1. else .6; pane_(xf, x, x+w, zb+2.05-h_, zb+2.05, mood(.38))
        if o['g'].area > 300 and o['p'][:, 1].max()-o['p'][:, 1].min() > 24:      # the open stair in the notch at either end
            x0, y0, x1, y1 = o['g'].bounds; xm = (x0+x1)/2-(.4 if x0 > -30 else 0)
            for ye, s in ((y0, 1), (y1, -1)):
                for k in range(15): y = ye+s*(-.6+k*.27); P['s_white'].rbox(xm-.55, xm+.55, min(y, y+s*.29), max(y, y+s*.29), z0+.10+k*.18, z0+.16+k*.18, r=0)
                for u in (-.58, .55): P['s_dark'].rod([(xm+u, ye-s*.6, z0+1.0), (xm+u, ye+s*3.3, z0+3.7)], .025, 6)
                P['s_wall'].rbox(xm-.65, xm+.65, *sorted((ye+s*3.3, ye+s*4.4)), z0+2.75, z0+2.9, r=0, a=(*o['wall'], 1)); P['s_warm'].rbox(xm-.14, xm+.14, *sorted((ye+s*3.55, ye+s*3.7)), z0+2.45, z0+2.55, r=0)
    def shop(o, z0):
        p = o['p']; big_ = o['g'].area > 120
        for a, b in zip(p, np.roll(p, -1, 0)):
            L, d, n_, xf = frame_(a, b, z0)
            if L < 2.5 or not big_: continue
            faces = n_[1] < -.7 or (n_[0] < -.7 and 0 < a[0] < 8)
            blocked = solid_u.contains(Point(*((a+b)/2+n_*1.2)))
            if blocked: continue
            if faces and o['top'] < 9:
                u0 = .5
                while u0 < L-2.5:                  # one shop after another: a plaster pier, glass in dark bars over a low sill, most of them closed with one lamp left on at the back
                    w = min(rng.uniform(5., 9.), L-u0-.5); n = max(1, int(round((w-.7)/1.5))); open_ = rng.random() < .28; lit = rng.uniform(.16, .42) if open_ else rng.choice([0., .012, .03, .06]); hue, bl = rng.uniform(.2, .8), rng.random()
                    for k in range(n): x0, x1 = u0+.35+k*(w-.7)/n, u0+.35+(k+1)*(w-.7)/n; dr = k == n//2; pane_(xf, x0+.04, x1-.04, .08 if dr else .45, 2.70, (lit*rng.uniform(.8, 1.2), hue, bl), bars=0, trim='s_dark')
                    P['s_dark'].rbox(u0+.35, u0+w-.35, -.075, .0, 2.16, 2.22, r=0, xf=xf); P['s_grey'].rbox(u0-.35, u0+.35, -.16, .02, 0, 3.0, r=.02, xf=xf); u0 += w
                P['s_grey'].rbox(u0-.35, u0+.35, -.16, .02, 0, 3.0, r=.02, xf=xf); P['s_grey'].rbox(.1, L-.1, -1.45, .0, 3.0, 3.28, r=.03, res=1.5, xf=xf); P['s_metal'].rbox(.06, L-.06, -1.49, -1.44, 3.22, 3.32, r=.005, xf=xf)
            else:
                for u in np.arange(rng.uniform(2, 5), L-2, rng.uniform(9, 16)): P['s_brown'].rbox(u, u+1.0, -.03, .02, .1, 2.2, r=0, xf=xf); P['s_white'].rbox(u-.07, u+1.07, -.05, .0, 2.2, 2.28, r=0, xf=xf)
                for u in np.arange(rng.uniform(1, 4), L-1, 7.5): P['s_metal'].rbox(u, u+.10, -.12, 0, .2, o['top']-.1, r=0, xf=xf); P['s_metal'].rbox(u-.12, u+.22, -.20, 0, o['top']-.35, o['top']-.05, r=0, xf=xf)
            P['s_wall'].rbox(0, L, -.035, .02, o['top']-.75, o['top']-.60, r=0, a=(*np.minimum(np.array(o['wall'])*1.12, .8), 1), xf=xf)
    WCOL = [(.50, .40, .29), (.55, .46, .36), (.46, .35, .25), (.52, .45, .37), (.58, .50, .40)]
    for o in TW:
        g = o['g']; c = np.array(o['col'], float); r = rs(int(abs(g.centroid.x*7)+abs(g.centroid.y*13))); near = np.hypot(g.centroid.x-EX, g.centroid.y-EY) < 170; z0 = float(np.min(gz(o['p'][:, 0], o['p'][:, 1]))); zc = float(gz(g.centroid.x, g.centroid.y)); o['wall'] = tuple(np.array(WCOL[r.integers(5)] if o['kind'] else ((.55, .50, .43), (.50, .48, .45), (.60, .57, .52))[r.integers(3)])*r.uniform(.92, 1.06)); o['z0'] = zc
        if o['kind'] == 0:
            if g.area < 46 and o['top'] < 4.6:            # a trailer or a container that stands there
                x0, y0, x1, y1 = g.bounds; P['s_white'].rbox(x0+.3, x1-.3, y0+.3, y1-.3, zc+.5, zc+3.3, r=.06, seg=2); P['s_dark'].rbox(x0+.5, x1-.5, y0+.5, y1-.5, zc, zc+.5, r=0); continue
            inn = g.buffer(-.28, join_style=2); par = .5 if g.area > 60 else .12; top = zc+o['top']
            if inn.is_empty or inn.geom_type != 'Polygon': continue
            for q, z_, inw in ((g, (z0-.4, top+par), False), (inn, (top, top+par), True)):
                e = np.array(q.exterior.coords)[:-1]; e = e if q.exterior.is_ccw else e[::-1]
                for a, b in zip(e, np.roll(e, -1, 0)): n = max(1, int(np.linalg.norm(b-a)/3)); s = np.linspace(0, 1, n+1)[:, None]; w = a+(b-a)*s; P['s_wall'].grid(np.array([np.concatenate([w, np.full((n+1, 1), z)], 1) for z in (z_ if not inw else z_[::-1])]), a=(*o['wall'], 1))
            V, T_ = fill(g.difference(inn)); tri(P['s_white'], np.c_[V, np.full(len(V), top+par)], T_); V, T_ = fill(inn, None, 6.); tri(P['s_flat'], np.c_[V, top+.02*np.sin(V[:, 0]*.5)*np.sin(V[:, 1]*.43)], T_, (*np.clip(c, .05, .7), 1)); o['deck'] = top
            if near: shop(o, zc)
            continue
        # pitched roofs and canopies
        R = ridges(o); pts = [a+(b-a)*s for a, b, cv in R for s in np.linspace(0, 1, max(2, int(np.linalg.norm(b-a)/.45)))]; V, T_ = fill(g, np.array(pts)[:, :2] if pts else None, .5 if near else 1.4); Z = zc+zroof(o, V[:, 0], V[:, 1])
        if pts:
            from scipy.spatial import cKDTree; q = np.array(pts); dd, ii = cKDTree(q[:, :2]).query(V); Z = np.where(dd < .02, zc+q[ii, 2], Z)
        sail = o['kind'] == 2 and 55 < g.centroid.x < 76 and g.centroid.y < 20; m_ = P['s_rtile'] if not sail else P['s_wall']; tint = np.clip(c*(1.08 if not sail else 1.), .04, .75); tri(m_, np.c_[V, Z], T_, (*tint, 1)); e = np.array(g.exterior.coords)[:-1]; n_ = len(e); th = .20 if o['kind'] == 1 else .16
        for a, b in zip(e, np.roll(e, -1, 0)): n = max(1, int(np.linalg.norm(b-a)/.6)); s = np.linspace(0, 1, n+1)[:, None]; w = a+(b-a)*s; zz = zc+zroof(o, *(w+(np.array(g.representative_point().coords[0])-w)*.01).T); P['s_white' if o['kind'] == 1 else 's_tan'].grid(np.stack([np.c_[w, zz-th], np.c_[w, zz+.01]]))
        for a, b, cv in R:
            if cv and near: s = np.linspace(0, 1, max(2, int(np.linalg.norm(b-a)/.4)))[:, None]; L_ = a+(b-a)*s+[0, 0, zc+.0]; P['s_rtile'].rod(L_, .105, 8, a=(*tint*.95, 1))
        if o['kind'] == 1:
            q = g.buffer(-.45, join_style=2)
            if q.is_empty or q.geom_type != 'Polygon': continue
            e = np.array(q.exterior.coords)[:-1]; e = e if q.exterior.is_ccw else e[::-1]
            for a, b in zip(e, np.roll(e, -1, 0)): n = max(1, int(np.linalg.norm(b-a)/.7)); s = np.linspace(0, 1, n+1)[:, None]; w = a+(b-a)*s; P['s_wall'].grid(np.stack([np.c_[w, np.full(n+1, z0-.4)], np.c_[w, zc+zroof(o, *w.T)-.03]]), a=(*o['wall'], 1))
            if near and g.area > 90 and g.centroid.x < 200: apartment(o, zc)
        else:
            q = g.buffer(-.35, join_style=2); L = q.exterior.length if q.geom_type == 'Polygon' and not q.is_empty else 0
            for k in range(int(max(4, L/4.2)) if L else 0): x, y = q.exterior.interpolate(k*L/max(4, L/4.2)).coords[0]; P['s_white'].rod([(x, y, zc-.1), (x, y, zc+float(zroof(o, x, y))-.1)], .07, 8)
    for x0, x1, y0, y1 in ((-36.4, -33.9, -5.8, 2.9),): z = float(gz(x0, y0)); P['s_white'].rbox(x0, x1, y0, y1, z+.5, z+3.2, r=.06, seg=2); P['s_dark'].rbox(x0+.2, x1-.2, y0+.2, y1-.2, z, z+.5, r=0)
    z = float(gz(-26.6, 94.6)); MT['s_water'] = (lambda t: t.out(t.bsdf(t.scale((.10, .50, .52), t.mr(t.noise(t.P, 1.6, 5, .7), .3, .7, .8, 1.15)), .08, t.bump(t.noise(t.P, 3., 3), .02), spec=.5, Emission_Color=(.05, .55, .60, 1.), Emission_Strength=t.mul(PAR['city'](t), .10))))(mats.T(bpy, 's_water')); P['s_water'] = M('w', 's_water').rbox(-32.2, -21.1, 92.1, 97.1, z-.2, z+.04, r=.0); P['s_curb'].rbox(-32.5, -20.8, 91.8, 97.4, z-.2, z+.02, r=.01)
    def front_(a, b, z0, z1, g0, off=.03, bay=1.5, lit=.5, fr=.05):
        """A run of glass with upright bars from point a to b, facing right of the direction."""
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b-a); d = (b-a)/L; n_ = np.array([d[1], -d[0]]); R = np.array([[d[0], -n_[0], 0], [d[1], -n_[1], 0], [0, 0, 1]]); T_ = np.array([*a, g0]); nb = max(1, int(round(L/bay)))
        for k in range(nb): lv = float(rng.random() < .75)*lit*rng.uniform(.35, 1.2); P['s_glass'].rbox(k*L/nb+.02, (k+1)*L/nb-.02, -off, .02, z0, z1, r=0, a=(lv, rng.random(), 0, 1), xf=(R, T_), skip='N')
        for k in range(nb+1): P['s_dark'].rbox(k*L/nb-fr/2, k*L/nb+fr/2, -off-.04, .02, z0, z1, r=0, xf=(R, T_))
        for z in (z0, z1): P['s_dark'].rbox(-fr/2, L+fr/2, -off-.04, .02, z-fr/2, z+fr/2, r=0, xf=(R, T_))
    rng2 = rs(9); P['tl'] = M('tl', 'tile', True); P['mt'] = M('mt', 'mortar', True); tl, mt = P['tl'], P['mt']
    def unit(x, y, z, sx=2.5, sy=1.5, h=1.15, rz=0., tail=True):
        """Packaged roof unit: curb, cabinet with panel seams, louvres, fan guard, hood, duct elbow, pipe."""
        c, s = math.cos(rz), math.sin(rz); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); xf = (R, np.array([x, y, z])); B = lambda k, *q, **kw: P[k].rbox(*q, xf=xf, **{'r': .012, **kw}); B('s_metal', -sx/2+.1, sx/2-.1, -sy/2+.1, sy/2-.1, -.1, .32); B('s_duct', -sx/2, sx/2, -sy/2, sy/2, .30, .30+h)
        for k in np.linspace(-sx/2+sx/4, sx/2-sx/4, 3): B('s_dark', k-.006, k+.006, -sy/2-.004, sy/2+.004, .34, .28+h, r=0)
        for k in range(12): B('s_dark', sx/2-.72, sx/2-.06, -sy/2-.012, -sy/2+.01, .42+k*.066, .45+k*.066, r=0); B('s_dark', sx/2-.01, sx/2+.012, -sy/2+.1, sy/2-.1, .42+k*.066, .45+k*.066, r=0)
        C = M('c', 'x'); C.lathe([(.44, 0), (.44, .06), (.40, .10), (.38, .10), (.38, .02), (0, .02)], (sx/2-.55, 0, .30+h), 2, 28); P['s_dark'].add(C.V[0]@R.T+xf[1], C.F[0])
        for r_ in (.12, .2, .28, .36): C = M('c', 'x'); th = np.linspace(0, 2*np.pi, 25); C.rod(np.stack([sx/2-.55+r_*np.cos(th), r_*np.sin(th), 0*th+.40+h], 1), .006, 5, False); P['s_metal'].add(C.V[0]@R.T+xf[1], C.F[0])
        B('s_duct', -sx/2-.34, -sx/2+.02, -sy/2+.15, sy/2-.15, .62, .62+h*.5)
        if tail: B('s_duct', -.42, .42, -sy/2-1.25, -sy/2+.02, .34, .96); B('s_duct', -.42, .42, -sy/2-1.9, -sy/2-1.22, -.08, .97); B('s_metal', -.45, .45, -sy/2-.64, -sy/2-.60, .31, .99, r=0)
        P['s_metal'].rod(np.array([(sx/2+.02, .3, .55), (sx/2+.3, .3, .55), (sx/2+.32, .3, .05), (sx/2+.32, 2.6, .05)])@R.T+xf[1], .022, 8); P['s_pole'].rod(np.array([(sx/2-.2, sy/2+.02, .5), (sx/2-.2, sy/2+.35, .5), (sx/2-.2, sy/2+.37, .02), (sx/2-1.5, sy/2+1.4, .02)])@R.T+xf[1], .016, 8)
    for o in TW:
        for x, y, a, b, h in o['mach']:
            if 'deck' in o and np.hypot(x-EX, y-EY) < 260: unit(x, y, o['deck'], float(np.clip(a, 1.1, 3.4)), float(np.clip(b, 1., 2.4)), float(np.clip(h*.85, .5, 1.7)), rng.choice([0, math.pi]), False)
    # block wall behind the lots, low wall and chain link at the west corner
    for a, b, h in (((-110, 34.6), (35, 34.0), 1.9), ((-32.2, -11.5), (-32.2, -16.2), .75), ((55, 33), (110, 33), 1.9)):
        a, b = np.array(a), np.array(b); L = np.linalg.norm(b-a); d = (b-a)/L; R = np.array([[d[0], -d[1], 0], [d[1], d[0], 0], [0, 0, 1]])
        for k in np.arange(0, L, 4.): e = min(k+4, L); p = a+d*k; z = float(gz(*p)); P['s_block'].rbox(0, e-k-.01, -.1, .1, -.3, h, r=.006, xf=(R, np.array([*p, z]))); P['s_block'].rbox(0, e-k-.01, -.13, .13, h, h+.06, r=.01, xf=(R, np.array([*p, z])))
    # ---- the church roof: deck with ridge, seams, drains, patches, units, pipes ----
    x0, x1, y0, y1 = EX+XW+.28, EX+XE-.28, YWL+.28, YWL+DEP-.28; U, V = np.meshgrid(np.linspace(x0, x1, 150), np.linspace(y0, y1, 110)); Zr = 5.58+.52*(1-np.abs((V-(y0+y1)/2)/((y1-y0)/2)))**1.0; Zr = Zr+.012*fbm(110, 150, 26, 60, 3)
    mesh(bpy, 'church_roof', np.stack([U, V, Zr], -1).reshape(-1, 3), (lambda i: np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1))(np.arange(U.size).reshape(U.shape)), roofmat(MT), True, loc=(0, 0, 0), col=col); zr = lambda y: 5.58+.52*(1-abs((y-(y0+y1)/2)/((y1-y0)/2)))
    px = [(292, 318), (735, 323), (1148, 330), (478, 402), (764, 478), (1110, 480), (255, 550), (284, 750), (544, 797), (727, 757), (1077, 762)]; xf_ = np.load(DATA+'map_to_plan.npz')
    for k, (u, v) in enumerate(px):
        p = xf_['R']@np.array([u/26-34, 24-v/26])+xf_['t']; big = k not in (3, 8); unit(p[0], p[1], zr(p[1]), 2.6 if big else 1.4, 1.75 if big else 1., 1.25 if big else .8, rng.normal(0, .01)+(0 if k % 3 else math.pi), big)
    for _ in range(16): x, y = rng.uniform(x0+2, x1-2), rng.uniform(y0+2, y1-2); z = zr(y); r_ = rng.choice([.04, .055, .08]); P['s_metal'].rod([(x, y, z-.02), (x, y, z+rng.uniform(.3, .7))], r_, 14); P['s_dark'].lathe([(r_*2.6, 0), (r_*1.3, .10), (r_, .11)], (x, y, z), 2, 16)
    for y in (y0+4.6, y0+13.4, y0+24.): 
        pts = [(x, y+.05*math.sin(x*1.7), zr(y)+.10) for x in np.arange(x0+3, x1-3, 1.)]; P['s_metal'].rod(pts, .021, 8)
        for x in np.arange(x0+3, x1-3, 2.4): P['s_block'].rbox(x-.10, x+.10, y-.12, y+.12, zr(y), zr(y)+.075, r=.006)
    for x, y in ((x0+9, y0+18), (x0+30, y0+9.6), (x0+21.6, y0+26.5)): P['s_metal'].rbox(x-.55, x+.55, y-.5, y+.5, zr(y), zr(y)+.34, r=.02); P['s_metal'].rbox(x-.6, x+.6, y-.55, y+.55, zr(y)+.33, zr(y)+.40, r=.02)      # hatches and curbs
    # east wing: porch with tile roof
    ex = EX+XE; g0 = float(gz(ex+2.4, -7)); P['s_grey'].rbox(ex, ex+4.6, -11.6, -1.0, g0-.2, g0+3.0, r=.02, res=.6); front_((ex+4.62, -10.8), (ex+4.62, -1.6), .15, 2.4, g0, bay=1.5, lit=0.); roof_tiles(tl, mt, (ex+5.2, -12.4, g0+3.1), (ex+5.2, -.2, g0+3.1), (ex, -.2, g0+4.9), (ex, -12.4, g0+4.9), rng2)
    # ---- lamps: every light near the church hangs on something ----
    from mathutils import Vector
    PT, PC = [{q: M(q, q, q == 's_pole') for q in ('s_block', 's_yel', 's_pole', 's_metal', 's_led')} for _ in range(2)]
    def pole(P, x, y, h, z, kind, k, cl, tag, base=False):
        ave = -112 < y < -79; side_ = 40 < x < 58 and y > -76; arm = 2.4 if kind == 0 else .55; az = (-math.pi/2 if y > -96 else math.pi/2) if ave else ((math.pi if x > 49 else 0.) if side_ else rs(int(abs(x*31+y*17))).uniform(0, 6.28)); arm = 2.4 if ave or side_ else arm; d = np.array([math.cos(az), math.sin(az)]); q = np.array([x, y])-d*arm
        if solid_u.contains(Point(*q).buffer(.3)): q = np.array([x, y])+d*arm; d = -d
        g0 = float(gz(*q)); H_ = z+h; P['s_yel' if base else 's_block'].lathe([(0, .5), (.24, .5), (.27, .45), (.27, -.3)] if not base else [(0, .78), (.29, .78), (.325, .745), (.33, .05), (.33, -.3)], (*q, g0), 2, 28); P['s_pole'].rod([(*q, g0+.4), (*q, g0+(H_-g0)*.5), (*q, H_-.35)], .095, 14, taper=[1, .8, .6]); s = np.linspace(0, 1, 9); P['s_pole'].rod([(q[0]+d[0]*arm*a, q[1]+d[1]*arm*a, H_-.4+.45*math.sin(a*math.pi/2)) for a in s], .045 if arm > 1 else .06, 10); R = np.array([[d[0], -d[1], 0], [d[1], d[0], 0], [0, 0, 1]]); e = np.array([x, y, H_+.05]); L2, W2 = (.38, .17) if kind == 0 else (.29, .24); P['s_metal'].rbox(-L2, L2, -W2, W2, -.06, .07, r=.03, seg=2, xf=(R, e)); P['s_led'].rbox(-L2+.08, L2-.08, -W2+.05, W2-.05, -.068, -.055, r=0, xf=(R, e)); S.lamp(col, 'AREA', e+[0, 0, -.12]-np.array(ORG), 264*k, .5, tuple(cl), rot=(0, 0, az), sy=.3, tag=tag)
    LP = real_lamps(); edges = [(a, b, o) for o in [dict(p=np.array(CHURCH.exterior.coords)[:-1][::(1 if CHURCH.exterior.is_ccw else -1)], z0=None, top=6.4)]+[o for o in TW if o['kind'] < 2] for a, b in zip(o['p'], np.roll(o['p'], -1, 0))]; EA, EB = np.array([e[0] for e in edges]), np.array([e[1] for e in edges])
    for x, y, h, *c, kind, _ in LP:
        k = max(c); cl = np.array(c)/k; z = float(gz(x, y))
        if kind >= 2:
            t = np.clip((((np.array([x, y])-EA)*(EB-EA)).sum(1))/np.maximum(((EB-EA)**2).sum(1), 1e-6), 0, 1); f = EA+(EB-EA)*t[:, None]; d = np.hypot(f[:, 0]-x, f[:, 1]-y); i = int(np.argmin(d)); a, b, o = edges[i]
            if d[i] > 7: continue
            u = (b-a)/np.linalg.norm(b-a); n_ = np.array([u[1], -u[0]]); s_ = float(np.clip(t[i]*np.linalg.norm(b-a), .8, max(np.linalg.norm(b-a)-.8, .8))); p = a+u*s_; h = min(h, o['top']-.7)
            own = CHURCH.distance(Point(x, y)) < 5; k = min(k, 1.7 if own else 3.)        # a wall lamp gives two or three kilolumens, the church's no more than the neighbours'. The church's come on when it wakes
            xf = (np.array([[u[0], -n_[0], 0], [u[1], -n_[1], 0], [0, 0, 1]]), np.array([*p, z+h])); P['s_dark'].rbox(-.17, .17, -.20, .02, -.10, .12, r=.02, xf=xf); P['s_packw' if own else 's_pack'].rbox(-.13, .13, -.18, -.03, -.108, -.099, r=0, xf=xf); v = Vector((n_[0]*.62, n_[1]*.62, -.78)); S.lamp(col, 'AREA', np.array([*(p+n_*.34), z+h-.16])-np.array(ORG), 264*k, .28, tuple(cl), rot=v.to_track_quat('-Z', 'Y').to_euler(), sy=.12, tag='poolW' if own else 'pool'); continue
        home = [q for q in STAND if math.hypot(x-q[0], y-q[1]) < 1.]
        if not home: pole(P, x, y, h, z, kind, k, cl, 'pool'); continue
        pole(PC, x, y, h, z, kind, k, cl, 'poolC'); pole(PT, *home[0][2:], h, z, kind, k, cl, 'poolT', True)
    def signal(x, y, az, L):
        z = float(gz(x, y)); d = np.array([math.cos(az), math.sin(az)]); P['s_pole'].rod([(x, y, z), (x, y, z+6.2)], .15, 16, taper=[1, .8]); pt_ = [(x+d[0]*L*q, y+d[1]*L*q, z+5.9+.45*math.sin(q*math.pi/2)) for q in np.linspace(0, 1, 8)]; P['s_pole'].rod(pt_, .075, 12, taper=np.linspace(1, .55, 8)); n_ = np.array([-d[1], d[0]])
        for q in (.45, .7, .97):
            c = np.array([x+d[0]*L*q, y+d[1]*L*q, z+6.25]); R = np.array([[d[0], n_[0], 0], [d[1], n_[1], 0], [0, 0, 1]]); P['s_dark'].rbox(-.17, .17, -.11, .11, -.58, .52, r=.02, xf=(R, c))
            for k in range(3): P['s_redl' if k == 0 else 's_dark'].rbox(-.10, .10, .108, .114, .25-k*.34, .45-k*.34, r=0, xf=(R, c))
    signal(41.2, -80.2, -math.pi/2, 7.5); signal(61.6, -112.4, math.pi/2, 7.5)
    # utility boxes, hydrant, sign posts, bins, bollards
    for x, y, w_, h in ((-23, -74.4, .9, 1.2), (-21.6, -74.4, .6, .9), (36.8, -28.6, 1.1, 1.3), (30, 25.4, 1.8, 1.5), (-40, 21.6, 1.6, 1.5)): z = float(gz(x, y)); P['s_pole'].rbox(x-w_/2, x+w_/2, y-.35, y+.35, z, z+h, r=.02)
    for x, y in ((9.6, -13.2), (11.2, -13.2), (12.8, -13.2)): pass
    for k, m_ in list(P.items())+[('stand_true_'+q, w) for q, w in PT.items()]+[('stand_cosmos_'+q, w) for q, w in PC.items()]:
        if m_.V: V, F, bad, C = m_.arrays(); mesh(bpy, k if k.startswith('stand_') else 'site_'+k, V, F, MT[m_.mat], m_.smooth, tri_of(bad), C if m_.mat in ('s_glass', 's_rtile', 's_wall', 's_flat', 'tile') else None, loc=(0, 0, 0), col=col)
    movers = place_cars(MT, col, lib, gz, TW, solid_u, rng); palms = plants(MT, col, lib, rng, gz, TW) if trees else []
    return movers, palms
def place_cars(MT, col, lib, gz, TW, solid_u, rng):
    """Every parked car where the photograph has it, squared up with its row, and the traffic of the lamp list with its lamps on."""
    lib_ = {k: real_car(k, MT, lib) for k in KIND}; W_ = np.load(DATA+'block_wide.npz')['cars'].astype(float); T_ = np.load(DATA+'block.npz')['traffic'].astype(float); L = np.where(True, W_, W_); lin_ = lambda q: (lambda v: np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4))(np.clip(128+(np.asarray(q, float)-128)*1.25, 6, 245)/255)
    hand = [(14.6, -18.4, 90), (-4.6, -37.7, 90), (.6, -37.6, 90), (-3.4, -42.8, 0), (32, -43.4, 90), (24.4, -66.8, 90), (28, -67, 90), (31.4, -67.4, 90)]+[(x, -66.6, 90) for x in (-17.9, -12.4, -9.8, -7.1, -4.4, -1.6, 3.2)]; GC = [(200, 200, 196), (40, 42, 46), (120, 122, 126), (225, 225, 222), (90, 30, 28)]; L = np.concatenate([L, np.array([(x, y, math.radians(h), *GC[rng.integers(5)], rng.integers(6), 0) for x, y, h in hand])])
    beds = prep(unary_union(GRAVEL).buffer(-.6)); taken, grid, n = [], {}, 0; rows = stall_rows()
    for x, y, a, r, g, b, s, _ in L:
        near = abs(x) < 240 and abs(y) < 240
        if abs(x-EX) < 7.5 and -46 < y < YWL: continue        # nobody is parked where the camera rolls through
        if near and (beds.contains(Point(x, y)) or solid_u.contains(Point(x, y)) or (EX+XW-1 < x < EX+XE+8 and YWL-9 < y < YWL+DEP+1)): continue
        q = a/(math.pi/2); e = (q-round(q))*90; street = 40 < x < 58 and y > -78
        if -60 < y < 34 and x < 40 or abs(e) < 16: a = round(q)*math.pi/2+rng.normal(0, .018)
        if street:
            if (50.5 < x < 52) or (44 < x < 49 and -20 < y < 16): continue
            a = math.pi/2*(1 if x > 50 else -1)+rng.normal(0, .01); x = 53.6 if x > 50 else 44.2-.022*(y-10)*.0
        if -112 < y < -79 and near: continue
        for a0, a1, b0, b1, p, d in rows:                      # into the middle of its stall
            u, v = (x, y) if d == 0 else (y, x)
            if a0-.5 < u < a1+.5 and min(b0, b1)-1 < v < max(b0, b1)+1: u = a0+(math.floor((u-a0)/p)+.5)*p+rng.normal(0, .12); v = (b0+b1)/2+rng.normal(0, .22); x, y = (u, v) if d == 0 else (v, u); a = (math.pi/2 if d == 0 else 0.)+(math.pi if rng.random() < .5 else 0)+rng.normal(0, .02); break
        ca, sa = math.cos(a), math.sin(a); c4 = np.array([(x+ca*u-sa*v, y+sa*u+ca*v) for u, v in ((2.3, .95), (-2.3, .95), (-2.3, -.95), (2.3, -.95))]); pg = Polygon(c4); key = (int(x//6), int(y//6))
        if any(pg.intersects(o) for i in (-1, 0, 1) for j in (-1, 0, 1) for o in grid.get((key[0]+i, key[1]+j), [])): continue
        grid.setdefault(key, []).append(pg); n += 1
        if getattr(build, 'fan', False) and math.hypot(x-EX, y-EY) > 190: continue      # too far for the camera at the wall
        inst(lib_[KIND[int(s)]], (x, y, float(gz(x, y))+.01), a, 1., col, lin_((r, g, b)))
    mv = []
    for x, y, a, r, g, b, s, _ in T_:
        k = KIND[int(s)]; o = inst(lib_[k], (x, y, float(gz(x, y))+.01), a, 1., col, lin_((r, g, b)))
        for i, m_ in ((3, 's_redl'), (4, 's_head')): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = MT[m_]
        v = float(rng.uniform(12, 16)); mv.append((o, x, y, o.location.z, v*math.cos(a), v*math.sin(a)))
    print('cars', n, 'moving', len(mv), flush=True); return mv
def roofmat(MT):
    """A pale welded membrane as the 2024 photograph shows it: straight sheets, clean welds, faint rings where the last rain dried round the drains."""
    t = mats.T(bpy, 'croof'); P = t.P; x, y, z = t.sep(P); ub = t.vec(t.m('DIVIDE', t.add(x, BH), 2*BH), t.m('DIVIDE', t.add(y, BH), 2*BH)); q = t.tex(CACHE+'blk_any.png', ub, ext='EXTEND', cubic=True); q = t.mix(1., q, q, 'MULTIPLY'); lf = t.mr(t.n('RGBToBW', i0=q).outputs[0], .33, .47, .93, 1.06); yc = t.sub(y, YWL+DEP/2); s_ = t.m('PINGPONG', t.add(yc, 1.525), 1.525); s2 = t.m('PINGPONG', t.add(x, t.mul(t.m('FLOOR', t.m('DIVIDE', t.add(yc, 1.525), 3.05)), 4.7)), 7.6); ed = t.m('MINIMUM', s_, s2)
    c = t.scale((.425, .435, .415), t.mul(lf, t.mul(t.mr(t.noise(P, .30, 7, .62), .3, .7, .95, 1.04), t.mr(t.noise(P, 4., 7, .72), .35, .8, 1.02, .93)))); c = t.scale(c, t.mr(ed, .035, .085, 1.09, 1.)); c = t.scale(c, t.m('MULTIPLY_ADD', t.m('GREATER_THAN', ed, .010), .30, .70)); wob_ = t.mul(t.sub(t.noise(P, .55, 5, .6), .5), 2.6); dx = t.m('PINGPONG', t.add(x, 3.2), 7.3); dy = t.mul(t.sub(DEP/2-1.5, t.m('ABSOLUTE', yc)), 1.5); d = t.add(t.m('SQRT', t.add(t.mul(dx, dx), t.mul(dy, dy))), wob_)
    ring = lambda r, w: t.mul(t.mr(d, r-w, r), t.mr(d, r, r+w*.25, 1., 0.)); c = t.mix(t.mr(d, .2, 2.6, .30, 0.), c, (.27, .24, .19)); c = t.mix(t.add(t.mul(ring(2.7, .30), .30), t.mul(ring(1.7, .22), .26), ), c, (.20, .17, .13)); c = t.mix(t.mr(t.noise(t.mapv(P, (1., .25, 1.)), 1.1, 6, .7), .60, .85, 0., .20), c, (.26, .23, .18)); return t.out(t.bsdf(c, .62, t.bump(t.noise(P, 30., 5), .003), spec=.35), (.41, .41, .39))
def plants(MT, col, lib, rng, gz, TW):
    T_ = np.load(DATA+'trees.npy'); tr = ph('tree_small_02', ['tree_small_02_LOD1'])['tree_small_02_LOD1']; sh = ph('searsia_lucida', ['searsia_lucida_%s_LOD2' % k for k in 'abc']); sb = ph('searsia_burchellii', ['searsia_burchellii_small_LOD2', 'searsia_burchellii_medium_LOD2']); ot = ph('othonna_cerarioides', ['othonna_cerarioides_%s_LOD2' % k for k in 'bcd']); crowns = []
    for k in range(6): g, d = palm_crown(rs(40+k), k); a, b = flat(g); c, e = flat(d); V = np.concatenate([a, c]); F = np.concatenate([b, e+len(a)]); o = mesh(bpy, 'palm%d' % k, V, F, None, True, loc=(0, 0, -500), col=lib); o.data.materials.append(MT['p_green']); o.data.materials.append(MT['p_dead']); o.data.polygons.foreach_set('material_index', np.concatenate([np.zeros(len(b)), np.ones(len(e))]).astype(np.int32)); crowns.append(o)
    trunk = M('trunk', 'p_bark', True); palms, sway = [], []
    def palm(x, y, h):
        z = float(gz(x, y)); h *= rng.uniform(.88, 1.12); r = rng.uniform(.16, .24); a = rng.uniform(0, 6.28); b = abs(rng.normal(0, .05))*h; c = rng.normal(0, .02)*h; s = np.linspace(0, 1, 18); p = np.stack([x+math.cos(a)*b*s**2+math.sin(a)*c*np.sin(s*3.14), y+math.sin(a)*b*s**2-math.cos(a)*c*np.sin(s*3.14), z-.1+(h+.1)*s], 1); trunk.rod(p, r, 14, taper=1.45-.62*s**.35+.12*np.exp(-s*18)); lean = 2*b/h; q = .72*lean; o = inst(crowns[rng.integers(6)], tuple(p[-1]), rng.uniform(0, 6.28), rng.uniform(.78, 1.28)*np.array([1, 1, rng.uniform(.9, 1.15)]), col, tilt=(-q*math.sin(a), q*math.cos(a))); palms.append((x, y)); sway.append((o, o.rotation_euler[0], o.rotation_euler[1]))
    fixed = [(46.4, 11.8, 10.8), (44.6, 5.2, 12.4), (45, 9, 11.4), (42.6, -4.6, 12), (47.2, -7.8, 13), (43.2, -14.4, 11.6), (47.2, -18.2, 12.5), (45.4, -48.6, 11.2), (44.8, -53.4, 11.6), (47.8, -59.2, 10.9), (51.2, -60.2, 11), (49.8, -56.2, 11.2), (50.8, -71.2, 14.1), (45.6, -68, 11.4), (44.4, -74.8, 12), (53.4, 13.4, 10.2), (55, 5, 10.4), (65.8, -23.8, 11.1), (68.8, -23.8, 10.7), (60.2, -23.8, 10.6), (56.8, 9.2, 10.7)]
    foot = unary_union([o['g'] for o in TW]+[CHURCH]); foot1, foot0 = prep(foot.buffer(1.2)), prep(foot.buffer(.4))
    for q in fixed: palm(*q)
    def big(x, y, h, r): s = h/4.56; w = np.clip(r/(2.*s), .7, 1.6); inst(tr, (x, y, float(gz(x, y))-.05), rng.uniform(0, 6.28), (s*w, s*w*rng.uniform(.9, 1.1), s), col)
    import far; bx = far.BOX
    for x, y, h, r, nd in T_:
        if any(math.hypot(x-a, y-b) < 2.6 for a, b in palms) or foot1.contains(Point(x, y)) or (EX+XW-2 < x < EX+XE+6 and YWL-3.5 < y < YWL+DEP+1): continue
        if not (bx[0] < x < bx[1] and bx[2] < y < bx[3]) or LineString([(EX, EY-9), (EX, -60)]).distance(Point(x, y)) < 6: continue
        if y < -112 and h > 7.5 and r <= 2.1: palm(x, y, h); continue
        if h > 9.2 and r <= 2.6: palm(x, y, h); continue
        if h > 3.2: big(x, y, min(h, 11), max(r, 1.5))
    for q in ((14, -70.6, 7.2, 5.4), (18.6, -71.6, 6.2, 4.6), (10.4, -69.4, 5.8, 4.2), (18, 22.6, 5.6, 3.4), (33.6, 16.6, 6.8, 4.2), (-35.4, -16, 3.8, 2.3), (-36.6, -23, 4.2, 2.4), (-37.6, -54.6, 4.4, 2.4), (-27.6, -34, 3.2, 1.5), (-26.2, -49.4, 3.4, 1.8), (-25.8, -66, 3.6, 1.8), (-41, -71.4, 4.0, 1.9), (-45, -73, 4.2, 2.4)): big(*q)
    # shrubs: each dark spot the photograph shows in a bed, then smaller tufts and stones between them
    from scipy.ndimage import label, find_objects
    b = np.load(DATA+'block.npz'); al = (b['al'].astype('f4')/255)**2; h = b['h']/100.; l = al.mean(-1); so = cv2.imread(CACHE+'blk_soil.png', cv2.IMREAD_UNCHANGED)[..., ::-1].astype('f4')/65535; so = so*so; X = -BH+(np.arange(1920)+.5)*.25; XX, YY = np.meshgrid(X, -X); kinds = cv2.resize(cv2.imread(CACHE+'blk_kind.png')[..., 1], (1920, 1920), interpolation=cv2.INTER_AREA)/255.; bed = kinds > .6; hand = shapely.contains_xy(unary_union(GRAVEL).buffer(-.35), XX, YY); dark = (l < .66*so.mean(-1)) & bed; lb, n = label(dark); ob = find_objects(lb); ks, ko, kb = list(sh.values()), list(ot.values()), list(sb.values()); wd = {o.name: max(o.dimensions.x, o.dimensions.y, .1) for o in ks+ko+kb}; cnt = 0
    def shrub(x, y, r, k): o = k[rng.integers(len(k))]; s = 2*r/wd[o.name]; inst(o, (x, y, float(gz(x, y))+(.10 if hand[int((BH-y)*4), int((x+BH)*4)] else -.02)), rng.uniform(0, 6.28), (s, s*rng.uniform(.85, 1.15), s*rng.uniform(.8, 1.1)), col)
    for i, sl in enumerate(ob):
        q = lb[sl] == i+1; a = q.sum()*.0625
        if a < .12 or a > 30: continue
        yy, xx = np.nonzero(q); x, y = X[sl[1].start]+xx.mean()*.25, -X[sl[0].start]-yy.mean()*.25; r = float(np.clip(math.sqrt(a/math.pi)*1.05, .22, 1.7))
        if foot0.contains(Point(x, y)) or any(math.hypot(x-a_, y-b_) < 1. for a_, b_ in palms): continue
        if a > 4.5: 
            for _ in range(int(a/2.2)): j = rng.integers(len(xx)); shrub(X[sl[1].start]+xx[j]*.25, -X[sl[0].start]-yy[j]*.25, rng.uniform(.5, .95), ks+kb); cnt += 1
        else: shrub(x, y, r, ks+kb if r > .55 else ko+ks); cnt += 1
    iy, ix = np.nonzero(bed & (np.hypot(XX-EX, YY-EY) < 175)); m = len(iy)*.0625
    for j in rng.integers(0, len(iy), int(m/4.6)):
        x, y = X[ix[j]]+rng.uniform(-.12, .12), -X[iy[j]]+rng.uniform(-.12, .12)
        if not foot0.contains(Point(x, y)): shrub(x, y, abs(rng.normal(.10, .12))+.10, ko if rng.random() < .7 else kb); cnt += 1
    t = np.array([(1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1)], float); ph_ = (1+5**.5)/2; ico = np.array([(-1, ph_, 0), (1, ph_, 0), (-1, -ph_, 0), (1, -ph_, 0), (0, -1, ph_), (0, 1, ph_), (0, -1, -ph_), (0, 1, -ph_), (ph_, 0, -1), (ph_, 0, 1), (-ph_, 0, -1), (-ph_, 0, 1)])/1.902; fc = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    j = rng.integers(0, len(iy), int(min(m*1.7, 26000))); n = len(j); x, y = X[ix[j]]+rng.uniform(-.2, .2, n), -X[iy[j]]+rng.uniform(-.2, .2, n); r = np.clip(.035*np.exp(rng.normal(0, .75, n)), .02, .42); V = ico[None]*(1+rng.normal(0, .16, (n, 12, 1)))*r[:, None, None]*np.stack([rng.uniform(.8, 1.4, n), rng.uniform(.7, 1.1, n), rng.uniform(.5, .8, n)], 1)[:, None]; a = rng.uniform(0, 6.28, n); c, s = np.cos(a)[:, None], np.sin(a)[:, None]; V = np.stack([V[..., 0]*c-V[..., 1]*s+x[:, None], V[..., 0]*s+V[..., 1]*c+y[:, None], V[..., 2]+(gz(x, y)+np.where(hand[iy[j], ix[j]], .135, .0)+r*.25)[:, None]], -1); C = so[iy[j], ix[j]]*rng.uniform(.6, 1.35, (n, 1)); mesh(bpy, 'stones', V.reshape(-1, 3), np.zeros((0, 4), int), MT['s_wall'], False, (fc[None]+12*np.arange(n)[:, None, None]).reshape(-1, 3), np.repeat(np.c_[C, np.ones(n)], 12, 0), loc=(0, 0, 0), col=col)
    V, F = flat(trunk); mesh(bpy, 'palm_trunks', V, F, MT['p_bark'], True, loc=(0, 0, 0), col=col); print('shrubs', cnt, 'stones', n, 'palms', len(palms), flush=True); return sway
if __name__ == '__main__': site_maps()
