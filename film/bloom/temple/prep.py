"""Makes the small files in temple/data from public maps. Run once, the results are in Git, a render does not need this file.
python prep.py DEM_FOLDER OVERTURE_FOLDER     (needs rasterio, duckdb, shapely, scipy. The two Copernicus tiles are N37 E126 and N37 E127, the Overture tables are cut to 127.03 to 127.15 E, 37.33 to 37.43 N)
Everything is written in building space: see core.py."""
import sys, math, json, gzip, os, numpy as np, rasterio, duckdb
from rasterio.merge import merge
from rasterio.features import rasterize
from shapely import wkb
from scipy.ndimage import map_coordinates, minimum_filter, maximum_filter, gaussian_filter
DEM, OV = sys.argv[1:3]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
LA, LO = 37.3839, 127.1087; KX, KY = 111320 * math.cos(math.radians(LA)), 110990.; E0, N0 = -9.04, -7.52       # the middle of the front, metres from the place named in the brief
def b(P): P = np.asarray(P, float); E = (P[..., 0] - LO) * KX - E0; N = (P[..., 1] - LA) * KY - N0; return np.stack([-.883 * E + .469 * N, -.469 * E - .883 * N], -1)
def ll(x, y): E = -.883 * x - .469 * y + E0; N = .469 * x - .883 * y + N0; return LO + E / KX, LA + N / KY
A, T = merge([rasterio.open(f'{DEM}/cop_N37_E12{k}.tif') for k in (6, 7)], bounds=(126.45, 37.05, 127.35, 37.70)); A = A[0]
def dsm(x, y): lo, la = ll(x, y); return map_coordinates(A, [(la - T.f) / T.e - .5, (lo - T.c) / T.a - .5], order=1, mode='nearest')
c = duckdb.connect(); c.execute('load spatial'); q = lambda s: c.execute(s).fetchall()
B = [(wkb.loads(bytes(r[0])), *r[1:]) for r in q(f"select g,height,num_floors,class,src,id from '{OV}/building.parquet'")]
# ---- fine grid: 4 m, x -1600..4400 (west), y -2400..2400
X0, X1, Y0, Y1, D = -1600, 4400, -2400, 2400, 4.
nx, ny = int((X1 - X0) / D), int((Y1 - Y0) / D)
def pix(g): # polygon rings in pixel space (column = y, row = x)
    P = [g] if g.geom_type == 'Polygon' else list(getattr(g, 'geoms', [])); return [dict(type='Polygon', coordinates=[[((v[1] - Y0) / D, (v[0] - X0) / D) for v in b(np.array(r.coords)[:, :2])] for r in [p.exterior, *p.interiors]]) for p in P if p.geom_type == 'Polygon']
def burn(M, geoms, v):
    s = [(p, v) for g in geoms for p in pix(g)]
    if s: rasterize(s, out=M, transform=rasterio.Affine.identity())
land = [(wkb.loads(bytes(r[0])), r[1], r[2]) for r in q(f"select g,subtype,class from '{OV}/land.parquet'")]; use = [(wkb.loads(bytes(r[0])), r[1], r[2]) for r in q(f"select g,subtype,class from '{OV}/land_use.parquet'")]; wat = [(wkb.loads(bytes(r[0])), r[1], r[2]) for r in q(f"select g,subtype,class from '{OV}/water.parquet'")]
C = np.zeros((nx, ny), np.uint8)       # 0 open ground, 1 wood, 2 grass, 3 water, 4 road, 5 path, 6 sand pitch, 7 street block, 8 building
burn(C, [g for g, s, k in use if s in ('residential', 'developed', 'education', 'medical')], 7); burn(C, [g for g, s, k in use if s in ('park', 'managed', 'golf', 'horticulture', 'agriculture', 'cemetery')], 2); burn(C, [g for g, s, k in land if s == 'forest'], 1); burn(C, [g for g, s, k in use if k in ('pitch', 'playground')], 6); burn(C, [g for g, s, k in wat if s != 'reservoir' or b(np.array(g.centroid.coords))[0, 0] > 1500], 3)             # the reservoir 600 m west of the house is a covered one under a green sports field
W = dict(motorway=26, trunk=24, primary=22, secondary=18, tertiary=13, residential=7, service=5, living_street=6, unclassified=7, motorway_link=8, trunk_link=8, primary_link=8)
R = []
for g, k, s, fl in q(f"select g,class,subtype,road_flags from '{OV}/segment.parquet'"):
    g = wkb.loads(bytes(g))
    if s != 'road' or g.geom_type != 'LineString' or 'is_tunnel' in str(fl): continue
    w = W.get(k, 0)
    if w: R.append((k, w, b(np.array(g.coords)[:, :2]).round(1).tolist()))
