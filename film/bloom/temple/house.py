"""The New Jerusalem Pangyo Temple, from measurements: two photographs from opposite corners were solved together (camera places and building at once, error below one pixel).
Radius of the front 82.5 m, 40 panes of 1.33 m, the glass runs from 3 to 37.9 m, 18 white bars at uneven heights."""
import bpy, math, numpy as np
from core import *
R = 82.47; X1 = 26.6; NP = 40
ROW = np.array([37.91, 36.63, 35.43, 33.28, 31.65, 29.70, 28.06, 26.11, 24.48, 22.39, 20.88, 19.37, 18.13, 16.72, 15.14, 13.90, 12.16, 10.40, 8.92])
FOOT = 3.0; CUT = 13.3                                               # foot of the green glass; the front is open under the roof between -13.3 and 13.3
FLOOR = [33.28, 29.70, 26.11, 22.39, 18.13, 13.90, 8.92]            # floor slabs behind the bars
VENT = (4, 6, 8, 11, 14)                                             # bars with a row of narrow sashes below
FIN = [(2, 3), (4, 5), (6, 7), (8, 9), (12, 13), (15, 16)]
PX0, PX1, PTOP, PF = -7.70, 8.12, 14.0, -.30                         # portal
OX0, OX1, OTOP = -4.65, 5.06, 11.49                                  # its opening


def arc(x, off=0.):
    a = np.arcsin(np.asarray(x, float) / R); return np.stack([(R + off) * np.sin(a), R - (R + off) * np.cos(a)], -1)
def out(x): a = np.arcsin(np.asarray(x, float) / R); return np.stack([np.sin(a), -np.cos(a), 0 * a], -1)
XE = np.linspace(-X1, X1, NP + 1)
def slant(x): x = np.asarray(x, float); return np.where(x < 0, np.interp(x, [-26.6, -7.7], [8.86, 7.15]), np.interp(x, [8.1, 26.6], [7.28, 8.80]))


def materials():
    M = dict(blue=glass('t_blue', (.27, .48, .74), (.62, .84, 1.), .34, .012), green=glass('t_green', (.58, .92, .85), (.66, .95, .90), .19, .04), clear=glass('t_clear', (.62, .74, .72), (.90, .97, 1.), .11, .02), lobby=glass('t_lobby', (.55, .66, .62), (.90, .97, .95), .15, .02),
             bar=solid('t_bar', (.74, .75, .76), .42, .45, vary=.05, streak=.10), panel=solid('t_panel', (.60, .62, .64), .36, .5, .15, vary=.04, streak=.14), fascia=solid('t_fascia', (.52, .55, .58), .34, .5, .35, vary=.05, streak=.08), soffit=solid('t_soffit', (.44, .445, .46), .5, .4, .3, vary=.05),
             dark=solid('t_dark', (.030, .034, .040), .45, .4, vary=.1), seal=solid('t_seal', (.012, .013, .015), .7, .2), steel=solid('t_steel', (.55, .56, .57), .28, .5, .9, vary=.05), fin=solid('t_fin', (.46, .455, .46), .42, .45, .3, vary=.05, streak=.12),
             tan=granite('t_tan', (.222, .157, .115), (.292, .218, .166), (.085, .060, .047), .34, 48., .45, .07, .12), red=granite('t_red', (.115, .052, .046), (.165, .080, .070), (.05, .025, .025), .3), white=granite('t_white', (.395, .395, .385), (.465, .46, .45), (.30, .30, .30), .5, 90., .35, .05, .14), step=granite('t_step', (.35, .35, .34), (.46, .46, .445), (.16, .16, .16), .62, 60., .3, .08, .10),
             conc=solid('t_conc', (.62, .61, .60), .78, .2, vary=.09, scale=.5, streak=.30, bump=.002), plaster=solid('t_plaster', (.52, .512, .49), .8, .2, vary=.10, streak=.40, bump=.002), roof=solid('t_roof', (.50, .505, .50), .85, .15, vary=.16, scale=.25), beige=solid('t_beige', (.56, .50, .42), .8, .2, vary=.07, streak=.2),
             gold=solid('t_gold', (.52, .36, .13), .30, .5, .85, vary=.05), letter=solid('t_letter', (.88, .88, .87), .35, .5, vary=.02), side=solid('t_side', (.55, .56, .57), .5, .4, .4), slab=solid('t_slab', (.42, .42, .41), .85, .2), ceil=solid('t_ceil', (.62, .61, .58), .9, .1, vary=.03), wall=solid('t_wall', (.50, .475, .43), .9, .1, vary=.06), carpet=solid('t_carpet', (.16, .15, .145), .95, .05),
             blind=solid('t_blind', (.60, .60, .575), .85, .1, vary=.03), wood=solid('t_wood', (.34, .20, .10), .5, .3, vary=.15), plant=solid('t_plant', (.05, .09, .03), .7, .2), lamp=glow('t_lamp', (1., .86, .68), 2.4), frost=glass('t_frost', (.80, .86, .86), (.9, .95, .95), .10, .35))
    return M


def pane(A, p0, p1, z00, z10, z01, z11, m, r, n=5, warp=1., ajar=0.):
    """One pane of glass, flat to within a millimetre or two. The bow and the tilt are what makes each pane mirror the city a little differently."""
    g = .011; d = norm(p1 - p0); N = np.array([d[1], -d[0], 0.]); L = np.linalg.norm(p1 - p0); u = np.linspace(0, 1, n); U, V = np.meshgrid(u, u, indexing='ij'); X = g + U * (L - 2 * g); f = X / L
    lo = z00 + (z10 - z00) * f + g; hi = z01 + (z11 - z01) * f - g; Z = lo + (hi - lo) * V; H = max(z01 - z00, .3); s = r.normal(.0009, .0010) * warp * min(H, L) / 1.3; a, b = r.normal(0, .0013, 2) * warp; c = r.normal(0, .0005) * warp
    o = s * (1 - (2 * U - 1) ** 2) * (1 - (2 * V - 1) ** 2) * 1.0 + a * (U - .5) * L + b * (V - .5) * H + c * (2 * U - 1) * (2 * V - 1); o = o + ajar * (1 - V) * H
    P = np.array([p0[0], p0[1], 0.]) + X[..., None] * np.array([d[0], d[1], 0.]) + o[..., None] * N; P[..., 2] = Z; i = np.arange(n - 1)[:, None] * n; j = np.arange(n - 1)[None]
    A.add(P.reshape(-1, 3), np.stack([i + j, i + n + j, i + n + j + 1, i + j + 1], -1).reshape(-1, 4), m, np.full(3, r.uniform(.93, 1.05)), np.stack([U, V], -1), True)


