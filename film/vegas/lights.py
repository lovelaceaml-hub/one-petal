"""Small lights as streaks from shutter open to shutter close, hidden by buildings through a height grid. Also the plate sampler."""
import math, os
import numpy as np
os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'numba'))
import numba as nb
@nb.njit(cache=True, fastmath=True)
def _vis(x, y, z, cx, cy, cz, hg, x0, y1, m, ztop):
    dx, dy, dz = cx-x, cy-y, cz-z; d = math.sqrt(dx*dx+dy*dy)+1e-6; sx, sy, sz = dx/d, dy/d, dz/d; s = 7.; st = 4.; H, W = hg.shape
    while s < d-3:
        zz = z+sz*s
        if zz > ztop: return 1.
        i = int((y1-(y+sy*s))/m); j = int((x+sx*s-x0)/m)
        if 0 <= i < H and 0 <= j < W and hg[i, j] > zz: return 0.
        s += st; st = min(st*1.03, 14.)
    return 1.
@nb.njit(cache=True, fastmath=True, parallel=True)
def splat(L, A, B, W, H, hg, x0, y1, m, ztop, K, sig0, size, fog, pw, nt, occ):
    """A, B: camera rows [pos, right, up, forward, (fx, fy, shift)] at shutter open and close, in pixels."""
    buf = np.zeros((nt, H, W, 3), np.float32); n = L.shape[0]
    for th in nb.prange(nt):
        out = buf[th]
        for q in range(th, n, nt):
            x, y, z = L[q, 0], L[q, 1], L[q, 2]; p = np.zeros(4); ok = True; dm = 0.
            for e in range(2):
                C = A if e == 0 else B; a, b, c = x-C[0, 0], y-C[0, 1], z-C[0, 2]; Z = a*C[3, 0]+b*C[3, 1]+c*C[3, 2]
                if Z < 4.: ok = False; break
                p[2*e] = W*.5+(a*C[1, 0]+b*C[1, 1]+c*C[1, 2])/Z*C[4, 0]; p[2*e+1] = H*(.5+C[4, 2])-(a*C[2, 0]+b*C[2, 1]+c*C[2, 2])/Z*C[4, 1]; dm += .5*math.sqrt(a*a+b*b+c*c)
            if not ok: continue
            if max(p[0], p[2]) < -8 or min(p[0], p[2]) > W+8 or max(p[1], p[3]) < -8 or min(p[1], p[3]) > H+8: continue
            v = 1.
            if occ: v = .5*(_vis(x, y, z, A[0, 0], A[0, 1], A[0, 2], hg, x0, y1, m, ztop)+_vis(x, y, z, B[0, 0], B[0, 1], B[0, 2], hg, x0, y1, m, ztop))
            if v <= 0: continue
            sg = math.sqrt(sig0*sig0+(size*A[4, 0]/dm)**2); sg = min(sg, sig0*5)
            fl = v*K*L[q, 6]*(1000./max(dm, 120.))**pw*math.exp(-dm/fog)
            ln = math.sqrt((p[2]-p[0])**2+(p[3]-p[1])**2); k = min(int(ln/(sg*1.1))+1, 400); r = int(sg*2.6+1.5); nrm = fl/(2*math.pi*sg*sg*k)
            for i in range(k):
                f = (i+.5)/k; px = p[0]+(p[2]-p[0])*f-.5; py = p[1]+(p[3]-p[1])*f-.5; ix, iy = int(math.floor(px+.5)), int(math.floor(py+.5))
                if ix < -r or iy < -r or ix >= W+r or iy >= H+r: continue
                for jy in range(max(0, iy-r), min(H, iy+r+1)):
                    gy = math.exp(-(jy-py)**2/(2*sg*sg))*nrm
                    for jx in range(max(0, ix-r), min(W, ix+r+1)):
                        g = gy*math.exp(-(jx-px)**2/(2*sg*sg)); out[jy, jx, 0] += g*L[q, 3]; out[jy, jx, 1] += g*L[q, 4]; out[jy, jx, 2] += g*L[q, 5]
    res = np.zeros((H, W, 3), np.float32)
    for i in nb.prange(H):
        for t in range(nt): res[i] += buf[t, i]
    return res
@nb.njit(cache=True, fastmath=True, parallel=True)
def resample(P, W, H, x0, dx, y0, dy, ss):
    """Crop and scale a plate. x0, y0 plate pixel of the output's left and top edge, dx, dy plate pixels per output pixel."""
    h, w, c = P.shape; out = np.zeros((H, W, c), np.float32); k = 1./(ss*ss)
    for i in nb.prange(H):
        for j in range(W):
            for a in range(ss):
                y = y0+(i+(a+.5)/ss)*dy-.5; y = min(max(y, 0.), h-1.001); iy = int(y); fy = y-iy
                for b in range(ss):
                    x = x0+(j+(b+.5)/ss)*dx-.5; x = min(max(x, 0.), w-1.001); ix = int(x); fx = x-ix
                    for q in range(c): out[i, j, q] += k*((P[iy, ix, q]*(1-fx)+P[iy, ix+1, q]*fx)*(1-fy)+(P[iy+1, ix, q]*(1-fx)+P[iy+1, ix+1, q]*fx)*fy)
    return out
