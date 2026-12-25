"""Run once at home: turns the open map and lidar downloads into data/paris.npz (tower frame, metres; ground at the tower is 0). prep_paris.py FOLDER_WITH_DOWNLOADS
Needs shapely. Sources: IGN BD TOPO and LiDAR HD (Licence Ouverte 2.0), OpenStreetMap (ODbL)."""
import json, sys, os, time
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import maximum_filter, gaussian_filter, map_coordinates, label, median_filter, binary_opening
from scipy.spatial import cKDTree
D = sys.argv[1]+'/'; HERE = os.path.dirname(os.path.abspath(__file__)); t0 = time.time(); say = lambda *a: print('%.0f s' % (time.time()-t0), *a, flush=True)
CE, CN, A, Z0 = 648237.45, 6862255.94, np.radians(45.5), 33.8; GX, GY = 648236-2600, 6862256-2600; ca, sa = np.cos(A), np.sin(A)
def fr(E, N): E = np.asarray(E, float)-CE; N = np.asarray(N, float)-CN; return E*ca+N*sa, -E*sa+N*ca
def back(x, y): return CE+x*ca-y*sa, CN+x*sa+y*ca
import math
def l93(lon, lat):
    a=6378137.;f=1/298.257222101;e=math.sqrt(2*f-f*f);L0=math.radians(3);p0,p1,p2=map(math.radians,(46.5,44,49)); m=lambda p:np.cos(p)/np.sqrt(1-(e*np.sin(p))**2);t=lambda p:np.tan(math.pi/4-p/2)/((1-e*np.sin(p))/(1+e*np.sin(p)))**(e/2); n=(np.log(m(p1))-np.log(m(p2)))/(np.log(t(p1))-np.log(t(p2)));F=m(p1)/(n*t(p1)**n);r=lambda p:a*F*t(p)**n; th=n*(np.radians(lon)-L0);R=r(np.radians(lat));return 700000+R*np.sin(th),6600000+r(p0)-R*np.cos(th)
O = {}
# ---- ground and surface in the tower frame
H = 1800; ax = np.arange(-H, H, 1.)+.5; X, Y = np.meshgrid(ax, ax); E, N = back(X, Y); mnt = np.load(D+'mnt1.npy', mmap_mode='r'); mns = np.load(D+'mns1.npy', mmap_mode='r'); smp = lambda M, o=1: map_coordinates(M, [N-GY-.5, E-GX-.5], order=o, mode='nearest', output=np.float32); G = smp(np.asarray(mnt))-Z0; S = smp(np.asarray(mns))-Z0; say('grids')
# ---- buildings
B = json.load(open(D+'batall.json')); P, off, at = [], [0], []; roff = [0]
for k, (h, zs, t0_, t1, nat, use, MP) in B.items():
    for poly in MP:
        q = np.array(poly[0], float); x, y = fr(q[:, 0], q[:, 1]); cx, cy = x.mean(), y.mean(); d = np.hypot(cx, cy)
        if cy < -4500 or d > 7400 or (abs(cx) < 72 and abs(cy) < 72): continue
        if nat and ('glise' in nat or 'hapelle' in nat): h = min(h or 12, 16)                     # low plain roof, no tower and no spire
        if h is None: h = 6.
        if d > 3200 and (np.ptp(x)*np.ptp(y) < 60 or h < 4): continue
        for r in poly:
            q = np.array(r, float); x, y = fr(q[:, 0], q[:, 1]); P.append(np.c_[x, y][:-1]); off.append(off[-1]+len(x)-1)
        roff.append(len(off)-1); at.append((cx, cy, (zs if zs is not None else np.nan)-Z0, h, 1. if nat and ('glise' in nat or 'hapelle' in nat) else 0.))
at = np.array(at); C = np.concatenate(P); say('buildings', len(at), 'corners', len(C))
idm = Image.new('I', (2*H, 2*H), 0); dr = ImageDraw.Draw(idm)
for i in np.nonzero(np.hypot(at[:, 0], at[:, 1]) < 2600)[0]:
    for j, r in enumerate(range(roff[i], roff[i+1])):
        q = [tuple(v) for v in np.stack([C[off[r]:off[r+1], 0]+H, C[off[r]:off[r+1], 1]+H], -1)]
        if len(q) > 2: dr.polygon(q, fill=int(i+1) if j == 0 else 0)
