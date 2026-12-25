"""The forecourt, the street and the garden in front of the house, after the photographs: pale stone paving, a low granite wall round the ramp, stone pots, two raised beds with shaped pines, red bus lanes, a kerb of granite."""
import bpy, math, numpy as np
from core import *
from house import arc
import plants as P
from land import road, height
HW = lambda x: np.interp(x, [-150, -60, -40, -25, 45, 60, 90], [7, 7, 8, 11, 11, 8.3, 7])
near = lambda x: road(x) + HW(x)
far = lambda x: road(x) - HW(x)
BED_R = [(5.2, -6.2), (8.8, -4.2), (13.5, -4.1), (27.5, -3.2), (29.2, -4.6), (29.4, -9.6), (27.8, -11.8), (17., -12.6), (9., -12.2), (5.8, -10.2)]
BED_L = [(-13.6, -1.0), (-8.1, -1.0), (-7.0, -2.0), (-7.2, -4.2), (-8.4, -5.3), (-12.6, -5.0), (-13.8, -3.6)]


def smoothloop(Q, n=9):
    """A closed line with rounded corners through the given points."""
    Q = np.array(Q, float); o = []
    for i in range(len(Q)): a, b, c = Q[i - 1], Q[i], Q[(i + 1) % len(Q)]; p, q = b + (a - b) * .32, b + (c - b) * .32; t = np.linspace(0, 1, n)[:, None]; o.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return np.concatenate(o)
def terrace(X, Y):
    """Height of the planted ground on the right, with the small unevenness of a real lawn."""
    return np.interp(X, [29.8, 62], [2.35, 1.1]) + (Y + 9.1) / 61 * np.interp(X, [29.8, 62], [.25, 1.5]) + .05 * np.sin(X * .9 + Y * .4) * np.sin(Y * .7) * np.clip((Y + 8.5) / 3, 0, 1)
def inside(X, Y, Q):
    Q = np.asarray(Q); k = np.zeros(np.shape(X), bool)
    for i in range(len(Q)): (x0, y0), (x1, y1) = Q[i - 1], Q[i]; k ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0 + 1e-12) + x0)
    return k
def ribbon(A, x, y0, y1, z, m, c=(1, 1, 1)):
    n = len(x); i = np.arange(n - 1); f = lambda v: np.broadcast_to(np.asarray(v, float), (n,)); A.add(np.concatenate([np.c_[x, f(y0), f(z)], np.c_[x, f(y1), f(z)]]), np.stack([i, i + 1, i + 1 + n, i + n], 1), m, c, np.concatenate([np.c_[x, f(y0)], np.c_[x, f(y1)]]))


