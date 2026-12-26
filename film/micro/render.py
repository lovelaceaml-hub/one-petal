#!/usr/bin/env python3
"""One Petal, part "micro" (0 to 9.5 s): one atom of the petal's pigment, out to the petal skin. How it is made: HANDOFF.md
render.py --start F0 --end F1 --step K --size 640x360 --out DIR [--quality draft|final] [--threads 4] [--spp N]
--crop x,y,w,h (fractions) renders a part of the picture for a close look, --shutter 0 a still without motion blur."""
import argparse, ctypes, os, subprocess, sys, time
import numpy as np
from PIL import Image
os.environ.setdefault('OMP_WAIT_POLICY', 'passive')   # sleep, do not spin, when the cores are shared
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import spec
from scene import *
from clean import Cleaner
smooth, mix = spec.smooth, spec.mix
SRC = ('micro.cpp', 'skin.h', 'cloud.h', 'light.h')


def lib():
    so = os.path.join(HERE, 'build', 'libmicro.so'); src = [os.path.join(HERE, f) for f in SRC]
    if not os.path.exists(so) or os.path.getmtime(so) < max(map(os.path.getmtime, src)):
        os.makedirs(os.path.dirname(so), exist_ok=True); tmp = f'{so}.{os.getpid()}'
        # AVX2 on every machine, never more: so a machine with AVX-512 makes the same picture
        subprocess.check_call(['g++', '-std=c++17', '-O3', '-march=x86-64-v3', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', tmp, src[0]]); os.replace(tmp, so)
    return ctypes.CDLL(so)


I, V3 = ctypes.c_int, F * 3
def struct(name, spec_): return type(name, (ctypes.Structure,), dict(_pack_=4, _fields_=[(n, ty) for ty, names in spec_ for n in names.split()]))
Par = struct('Par', [(I, 'w h spp nt seed hspp ox oy ow oh clean'), (F, 'W D W1 D1 roll roll1 df ap shut horW'), (V3, 'key keyDir skyUp skyMid skyLow fogC fogE'), (F, 'fog0 fogL keySoft aoR wrap fill sem'), (I, 'nLay'), (F * 8, 'layA'), (F, 'aS zS sx sy contrast vein skinPx relief pol'), (V3, 'skinC skinIn back target'), (F, 'expK normK pull')])
HP = struct('HP', [(F, 'W cloud surf grainK t sig q0 noise amb bright'), (V3, 'box0 box1 deep rose peach cream'), (I, 'npt'), (F, 'ptK')])
Mat = struct('Mat', [(V3, 'c thin'), (F, 'spec glow grain gs')])


def lin(c): c = np.asarray(c, float) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def unlin(c): return np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055) * 255
def v3(a): return V3(*[float(x) for x in a])
def curve(t, *P):                                     # one steady curve through (time, value) points
    from scipy.interpolate import PchipInterpolator; x, y = zip(*P); return PchipInterpolator(x, np.array(y, float))(np.clip(t, x[0], x[-1]))


Z_SKIN = 900.
GRAIN = True      # one grain of cherry pollen from 8.2 s on; False leaves it out
# mean colour of the frame, sRGB: the approved colours of this part, joined by one steady curve so that no passing layer makes the picture jump
MEAN = [(0, (108, 59, 68)), (.75, (114, 62, 71)), (1.4, (146, 90, 94)), (2.25, (150, 90, 98)), (3.0, (164, 88, 110)), (3.75, (190, 104, 128)), (4.25, (199, 114, 133)), (4.8, (206, 138, 152)), (5.4, (210, 154, 166)), (6.0, (214, 159, 176)), (6.6, (214, 163, 180)), (7.2, (213, 165, 181)), (7.6, (216, 170, 186)), (8.1, (223, 186, 199)), (8.5, (226, 194, 206)), (8.75, (229, 204, 215)), (8.98, (233, 216, 224)), (9.5, (233, 216, 224))]
MATS = {  # body, colour of thin edges, shine, light passing through, grain, size of the grain nm
    HERO: ((194, 56, 94), (252, 156, 168), .05, .55, .05, .05), PIGMENT: ((204, 62, 104), (255, 156, 170), .05, .60, .05, .05), WATER: ((196, 112, 136), (246, 190, 200), .06, .70, 0, .1), SUGAR: ((240, 160, 162), (255, 216, 212), .045, .55, .05, .05),
    ION: ((252, 184, 156), (255, 228, 208), .06, .5, .04, .05), ACID: ((232, 140, 122), (255, 204, 186), .05, .55, .05, .05), HEAD: ((236, 166, 172), (255, 222, 218), .04, .50, .05, .05), PROT_A: ((206, 104, 138), (255, 186, 196), .035, .45, .06, .07),
    PROT_B: ((226, 136, 122), (255, 212, 192), .035, .45, .06, .07), PROT_C: ((184, 112, 152), (244, 190, 212), .035, .45, .06, .07), CELLULOSE: ((246, 208, 208), (255, 236, 234), .03, .50, .05, .05), TETHER: ((234, 164, 172), (255, 218, 218), .035, .55, .05, .05), PECTIN: ((218, 142, 166), (252, 204, 214), .03, .60, .05, .05), POLLEN: ((236, 206, 172), (246, 224, 196), .02, .12, .05, .9)}


class Scene:
    def __init__(s, nt=4):
        s.L = lib(); s.L.micro_grid.argtypes = [ctypes.c_void_p, I, F, F, F, I]; s.L.micro_par_size.argtypes = [I]; s.L.micro_height.argtypes = [F, F, F]; s.L.micro_height.restype = F
        for k, T in enumerate((Par, HP)): assert s.L.micro_par_size(k) == ctypes.sizeof(T), (k, s.L.micro_par_size(k), ctypes.sizeof(T))
        assert s.L.micro_par_size(2) == INST.itemsize and s.L.micro_par_size(3) == SEG.itemsize and s.L.micro_par_size(4) == ctypes.sizeof(Mat)
        from scipy.ndimage import spline_filter; z = np.asarray(Image.open(os.path.join(HERE, 'folds.png'))).reshape(-1, 384, 768); fo = np.stack([spline_filter((u.astype(np.float32) - 128) * (1.25 / 127), 3, np.float32, 'grid-wrap') for u in z]);      # the grown folds of twelve cells, by prep_folds.py
        s.L.micro_folds.argtypes = [ctypes.c_void_p, I, I, I, F, F]; s.L.micro_folds(fo.ctypes.data, *fo.shape, 72., 36.)
        s.clean = Cleaner(nt); s.M = Matter(s.L, nt); s.mats = (Mat * len(MATS))(*[Mat(v3(lin(a)), v3(lin(b)), c, d, e, g) for a, b, c, d, e, g in (MATS[k] for k in range(len(MATS)))])
        X = s.X = s.M.hero_X; s.el = s.M.hero_el; s.r = np.linalg.norm(X, axis=1); D = np.linalg.norm(X[:, None] - X[None], axis=2); H = s.el == 'H'; lim = np.where(H[:, None] | H[None], .125, .175)
        s.bonds = [(a, b) for a in range(len(X)) for b in range(a + 1, len(X)) if D[a, b] < lim[a, b]]; s.nb = [[] for _ in X]
        for a, b in s.bonds: s.nb[a].append(b); s.nb[b].append(a)
        s.nor = np.zeros_like(X)                       # ring plane at every flat (three armed) carbon
        for a in range(len(X)):
            if s.el[a] == 'C' and len(s.nb[a]) == 3: q = X[s.nb[a]] - X[a]; n = np.cross(q[0] - q[1], q[2] - q[1]); n /= np.linalg.norm(n); s.nor[a] = n if abs(q[0] @ n) < .02 else 0

    def pollen(s, nt):
        if not hasattr(s, 'pg'): s.pg = s.L.micro_pollen(F(.11), nt)
        return s.pg
    def pose(s, t): return rot(np.radians(-10 + 5 * np.sin(t * .8)), np.radians(10 + 7 * np.sin(t * .6 + 1)), np.radians(17 + 3 * t))
    def hero(s, t):
        """The hero molecule: one bonded atom first, then its neighbours, nearest first. Every atom trembles about its place as warm atoms do (about 6 pm)."""
        A = np.array([mix(.27 if r < .16 else 0., 1., smooth(t, .30 + .9 * r, 1.75 + .75 * r)) for r in s.r]); A[10] = 1; n = np.arange(len(s.X))[:, None]; w = 5.2 + 3.0 * hs(n, np.arange(3)[None], 700); ph = 6.283 * hs(n, np.arange(3)[None], 701)
        X = s.X + np.where(s.el == 'H', .0075, .0045)[:, None] * np.sin(w * t + ph) * (n != 10); R = s.pose(t); Y = X @ R.T; kind = np.array([dict(C=0, O=1, H=2)[e] for e in s.el])
        at = np.c_[Y, kind, A, s.nor @ R.T].astype(np.float32); bo = [np.r_[(Y[a] + Y[b]) / 2, (Y[b] - Y[a]) / np.linalg.norm(Y[b] - Y[a]), (.05 if 'H' in (s.el[a], s.el[b]) else .24) * min(A[a], A[b])] for a, b in s.bonds]
        return np.ascontiguousarray(at), np.ascontiguousarray(np.array(bo, np.float32))

    def frame(s, f, w, h, nt=4, spp=32, hspp=8, shutter=.09, crop=None, v=False, gain=None):
        t = f / spec.FPS; p = Par(); W = lambda x: float(spec.W_small(x)) * 1e9; D_ = lambda x: W(x) / 2 / np.tan(np.radians(float(spec.hfov(x))) / 2); roll = lambda x: np.pi / 2 * float(smooth(x, 3.75, 7.5)); ox, oy, ow, oh = crop or (0, 0, w, h)
        p.w, p.h, p.spp, p.nt, p.seed, p.hspp, p.ox, p.oy, p.ow, p.oh = w, h, spp, nt, f, hspp, ox, oy, ow, oh; p.clean = 1 if spp >= 12 else 2; p.W, p.D, p.W1, p.D1, p.roll, p.roll1 = W(t), D_(t), W(t + 1 / 24), D_(t + 1 / 24), roll(t), roll(t + 1 / 24); p.shut = shutter; D = p.D
        # focus: the hero, then the layer that was just left behind, then the skin
        zc = [z for z, *_ in LAYERS]; lz = 0.; alphas = [Matter.layer_alpha(l, D) for l in range(len(LAYERS))]; aS = float(sm(.025, .34, np.array((D - Z_SKIN) / D)))
        mem = float(sm(35, 80, np.array(D))); z = lz * (1 - mem) + 36 * mem
        for l, a in enumerate(alphas): z = mix(z, LAYERS[l][0] - .25 * LAYERS[l][1], a)
        z = mix(z, Z_SKIN + (0 if D < 4000 else 2000 * float(sm(4e3, 3e4, np.array(D)))), aS); p.df = D - z; p.ap = float(curve(t, (0, .030), (1.4, .015), (2.2, .0062), (3.0, .0085), (3.5, .012), (4.3, .014), (5.2, .010), (5.75, .0035), (6.4, .0035), (7.2, .005), (9.5, .005)))
        # one key from the upper left, a wide soft sky. The light turns with the lens
        cr, sr = np.cos(p.roll), np.sin(p.roll); Lx, Ly, Lz = -.50, .55, float(curve(t, (0, .80), (5.6, .72), (6.6, .56), (7.6, .56), (8.6, .75))); k = np.array([Lx * cr + Ly * sr, -Lx * sr + Ly * cr, Lz]); p.keyDir = v3(k / np.linalg.norm(k))
        p.key = v3(np.array([1.0, .93, .88]) * float(curve(t, (0, 1.5), (2.6, 1.6), (4., 1.95), (5.4, 1.9), (6.2, 1.5)))); p.skyUp = v3(np.array([1.0, .90, .90]) * float(curve(t, (0, .95), (2.6, .9), (4., .72), (5.4, .75), (6.2, .95)))); p.skyMid = v3(np.array([.95, .62, .68]) * .62); p.skyLow = v3(np.array([.80, .30, .42]) * .42); p.keySoft = float(curve(t, (0, .22), (5.6, .22), (6.2, .32))); p.wrap = float(curve(t, (0, .35), (2.6, .30), (4., .18), (5.4, .20), (6., .15))); p.sem = float(curve(t, (5.6, .32), (6.8, .38), (7.7, .30), (8.6, .10), (9., 0))); p.fill = float(curve(t, (0, .5), (4., .5), (5.7, .28), (6.6, .30), (7.6, .40), (8.6, .35)))
        g = float(smooth(t, 1.2, 4.2)); wall = float(smooth(t, 4.2, 5.2)); fc, fe = mix(lin((112, 46, 70)), lin((176, 82, 112)), g), mix(lin((82, 36, 56)), lin((134, 54, 86)), g); p.fogC = v3(mix(fc, lin((206, 128, 146)), wall)); p.fogE = v3(mix(fe, lin((190, 112, 134)), wall))
        p.fog0 = D * float(curve(t, (0, 1.02), (4.3, 1.02), (4.8, .55), (5.6, .5), (5.9, 1.2))); p.fogL = D * float(curve(t, (0, .20), (1.2, .5), (2.2, 1.0), (3.2, 1.1), (4., .85), (4.8, .50), (5.7, .55))); p.aoR = min(.9 * D, float(curve(t, (0, .8), (3, 1.2), (4.2, 5), (5.2, 14), (5.7, 30)))); p.aoR = mix(p.aoR, .16 * max(D - Z_SKIN, 0), aS)
        p.nLay = len(LAYERS); p.layA = (F * 8)(*alphas); at, bo = s.hero(t); T0 = time.time(); INS = np.zeros(0, INST); SG = np.zeros(0, SEG)
        if D < 125 and .35 < t: INS = s.M.sap(t, D)
        hv = 1 - float(sm(9., 15., np.array(p.W)))   # from about 12 nm on the hero is one molecule among the others
        if hv < 1:
            X = s.X - s.X.mean(0); R = s.pose(t); INS = np.r_[INS, inst(R[None], (s.X.mean(0) @ R.T)[None], s.M.grid('PIG'), HERO, 5, min(1., 2 - 2 * hv))]
        if 34.6 < D < 260: INS = np.r_[INS, s.M.membrane(t, D)]
        if D > 94 and aS < .999: SG = s.M.wall(D, t)
        T1 = time.time(); q = HP(); q.W = p.W; q.grainK = min(1., 2 * hv); m = float(smooth(t, 1.0, 2.3)); q.cloud, q.surf = 1 - m, m; q.sig = mix(20., 26., m); q.t = t; q.q0 = -.62; q.noise = mix(.50, .55, m); q.amb = mix(.62, 1.2, m); q.bright = 1.25 if hv > 0 else 0.
        half = min(1.55, p.W * .58 + .16 * p.ap * 40); hh = min(1.25, p.W * .58 * h / w + .16 * p.ap * 40)
        bx = np.array([half, hh if p.roll == 0 else half, .62]); mn, mx = (at[:, :3].min(0) - .19), (at[:, :3].max(0) + .19); q.box0, q.box1 = v3(np.maximum(-bx, mn)), v3(np.minimum(bx, mx))
        late = float(smooth(t, 2.1, 3.5)); q.deep, q.rose, q.peach, q.cream = (v3(mix(lin(c), lin(e), late)) for c, e in (((146, 62, 142), (150, 26, 78)), ((238, 118, 172), (214, 62, 112)), ((255, 160, 162), (236, 92, 122)), ((255, 222, 208), (255, 158, 162))));  # with distance the pigment takes the red that it gives the petal
        q.npt = int(1.5e6 * (.5012 / p.W) ** 2 * (1 - float(smooth(t, 2.4, 3.6)))); q.ptK = 4.4 * (1 - .60 * m) * (1 - float(smooth(t, 2.4, 3.6)))
        # the skin, and a grain of cherry pollen that lies on it
        if t > 7.0:
            A = np.radians(-55.); pu, pv, a, b, c = 58., -38., 2.05, 1.9, .10; x, y = pu - 1.6, pv - .8; X, Y = x * np.cos(A) - y * np.sin(A), x * np.sin(A) + y * np.cos(A); g = max(s.L.micro_height(pu + i, pv + j, 6.2) for i in range(-9, 10, 3) for j in range(-6, 7, 3))
            k = max(0., t - 8.60) / .48; go, up = 300 * k ** 2.2, 46 * k ** 1.5                  # a breath of air takes the grain away before the blossom scene, which has none, begins
            if GRAIN and t < 9.2: INS = np.r_[INS, inst(rotm(np.array([a - .9 * k ** 1.6]), np.array([c + .5 * k ** 1.6]), np.array([b + 1.6 * k ** 1.6])), np.array([[(X + .16 * go) * 1e3, (Y - go) * 1e3, Z_SKIN + (g + 8.5 + up) * 1e3]]), s.pollen(nt), POLLEN, 20, 1., 1e3)]
        p.aS, p.zS, p.sx, p.sy = aS, Z_SKIN, 1.6, .8; p.vein = .65 * float(smooth(t, 8.2, 9.1)) / s.calm(t); p.relief = 6.2; p.skinPx = max(p.W * (D - Z_SKIN) / D / w, .02) if aS > 0 else 1.; p.skinC = v3(lin((247, 224, 231))); p.skinIn = v3(np.array([.008, .050, .026]) * float(curve(t, (8.3, 1.), (9.1, .34)))); p.back = v3(np.array([1.0, .86, .92]) * float(curve(t, (5.6, .16), (6.6, .24), (7.7, .42), (8.4, .48), (9.1, .16))))
        img, alb, nor, pts = np.zeros((4, oh, ow, 3), np.float32); hero = np.zeros((oh, ow, 4), np.float32); info = (ctypes.c_double * 8)(); P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        s.L.micro_render(ctypes.byref(p), ctypes.byref(q), P(at), len(at), P(bo), len(bo), P(INS), len(INS), P(SG), len(SG), s.mats, P(img), P(alb), P(nor), P(hero), P(pts), info); T2 = time.time(); has = len(INS) + len(SG) > 0 or aS > 0
        if has: a_, n_ = s.clean.aux(alb), s.clean.aux(nor, b'normal'); img = s.clean(img, a_, n_, True); del a_, n_
        if q.bright > 0: k = s.clean(np.repeat(hero[..., 3:], 3, 2))[..., :1]; hero = s.clean(hero[..., :3]); img = img * (1 - np.clip(k, 0, 1)) + hero + pts
        del alb, nor, hero, pts
        if v: print('  t %.2f W %.4g D %.4g | things %d bends %d | place %.1f tree %.1f skin %.1f hero %.1f light %.1f clean %.1f s' % (t, p.W, D, len(INS), len(SG), T1 - T0, *info[:4], time.time() - T2), flush=True)
        return s.finish(img, t, f, gain)

    @staticmethod
    def calm(t): return float(curve(t, (7.5, 1.), (8.3, .98), (8.7, .84), (9.0, .53), (9.5, .46)))
    def finish(s, img, t, f, gain=None):
        target = lin(curve(t, *MEAN)); lum = np.array([.2126, .7152, .0722]); m = img.reshape(-1, 3).mean(0, dtype=float); e = (target @ lum) / (m @ lum); col = float(smooth(t, 4.2, 6.0)) * .55 + .45 * float(smooth(t, 7.7, 8.8)); fresh = gain is None; s.gain = gain = e * ((target / m) / e) ** col if fresh else gain
        img = img * gain.astype(np.float32); k = s.calm(t)      # the relief calms down to what the blossom scene shows at the join
        if k < 1: mean = img.reshape(-1, 3).mean(0); d = (img @ lum.astype(np.float32) / float(mean @ lum) - 1)[..., None] * mean; img = mean + (d + (img - mean - d) * float(curve(t, (8.6, 1.), (9.05, .35)))) * k; del d
        def tone(x): a = .72; x = np.maximum(x, 0); return np.where(x < a, x, a + (1 - a) * (1 - np.exp(-(x - a) / (1 - a))))
        if fresh:                                      # the soft shoulder takes a little light away: give it back, so the mean is met exactly
            s.gain2 = np.ones(3)
            for _ in range(3): m = tone(img * s.gain2.astype(np.float32)).reshape(-1, 3).mean(0, dtype=float); e = (target @ lum) / (m @ lum); s.gain2 *= e * ((target / m) / e) ** col
        img = tone(img * s.gain2.astype(np.float32)); o = unlin(img); g = np.random.default_rng(f); o += (g.random(o.shape, np.float32) - g.random(o.shape, np.float32)) * .5
        return np.clip(o + .5, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--start', type=int, default=0); a.add_argument('--end', type=int, default=spec.fr(9.5)); a.add_argument('--step', type=int, default=1); a.add_argument('--list')
    a.add_argument('--size', default='640x360'); a.add_argument('--out', required=True); a.add_argument('--threads', type=int, default=4); a.add_argument('--quality', choices=['draft', 'final'], default='final'); a.add_argument('--spp', type=int, default=0); a.add_argument('--shutter', type=float, default=.10); a.add_argument("--crop"); a.add_argument("--hspp", type=int, default=0); a.add_argument('-v', action='store_true')
    a = a.parse_args(); w, h = map(int, a.size.lower().split('x')); os.makedirs(a.out, exist_ok=True); S = None; rays = lambda f: a.spp or (6 if a.quality == 'draft' else 24 if f >= 136 else 4 if w > 2500 else 8)      # matter is slow and gets fewer rays, the skin is quick and gets more
    for f in ([int(x) for x in a.list.split(',')] if a.list else range(a.start, a.end, a.step)):
        fn = os.path.join(a.out, '%05d.png' % f)
        if os.path.exists(fn): continue
        spp = rays(f); S = S or Scene(a.threads); t0 = time.time(); crop = gain = None
        if a.crop: q = [float(x) for x in a.crop.split(',')]; crop = (int(q[0] * w), int(q[1] * h), int(q[2] * w), int(q[3] * h)); S.frame(f, 256, 144, a.threads, 6, 2); gain = S.gain    # the light of the whole frame decides
        im = S.frame(f, w, h, a.threads, spp, (a.hspp or (5 if a.quality == "final" else 2)), a.shutter, crop, a.v, gain); t1 = time.time()
        tmp = fn + '.%d.tmp' % os.getpid(); Image.fromarray(im).save(tmp, 'PNG', compress_level=4); os.replace(tmp, fn)
        if a.v: print('%05d %.1f s, mean %s' % (f, t1 - t0, im.reshape(-1, 3).mean(0).round(1)), flush=True)
    if a.v: import resource; print('peak memory %.2f GB' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576))