def front(A, r):
    """The curtain wall: glass with open joints, the dark frame behind it, white bars, fins, green foot."""
    E = arc(XE)
    for i in range(NP):
        xm = (XE[i] + XE[i + 1]) / 2; p0, p1 = E[i], E[i + 1]; first = 2 if abs(xm) < CUT else 0; inp = PX0 - .3 < xm < PX1 + .3
        s0, s1 = slant(XE[i]), slant(XE[i + 1])
        for j in range(first, len(ROW)):
            zt = ROW[j]; zb = ROW[j + 1] if j + 1 < len(ROW) else None
            if inp and zt < PTOP: continue
            if zb is None: pane(A, p0, p1, s0, s1, zt, zt, 'blue', r); continue                       # the wedge above the slanting line
            if j in VENT: zv = zt - .38; pane(A, p0, p1, zv, zv, zt, zt, 'blue', r, 4, .7, ajar=.22 if r.random() < .035 else 0.); pane(A, p0, p1, zb, zb, zv, zv, 'blue', r)
            else: pane(A, p0, p1, zb, zb, zt, zt, 'blue', r)
        if not inp:
            rows = [(s0, s1), (s0 - .98, s1 - .98), (s0 - 1.95, s1 - 1.95), (FOOT, FOOT)] if abs(xm) < 17 else [(s0, s1), (s0 - .98, s1 - .98), (s0 - 1.95, s1 - 1.95), (4.9, 4.9), (FOOT, FOOT)]
            for (a0, a1), (b0, b1) in zip(rows[:-1], rows[1:]): pane(A, p0, p1, b0, b1, a0, a1, 'green', r)
            for a0, a1 in rows[1:-1]: A.beam([*(p0 - .06 * out(XE[i])[:2]), a0], [*(p1 - .06 * out(XE[i + 1])[:2]), a1], .10, .055, 'dark')
    for i in range(NP + 1): # mullions: a dark box behind each joint and the black seal in it
        x = XE[i]; o = out(x); ps = arc(x); top = ROW[2] if abs(x) < CUT - .1 else ROW[0]
        for a, b in ([(FOOT, top)] if not PX0 < x < PX1 else [(PTOP - .2, top)]):
            c = np.array([*ps, 0.]); A.beam(c - o * .10 + [0, 0, a], c - o * .10 + [0, 0, b], .055, .16, 'dark', up=o); A.beam(c - o * .008 + [0, 0, a], c - o * .008 + [0, 0, b], .024, .008, 'seal', up=o); a < 5 and A.beam(c + o * .012 + [0, 0, a], c + o * .012 + [0, 0, float(slant(x))], .05, .03, 'dark', up=o)
    prof = [(-.12, -.075), (.13, -.075), (.15, -.055), (.15, .06), (.13, .075), (-.12, .075)]
    for k, z in enumerate(ROW):
        for i in range(NP):
            xm = (XE[i] + XE[i + 1]) / 2
            if (k < 2 and abs(xm) < CUT) or (PX0 + .2 < xm < PX1 - .2 and z < PTOP - .1): continue
            q = [XE[i] + .004, XE[i + 1] - .004]; q[0] = max(q[0], PX1 - .4) if xm > PX1 and z < PTOP - .1 else q[0]; P = np.c_[arc(q), [z, z]]; A.extrude(prof, P, lambda n: out(q[n]), 'bar', np.full(3, r.uniform(.95, 1.03)))
            if k in VENT: A.beam([*arc(q[0], -.03), z - .38], [*arc(q[1], -.03), z - .38], .07, .045, 'dark')
    for i in range(NP): # the white line that slants over the green glass
        xm = (XE[i] + XE[i + 1]) / 2
        if PX0 - .3 < xm < PX1 + .3: continue
        q = [XE[i], XE[i + 1]]; P = np.c_[arc(q), slant(q)]; A.extrude([(-.12, -.09), (.17, -.09), (.17, .09), (-.12, .09)], P, lambda n: out(q[n]), 'bar'); P[:, 2] = FOOT; A.extrude([(-.15, -.05), (.05, -.06), (.05, .03), (-.15, .06)], P, lambda n: out(q[n]), 'bar')
    for s in (-1, 1): # posts at the ends of the open stretch
        x = s * CUT; o = out(x); c = np.array([*arc(x), 0.]); A.beam(c + o * .02 + [0, 0, ROW[2]], c + o * .02 + [0, 0, ROW[0] + .07], .16, .34, 'bar', up=o); A.slabs([*arc(x + s * .02, -.1), ROW[2]], [0, s * -1., 0] if s > 0 else [0, 1., 0], [0, 0, 1], [0, 1.6, 3.2] if s < 0 else [-3.2, -1.6, 0], [0, 1.24, 2.48], 'panel', .015)
        for i in range(NP): # the wings are screens: behind them a dark back and a coping
            if abs((XE[i] + XE[i + 1]) / 2) > CUT and np.sign(XE[i] + .01) == s:
                a, b = arc(XE[i], -.40), arc(XE[i + 1], -.40); A.add([(*a, ROW[2] - .3), (*b, ROW[2] - .3), (*b, ROW[0]), (*a, ROW[0])], [(0, 1, 2, 3)], 'dark'); c0, c1 = arc(XE[i], -.02), arc(XE[i + 1], -.02); A.add([(*c0, ROW[0] + .05), (*c1, ROW[0] + .05), (*b, ROW[0] + .05), (*a, ROW[0] + .05)], [(0, 1, 2, 3)], 'bar'); a2, b2 = arc(XE[i], -.42), arc(XE[i + 1], -.42); A.add([(*b2, ROW[2] - .6), (*a2, ROW[2] - .6), (*a2, ROW[0] + .05), (*b2, ROW[0] + .05)], [(0, 1, 2, 3)], 'panel')
    for a, b in FIN: # three blades in front of the glass at each end, on short brackets
        zt, zb = ROW[a], ROW[b]; h = zt - zb if zt - zb > 1.4 else 1.74
        for f, xs, th, d in ((.25, 23.45, .16, .20), (.465, 22.1, .24, .30), (.70, 23.45, .16, .20)):
            z = zt - f * min(h, 2.15)
            for s in (-1, 1):
                xx = np.linspace(xs, 26.55, 4) * s; P = np.c_[arc(xx, .16), np.full(4, z)]; A.extrude([(0, -th / 2), (d, -th / 2 + .015), (d, th / 2 - .015), (0, th / 2)], P, lambda n: out(xx[n]), 'fin', np.full(3, r.uniform(.94, 1.04)))
                for x in np.arange(xs + .35, 26.5, 1.33): A.beam([*arc(s * x, -.05), z], [*arc(s * x, .2), z], .05, .07, 'steel')
    # corner of the left end: two metres of glass that turn back, then the panelled side of the house
    c = np.array([*arc(-X1), 0.])
    for j in range(len(ROW) - 1): pane(A, np.array([-X1 - .02, c[1] + 2.3]), np.array([-X1 - .02, c[1] + .02]), ROW[j + 1], ROW[j + 1], ROW[j], ROW[j], 'blue', r); A.beam([-X1 - .08, c[1], ROW[j]], [-X1 - .08, c[1] + 2.3, ROW[j]], .2, .15, 'bar')
    A.slabs([-X1, 17., FOOT], [0, -1, 0], [0, 0, 1], np.linspace(0, 17 - c[1] - 2.3, 9), np.linspace(0, 32.3, 25), 'panel', .02, .04, lambda i, j: np.full(3, 1.12 * r.uniform(.96, 1.03)), 'seal')