def materials(M):
    def paint(name, rgb, wear):
        m = mat(name); t = T2(m); b = t.bsdf(); p = t.pos(); n = t.noise(p, 3.2, 6., .75); k = t.smooth(n, wear, wear + .13); c = t.mixc(k, (.11, .108, .105), rgb); c = t.mul(c, t.grey(t.span(t.noise(p, .6, 4.), .3, .7, .82, 1.1))); t.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .75; b.inputs['Specular IOR Level'].default_value = .25; return m
    def ground(name, fn, size, rgb, gain, dirt=.2, rough=.85, marks=False):
        m = mat(name); t = T2(m); b = t.bsdf(); p = t.pos(); a = t.tex(fn, t.scale(p, (1 / size, 1 / size, 0))); g = t.new('ShaderNodeRGBToBW'); t.l.new(a, g.inputs[0]); c = t.mul(rgb, t.grey(t.span(g.outputs[0], *gain))); c = t.mul(c, t.col()); big = t.noise(p, .23, 5., .62); c = t.mul(c, t.grey(t.span(big, .3, .7, 1 - dirt, 1 + dirt)))
        if marks: q = t.noise(t.scale(p, (.05, 1.1, 0)), 1., 4., .6); c = t.mul(c, t.grey(t.span(q, .35, .7, .82, 1.12)))            # tyre lanes along the street
        t.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .25; t.l.new(t.bump(g.outputs[0], .01, .5), b.inputs['Normal']); return m
    M.update(asphalt=ground('s_asphalt', 'asphalt_02_diff_2k.jpg', 3., (.092, .092, .095), (.05, .45, .6, 1.5), .16, .85, True), redway=ground('s_red', 'asphalt_02_diff_2k.jpg', 3., (.255, .085, .062), (.05, .45, .72, 1.30), .16, .8, True), paver=ground('s_paver', 'herringbone_pavement_03_diff_2k.jpg', 2.4, (.36, .33, .29), (.04, .42, .55, 1.4), .14), soil=ground('s_soil', 'forest_leaves_03_diff_2k.jpg', 2.3, (.125, .092, .060), (.02, .30, .5, 1.6), .2),
             white_line=paint('s_white', (.70, .70, .68), .36), yellow_line=paint('s_yellow', (.66, .42, .045), .36), tactile=solid('s_tactile', (.60, .43, .10), .8, .2, vary=.14, scale=2.), iron=solid('s_iron', (.115, .112, .108), .55, .5, .6, vary=.2, scale=6.), post=solid('s_post', (.30, .32, .34), .45, .4, .5), urn=solid('s_urn', (.125, .085, .062), .8, .2, vary=.2, scale=5.), globe=solid('s_globe', (.80, .80, .78), .3, .5), redsign=solid('s_redsign', (.50, .045, .035), .5, .3), bluesign=solid('s_bluesign', (.03, .11, .36), .5, .3), greenbin=solid('s_greenbin', (.03, .14, .07), .5, .3), glas=solid('s_glas', (.012, .014, .015), .05, .8, attr=False), part=solid('s_part', (1, 1, 1), .5, .4), lampc=solid('s_lampc', (.9, .9, .9), .15, .7), rock=solid('s_rock', (.36, .35, .33), .9, .2, vary=.35, scale=3., bump=.05), turf=ground('s_turf', 'forest_leaves_03_diff_2k.jpg', 2.9, (.165, .160, .078), (.02, .30, .6, 1.5), .28), grass=solid('s_grass', (.135, .130, .058), .95, .05, vary=.25, scale=2.5))
    M.update(P.materials()); return M


