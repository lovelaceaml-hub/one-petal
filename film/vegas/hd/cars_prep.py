"""Turns six downloaded car models (CC BY 4.0, listed in data/assets.csv) into plain unmarked cars for the lot: textures, badges, text and plates are left out,
only a colour per face stays. python cars_prep.py FOLDER_WITH_GLB -> data/cars.npz. Not needed for rendering, data/cars.npz is in the checkout."""
import glob, os, sys
import numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__))
PAINT, GLASS, PART, LAMP, CHROME = range(5)
# length in metres, material name -> class, objects or materials left out, extra turn so the nose points to +x
CARS = dict(
    suv=('2866efdf', 4.45, dict(dust_body=PAINT, dust_glass=GLASS, dust_glass_rim=PART, dust_headlights=LAMP), (), 1),
    sedan=('d4c035d5', 4.98, dict(lambert7SG=PAINT, lambert3SG=GLASS), (), 0),
    sedan80=('e2678da9', 4.95, dict(Bodycolor=PAINT, UCB_GLASS_CLEAN=GLASS, Riverside88_lights=LAMP), ('Numberplates', 'GENERIC_BADGES'), 1),
    sedan83=('eea27638', 4.60, dict(body=PAINT, glass=GLASS, headlights=LAMP, headlights_glass=LAMP), (), 1),
    crew=('ca196284', 5.05, dict(body=PAINT, doorshut=PAINT, glass=GLASS, headlights=LAMP, headlights_glass=LAMP, chrome=CHROME, chrome_0=CHROME, krm_lgtbdy_chrome=CHROME), ('Material_539',), 1),
    pickup=('6c48c94b', 5.05, dict(body=PAINT, UCB_GLASS_CLEAN=GLASS, Riverside88_lights=LAMP), ('Numberplates',), 1))
def image(m):
    if m.node_tree is None: return None, (.5, .5, .5)
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']; c = b[0].inputs['Base Color'] if b else None; seen = [c.links[0].from_node] if c and c.is_linked else []
    while seen:
        n = seen.pop()
        if n.type == 'TEX_IMAGE' and n.image: a = np.empty(n.image.size[0]*n.image.size[1]*4, 'f4'); n.image.pixels.foreach_get(a); return a.reshape(n.image.size[1], n.image.size[0], 4), None
        seen += [l.from_node for i in n.inputs for l in i.links]
    return None, tuple(c.default_value[:3]) if c else (.5, .5, .5)
def one(name, folder):
    key, L, cls, drop, turn = CARS[name]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glob.glob(os.path.join(folder, key+'*', '*.glb'))[0]); dg = bpy.context.evaluated_depsgraph_get(); Vs, Ts, Cs, Ks, n0 = [], [], [], [], 0; cache = {}
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; info = []
    for o in obs:
        me = o.data; me.calc_loop_triangles(); V = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get('co', V); M = np.array(o.matrix_world); V = V.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; T = np.empty(len(me.loop_triangles)*3, 'i4'); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
        if np.linalg.det(M[:3, :3]) < 0: T = T[:, ::-1]
        info.append((o, V, T))
    if name == 'sedan': info = [q for q in info if q[0].name.replace('defaultMaterial', '') not in ('', '.001', '.002', '.003', '.004', '.025', '.031', '.042')]      # sign, push bar, plates, badges
    allv = np.concatenate([v for _, v, _ in info]); lo, hi = allv.min(0), allv.max(0); ax = 0 if hi[0]-lo[0] > hi[1]-lo[1] else 1; k = L/(hi[ax]-lo[ax]); c = (lo+hi)/2; c[2] = lo[2]
    for o, V, T in info:
        me = o.data; W = (V-c)*k; W = W if ax == 0 else np.stack([W[:, 1], -W[:, 0], W[:, 2]], 1)
        if turn: W[:, :2] *= -1
        uv = None
        if me.uv_layers: uv = np.empty(len(me.loops)*2, 'f4'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        lt = np.empty(len(T)*3, 'i4'); me.loop_triangles.foreach_get('loops', lt); lt = lt.reshape(-1, 3); mi = np.empty(len(T), 'i4'); me.loop_triangles.foreach_get('material_index', mi)
        for j, m in enumerate(me.materials):
            s = mi == j
            if m is None or not s.any(): continue
            base = m.name.split('.')[0]
            if any(d in base for d in drop): continue
            if m.name not in cache: cache[m.name] = image(m)
            im, flat = cache[m.name]; kk = np.full(s.sum(), cls.get(base, PART)); 
            if im is not None and uv is not None: q = uv[lt[s]].mean(1); col = im[(np.floor(q[:, 1]*im.shape[0]).astype(int)) % im.shape[0], (np.floor(q[:, 0]*im.shape[1]).astype(int)) % im.shape[1]]; al = col[:, 3]; col = col[:, :3]
            else: col = np.tile(np.array(flat, 'f4'), (s.sum(), 1)); al = np.ones(s.sum())
            if name == 'sedan':
                z = W[T[s]].mean(1); sat = col.max(1)-col.min(1)
                if base == 'lambert3SG': kk = np.where((sat > .25) | (col.min(1) > .8), LAMP, GLASS)
                if base == 'lambert7SG': kk = np.where((sat > .25) & (col[:, 1] > col[:, 2]+.2), PAINT, PART)
            u, f = np.unique(T[s], return_inverse=True); Vs.append(W[u]); Ts.append(f.reshape(-1, 3)+n0); n0 += len(u); Cs.append(col); Ks.append(kk)
            if '-v' in sys.argv: print(name, o.name, m.name, 'x %.2f %.2f y %.2f %.2f z %.2f %.2f' % tuple(np.stack([W[u].min(0), W[u].max(0)]).T.ravel()), col.mean(0).round(2))
    V = np.concatenate(Vs); T = np.concatenate(Ts); C = np.concatenate(Cs); K = np.concatenate(Ks)
    q = np.round(V/4e-4).astype(int); u, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); T = inv.ravel()[T]; V = V[i]; ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, C, K = T[ok], C[ok], K[ok]; _, one_ = np.unique(np.sort(T, 1), axis=0, return_index=True); one_.sort(); T, C, K = T[one_], C[one_], K[one_]
    print(name, len(V), len(T), 'size', (V.max(0)-V.min(0)).round(2), np.bincount(K, minlength=5)); return V, T, C, K
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('-')]; out = {}
    for n in CARS: V, T, C, K = one(n, a[0]); out.update({n+'_v': np.round(V*8000).astype('i2'), n+'_t': T.astype('u4' if len(V) > 65535 else 'u2'), n+'_c': (np.clip(C, 0, 1)*255).astype('u1'), n+'_k': K.astype('u1')})
    np.savez_compressed(os.path.join(HERE, '..', 'data', 'cars.npz'), **out)