def rooms(A, r):
    """Behind the glass: floors, ceilings with lamps, columns, walls, blinds, a few desks and cabinets. Seen faintly, but seen."""
    n = 28; xs = np.linspace(-26.3, 26.3, n)
    def band(z0, z1, o0, o1, m, x=xs, down=False):
        a, b = arc(x, o0), arc(x, o1); k = len(x); V = np.concatenate([np.c_[a, np.full(k, z0)], np.c_[b, np.full(k, z1)]]); i = np.arange(k - 1); F = np.stack([i, i + 1, i + 1 + k, i + k], 1); A.add(V, F[:, ::-1] if down else F, m)
    tops = FLOOR + [FOOT - .15]; D = 8.5
    for k, z in enumerate(tops):
        sides = [xs] if z > PTOP - .2 else [np.linspace(-26.3, PX0 - .1, 12), np.linspace(PX1 + .1, 26.3, 12)]
        for q_ in sides: band(z, z, -.24, -D, 'carpet', q_)
        if k: # ceiling below the slab above
            up = tops[k - 1]; zc = up - (1.05 if up - z > 3.2 else .8); [(band(up, zc, -.24, -.26, 'slab', q_, True), band(zc, zc, -.26, -D, 'ceil', q_, True)) for q_ in ([xs] if zc > PTOP else sides)]
            a = np.arange(-25, 25.3, 2.66)
            for x in a: # rows of recessed lamps, some rooms are still dark at this hour
                if r.random() < .45 or z < PTOP - 1 and PX0 - .5 < x < PX1 + .5: continue
                for o in (-1.6, -3.9, -6.2):
                    p = arc(x + r.normal(0, .02), o); q = out(x); t = np.array([-q[1], q[0], 0]); c = np.array([*p, zc - .012]); w, h = (.30, .60) if k % 2 else (.12, .12); A.add([c - t * w - q * h, c + t * w - q * h, c + t * w + q * h, c - t * w + q * h], [(0, 1, 2, 3)], 'lamp')
            for x in np.arange(-24, 24.1, 8.0):
                if z < PTOP and PX0 < x < PX1: continue
                p = arc(x, -1.1); A.box((p[0] - .35, p[1] - .35, z), (p[0] + .35, p[1] + .35, zc), 'wall')
            x = -26.
            while x < 26: # partitions and the back wall of each room, at different depths
                w = r.choice([4., 5.33, 6.65, 8., 10.65]); d = r.uniform(3.4, 8.)
                if z < PTOP and x < PX1 and x + w > PX0: x = PX1 + .1 if x > PX0 - 1.4 else x; w = w if x > PX1 else PX0 - .1 - x
                p = arc(min(x + w, 26.2), -.3); q = arc(min(x + w, 26.2), -D); A.add([(*p, z), (*q, z), (*q, zc), (*p, zc)], [(0, 1, 2, 3)], 'wall', r.uniform(.7, 1.15, 1) * np.ones(3)); xx = np.linspace(x, min(x + w, 26.2), 4); tone = np.ones(3) * r.uniform(.55, 1.1); a_, b_ = arc(xx, -d), arc(xx, -d - .02); V = np.concatenate([np.c_[a_, np.full(4, z)], np.c_[b_, np.full(4, zc)]]); i = np.arange(3); A.add(V, np.stack([i, i + 1, i + 5, i + 4], 1), 'wall', tone)
                for _ in range(int(w / 2)): # furniture by the window and at the back
                    fx = r.uniform(x + .5, min(x + w, 26) - .5) if min(x + w, 26) - x > 1.2 else x + .5
                    if z < PTOP and PX0 - 1.5 < fx < PX1 + 1.5: continue
                    dd = r.uniform(.6, d - .7); pp = arc(fx, -dd); hh, ww, tt = [(.75, .8, .4), (1.1, .5, .3), (2., .45, .25), (1.3, .25, .25)][r.integers(4)]; A.box((pp[0] - ww, pp[1] - tt, z), (pp[0] + ww, pp[1] + tt, z + hh), ['wood', 'wall', 'dark', 'plant', 'blind'][r.integers(5)])
                x += w
    for k in range(1, len(tops)): # roller blinds: neighbours mostly hang at the same height
        up = tops[k - 1]; z = tops[k]; zc = up - .8; h = .3
        for i in range(NP):
            if r.random() < .30: h = r.choice([0, .35, .35, .8, 1.3, 2.1], p=[.45, .15, .15, .12, .08, .05])
            if h <= 0 or z < PTOP - .2 and PX0 - 1.4 < XE[i] < PX1: continue
            a, b = arc(XE[i] + .05, -.27), arc(XE[i + 1] - .05, -.27); A.add([(*a, zc - h * r.uniform(.96, 1.04)), (*b, zc - h), (*b, zc), (*a, zc)], [(0, 1, 2, 3)], 'blind', np.ones(3) * r.uniform(.9, 1.05))
    band(ROW[2] - .32, ROW[2] - .32, -.05, -10, 'roof'); band(PTOP, ROW[2] - .3, -D - .1, -D - .12, 'dark'); [band(-.2, PTOP, -D - .1, -D - .12, 'dark', q_) for q_ in (np.linspace(-26.3, PX0 - .1, 12), np.linspace(PX1 + .1, 26.3, 12))]; [A.add([(x, .6, 2.8), (x, 8.6, 2.8), (x, 8.6, PTOP), (x, .6, PTOP)], [(0, 1, 2, 3)], 'wall') for x in (PX0 - .1, PX1 + .1)]