from shapely.geometry import LineString
def back(g): return g
def line(P, w): g = LineString(P).buffer(w / 2, cap_style='flat'); return [dict(type='Polygon', coordinates=[[((y - Y0) / D, (x - X0) / D) for x, y in g.exterior.coords]])] if g.geom_type == 'Polygon' else []
s = [(p, 4) for k, w, P in R for p in line(P, w)]; rasterize(s, out=C, transform=rasterio.Affine.identity())
# ---- the ground without houses and tree tops
x, y = np.meshgrid(X0 + (np.arange(nx // 5) + .5) * 20, Y0 + (np.arange(ny // 5) + .5) * 20, indexing='ij'); H = dsm(x, y); wood = np.array([[(C[5 * i:5 * i + 5, 5 * j:5 * j + 5] == 1).mean() for j in range(ny // 5)] for i in range(nx // 5)])
low = gaussian_filter(maximum_filter(minimum_filter(H, 7), 5), 2.2); high = gaussian_filter(H, 1.) - 8.; w = gaussian_filter(np.clip(wood * 1.6, 0, 1), 1.5); far_hill = np.clip((low - 95) / 30, 0, 1); w = np.maximum(w, far_hill); G = low * (1 - w) + high * w
np.save(OUT + '/ground_20m.npy', np.round((G - 54.) * 10).astype(np.int16))
# ---- wide grid: 120 m, x -12 km..30 km, y +-21 km
x, y = np.meshgrid(np.arange(-12000, 30001, 120.), np.arange(-21000, 21001, 120.), indexing='ij'); H = dsm(x, y); rough = maximum_filter(H, 5) - minimum_filter(H, 5); hill = np.clip((rough - 22) / 40, 0, 1); H = gaussian_filter(np.minimum(H, gaussian_filter(minimum_filter(H, 3), 1.) + 30 * hill + 4), .6)
np.save(OUT + '/ground_120m.npy', np.round((H - 54.) * 10).astype(np.int16))
# ---- buildings: outline, height, kind
out = []; ds = {}
for g, h, n, k, src, i in B:
    p = g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda z: z.area); p = p.simplify(4e-6); P = b(np.array(p.exterior.coords)[:-1, :2]); a = LineString(np.r_[P, P[:1]]); area = abs(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)) / 2); m = P.mean(0)
    s_ = json.loads(src)[0]['dataset']; ds[s_] = ds.get(s_, 0) + 1
    if area < 25 or not (X0 - 1500 < m[0] < 5500 and -4500 < m[1] < 4500): continue
    if abs(m[0]) < 45 and -20 < m[1] < 60: continue                                # the temple itself
    rnd = (int(np.abs(m).sum() * 7) % 100) / 100
    if h is None: h = n * 3.1 + 1.5 if n else (8.5 if area < 260 else 13 + 9 * rnd if area < 700 else 16 + 24 * rnd)
    kind = 1 if k == 'apartments' or (h > 28 and k is None and area < 1500) else 2 if k == 'house' or area < 260 else 3; out.append([round(float(h), 1), kind, P.round(1).tolist()])
print(len(out), 'buildings', ds)
gzip.GzipFile(OUT + '/city.json.gz', 'wb', mtime=0).write(json.dumps(dict(buildings=out, roads=[r for r in R if any(X0 < p[0] < X1 and Y0 < p[1] < Y1 for p in r[2])]), separators=(',', ':')).encode())
from PIL import Image
Image.fromarray(C).save(OUT + '/cover_4m.png', optimize=True); print({int(k): int(v) for k, v in zip(*np.unique(C, return_counts=True))})