def paving(A, r):
    tone = lambda i, j: np.ones(3) * r.normal(1, .055) * np.array([r.normal(1, .012), 1, r.normal(1, .014)])
    xs = np.arange(-14.4, 30.7, 1.2); ys = np.arange(-14.6, 5.2, .8); bed = lambda u, v: False
    A.slabs([0, 0, 0], [1, 0, 0], [0, 1, 0], xs, ys, 'white', .008, .04, tone, 'seal', lambda u, v: v > arc(np.clip(u, -26, 26))[1] + .7 or inside(np.array(u), np.array(v), BED_R) or inside(np.array(u), np.array(v), BED_L), .0009, r)
    x = np.linspace(-150, 95, 246); ribbon(A, x, near(x) + .16, np.where((x > -14.6) & (x < 30.4), -14.6, near(x) + 3.4), 0, 'paver'); ribbon(A, x, far(x) - 3.75, far(x) - .16, 0, 'paver'); ribbon(A, x, far(x) - 14., far(x) - 3.7, -.03, 'turf'); ribbon(A, x, far(x) - 3.62, far(x) - 3.48, .012, 'white'); ribbon(A, x, near(x) + 1.35, near(x) + 1.65, .008, 'tactile')
    # kerbs of granite, stone by stone, and the drain in front of them
    for f, s in ((near, 1), (far, -1)):
        q = np.arange(-120, 92, 1.0)
        for a, b in zip(q[:-1], q[1:]):
            c = np.ones(3) * r.normal(.95, .05); ya, yb = f(a), f(b); A.extrude([(0, -.3), (0, -.02), (.025, .012), (.16, .012), (.16, -.3)], [(a + .005, ya, 0), (b - .005, yb, 0)], lambda i: (0, s, 0), 'white', c)
        ribbon(A, x, f(x) - s * .32, f(x), -.146, 'white', (.62, .62, .62)) if s > 0 else ribbon(A, x, f(x), f(x) + .32, -.146, 'white', (.62, .62, .62))
    A.add([(-64, -46, -.17), (82, -46, -.17), (82, 6, -.17), (-64, 6, -.17)], [(0, 1, 2, 3)], 'paver', (.8, .8, .8)); A.add([(29.8, -14.7, -.006), (62, -14.7, -.006), (62, -9., -.006), (29.8, -9., -.006)], [(0, 1, 2, 3)], 'paver')       # nothing hollow under the joints of the paving
    ribbon(A, np.linspace(-28.2, -14.2, 15), near(np.linspace(-28.2, -14.2, 15)) - .05, near(np.linspace(-28.2, -14.2, 15)) + .5, -.143, 'white', (.8, .8, .8))
    # street
    ribbon(A, x, far(x), near(x), -.15, 'asphalt'); x2 = np.linspace(-5.5, 92, 100); ribbon(A, x2, near(x2) - 9.75, near(x2) - .32, -.146, 'redway'); A.add([(-27, -19, -.146), (-15.2, -19, -.146), (-15.2, 5, -.146), (-27, 6, -.146)], [(0, 1, 2, 3)], 'asphalt')
    z = -.141; ln = lambda a, b, off, w, m, dash=None: [ribbon(A, u, near(u) - off - w / 2, near(u) - off + w / 2, z, m) for u in ([np.linspace(a, b, int(b - a) + 2)] if not dash else [np.linspace(q, min(q + dash[0], b), 4) for q in np.arange(a, b, sum(dash))])]
    ln(-5.5, 92, 3.25, .15, 'white_line', (3, 5)); ln(-5.5, 92, 6.5, .15, 'white_line'); ln(-19, 92, 9.85, .14, 'yellow_line'); ln(-19, 92, 10.15, .14, 'yellow_line'); ln(-19, 92, 13.4, .15, 'white_line', (3, 5)); ln(-19, 92, 16.7, .15, 'white_line', (3, 5)); ln(-19, 92, 21.4, .14, 'yellow_line'); ln(-14, 92, .55, .14, 'yellow_line'); ln(-120, -31, 7., .14, 'yellow_line'); ln(-120, -31, 3.4, .14, 'white_line', (3, 5)); ln(-120, -31, 10.6, .14, 'white_line', (3, 5))
    A.add([(-5.7, near(-5.7) - 9.6, z), (-5.3, near(-5.3) - 9.6, z), (-5.3, near(-5.3) - .4, z), (-5.7, near(-5.7) - .4, z)], [(0, 1, 2, 3)], 'white_line')
    for y in np.arange(far(-29) + .9, near(-29) - .6, .95): A.box((-31, y, z - .003), (-27.2, y + .48, z), 'white_line')
    for x0 in np.arange(-26, -15.8, .95): A.box((x0, -16.6, z - .003), (x0 + .48, -14.2, z), 'white_line')
    for cx, off, turn in ((4, 1.7, 0), (4, 4.9, 1), (4, 8.1, 1), (34, 1.7, 0), (34, 4.9, 1), (34, 8.1, 1)): # arrows
        y = near(cx) - off; A.add([(cx + 4.4, y - .08, z), (cx + 4.4, y + .08, z), (cx + 1.6, y + .08, z), (cx + 1.6, y - .08, z)], [(0, 1, 2, 3)], 'white_line'); A.add([(cx, y, z), (cx + 1.6, y - .42, z), (cx + 1.6, y + .42, z)], [(0, 1, 2)], 'white_line')
    for cx, cy in ((-9, -26.4), (12.5, -22.3), (27, -31.), (-3.5, -36.6), (41, -24.5)): a = np.linspace(0, 6.283, 25)[:-1]; A.add(np.concatenate([[(cx, cy, -.139)], np.c_[cx + .33 * np.cos(a), cy + .33 * np.sin(a), np.full(24, -.139)]]), [(0, i + 1, (i + 1) % 24 + 1) for i in range(24)], 'iron')
    for _ in range(13): # repairs in the asphalt, and cracks closed with tar
        cx, w_, l_ = r.uniform(-60, 60), r.uniform(.8, 1.7), r.uniform(1.6, 9.); cy = r.uniform(far(cx) + 1.5, near(cx) - 11.5); A.add([(cx, cy, -.1475), (cx + l_, cy, -.1475), (cx + l_, cy + w_, -.1475), (cx, cy + w_, -.1475)], [(0, 1, 2, 3)], 'asphalt', np.ones(3) * r.choice([.62, .72, 1.28]))
    for _ in range(34):
        n = 16; x0 = r.uniform(-85, 62); al = r.random() < .6; X = x0 + np.linspace(0, r.uniform(4, 16), n) if al else x0 + np.cumsum(r.normal(0, .05, n)); Y0 = r.uniform(far(x0) + 1, near(x0) - 1.); Y = Y0 + np.cumsum(r.normal(0, .10, n)) if al else np.linspace(far(x0) + .5, near(x0) - .5, n); d = np.stack([np.gradient(X), np.gradient(Y)], 1); d /= np.linalg.norm(d, axis=1)[:, None]; o = np.stack([-d[:, 1], d[:, 0]], 1) * r.uniform(.025, .05); V = np.concatenate([np.c_[X - o[:, 0], Y - o[:, 1], np.full(n, -.1405)], np.c_[X + o[:, 0], Y + o[:, 1], np.full(n, -.1405)]]); j = np.arange(n - 1); A.add(V, np.stack([j, j + 1, j + 1 + n, j + n], 1), 'iron', (.42, .42, .43))
    for cx in (-12, 6, 24, 42): # gullies: a frame and bars
        y = near(cx) - .30
        for k in range(9): A.box((cx + k * .055, y, -.148), (cx + k * .055 + .03, y + .27, -.134), 'iron')


