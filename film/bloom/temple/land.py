"""The ground around the temple and the way west: real elevation (Copernicus), real outlines (Overture, OpenStreetMap), real woods. Building space, z = 0 on the forecourt."""
import bpy, gzip, json, math, os, numpy as np
from scipy.ndimage import map_coordinates
from core import *
G20 = np.load(DATA + '/ground_20m.npy') / 10.; G120 = np.load(DATA + '/ground_120m.npy') / 10.
from PIL import Image as _I
COVER = np.asarray(_I.open(DATA + '/cover_4m.png'))
CITY = json.load(gzip.open(DATA + '/city.json.gz'))
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
SITE = (-34., 80., -76., 53.)                                        # flat around the house, the road and the cherry


def cover(x, y):
    i, j = np.floor((np.asarray(x) + 1600) / 4).astype(int), np.floor((np.asarray(y) + 2400) / 4).astype(int); ok = (i >= 0) & (i < COVER.shape[0]) & (j >= 0) & (j < COVER.shape[1]); return np.where(ok, COVER[np.clip(i, 0, COVER.shape[0] - 1), np.clip(j, 0, COVER.shape[1] - 1)], 255)
def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); s = lambda G, d, x0, y0: map_coordinates(G, [(x - x0) / d, (y - y0) / d], order=1, mode='nearest')
    f = s(G20, 20, -1590, -2390); w = s(G120, 120, -12000, -21000); e = np.minimum(np.minimum(x + 1600, 4400 - x), 2400 - np.abs(y)); h = w + (f - w) * sm(e, 0, 350)
    d = np.hypot(np.maximum(np.maximum(SITE[0] - x, x - SITE[1]), 0), np.maximum(np.maximum(SITE[2] - y, y - SITE[3]), 0)); return h * sm(d, 0, 34)


def ground(col):
    """One mesh from the kerb to the horizon, finer near the house. The colour of each kind of ground comes from the map, the grain from photographs."""
    f = lambda n, a, b, k, c: np.sinh(np.linspace(math.asinh((a - c) / k), math.asinh((b - c) / k), n)) * k + c
    x, y = f(760, -11900, 29900, 330, 60), f(620, -20900, 20900, 330, 60); X, Y = np.meshgrid(x, y, indexing='ij'); Z = height(X, Y) - .40; Z -= ((X / 6371000) * X + (Y / 6371000) * Y) / 2 / 1.17; n, m = X.shape; i = np.arange(n - 1)[:, None] * m; j = np.arange(m - 1)[None]
    pal = np.array([(.150, .135, .095), (.200, .158, .108), (.150, .160, .070), (.060, .085, .100), (.085, .085, .087), (.21, .18, .15), (.34, .28, .19), (.150, .142, .100)]); from scipy.ndimage import gaussian_filter
    px = np.stack([gaussian_filter(pal[np.minimum(COVER, 7)][..., k], .7) for k in range(3)] + [np.ones(COVER.shape)], -1).astype(np.float32); im = bpy.data.images.new('cover', COVER.shape[1], COVER.shape[0], float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(px.ravel()); im.pack()
    g = mat('l_ground'); t = T2(g); p = t.obj(); q = t.xyz(p); uv = t.new('ShaderNodeCombineXYZ', i0=t.math('MULTIPLY', t.math('ADD', q[1], 2400.), 1 / 4800.), i1=t.math('MULTIPLY', t.math('ADD', q[0], 1600.), 1 / 6000.)).outputs[0]; ti = t.n.new('ShaderNodeTexImage'); ti.image = im; ti.extension = 'CLIP'; ti.interpolation = 'Cubic'; t.l.new(uv, ti.inputs[0])
    c = t.mixc(ti.outputs[1], t.col(), ti.outputs[0]); a = t.tex('forest_leaves_03_diff_2k.jpg', t.scale(p, (1 / 2.3, 1 / 2.3, 0))); b_ = t.tex('forest_leaves_03_diff_2k.jpg', t.scale(p, (1 / 17., -1 / 17., 0))); lum = t.new('ShaderNodeRGBToBW'); t.l.new(t.mixc(.5, a, b_), lum.inputs[0]); c = t.mul(c, t.grey(t.span(lum.outputs[0], .02, .30, .45, 1.75))); c = t.mul(c, t.grey(t.span(t.noise(p, .035, 5., .6), .3, .7, .70, 1.30))); t.l.new(c, t.bsdf().inputs['Base Color']); t.bsdf().inputs['Roughness'].default_value = .95; t.bsdf().inputs['Specular IOR Level'].default_value = .08
    hill = np.clip((np.hypot(np.gradient(Z, axis=0) / np.gradient(X, axis=0), np.gradient(Z, axis=1) / np.gradient(Y, axis=1)) - .05) / .10, 0, 1)[..., None]; C = np.array([.20, .19, .17]) * (1 - hill) + np.array([.110, .096, .056]) * hill
    A = Mesh(['g']); A.add(np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i + j, i + m + j, i + m + j + 1, i + j + 1], -1).reshape(-1, 4), 'g', C.reshape(-1, 3), None, True); A.build('land', dict(g=g), col)