ID = np.asarray(idm).astype(np.int64); top = np.full(len(at), np.nan, np.float32); gr = np.full(len(at), np.nan, np.float32); o = np.argsort(ID.ravel(), kind='stable'); s = ID.ravel()[o]; k0 = np.searchsorted(s, np.arange(1, len(at)+2)); Sr, Gr = S.ravel()[o], G.ravel()[o]
for i in range(len(at)):
    a, b = k0[i], k0[i+1]
    if b-a > 12: top[i] = np.percentile(Sr[a:b], 88); gr[i] = np.percentile(Gr[a:b], 30)
z = np.where(np.isfinite(gr), gr, at[:, 2]); good = np.isfinite(z); T = cKDTree(at[good][:, :2]); _, j = T.query(at[:, :2], k=6); z = np.where(good, z, np.median(z[good][j], 1)); O.update(corner=np.round(C*10).astype(np.int32), ring=np.array(off, np.int32), build=np.array(roff, np.int32), base=np.round(z*10).astype(np.int16), eave=np.round(at[:, 3]*10).astype(np.int16), top=np.round(np.nan_to_num(top-z, nan=0)*10).astype(np.int16), kind=at[:, 4].astype(np.uint8)); say('heights')
g = np.arange(-7600, 7601, 100.); XX, YY = np.meshgrid(g, g); dd, j = T.query(np.c_[XX.ravel(), YY.ravel()], k=24); far = gaussian_filter(np.median(z[good][j], 1).reshape(XX.shape), 1.2); O['far'] = np.round(far*10).astype(np.int16)
# ---- ground classes at 0.5 m: 0 asphalt 1 pavement 2 gravel 3 grass 4 water 5 stone 6 bed
d = json.load(open(D+'osmmap.json')); nd = d['n']; Hc = 1800; im = Image.new('L', (4*Hc, 4*Hc), 1); dr = ImageDraw.Draw(im)
ids = list(nd); lon = np.array([nd[i]['lon'] for i in ids]); lat = np.array([nd[i]['lat'] for i in ids]); x, y = fr(*l93(lon, lat)); XYn = {i: ((a+Hc)*2, (b+Hc)*2) for i, a, b in zip(ids, x, y)}
def line(w): return [XYn[str(n)] for n in w['nodes'] if str(n) in XYn]
def rings(r):
    seg = [line(d['w'][str(m['ref'])]) for m in r['members'] if m['type'] == 'way' and m['role'] in ('outer', '') and str(m['ref']) in d['w']]; out = []; seg = [s for s in seg if len(s) > 1]
    while seg:
        c = seg.pop()
        while c[0] != c[-1]:
            for i, s in enumerate(seg):
                if s[0] == c[-1]: c += s[1:]; seg.pop(i); break
                if s[-1] == c[-1]: c += s[::-1][1:]; seg.pop(i); break
            else: break
        out.append(c)
    return out
AR = []
for w in list(d['w'].values())+list(d['r'].values()):
    t = w.get('tags', {}); k = None
    if t.get('leisure') in ('park', 'garden', 'playground', 'pitch', 'track'): k = (1, 2 if t.get('leisure') != 'garden' else 3)
    if t.get('landuse') in ('grass', 'forest', 'recreation_ground', 'meadow', 'allotments') or t.get('surface') in ('grass', 'artificial_turf') or t.get('natural') in ('wood', 'scrub', 'heath', 'grassland'): k = (3, 3)
    if t.get('landuse') == 'flowerbed': k = (4, 6)
    if (t.get('natural') == 'water' or t.get('amenity') == 'fountain') and w['type'] == 'way': k = (5, 4)
    if (t.get('highway') in ('pedestrian', 'service') and t.get('area') == 'yes') or 'area:highway' in t: k = (2, 5 if t.get('surface') in ('paving_stones', 'sett', 'concrete', None) else 2 if t.get('surface') in ('compacted', 'gravel', 'fine_gravel') else 0)
    if k:
        for q in (rings(w) if w['type'] == 'relation' else [line(w)]):
            if len(q) > 3 and (q[0] == q[-1] or w['type'] == 'relation'): AR.append((k, q))