def walls(A, r):
    """Low granite walls: round the ramp, round the raised beds, up the slope on the right."""
    tone = lambda i, j: np.ones(3) * r.normal(1, .045)
    def wall(p, q, h, t=.28, z0=-.2, cap=True, step=1.0):
        p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; n = np.array([d[1], -d[0]]) * t / 2; m = max(1, int(round(L / step))); vs = [0, h - z0] if h < .8 else [0, (h - z0) / 2, h - z0]; A.slabs([*(p + n), z0], [*d, 0], [0, 0, 1], np.linspace(0, L, m + 1), vs, 'white', .008, .03, tone, 'seal'); A.slabs([*(q - n), z0], [*-d, 0], [0, 0, 1], np.linspace(0, L, m + 1), vs, 'white', .008, .03, tone, 'seal')
        for e, s in ((p, -1), (q, 1)): A.add([(*(e - n), z0), (*(e + n), z0), (*(e + n), h), (*(e - n), h)], [(0, 1, 2, 3)] if s < 0 else [(0, 3, 2, 1)], 'white')
        if cap: A.beam([*(p - d * .02), h + .03], [*(q + d * .02), h + .03], t + .08, .07, 'white', np.ones(3) * 1.04)
    for p, q, h in (((-14.6, -14.2), (-14.6, -1.2), .95), ((-14.6, -14.2), (-12.2, -15.1), .55), ((-27.4, -15.), (-27.4, 1.5), 1.05), ((-27.4, -15.), (-46, -20.5), .55), ((-46, -20.5), (-62, -31), .55)): wall(p, q, h)
    for Q in (BED_R, BED_L):
        C = smoothloop(Q); n = len(C)
        for i in range(n):
            a, b = C[i], C[(i + 1) % n]
            if np.linalg.norm(b - a) < .02: continue
            wall(a, b, .52, .30, -.1, True, 1.0)
        c = C.mean(0); q = c + (C - c) * .985; A.add(np.concatenate([[[*c, .60]], np.c_[q, np.full(n, .46)]]), [(0, i + 1, (i + 1) % n + 1) for i in range(n)], 'soil')
    # the slope on the right: a tall stone wall that steps down to the street, a planted terrace above, a railing
    for a, b, h in (((29.6, -4.), (29.6, -9.2), 2.6), ((29.6, -9.2), (36.5, -10.0), 2.6), ((36.5, -10.0), (43.5, -10.6), 2.15), ((43.5, -10.6), (52, -11.2), 1.7), ((52, -11.2), (62, -11.6), 1.3)): wall(a, b, h, .4, -.2, True, 1.2)
    x_, y_ = np.linspace(29.8, 62, 34), np.linspace(0, 1, 60); X, V = np.meshgrid(x_, y_, indexing='ij'); Y = np.interp(X, [29.8, 62], [-9.1, -11.4]) * (1 - V) + 52 * V; i = np.arange(33)[:, None] * 60; j = np.arange(59)[None]; A.add(np.stack([X, Y, terrace(X, Y)], -1).reshape(-1, 3), np.stack([i + j, i + 60 + j, i + 61 + j, i + 1 + j], -1).reshape(-1, 4), 'turf', (1, 1, 1), None, True); A.add([(30.5, -9.8, .02), (62, -12., .02), (62, near(62) + 3.3, .02), (30.5, near(30) + 3.3, .02)], [(3, 2, 1, 0)], 'paver')
    for x in np.arange(30.2, 60, 1.5): y = np.interp(x, [29.6, 62], [-8.9, -11.3]); z = np.interp(x, [30, 62], [2.45, 1.2]); A.box((x - .02, y - .02, z), (x + .02, y + .02, z + 1.0), 'post')
    for dz in (.35, .65, 1.0): A.tube([(30, -8.9, 2.45 + dz), (60, -11.2, 1.25 + dz)], .018, 'post', 5)


