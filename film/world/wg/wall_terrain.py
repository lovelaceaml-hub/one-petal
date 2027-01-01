"""Great Wall land: Copernicus GLO-30 at Jinshanling placed under the approved flight, eroded detail, the snow range (USGS 3DEP) behind.
Flat coordinates: x right of the flight line, y along it, z height, metres. Results go to cache/wall_land.npz"""
import io, json, os, urllib.request, urllib.parse
import numpy as np, tifffile
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as g1
from wgio import *
from gen import *
import fetch
LAT0, LON0 = 40.678, 117.240; MX = 111320*np.cos(np.radians(LAT0)); MY = 111045.
GLO = ASSETS+'/terrain/Copernicus_DSM_COG_10_N40_00_E117_00_DEM.tif'; _D = None
def jin(E, N, order=3):
    global _D
    if _D is None: _D = tifffile.imread(GLO).astype(np.float32)
    r = (41-(LAT0+np.asarray(N)/MY))*3600; c = (LON0+np.asarray(E)/MX-117)*3600; r0, r1, c0, c1 = int(r.min()-20), int(r.max()+20), int(c.min()-20), int(c.max()+20); return map_coordinates(_D[r0:r1, c0:c1], [r-r0, c-c0], order=order, mode='nearest')
def wall_line():
    """Mapped wall between Jinshanling and Simatai (Overture, from OpenStreetMap), one polyline west to east, metres."""
    f = os.path.join(HERE, 'data_wall_line.json')
    return np.array(json.load(open(f))['line'])
START, DH, XO, ZO, YO = 5820., -5., 72., 124., -20.       # where on the mapped wall we enter (m from its west end), heading trim, offsets
def placement():
    L = wall_line(); s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; S = np.arange(0, s[-1], 10.); P = np.stack([g1(np.interp(S, s, L[:, i]), 1.2) for i in (0, 1)], -1); Z = jin(P[:, 0], P[:, 1]); P, Z, S = P[::-1], Z[::-1], S[::-1]
    i0 = int(np.argmin(np.abs(S-START))); b = P[i0+60]-P[i0]; h = np.arctan2(b[0], b[1])+np.radians(DH); f = np.array([np.sin(h), np.cos(h)]); r = np.array([np.cos(h), -np.sin(h)]); return dict(p0=P[i0], f=f, r=r, dz=ZO-Z[i0], heading=np.degrees(h) % 360, P=P, i0=i0)
