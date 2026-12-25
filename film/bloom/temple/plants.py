"""Trees and shrubs grown by rule: sculpted Korean red pines with every needle, oaks, birches and wild trees of the hill in the first week of April, clipped hedges."""
import math, numpy as np
from core import *


def frames(D, r=None):
    """Two directions across each row of D."""
    h = np.where(np.abs(D[:, 2:3]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]])); A = norm(np.cross(D, h)); return A, np.cross(D, A)
def cards(A, P, D, L, W, m, C, r, fold=.0, tri=False):
    """Many small blades: from P along D, L long and W wide, each turned at random about its own axis."""
    n = len(P); a, b = frames(D); t = r.uniform(0, 6.283, n)[:, None]; S = a * np.cos(t) + b * np.sin(t); L, W = np.broadcast_to(L, n)[:, None], np.broadcast_to(W, n)[:, None]
    if tri: V = np.stack([P - S * W / 2, P + S * W / 2, P + D * L], 1).reshape(-1, 3); F = np.arange(3 * n).reshape(-1, 3); k = 3
    else: N = np.cross(D, S); V = np.stack([P, P + D * L * .5 - S * W / 2 + N * W * fold, P + D * L, P + D * L * .5 + S * W / 2 + N * W * fold], 1).reshape(-1, 3); F = np.arange(4 * n).reshape(-1, 4); k = 4
    A.add(V, F, m, np.repeat(np.broadcast_to(C, (n, 3)), k, 0))
def twigs(A, P0, P1, R0, R1, m, C, bend, r, k=3):
    """Many short branches at once, each of two pieces with a bend."""
    n = len(P0); D = norm(P1 - P0); a, b = frames(D); L = np.linalg.norm(P1 - P0, axis=1)[:, None]; mid = (P0 + P1) / 2 + (a * r.normal(0, 1, (n, 1)) + b * r.normal(0, 1, (n, 1))) * L * bend; g = np.arange(k) * 2 * math.pi / k; ring = lambda Q, R: Q[:, None] + (a[:, None] * np.cos(g)[None, :, None] + b[:, None] * np.sin(g)[None, :, None]) * np.broadcast_to(R, n)[:, None, None]
    V = np.stack([ring(P0, R0), ring(mid, (np.asarray(R0) + R1) / 2), ring(P1, R1)], 1).reshape(-1, 3); j = np.arange(k); q = (j + 1) % k; F = np.concatenate([np.stack([j + o, q + o, q + o + k, j + o + k], 1) for o in (0, k)]); F = (F[None] + np.arange(n)[:, None, None] * 3 * k).reshape(-1, 4); A.add(V, F, m, np.repeat(np.broadcast_to(C, (n, 3)), 3 * k, 0), None, True); return mid


# ------------------------------------------------ pines
def shoots(A, P, D, r, n=20, L=.092, w=.0058, tone=1.):
    """One shoot each: a short brown stem and a brush of long paired needles that lean forward, darker inside, fresher at the tip."""
    N = len(P); s = r.uniform(.10, .17, N)[:, None]; A_, B_ = frames(D); twigs(A, P - D * s * .9, P + D * s * .35, .0045, .003, 'bark', (.9, .75, .55), .03, r)
    u = r.random((N, n)); az = r.uniform(0, 6.283, (N, n)); op = np.radians(r.uniform(22, 62, (N, n))) * (1.12 - .45 * u); d = np.cos(op)[..., None] * D[:, None] + np.sin(op)[..., None] * (np.cos(az)[..., None] * A_[:, None] + np.sin(az)[..., None] * B_[:, None]); p = P[:, None] + D[:, None] * (s[:, None] * (u[..., None] * 1.15 - .8)); d = norm(d + np.array([0, 0, .10]))
    g = r.uniform(.75, 1.25, (N, 1)) * r.uniform(.85, 1.15, (N, n)) * tone; c = np.array([.062, .108, .026]) * (1 - u[..., None]) + np.array([.118, .176, .042]) * u[..., None]; dry = r.random((N, n)) < .025; c = np.where(dry[..., None], np.array([.20, .13, .05]), c) * g[..., None]
    cards(A, p.reshape(-1, 3), d.reshape(-1, 3), (L * r.uniform(.75, 1.15, (N, n))).ravel(), w, 'needle', c.reshape(-1, 3), r, tri=True)