# ------------------------------------------------ buildings
def stamp(A, T, F, M, C, O, U, S, Z):
    """The same little part on many walls. T (k,3): along the wall 0..1, out of the wall in metres, up 0..1. O corners, U wall directions with length, Z heights."""
    n, k = len(O), len(T)
    if not n: return
    N = np.stack([U[:, 1], -U[:, 0], 0 * U[:, 0]], 1) / np.maximum(np.linalg.norm(U[:, :2], axis=1), 1e-6)[:, None]; V = O[:, None] + U[:, None] * T[None, :, :1] + N[:, None] * T[None, :, 1:2] * S + np.array([0, 0, 1.]) * (Z[:, None] * T[None, :, 2])[..., None]
    F = (np.asarray(F)[None] + np.arange(n)[:, None, None] * k).reshape(-1, 4); A.add(V.reshape(-1, 3), F, np.tile(np.asarray(M, np.int32), n), np.repeat(C[:, None], k, 1).reshape(-1, 3) if C.ndim == 2 else C.reshape(-1, 3))
Q = lambda a, b, c, d, o: [(a, o, c), (b, o, c), (b, o, d), (a, o, d)]
def window(names, det, hole=(.14, .86, .30, .86)):
    """Parts of one bay of wall. det 2: wall with a real opening, frame, sash bars and a balcony rail. det 1: frame and glass on the wall."""
    w, g, f, rl = (names.index(n) for n in ('wall', 'pane', 'frame', 'rail')); T, F, M = [], [], []
    def q(p, m): F.append([len(T) + i for i in range(4)]); T.extend(p); M.append(m)
    a, b, c, d = hole
    if det == 2:
        r = -.22; q(Q(0, 1, 0, c, 0), w); q(Q(0, 1, d, 1, 0), w); q(Q(0, a, c, d, 0), w); q(Q(b, 1, c, d, 0), w); q([(a, 0, c), (b, 0, c), (b, r, c), (a, r, c)], f); q([(a, r, d), (b, r, d), (b, 0, d), (a, 0, d)], w); q([(a, r, c), (a, r, d), (a, 0, d), (a, 0, c)], w); q([(b, 0, c), (b, 0, d), (b, r, d), (b, r, c)], w); q(Q(a, b, c, d, r), g); e = .022
        for x in (a, (a + b) / 2 - e / 2, b - e): q(Q(x, x + e, c, d, r + .04), f)
        q(Q(a, b, c, c + .025, r + .045), f); q(Q(a, b, d - .025, d, r + .045), f); q(Q(a, b, c + .33 * (d - c), c + .33 * (d - c) + .014, .03), rl); q(Q(a, b, c + .03, c + .044, .03), rl)
        for x in np.linspace(a + .02, b - .02, 9): q(Q(x, x + .006, c + .03, c + .33 * (d - c), .025), rl)
        q(Q(0, 1, -.012, .012, .03), f)
    else: q(Q(a, b, c, d, .03), f); q(Q(a + .02, (a + b) / 2 - .008, c + .02, d - .02, .06), g); q(Q((a + b) / 2 + .008, b - .02, c + .02, d - .02, .06), g)
    return np.array(T, float), np.array(F), np.array(M)