AR.sort(key=lambda a: a[0][0])
for k, q in AR: dr.polygon(q, fill=k[1])
WD = dict(primary=13, trunk=14, secondary=11, tertiary=9.5, unclassified=7, residential=7, living_street=6, service=4.5, primary_link=7, trunk_link=7, tertiary_link=6, pedestrian=6, track=3)
for lay in (0, 1):
    for w in d['w'].values():
        t = w.get('tags', {}); h = t.get('highway')
        if not h or t.get('tunnel') in ('yes', 'building_passage') or t.get('area') == 'yes': continue
        q = line(w); sf = t.get('surface')
        if len(q) < 2: continue
        if h in WD:
            try: b = float(t.get('width', '').split()[0])
            except Exception: b = WD[h]*(1 if t.get('oneway') != 'yes' or h in ('service', 'residential') else .72)
            c = 5 if sf in ('sett', 'paving_stones', 'cobblestone') else 2 if sf in ('compacted', 'gravel', 'fine_gravel', 'sand', 'ground') else 0
            if lay == 0 and h not in ('service', 'track'): dr.line(q, fill=1, width=int((b+7)*2), joint='curve')
            if lay == 1: dr.line(q, fill=c, width=int(b*2), joint='curve')
        elif h in ('footway', 'path', 'steps', 'cycleway') and lay == 0 and t.get('footway') not in ('crossing', 'sidewalk'): dr.line(q, fill=2 if sf in ('compacted', 'gravel', 'fine_gravel', None, 'sand', 'ground', 'unpaved') else 1, width=int((3.2 if h != 'cycleway' else 2.4)*2), joint='curve')
wim = Image.new('L', (4*Hc, 4*Hc), 0); dw = ImageDraw.Draw(wim)
for f in json.load(open(D+'hyd.json')):
    for r in f['geometry']['coordinates'][:1] if f['geometry']['type'] == 'Polygon' else [q[0] for q in f['geometry']['coordinates']]:
        q = np.array(r)[:, :2]; x, y = fr(q[:, 0], q[:, 1]); ar = abs(np.dot(x, np.roll(y, 1))-np.dot(y, np.roll(x, 1)))/2
        if ar > 2e4: dw.polygon([((a+Hc)*2, (b+Hc)*2) for a, b in zip(x, y)], fill=1)
