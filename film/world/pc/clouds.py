"""Cloud banks over the ocean: density grids and, for the light, the depth of cloud towards the low sun. Frame: P.A_CANYON."""
from pcio import *
from gen import nj, nb, fbm, worley, ss
@nj()
def _h3(i, j, k, s): h = (i*73856093) ^ (j*19349663) ^ (k*83492791) ^ (s*2654435761); h = (h ^ (h >> 13))*1274126177 & 0x7fffffff; return h
@nj()
def _bill(x, y, z, s):
    a, b, c = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); m = 9.
    for i in range(a-1, a+2):
        for j in range(b-1, b+2):
            for k in range(c-1, c+2):
                h = _h3(i, j, k, s); d = (i+(h & 1023)/1023.-x)**2+(j+((h >> 10) & 1023)/1023.-y)**2+(k+((h >> 20) & 1023)/1023.-z)**2
                if d < m: m = d
    return max(0., 1.-np.sqrt(m))
@nj(parallel=True)
def _bl(X, Y, z, s):
    o = np.empty(X.size)
    for q in nb.prange(X.size): x = X[q]; y = Y[q]; o[q] = .58*_bill(x*2.1, y*2.1, z, s)+.30*_bill(x*4.7+3, y*4.7, z*2, s+1)+.16*_bill(x*10.3, y*10.3+5, z*4, s+2)+.09*_bill(x*23., y*23.+5, z*8, s+3)
    return o
def billows(X, Y, z, s): return _bl(X.ravel(), Y.ravel(), z, s).reshape(X.shape)
@nj(parallel=True)
def _fill(top, bot, cov, x0, y0, z0, dx, dz, D, sc):
    nz, ny, nx = D.shape
    for k in nb.prange(nz):
        z = z0+(k+.5)*dz
        for j in range(ny):
            for i in range(nx):
                if cov[j, i] < .02 or z > top[j, i]+30 or z < bot[j, i]-20: continue
                x = x0+(i+.5)*dx; y = y0+(j+.5)*dx; h = (z-bot[j, i])/max(top[j, i]-bot[j, i], 20.); e = .60*_bill(x/(150*sc), y/(150*sc), z/(120*sc), 5)+.30*_bill(x/(62*sc)+3, y/(62*sc), z/(52*sc), 6)+.15*_bill(x/(29*sc), y/(29*sc)+5, z/(26*sc), 7); f = min(1., (1-h)*2.6)*min(1., max(h+.06, 0.)*7.); v = cov[j, i]*f*1.25-(.80-e)*(.55+.55*max(h, 0.)); D[k, j, i] = int(255*min(max(v*1.25, 0.), 1.))
@nj(parallel=True)
def _sun(D, sx, sy, sz, dx, dz, sigma):
    nz, ny, nx = D.shape; o = np.zeros(D.shape, np.uint8); st = dx*1.3
    for k in nb.prange(nz):
        for j in range(ny):
            for i in range(nx):
                a = 0.; x = float(i); y = float(j); z = float(k)
                for s in range(30):
                    h = st*(1+.10*s); x += sx*h/dx; y += sy*h/dx; z += sz*h/dz
                    if z >= nz-1 or z < 0 or x < 0 or y < 0 or x >= nx-1 or y >= ny-1: break
                    a += D[int(z), int(y), int(x)]/255.*sigma*h*.62
                    if a > 12: break
                o[k, j, i] = int(min(a/12., 1.)*255)
    return o
def deck(d, name, box, dx, dz, sun, sigma, sc, cover):
    """cover(X, Y): coverage 0..1, top and bottom heights"""
    x0, x1, y0, y1, z0, z1 = box; x = np.arange(x0+dx/2, x1, dx); y = np.arange(y0+dx/2, y1, dx); X, Y = np.meshgrid(x, y); cov, top, bot = [np.asarray(q, float) for q in cover(X, Y)]; D = np.zeros((int((z1-z0)/dz), len(y), len(x)), np.uint8); _fill(top, bot, cov, x0, y0, z0, dx, dz, D, sc); O = _sun(D, *map(float, sun), dx, dz, sigma*2.6); U = np.cumsum(D[::-1].astype(np.float32), 0)[::-1]/255*sigma*dz; np.save(d+'/%s_u.npy' % name, (np.clip(U/7, 0, 1)*255).astype(np.uint8)); np.save(d+'/%s_d.npy' % name, D); np.save(d+'/%s_o.npy' % name, O); return 'cloud %s/%s_d.npy %s/%s_o.npy %g %g %g %g %g %g %g .66' % (d, name, d, name, x0, y0, z0, dx, dx, dz, sigma)
def low(X, Y):                                                                       # broken cumulus over open water, thickening towards the coast
    w = fbm(X/900, Y/900, 4, 500)*260; c = 1-worley((X+w)/760, (Y+w*.6)/600, 510)[..., 0]; b = fbm(X/2300, Y/1900, 4, 520); k = ss(c+.95*b+.50*ss(Y, -4300, -2900), .92, 1.22)*(1-ss(Y+500*b, -1900, -1250)); big = .5+.5*fbm(X/1500, Y/1500, 3, 530); return k, 300+110*np.clip(c, 0, 1)+190*np.clip(c*k, 0, 1)*np.clip(big+.3, .3, 1.3), 270+30*b
def build(d, sun): return deck(d, 'low', (-5200, 6600, -7600, -1100, 200., 700.), 22., 14., sun, .055, 1., low)
def field(X, Y):                                                                     # fair weather cumulus in loose streets, with open water under the sun
    w = fbm(X/700, Y/700, 4, 600)*230; c = 1-worley((X+w)/640, (Y+w*.6)/520, 610)[..., 0]; b = fbm(X/1700, Y/1500, 4, 620); xs = 887-.16*(Y+5666); gap = np.exp(-((X-xs)/(420+.10*np.maximum(Y+5666, 0)))**2); k = ss(c+.80*b-.55*gap, .60, 1.0); big = .5+.5*fbm(X/1500, Y/1500, 3, 630); return k, 290+90*np.clip(c, 0, 1)+260*np.clip(c*k, 0, 1)*np.clip(big+.3, .3, 1.3), 265+25*b
def build_sea(d, sun): return deck(d, 'sea2', (-6200, 6800, -7600, 9400, 210., 780.), 25., 15., sun, .050, .58, field)