def pine(A, seed, h, lean=.5, twin=False, low=False, dens=1.):
    """A garden pine as Korean gardeners shape it: a leaning trunk that turns orange above, bare arms, flat cushions of needles."""
    r = np.random.default_rng(seed); az0 = r.uniform(0, 6.28); stems = 2 if twin else 1
    for q in range(stems):
        n = 26; u = np.linspace(0, 1, n); H = h * (1 if q == 0 else .84); aa = az0 + q * 2.6; side = np.array([math.cos(aa), math.sin(aa), 0]); ort = np.array([-side[1], side[0], 0]); k = r.uniform(0, 6.28, 3)
        P = side * (lean * (u ** 1.3) + (q * .35) * np.sqrt(u) + h * .058 * np.sin(u * 5.6 + k[0]) - h * .058 * math.sin(k[0]))[:, None] + ort * (h * .046 * np.sin(u * 7.0 + k[1]) - h * .046 * math.sin(k[1]))[:, None] + np.array([0, 0, 1.]) * (u * H)[:, None]
        R0 = h * (.0165 if not low else .032); R = R0 * (1 - u) ** .75 * .9 + R0 * .16; R[0] *= 1.35; R[1] *= 1.12; c = (1 - np.clip((u - .22) / .3, 0, 1))[:, None] * np.array([.60, .50, .46]) + np.clip((u - .22) / .3, 0, 1)[:, None] * np.array([1.30, .80, .54]); A.tube(P, R * (1 + .07 * r.normal(0, 1, n)), 'bark', 12, c)
        m = (13 if not low else 11) if not twin else 9; start = .40 if not low else .22
        for i in range(m):
            f = start + (1 - start) * ((i + .6) / m) ** .85; p = np.array([np.interp(f, u, P[:, j]) for j in range(3)]); az = i * 2.4 + r.normal(0, .3) + k[2]; reach = h * (.30 if not low else .55) * (1.08 - .72 * ((f - start) / (1 - start)) ** 1.4) * r.uniform(.8, 1.2); d = np.array([math.cos(az), math.sin(az), 0]); o = np.array([-d[1], d[0], 0]); t = np.linspace(0, 1, 9)[:, None]; rise = r.uniform(-.10, .16) * reach
            Q = p + d * reach * t + o * reach * .10 * np.sin(t * 5 + i) + np.array([0, 0, 1.]) * (rise * t + reach * .10 * np.sin(t * 4.2 + i)); rb = R0 * .34 * (1 - f * .45); A.tube(Q, rb * (1 - t[:, 0] * .72), 'bark', 7, np.array([1.15, .72, .48]))
            for v, sz in ((1., 1.), (.72, .8), (.5, .55)) if reach > h * .14 else ((1., 1.),): # cushions on the arm
                e = np.array([np.interp(v, t[:, 0], Q[:, j]) for j in range(3)]) + (o * r.normal(0, .22) + np.array([0, 0, .06])) * reach * (v < 1); pr = min(max(reach * .42, h * .055), 1.05) * sz * r.uniform(.85, 1.15); ns = max(int(330 * pr * pr * dens / .5 * .8), 24); a = r.uniform(0, 6.283, ns); q_ = np.sqrt(r.random(ns)); X = np.stack([np.cos(a) * q_ * pr * 1.12, np.sin(a) * q_ * pr, (1 - q_ ** 2) * pr * .42 + r.normal(0, .05, ns)], 1); X[:, 2] += .05 * np.sin(X[:, 0] * 7 + i) + .05 * np.cos(X[:, 1] * 8)
                D = norm(np.stack([np.cos(a) * q_ * .9, np.sin(a) * q_ * .9, 1.05 - .75 * q_ ** 2], 1) + r.normal(0, .22, (ns, 3))); S = e + X; shoots(A, S, D, r, tone=.88 + .2 * r.random()); nb = max(int(pr * 13), 5); b = r.uniform(0, 6.28, nb); w = np.stack([np.cos(b) * pr * .95, np.sin(b) * pr * .85, pr * .04 * r.normal(1, .5, nb)], 1) * r.uniform(.5, 1, (nb, 1)); base = e - d * pr * .15 * v - [0, 0, .05]; mid = twigs(A, np.tile(base, (nb, 1)), e + w, rb * .30, .006, 'bark', (.95, .68, .48), .10, r, 4); j = r.integers(0, nb, ns); g = r.random((ns, 1)); from_ = mid[j] * (1 - g) + (e + w)[j] * g; near = np.linalg.norm(from_ - S, axis=1) < pr * .8; twigs(A, from_[near], (S - D * .06)[near], .0055, .004, 'bark', (.8, .62, .45), .08, r)