def things(A, r):
    """Stone pots on turned feet, lamps with one arm, bollards, benches of stone, rocks in the beds."""
    a = np.linspace(0, 6.2832, 29)[:-1]; prof = [(.27, 0), (.28, .05), (.17, .12), (.14, .22), (.19, .30), (.36, .42), (.46, .58), (.48, .70), (.50, .74), (.50, .79), (.42, .79), (.40, .72)]
    for x, y in ((-9., -12.9), (-4.4, -13.0), (.3, -13.0), (-13.2, -10.7), (-13.2, -8.2)):
        V = np.array([(x + 1.18 * q * math.cos(t), y + 1.18 * q * math.sin(t), z) for q, z in prof for t in a]); n = len(a); i = np.arange(len(prof) - 1)[:, None] * n; j = np.arange(n)[None]; q = (j + 1) % n; A.add(V, np.stack([i + j, i + q, i + n + q, i + n + j], -1).reshape(-1, 4), 'urn', (1, 1, 1), None, True); A.add(np.concatenate([[(x, y, .74)], V[-n:]]), [(0, k + 1, (k + 1) % n + 1) for k in range(n)], 'soil')
    def lamp(x, y, h, az, arm=1.7, tall=True):
        d = np.array([math.cos(az), math.sin(az)]); A.tube([(x, y, 0), (x, y, .5), (x, y, h * .6), (x, y, h)], [.09, .075, .06, .045] if tall else [.06, .05, .045, .04], 'post', 12); A.tube([(x, y, 0), (x, y, .35)], [.13, .11], 'post', 12)
        if tall: t = np.linspace(0, 1, 8); Q = np.c_[x + d[0] * arm * t, y + d[1] * arm * t, h + .55 * np.sin(t * 1.5)]; A.tube(Q, np.linspace(.04, .025, 8), 'post', 8); e = Q[-1]; A.beam(e, e + [*(d * .75), .02], .24, .09, 'post')
        else: A.box((x - .11, y - .11, h), (x + .11, y + .11, h + .32), 'globe'); A.box((x - .14, y - .14, h + .32), (x + .14, y + .14, h + .36), 'post')
    lamp(-32.5, near(-32.5) + .8, 8.6, -1.5); lamp(33.5, near(33.5) + .8, 8.6, -1.6); lamp(-74, near(-74) + .8, 8.6, -1.3); lamp(4.6, -13.6, 3.6, 0, tall=False); lamp(-14.1, -6., 3.4, 0, tall=False); lamp(23.5, -13.6, 3.6, 0, tall=False); lamp(-34., -9., 3.4, 0, tall=False)
    for x in (-11.5, -8.5, -5.5, -2.5, .5, 3.5, 6.5, 9.5, 12.5, 15.5, 18.5, 21.5, 24.5, -28.5, -30.):
        y = near(x) + .75; A.tube([(x, y, 0), (x, y, .72), (x, y, .75)], [.065, .065, .05], 'post', 14, cap=True)
        for z in (.45, .58): A.tube([(x, y, z), (x, y, z + .06)], .068, 'yellow_line', 14)
    from house import R
    for Q, n in ((BED_R, 16), (BED_L, 4)):
        for _ in range(n): # rocks
            for _t in range(60):
                x, y = r.uniform(min(q[0] for q in Q), max(q[0] for q in Q)), r.uniform(min(q[1] for q in Q), max(q[1] for q in Q))
                if inside(np.array(x), np.array(y), Q): break
            s = r.uniform(.18, .55); u, v = np.meshgrid(np.linspace(0, 6.2832, 11)[:-1], np.linspace(-1.2, 1.5, 6), indexing='ij'); k = 1 + r.normal(0, .13, u.shape); V = np.stack([np.cos(u) * np.cos(v) * k * s * r.uniform(.8, 1.4) + x, np.sin(u) * np.cos(v) * k * s + y, np.sin(v) * k * s * .7 + .55], -1); i = np.arange(10)[:, None] * 6; j = np.arange(5)[None]; i2 = (np.arange(10)[:, None] + 1) % 10 * 6; A.add(V.reshape(-1, 3), np.stack([i + j, i2 + j, i2 + j + 1, i + j + 1], -1).reshape(-1, 4), 'rock', np.ones(3) * r.uniform(.7, 1.2))


