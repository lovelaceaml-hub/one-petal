"""Clouds. Each one is a grid of distances to its skin (half metres, 128 = skin, more = inside) with the large puffs in it; the tracer adds the
puffs under 34 m. Two more grids hold the depth of cloud towards the sun and straight up (0..255 for 0..12)."""
from wgio import *
from gen import *
@nj()
def _h3(i, j, k, s):
    h = (i*73856093) ^ (j*19349663) ^ (k*83492791) ^ (s*2654435761); h = (h ^ (h >> 13))*1274126177 & 0x7fffffff; return h
@nj()
def _bill(x, y, z, s):
    """3D cell noise, 1 at the middle of a round puff, 0 at the creases"""
    a, b, c = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); m = 9.
    for i in range(a-1, a+2):
        for j in range(b-1, b+2):
            for k in range(c-1, c+2):
                h = _h3(i, j, k, s); d = (i+(h & 1023)/1023.-x)**2+(j+((h >> 10) & 1023)/1023.-y)**2+(k+((h >> 20) & 1023)/1023.-z)**2
                if d < m: m = d
    return max(0., 1.-np.sqrt(m))
@nj(parallel=True)
def _skin(top, bot, slope, wx, wy, x0, y0, z0, dx, dz, nz, amp):
    """Distance to the skin of a layer whose top and bottom are height maps, with two sizes of round puffs in 3D."""
    ny, nx = top.shape; D = np.empty((nz, ny, nx), np.uint8)
    for k in nb.prange(nz):
        z = z0+(k+.5)*dz
        for j in range(ny):
            for i in range(nx):
                f = min((top[j,i]-z)*slope[j,i], (z-bot[j,i])*.8)
                if -70 < f < 95:
                    x = x0+(i+.5)*dx+wx[j,i]; y = y0+(j+.5)*dx+wy[j,i]
                    f += amp*((_bill(x/104, y/104, z/88, 5)-.50)*52+(_bill(x/53+3, y/53, z/46, 6)-.50)*27)
                D[k, j, i] = int(min(max(f*2+128, 0.), 255.))
    return D
@nj(parallel=True)
def _depth(D, sx, sy, sz, dx, dz, sigma, soft, st):
    nz, ny, nx = D.shape; o = np.zeros(D.shape, np.uint8)
    for k in nb.prange(nz):
        for j in range(ny):
            for i in range(nx):
                a = 0.; x = i+.5; y = j+.5; z = k+.5
                for s in range(30):
                    h = st*(1+.12*s); x += sx*h/dx; y += sy*h/dx; z += sz*h/dz
                    if z >= nz or z < 0 or x < 0 or y < 0 or x >= nx or y >= ny: break
                    a += min(max((D[int(z), int(y), int(x)]-128)*.5/soft+.35, 0.), 1.)*sigma*h
                    if a > 12: break
                o[k,j,i] = int(min(a/12., 1.)*255)
    return o
def pack(d, name, D, sun, x0, y0, z0, dx, dz, sigma, wisp, soft=9.):
    np.save(d+'/%s_d.npy' % name, D); np.save(d+'/%s_o.npy' % name, _depth(D, *map(float, sun), dx, dz, sigma*.8, soft, dz*1.3)); np.save(d+'/%s_u.npy' % name, _depth(D, 0., 0., 1., dx, dz, sigma*.8, soft, dz*1.3))
    return 'cloud %s/%s_d.npy %s/%s_o.npy %g %g %g %g %g %g %g %g' % (d, name, d, name, x0, y0, z0, dx, dx, dz, sigma, wisp)
def layer(d, name, sun, top, bot, box, dx, dz, sigma, wisp, amp=1., seed=0):
    x0, x1, y0, y1, z0, z1 = box; ny, nx = top.shape; gy, gx = np.gradient(top, dx); x = x0+(np.arange(nx)+.5)*dx; y = y0+(np.arange(ny)+.5)*dx; X, Y = np.meshgrid(x, y)
    D = _skin(top.astype(np.float32), bot.astype(np.float32), (1/np.sqrt(1+gx*gx+gy*gy)).astype(np.float32), 26*fbm(X/170, Y/170, 3, 530+seed), 26*fbm(X/170+9, Y/170, 3, 533+seed), x0, y0, z0, dx, dz, int((z1-z0)/dz), amp); from scipy.ndimage import label, grey_opening; D = np.minimum(D, np.clip(grey_opening(D, size=(3, 5, 5)).astype(np.int16)+12, 0, 255)).astype(np.uint8); lb, n = label(D > 92); v = np.bincount(lb.ravel()); D[(v < 3.5e6/(dx*dx*dz))[lb] & (lb > 0)] = 60     # no lonely balls
    return pack(d, name, D, sun, x0, y0, z0, dx, dz, sigma, wisp)