# ------------------------------------------------ trees of the hill
KIND = { # height, spread, share of leaf, leaf colours, bark colour
    'oak': (12., .42, .55, ((.215, .185, .062), (.170, .178, .055)), (.62, .56, .50)), 'oakdry': (11.5, .40, .30, ((.285, .175, .085), (.235, .155, .075)), (.60, .54, .48)), 'fresh': (10.5, .36, .95, ((.170, .220, .056), (.205, .245, .070)), (.55, .50, .46)), 'bare': (12.5, .34, .07, ((.17, .13, .06), (.13, .12, .05)), (.72, .68, .64)), 'birch': (12., .27, .42, ((.220, .230, .075), (.180, .195, .068)), (.95, .92, .88)), 'cherry': (8.5, .46, 1.1, ((.52, .44, .43), (.60, .53, .52)), (.42, .34, .32))}
def tree(A, seed, kind, fine=1.):
    """A broadleaf tree in four orders of branches. In the first week of April one sees the wood through a veil of new leaves."""
    r = np.random.default_rng(seed); h, sp, lf, lc, bc = KIND[kind]; h *= r.uniform(.88, 1.12); n = 16; u = np.linspace(0, 1, n); k = r.uniform(0, 6.28, 4)
    P = np.stack([h * .035 * (np.sin(u * 4 + k[0]) - math.sin(k[0])) + r.normal(0, .03) * h * u, h * .035 * (np.sin(u * 5 + k[1]) - math.sin(k[1])), u * h * .94], 1); R = h * .0125 * ((1 - u) ** .8 * .92 + .08); R[0] *= 1.4; A.tube(P, R, 'wood', 8 if fine >= 1 else 4, bc)
    n1 = int(15 * fine ** .4); f = np.sort(r.uniform(.24, .97, n1)); p = np.stack([np.interp(f, u, P[:, j]) for j in range(3)], 1); az = np.arange(n1) * 2.4 + k[2] + r.normal(0, .3, n1); el = np.radians(24 + 46 * f ** 2 + r.normal(0, 7, n1)); L = h * sp * (1.18 - .85 * f ** 2.2) * r.uniform(.75, 1.2, n1); D = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], 1); r1 = np.interp(f, u, R) * .52; Q = []; B = []
    for i in range(n1): t = np.linspace(0, 1, 7)[:, None]; X = p[i] + D[i] * L[i] * t + np.array([0, 0, .16]) * L[i] * t ** 2 + np.cumsum(r.normal(0, .017 * L[i], (7, 3)), 0) * (t > 0); A.tube(X, r1[i] * (1 - .78 * t[:, 0]), 'wood', 5 if fine >= 1 else 3, bc); Q.append(X); B.append(np.full(7, r1[i]) * (1 - .78 * t[:, 0]))
    def sub(Q, B, m, lo, hi, ln, wide, m_): # children along all parents
        o0, o1, rr, dd = [], [], [], []
        for X, b in zip(Q, B):
            t = r.uniform(lo, hi, m); i = t * (len(X) - 1); j = np.minimum(i.astype(int), len(X) - 2); g = (i - j)[:, None]; a = X[j] * (1 - g) + X[j + 1] * g; ax = norm(X[j + 1] - X[j]); d = norm(ax * .62 + r.normal(0, wide, (m, 3)) + np.array([0, 0, .22])); ll = np.linalg.norm(X[-1] - X[0]) * ln * r.uniform(.55, 1.25, m) * (1.15 - .5 * t); o0.append(a); o1.append(a + d * ll[:, None]); rr.append(np.interp(t, np.linspace(0, 1, len(b)), b) * .55); dd.append(d)
        return np.concatenate(o0), np.concatenate(o1), np.concatenate(rr), np.concatenate(dd)
    a, b, rr, d = sub(Q, B, int(13 * fine ** .5), .22, 1., .46, .55, 1); mid = twigs(A, a, b, np.maximum(rr, .007), np.maximum(rr * .35, .004), 'wood', bc, .06, r)
    X2 = [np.stack([x, y, z]) for x, y, z in zip(a, mid, b)]; a, b, rr, d = sub(X2, [np.array([q, q * .7, q * .4]) for q in np.maximum(rr, .007)], max(int(8 * fine ** .5), 2), .2, 1., .50, .60, 2); mid = twigs(A, a, b, np.maximum(rr * .8, .0045), .003, 'wood', np.array(bc) * .92, .07, r)
    if fine >= .5: X3 = [np.stack([x, y, z]) for x, y, z in zip(a, mid, b)]; a, b, rr, d = sub(X3, [np.array([.004, .0035, .003])] * len(X3), 3, .25, 1., .55, .65, 3); twigs(A, a, b, .0035, .0022, 'wood', np.array(bc) * .85, .06, r)
    m = int(len(a) * 7.0 * lf * (1 if fine >= .5 else 2.2)); j = r.integers(0, len(a), m); t = r.uniform(.3, 1.05, (m, 1)); c = a[j] * (1 - t) + b[j] * t; dl = norm(d[j] * .5 + r.normal(0, .7, (m, 3)) + [0, 0, .1]); size = {'cherry': .075}.get(kind, .085) * (1 if fine >= .5 else 1.9) * r.uniform(.6, 1.3, m); mixc = r.random((m, 1)); C = (np.array(lc[0]) * mixc + np.array(lc[1]) * (1 - mixc)) * r.uniform(.75, 1.25, (m, 1)); cards(A, c, dl, size, size * .62, 'leaf', C, r, .25)