def portal(A, r):
    """The tan granite gate: slabs with open joints, inlaid red strips, the glass over the canopy, steps, bronze doors."""
    tone = lambda i, j: np.array([1., 1., 1.]) * r.normal(1., .085) * np.array([r.normal(1, .015), 1., r.normal(1, .02)])
    vs = np.r_[0, .8, np.arange(2.03, 11.0, 1.183), OTOP, 12.75, PTOP]; us = np.r_[np.linspace(0, OX0 - PX0, 4), np.linspace(OX0 - PX0, OX1 - PX0, 10)[1:], np.linspace(OX1 - PX0, PX1 - PX0, 4)[1:]]
    A.slabs([PX0, PF, 0], [1, 0, 0], [0, 0, 1], us, vs, 'tan', .009, .035, tone, 'seal', lambda u, v: OX0 - PX0 < u < OX1 - PX0 and v < OTOP, .0008, r)
    dv = np.r_[vs[vs < OTOP], OTOP]; dp = np.linspace(0, 8.4, 8)
    A.slabs([OX0, PF, 0], [0, 1, 0], [0, 0, 1], dp, dv, 'tan', .009, .035, tone, 'seal'); A.slabs([OX1, PF + 8.4, 0], [0, -1, 0], [0, 0, 1], dp, dv, 'tan', .009, .035, tone, 'seal')       # the walls of the passage
    A.slabs([OX0, PF + 1.5, OTOP], [1, 0, 0], [0, -1, 0], np.linspace(0, OX1 - OX0, 10), [0, 1.5], 'tan', .009, .035, tone, 'seal')
    A.slabs([PX0, PF + 1.9, 0], [0, -1, 0], [0, 0, 1], [0, 1.0, 1.9], vs, 'tan', .009, .035, tone, 'seal'); A.slabs([PX1, PF, 0], [0, 1, 0], [0, 0, 1], [0, .9, 1.9], vs, 'tan', .009, .035, tone, 'seal'); A.slabs([PX0, PF, PTOP], [1, 0, 0], [0, 1, 0], us, [0, .95, 1.9], 'tan', .009, .035, tone, 'seal')
    for x in (-6.38, 6.42):
        for a, b in ((8.92, 11.35), (5.25, 7.65), (1.55, 3.95)):
            for q in np.linspace(a, b, 3)[:-1]: A.box((x - .17, PF - .012, q + .004), (x + .17, PF + .01, q + (b - a) / 2 - .004), 'red', np.ones(3) * r.uniform(.9, 1.1))
    # window over the canopy: tall panes, a transom, a lit hall behind
    y = PF + 1.25; xs = np.linspace(OX0 + .02, OX1 - .02, 10); zt = [7.95, 9.02, OTOP]
    for i in range(9):
        for a, b in zip(zt[:-1], zt[1:]): pane(A, np.array([xs[i], y]), np.array([xs[i + 1], y]), a, a, b, b, 'lobby', r, 5, 1.0)
    for x in xs: A.box((x - .03, y + .01, 7.9), (x + .03, y + .15, OTOP), 'steel')
    A.box((OX0, y + .02, 8.99), (OX1, y + .13, 9.05), 'steel'); A.box((OX0, y - .02, 7.86), (OX1, y + .2, 7.97), 'steel')
    A.add([(OX0, 8., 7.9), (OX1, 8., 7.9), (OX1, 8., OTOP), (OX0, 8., OTOP)], [(0, 1, 2, 3)], 'wall', (1.2, 1.15, 1.05)); A.box((OX0, y + .3, 7.7), (OX1, 8.1, 7.86), 'ceil'); A.box((OX0, y + .3, OTOP), (OX1, 8.1, OTOP + .1), 'ceil')
    for x in np.linspace(OX0 + 1, OX1 - 1, 6):
        for yy in (2.4, 4.6, 6.6): A.add([(x - .14, yy - .14, OTOP - .01), (x + .14, yy - .14, OTOP - .01), (x + .14, yy + .14, OTOP - .01), (x - .14, yy + .14, OTOP - .01)], [(0, 1, 2, 3)], 'lamp')
    for x in np.linspace(OX0 + .9, OX1 - .9, 5): h = r.uniform(.35, .5); a = np.linspace(0, 6.283, 11)[:-1]; A.tube([(x, y + 1.6, 9.4 - h), (x, y + 1.6, 9.4 + h)], [.3, .3], 'blind', 10); A.tube([(x, y + 1.6, 9.4 + h), (x, y + 1.6, OTOP)], .012, 'dark', 4)
    # canopy: a steel grid with frosted glass, four white rails round the edge, tie rods to the window frame
    cx0, cx1, cy0, z0, z1 = -5.12, 5.72, -1.75, 7.18, 7.84
    for k in range(4):
        z = z0 + .02 + k * .165; h = .115
        for a, b in (((cx0, cy0, z), (cx1, cy0 + .06, z + h)), ((cx0, cy0, z), (cx0 + .06, PF, z + h)), ((cx1 - .06, cy0, z), (cx1, PF, z + h))): A.box(a, b, 'bar')
    A.box((cx0 + .06, cy0 + .06, z0 + .03), (cx1 - .06, cy0 + .10, z1 - .03), 'dark')
    for x in np.linspace(cx0 + .3, cx1 - .3, 6): A.box((x - .09, cy0 + .1, z0 + .10), (x + .09, y, z0 + .42), 'steel', (.7, .7, .7))
    for yy in np.linspace(cy0 + .35, y - .3, 3): A.box((cx0 + .1, yy - .06, z0 + .14), (cx1 - .1, yy + .06, z0 + .36), 'steel', (.7, .7, .7))
    A.box((cx0 + .1, cy0 + .1, z1 - .16), (cx1 - .1, y - .1, z1 - .13), 'frost')
    for x in np.linspace(OX0 + .97, OX1 - .97, 5):
        for s in (-1, 1): A.tube([(x + s * .32, cy0 + .5, z1 - .05), (x, y - .02, 9.02)], .018, 'steel', 5)
    # steps: sixteen, wider than the gate at the foot, each tread of several stones with a rounded nose
    n = 16; h = 2.8 / n; tr = .36; y0 = -3.5
    for i in range(n):
        ya = y0 + i * tr; z = (i + 1) * h; w0, w1 = (OX0 + .02, OX1 - .02) if ya > PF - .35 else (OX0 - 1.15 + i * .02, OX1 + .93); q = np.linspace(w0, w1, int((w1 - w0) / 1.5) + 1); q[1:-1] += r.normal(0, .12, len(q) - 2)
        for a, b in zip(q[:-1], q[1:]):
            t = np.ones(3) * r.normal(1, .05); P = [(a + .003, ya, z - .035), (a + .003, ya + .012, z), (a + .003, ya + tr + .03, z), (a + .003, ya + tr + .03, z - h - .02), (a + .003, ya + .03, z - h - .02), (a + .003, ya + .03, z - .035)]; V = np.array(P + [(b - .003, *p[1:]) for p in P]); k = np.arange(6); A.add(V, np.stack([k, k + 6, (k + 1) % 6 + 6, (k + 1) % 6], 1)[:, ::-1], 'step', t); A.box((a, ya + .032, z - h), (b, ya + .05, z - .034), 'step', t * .97)
    yb = y0 + n * tr; A.slabs([OX0, yb, 2.8], [1, 0, 0], [0, 1, 0], np.linspace(0, OX1 - OX0, 9), np.linspace(0, 8.1 - yb, 5), 'step', .006, .05, tone, 'seal')
    for x0, x1 in ((OX0 - 1.6, OX0 - 1.17), (OX1 + .92, OX1 + 1.35)): A.box((x0, y0 - .1, 0), (x1, PF - .02, .55), 'white')
    for x in (-1.5, 1.9): # handrails
        P = [(x, y0 + .1, .95), (x, y0 + .25, 1.05), (x, yb - .1, 3.72), (x, yb + .5, 3.72)]; A.tube(P, .022, 'steel', 8)
        for t in np.linspace(.03, .97, 6): yy = y0 + .2 + t * (yb - y0 - .2); zz = (np.floor((yy - y0) / tr) + 1) * h; A.tube([(x, yy, zz), (x, yy, 1.05 + (yy - y0 - .25) / (yb - y0 - .35) * 2.67)], .018, 'steel', 6)
    # doors deep in the passage: bronze frames, glass, long handles
    yd = 7.0; A.box((OX0, yd - .06, 5.55), (OX1, yd + .1, 5.75), 'gold'); A.box((OX0, yd - .1, 5.75), (OX1, yd + .2, 7.4), 'dark'); A.box((OX0, PF + 1.2, 7.05), (OX1, yd + .3, 7.17), 'soffit')
    for x in np.linspace(OX0 + .7, OX1 - .7, 5):
        for yy in (2.2, 4.4): A.add([(x - .08, yy - .08, 7.04), (x + .08, yy - .08, 7.04), (x + .08, yy + .08, 7.04), (x - .08, yy + .08, 7.04)], [(0, 1, 2, 3)], 'lamp')
    q = np.linspace(OX0, OX1, 9)
    for i, (a, b) in enumerate(zip(q[:-1], q[1:])):
        for x in (a + .035, b - .035): A.box((x - .035, yd - .05, 2.8), (x + .035, yd + .05, 5.55), 'gold')
        A.box((a, yd - .05, 2.8), (b, yd + .05, 2.95), 'gold'); A.box((a, yd - .05, 4.75), (b, yd + .05, 5.55), 'gold'); pane(A, np.array([a, yd]), np.array([b, yd]), 2.95, 2.95, 5.5, 5.5, 'clear', r, 3, .5)
        if 0 < i < 7: xx = b - .12 if i % 2 else a + .12; A.tube([(xx, yd - .11, 3.35), (xx, yd - .11, 4.55)], .018, 'gold', 6)
    A.box((OX0, 13., 2.7), (OX1, 13.2, 7.), 'wall', (.9, .8, .65)); A.box((OX0, yd, 2.72), (OX1, 13., 2.79), 'step', (.6, .55, .5))
    for x in np.linspace(OX0 + .8, OX1 - .8, 6): A.add([(x - .5, 9.5, 6.9), (x + .5, 9.5, 6.9), (x + .5, 10.2, 6.9), (x - .5, 10.2, 6.9)], [(0, 1, 2, 3)], 'lamp')