def grid(box, dx): return np.meshgrid(np.arange(box[0]+dx/2, box[1], dx), np.arange(box[2]+dx/2, box[3], dx))
def build(d, sun):
    """Sea of cloud. It hides the foot of the snow range on both sides and the whole border between the range and the desert."""
    box = (-6200, 6200, 1100, 4300, -20., 372.); dx, dz = 10., 8.; X, Y = grid(box, dx); w = fbm(X/600, Y/600, 4, 500)*220; v = fbm(X/600+9, Y/600, 4, 503)*220
    c1 = 1-worley((X+w)/760, (Y+v)/540, 510)[..., 0]; c2 = 1-worley((X+v*.5)/265, (Y+w*.5)/205, 512)[..., 0]; b = fbm(X/900, Y/700, 4, 505)
    dome = lambda c, r: np.clip(1-((1-np.clip(c, -.5, 1))/r)**2, 0, 1); top = 34+88*dome(c1, .95)+66*dome(c2, .85)*np.clip(.35+1.1*c1, 0, 1.2)+88*b     # round heads, no points
    edge = np.minimum(ss(Y, 1220, 1540), 1-ss(Y, 3780, 4180)); cv = fbm((X+w)/430, (Y+v)/380, 5, 520)+.40*(c2-.5); cov = ss(edge*1.7-.62+cv*1.10, .0, .42); from scipy.ndimage import label, gaussian_filter; lb, _ = label(cov > .25); small = (np.bincount(lb.ravel())*dx*dx < 9e4)[lb] & (lb > 0); cov = np.where(small, 0, cov)
    g = Field(-9000, 3500, 30., np.load(CACHE+'/full/g_far_h.npy'))(X, np.maximum(Y, 3500.)); band = ss(Y+w*.5, 2950, 3250)*(1-ss(Y+v*.6, 3680, 4050)); cov = np.maximum(cov, band); top = mix(top, np.maximum(top, g+48+40*dome(c2, .85)), band)          # no gap over the line where the range ends and the desert begins
    from scipy.ndimage import grey_opening; top = mix(-75., top, gaussian_filter(cov, 2.)); top = np.minimum(top, gaussian_filter(grey_opening(top, footprint=np.hypot(*np.mgrid[-7:8, -7:8]) < 7.2), 1.5)+7); return layer(d, 'sea', sun, gaussian_filter(top, .8), np.full(X.shape, 4.), box, dx, dz, .16, .12)
def veil(d, sun):
    """Thin torn scraps that drift just over the sea of cloud and across the foot of the range"""
    box = (-6200, 6200, 1300, 4300, 120., 380.); dx, dz = 12., 8.; X, Y = grid(box, dx); w = fbm(X/420, Y/420, 5, 560)*330; n = fbm((X+w)/700, (Y+w*.6)/210, 5, 561)+.55*fbm((X+w*.4)/150, Y/70, 5, 562)+.25*fbm(X/45, Y/30, 4, 564)
    k = ss(n, .16, .62)*np.minimum(ss(Y, 1500, 1900), 1-ss(Y, 3500, 4000)); mid = 205+75*fbm(X/700, Y/500, 4, 563); from scipy.ndimage import label; lb, _ = label(k > .06); k = np.where((np.bincount(lb.ravel())*dx*dx < 1.2e4)[lb] | (lb == 0), 0, k); th = 30*k; return layer(d, 'veil', sun, np.where(k > .02, mid+th, mid-60), np.where(k > .02, mid-th*.5, mid+60), box, dx, dz, .022, .62, .7, 7)
def exit_bank(d, sun):
    """The cloud ahead that the climb goes into from frame 666 on: a wall of puffs with folds, base near 250 m, front at y 5450."""
    box = (-1300., 1000., 5250., 6750., 120., 1210.); dx, dz = 12., 11.; X, Y = grid(box, dx); w = fbm(X/420, Y/420, 4, 570)*150; v = fbm(X/420+9, Y/420, 4, 573)*150
    c1 = 1-worley((X+w)/470, (Y+v)/430, 575)[..., 0]; c2 = 1-worley((X+v*.5)/210, (Y+w*.5)/190, 577)[..., 0]; body = ss(Y+190*(c2-.5)+150*(c1-.5)+70*fbm(X/160, 3., 3, 579), 5400, 5640)*(1-ss(np.abs(X+150)+120*c1, 900, 1150))*(1-ss(Y, 6450, 6700))
    from scipy.ndimage import gaussian_filter; top = mix(60., 800+330*np.clip(c1, 0, 1)+150*np.clip(c2, 0, 1), body); base = 285+130*fbm(X/330, Y/300, 4, 581)+45*fbm(X/90, Y/80, 3, 582)-60*c2; return layer(d, 'bank', sun, gaussian_filter(top, 1.), base, box, dx, dz, .034, .66, .8, 11)