def wildpine(A, seed, fine=1.):
    """A pitch pine of the hill: dark, ragged, tufts at the ends of rising arms."""
    r = np.random.default_rng(seed); h = r.uniform(10, 13.5); u = np.linspace(0, 1, 14); k = r.uniform(0, 6.28, 2); P = np.stack([h * .03 * np.sin(u * 5 + k[0]), h * .03 * np.sin(u * 4 + k[1]), u * h], 1); A.tube(P, h * .012 * (1.05 - u), 'wood', 7, (.60, .42, .32)); S, D = [], []
    for i in range(26):
        f = .34 + .66 * (i / 26) ** .9; p = np.array([np.interp(f, u, P[:, j]) for j in range(3)]); az = i * 2.4 + r.normal(0, .3); L = h * .27 * (1.15 - .95 * f ** 2) * r.uniform(.6, 1.25); d = np.array([math.cos(az), math.sin(az), r.uniform(-.05, .35)]); t = np.linspace(0, 1, 6)[:, None]; Q = p + d * L * t + [0, 0, .2 * L] * t ** 2; A.tube(Q, h * .0042 * (1.1 - t[:, 0]), 'wood', 4, (.62, .44, .33)); m = int(58 * fine) + 6; e = r.uniform(.35, 1.05, m)[:, None]; c = p + d * L * e + [0, 0, .2 * L] * e ** 2 + r.normal(0, .13 * L + .12, (m, 3)) * [1, 1, .55]; S.append(c); D.append(norm(d * .5 + r.normal(0, .4, (m, 3)) + [0, 0, .7]))
    S, D = np.concatenate(S), np.concatenate(D); n = 18; N = len(S); a, b = frames(D); az = r.uniform(0, 6.283, (N, n)); op = np.radians(r.uniform(20, 75, (N, n))); d = np.cos(op)[..., None] * D[:, None] + np.sin(op)[..., None] * (np.cos(az)[..., None] * a[:, None] + np.sin(az)[..., None] * b[:, None]); C = np.array([.046, .070, .026]) * r.uniform(.7, 1.4, (N, 1, 1)) * r.uniform(.8, 1.2, (N, n, 1)); cards(A, (S[:, None] - d * .03).reshape(-1, 3), d.reshape(-1, 3), .24 if fine >= .5 else .36, .040 if fine >= .5 else .085, 'needle', C.reshape(-1, 3), r, tri=True)


