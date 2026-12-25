"""Shared helpers for the Great Wall and Giza builders: paths, manifest writer, camera export, placement of copies."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(HERE, '../..'))
CACHE = os.environ.get('WG_CACHE', os.path.join(HERE, 'cache')); ASSETS = os.path.abspath(os.path.join(HERE, '../../assets')); os.makedirs(CACHE, exist_ok=True)
R = 50000.
def bend(x, y, h):
    a = np.asarray(y, float)/R; b = np.asarray(x, float)/R; q = R+np.asarray(h, float); return np.stack([q*np.sin(b), q*np.cos(b)*np.sin(a), q*np.cos(b)*np.cos(a)-R], -1)
class Scene:
    """Collects arrays, writes them next to a manifest the tracer reads."""
    def __init__(s, name): s.name = name; s.dir = os.path.join(CACHE, name); os.makedirs(s.dir, exist_ok=True); s.L = []; s.k = 0; s.stats = {}
    def arr(s, a, tag): f = '%s.npy' % tag; q = os.path.join(s.dir, f); np.save(q+'.tmp.npy', np.ascontiguousarray(a)); os.replace(q+'.tmp.npy', q); return f
    def tex(s, name, path, kind): s.L.append('tex %s %s %s' % (name, path, kind))
    def mat(s, name, *v): s.L.append('mat %s %s' % (name, ' '.join(map(str, v))))
    def mesh(s, name, V, F, C, mat, smooth=False, bent=False):
        if not bent: V = bend(V[:, 0], V[:, 1], V[:, 2])
        s.L.append('mesh %s %s %s %s %s %s' % (name, s.arr(V.astype(np.float32), name+'_v'), s.arr(F.astype(np.int32), name+'_f'), s.arr(C.astype(np.uint8), name+'_c'), mat, 's' if smooth else 'f')); s.stats[name] = len(F)
    def terrain(s, name, x0, y0, d, H, mat, W, T, wx0, wy0, wd): s.L.append('terrain %s %g %g %g %g %s %s %s %s %g %g %g' % (name, x0, y0, d, d, s.arr(H.astype(np.float32), name+'_h'), mat, s.arr(W.astype(np.uint8), name+'_w'), s.arr(T.astype(np.uint8), name+'_t'), wx0, wy0, wd)); s.stats[name] = H.size
    def proto(s, name, parts):
        q = []
        for i, (V, F, C, mat, sm) in enumerate(parts): t = 'p_%s_%d' % (name, i); q += [s.arr(V.astype(np.float32), t+'_v'), s.arr(F.astype(np.int32), t+'_f'), s.arr(C.astype(np.uint8), t+'_c'), mat, 's' if sm else 'f']
        s.L.append('proto %s %d %s' % (name, len(parts), ' '.join(q))); s.stats['proto '+name] = sum(len(p[1]) for p in parts)
    def inst(s, name, tag, pos, yaw, scale, tint=None, tilt=None, raw=None):
        """pos in flat coordinates (n,3), yaw radians, scale (n,) or (n,3), tilt (n,2) lean in x and y; raw: ready 3x3 matrices (n,3,3) with columns = axes"""
        n = len(pos); 
        if n == 0: return
        X = np.empty((n, 12), np.float32); sc = np.broadcast_to(np.asarray(scale, float).reshape(n if np.ndim(scale) else 1, -1), (n, 3)) if np.ndim(scale) else np.full((n, 3), float(scale))
        if raw is None:
            c, q = np.cos(yaw), np.sin(yaw); z = np.zeros(n); o = np.ones(n); A = np.stack([np.stack([c, q, z], -1), np.stack([-q, c, z], -1), np.stack([z, z, o], -1)], 1)   # rows = axes
            if tilt is not None: up = np.c_[tilt, o]; up /= np.linalg.norm(up, axis=1)[:, None]; a = A[:, 0]-up*(A[:, 0]*up).sum(1)[:, None]; a /= np.linalg.norm(a, axis=1)[:, None]; A = np.stack([a, np.cross(up, a), up], 1)
        else: A = np.swapaxes(raw, 1, 2)
        a = pos[:, 1]/R; b = pos[:, 0]/R; sa, ca, sb, cb = np.sin(a), np.cos(a), np.sin(b), np.cos(b)      # local east, north, up on the stand-in globe
        E = np.stack([cb, -sb*sa, -sb*ca], -1); N = np.stack([0*a, ca, -sa], -1); U = np.stack([sb, cb*sa, cb*ca], -1); B = np.stack([E, N, U], 1)
        A = np.einsum('nij,njk->nik', A, B)*sc[:, :, None]; X[:, :9] = A.reshape(n, 9); X[:, 9:] = bend(pos[:, 0], pos[:, 1], pos[:, 2]); T = np.full((n, 4), 128, np.uint8)
        if tint is not None: T[:, :3] = np.clip(np.sqrt(np.clip(tint, 0, 3.9))*128, 0, 255)
        s.L.append('inst %s %s %s' % (name, s.arr(X, tag+'_x'), s.arr(T, tag+'_t'))); s.stats['inst '+tag] = n
    def save_part(s, n):
        import json; json.dump([s.L, s.stats], open(os.path.join(s.dir, n+'.json'), 'w'))
    def load_part(s, n):
        import json; L, st = json.load(open(os.path.join(s.dir, n+'.json'))); s.L += L; s.stats.update(st)
    def write(s): f = os.path.join(s.dir, 'scene.txt'); open(f, 'w').write('\n'.join(s.L)+'\n'); return f
def camera_rows(t):
    """Position and axes (right, up, back) in the wall frame, whose origin is the ground point below the camera at 22.7 s."""
    import path as P
    p, Q, h = P.camera(t); M = P.A_WALL; return (p+P.ORG)@M.T-np.array([0, 0, P.R]), Q@M.T, h
def cam_text(t, shutter, n=5):
    return ''.join('cam '+' '.join('%.7g' % v for v in np.r_[o, Q.ravel()])+'\n' for o, Q, _ in (camera_rows(q) for q in np.linspace(t-shutter/2, t+shutter/2, n)))
def srgb8(rgb):
    """linear 0..1 to 8 bit sRGB with an alpha channel"""
    c = np.clip(np.asarray(rgb, float), 0, 1); q = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055); q = np.round(q*255).astype(np.uint8); return np.c_[q, np.full(len(q), 255, np.uint8)] if q.shape[-1] == 3 else q