def cars(col, M, r):
    """Three cars wait at the stop line, one stands in the far lane. Shapes by Daniel Zhabotinsky and Andrew Duong (CC BY 4.0), without plates or badges, windows dark."""
    z = np.load(os.path.join(HERE, '..', '..', 'vegas', 'data', 'cars.npz'))
    for k, (kind, rgb) in enumerate((('suv', (.70, .70, .69)), ('sedan', (.045, .047, .052)), ('suv', (.16, .175, .20)), ('sedan', (.42, .43, .44)))):
        V, T, C, K = (z[kind + '_' + q] for q in 'vtck'); A = Mesh(['c_paint%d' % k, 's_glas', 's_part', 's_lampc']); P_ = V[T].reshape(-1, 3) / 8000.; c = np.repeat((C / 255.) ** 2.2, 3, 0); c[np.repeat(K, 3) == 0] = 1; A.add(P_, np.arange(len(P_)).reshape(-1, 3), K.astype(int), c)
        D = {'c_paint%d' % k: solid('c_paint%d' % k, rgb, .22, .6, .1, vary=.03), 's_glas': M['glas'], 's_part': M['part'], 's_lampc': M['lampc']}; o = A.build('car_%d' % k, D, col)
        x, off, d = ((-2.4, 1.75, 1), (-2.0, 4.9, 1), (4.6, 4.85, 1), (-34., 15.4, -1))[k]; y = near(x) - off; o.matrix_world = Matrix.Translation((x, y, -.145)) @ Matrix.Rotation((math.pi if d > 0 else 0) + math.atan(float(near(x + 1) - near(x - 1)) / 2), 4, 'Z')
def signs(A, r):
    """Street furniture without words: a plain warning triangle, a round blue sign, bins, a guard rail."""
    for x, y, h in ((-29.6, near(-29.6) + .8, 2.7), (27.5, near(27.5) + .8, 2.9)): A.tube([(x, y, 0), (x, y, h)], .038, 'post', 8); t = np.array([0, 2.094, 4.189]) + 1.5708; [A.add([(x + q * math.cos(a), y - .05 - e, h - .15 + q * math.sin(a)) for a in t], [(0, 1, 2)], n) for q, e, n in ((.42, 0, 'redsign'), (.30, .004, 'yellow_line'))]
    x, y = -18.4, near(-18.4) + 4.2; A.tube([(x, y, 0), (x, y, 2.5)], .035, 'post', 8); a = np.linspace(0, 6.2832, 25)[:-1]; A.add(np.concatenate([[(x, y - .05, 2.3)], np.c_[x + .3 * np.cos(a), 0 * a + y - .05, 2.3 + .3 * np.sin(a)]]), [(0, i + 1, (i + 1) % 24 + 1) for i in range(24)], 'bluesign')
    for k, x in enumerate((-31.5, -32.6, -33.7)): A.box((x, near(x) + 3.6, 0), (x + .85, near(x) + 4.4, 1.15), ('bluesign', 'greenbin', 'panel')[k], (.7, .7, .7)); A.box((x - .03, near(x) + 3.57, 1.15), (x + .88, near(x) + 4.43, 1.22), 'dark')
