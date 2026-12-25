#!/usr/bin/env python3
"""One Petal, part "micro" (0 to 9.5 s): one atom of the petal's pigment, out to the petal skin.
render.py --start F0 --end F1 --step K --size 640x360 --out DIR [--threads 4]"""
import argparse, ctypes, json, os, subprocess, sys, time
import numpy as np
from PIL import Image
os.environ.setdefault('OMP_WAIT_POLICY', 'passive')   # sleep, do not spin, when the cores are shared
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec
smooth, mix = spec.smooth, spec.mix


def lib():
    src, so = os.path.join(HERE, 'micro.cpp'), os.path.join(HERE, 'build', 'libmicro.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        os.makedirs(os.path.dirname(so), exist_ok=True)
        tmp = f'{so}.{os.getpid()}'
        subprocess.check_call(['g++', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', tmp, src])
        os.replace(tmp, so)
    return ctypes.CDLL(so)


F, I = ctypes.c_float, ctypes.c_int
class Par(ctypes.Structure):
    _pack_ = 4
    _fields_ = [(n, I) for n in ('w', 'h', 'ss', 'nt')] + [(n, F) for n in (
        't', 'W', 'D', 'roll', 'df', 'ap', 'heroAmp', 'heroSig', 'sapFade', 'fogL', 'contrast', 'vein', 'normTo', 'zoomRate', 'rollRate', 'noiseAmp', 'zMem', 'zSurf')] + [
        ('nRope', I), ('zRope', F * 8), ('aRope', F * 8), ('bgC', F * 3), ('bgE', F * 3), ('glow', F * 3), ('petal', F * 3), ('near', F * 3), ('expT', F), ('expK', F), ('zTop', F), ('seed', I)]


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# heights above the hero atom, nanometres
Z_SAP_TOP, Z_MEM, Z_SKIN = 30., 34., 900.
ROPES = [(62., 126), (97., 112), (150., 128), (235., 114), (365., 130), (560., 118)]   # height, angle in degrees on screen at the end


def molecule():
    m = json.load(open(os.path.join(HERE, 'molecule_posed.json')))          # made by pose_molecule.py from the science data
    return m['elements'], np.array(m['xyz'], float)


def rot(ax, ay, az):
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


class Scene:
    def __init__(s):
        s.L = lib()
        s.el, s.X = molecule()
        s.r = np.linalg.norm(s.X, axis=1)
        s.sig = np.array([dict(C=.046, O=.044, H=.028)[e] for e in s.el]); s.amp = np.array([dict(C=1., O=1.12, H=.26)[e] for e in s.el])
        Y = s.X - s.X.mean(0); s.at = np.c_[Y, s.sig * .95, s.amp * .95][[i for i, e in enumerate(s.el) if e != 'H']].astype(np.float32)
        P = s.at[:, :3].astype(float); idx = [0]                                    # ten well spread stand in points
        for _ in range(9): idx.append(int(np.argmax(np.min(((P[:, None] - P[idx]) ** 2).sum(2), 1))))
        c = P[idx]
        for _ in range(8):
            k = np.argmin(((P[:, None] - c) ** 2).sum(2), 1); c = np.array([P[k == j].mean(0) for j in range(10)])
        n = np.array([(k == j).sum() for j in range(10)]); sg = .105
        s.clu = np.c_[c, np.full(10, sg), n * .95 * (.0435 / sg) ** 2].astype(np.float32)
        assert s.L.micro_par_size() == ctypes.sizeof(Par)

    def hero(s, t):
        """The hero molecule: one cloud first, then its neighbours, nearest first."""
        breath = np.sin(2 * np.pi * t / spec.BAR - .6)
        k = mix(1.24, .90, smooth(t, .8, 2.8)) * (1 + .035 * breath * (1 - smooth(t, 2.5, 3.6)))
        A = np.array([smooth(t, .30 + .9 * r, 1.85 + .75 * r) for r in s.r]); A[10] = 1
        R = rot(np.radians(-10 + 5 * np.sin(t * .8)), np.radians(10 + 7 * np.sin(t * .6 + 1)), np.radians(17 + 3 * t))
        a = s.amp * A; a[10] = mix(1.25, 1., smooth(t, .8, 2.6))
        return np.c_[s.X @ R.T, s.sig * k, a].astype(np.float32)

    def par(s, t, w, h, nt, ss, f):
        W = float(spec.W_small(t)) * 1e9; tan = np.tan(np.radians(float(spec.hfov(t))) / 2); D = W / 2 / tan
        W1 = float(spec.W_small(t + 1 / spec.FPS)) * 1e9
        roll = lambda x: np.pi / 2 * float(smooth(x, 3.75, 7.5))
        p = Par(); p.w, p.h, p.ss, p.nt = w, h, ss, nt
        p.t, p.W, p.D, p.roll = t, W, D, roll(t)
        # focus: the hero, then always the layer just left behind, then the petal skin
        near = mix(1., .42, float(smooth(t, 3.95, 4.55))); skin = max(0., 1 - Z_SKIN / D); p.df = D * (max(near, skin) if t < 6.6 else skin)
        p.ap = mix(.030, .026, float(smooth(t, 0, 4)))
        p.heroAmp = (1 + .06 * np.sin(2 * np.pi * t / spec.BAR)); p.heroSig = 1
        p.sapFade = .85 * float(smooth(t, 1.7, 3.3)); p.fogL = mix(9., 42., float(smooth(t, 2.6, 4.2)))
        p.contrast = float(mix(1., .17, smooth(t, 7.5, 9.0)) * mix(1, .6, smooth(t, 9.0, 9.5))); p.vein = float(smooth(t, 8.2, 9.1)); p.normTo = float(smooth(t, 7.9, 8.8))
        p.zoomRate = np.log(W1 / W); p.rollRate = roll(t + 1 / spec.FPS) - roll(t); p.noiseAmp = mix(.13, .05, float(smooth(t, 1, 3)))
        p.zMem, p.zSurf, p.zTop, p.seed = Z_MEM, Z_SKIN, Z_SAP_TOP, f
        Y = lambda c: float(lin(c) @ (.2126, .7152, .0722)); e = lambda a, b: float(smooth(t, a, b))   # one steady brightness curve while layers pass
        p.expT = mix(mix(mix(Y((198, 108, 132)), Y((224, 177, 181)), e(4.10, 4.58)), Y((221, 178, 185)), e(4.7, 5.7)), Y((228, 187, 200)), e(5.6, 6.3)); p.expK = .88 * e(4.1, 4.35) * (1 - e(6.2, 6.6))
        p.nRope = len(ROPES); p.zRope = (F * 8)(*[z for z, _ in ROPES]); p.aRope = (F * 8)(*[np.radians(a) for _, a in ROPES])
        g = float(smooth(t, 1.2, 4.2))
        p.bgC = (F * 3)(*mix(lin((92, 36, 56)), lin((198, 112, 138)), g)); p.bgE = (F * 3)(*mix(lin((52, 20, 36)), lin((158, 78, 106)), g))
        p.glow = (F * 3)(*lin(spec.C['glow'])); p.petal = (F * 3)(*lin(spec.C['petal'])); p.near = (F * 3)(*mix(lin((237, 203, 213)), lin(spec.C['petal']), float(smooth(t, 6.7, 8.8))))
        return p

    def frame(s, f, w, h, nt=4, ss=2):
        t = f / spec.FPS; g = int(np.ceil(w * .0125)) * 2; W, HH = w + 2 * g, h + 2 * g; p = s.par(t, W, HH, nt, ss, f)   # g: a guard band, so the motion smear has real picture past the edge
        p.W *= W / w; p.ap *= w / W; H = np.ascontiguousarray(s.hero(t)); out = np.empty((HH, W, 3), np.uint8); m = (ctypes.c_double * 3)()
        P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        s.L.micro_render(ctypes.byref(p), P(H), len(H), P(s.at), len(s.at), P(s.clu), len(s.clu), P(out), m)
        out = out[g:g + h, g:g + w]; return out, out.reshape(-1, 3).mean(0)


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--start', type=int, default=0); a.add_argument('--end', type=int, default=spec.fr(9.5)); a.add_argument('--step', type=int, default=1)
    a.add_argument('--size', default='640x360'); a.add_argument('--out', required=True); a.add_argument('--threads', type=int, default=4); a.add_argument('--ss', type=int, default=2); a.add_argument('-v', action='store_true')
    a = a.parse_args(); w, h = map(int, a.size.lower().split('x')); os.makedirs(a.out, exist_ok=True); S = Scene()
    for f in range(a.start, a.end, a.step):
        fn = os.path.join(a.out, '%05d.png' % f)
        if os.path.exists(fn): continue
        t0 = time.time(); im, m = S.frame(f, w, h, a.threads, a.ss); t1 = time.time()
        tmp = fn + '.%d.tmp' % os.getpid(); Image.fromarray(im).save(tmp, 'PNG', compress_level=4); os.replace(tmp, fn)
        if a.v: print('%05d t=%.2f %.2fs mean %.0f %.0f %.0f' % (f, f / spec.FPS, t1 - t0, *m), flush=True)