def foot(A, r):
    """White granite under the green glass, with the shop front doors on the right and the way down to the car park on the left."""
    doors = [(9.1, 11.15), (11.75, 14.35), (15.7, 19.05)]; tone = lambda i, j: np.ones(3) * r.normal(1, .035)
    for i in range(NP):
        a, b = XE[i], XE[i + 1]; p, q = arc(a, .04), arc(b, .04); xm = (a + b) / 2
        if PX0 - .2 < a and b < PX1 + .2: continue
        U = np.array([*(q - p), 0.]); L = np.linalg.norm(U); U /= L; op = next((d for d in doors if d[0] < xm < d[1]), None); lo = -4. if -23 < xm < -13.5 else -.6
        A.slabs([*p, 0], U, [0, 0, 1], [0, L], [2.25, 2.95] if op else [.05, 1.0, 1.98, 2.95] if lo > -1 else [1.1, 2.0, 2.95], 'white', .007, .03, tone, 'seal')
        if lo > -1 and not op: A.box((min(p[0], q[0]), p[1] - .02, -.5), (max(p[0], q[0]), p[1] + .3, .05), 'white', (.8, .8, .8))
        if op: o = out(xm); c = o * .9; pane(A, p - c[:2], q - c[:2], .06, .06, 2.24, 2.24, 'clear', r, 3, .6); [A.box((x - .03, y - .04, 0), (x + .03, y + .04, 2.25), 'steel') for x, y in (p - c[:2], q - c[:2], (p + q) / 2 - c[:2])]; A.box((min(p[0], q[0]), min(p[1], q[1]) + .85, 1.95), (max(p[0], q[0]), max(p[1], q[1]) + .95, 2.02), 'steel'); m = (p + q) / 2 - c[:2] * 1.08; A.tube([(m[0] + .1, m[1] - .2, .8), (m[0] + .1, m[1] - .2, 1.7)], .015, 'steel', 5)
    for d in doors:
        a, b = arc(d[0]), arc(d[1]); A.add([(*a, 2.24), (*b, 2.24), (b[0], b[1] + 1., 2.24), (a[0], a[1] + 1., 2.24)], [(0, 1, 2, 3)], 'soffit'); A.box((d[0] - .1, a[1] + 6, 0), (d[1] + .1, a[1] + 6.1, 2.3), 'wall'); A.box((d[0], a[1] + .8, -.02), (d[1], a[1] + 6, .02), 'step', (.7, .7, .7))
        for x in d: y = arc(x)[1]; A.box((x - .12, y - .03, 0), (x + .12, y + 1.05, 2.26), 'white')
    A.box((-23, 5.5, -4), (-13, 5.7, 1.2), 'dark'); A.box((-23.2, 2.3, 1.0), (-13, 6., 1.12), 'conc')


