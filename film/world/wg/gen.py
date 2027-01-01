"""Noise, erosion and small geometry tools (numba)."""
import numpy as np, numba as nb
nj = lambda **k: nb.njit(cache=True, fastmath=True, **k)
@nj(inline='always')
def h2(i, j, s):
    n = (i*374761393+j*668265263+s*1274126177) & 0xffffffff; n = ((n ^ (n >> 13))*1274126177) & 0xffffffff; n = ((n ^ (n >> 16))*2246822519) & 0xffffffff; return (n ^ (n >> 15)) & 0xffffffff
@nj(inline='always')
def r2(i, j, s): return h2(i, j, s)*2.3283064365386963e-10
@nj(inline='always')
def _g(i, j, s, x, y): a = h2(i, j, s)*1.4629180792671596e-09; return np.cos(a)*x+np.sin(a)*y
@nj()
def perlin(x, y, s):
    i = int(np.floor(x)); j = int(np.floor(y)); x -= i; y -= j; u = x*x*x*(x*(x*6-15)+10); v = y*y*y*(y*(y*6-15)+10); a = _g(i, j, s, x, y); b = _g(i+1, j, s, x-1, y); c = _g(i, j+1, s, x, y-1); d = _g(i+1, j+1, s, x-1, y-1); return 1.5*(a+(b-a)*u+(c-a)*v+(a-b-c+d)*u*v)
@nj(parallel=True)
def _fbm(X, Y, o, s, m, gain):
    n = X.size; out = np.empty(n, np.float32)
    for q in nb.prange(n):
        a = .5; f = 1.; r = 0.; w = 1.
        for k in range(o):
            v = perlin(X[q]*f+k*17.3, Y[q]*f+k*5.1, s+k)
            if m == 1: v = 1-abs(v); v *= v*w; w = min(max(v*1.6, 0.), 1.)
            elif m == 2: v = abs(v)
            r += a*v; a *= gain; f *= 2.03
        out[q] = r
    return out
def fbm(x, y, o=4, s=0, mode=0, gain=.5): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return _fbm(x.ravel(), y.ravel(), o, s, mode, gain).reshape(x.shape)
@nj(parallel=True)
def _worley(X, Y, s):
    n = X.size; out = np.empty((n, 3), np.float32)
    for q in nb.prange(n):
        x = X[q]; y = Y[q]; i = int(np.floor(x)); j = int(np.floor(y)); a = 9.; b = 9.; c = 0.
        for v in range(-1, 2):
            for u in range(-1, 2):
                px = i+u+r2(i+u, j+v, s); py = j+v+r2(i+u, j+v, s+1); d = (px-x)**2+(py-y)**2
                if d < a: b = a; a = d; c = r2(i+u, j+v, s+2)
                elif d < b: b = d
        out[q, 0] = np.sqrt(a); out[q, 1] = np.sqrt(b); out[q, 2] = c
    return out
def worley(x, y, s=0): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return _worley(x.ravel(), y.ravel(), s).reshape(x.shape+(3,))
def ss(x, a, b): x = np.clip((np.asarray(x)-a)/(b-a), 0, 1); return x*x*(3-2*x)
def mix(a, b, k): return a+(b-a)*k
@nj()
def erode(H, n, seed, life, inertia, cap, mincap, dep, ero, evap, grav, hard):
    """Droplet erosion on a height map in units of cells. hard: 0..1 how easily each cell gives way."""
    h, w = H.shape; np.random.seed(seed); F = np.zeros((h, w), np.float32)
    for q in range(n):
        x = np.random.random()*(w-3)+1; y = np.random.random()*(h-3)+1; dx = 0.; dy = 0.; sp = 1.; wa = 1.; sd = 0.
        for k in range(life):
            i = int(x); j = int(y); u = x-i; v = y-j; a = H[j,i]; b = H[j,i+1]; c = H[j+1,i]; d = H[j+1,i+1]; gx = (b-a)*(1-v)+(d-c)*v; gy = (c-a)*(1-u)+(d-b)*u; h0 = a*(1-u)*(1-v)+b*u*(1-v)+c*(1-u)*v+d*u*v
            dx = dx*inertia-gx*(1-inertia); dy = dy*inertia-gy*(1-inertia); l = np.sqrt(dx*dx+dy*dy)
            if l < 1e-6: break
            dx /= l; dy /= l; x2 = x+dx; y2 = y+dy
            if x2 < 1 or y2 < 1 or x2 >= w-2 or y2 >= h-2: break
            i2 = int(x2); j2 = int(y2); u2 = x2-i2; v2 = y2-j2; h1 = H[j2,i2]*(1-u2)*(1-v2)+H[j2,i2+1]*u2*(1-v2)+H[j2+1,i2]*(1-u2)*v2+H[j2+1,i2+1]*u2*v2; dh = h1-h0; F[j,i] += wa
            cc = max(-dh, mincap)*sp*wa*cap
            if sd > cc or dh > 0: am = min(dh, sd) if dh > 0 else (sd-cc)*dep; sd -= am; H[j,i] += am*(1-u)*(1-v); H[j,i+1] += am*u*(1-v); H[j+1,i] += am*(1-u)*v; H[j+1,i+1] += am*u*v
            else:
                am = min((cc-sd)*ero, -dh)*hard[j,i]
                for jj in range(-1, 3):
                    for ii in range(-1, 3):
                        yy = j+jj; xx = i+ii
                        if 0 <= yy < h and 0 <= xx < w: q2 = max(0., 1.9-np.sqrt((xx-x)**2+(yy-y)**2)); H[yy,xx] -= am*q2*.24
                sd += am
            sp = np.sqrt(max(sp*sp-dh*grav, .01)); wa *= 1-evap; x = x2; y = y2
    return F