# ------------------------------------------------ clipped shrubs
def shrub(A, seed, tone=(.060, .092, .026), size=.040, n=11000, brown=.06, open_=0.):
    """A clipped evergreen, unit radius: thousands of small leaves on a rounded, slightly lumpy form."""
    r = np.random.default_rng(seed); d = norm(r.normal(0, 1, (n, 3))); d[:, 2] = np.abs(d[:, 2]); k = 1 + .07 * np.sin(d[:, 0] * 6 + seed) * np.cos(d[:, 1] * 5 + seed) + .03 * np.sin(d[:, 2] * 13); q = 1 - np.abs(r.normal(0, .07 + open_, n)); p = d * (k * q)[:, None] * [1, 1, .86]; o = norm(d + r.normal(0, .55, (n, 3)) + [0, 0, .25]); c = np.array(tone) * r.uniform(.65, 1.5, (n, 1)) * (.55 + .6 * np.clip(q, 0, 1) ** 4)[:, None]; dry = r.random(n) < brown; c[dry] = np.array([.16, .10, .05]) * r.uniform(.7, 1.2, (dry.sum(), 1)); cards(A, p, o, size * r.uniform(.8, 1.4, n), size * .55, 'leaf', c, r, .2)
    g, z = np.meshgrid(np.linspace(0, 6.2832, 15)[:-1], np.linspace(0, 1.45, 6), indexing='ij'); V = np.stack([np.cos(g) * np.cos(z), np.sin(g) * np.cos(z), np.sin(z) * .86], -1) * .84; i = np.arange(14)[:, None] * 6; j = np.arange(5)[None]; i2 = (np.arange(14)[:, None] + 1) % 14 * 6; A.add(V.reshape(-1, 3), np.stack([i + j, i2 + j, i2 + j + 1, i + j + 1], -1).reshape(-1, 4), 'leaf', np.array(tone) * .30)
    m = 60; e = norm(r.normal(0, 1, (m, 3))) * [1, 1, .8]; e[:, 2] = np.abs(e[:, 2]); twigs(A, np.tile([0, 0, .02], (m, 1)), e * .86, .012, .005, 'wood', (.5, .42, .36), .08, r)