def roofs(A, r):
    """Seen from above for two seconds: the canopy with its slats, the terraces, the stair tower, the hall behind with its steel light wells."""
    zt = 39.25; Q = np.array([(-25.2, 9.0), (-17.2, 1.75), (-14., 1.2), (0., .95), (14., 1.35), (20., 2.5), (26.72, 3.72)]); back = 9.7
    P = []
    for a, b in zip(Q[:-1], Q[1:]): n = max(1, int(round(np.linalg.norm(b - a) / 2.7))); P += [a + (b - a) * k / n for k in range(n)]
    P = np.array(P + [Q[-1]])
    dn = lambda a, b: (lambda d: np.array([d[1], -d[0]]))(norm(b - a)); ns = [dn(a, b) for a, b in zip(P[:-1], P[1:])]; nv = [ns[0]] + [(p + q) / (1 + p @ q) for p, q in zip(ns[:-1], ns[1:])] + [ns[-1]]            # outward at each corner, mitred, so the strips meet without a gap
    for k_, (a, b) in enumerate(zip(P[:-1], P[1:])): # edge: a metal strip between two dark lines, seams every 2.7 m
        na, nb = nv[k_], nv[k_ + 1]; L = np.linalg.norm(b - a); pt = lambda u, o: (a - na * o) * (1 - u) + (b - nb * o) * u; tone = np.ones(3) * r.uniform(.96, 1.03)
        def strip(o0, o1, z0, z1, m, c=(1, 1, 1), e=0.): q = [pt(e, o0), pt(1 - e, o0), pt(1 - e, o1), pt(e, o1)]; A.add([(*p, z) for z in (z0, z1) for p in q], BOXF, m, c)
        strip(0, .12, zt - .32, zt - .02, 'fascia', tone, .003); strip(-.03, .2, zt - .02, zt + .02, 'dark'); strip(-.02, .2, zt - .36, zt - .32, 'dark'); strip(2.88, 2.94, zt - .38, zt, 'bar')
        A.add([(*pt(0, .05), zt - .345), (*pt(1, .05), zt - .345), (*pt(1, 2.9), zt - .345), (*pt(0, 2.9), zt - .345)], [(3, 2, 1, 0)], 'seal'); A.add([(*pt(0, .1), zt - .01), (*pt(1, .1), zt - .01), (*pt(1, 2.9), zt - .01), (*pt(0, 2.9), zt - .01)], [(0, 1, 2, 3)], 'bar')
        for o0, o1 in ((.02, 1.45), (1.47, 2.9)):
            for u0, u1 in ((.004, .16), (.17, .996)): A.add([(*pt(u, o), zt - .36) for u, o in ((u0, o0), (u1, o0), (u1, o1), (u0, o1))], [(3, 2, 1, 0)], 'soffit', np.ones(3) * r.uniform(.95, 1.04))
    fy = lambda x: np.interp(x, Q[1:, 0], Q[1:, 1]) + 2.8
    for x in np.arange(-15.2, 26.8, 2.72): A.box((x - .52, fy(x), zt - .42), (x + .52, back, zt - .04), 'bar'); A.box((x - .53, fy(x), zt - .44), (x + .53, back, zt - .42), 'soffit')
    A.box((-20.5, back, zt - .55), (26.7, back + 1.15, zt + .02), 'bar'); A.box((-20.5, back + .02, zt - .57), (26.7, back + 1.13, zt - .55), 'soffit')
    for x, y in ((-5.77, 2.2), (5.6, 2.2), (-13.0, 9.9), (0., 10.2), (12., 10.2), (25.5, 10.2)): A.tube([(x, y, ROW[2] - .4), (x, y, zt - .36)], .27, 'panel', 20); A.tube([(x, y, zt - .55), (x, y, zt - .36)], .36, 'panel', 20)
    # terrace, middle block with its parapet, recess on the right, penthouse of glass on the left
    zd = ROW[2] - .45; A.box((-26.4, 4.6, zd - .3), (26.4, 11., zd), 'roof')
    def parapet(x0, y0, x1, y1, z, h, m='plaster', t=.25):
        for a, b in (((x0, y0), (x1, y0 + t)), ((x0, y1 - t), (x1, y1)), ((x0, y0 + t), (x0 + t, y1 - t)), ((x1 - t, y0 + t), (x1, y1 - t))): A.box((*a, z), (*b, z + h), m); A.box((a[0] - .04, a[1] - .04, z + h), (b[0] + .04, b[1] + .04, z + h + .05), 'bar')
    A.box((-3, 11, 0), (17, 21, zd), 'plaster'); parapet(-3, 11.2, 17, 21, zd, .9); A.box((-2.8, 11.4, zd), (16.8, 20.8, zd + .03), 'roof', (1.1, 1.1, 1.08)); A.box((-26.4, 11, 0), (-3, 17, zd), 'plaster'); parapet(-26.4, 11.2, -3, 17, zd, .9)
    A.box((26.0, 11, 0), (26.5, 12.4, zd), 'panel')
    g0, g1, gz = (-23., 9.), (-13.6, 15.), zd + 5.6; A.box((*g0, gz), (*g1, gz + .2), 'bar'); A.box((g0[0] + .25, g0[1] + .25, zd), (g1[0] - .25, g1[1] - .25, gz), 'dark'); k = 7       # a dark core: nothing behind the glass can cross a seam
    for (a, b) in (((-23., 9.), (-13.6, 9.)), ((-13.6, 9.), (-13.6, 15.)), ((-23., 15.), (-23., 9.)), ((-13.6, 15.), (-23., 15.))):
        a, b = np.array(a), np.array(b); q = [a + (b - a) * i / k for i in range(k + 1)]
        for i in range(k):
            pane(A, q[i], q[i + 1], zd, zd, gz, gz, 'blue', r, 3)          # panes from floor to roof: no bar crosses another, house rule
        for p in q: A.beam([*p, zd], [*p, gz], .06, .08, 'dark')
    A.box((-13.5, 11.05, zd), (-2.2, 17., 39.23), 'plaster'); A.slabs([-13.5, 11.03, zd], [1, 0, 0], [0, 0, 1], np.linspace(0, 11.3, 8), np.linspace(0, 39.2 - zd, 4), 'panel', .015, .02, None, 'seal')       # lift room: the foot of the tower stays hidden behind it, so tower and roof edge never cross in the open
    # stair tower: one thin wall with three openings, 8.4 m wide and 16 m over the roof. From the road only its edge shows, like a mast
    p, q = np.array([-5.9, 13.]), np.array([-11.1, 19.6]); L = np.linalg.norm(q - p); d = (q - p) / L; n = np.array([d[1], -d[0]]); T = .5; top = 55.8; us = [0, .28 * L, .70 * L, L]; zz = [zd, 45.3, 46.6, 48.0, 49.2, 50.6, 51.6, 52.8, 53.8, 55.0, top]
    def bar(u0, u1, z0, z1): a, b = p + d * u0, p + d * u1; o = n * T / 2; A.add([(*(a - o), z0), (*(b - o), z0), (*(b + o), z0), (*(a + o), z0), (*(a - o), z1), (*(b - o), z1), (*(b + o), z1), (*(a + o), z1)], BOXF, 'plaster')
    bar(us[0], us[1], zd, top); bar(us[2], us[3], zd, top)
    for z0, z1 in ((zd, 48.7), (50., 51.3), (52.6, 53.8), (55.05, top)): bar(us[1], us[2], z0, z1)
    A.tube([(-10.2, 18.4, top), (-10.2, 18.4, top + 2.6)], .025, 'steel', 5)
    # the hall: lower, wide, pale roof, two groups of white steel frames over the light wells
    zh = 19.; hx0, hx1, hy0, hy1 = -13., 29., 15., 50.; A.box((hx0, hy0, 0), (hx1, hy1, zh), 'plaster'); A.box((hx0 + .3, hy0 + .3, zh), (hx1 - .3, hy1 - .3, zh + .04), 'roof', (1.12, 1.12, 1.1)); parapet(hx0, hy0, hx1, hy1, zh, 1.1); A.box((1.5, 48.6, zh), (17.5, 50.2, zh + 3.2), 'beige')
    A.slabs([hx1 + .06, hy0, 0], [0, 1, 0], [0, 0, 1], np.linspace(0, hy1 - hy0, 24), np.linspace(0, zh, 14), 'panel', .02, .05, lambda i, j: np.ones(3) * r.uniform(.95, 1.04), 'seal')
    for y in np.arange(hy0 + .5, hy1, 3.2): A.box((hx1 + .1, y - .38, 0), (hx1 + 1.5, y + .38, zh + 1.2), 'panel'); A.box((hx1 + .08, y + .5, 1.), (hx1 + .12, y + 2.7, zh - .6), 'dark')
    A.slabs([X1 + .7, hy0 - .06, 0], [1, 0, 0], [0, 0, 1], [0, .85, 1.7], np.linspace(0, zh, 14), 'panel', .02, .05, None, 'seal')
    for x0, x1, nx in ((-12., .8, 5), (18.2, 28.4, 4)):
        for x in np.linspace(x0, x1, nx + 1): A.box((x - .16, 26.5, zh + 1.7), (x + .16, 48.4, zh + 2.1), 'bar')
        for y in np.linspace(26.7, 48.2, 5): A.box((x0 - .2, y - .5, zh + 1.6), (x1 + .2, y + .5, zh + 2.15), 'bar')
        for i in range(nx):
            for j in range(4):
                a, b = x0 + (x1 - x0) * i / nx + .5, x0 + (x1 - x0) * (i + 1) / nx - .5; c, e = 26.7 + 5.375 * j + .8, 26.7 + 5.375 * (j + 1) - .8; A.box((a, c, zh + .05), (b, e, zh + .9), 'dark')
                for k in np.arange(c + .3, e, .42): A.box((a - .05, k, zh + .9), (b + .05, k + .06, zh + 1.1), 'steel')
    for i in range(9): x, y = r.uniform(3, 16), r.uniform(25, 46); w, h = r.uniform(.4, 1.1), r.uniform(.5, 1.5); A.box((x - w, y - w * .6, zh + .04), (x + w, y + w * .6, zh + h), ['steel', 'panel', 'soffit'][i % 3]); A.tube([(x + w, y, zh + .3), (x + w + r.uniform(1, 3), y, zh + .3)], .09, 'steel', 8)
    for i in range(6): x = 3 + i * 2.1; A.box((x - .7, 13, zd + .1), (x + .7, 13.9, zd + 1.5), 'panel'); A.tube([(x, 13.45, zd + 1.5), (x, 13.45, zd + 1.56)], .5, 'dark', 18, cap=True)