def garden(col, M, r):
    """Shaped pines in the beds, tall red pines on the terrace, clipped shrubs, a hedge, bare street trees."""
    names = list(M)
    tall, low = [], []                                               # six shaped pines, each used more than once with another turn and size
    for i, (h, kw) in enumerate(((7.4, {}), (6.4, {}), (10.4, dict(twin=True)), (11.4, dict(lean=1.1)), (2.6, dict(low=True)), (2.4, dict(low=True)))): A = Mesh(names); P.pine(A, 100 + i, h, **{'lean': .55, **kw}); tall.append((h, A.build('pine_%d' % i, M)))
    for i, (x, y, z, h, k) in enumerate(((-10.3, -3.0, .5, 7.4, 0), (8.6, -7.2, .5, 6.3, 1), (18.4, -7.4, .5, 10.4, 2), (23.6, -6.6, .5, 11.8, 3), (-12.3, -3.6, .5, 2.5, 4), (12.2, -10.2, .5, 2.7, 5), (15.8, -11.0, .5, 2.3, 4), (26.6, -9.8, .5, 3.0, 5), (33.5, -5.4, 2.4, 9.6, 3), (39.2, -6.4, 2.2, 10.8, 2), (46., -5.8, 2., 9.2, 3), (36., 1.5, 2.4, 8.4, 0), (-31.5, -11.5, 0, 6.6, 0), (-38, -15.5, 0, 7.2, 1), (52.5, -7.5, 1.6, 10., 2))):
        o = bpy.data.objects.new('pine', tall[k][1]); col.objects.link(o); q = h / tall[k][0]; o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(i * 2.1, 4, 'Z') @ Matrix.Diagonal((q, q, q, 1))
    S = []
    for s, kw in ((1, {}), (2, dict(tone=(.072, .095, .030))), (3, dict(tone=(.050, .085, .026), size=.03)), (4, dict(tone=(.120, .080, .045), brown=.4, open_=.08, size=.032))): A = Mesh(names); P.shrub(A, s, **kw); S.append(A.build('shrub_%d' % s, M))
    pts = []
    for Q, n in ((BED_R, 62), (BED_L, 17)):
        k = 0
        while k < n:
            x, y = r.uniform(min(q[0] for q in Q), max(q[0] for q in Q)), r.uniform(min(q[1] for q in Q), max(q[1] for q in Q)); c = np.mean(Q, 0)
            if inside(np.array(x), np.array(y), c + (np.array(Q) - c) * .9): s = r.uniform(.26, .62); pts.append((x, y, .48, s, r.integers(0, 4))); k += 1
    for x in np.arange(30.4, 60, .62): pts.append((x, np.interp(x, [29.6, 62], [-8.2, -10.6]) + r.normal(0, .06), np.interp(x, [30, 62], [2.35, 1.15]), r.uniform(.52, .62), 2))
    for x, y in ((-9., -12.9), (-4.4, -13.0), (.3, -13.0), (-13.2, -10.7), (-13.2, -8.2)): pts.append((x, y, .66, .56, 1)); pts.append((x + .16, y - .12, .62, .46, 0))
    for x in np.arange(-60, -28.4, .7): # the edge of the park: winter brown and evergreen in drifts
        yb = np.interp(x, [-62, -46, -27.4], [-30.4, -19.9, -14.5])
        for k in range(4): pts.append((x + r.normal(0, .3), yb + .7 + k * 1.0 + r.normal(0, .3), .0, r.uniform(.42, .85), 3 if math.sin(x * .5 + k) > .1 else r.integers(0, 3)))
    for _ in range(420): # undergrowth of the hill and the terrace
        if r.random() < .3: x, y = r.uniform(30.5, 60), r.uniform(-7, 50); z = float(terrace(x, y)) - .04
        else: x, y, z = r.uniform(-75, -29), r.uniform(-14, 34), 0.
        if x < 0 and y < np.interp(x, [-75, -46, -27.4], [-34, -15, -10]): continue
        pts.append((x, y, z if z else float(height(np.array([x]), np.array([y]))[0]) - .15, r.uniform(.25, .9), r.choice(4, p=[.12, .10, .08, .70])))
    q = np.array(pts); scatter(col, 'shrubs', S, q[:, :3], np.c_[0 * q[:, 0], 0 * q[:, 0], r.uniform(0, 6.283, len(q))], np.c_[q[:, 3] * r.uniform(.9, 1.15, len(q)), q[:, 3], q[:, 3] * r.uniform(.85, 1.1, len(q))], q[:, 4].astype(int))
    G = []
    for i in range(4): A = Mesh(names); P.tuft(A, i) if i < 2 else P.tuft(A, i, ((.115, .150, .045), (.200, .190, .090)), 80, .10); G.append(A.build('tuft_%d' % i, M))
    F = []
    for i in range(4): A = Mesh(names); P.litter(A, i); F.append(A.build('litter_%d' % i, M))
    def lay(name, V, n, box, ok, z, s0, s1):
        X, Y = r.uniform(box[0], box[1], n), r.uniform(box[2], box[3], n); k = ok(X, Y); X, Y = X[k], Y[k]; scatter(col, name, V, np.c_[X, Y, z(X, Y)], np.c_[0 * X, 0 * X, r.uniform(0, 6.283, len(X))], r.uniform(s0, s1, len(X)), r.integers(0, len(V), len(X)))
    park = lambda x: np.interp(x, [-200, -75, -46, -27.4], [-60, -33.5, -15.6, -10.4]); hill = lambda X, Y: height(X, Y) - .40 + .02; patchy = lambda X, Y: np.sin(X * .7) * np.cos(Y * .6) + .8 * np.sin(X * .23 + Y * .31)
    terr = lambda X, Y: terrace(X, Y) - .01
    lay('grass_terrace', G, 26000, (30, 61.5, -8.6, 51), lambda X, Y: patchy(X, Y) + r.normal(0, .5, len(X)) > -.9, terr, .7, 1.5); lay('grass_park', G, 24000, (-95, -28, -42, 32), lambda X, Y: (Y > park(X)) & (patchy(X, Y) + r.normal(0, .5, len(X)) > .25), hill, .7, 1.5)
    lay('leaves_park', F, 15000, (-150, -28, -60, 90), lambda X, Y: (Y > park(X) + .8) & (patchy(X, Y) + r.normal(0, .6, len(X)) < .9), hill, .8, 1.3); lay('leaves_terrace', F, 900, (30, 61, -8, 50), lambda X, Y: patchy(X, Y) < -.3, terr, .6, 1.1); lay('leaves_bed', F, 130, (5, 29.5, -12.8, -3), lambda X, Y: inside(X, Y, np.mean(BED_R, 0) + (np.array(BED_R) - np.mean(BED_R, 0)) * .9), lambda X, Y: 0 * X + .52, .3, .6)
    T = []
    for i, k in enumerate(('bare', 'oak', 'fresh', 'bare')): A = Mesh(names); P.tree(A, 300 + i, k); T.append(A.build('street_tree_%d' % i, M))
    t = [(x, near(x) + 1.0) for x in (-36, -44, -53, -62, -72, -82, -93, 31.5, 39.5, 47.5, 56)] + [(x, far(x) - 1.4) for x in (-16, -25, -34, -44, -55, -66, -78)] + [(-33, -5), (-37.5, -9), (-42, -4.), (-46, -12), (-40, 2), (-51, -8), (-35, 3.5), (-57, -15), (-48, 1), (-55, -3), (34, 14), (33.5, 23), (36, 32), (42, 7), (45, 40), (35, 44), (50, 33), (39, 18), (47, 15), (53, 21), (58, 8), (61, 17), (40, 27), (46, 29), (55, 30), (60, 36), (34, 38), (41, 47), (51, 46), (57, 44), (38, 50), (48, 24), (62, 27), (44, 36), (37, 4), (50, 5), (56, -2)]; t = np.array(t, float); s = r.uniform(.55, .82, len(t)); scatter(col, 'street_trees', T, np.c_[t, np.where(t[:, 0] > 31.9, np.where(t[:, 1] > -8, 2.4, 0), 0.)], np.c_[r.normal(0, .03, (len(t), 2)), r.uniform(0, 6.283, len(t))], s, r.integers(0, 4, len(t)))


def build(col, M, r):
    A = Mesh(list(M)); paving(A, r); walls(A, r); things(A, r); signs(A, r); A.build('forecourt', M, col); garden(col, M, r); cars(col, M, r)