PL = placement()
def to_flat(p): d = np.asarray(p)-PL['p0']; return np.stack([XO+d@PL['r'], YO+d@PL['f']], -1)
def to_en(x, y): return PL['p0'][0]+(x-XO)*PL['r'][0]+(y-YO)*PL['f'][0], PL['p0'][1]+(x-XO)*PL['r'][1]+(y-YO)*PL['f'][1]
def dem(x, y): E, N = to_en(x, y); return jin(E, N)+PL['dz']
SK, SLON, SLAT, SX = .29, -107.745, 37.9987, 1700.            # size used, and the place on the map that lies at x = SX, y = 2450
def usgs(name, b, W, H, parts):
    """USGS 3DEP elevation (public domain), fetched in upright strips"""
    f = ASSETS+'/terrain/'+name
    if not os.path.exists(f):
        P = []; U = []
        for k in range(parts): x0 = b[0]+(b[2]-b[0])*k/parts; u = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?'+urllib.parse.urlencode(dict(bbox='%f,%f,%f,%f' % (x0, b[1], x0+(b[2]-b[0])/parts, b[3]), bboxSR=4326, imageSR=4326, size='%d,%d' % (W//parts, H), format='tiff', pixelType='F32', interpolation='RSP_BilinearInterpolation', f='image')); U.append(u); P.append(tifffile.imread(io.BytesIO(fetch.get(u))))
        tifffile.imwrite(f, np.concatenate(P, 1).astype(np.float32), compression='zlib', predictor=3); fetch.log([('terrain/'+name, 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer', 'public domain', 'U.S. Geological Survey 3D Elevation Program', U[0]+' ('+str(parts)+' strips side by side)')])
    return tifffile.imread(f)[::-1]
def snow_range():
    """A high ridge used as an unnamed snow range at .29 of its size. Returns two samplers (heights, x0, y0, dx, dy), wide and fine, and the zero level."""
    o = []; bs = [('usgs_3dep_snow_ridge.tif', (-107.96, 37.930, -107.53, 38.045), 4720, 1600, 2), ('usgs_3dep_snow_crest.tif', (-107.8730, 37.9870, -107.7510, 38.0195), 6688, 2254, 4)]
    for n, b, W, H, k in bs: Z = usgs(n, b, W, H, k); dx = (b[2]-b[0])*111320*np.cos(np.radians(38.))/W*SK; dy = (b[3]-b[1])*111000/H*SK; o += [(Z, (b[0]-SLON)*111320*np.cos(np.radians(38.))*SK+SX, (b[1]-SLAT)*111000*SK+2450, dx, dy), dx]
    return o[0], o[1], o[2], o[3], float(np.percentile(o[0][0][:300], 20))*SK
def smax(a, b, k): h = np.clip(.5+.5*(a-b)/k, 0, 1); return b+(a-b)*h+k*h*(1-h)
def build():
    # mapped wall in flat coordinates, smoothed, and the ridge height it stands on
    W = to_flat(PL['P']); keep = (W[:, 1] > -260) & (W[:, 1] < 2600) & (np.arange(len(W)) > PL['i0']-40); W = W[keep]
    # ---- hills at 2 m
    x = np.arange(-1500, 1701, 2.); y = np.arange(-260, 2241, 2.); X, Y = np.meshgrid(x, y); H = dem(X, Y).astype(np.float32); base = H.copy()
    gy, gx = np.gradient(gaussian_filter(H, 6), 2.); sl = np.hypot(gx, gy); amp = .35+1.1*ss(sl, .12, .55)
    wx = fbm(X/150, Y/150, 3, 11)*30; wy = fbm(X/150, Y/150, 3, 14)*30
    H += amp*(6.5*(fbm((X+wx)/125, (Y+wy)/125, 6, 3, 1, .46)-.52)+2.6*fbm((X+wy)/46, (Y+wx)/46, 5, 7, 0, .42))
    hard = np.clip(.75+.9*fbm(X/70, Y/70, 4, 21), .25, 1.5).astype(np.float32); G = (H/2).astype(np.float32); G0 = G.copy(); flow = erode(G, 420000, 5, 60, .25, 1.5, .004, .22, .10, .02, 4., hard); dl = gaussian_filter(G-G0, .7); dl = 1.6*np.tanh(dl/1.6); H = (G0+dl)*2; print('erosion', np.percentile(dl*2, [1, 10, 50, 90, 99]))
    # the wall keeps its real ridge: pull a strip back to a smooth crest
    T = cKDTree(W); d, i = T.query(np.c_[X.ravel(), Y.ravel()]); d = d.reshape(X.shape).astype(np.float32); s = np.r_[0, np.cumsum(np.hypot(*np.diff(W, axis=0).T))]; zc = dem(W[:, 0], W[:, 1]); zc = g1(zc, 1.0); crest = zc[i].reshape(X.shape)
    H = mix(H, np.minimum(H, crest+.4*d)*.35+.65*(crest-.10*np.maximum(d-4, 0)-.012*np.maximum(d-4, 0)**2), 1-ss(d, 7, 34))
    # ---- rock outcrops: steep ribs broken into blocks
    gy, gx = np.gradient(gaussian_filter(H, 1.5), 2.); sl = np.hypot(gx, gy); n = fbm(X/85+wx/90, Y/85, 5, 31); sc = sl+.42*n; q = np.percentile(sc[::4, ::4], [92.5, 96.5]); rock = ss(sc, q[0], q[1])*ss(d, 9, 16)
    H = H+rock*(1.0+1.6*fbm(X/17+wx/40, Y/13, 4, 40))
    far = np.maximum(ss(Y, 1450, 2100), ss(np.abs(X-80), 1150, 1500)*0); H = H-far*170                                                     # hills sink below the sea of cloud
    np.savez(CACHE+'/wall_land.npz', x=x, y=y, H=H.astype(np.float32), rock=rock.astype(np.float32), d=d, flow=flow, wall=W, crest=zc, ws=s)
    print('heading %.1f' % PL['heading'], 'H', H.min(), H.max(), 'rock share', (rock > .5).mean(), 'crest', zc.min(), zc.max())
if __name__ == '__main__':
    f = os.path.join(HERE, 'data_wall_line.json')
    build()
