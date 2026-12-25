"""Build cache/city.npz from the map data: real footprints, roads, lights, ground pictures, a height grid for light occlusion.
Run once: python city.py   (render.py runs it when the cache is missing). Data: OpenStreetMap and Overture Maps, ODbL."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import path as P
S = os.environ.get('VEGAS_DATA') or os.path.join(os.environ.get('ONE_PETAL_DATA', os.path.join(HERE, '..', '..', 'data')), 'flight_route', '')      # raw map downloads; data/city.npz is the finished result, so this file is only needed to make it again
OUT = os.path.join(HERE, 'cache', 'city.npz')
la0, lo0 = 36.14498, -115.23897; kx = 111320*math.cos(math.radians(la0)); ky = 110950
xy = lambda c: np.stack([(np.array([p[0] for p in c])-lo0)*kx, (np.array([p[1] for p in c])-la0)*ky], 1)
SKIP = ('Sphere', 'Eiffel', 'Balloon', 'Liberty', 'Sphinx', 'Stratosphere Tower')
ROADW = dict(motorway=30, primary=13, secondary=12, tertiary=12, residential=9, unclassified=9, service=5)
G1 = (-2200., -7800., 9200., 2600., 4.)                      # x0 y0 x1 y1 metres per pixel, wide ground picture
G2 = (-170., -190., 170., 150., .2)                          # fine ground picture round the church
def area(p): return abs(np.dot(p[:, 0], np.roll(p[:, 1], 1))-np.dot(p[:, 1], np.roll(p[:, 0], 1)))/2
def obb(p):
    c = p.mean(0); u, _, v = np.linalg.svd(p-c); q = (p-c)@v.T; a, b = q.min(0), q.max(0)
    return np.array([[a[0], a[1]], [b[0], a[1]], [b[0], b[1]], [a[0], b[1]]])@v+c
def ridge(x, y):
    h = math.radians(P.RIDGE_HEAD); f = np.array([math.sin(h), math.cos(h)]); r = np.array([math.cos(h), -math.sin(h)])
    a = (x-P.CREST[0])*f[0]+(y-P.CREST[1])*f[1]; b = (x-P.CREST[0])*r[0]+(y-P.CREST[1])*r[1]
    top = P.CREST_H+5*np.sin(b/410+.6)+3*np.sin(b/173+2)
    pr = np.where(a < 0, .5+.5*np.cos(np.pi*np.clip(a/3000, -1, 0)), .5+.5*np.cos(np.pi*np.clip(a/760, 0, 1)))
    return top*pr*np.clip(1.15-np.abs(b)/5200, 0, 1)
def load():
    B = {}
    for f in ('ov_sahara_bld', 'ov_strip'):
        for F in json.load(open(S+f+'.geojson'))['features']:
            q = F['properties']; n = ((q.get('names') or {}).get('primary') or ''); g = F['geometry']
            if any(k in n for k in SKIP): continue
            for poly in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']):
                p = xy(poly[0])
                if np.allclose(p[0], p[-1]): p = p[:-1]
                if len(p) < 3: continue
                a = area(p); c = p.mean(0)
                if a < 25: continue
                if np.hypot(*(c-[-8, 4])) < 14: continue                                    # the church is modelled by hand
                h = q.get('height'); strip = c[0] > 5300 and c[1] < 500 and not (c[1] > -300 and c[0] < 6300)
                if h is None: h = (14 if a > 4000 else 8) if strip else (6 if a > 800 else 4.4)
                if n == 'Luxor Las Vegas': h = 26
                if n == 'Le Boulevard At Paris' or (h > 60 and len(p) == 12): p = obb(p) if a < 5200 else p
                if n == 'Le Boulevard At Paris': w = p.mean(0); p = w+(p-w)*[.55, .8]
                x = float(ridge(c[0], c[1]))
                if x > 12: continue
                s2 = np.dot(p[:, 0], np.roll(p[:, 1], -1))-np.dot(p[:, 1], np.roll(p[:, 0], -1))
                if s2 < 0: p = p[::-1]
                B[(round(c[0]), round(c[1]))] = (p, float(h), a, strip)
    R = {}
    for f in ('ov_sahara_road', 'ov_strip_road'):
        for F in json.load(open(S+f+'.geojson'))['features']:
            q = F['properties']; k = q.get('class')
            if k not in ROADW or q.get('subtype') != 'road': continue
            p = xy(F['geometry']['coordinates']); n = ((q.get('names') or {}).get('primary') or '')
            R[(round(p[0][0]), round(p[0][1]), round(p[-1][0]), round(p[-1][1]), k)] = (p, k, n)
    return list(B.values()), list(R.values())
def along(p, step, off=0.):
    d = np.hypot(*np.diff(p, axis=0).T); s = np.concatenate([[0], np.cumsum(d)])
    if s[-1] < 1e-6: return np.zeros((0, 2)), np.zeros((0, 2))
    t = np.arange(off % step, s[-1], step); i = np.clip(np.searchsorted(s, t, 'right')-1, 0, len(d)-1); u = np.diff(p, axis=0)[i]/np.maximum(d[i], 1e-9)[:, None]
    return p[i]+u*(t-s[i])[:, None], np.stack([u[:, 1], -u[:, 0]], 1)
def main():
    rng = np.random.default_rng(7); B, R = load(); print('buildings', len(B), 'roads', len(R))
    # filler houses where there is no footprint data, in plain street rows
    F = []; occ = np.zeros((120, 160), bool)                      # 60 m cells that hold a real building
    for p, h, a, strip in B: q = ((p-[-2400, -4200])/60).astype(int); q = q[(q[:, 0] >= 0) & (q[:, 0] < 160) & (q[:, 1] >= 0) & (q[:, 1] < 120)]; occ[q[:, 1], q[:, 0]] = True
    cell = 398.                                                 # each quarter mile block has its own street direction, pitch and gaps
    for cx in np.arange(-1948, 5280, cell):
        for cy in np.arange(-3298, -700, cell):
            if cy < -2400 and cx < 600: continue
            pitch = rng.uniform(52, 66); lot = rng.uniform(16, 22); turn = rng.random() < .5; skip = rng.uniform(.06, .4); amp, ph = rng.uniform(0, 9), rng.uniform(0, 6)
            for v in np.arange(16+pitch/2, cell-30, pitch):
                for u in np.arange(20, cell-18, lot):
                    if rng.random() < skip: continue
                    for s in (-1, 1):
                        w, l = lot*rng.uniform(.6, .8), rng.uniform(11, 17); a_, b_ = u+rng.uniform(-1.5, 1.5), v+s*14.5+amp*math.sin(u/60+ph)+rng.uniform(-1.5, 1.5); q = np.array([[-w, -l], [w, -l], [w, l], [-w, l]])/2+[a_, b_]
                        if turn: q = q[:, ::-1][::-1]
                        q = q+[cx, cy]; c = q.mean(0); i, j = int((c[0]+2400)/60), int((c[1]+4200)/60)
                        if c[0] > 5290 or c[1] > -900 or (c[0] < -1000 and c[1] > -1130) or occ[max(j-1, 0):j+2, max(i-1, 0):i+2].any(): continue
                        F.append((q, rng.uniform(3.8, 5.6), w*l, False))
    # tall hotels whose height is missing in the map data: plain slabs, place and height approximate
    for x, y, w, l, h, a in ((6085, -2262, 120, 18, 98, 60), (6085, -2262, 60, 18, 98, -20), (5905, -1690, 62, 24, 190, 25), (6500, -1230, 120, 24, 205, 62), (6530, -1130, 90, 24, 200, 62), (6195, -4700, 150, 22, 77, 0), (6100, -2850, 95, 20, 110, 92), (5490, -3945, 110, 26, 174, 40)):
        r = math.radians(a); R_ = np.array([[math.cos(r), math.sin(r)], [-math.sin(r), math.cos(r)]]); F.append((np.array([[-w, -l], [w, -l], [w, l], [-w, l]])/2@R_+[x, y], float(h), w*l, True))
    allb = B+F
    # ---- building mesh ----
    V = []; loops = []; fs = []; ft = []; uv = []; col = []; lit = []; bid = []; hgt = []; nv = 0
    pal = np.array([(.40, .33, .26), (.46, .40, .33), (.34, .29, .25), (.42, .41, .39), (.30, .26, .24)])
    for p, h, a, strip in allb:
        n = len(p); r = rng.random(); c0 = pal[rng.integers(5)]*rng.uniform(.75, 1.1); tall = h > 32
        l = rng.uniform(.30, .55) if tall else (rng.uniform(.10, .3) if strip else (.16 if a > 600 else .05))
        if tall: c0 = c0*.55
        z0 = -1.; V.append(np.concatenate([np.c_[p, np.full(n, z0)], np.c_[p, np.full(n, h)]])); s = np.concatenate([[0], np.cumsum(np.hypot(*(np.roll(p, -1, 0)-p).T))])
        for i in range(n):
            j = (i+1) % n; loops += [nv+i, nv+j, nv+n+j, nv+n+i]; ft.append(4); uv += [(s[i], z0), (s[i+1], z0), (s[i+1], h), (s[i], h)]; col.append((*c0, 1)); lit.append(l); bid.append(r); hgt.append(h)
        loops += [nv+n+i for i in range(n)]; ft.append(n); uv += [(0, 0)]*n
        near = math.hypot(*(p.mean(0)-[-8, 0])) < 380
        if near: col[-n:] = [tuple(np.array(k)*[.55, .55, .55, 1]) for k in col[-n:]]
        rc = np.array([.30, .20, .15])*rng.uniform(.7, 1.15) if a < 500 else np.array([.36, .35, .34])*rng.uniform(.6, 1.1)
        if tall or near: rc = rc*.5
        col.append((*rc, 1)); lit.append(0); bid.append(r); hgt.append(h); nv += 2*n
    V = np.concatenate(V).astype('f4'); out = dict(bV=V, bL=np.array(loops, 'i4'), bT=np.array(ft, 'i4'), bUV=np.array(uv, 'f4'), bC=np.array(col, 'f4'), bLit=np.array(lit, 'f4'), bId=np.array(bid, 'f4'), bH=np.array(hgt, 'f4'))
    # ---- lights: x y z, r g b, power ----
    L = []
    st = np.array([255, 190, 120.]); st = (st/255)**2.2
    tint = [st, st*[1, .86, .66], st*[1, 1.15, 1.6], st*[1, .95, .8]]
    def addl(p, z, pw, kind=None, tw=(.55, .25, .1, .1)):
        for q in p:
            c = tint[rng.choice(4, p=tw)] if kind is None else kind
            L.append((q[0], q[1], z, *c, pw*rng.uniform(.75, 1.3)))
    for p, k, n in R:
        if len(p) < 2: continue
        blvd = 'Las Vegas B' in n and p[:, 1].mean() < 700; sah = 'Sahara Av' in n
        if blvd:
            for off in (-15, -9, 9, 15): q, m = along(p, 13., rng.uniform(0, 13)); addl(q+m*off, 6+rng.uniform(0, 4), .55, tw=(.5, .1, .1, .3))
        elif k == 'motorway': q, m = along(p, 60., rng.uniform(0, 60)); addl(q+m*12, 12, 1.)
        elif k == 'primary': q, m = along(p, 42. if not sah else 25., rng.uniform(0, 42) if not sah else 11); addl(q+m*7.5, 9, .85 if sah else 1.)
        elif k in ('secondary', 'tertiary'): q, m = along(p, 48., rng.uniform(0, 48)); addl(q+m*7*rng.choice([-1, 1]), 9, .8)
        elif k in ('residential', 'unclassified'): q, m = along(p, 48., rng.uniform(0, 48)); addl(q+m*5.5*rng.choice([-1, 1]), 7, .40)
        elif k == 'service':
            stp = p[:, 0].mean() > 5300; q, m = along(p, 42. if stp else 75., rng.uniform(0, 75)); addl(q+m*4, 6, .4 if stp else .22)
    nreal = len(L)
    # resort grounds and facades: small warm lights on low roofs edges and at the feet of the towers
    for p, h, a, strip in B:
        if strip and a > 700:
            q, m = along(np.vstack([p, p[:1]]), 16. if h < 32 else 9.); addl(q+m*1.5, min(h, 9)+.5, .42 if h < 32 else .6, tw=(.6, .1, .05, .25))
        elif a > 600 and not strip:
            q, m = along(np.vstack([p, p[:1]]), 24.); addl(q+m*1.2, min(h, 5), .16, tw=(.5, .1, .15, .25))
    L0 = np.array(L)
    # the rest of the valley: mile roads, half mile roads, homes
    def data(x, y): return ((x > -980) & (x < 5250) & (y > -1060) & (y < 930)) | ((x > 5230) & (x < 8150) & (y > -5000) & (y < 700)) | ((x > 5230) & (x < 6700) & (y > -7200) & (y < -4900))
    ax = -360+np.arange(-9, 11)*1592.; ay = -80+np.arange(-9, 10)*1609.; pts = []
    for x in ax:
        y = np.arange(-15000, 15000, 48.); pts += [np.c_[np.full(len(y), x+s*9), y+rng.uniform(-6, 6, len(y)), np.full(len(y), 9.), np.full(len(y), 1.)] for s in (-1, 1)]
    for y in ay:
        x = np.arange(-14500, 17500, 48.); pts += [np.c_[x+rng.uniform(-6, 6, len(x)), np.full(len(x), y+s*9), np.full(len(x), 9.), np.full(len(x), 1.)] for s in (-1, 1)]
    for x in ax+796: y = np.arange(-13000, 13000, 58.); pts.append(np.c_[np.full(len(y), x+7), y, np.full(len(y), 8.), np.full(len(y), .7)])
    for y in ay+804: x = np.arange(-13000, 16000, 58.); pts.append(np.c_[x, np.full(len(x), y+7), np.full(len(x), 8.), np.full(len(x), .7)])
    nh = 150000; u, v = rng.uniform(-13000, 16500, nh), rng.uniform(-14000, 14000, nh); ci, cj = np.floor((u+1948)/cell).astype(int), np.floor((v+3298)/cell).astype(int); hsh = lambda k: np.mod(np.sin(ci*12.9898+cj*78.233+k)*43758.5453, 1.)
    pitch = 54+14*hsh(1); fu, fv = u-ci*cell+1948, v-cj*cell+3298; turn = hsh(2) < .5; g = np.where(turn, fu, fv); o = np.where(turn, fv, fu); g = np.round(g/pitch)*pitch+8*hsh(3)*np.sin(o/60+6*hsh(4))+rng.uniform(-4, 4, nh); u, v = np.where(turn, g, fu)+ci*cell-1948, np.where(turn, fv, g)+cj*cell-3298
    dens = hsh(5); pts.append(np.c_[u, v, np.full(nh, 6.), rng.uniform(.15, .5, nh)][rng.random(nh) < .35+.65*dens])
    p = np.concatenate(pts); rr = np.hypot((p[:, 0]-2500)/15500, (p[:, 1]+500)/13500)
    keep = ~data(p[:, 0], p[:, 1]) & (rng.random(len(p)) < np.clip((1.0-rr)*2.2, 0, 1)) & (ridge(p[:, 0], p[:, 1]) < 2)
    ap = ((p[:, 0] > 6000) & (p[:, 0] < 9800) & (p[:, 1] < -4950) & (p[:, 1] > -7600)); keep &= ~(ap & (rng.random(len(p)) < .8))      # the airfield is dark
    p = p[keep]; c = np.array(tint)[rng.choice(4, size=len(p), p=(.6, .2, .1, .1))]
    L1 = np.c_[p[:, :3], c, p[:, 3]*rng.uniform(.75, 1.3, len(p))]
    Lt = np.concatenate([L0, L1]); Lt = Lt[ridge(Lt[:, 0], Lt[:, 1]) < 3]
    # keep lamps clear of the low end of the flight and out of the church itself
    ts = np.linspace(41.5, 45, 200); cp = np.array([P.cam(t)['pos'] for t in ts])
    d = np.min([np.where(True, np.hypot(Lt[:, 0]-c[0], Lt[:, 1]-c[1])+max(0, c[2]-14)*3, 0) for c in cp], 0); Lt = Lt[d > 11]
    Lt = Lt[~((Lt[:, 0] > -34) & (Lt[:, 0] < 21) & (Lt[:, 1] > -40) & (Lt[:, 1] < 23))]
    # seen from above near the church the streets must be one even net: no two bright roads that meet
    near = np.hypot(Lt[:, 0], Lt[:, 1]) < 3200; Lt[near, 6] = np.sqrt(Lt[near, 6]*.55)*np.where((np.abs(Lt[near, 0]+365) < 34) & (np.abs(Lt[near, 1]) < 3200), .5, 1.)*np.where(np.abs(Lt[near, 1]+100) < 45, .8, 1.)
    out['L'] = Lt.astype('f4'); print('lights', len(Lt), 'from map', len(L0))
    # ---- wide ground picture: colour and glow ----
    x0, y0, x1, y1, m = G1; W, H = int((x1-x0)/m), int((y1-y0)/m); px = lambda p: [((q[0]-x0)/m, (y1-q[1])/m) for q in p]
    im = Image.new('RGB', (W, H), (74, 64, 54)); d = ImageDraw.Draw(im)
    for q, h, a, strip in allb:
        if a > 600: w = np.asarray(q).mean(0); d.polygon(px(w+(q-w)*1.5), fill=(58, 56, 55))
    for q, k, n in sorted(R, key=lambda r: ROADW[r[1]]): d.line(px(q), fill=(44, 44, 47), width=max(1, round(ROADW[k]*(1.6 if k in ('primary', 'motorway') else 1.2)/m)), joint='curve')
    for x in ax:
        for y in (-3300, -1190): pass
    noise = gaussian_filter(rng.normal(0, 1, (H, W)), 1.2); noise = noise/noise.std()
    al = np.asarray(im, 'f4')/255*(1+.10*noise[..., None]); gl = np.zeros((H, W), 'f4')
    ix, iy = ((Lt[:, 0]-x0)/m).astype(int), ((y1-Lt[:, 1])/m).astype(int); ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H); np.add.at(gl, (iy[ok], ix[ok]), Lt[ok, 6])
    gl = gaussian_filter(gl, 2.6)*22+gaussian_filter(gl, 8)*34
    bl = Image.new('L', (W, H)); d = ImageDraw.Draw(bl)
    for q, k, n in R:
        if 'Las Vegas B' in n and q[:, 1].mean() < 700: d.line(px(q), fill=255, width=6)
        if 'Sahara Av' in n: d.line(px(q), fill=45, width=5)
    b = np.asarray(bl, 'f4')/255; gl += gaussian_filter(b, 1.6)*1.5+gaussian_filter(b, 9)*.9
    for q, h, a, strip in allb: pass
    out['g1'] = (np.clip(al, 0, 1)*255).astype('u1'); out['g1e'] = gl.astype('f2'); print('glow max', gl.max(), np.percentile(gl, [50, 90, 99]))
    # ---- height grid ----
    hm = Image.new('F', (W, H)); d = ImageDraw.Draw(hm)
    for q, h, a, strip in sorted(allb, key=lambda b: b[1]): d.polygon(px(q), fill=float(h))
    d.polygon(px(np.array([[-31, -13], [13.1, -13], [13.1, 19.4], [-31, 19.4]])), fill=5.8)
    X, Y = np.meshgrid(x0+(np.arange(W)+.5)*m, y1-(np.arange(H)+.5)*m); hg = np.maximum(np.asarray(hm), ridge(X, Y)-4); out['hg'] = hg.astype('f4')
    # ---- fine ground picture round the church ----
    x0, y0, x1, y1, m = G2; k = 2; W, H = int((x1-x0)/m)*k, int((y1-y0)/m)*k; px = lambda p: [((q[0]-x0)/m*k, (y1-q[1])/m*k) for q in p]
    im = Image.new('RGB', (W, H), (112, 94, 76)); d = ImageDraw.Draw(im); rect = lambda a, b, c, e, f: d.polygon(px([(a, b), (c, b), (c, e), (a, e)]), fill=f)
    asp, road, walk, dirt, paint = (58, 57, 58), (46, 46, 49), (120, 116, 109), (92, 77, 63), (140, 140, 138)
    rect(-170, -74, 38, 34, asp); rect(60, -74, 170, 30, asp); rect(-170, 38, 38, 60, asp)
    for x in (-110, -78, -46, -14, 14): rect(x, 60, x+6, 150, asp)
    rect(-170, -79.5, 170, -77.6, walk); rect(-170, -95.5, 170, -79.5, road); rect(-170, -101, 170, -95.5, dirt); rect(-170, -117, 170, -101, road); rect(-170, -119, 170, -117, walk); rect(-170, -190, 170, -121, asp)
    rect(37, -79.5, 38.7, 150, walk); rect(38.7, -81, 57.3, 150, road); rect(57.3, -79.5, 59, 150, walk); rect(38.7, -190, 57.3, -115, road)
    for y in (-84.8, -90.1, -106.3, -111.6):
        for x in np.arange(-168, 168, 12.): rect(x, y-.08, x+3.2, y+.08, paint)
    for y in np.arange(-70, 148, 12.): rect(47.9, y, 48.05, y+3.2, (150, 130, 60))
    # planters
    for a, b, c, e in ((-45, -78, -31.5, -14), (25, 0, 37, 34), (-26, -77, 36, -66.5), (-170, -77, -45, -69), (62, -76, 170, -67), (-26, -44, -22.5, -30), (28, -62, 36.5, -38), (-30, 34, 37, 38)): rect(a, b, c, e, dirt)
    rect(-33, -30, -29.5, -78, asp)
    # stalls: front row, middle rows, neighbours
    import church as C
    for x in C.STALL_X: rect(x-.05, C.STALL_Y[0], x+.05, C.STALL_Y[1], paint)
    for y in (-33.6, -55.5):
        for x in np.arange(-20.3, 2 if y < -40 else 24, 2.74): rect(x-.05, y-5.4 if y > -40 else y, x+.05, y if y > -40 else y+5.4, paint)
    for x in np.arange(-165, -48, 2.74):
        for y in (-24, 2, 20): rect(x-.05, y, x+.05, y+5.4, paint)
    for y in np.arange(-34, 20, 2.74): rect(20.5, y-.05, 25, y+.05, paint)
    for x in np.arange(66, 165, 2.74): rect(x-.05, -60, x+.05, -54.6, paint)
    # parked cars as plain blocks are left out of the preview
    al = np.asarray(im.resize((W//k, H//k), Image.BOX), 'f4')/255; H, W = al.shape[:2]
    n1 = gaussian_filter(rng.normal(0, 1, (H, W)), 6); n2 = gaussian_filter(rng.normal(0, 1, (H, W)), 28); al *= (1+.06*n1/n1.std()+.05*n2/n2.std())[..., None]
    out['g2'] = (np.clip(al, 0, 1)*255).astype('u1')
    gl = np.zeros((H, W), 'f4'); ix, iy = ((Lt[:, 0]-x0)/m).astype(int), ((y1-Lt[:, 1])/m).astype(int); ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H); np.add.at(gl, (iy[ok], ix[ok]), Lt[ok, 6])
    out['g2e'] = (gaussian_filter(gl, 26)*22*400*.6+gaussian_filter(gl, 70)*34*400*.8).astype('f2'); print('g2 glow', out['g2e'].max())
    # ---- palms and trees ----
    pv, pl, pt, pc = [], [], [], []; nv = 0
    def palm(x, y, h):
        nonlocal nv
        a = rng.uniform(0, 6.28); k = 5; tw = rng.normal(0, .25, 2)
        ring = lambda r, z, o: np.array([(x+o[0]+r*math.cos(i*2*math.pi/k), y+o[1]+r*math.sin(i*2*math.pi/k), z) for i in range(k)])
        v = np.concatenate([ring(.24, -.2, (0, 0)), ring(.17, h, tw)]); pv.append(v); [pl.extend([nv+i, nv+(i+1) % k, nv+k+(i+1) % k, nv+k+i]) for i in range(k)]; pt.extend([4]*k); pc.extend([(.14, .10, .07, 1)]*k); nv += 2*k
        nf = 11; hx, hy = x+tw[0], y+tw[1]
        for i in range(nf):
            b = a+i*2*math.pi/nf+rng.normal(0, .12); up = rng.uniform(.1, .75); L_ = rng.uniform(1.9, 2.5); dx, dy = math.cos(b), math.sin(b); s = .34; q = []
            for u, w in ((0, .05), (.45, s), (.8, s*.8), (1, .04)):
                r = L_*u; z = h+up*r-.42*r*r*.55; q += [(hx+dx*r-dy*w, hy+dy*r+dx*w, z-.12*w), (hx+dx*r+dy*w, hy+dy*r-dx*w, z-.12*w)]
            pv.append(np.array(q)); [pl.extend([nv+2*j, nv+2*j+1, nv+2*j+3, nv+2*j+2]) for j in range(3)]; pt.extend([4]*3); g = rng.uniform(.8, 1.2); pc.extend([(.055*g, .075*g, .032*g, 1)]*3); nv += 8
    ico = None
    def tree(x, y, r, h):
        nonlocal nv
        n, k = 6, 8; v = [(x, y, h-r*.9)]
        for i in range(1, n):
            f = math.pi*i/n
            for j in range(k): rr = r*rng.uniform(.82, 1.15); v.append((x+rr*math.sin(f)*math.cos(j*6.283/k), y+rr*math.sin(f)*math.sin(j*6.283/k), h-rr*.8*math.cos(f)))
        v.append((x, y, h+r*.8)); pv.append(np.array(v)); g = rng.uniform(.75, 1.2); c = (.05*g, .068*g, .034*g, 1)
        for j in range(k): pl.extend([nv, nv+1+(j+1) % k, nv+1+j]); pt.append(3); pc.append(c)
        for i in range(n-2):
            for j in range(k): a = nv+1+i*k; pl.extend([a+j, a+(j+1) % k, a+k+(j+1) % k, a+k+j]); pt.append(4); pc.append(c)
        a = nv+1+(n-2)*k
        for j in range(k): pl.extend([a+j, a+(j+1) % k, nv+len(v)-1]); pt.append(3); pc.append(c)
        nv += len(v); r2 = .16; pv.append(np.array([(x+r2*c_, y+r2*s_, z) for z in (-.2, h-r*.5) for c_, s_ in ((1, 0), (0, 1), (-1, 0), (0, -1))])); [pl.extend([nv+i, nv+(i+1) % 4, nv+4+(i+1) % 4, nv+4+i]) for i in range(4)]; pt.extend([4]*4); pc.extend([(.10, .075, .055, 1)]*4); nv += 8
    hgx = lambda x, y: hg[min(max(int((G1[3]-y)/4), 0), hg.shape[0]-1), min(max(int((x-G1[0])/4), 0), hg.shape[1]-1)]
    def clear(x, y, r=9.): return np.min(np.hypot(cp[:, 0]-x, cp[:, 1]-y)+np.maximum(0, cp[:, 2]-13)*2) > r and hgx(x, y) < 2 and not (-34 < x < 21 and -45 < y < 23) and not (-13.7-26 < x < -13.7+18 and -62 < y < -15)
    np_ = 0
    for q, k, n in R:
        if 'Sahara Av' in n or 'Las Vegas B' in n:
            c, m_ = along(q, 23., rng.uniform(0, 23))
            for i in range(len(c)):
                x, y = c[i]+m_[i]*rng.choice([-7.6, 11.5]); 
                if clear(x, y, 14): palm(x, y, rng.uniform(8, 13)); np_ += 1
        elif k == 'residential' and q[:, 0].mean() < 4800:
            c, m_ = along(q, 34., rng.uniform(0, 34))
            for i in range(len(c)):
                x, y = c[i]+m_[i]*rng.choice([-8, 8])+rng.normal(0, 1.5, 2)
                if clear(x, y, 14): (palm(x, y, rng.uniform(6, 11)) if rng.random() < .3 else tree(x, y, rng.uniform(1.6, 3.2), rng.uniform(3.5, 6))); np_ += 1
    for x, y, h in ((-38, -30, 9), (-42, -60, 11), (32, -56, 10), (33, -44, 9), (64, -72, 10), (76, -72, 11), (90, -71, 9.5), (108, -72, 10.5), (-66, -73, 10), (-92, -73, 9), (-120, -74, 10), (33.5, 12, 8), (33, 26, 9)):
        if clear(x, y, 8): palm(x, y, h)
    for x, y, r, h in ((30, 20, 2.4, 4.2), (29.5, 6, 2.0, 3.8), (27, 31, 2.6, 4.6), (-41, -22, 1.6, 2.3), (-37, -46, 1.5, 2.2), (-40, -50, 1.7, 2.4), (0, -71, 1.5, 2.4), (-15, -72, 1.4, 2.2), (32, -70, 1.5, 2.3), (-20, 36, 1.4, 2.4), (5, 36, 1.6, 2.6)):
        if clear(x, y, 6): tree(x, y, r, h)
    out.update(pV=np.concatenate(pv).astype('f4'), pL=np.array(pl, 'i4'), pT=np.array(pt, 'i4'), pC=np.array(pc, 'f4')); print('plants', np_, 'faces', len(pt))
    os.makedirs(os.path.dirname(OUT), exist_ok=True); tmp = OUT+'.%d.npz' % os.getpid(); np.savez_compressed(tmp, **out); os.replace(tmp, OUT)
if __name__ == '__main__': main()