def city(col, r):
    """Every mapped building within reach of the lens. Near ones have openings, sashes, rails, stair heads and roofs; far ones keep their outline, their height and rows of windows."""
    names = ['wall', 'pane', 'frame', 'rail', 'roof', 'tile', 'brick', 'metal', 'far']; near, mid = Mesh(names), Mesh(names); W2, W1 = [window(names, 2, q) for q in ((.14, .86, .30, .86), (.06, .94, .10, .90), (.30, .70, .40, .84), (0., 1., .36, .93))], window(names, 1); n = [0, 0, 0]
    tones = [np.array(q) for q in ((.40, .38, .345), (.45, .44, .42), (.34, .325, .31), (.38, .325, .265), (.29, .29, .30), (.47, .45, .405), (.25, .195, .16), (.31, .34, .36))]
    for h, kind, P in CITY['buildings']:
        P = np.array(P); m = P.mean(0); ext = np.ptp(P, axis=0).max(); h = min(h, 19.) if kind == 3 and h > 40 and ext > 80 else h; d = np.linalg.norm(m - [40, 0])
        if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)) < 0: P = P[::-1]
        if -66 < m[0] < 80 and -115 < m[1] < -36 or 62 < m[0] < 104 and -40 < m[1] < -8: continue                # under the lens, the lawn and the road as it is laid here
        if d > 1300 and m[0] < 200 and m[1] > -300: continue
        z = float(height(m[:1], m[1:])[0]) + (2.6 if 48 < m[0] < 80 and 5 < m[1] < 35 else 0); c = tones[r.integers(len(tones))] * r.uniform(.82, 1.1); det = 2 if d < 300 else 1 if d < 950 else 0; A = near if det == 2 else mid; n[2 - det] += 1
        if kind == 1: c = np.array([(.36, .35, .34), (.40, .385, .37), (.44, .405, .36), (.37, .375, .385), (.42, .37, .33)][r.integers(5) if d > 330 else 0]) * r.uniform(.90, 1.05)
        tint_ = np.array([(1., 1., 1.), (1.04, .97, .88), (.88, .93, 1.02), (1.02, .90, .84), (.80, .80, .82)][r.integers(5)]); c = c * (tint_ if d > 330 else 1); fh = 2.95 if kind == 1 else 3.1 if kind == 2 else 3.7; nf = max(1, int(round(h / fh))); H = nf * fh; E = np.roll(P, -1, 0) - P; L = np.linalg.norm(E, axis=1); O2, U2, C2, K = [], [], [], []
        for p, e, l in zip(P, E, L):
            if l < 1.2 or det == 0: nb = max(1, round(l / 3.2)) if l > 4 else 0; A.add([(*p, z - 6), (*(p + e), z - 6), (*(p + e), z + H), (*p, z + H)], [(0, 1, 2, 3)], 'far', c, [(0, -6 / fh), (nb, -6 / fh), (nb, nf), (0, nf)] if nb else [(0, 0)] * 4); continue
            bay = 3.5 if kind == 1 else r.uniform(2.6, 3.6); nb = max(1, int(round(l / bay))); u = e / nb; blank = r.random(nb) < (.18 if kind == 2 else .08); base = np.array([.165, .112, .088]) if kind == 1 else c; gable = kind == 1 and l < 13.5; sort = np.where(np.arange(nb) % 3 == 1, 1, np.where((np.arange(nb) % 3 == 2) & (nb > 3), 2, 0)) if kind == 1 else np.full(nb, r.integers(3) if r.random() < .6 else 0)
            plain = kind == 1 and det == 2 and d > 60
            if plain: # as such blocks have it: long sides with living rooms behind one band of balcony glass, short sides mostly plain wall
                if l > 13.5: sort = np.where((np.arange(nb) % 4 == 3) & (nb > 4), 2, 3); blank = blank & (sort == 2)
                else: blank = np.arange(nb) != (nb > 3) if nb > 1 else blank; sort = np.full(nb, 2)
            A.add([(*p, z - 6), (*(p + e), z - 6), (*(p + e), z), (*p, z)], [(0, 1, 2, 3)], 'brick' if kind == 1 else 'wall', base)
            for k in range(nf):
                cb = base if kind == 1 and k < 3 else c
                for b_ in range(nb):
                    cc = cb * r.uniform(.97, 1.03) * (np.array([.86, .82, .76]) if plain and k > 2 and sort[b_] == 2 else 1. if plain else (np.array([.66, .60, .60]) if gable and k > 2 and b_ in (0, nb - 1) else 1.) * (np.array([.72, .67, .70]) if kind == 1 and k > 2 and sort[b_] == 2 else 1.)); o = np.array([*(p + u * b_), z + k * fh])
                    if blank[b_]: A.add([o, o + [*u, 0], o + [*u, fh], o + [0, 0, fh]], [(0, 1, 2, 3)], 'wall', cc); continue
                    O2.append(o); U2.append([*u, 0]); C2.append(cc); K.append(sort[b_] if det == 2 else 0)
                if det == 1: A.add([(*p, z + k * fh), (*(p + e), z + k * fh), (*(p + e), z + (k + 1) * fh), (*p, z + (k + 1) * fh)], [(0, 1, 2, 3)], 'wall', cb)
        if O2:
            O2, U2, C2, K = map(np.array, (O2, U2, C2, K))
            for s in range(4): q = K == s; T, F, M = W2[s] if det == 2 else W1; stamp(A, T, F, M, C2[q], O2[q], U2[q], 1., np.full(q.sum(), fh))
        k = len(P); zt = z + H
        def flat(z1, mm, cc, Pp=P): A.add(np.c_[Pp, np.full(k, z1)], tri(Pp), mm, cc)
        if kind == 2 and k <= 7 and r.random() < .5: # hipped roof with an overhang
            Pp = m + (P - m) * (1 + 1.1 / np.maximum(np.linalg.norm(P - m, axis=1), 2))[:, None]; a = np.arange(k); q = m + (P - m) * .18; V = np.concatenate([np.c_[Pp, np.full(k, zt - .1)], np.c_[q, np.full(k, zt + min(2.6, .22 * L.sum() / 3.2))]]); A.add(V, np.stack([a, (a + 1) % k, (a + 1) % k + k, a + k], 1), 'tile', np.array([(.26, .13, .09), (.13, .13, .14), (.18, .17, .16)][r.integers(3)])); A.add(np.c_[q, np.full(k, V[-1, 2])], tri(q), 'tile', np.array([.14, .13, .13])); flat(zt - .12, 'wall', c * .8, Pp)
            continue
        flat(zt - .02, 'roof', np.array([1, 1, 1]) * r.uniform(.8, 1.15) * (np.array([.55, .85, .62]) if kind == 3 and r.random() < .3 else 1)); ph = 1.1
        if det:
            q = m + (P - m) * (1 - .3 / np.maximum(np.linalg.norm(P - m, axis=1), 1))[:, None]; a = np.arange(k); b2 = (a + 1) % k; V = np.concatenate([np.c_[P, np.full(k, zt)], np.c_[P, np.full(k, zt + ph)], np.c_[q, np.full(k, zt + ph)], np.c_[q, np.full(k, zt)]]); A.add(V, np.concatenate([np.stack([a + s * k, b2 + s * k, b2 + s * k + k, a + s * k + k], 1) for s in range(3)]), 'wall', c * 1.05); e = E[L.argmax()] / L.max(); o = np.array([-e[1], e[0]])
            for s in range(3 if kind == 1 else 1 + int(H > 9)): # stair heads, lift rooms, machines
                pc = m
                for _ in range(40): # a free place on the roof
                    pc = P.min(0) + r.random(2) * np.ptp(P, axis=0)
                    if all(within(pc + e * i * 3.4 + o * j * 3., P) for i in (-1, 1) for j in (-1, 1)): break
                if not all(within(pc + e * i * 3.4 + o * j * 3., P) for i in (-1, 1) for j in (-1, 1)): continue            # nothing hangs over the edge
                w_, d_, hh = (2.9, 2.4, r.uniform(3., 4.6)) if kind == 1 else (r.uniform(1.2, 2.4), r.uniform(1., 2.), r.uniform(1.6, 3.)); V = np.array([(*(pc + e * i + o * j), zz) for zz in (zt, zt + hh) for i, j in ((-w_, -d_), (w_, -d_), (w_, d_), (-w_, d_))]); A.add(V, BOXF, 'wall', c * r.uniform(.72, .88))
                if kind == 1: V = np.array([(*(pc + e * i * 1.12 + o * j * 1.15), zt + hh + zz) for i, j, zz in ((-w_, -d_, 0), (w_, -d_, 0), (w_, d_, 0), (-w_, d_, 0), (-w_ * .55, 0, 1.7), (w_ * .55, 0, 1.7))]); A.add(V, [(0, 1, 5, 4), (2, 3, 4, 5)], 'tile', (.12, .12, .13)); A.add(V, [(1, 2, 5), (3, 0, 4)], 'tile', (.12, .12, .13))
            for s in range(int(r.integers(2, 7))): pc = m + e * r.uniform(-.38, .38) * L.max() + o * r.uniform(-.25, .25) * min(L.max(), 14); s_ = r.uniform(.3, .7); within(pc, P) and A.box((*(pc - s_), zt), (*(pc + s_), zt + r.uniform(.6, 1.3)), 'metal')
    M = dict(wall=solid('c_wall', (1, 1, 1), .85, .15, vary=.07, scale=.3, streak=.16), frame=solid('c_frame', (.62, .62, .61), .5, .3), rail=solid('c_rail', (.30, .31, .32), .4, .4, .5), roof=solid('c_roof', (.25, .25, .25), .9, .1, vary=.2, scale=.2), tile=solid('c_tile', (1.2, 1.2, 1.2), .7, .2, vary=.15, scale=2.), brick=solid('c_brick', (1, 1, 1), .85, .15, vary=.12, scale=3.), metal=solid('c_metal', (.5, .5, .5), .5, .4, .4))
    g = mat('c_pane'); t = T2(g); t.n.remove(t.bsdf()); d = t.new('ShaderNodeBsdfDiffuse', i0=t.mixc(t.smooth(t.noise(t.obj(), .31, 1.), .52, .60), (.020, .034, .036), (.16, .16, .145))); gl = t.new('ShaderNodeBsdfGlossy', i0=(.86, .97, .98, 1), Roughness=.07); lw = t.new('ShaderNodeLayerWeight', Blend=.5); x = t.new('ShaderNodeMixShader', i0=t.math('ADD', .16, t.math('MULTIPLY', t.math('POWER', lw.outputs[1], 4.), .8))); t.l.new(d.outputs[0], x.inputs[1]); t.l.new(gl.outputs[0], x.inputs[2]); t.l.new(x.outputs[0], t.out()); M['pane'] = g
    m = mat('c_far'); t = T2(m); b = t.bsdf(); u = t.xyz(t.uv()); fx, fy = t.math('FRACT', u[0]), t.math('FRACT', u[1]); inn = lambda v, a, q: t.math('MULTIPLY', t.math('GREATER_THAN', v, a), t.math('LESS_THAN', v, q)); w = t.math('MULTIPLY', inn(fx, .16, .84), inn(fy, .30, .86)); w = t.math('MULTIPLY', w, t.math('GREATER_THAN', u[1], .001)); w = t.math('MULTIPLY', w, t.math('SUBTRACT', 1., inn(fx, .485, .515)))        # rows of windows drawn on the wall, for houses a kilometre away and more
    cell = t.new('ShaderNodeTexWhiteNoise', i0=t.new('ShaderNodeCombineXYZ', i0=t.math('FLOOR', u[0]), i1=t.math('FLOOR', u[1])).outputs[0]); t.l.new(t.mixc(w, t.col(), t.mixc(cell.outputs[0], (.030, .045, .05), (.13, .14, .14))), b.inputs['Base Color']); t.l.new(t.math('SUBTRACT', .85, t.math('MULTIPLY', w, .73)), b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .45; M['far'] = m
    near.build('city_near', M, col); mid.build('city_far', M, col); return n
def within(p, P):
    k = False
    for a, b in zip(P, np.roll(P, -1, 0)): k ^= bool((a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return k
def tri(P):
    """Cuts a simple outline into triangles by clipping ears."""
    P = np.asarray(P, float); I = list(range(len(P))); F = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); guard = 0
    while len(I) > 3 and guard < 4000:
        for k in range(len(I)):
            guard += 1; a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]
            if cr(P[a], P[b], P[c]) <= 0: continue
            if any(cr(P[a], P[b], P[q]) >= 0 and cr(P[b], P[c], P[q]) >= 0 and cr(P[c], P[a], P[q]) >= 0 for q in I if q not in (a, b, c)): continue
            F.append((a, b, c)); I.pop(k); break
        else: break
    F.append((I[0], I[1], I[2])) if len(I) >= 3 else None; return np.array(F)


def streets(col):
    """Streets of the map laid on the ground as strips, with lane lines. The street in front of the house is made in yard.py."""
    A = Mesh(['asph', 'line']); W = dict(motorway=30, trunk=26, primary=22, secondary=18, tertiary=13, residential=7)
    for k, w, P in CITY['roads']:
        P = np.array(P)
        if k not in W or len(P) < 2: continue
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(2, int(L[-1] / 9) + 1); s = np.linspace(0, L[-1], n); X = np.stack([np.interp(s, L, P[:, i]) for i in range(2)], 1); T = norm(np.gradient(X, axis=0)); N = np.stack([-T[:, 1], T[:, 0]], 1); w = W[k]; out = ~((X[:, 0] > SITE[0] - 40) & (X[:, 0] < SITE[1] + 25) & (X[:, 1] > SITE[2] - 45) & (X[:, 1] < SITE[3] + 5)); lift = {'motorway': .5, 'trunk': .45, 'primary': .4, 'secondary': .35, 'tertiary': .3}.get(k, .22)
        if np.hypot(*X.T).min() > 2600: continue
        V = [np.c_[X + N * o, height(*(X + N * o).T) + lift] for o in np.linspace(-w / 2, w / 2, 3)]; i = np.arange(n - 1); ok = out[:-1] & out[1:]; i = i[ok]
        if len(i): A.add(np.concatenate(V), np.concatenate([np.stack([i + a * n, i + a * n + 1, i + a * n + n + 1, i + a * n + n], 1)[:, ::-1] for a in range(2)]), 'asph')
        if w > 12:
            for o in np.arange(-w / 2 + .4, w / 2, 3.4): j = i if abs(abs(o) - w / 2) < .6 or abs(o) < 1 else i[i % 2 == 0]; a, b = [np.c_[X + N * q, height(*(X + N * q).T) + lift + .06] for q in (o - .09, o + .09)]; len(j) and A.add(np.concatenate([a, b]), np.stack([j, j + 1, j + n + 1, j + n], 1)[:, ::-1], 'line', (.9, .62, .12) if abs(o) < 1 else (.8, .8, .8))
    A.build('streets', dict(asph=solid('l_asph', (.078, .078, .080), .9, .15, vary=.15, scale=.15), line=solid('l_line', (.62, .62, .60), .8, .1)), col)


def woods(col, M, r, B, frames_):
    """Separate trees: tens of thousands within reach of the lens, each with its own turn, size and tone."""
    import plants as P
    def variants(fine, seeds):
        o = []
        for k, (kind, n) in enumerate(seeds):
            for s in range(n): A = Mesh(list(M)); (P.wildpine(A, 50 + 7 * k + s, fine) if kind == 'wpine' else P.tree(A, 10 * k + s, kind, fine)); o.append((kind, A.build('%s_%d_%g' % (kind, s, fine), M)))
        return o
    full = variants(1., (('oak', 4), ('oakdry', 2), ('fresh', 3), ('bare', 3), ('birch', 2), ('cherry', 1), ('wpine', 3))); lite = variants(.22, (('oak', 3), ('oakdry', 1), ('fresh', 2), ('bare', 1), ('birch', 1), ('cherry', 1), ('wpine', 2))); share = dict(oak=.27, oakdry=.02, fresh=.23, bare=.28, birch=.07, cherry=.006, wpine=.124)
    def spread(step, d0, d1, vs, name, city_=False):
        rad = d1 + 10; g = np.arange(-rad, rad, step); X, Y = np.meshgrid(g, g, indexing='ij'); X = X + np.where(np.arange(len(g)) % 2, step / 2, 0)[None] + r.uniform(-.42, .42, X.shape) * step; Y = Y + r.uniform(-.42, .42, X.shape) * step; X, Y = X.ravel(), Y.ravel(); D = np.hypot(X, Y); k = (D >= d0) & (D < d1) & ((D < 520) | (X * .55 + Y * .84 > .05 * D)); X, Y, D = X[k], Y[k], D[k]; C = cover(X, Y); near_ = (X > -34) & (X < 66) & (Y > -78) & (Y < 56)
        p = np.where(C == 1, .97, np.where(C == 2, .20, np.where((C == 7) | (C == 0), np.where(D < 420, .80, .42), 0))); p = np.where(D > 4000, 0, p); k = (r.random(len(X)) < p) & ~near_ & ~((X > -170) & (X < 100) & (np.abs(Y - road(X)) < 13)); X, Y, C = X[k], Y[k], C[k]
        if city_: k = far_from_houses(X, Y); X, Y, C = X[k], Y[k], C[k]
        kinds = [v[0] for v in vs]; w = np.array([share[q] / kinds.count(q) for q in kinds]); lump = np.sin(X / 61.) * np.cos(Y / 47.) + np.sin((X + Y) / 97.); pick = r.choice(len(vs), len(X), p=w / w.sum()); pn = [i for i, q in enumerate(kinds) if q == 'wpine']; pick = np.where((lump > .75) & (r.random(len(X)) < .6), r.choice(pn, len(X)), pick)
        s = r.uniform(.72, 1.18, len(X)) * np.where(C == 1, 1., .72); scatter(col, name, [v[1] for v in vs], np.c_[X, Y, height(X, Y) - .2], np.c_[r.normal(0, .05, (len(X), 2)), r.uniform(0, 6.283, len(X))], np.c_[s * r.uniform(.88, 1.12, len(X)), s * r.uniform(.88, 1.12, len(X)), s], pick); return len(X)
    n = [spread(5.4, 0, 620, full, 'wood_near', True), spread(7.2, 620, 2300, lite, 'wood_mid', True), spread(15., 2300, 4000, lite, 'wood_far')]; return n
def road(x): return np.interp(x, [-250, -150, -100, -65, -40, -20, 0, 20, 45, 66, 84, 97], [-92, -69, -57, -46, -37, -31, -28.5, -28.5, -29.5, -31, -36, -52])
def far_from_houses(X, Y):
    """No tree inside a wall: trees stand at least three metres from every outline."""
    from scipy.spatial import cKDTree
    S = []
    for h, k, P in CITY['buildings']:
        P = np.array(P); Pn = np.roll(P, -1, 0)
        for a, b in zip(P, Pn): m = max(2, int(np.linalg.norm(b - a) / 3)); S.append(a + (b - a) * np.linspace(0, 1, m)[:, None]); S.append((a + (b - a) * np.linspace(0, 1, m)[:, None] + P.mean(0)) / 2)
        S.append(P.mean(0)[None])
    return cKDTree(np.concatenate(S)).query(np.c_[X, Y], distance_upper_bound=3.2)[0] > 3.2
