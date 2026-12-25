"""Run once at home: cuts the survey terrain (USGS 3DEP, 1 m lidar) and the air photograph (USDA NAIP) to the flight frame, takes the baked sunlight out of the photograph, writes data/canyon.npz. prep_canyon.py FOLDER_WITH_DOWNLOADS
The flight frame is laid over the real canyon near 36.10 N 112.16 W: 1 unit = 3.6 m, forward = compass 220, height 0 = river."""
import sys, os, io, time
import numpy as np, numba as nb, cv2, zstandard
from scipy.ndimage import map_coordinates, gaussian_filter, uniform_filter, minimum_filter, maximum_filter
D = sys.argv[1]+'/'; HERE = os.path.dirname(os.path.abspath(__file__)); t0 = time.time(); say = lambda *a: print('%.0f s' % (time.time()-t0), *a, flush=True)
SC, TH, E0, N0, Z0 = 3.6, 3.839724354387525, 395920., 3996120., 719.96; c, q = np.cos(TH), np.sin(TH)
def en(x, y): return E0+(x*c+y*q)*SC, N0+(-x*q+y*c)*SC
def cut(A, ox, oy, d, x0, x1, y0, y1, st, o=1):
    x = np.arange(x0, x1, st); y = np.arange(y0, y1, st); E, N = en(x[None], y[:, None]); u, v = ((E-ox)/d-.5).astype(np.float32), ((N-oy)/d-.5).astype(np.float32); return cv2.remap(A, u, v, cv2.INTER_LINEAR if o else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
def big(A, ox, oy, d, box, st):          # cv2.remap wants sources under 32768 a side, which these are
    return cut(A, ox, oy, d, *box, st)
CORE, MID, FAR = (-760, 760, -500, 1100), (-1750, 1750, -1100, 2700), (-3600, 3600, -2600, 4200)
A1 = np.load(D+'gc_dem1.npy'); H1 = big(A1, 390400, 3990400, 1., CORE, 1/3.6)-Z0; A4 = np.load(D+'gc_dem4.npy'); H4 = big(A4, 384000, 3981000, 4., MID, 1.)-Z0; A10 = np.load(D+'dem10.npy'); HF = big(A10, 370000, 3975000, 10., FAR, 8.)-Z0; say(H1.shape, H4.shape, HF.shape, H1.min())
C1 = big(np.load(D+'gc_rgb1.npy'), 390400, 3990400, 1., CORE, 1/3.6); C4 = big(np.load(D+'gc_rgb4.npy'), 384000, 3981000, 4., MID, 1.); say('colour')
@nb.njit(parallel=True, fastmath=True)
def shade(H, d, sx, sy, sz):
    """cosine to the sun and cast shadow; H in metres, d cell in metres, sun direction in grid axes"""
    ny, nx = H.shape; o = np.zeros((ny, nx), np.float32); s = np.hypot(sx, sy); tx, ty, tz = sx/s, sy/s, sz/s*d
    for j in nb.prange(1, ny-1):
        for i in range(1, nx-1):
            gx = (H[j, i+1]-H[j, i-1])/(2*d); gy = (H[j+1, i]-H[j-1, i])/(2*d); k = (-gx*sx-gy*sy+sz)/np.sqrt(1+gx*gx+gy*gy)
            if k > 0:
                h = H[j, i]+.6; st = 1.5; r = st
                while r < 900:
                    a = int(i+tx*r); b = int(j+ty*r)
                    if a < 0 or b < 0 or a >= nx or b >= ny: break
                    if H[b, a] > h+tz*r+.4: k = 0.; break
                    r += max(1., r*.03)
            o[j, i] = max(k, 0.)
    return o
lin = lambda a: np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4).astype(np.float32)
def delight(C, H, d, name):
    f = max(int(round(8/d)), 1); h = cv2.resize(H, None, fx=1/f, fy=1/f, interpolation=cv2.INTER_AREA); I = lin(cv2.resize(C, (h.shape[1], h.shape[0]), interpolation=cv2.INTER_AREA)/255.).mean(-1); best = (-1,)
    for az, el in [(a_, e_) for a_ in (80, 110, 140, 180, 220, 250) for e_ in (30, 45, 60)]+[None]*0+[(a_, e_) for a_ in (60, 66, 72, 78, 84, 90, 96) for e_ in (18, 22, 26, 30, 34, 38)]:
        if True:
            a, e = np.radians(az), np.radians(el); dE, dN = np.sin(a)*np.cos(e), np.cos(a)*np.cos(e); s = shade(h, d*f, dE*c-dN*q, dE*q+dN*c, np.sin(e)); r = np.corrcoef(s[5:-5, 5:-5].ravel(), I[5:-5, 5:-5].ravel())[0, 1]
            if r > best[0]: best = (r, az, el)
    say(name, 'sun', best); a, e = np.radians(best[1]), np.radians(best[2]); dE, dN = np.sin(a)*np.cos(e), np.cos(a)*np.cos(e); s = shade(H, d, dE*c-dN*q, dE*q+dN*c, np.sin(e)); L = lin(C/255.); k = s[::9, ::9].ravel(); y = L[::9, ::9].reshape(-1, 3); m = np.array([[y[(k < .02), i].mean() if (k < .02).any() else .05, y[(k > .75), i].mean()] for i in range(3)]); amb = m[:, 0]; sun = (m[:, 1]-amb)/.87; say('shade', amb.round(3), 'sun', sun.round(3)); s = cv2.GaussianBlur(s, (0, 0), .8)[..., None]; al = L/(np.maximum(amb, .02)+sun*s)
    al *= .27/al[::7, ::7].mean((0, 1))[None, None].mean(); w = np.clip(s[..., 0]*4, .12, 1)[..., None].astype(np.float32); sg = 45/d; lo = cv2.GaussianBlur(al*w, (0, 0), sg)/cv2.GaussianBlur(w, (0, 0), sg)[..., None]; lc = lo/np.maximum(lo.mean(-1, keepdims=True), .01); g = al.mean(-1, keepdims=True); al = g*(lc*(1-w)*.8+al/np.maximum(g, .01)*(1-(1-w)*.8)); return np.clip(al, .015, .75)