def ends(A, r):
    """The tall blade at the right end and the open frame at the left end."""
    y0, y1, x0, x1, zt = 2.85, 12.5, 26.78, 27.22, 39.45; vs = np.linspace(0, zt, 33); tone = lambda i, j: np.ones(3) * r.uniform(.955, 1.035)
    A.slabs([x0, y0, 0], [1, 0, 0], [0, 0, 1], [0, x1 - x0], vs, 'panel', .018, .03, tone, 'seal', None, .001, r); A.slabs([x1, y0, 0], [0, 1, 0], [0, 0, 1], np.linspace(0, y1 - y0, 4), vs, 'panel', .018, .03, tone, 'seal', None, .001, r)
    A.slabs([x0, y1, 0], [0, -1, 0], [0, 0, 1], np.linspace(0, y1 - y0, 4), vs, 'panel', .018, .03, tone, 'seal'); A.box((x0, y0, zt), (x1, y1, zt + .06), 'bar'); A.slabs([x1, y1, 0], [-1, 0, 0], [0, 0, 1], [0, x1 - x0], vs, 'panel', .018, .03, tone, 'seal')
    p, q = np.array([-24.0, 5.33]), np.array([-31.9, 2.45]); L = np.linalg.norm(q - p); d = (q - p) / L; n = np.array([-d[1], d[0]]); T = .8; top = 43.4; u0 = 2.85; u1 = L - 2.5            # openings between the house and the post
    def bar(a, b, z0, z1): a, b = p + d * a, p + d * b; o = n * T / 2; A.add([(*(a - o), z0), (*(b - o), z0), (*(b + o), z0), (*(a + o), z0), (*(a - o), z1), (*(b - o), z1), (*(b + o), z1), (*(a + o), z1)], BOXF, 'conc')
    hole = [(38.73, 35.29), (34.39, 31.03), (30.10, 26.78), (25.90, 22.55), (21.68, 18.15), (17.44, 13.92), (13.17, 8.79), (7.94, 3.6)]; bar(u1, L, -.5, top); bar(0, u1, hole[0][0], top)
    for (a, b), (c, _) in zip(hole, hole[1:] + [(3.0, 0)]): bar(u0, u1, c, b)


