"""Puts the matter of the opening in place: sap, membrane and cell wall. Every place comes from a fixed random number, so each frame can be made alone.
Lengths in nanometres, the hero atom at the origin, z towards the lens."""
import json, os
import numpy as np
from scipy.spatial import cKDTree
import spec
HERE = os.path.dirname(os.path.abspath(__file__))
U = np.uint32
def hu(x, y, z):
    with np.errstate(over='ignore'):
        h = np.asarray(x, np.int64).astype(U) * U(374761393) + np.asarray(y, np.int64).astype(U) * U(668265263) + np.asarray(z, np.int64).astype(U) * U(1274126177)
        h = (h ^ (h >> U(13))) * U(1103515245); h ^= h >> U(16); h = h * U(0x85ebca6b); return h ^ (h >> U(13))
def hs(x, y, z): return (hu(x, y, z) & U(0xffffff)) / 16777216.
def sm(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def n1(x, k, s): i = np.floor(x).astype(np.int64); u = x - i; u = u * u * (3 - 2 * u); return 2 * (hs(i, k, s) * (1 - u) + hs(i + 1, k, s) * u) - 1
def n2(x, y, s):
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, v = x - i, y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return 2 * ((hs(i, j, s) * (1 - u) + hs(i + 1, j, s) * u) * (1 - v) + (hs(i, j + 1, s) * (1 - u) + hs(i + 1, j + 1, s) * u) * v) - 1
def rotm(a, b, c):                                    # n x 3 x 3, turns about z, y, x
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.stack([ca * cb, ca * sb * sc - sa * cc, ca * sb * cc + sa * sc, sa * cb, sa * sb * sc + ca * cc, sa * sb * cc - ca * sc, -sb, cb * sc, cb * cc], -1).reshape(-1, 3, 3)
def rot(ax, ay, az): return rotm(*(np.array([q], float) for q in (az, ay, ax)))[0]
INST = np.dtype([('R', 'f4', 9), ('p', 'f4', 3), ('s', 'f4'), ('g', 'i4'), ('mat', 'i4'), ('id', 'i4'), ('a', 'f4')])
SEG = np.dtype([('a', 'f4', 3), ('b', 'f4', 3), ('ta', 'f4', 3), ('tb', 'f4', 3), ('s0', 'f4'), ('tw0', 'f4'), ('tw1', 'f4'), ('g', 'i4'), ('mat', 'i4'), ('lay', 'i4'), ('id', 'i4')])
def inst(R, p, g, mat, idn, a, s=1.):
    n = len(p); o = np.zeros(n, INST); o['R'] = np.asarray(R).reshape(n, 9); o['p'] = p; o['s'] = s; o['g'] = g; o['mat'] = mat; o['id'] = idn; o['a'] = a; return o[o['a'] > .004]
# materials
HERO, PIGMENT, WATER, SUGAR, ION, ACID, HEAD, PROT_A, PROT_B, PROT_C, CELLULOSE, TETHER, PECTIN, POLLEN = range(14)
TAN = np.tan(np.radians(25.))                         # half the lens angle, 50 degrees in this part
R_ISO = dict(C=.113, N=.108, O=.107, H=.062, S=.125, P=.125, K=.15)   # radius of the drawn surface of equal density around one atom, nm
ATOL = .019                                           # fall off of the density, nm
# height of the top, thickness, direction of the strands on screen at the end (degrees), spread within the layer
LAYERS = [(94., 22., 126, 13), (236., 36., 106, 13), (520., 60., 127, 12)]


class Matter:
    def __init__(s, lib, nt):
        m = json.load(open(os.path.join(HERE, 'matter.json'))); s.lib = lib; s.nt = nt; lib.micro_grid_clear()
        s.M = {k: (np.array(list(v['el'])), np.array(v['pm'], float).reshape(-1, 3) / 1000) for k, v in m.items()}
        h = json.load(open(os.path.join(HERE, 'molecule_posed.json'))); s.hero_el, s.hero_X = np.array(h['elements']), np.array(h['xyz'], float); s.g = {}
        X = s.hero_X - s.hero_X.mean(0); s.M['PIG'] = (s.hero_el, X)
        s.M['PIG2'] = (np.r_[s.hero_el, s.hero_el], np.r_[X - [0, 0, .18], X @ rot(np.pi, 0, .7).T + [0, 0, .18]])      # pigments pile up like coins, .36 nm apart
        s.M['PIG3'] = (np.r_[s.hero_el, s.hero_el, s.hero_el], np.r_[X - [0, 0, .36], X @ rot(np.pi, 0, .7).T, X @ rot(0, 0, 1.5).T + [0, 0, .36]])
        s.M['HOH'] = (np.array(list('OHH')), np.array([[0, .0066, 0], [.0757, -.0520, 0], [-.0757, -.0520, 0]])); s.M['ION'] = (np.array(['K']), np.zeros((1, 3)))
        el, X = s.M['CELL']; one = slice(22 * 7, 22 * 8); c = X[one] - [0, X[one][:, 1].mean(), X[one][:, 2].mean()]; s.M['CHAIN'] = (el[one], c)
        side = c[:11] * [1, .8, .8] + [.1, .47, .06]; side2 = c[11:] * [1, .8, .8] + [.05, -.47, -.05]; s.M['XYLO'] = (np.r_[el[one], el[:11], el[:11]], np.r_[c, side, side2])
    def grid(s, k):
        if k not in s.g:
            el, X = s.M[k]; per = 1.038 if k in ('CELL', 'CHAIN', 'XYLO') else 0.; big = k in ('AQP', 'CSC', 'PUMP'); vx = .055 if big else .016 if k in ('HOH', 'ION') else .024
            grow = (1.72 if k == 'CELL' else 1.55) if per else 1.15 if big else 1.0         # these have no hydrogens in the file: each carbon is drawn as a united atom
            A = np.c_[X, [(.084 if k == 'HOH' and e == 'H' else R_ISO[e]) * grow for e in el]].astype(np.float32); A[:, 0] %= per if per else 1e9; s.g[k] = -1
            if not per: A[:, 0] = X[:, 0]
            if k == 'CELL':                            # hydrogen bonds hold neighbouring chains together: the density there closes the gaps to shallow grooves
                from scipy.spatial import ConvexHull; H = ConvexHull(X[:, 1:]).equations; Y, Z = np.meshgrid(np.arange(-2.2, 2.21, .2), np.arange(-1.6, 1.61, .2)); q = np.c_[Y.ravel(), Z.ravel()]; q = q[(q @ H[:, :2].T + H[:, 2]).max(1) < -.13]
                A = np.r_[A, np.array([(a, y, z, .25) for y, z in q for a in np.arange(0, 1.037, .1298)], np.float32)]
            A = np.ascontiguousarray(A); s.g[k] = s.lib.micro_grid(A.ctypes.data, len(A), F(vx), F(.040 if per else .013 if k == 'HOH' else ATOL), F(per), s.nt)
        return s.g[k]

    # ---------------------------------------------------------------- the sap
    def lattice(s, sp, z0, z1, D, seed, pad):
        """Points of a jittered lattice inside the view between two heights."""
        out = []
        for k in range(int(np.floor(z0 / sp)), int(np.ceil(z1 / sp))):
            hw = max(0., (D - k * sp)) * TAN * 1.04 + pad; hh = max(0., (D - k * sp)) * TAN * 1.04 + pad if D > 21 else hw * .62; i = np.arange(-int(hw / sp) - 1, int(hw / sp) + 1); j = np.arange(-int(hh / sp) - 1, int(hh / sp) + 1); a, b = np.meshgrid(i, j); a, b = a.ravel(), b.ravel(); c = k * 7 + seed * 1009
            out.append(np.c_[a, b, np.full(len(a), k), (a + hs(a, b, c)) * sp, (b + hs(a, b, c + 1)) * sp, (k + hs(a, b, c + 2)) * sp])
        q = np.concatenate(out) if out else np.zeros((0, 6)); return q[:, :3].astype(np.int64), q[:, 3:]
    def sap(s, t, D, top=29.):
        zlow = -min(26., 2.2 + 1.5 * D); hs3 = lambda I, q, c: hs(I[:, 0], I[:, 1], I[:, 2] * 13 + c + q * 100)
        S = []; near = lambda P: sm(.34, .62, (D - P[:, 2]) / D)
        def free(P, r):                                # the hero keeps clear water about it, and a clear way to the lens
            rho = np.hypot(P[:, 0] + .2, P[:, 1] + .05); z = P[:, 2]; keep = np.where(z > -1.0 - r, rho > 1.75 + r + np.maximum(z, 0) * .16, True); return keep & (P[:, 2] < top)
        def move(I, P, k, amp): q = [hs3(I, k, 30 + i) * 6.283 for i in range(3)]; return P + amp * np.stack([np.sin(t * 1.3 + q[0]), np.sin(t * 1.1 + q[1]), np.sin(t * .9 + q[2])], 1)
        def turn(I, k, w): q = [hs3(I, k, 40 + i) for i in range(3)]; return rotm(q[0] * 6.283 + w * t * (q[1] - .5), np.arcsin(2 * q[1] - 1) + .25 * w * np.sin(t + q[2] * 6), q[2] * 6.283 + w * t * (q[0] - .5))
        front = lambda P: np.where(P[:, 2] > -.6, .12, 1.)
        I, P = s.lattice(4.3, zlow, top + 4, D, 1, 1.5); P = move(I, P, 1, .35); k = free(P, .95) & (hs3(I, 1, 9) < np.where(P[:, 2] > -.6, .42, .9)) & (P[:, 2] < top - 1); I, P = I[k], P[k]; kind = hs3(I, 1, 10); big = P
        for nme, lo, hi in (('PIG', 0, .5), ('PIG2', .5, .8), ('PIG3', .8, 1)): k = (kind >= lo) & (kind < hi); S.append(inst(turn(I, 1, .5)[k], P[k], s.grid(nme), PIGMENT, hu(I[k, 0], I[k, 1], I[k, 2]) >> U(8), near(P[k])))
        tree = cKDTree(big) if len(big) else None; clear = lambda P, r: tree.query(P, distance_upper_bound=r)[0] > r if tree is not None and len(P) else np.ones(len(P), bool)
        I, P = s.lattice(1.42, zlow, top, D, 2, .8); P = move(I, P, 2, .16); k = free(P, .42) & (hs3(I, 2, 9) < front(P)); I, P = I[k], P[k]; k = clear(P, .72); I, P = I[k], P[k]; kind = hs3(I, 2, 10); sug = P
        for nme, m, lo, hi in (('BGC', SUGAR, 0, .42), ('FRU', SUGAR, .42, .72), ('SUC', SUGAR, .72, .86), ('LMR', ACID, .86, 1)): k = (kind >= lo) & (kind < hi); S.append(inst(turn(I, 2, 1.)[k], P[k], s.grid(nme), m, hu(I[k, 0], I[k, 1], I[k, 2]) >> U(8), near(P[k])))
        both = cKDTree(np.r_[big, sug]) if len(sug) else tree
        I, P = s.lattice(2.1, zlow, top, D, 3, .4); P = move(I, P, 3, .12); k = free(P, .2) & (hs3(I, 3, 9) < front(P)); I, P = I[k], P[k]; k = both.query(P, distance_upper_bound=.5)[0] > .46 if both is not None and len(P) else np.ones(len(P), bool); I, P = I[k], P[k]; S.append(inst(turn(I, 3, 1.), P, s.grid('ION'), ION, hu(I[:, 0], I[:, 1], I[:, 2]) >> U(8), near(P)))
        # water: true crowding (33 in every cubic nanometre) in the depth, thinned towards the lens so that one can see into it
        I, P = s.lattice(.3105, max(zlow, -11.5), min(2.0, .3 * D), D, 4, .2); full = 1 - .55 * sm(30, 46, np.array(D)); pr = np.where(P[:, 2] > -1., .012, .03 + (full - .03) * sm(-2.6, -8.5, P[:, 2])); k = (hs3(I, 4, 9) < pr) & free(P, .1); I, P = I[k], P[k]
        if len(P): P = move(I, P, 4, .03); k = both.query(P, distance_upper_bound=.42)[0] > .41; I, P = I[k], P[k]; S.append(inst(turn(I, 4, 1.5), P, s.grid('HOH'), WATER, hu(I[:, 0], I[:, 1], I[:, 2]) >> U(8), near(P)))
        return np.concatenate(S)

    # ---------------------------------------------------------------- the membrane
    Z_MEM = 34.
    def sheet(s, x, y, t): return s.Z_MEM + 1.5 * n2(x / 21. + .3, y / 21. + t * .10, 71) + .5 * n2(x / 8., y / 8. + t * .2, 72)
    def membrane(s, t, D):
        d = D - s.Z_MEM; hw = d * TAN * 1.05 + 5; S = []
        cut = d * TAN * 1.12 * (1 - float(sm(50, 86, np.array(D))))                           # while the lens rises out of it, the sheet is open in the middle and shows its two halves; then it closes
        def alpha(x, y, z): r = np.hypot(x - .8, y + .5); an = np.arctan2(y + .5, x - .8); r = r * (1 + .20 * np.sin(an * 2 + .7) + .13 * np.sin(an * 3 + 2.1) + .06 * np.sin(an * 7)); a = sm(cut - .45, cut + .45, r) if cut > .05 else 1.; return a * sm(.05, .30, (D - z) / D)
        C = 12.5; q = np.arange(-int(hw / C) - 2, int(hw / C) + 2); a, b = np.meshgrid(q, q); a, b = a.ravel(), b.ravel(); k = (hs(a, b, 80) < .72); a, b = a[k], b[k]; x, y = (a + .5 + .42 * (hs(a, b, 81) - .5)) * C, (b + .5 + .42 * (hs(a, b, 82) - .5)) * C; kind = hs(a, b, 83); foot = [[], []]
        for nme, m, lo, hi in (('AQP', PROT_A, 0, .5), ('PUMP', PROT_B, .5, .80), ('CSC', PROT_C, .80, 1)):
            for i in np.nonzero((kind >= lo) & (kind < hi) & (np.hypot(x, y) < hw * 1.3 + 7))[0]:
                R = rotm(np.array([hs(a[i], b[i], 84) * 6.283 + .05 * np.sin(t + i)]), np.array([.06 * np.sin(t * .8 + i)]), np.array([.06 * np.cos(t * .7 + i)]))[0]; p = np.array([x[i], y[i], s.sheet(x[i], y[i], t)]); X = s.M[nme][1] @ R.T
                for side in (0, 1): z = X[:, 2] * (1 if side == 0 else -1); foot[side].append(X[(z > .1) & (z < 2.3)][::3, :2] + p[:2])
                S.append(inst(R[None], p[None], s.grid(nme), m, 7 + i, alpha(p[:1], p[1:2], p[2:])))
        P = .845; i = np.arange(-int(hw * 1.2 / P) - 2, int(hw * 1.2 / P) + 2); j = np.arange(-int(hw * .95 / P / .866) - 2, int(hw * .95 / P / .866) + 2); a, b = np.meshgrid(i, j); a, b = a.ravel(), b.ravel()
        for side in (0, 1):
            sd = 90 + side * 10; x = (a + .5 * (b & 1) + .36 * (hs(a, b, sd) - .5)) * P; y = (b + .36 * (hs(a, b, sd + 1) - .5)) * P * .866; x = x + .10 * np.sin(t * 2.1 + hs(a, b, sd + 2) * 6.3); y = y + .10 * np.sin(t * 1.8 + hs(a, b, sd + 3) * 6.3); k = np.ones(len(x), bool)
            if foot[side]: f = np.concatenate(foot[side]); k = cKDTree(f).query(np.c_[x, y], distance_upper_bound=.5)[0] > .44 if len(f) else k
            x, y, aa, bb = x[k], y[k], a[k], b[k]; e = .5; z = s.sheet(x, y, t); gx, gy = (s.sheet(x + e, y, t) - z) / e, (s.sheet(x, y + e, t) - z) / e; sg = 1 if side == 0 else -1
            R = rotm(hs(aa, bb, sd + 4) * 6.283 + .25 * np.sin(t * 1.4 + hs(aa, bb, sd + 5) * 6.3), -gx + .30 * (hs(aa, bb, sd + 6) - .5), gy + .30 * (hs(aa, bb, sd + 7) - .5) + (np.pi if side else 0)); z = z + sg * (1.62 + .34 * (hs(aa, bb, sd + 8) - .5)) + .06 * np.sin(t * 2 + hs(aa, bb, sd + 9) * 6.3)
            kind = (hs(aa, bb, sd + 3) * 20).astype(int); gi = np.array([s.grid('LIP%d' % q) for q in range(20)]); S.append(inst(R, np.c_[x, y, z], gi[kind], HEAD, hu(aa, bb, sd) >> U(8), alpha(x, y, z)))
        return np.concatenate(S)

    # ---------------------------------------------------------------- the cell wall
    def strand(s, P, g, mat, lay, idn, tw, s0):
        """P: curves x points x 3. Neighbouring bends share their direction, so a strand is smooth."""
        T = np.gradient(P, axis=1); n, m, _ = P.shape; o = np.zeros((n, m - 1), SEG); o['a'], o['b'], o['ta'], o['tb'] = P[:, :-1], P[:, 1:], T[:, :-1], T[:, 1:]
        L = np.c_[np.zeros(n), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)] + s0[:, None]; W = L * tw[:, None] + (idn[:, None] % 628) * .01; o['s0'] = L[:, :-1]; o['tw0'], o['tw1'] = W[:, :-1], W[:, 1:]; o['g'], o['mat'], o['lay'], o['id'] = g, mat, lay, idn[:, None]; return o.ravel()
    def wall(s, D, t):
        S = []
        for l, (z, th, ang, spread) in enumerate(LAYERS):
            d = D - z + th; al = s.layer_alpha(l, D)
            if al <= .003: continue
            if l + 1 < len(LAYERS) and s.layer_alpha(l + 1, D) > .999 and D > LAYERS[l + 1][0] * 2.6: continue     # wholly hidden by the next
            hw = d * TAN * 1.04 + 9; hl = hw * 1.03; step = float(np.clip(hw / 9, 9., 26.)); step = 2. ** np.round(np.log2(step / 9.) * 2) ** 1 * 9. if False else 13.; gz = 5.1; ns = max(2, int(th / gz)); thin = []
            for q in range(ns):
                a = np.radians(ang + spread * (2 * hs(q, l, 200) - 1)); ca, sa = np.cos(a), np.sin(a); B = 15.5; nb = int(hw / B) + 2; b = np.arange(-nb, nb); f = np.arange(5); b, f = np.meshgrid(b, f); b, f = b.ravel(), f.ravel(); sd = 250 + l * 40 + q * 3; cnt = 1 + (hs(b, 0, sd) * 3.7).astype(int); k = f < cnt; b, f, cnt = b[k], f[k], cnt[k]
                m = int(hl / step) + 2; u = np.arange(-m, m + 1) * step; uu = u[None, :]; bb = b[:, None]; ff = f[:, None]; c = cnt[:, None]
                y = (bb + .5 + .5 * (hs(bb, 1, sd) - .5)) * B + 7.5 * n1(uu / 118. + bb * 7.3, bb, sd + 1) + 9 * n1(uu / 260., 0, sd + 1000)
                loose = sm(-.25, .75, n1(uu / 74. + bb * 3.1 + ff * 1.7, bb * 8 + ff, sd + 2))                                  # strands leave their bundle and join it again
                y = y + (ff - (c - 1) / 2) * (3.55 + 2.6 * loose) + 1.6 * loose * n1(uu / 41. + ff * 5.1, bb * 8 + ff, sd + 4)
                h = z - (q + .55) * gz + 1.25 * n1(uu / 57. + bb * 2.7, bb * 8 + ff, sd + 5) + 1.0 * (ff % 2) * loose - .8 * (hs(bb, ff, sd + 6) - .5); y = y + .75 * n1(uu / 31. + ff * 2.3 + bb, bb * 8 + ff, sd + 28); h = h + .55 * n1(uu / 27. + ff * 4.1 + bb, bb * 8 + ff, sd + 29)
                P = np.stack([uu * ca - y * sa, uu * sa + y * ca, h], 2); idn = (hu(b, f, sd) >> U(12)).astype(np.int64); S.append(s.strand(P, s.grid('CELL'), CELLULOSE, l, idn, .012 + .030 * hs(b, f, sd + 7), hs(b, f, sd + 8) * 1.038))
                for e in range(1):                     # loose chains on the outside of a strand: no strand is a perfect crystal, its skin is disordered
                    ph = 6.283 * hs(bb, ff, sd + 30 + e) + 2.6 * n1(uu / 46. + bb + ff * 3.7, bb * 8 + ff, sd + 32 + e); lift = 1 + .22 * np.maximum(0, n1(uu / 19. + bb * 1.9 + ff, bb * 8 + ff, sd + 34 + e)); y2, h2 = y + 1.86 * lift * np.cos(ph), h + 1.42 * lift * np.sin(ph)
                    S.append(s.strand(np.stack([uu * ca - y2 * sa, uu * sa + y2 * ca, h2], 2), s.grid('CHAIN'), CELLULOSE, l, idn, .25 + .3 * hs(b, f, sd + 36 + e), hs(b, f, sd + 38 + e)))
                # hemicellulose: thin chains that lie along a strand, let go, cross at a slant and hold on to the next one
                G = 17.; ng = int(hw * 1.15 / G) + 2; i, j = np.meshgrid(np.arange(-ng, ng), np.arange(-ng, ng)); i, j = i.ravel(), j.ravel(); k = hs(i, j, sd + 9) < .62; i, j = i[k], j[k]; m = 11; v = np.arange(m)[None, :] * 2.4; x0, y0 = (i + hs(i, j, sd + 10)) * G, (j + hs(i, j, sd + 11)) * G; an = a + np.where(hs(i, j, sd + 12) < .5, 1, -1) * (.15 + .75 * hs(i, j, sd + 13)); wob = .8 * n1(v / 11. + i[:, None] * 1.3, i[:, None] * 613 + j[:, None], sd + 14); an = an[:, None] + wob
                dx, dy = np.cumsum(np.cos(an), 1) * 2.4, np.cumsum(np.sin(an), 1) * 2.4; hz = z - q * gz + .9 - 5.5 * np.abs(v / v.max() * 2 - 1) ** 6 + 1.5 * n1(v / 9. + j[:, None], i[:, None] * 613 + j[:, None], sd + 15); thin.append((q, np.stack([x0[:, None] + dx, y0[:, None] + dy, hz], 2), s.grid('XYLO'), TETHER, (hu(i, j, sd + 16) >> U(12)).astype(np.int64), .5 + .6 * hs(i, j, sd + 17), hs(i, j, sd + 18)))
                # pectin: a loose net of single chains in the spaces between
                G = 10.5; ng = int(hw * 1.15 / G) + 2; i, j = np.meshgrid(np.arange(-ng, ng), np.arange(-ng, ng)); i, j = i.ravel(), j.ravel(); k = hs(i, j, sd + 19) < .62; i, j = i[k], j[k]; m = 15; v = np.arange(m)[None, :] * 1.9; x0, y0 = (i + hs(i, j, sd + 20)) * G, (j + hs(i, j, sd + 21)) * G; an = hs(i, j, sd + 22)[:, None] * 6.283 + 1.7 * n1(v / 6. + i[:, None] * 1.3, i[:, None] * 613 + j[:, None], sd + 23)
                dx, dy = np.cumsum(np.cos(an), 1) * 1.9, np.cumsum(np.sin(an), 1) * 1.9; hz = z - (q + .5) * gz - 5.0 * np.abs(v / v.max() * 2 - 1) ** 6 + 2.2 * n1(v / 9. + j[:, None], i[:, None] * 613 + j[:, None], sd + 24); thin.append((q, np.stack([x0[:, None] + dx, y0[:, None] + dy, hz], 2), s.grid('CHAIN'), PECTIN, (hu(i, j, sd + 25) >> U(12)).astype(np.int64), .8 + .8 * hs(i, j, sd + 26), hs(i, j, sd + 27)))
            keep = s.uncrossed([(P, idn) for q, P, _, _, idn, _, _ in thin if q < 3])
            for (q, P, g, mat, idn, tw, s0), k in zip(thin, keep + [np.ones(len(t[1]), bool) for t in thin[len(keep):]]): S.append(s.strand(P[k], g, mat, l, idn[k], tw[k], s0[k]))
        return np.concatenate(S) if S else np.zeros(0, SEG)
    @staticmethod
    def uncrossed(sets):
        """Two thin chains that cross steeply would read as a cross. Of each such pair one is left out. Only fixed places decide, so nothing pops."""
        mid = np.concatenate([(P[:, 1:, :2] + P[:, :-1, :2]).reshape(-1, 2) / 2 for P, _ in sets]); d = np.concatenate([np.diff(P[:, :, :2], axis=1).reshape(-1, 2) for P, _ in sets]); d /= np.linalg.norm(d, axis=1)[:, None]; n0 = np.cumsum([0] + [len(P) for P, _ in sets])
        zz = np.concatenate([(P[:, 1:, 2] + P[:, :-1, 2]).ravel() / 2 for P, _ in sets])
        who = np.concatenate([np.repeat(np.arange(len(P)) + n0[i], P.shape[1] - 1) for i, (P, _) in enumerate(sets)]); num = np.concatenate([idn for _, idn in sets]); pr = cKDTree(mid).query_pairs(1.7, output_type='ndarray'); a, b = pr[:, 0], pr[:, 1]
        bad = (who[a] != who[b]) & (np.abs((d[a] * d[b]).sum(1)) < .55) & (np.abs(zz[a] - zz[b]) < 4.0); A, B = who[a[bad]], who[b[bad]]; swap = num[A] > num[B]; A, B = np.where(swap, B, A), np.where(swap, A, B); keep, out = np.zeros((2, n0[-1]), bool)
        for _ in range(6): open_ = ~(keep | out); k = open_[A] & open_[B]; first = open_.copy(); first[B[k]] = False; keep |= first; out[B[k & first[A]]] = True; out[A[k & first[B]]] = True     # the smallest number of a group stays, its partners go, then the rest is looked at again
        out = ~keep
        return [~out[n0[i]:n0[i + 1]] for i in range(len(sets))]
    @staticmethod
    def layer_alpha(l, D): return float(sm(.035, .42, np.array((D - LAYERS[l][0]) / D)))
import ctypes
F = ctypes.c_float
