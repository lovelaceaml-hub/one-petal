"""Shared helpers of the Paris, ocean, canyon and desert scenes: folders, manifest writer, camera export. Everything is flat coordinates (right, forward, up) in one ground frame, bent round the stand-in globe on writing."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(HERE, '../..'))
CACHE = os.environ.get('PC_CACHE', os.path.join(HERE, 'cache')); ASSETS = os.path.abspath(os.path.join(HERE, '../../assets/paris_canyon')); DATA = os.path.join(HERE, 'data'); os.makedirs(CACHE, exist_ok=True)
R = 50000.
def bend(x, y, h):
    a = np.asarray(y, float)/R; b = np.asarray(x, float)/R; q = R+np.asarray(h, float); return np.stack([q*np.sin(b), q*np.cos(b)*np.sin(a), q*np.cos(b)*np.cos(a)-R], -1)
def lin(c): c = np.asarray(c, float)/255; return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
def srgb8(rgb, a=255):
    """linear 0..1 to 8 bit sRGB plus an id or strength channel a (0..255)"""
    c = np.clip(np.asarray(rgb, float), 0, 1); q = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055); q = np.round(q*255).astype(np.uint8); return np.c_[q, np.broadcast_to(np.asarray(a), len(q)).astype(np.uint8)]
class Mesh:
    """Triangles with colour, id and surface metres. add(V (n,3), F, C (n,3) linear, Q (n,3) or None, id)"""
    def __init__(s): s.V, s.F, s.C, s.Q, s.n = [], [], [], [], 0
    def add(s, V, F, C, Q=None, a=255):
        V = np.asarray(V, np.float64).reshape(-1, 3); n = len(V)
        if not n: return
        C = np.broadcast_to(np.asarray(C, float), (n, 3)); s.V.append(V.astype(np.float32)); s.F.append((np.asarray(F).reshape(-1, 3)+s.n).astype(np.int32)); s.C.append(srgb8(C, a)); s.Q.append(np.zeros((n, 3), np.float32) if Q is None else np.asarray(Q, np.float32).reshape(-1, 3)); s.n += n
    def quads(s, P, C, Q=None, a=255):
        """P (n,4,3) corners in order; C (n,3) or (3,) or (n,4,3); Q (n,4,3); a scalar or (n,)"""
        P = np.asarray(P, float).reshape(-1, 4, 3); n = len(P)
        if not n: return
        C = np.asarray(C, float); C = np.broadcast_to(C[:, None] if C.ndim == 2 else C, (n, 4, 3)).reshape(-1, 3); a = np.repeat(np.broadcast_to(np.asarray(a), n), 4); i = np.arange(n)[:, None]*4; s.add(P.reshape(-1, 3), np.concatenate([i+[0, 1, 2], i+[0, 2, 3]]), C, Q, a)
    def get(s): return np.concatenate(s.V), np.concatenate(s.F), np.concatenate(s.C), np.concatenate(s.Q)
class Scene:
    def __init__(s, name): s.name = name; s.dir = os.path.join(CACHE, name); os.makedirs(s.dir, exist_ok=True); s.L = []; s.stats = {}
    def arr(s, a, tag): q = os.path.join(s.dir, tag+'.npy'); np.save(q+'.tmp.npy', np.ascontiguousarray(a)); os.replace(q+'.tmp.npy', q); return tag+'.npy'
    def line(s, *v): s.L.append(' '.join(map(str, v)))
    def mat(s, name, *v): s.line('mat', name, *v)
    def tex(s, name, path, kind='srgb'): s.line('tex', name, path, kind)
    def mesh(s, name, m, mat, smooth=False, bent=False):
        V, F, C, Q = m.get() if isinstance(m, Mesh) else m; V = V.astype(np.float64)
        if not bent: V = bend(V[:, 0], V[:, 1], V[:, 2])
        s.line('meshq', name, s.arr(V.astype(np.float32), name+'_v'), s.arr(F.astype(np.int32), name+'_f'), s.arr(C, name+'_c'), s.arr(Q.astype(np.float32), name+'_q'), mat, 's' if smooth else 'f'); s.stats[name] = len(F)
    def terrain(s, name, x0, y0, d, H, mat, W, T, wx0, wy0, wd): s.line('terrain', name, '%.9g %.9g %.9g %.9g' % (x0, y0, d, d), s.arr(H.astype(np.float32), name+'_h'), mat, s.arr(W.astype(np.uint8), name+'_w'), s.arr(T.astype(np.uint8), name+'_t'), '%.9g %.9g %.9g' % (wx0, wy0, wd)); s.stats[name] = H.size
    def proto(s, name, parts):
        """parts: list of (Mesh, material, smooth)"""
        q = []
        for i, (m, mat, sm) in enumerate(parts): V, F, C, Q = m.get(); t = 'p_%s_%d' % (name, i); q += [s.arr(V.astype(np.float32), t+'_v'), s.arr(F.astype(np.int32), t+'_f'), s.arr(C, t+'_c'), s.arr(Q.astype(np.float32), t+'_q'), mat, 's' if sm else 'f']; s.stats['proto '+name] = s.stats.get('proto '+name, 0)+len(F)
        s.line('proto', name, len(parts), *q)
    def inst(s, name, tag, pos, yaw=0., scale=1., tint=None, raw=None):
        """pos (n,3) flat; scale number, (n,) or (n,3); raw (n,3,3) rows = axes in local east, north, up"""
        pos = np.asarray(pos, float).reshape(-1, 3); n = len(pos)
        if n == 0: return
        sc = np.asarray(scale, float); sc = np.broadcast_to(sc[:, None] if sc.ndim == 1 else sc, (n, 3)); X = np.empty((n, 12), np.float32)
        if raw is None: yaw = np.broadcast_to(yaw, n); c, q, z, o = np.cos(yaw), np.sin(yaw), np.zeros(n), np.ones(n); A = np.stack([np.stack([c, q, z], -1), np.stack([-q, c, z], -1), np.stack([z, z, o], -1)], 1)
        else: A = raw
        a = pos[:, 1]/R; b = pos[:, 0]/R; sa, ca, sb, cb = np.sin(a), np.cos(a), np.sin(b), np.cos(b); B = np.stack([np.stack([cb, -sb*sa, -sb*ca], -1), np.stack([0*a, ca, -sa], -1), np.stack([sb, cb*sa, cb*ca], -1)], 1)
        X[:, :9] = (np.einsum('nij,njk->nik', A, B)*sc[:, :, None]).reshape(n, 9); X[:, 9:] = bend(pos[:, 0], pos[:, 1], pos[:, 2]); T = np.full((n, 4), 128, np.uint8)
        if tint is not None: T[:, :3] = np.clip(np.sqrt(np.clip(tint, 0, 3.9))*128, 0, 255)
        s.line('inst', name, s.arr(X, tag+'_x'), s.arr(T, tag+'_t')); s.stats['inst '+tag] = n
    def save(s, part): json.dump([s.L, s.stats], open(os.path.join(s.dir, 'part_%s.json' % part), 'w'))
def join(name, parts):
    """Writes scene.txt from the saved parts, materials and textures once"""
    d = os.path.join(CACHE, name); L, seen = [], set()
    for p in parts:
        for l in json.load(open(os.path.join(d, 'part_%s.json' % p)))[0]:
            w = l.split()
            if w[0] in ('tex', 'mat'):
                if (w[0], w[1]) in seen: continue
                seen.add((w[0], w[1]))
            L.append(l)
    f = os.path.join(d, 'scene.txt'); open(f+'.tmp', 'w').write('\n'.join(L)+'\n'); os.replace(f+'.tmp', f); return f
def camera_rows(t, M):
    import path as P
    p, Q, h = P.camera(t); return (p+P.ORG)@M.T-np.array([0, 0, P.R]), Q@M.T, h
def cam_text(t, sh, M, n=7): return '\n'.join('cam '+' '.join('%.8g' % v for v in np.r_[o, Q.ravel()]) for o, Q, _ in (camera_rows(q, M) for q in np.linspace(t-sh/2, t+sh/2, n)))
