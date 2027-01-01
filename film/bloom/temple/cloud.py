"""Morning haze that lies low, and the bank of cloud the lens flies into. Everything is worked out along each view ray through one density field in space, so nothing pops or slides between frames."""
import math, numpy as np
from numba import njit, prange
from scipy.ndimage import gaussian_filter, maximum_filter
WEST = (.883, .469)


def noises(n=128, seed=5):
    """Two tiling volumes: billows (rounded lumps, inverted cell distance over three sizes) and a soft drift."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); g = (np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing='ij'), -1).reshape(-1, 3) + .5) / n; out = np.zeros(n ** 3)
    for cells, w in ((4, .58), (9, .28), (19, .14)):
        p = (np.stack(np.meshgrid(*[np.arange(cells)] * 3, indexing='ij'), -1).reshape(-1, 3) + r.random((cells ** 3, 3))) / cells; d = cKDTree(p, boxsize=1.).query(g % 1., workers=-1)[0] * cells; out += w * (1 - np.clip(d, 0, 1.2) / 1.2)
    a = out.reshape(n, n, n); a = (a - a.min()) / (a.max() - a.min()); b = gaussian_filter(r.random((n, n, n)), 5, mode='wrap') * 1. + gaussian_filter(r.random((n, n, n)), 2, mode='wrap') * .35; b = (b - b.mean()) / b.std(); return a.astype(np.float32), np.clip(.5 + .22 * b, 0, 1).astype(np.float32)


@njit(fastmath=True, cache=True)
def samp(N, x, y, z):
    n = N.shape[0]; x = (x % 1.) * n; y = (y % 1.) * n; z = (z % 1.) * n; i = int(x); j = int(y); k = int(z); fx = x - i; fy = y - j; fz = z - k; i %= n; j %= n; k %= n; I = (i + 1) % n; J = (j + 1) % n; K = (k + 1) % n
    a = (N[i, j, k] * (1 - fx) + N[I, j, k] * fx) * (1 - fy) + (N[i, J, k] * (1 - fx) + N[I, J, k] * fx) * fy; b = (N[i, j, K] * (1 - fx) + N[I, j, K] * fx) * (1 - fy) + (N[i, J, K] * (1 - fx) + N[I, J, K] * fx) * fy; return a * (1 - fz) + b * fz
@njit(fastmath=True, cache=True)
def ramp(x, a, b): t = min(max((x - a) / (b - a), 0.), 1.); return t * t * (3 - 2 * t)


@njit(fastmath=True, cache=True)
def dens(A, B, x, y, z, fine):
    """Cloud water at a place, 0 to 1. A broken layer over the valley to the west: ragged underside near 215 m, rounded tops, thinner toward the house."""
    if z < 175. or z > 760.: return 0.
    w = x * .883 + y * .469; s = -x * .469 + y * .883; here = ramp(w, 40., 300.) * (1. - ramp(abs(s) - .9 * w, -100., 200.))            # the bank lies to the west only
    if here <= 0.: return 0.
    b = samp(B, x / 2600. + .13, y / 2600. + .37, .31); u = samp(B, x / 900. + .6, y / 900. + .2, z / 1100.)
    base = 262. - 46. * (u - .5) * 2. - 22. * ramp(w, 300., 700.); top = 330. + 330. * ramp(b, .30, .80) + 130. * ramp(w, 250., 900.); h = (z - base) / (top - base)
    if h <= 0. or h >= 1.: return 0.
    cov = -.16 + .90 * ramp(w, 90., 470.) + .55 * (b - .5) + .35 * (u - .5); shape = min(h * 5.5, 1.) * (1. - h ** 2.4); c = cov * shape + .0
    if c <= -.05: return 0.
    a = samp(A, x / 520., y / 520., z / 430.); d = c * 1.20 + (a - .64) * 1.25
    if d <= 0.: return 0.
    if fine: e = samp(A, x / 131. + .3, y / 131., z / 118.); f = samp(A, x / 37., y / 37. + .5, z / 35.); d -= (1. - .72 * min(d * 1.25, 1.)) * ((1 - e) * .56 + (1 - f) * .40)
    return min(max(d * 1.7, 0.), 1.) ** 1.25 * here


@njit(parallel=True, fastmath=True, cache=True)
def march(dist, cam, R, U, F, tx, ty, S, A, B, sig, W, H, sunc, amb_t, amb_b, far, seed, hzc):
    """Light that the cloud sends to the lens and the share of the picture that still shows through. Steps grow with distance; three orders of scattering stand in for the many real ones."""
    out = np.zeros((H, W, 5), np.float32); NS = 96
    for j in prange(H):
        for i in range(W):
            a = ((i + .5) / W * 2 - 1) * tx; b = (1 - (j + .5) / H * 2) * ty; x = F[0] + a * R[0] + b * U[0]; y = F[1] + a * R[1] + b * U[1]; z = F[2] + a * R[2] + b * U[2]; q = 1 / math.sqrt(x * x + y * y + z * z); x *= q; y *= q; z *= q
            t0 = 0.; t1 = min(dist[j, i], far)
            if abs(z) < 1e-5: z = 1e-5
            p, r = (175. - cam[2]) / z, (760. - cam[2]) / z
            if p > r: p, r = r, p
            t0 = max(t0, p); t1 = min(t1, r)
            if t1 <= t0: continue
            mu = x * S[0] + y * S[1] + z * S[2]; ph0 = 0.; g0 = .72; T = 1.; cr = cg = cb = 0.; td = tw = 0.; jt = (52.9829189 * ((.06711056 * i + .00583715 * j + seed * .618) % 1.)) % 1.; lg = math.log((t1 + 45.) / (t0 + 45.))
            P0 = .72 * (1 - .60 ** 2) / (1 + .60 ** 2 - 2 * .60 * mu) ** 1.5 + .28 * (1 - .25 ** 2) / (1 + .25 ** 2 + 2 * .25 * mu) ** 1.5; P1 = .72 * (1 - .30 ** 2) / (1 + .30 ** 2 - 2 * .30 * mu) ** 1.5 + .28; P2 = 1.
            for s in range(NS):
                t = (t0 + 45.) * math.exp(lg * (s + jt) / NS) - 45.; dt = (t + 45.) * lg / NS; px = cam[0] + x * t; py = cam[1] + y * t; pz = cam[2] + z * t; c = dens(A, B, px, py, pz, t < 1800.)
                if c <= .002: continue
                od = 0.; l = 14.; e = 0.
                for k in range(5): e += l; od += dens(A, B, px + S[0] * e, py + S[1] * e, pz + S[2] * e, False) * l; l *= 1.9
                od *= sig; L = P0 * math.exp(-od) * .85 + P1 * math.exp(-od * .30) * .52 + P2 * math.exp(-od * .08) * .30; up = min(max((pz - 190.) / 330., 0.), 1.); k_ = .62 + .38 * up; op = 1 - math.exp(-c * sig * dt)
                fr = amb_b[0] * (1 - up) + amb_t[0] * up; fg = amb_b[1] * (1 - up) + amb_t[1] * up; fb = amb_b[2] * (1 - up) + amb_t[2] * up; hz = math.exp(-t / 3200.)
                cr += T * op * ((sunc[0] * L + fr) * hz + hzc[0] * (1 - hz)); cg += T * op * ((sunc[1] * L + fg) * hz + hzc[1] * (1 - hz)); cb += T * op * ((sunc[2] * L + fb) * hz + hzc[2] * (1 - hz)); td += T * op * t; tw += T * op; T *= 1 - op
                if T < .004: T = 0.; break
            out[j, i, 0] = cr; out[j, i, 1] = cg; out[j, i, 2] = cb; out[j, i, 3] = 1 - T; out[j, i, 4] = td / tw if tw > 1e-4 else 2500.
    return out


_N = None
def over(img, dist, pose_, S, cloud, ends=None, horizon=(.47, .47, .48)):
    """Lays the cloud over a picture in scene light. pose_: p, R, U, F, tx, ty. cloud: the colour both sides of the join share, in scene light.
    ends: the same six at shutter open and shutter close. The picture carries its own blur, the cloud gets it here, by its own distance."""
    global _N
    if _N is None: _N = noises()
    p, R, U, F, tx, ty = pose_; H, W = dist.shape; k = max(1, int(round(W / 1920))); h, w = H // k, W // k; c = np.asarray(cloud, float); d = dist[:h * k, :w * k].reshape(h, k, w, k); d = np.ascontiguousarray(maximum_filter(d.max((1, 3)), 5)).astype(np.float32)           # reach a little behind near edges, they are cut out again below
    C = march(d, p, R, U, F, tx, ty, S, *_N, .036, w, h, c * np.array([.95, .82, .68]), c * np.array([.465, .49, .525]), c * np.array([.27, .29, .325]), 9000., 0, np.asarray(horizon, float)); L = np.clip(gaussian_filter(np.where(C[..., 3] < 1e-3, 2500., C[..., 4]), 6), 30, 9000).astype(np.float32); C = np.stack([gaussian_filter(C[..., i], .75) for i in range(4)], -1)
    if ends:
        from post import mblur
        a, b = ends; f = lambda X: mblur(np.ascontiguousarray(X), L, p, R, U, F, tx, ty, *a, *b); C = np.concatenate([f(C[..., :3]), f(np.repeat(C[..., 3:], 3, 2))[..., :1]], -1)
    G_ = np.clip((dist / np.maximum(np.kron(L, np.ones((k, k), np.float32))[:H, :W] if (h * k, w * k) == (H, W) else np.median(L), 1.) - .3) / .4, 0, 1).astype(np.float32)
    if ends: # with the shutter open a moving edge is a mixture: smooth the cut by the length of its path
        q = p + 90. * F; f2 = lambda c: (lambda v: np.array([v @ c[1] / (v @ c[3]) / c[4], v @ c[2] / (v @ c[3]) / c[5] * H / W]))(q - c[0]); G_ = gaussian_filter(G_, float(np.clip(np.linalg.norm(f2(a) - f2(b)) * W / 2 * .22, .4, W / 250)))
    y = np.clip((np.arange(H) + .5) / k - .5, 0, h - 1.001); x = np.clip((np.arange(W) + .5) / k - .5, 0, w - 1.001); j, i = y.astype(int), x.astype(int); v, u = (y - j)[:, None, None].astype(np.float32), (x - i)[None, :, None].astype(np.float32)
    for q in range(0, H, 256): s = slice(q, q + 256); A = (C[j[s]][:, i] * (1 - u) + C[j[s]][:, i + 1] * u) * (1 - v[s]) + (C[j[s] + 1][:, i] * (1 - u) + C[j[s] + 1][:, i + 1] * u) * v[s]; g = G_[s][..., None]; A = A * g; img[s] = img[s] * (1 - A[..., 3:]) + A[..., :3]            # what stands before the cloud keeps its clean edge
    return img