def tuft(A, seed, tone=((.150, .165, .055), (.250, .215, .120)), n=64, h=.13, rad=.20):
    """A hand of early spring grass: green blades among last year's straw."""
    r = np.random.default_rng(seed); a = r.uniform(0, 6.283, n); q = rad * np.sqrt(r.random(n)); P = np.stack([np.cos(a) * q, np.sin(a) * q, 0 * q], 1); D = norm(np.stack([np.cos(a) * q * 1.6, np.sin(a) * q * 1.6, .30 + 0 * q], 1) + r.normal(0, .12, (n, 3))); k = r.random((n, 1)) < .5; C = np.where(k, np.array(tone[0]), np.array(tone[1])) * r.uniform(.7, 1.3, (n, 1)); cards(A, P, D, h * r.uniform(.5, 1.3, n), .012, 'leaf', C, r, tri=True)
def litter(A, seed, n=170, rad=.75):
    """Last year's leaves on the ground, some curled up, with a few fallen twigs."""
    r = np.random.default_rng(seed); a = r.uniform(0, 6.283, n); q = rad * np.sqrt(r.random(n)); P = np.stack([np.cos(a) * q, np.sin(a) * q, r.uniform(.005, .05, n)], 1); D = norm(np.stack([np.cos(a * 7), np.sin(a * 7), r.normal(.05, .30, n)], 1)); C = np.array([.215, .140, .080]) * r.uniform(.45, 1.6, (n, 1)) * np.array([[1., 1., 1.]]); cards(A, P, D, r.uniform(.07, .14, n), r.uniform(.035, .065, n), 'leaf', C, r, .35)
    m = 7; a = r.uniform(0, 6.283, m); p = np.stack([r.uniform(-rad, rad, m), r.uniform(-rad, rad, m), np.full(m, .03)], 1); twigs(A, p, p + np.stack([np.cos(a), np.sin(a), 0 * a + .05], 1) * r.uniform(.3, .8, (m, 1)), .009, .004, 'wood', (.7, .62, .55), .08, r)


def materials(M=None):
    def leaf(name, trans, rough=.5, wax=.3):
        m = mat(name); t = T2(m); t.n.remove(t.bsdf()); oi = t.new('ShaderNodeObjectInfo').outputs['Random']; hue = t.mixc(oi, (.80, .88, .78), (1.22, 1.10, 1.02)); c = t.mul(t.col(), hue); d = t.new('ShaderNodeBsdfDiffuse', i0=c); q = t.new('ShaderNodeBsdfTranslucent', i0=t.mul(c, (1.15, 1.2, .7))); a = t.new('ShaderNodeMixShader', i0=trans); t.l.new(d.outputs[0], a.inputs[1]); t.l.new(q.outputs[0], a.inputs[2]); g = t.new('ShaderNodeBsdfGlossy', i0=(1, 1, 1, 1), Roughness=rough); f = t.new('ShaderNodeFresnel', i0=1.36); b = t.new('ShaderNodeMixShader', i0=t.math('MULTIPLY', f.outputs[0], wax)); t.l.new(a.outputs[0], b.inputs[1]); t.l.new(g.outputs[0], b.inputs[2]); t.l.new(b.outputs[0], t.out()); return m
    def bark(name, fn, k, base, gain=1.):
        m = mat(name); t = T2(m); b = t.bsdf(); uv = t.scale(t.uv(), (k, k, 1)); x = t.tex(fn, uv); g = t.new('ShaderNodeRGBToBW'); t.l.new(x, g.inputs[0]); v = t.span(g.outputs[0], .02, .32, .30, 1.7); c = t.mul(t.mul(base, t.grey(v)), t.col()); t.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .2; t.l.new(t.bump(g.outputs[0], .05, .8), b.inputs['Normal']); return m
    return dict(needle=leaf("p_needle", .30, .6, .14), leaf=leaf("p_leaf", .38, .65, .10), bark=bark('p_bark', 'pine_bark_diff_2k.jpg', .9, (.215, .165, .135)), wood=bark('p_wood', 'jolcham_oak_bark_01_diff_2k.jpg', .7, (.225, .198, .172)))
