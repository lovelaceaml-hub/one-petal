"""Sea of cloud between the snow range and the desert: a density grid and, for light, the depth of cloud towards the sun."""
from wgio import *
from gen import *
X0, X1, Y0, Y1, Z0, Z1, DX, DZ = -6200, 6200, 1180, 4260, 0., 360., 14., 9.
@nj(parallel=True)
def _fill(zt, zb, cov, z, out, soft):
    for k in nb.prange(z.size):
        for j in range(zt.shape[0]):
            for i in range(zt.shape[1]):
                a = min(max((zt[j,i]-z[k])/soft, 0.), 1.); b = min(max((z[k]-zb[j,i])/30., 0.), 1.); out[k,j,i] = int(255*a*(2-a)*b*cov[j,i])
@nj(parallel=True)
def _sun(D, sx, sy, sz, dx, dz, sigma):
    nz, ny, nx = D.shape; o = np.zeros(D.shape, np.uint8); st = 26.
    for k in nb.prange(nz):
        for j in range(ny):
            for i in range(nx):
                a = 0.; x = float(i); y = float(j); z = float(k)
                for s in range(24):
                    h = st*(1+.12*s); x += sx*h/dx; y += sy*h/dx; z += sz*h/dz
                    if z >= nz-1 or x < 0 or y < 0 or x >= nx-1 or y >= ny-1: break
                    a += D[int(max(z, 0)), int(y), int(x)]/255.*sigma*h*.62
                    if a > 12: break
                o[k,j,i] = int(min(a/12., 1.)*255)
    return o
def build(d, sun, sigma=.10):
    x = np.arange(X0+DX/2, X1, DX); y = np.arange(Y0+DX/2, Y1, DX); z = np.arange(Z0+DZ/2, Z1, DZ); X, Y = np.meshgrid(x, y); w = fbm(X/600, Y/600, 4, 500)*220; v = fbm(X/600+9, Y/600, 4, 503)*220
    c1 = 1-worley((X+w)/620, (Y+v)/430, 510)[..., 0]; c2 = 1-worley((X+v*.5)/215, (Y+w*.5)/170, 512)[..., 0]; c3 = 1-worley((X+w*.3)/84, (Y+v*.3)/72, 514)[..., 0]; c4 = 1-worley((X+w*.2)/41, (Y+v*.2)/37, 516)[..., 0]; b = fbm(X/900, Y/700, 4, 505)
    top = 46+75*np.clip(c1, 0, 1)**1.3+66*np.clip(c2, 0, 1)**1.1+34*np.clip(c3, 0, 1)*np.clip(.3+1.2*c2, 0, 1)+15*np.clip(c4, 0, 1)+70*b; edge = np.minimum(ss(Y, 1230, 1560), 1-ss(Y, 3180, 4120)); cv = fbm((X+w)/480, (Y+v)/420, 5, 520)+.45*(c2-.5)+.2*(c3-.5); cov = ss(edge*1.5-.62+cv*1.15, .0, .30); from scipy.ndimage import label, gaussian_filter; lb, _ = label(cov > .25); small = (np.bincount(lb.ravel())*DX*DX < 9e4)[lb] & (lb > 0); big = gaussian_filter(((lb > 0) & ~small).astype(float), 5); cov = cov*ss(big, .02, .22); top = 40+(top-40)*np.clip(.35+.75*cov*edge+.1, 0, 1); D = np.empty((len(z), len(y), len(x)), np.uint8); _fill(top, np.full(X.shape, 12.)+30*(1-edge)*(1+b), cov, z, D, 24.); O = _sun(D, *map(float, sun), DX, DZ, sigma); np.save(d+'/cloud_d.npy', D); np.save(d+'/cloud_o.npy', O); return 'cloud %s/cloud_d.npy %s/cloud_o.npy %g %g %g %g %g %g %g .62' % (d, d, X0, Y0, Z0, DX, DX, DZ, sigma)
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
def _puffs(L, base, x0, y0, z0, dx, dz, D):
    nz, ny, nx = D.shape
    for k in nb.prange(nz):
        z = z0+(k+.5)*dz
        for j in range(ny):
            y = y0+(j+.5)*dx
            for i in range(nx):
                x = x0+(i+.5)*dx; f = -1.
                for l in range(L.shape[0]):
                    r = L[l, 3]; ex = (x-L[l, 0])/r; ey = (y-L[l, 1])/r; ez = (z-L[l, 2])/(r*.86); q = ex*ex+ey*ey+ez*ez
                    if q < 2.6: f = max(f, (1.-np.sqrt(q))*min(r/130., 2.2))
                if f > -.75:
                    n = .62*_bill(x/118, y/118, z/104, 5)+.30*_bill(x/52+3, y/52, z/47, 6)+.14*_bill(x/27, y/27+5, z/25, 7); lo = (z-base)/90.; f = f*1.25+(n-.44)*1.15*min(max(.35+lo, .25), 1.); g = min(max((z-base-10*np.sin(x/90.)*np.cos(y/70.))/34., 0.), 1.); D[k, j, i] = int(255*min(max(f*2.3, 0.), 1.)*g)
def exit_bank(d, sun, sigma=.040):
    """The one cumulus on the flight line that the climb goes into at frame 670. It is above the picture from frame 634 to 668, so it is only switched on in that time."""
    x0, x1, y0, y1, z0, z1, dx, dz, base = -1300., 700., 5150., 6900., 570., 1290., 15., 15., 600.; rng = np.random.default_rng(77); C = [(-300., 5950., 430.)]
    for _ in range(0):                                                    # set to 4000 for a whole field of them
        c = (rng.uniform(x0+350, x1-350), rng.uniform(y0+350, y1-350), rng.choice([150., 210., 280., 340.], p=[.35, .33, .22, .10]))
        if len(C) < 34 and all(np.hypot(c[0]-q[0], (c[1]-q[1])*1.1) > (c[2]+q[2])*1.45+110 for q in C) and fbm(np.array([c[0]/2100]), np.array([c[1]/2100]), 2, 33)[0] > -.12: C.append(c)
    L = []
    for n, (cx, cy, r) in enumerate(C):
        L.append((cx, cy, base+r*.18, r*.62)); m = 9 if n else 16
        for k in range(m): a = rng.uniform(0, 6.28); q = r*rng.uniform(.25, .85); s = r*rng.uniform(.26, .5)*(1.1-.35*q/r); L.append((cx+q*np.cos(a)*1.15, cy+q*np.sin(a), base+s*rng.uniform(.1, .9)+max(0, .5-q/r)*r*.9, s))
    D = np.zeros((int((z1-z0)/dz), int((y1-y0)/dx), int((x1-x0)/dx)), np.uint8); _puffs(np.array(L), base, x0, y0, z0, dx, dz, D); O = _sun(D, *map(float, sun), dx, dz, sigma); np.save(d+'/bank_d.npy', D); np.save(d+'/bank_o.npy', O); return 'cloud %s/bank_d.npy %s/bank_o.npy %g %g %g %g %g %g %.5f .62' % (d, d, x0, y0, z0, dx, dx, dz, sigma)