cls = np.asarray(im).copy(); riv = np.asarray(wim).astype(bool); cls[riv] = 4; O['cls'] = cls; O['river'] = np.packbits(riv); say('classes', np.bincount(cls.ravel()).tolist(), 'river', riv.mean())
RD = [(q := np.array(line(w))/2-Hc, WD[w['tags']['highway']]*(1 if w['tags'].get('oneway') != 'yes' else .72)) for w in d['w'].values() if w.get('tags', {}).get('highway') in ('primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'trunk') and not w['tags'].get('tunnel') and len(line(w)) > 1]
O['road_xy'] = np.round(np.concatenate([a for a, _ in RD])*10).astype(np.int32); O['road_n'] = np.array([len(a) for a, _ in RD]); O['road_w'] = np.array([b for _, b in RD])
# ---- trees: tops of the canopy that are not buildings
rv = riv[::2, ::2]; bridge = (S-G > 3.2) & rv; hgt = np.where((ID > 0) | rv, 0, S-G); hgt[(np.hypot(X, Y) < 95) & (np.maximum(abs(X), abs(Y)) < 66)] = 0; hs = gaussian_filter(np.clip(hgt, 0, 32), .8); pk = (hs == maximum_filter(hs, size=5)) & (hs > 3.6) & (hs < 31); j, i = np.nonzero(pk); solid = np.array([hgt[max(b-1, 0):b+2, max(a-1, 0):a+2].min() for b, a in zip(j, i)]); k = solid > 2.4; j, i = j[k], i[k]; Q = np.c_[ax[i], ax[j]]; dn, _ = cKDTree(Q).query(Q, k=3); tr = np.c_[Q, G[j, i], hgt[j, i], np.clip(dn[:, 1:].mean(1)*.62, 1.6, 6.5)]; say('trees', len(tr))
F = []; rng = np.random.default_rng(2)
import shapely
for nat, co in json.load(open(D+'veg.json')):
    for poly in co if isinstance(co[0][0][0], list) else [co]:
        q = np.array(poly[0])[:, :2]; x, y = fr(q[:, 0], q[:, 1])
        if np.hypot(x.mean(), y.mean()) > 7600 or y.mean() < -4500 or np.maximum(abs(x), abs(y)).max() < 1750: continue
        g = shapely.Polygon(np.c_[x, y]).buffer(0); a, b, c, e = g.bounds; st = 9. if g.area < 2e5 else 11.; u, v = np.meshgrid(np.arange(a, c, st), np.arange(b, e, st)); p = np.c_[u.ravel(), v.ravel()]+rng.uniform(-3.4, 3.4, (u.size, 2)); p = p[shapely.contains_xy(g, p[:, 0], p[:, 1])]; F.append(p[np.maximum(abs(p[:, 0]), abs(p[:, 1])) > 1790])
F = np.concatenate(F); F = F[np.hypot(F[:, 0], F[:, 1]) < 7400]; zf = map_coordinates(far, [(F[:, 1]+7600)/100, (F[:, 0]+7600)/100], order=1); tr = np.r_[tr, np.c_[F, zf, rng.uniform(9, 19, len(F)), rng.uniform(3.6, 6, len(F))]]; O['tree'] = np.round(tr*10).astype(np.int32); say('with woods', len(tr))
# ---- bridges and terrain
from scipy.ndimage import binary_closing
BN = []
for w in d['w'].values():
    t = w.get('tags', {})
    if t.get('man_made') == 'bridge' and t.get('name', '').startswith(('Pont', 'Passerelle')):
        q = np.array(line(w))/2-Hc; g = shapely.Polygon(q).buffer(0)
        if abs(q).max() > 1795: continue
        m = np.zeros(bridge.shape, np.uint8); ImageDraw.Draw(bi := Image.new('L', bridge.shape[::-1])).polygon([tuple(v+H) for v in q], fill=1); m = np.asarray(bi).astype(bool); BN.append((q[:-1], float(np.median(S[m & rv])))); bridge &= ~np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize(m.shape[::-1])).astype(bool); say(t['name'], 'deck %.1f' % BN[-1][1])
O['bn_xy'] = np.round(np.concatenate([b[0] for b in BN])*10).astype(np.int32); O['bn_n'] = np.array([len(b[0]) for b in BN]); O['bn_z'] = np.array([b[1] for b in BN])
lb, n = label(binary_closing(binary_opening(bridge, iterations=2), iterations=2)); BR = []
import cv2
for c in range(1, n+1):
    m = lb == c
    if m.sum() < 700: continue
    zt = float(np.median(S[m])); cn, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); q = cv2.approxPolyDP(max(cn, key=cv2.contourArea), 2.2, True)[:, 0]-H+.5; BR.append((q, zt)); say('bridge', q.mean(0).round(), len(q), 'top %.1f' % zt)
O['br_xy'] = np.round(np.concatenate([b[0] for b in BR])*10).astype(np.int32); O['br_n'] = np.array([len(b[0]) for b in BR]); O['br_z'] = np.array([b[1] for b in BR]); hole = (np.abs(X) < 64) & (np.abs(Y) < 64); Gs = np.where(hole, 0, G); Gs = np.where(rv, np.nan_to_num(np.minimum(Gs, 26.2-Z0)), Gs); O['water'] = np.array([np.percentile(mns[::7, ::7][(mns[::7, ::7] < 27.5)], 40)-Z0 if (mns[::7, ::7] < 27.5).any() else -7.]); O['ground'] = np.round(Gs*20).astype(np.int16); np.savez_compressed(HERE+'/data/paris.npz', **O); say('written', os.path.getsize(HERE+'/data/paris.npz')/1e6, 'MB', 'water', O['water'], 'ground', Gs.min(), Gs.max())
Image.fromarray(np.array([[70,70,75],[170,165,155],[210,190,150],[90,140,60],[60,110,170],[190,180,165],[200,90,120]], 'u1')[cls[::-4, ::4]]).save(D+'../cls.png')