@nj(parallel=True)
def bilin(H, u, v):
    n = u.size; o = np.empty(n, np.float32); h, w = H.shape
    for q in nb.prange(n):
        a = min(max(u[q], 0.), w-1.001); b = min(max(v[q], 0.), h-1.001); i = int(a); j = int(b); a -= i; b -= j; o[q] = (H[j,i]*(1-a)+H[j,i+1]*a)*(1-b)+(H[j+1,i]*(1-a)+H[j+1,i+1]*a)*b
    return o
class Field:
    """Height map with its own origin and step; callable on flat coordinates."""
    def __init__(s, x0, y0, d, H): s.x0, s.y0, s.d, s.H = x0, y0, d, H.astype(np.float32)
    def __call__(s, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return bilin(s.H, ((x-s.x0)/s.d).ravel(), ((y-s.y0)/s.d).ravel()).reshape(x.shape)
    def inside(s, x, y, m=0): h, w = s.H.shape; return (x >= s.x0+m) & (y >= s.y0+m) & (x <= s.x0+(w-1)*s.d-m) & (y <= s.y0+(h-1)*s.d-m)
    def axes(s): h, w = s.H.shape; return s.x0+np.arange(w)*s.d, s.y0+np.arange(h)*s.d
@nj(parallel=True)
def _jblocks(X, Y, lx, ly, s):
    n = X.size; o = np.empty((n, 4), np.float32)
    for q in nb.prange(n):
        v = Y[q]/ly; j = int(np.floor(v))
        if v < j+.5*(r2(j, 0, s)-.5): j -= 1
        elif v >= j+1+.5*(r2(j+1, 0, s)-.5): j += 1
        a0 = j+.5*(r2(j, 0, s)-.5); a1 = j+1+.5*(r2(j+1, 0, s)-.5); u = X[q]/lx+r2(j, 7, s)*3; i = int(np.floor(u))
        if u < i+.6*(r2(i, j, s+1)-.5): i -= 1
        elif u >= i+1+.6*(r2(i+1, j, s+1)-.5): i += 1
        b0 = i+.6*(r2(i, j, s+1)-.5); b1 = i+1+.6*(r2(i+1, j, s+1)-.5); o[q, 0] = r2(i, j, s+3); o[q, 1] = min(min(v-a0, a1-v)*ly, min(u-b0, b1-u)*lx); o[q, 2] = (u-(b0+b1)/2)*lx; o[q, 3] = (v-(a0+a1)/2)*ly
    return o
def jblocks(x, y, lx, ly, s):
    """Ground cut by two sets of joints into uneven blocks: number 0..1 of the block, distance to the nearest joint, place inside the block (metres)"""
    o = _jblocks(np.asarray(x, np.float64).ravel(), np.asarray(y, np.float64).ravel(), lx, ly, s).reshape(np.shape(x)+(4,)); return [o[..., i] for i in range(4)]
@nj(parallel=True)
def _beds(q, C, w):
    o = np.empty(q.size, np.float32)
    for i in nb.prange(q.size): k = min(max(np.searchsorted(C, q[i], side='right')-1, 0), C.size-2); t = C[k+1]-C[k]; f = (q[i]-C[k])/t; g = min(max((f-.5+w)/(2*w), 0.), 1.); o[i] = C[k]+t*(.10*f+.90*g*g*(3-2*g))
    return o