a1, a4 = delight(C1, H1, 1., 'core'), delight(C4, H4, 3.6, 'mid')
k = [np.median(a4[600:2100, 990:2510, i])/np.median(a1[::4, ::4, i]) for i in range(3)]; a4 = a4/np.array(k, np.float32); say('match', np.round(k, 2))
def river(H, d): g = np.hypot(*np.gradient(H, d)); f = uniform_filter((g < .012).astype(np.float32), int(9/d) | 1) > .80; m = f & (H < 22); m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((int(13/d) | 1,)*2, np.uint8)); n, lb, st, _ = cv2.connectedComponentsWithStats(m); big_ = np.isin(lb, [i for i in range(1, n) if st[i, 4]*d*d > 5000]); return big_
r1, r4 = river(H1, 1.), river(H4, 3.6); say('river', r1.mean(), r4.mean(), 'height', H1[r1].min() if r1.any() else None, H1[r1].max() if r1.any() else None)
def enc(a): s = np.where(a <= .0031308, a*12.92, 1.055*np.maximum(a, 1e-6)**(1/2.4)-.055); return np.frombuffer(cv2.imencode('.jpg', (s[..., ::-1]*255+.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])[1], np.uint8)
def pack(H, st): v = np.round(H/st).astype(np.int32); dl = np.diff(np.diff(v, axis=0, prepend=0), axis=1, prepend=0); dl = dl.astype(np.int16) if abs(dl).max() < 32000 else dl; return np.frombuffer(zstandard.ZstdCompressor(level=19, threads=4).compress(np.stack([(dl.view(np.uint16) >> 8).astype(np.uint8), (dl.view(np.uint16) & 255).astype(np.uint8)]).tobytes()), np.uint8)
O = dict(h1=pack(H1, .1), s1=np.array(H1.shape), h4=pack(H4, .1), s4=np.array(H4.shape), hf=pack(HF, .5), sf=np.array(HF.shape), core=np.array(CORE, float), mid=np.array(MID, float), far=np.array(FAR, float), c1=enc(a1), c4=enc(a4), r1=np.packbits(r1), r4=np.packbits(r4)); np.savez(HERE+'/data/canyon.npz', **O); say({k: v.nbytes//1000 for k, v in O.items()}, os.path.getsize(HERE+'/data/canyon.npz')/1e6, 'MB'); cv2.imwrite(D+'../alb.jpg', cv2.resize(np.r_[(cv2.cvtColor((np.clip(a1, 0, 1)**(1/2.2)*255).astype(np.uint8), cv2.COLOR_RGB2BGR))][::-1], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)); cv2.imwrite(D+'../albm.jpg', cv2.resize(C1[::-1, :, ::-1], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA))