def letters(col, M):
    """The signs, spelled as on the building: white faces, grey sides, set off the wall on pins that throw a shadow."""
    F = [bpy.data.fonts.load(os.path.join(DATA, n)) for n in ('NotoSansKR-sign.ttf', 'OpenSans-sign.ttf')]
    def sign(name, body, font, x0, x1, z, h, depth, off, curved, squeeze=1.):
        cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = font; cu.size = 1.; cu.extrude = .5; cu.bevel_depth = 0; cu.resolution_u = 6; o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); V[:, 0] -= V[:, 0].min(); V[:, 1] -= V[:, 1].min(); ky = h / V[:, 1].max()
        X = V[:, 0]; order = np.argsort(X); gaps = np.where(np.diff(X[order]) > .012)[0]; cuts = np.r_[-1e9, (X[order][gaps] + X[order][gaps + 1]) / 2, 1e9]; g = np.digitize(X, cuts) - 1; W = X.max(); kx = (x1 - x0) / W                 # each letter keeps its own shape, only the space between them is set to the length on the wall
        Y = np.empty(n)
        for k in range(g.max() + 1): i = g == k; c = (X[i].min() + X[i].max()) / 2; Y[i] = x0 + c * kx + (X[i] - c) * min(kx, ky * squeeze)
        Z = z + V[:, 1] * ky; D = off + depth * (V[:, 2] + .5)
        if curved: P = arc(Y); N = out(Y); P = np.c_[P + N[:, :2] * D[:, None], Z]
        else: P = np.c_[Y, PF - D, Z]
        me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.materials.clear(); me.materials.append(M['letter']); me.materials.append(M['side']); m = len(me.polygons); nz = np.empty(m * 3, np.float32); me.polygons.foreach_get('normal', nz); c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.ones(n * 4, np.float32)); me.update(); me.polygons.foreach_get('normal', nz); nz = nz.reshape(-1, 3); me.polygons.foreach_set('material_index', (np.abs(nz[:, 1]) < .8).astype(np.int32)); me.polygons.foreach_set('use_smooth', np.zeros(m, bool)); me.update(); o = bpy.data.objects.new(name, me); col.objects.link(o); return Y
    ko = '하나님의교회 세계복음선교협회'
    sign('sign_ko', ko, F[0], -13.0, 13.0, 33.72, 1.18, .07, .10, True, .86); sign('sign_www', 'www.watv.org', F[1], -5.85, 6.1, 31.94, 1.12, .07, .10, True, 1.05); sign('gate_ko', ko, F[0], -5.72, 6.08, 12.70, .68, .05, .04, False, .95); sign('gate_en', 'WORLD MISSION SOCIETY CHURCH OF GOD', F[1], -5.72, 6.08, 12.14, .41, .05, .04, False, 1.1)


def build(col):
    r = np.random.default_rng(11); M = materials(); names = list(M)
    for name, fns in (('house_front', (front,)), ('house_rooms', (rooms,)), ('house_gate', (portal, foot)), ('house_roof', (roofs, ends))):
        A = Mesh(names); [f(A, r) for f in fns]; A.build(name, M, col)
    letters(col, M); return M
