"""Shared helpers for the temple scene: a mesh collector, walls made of separate slabs, materials.
Building space: the foot of the middle of the curved front is 0,0,0. +x is the viewer's right (compass 298), +y goes into the building (compass 208), z up, metres."""
import bpy, math, os, sys, numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
from common import NT, mat
DATA = os.path.join(HERE, 'data')
ASSETS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'temple')
EAST, NORTH = np.array([-.883, -.469]), np.array([.469, -.883])      # compass directions in building space


def norm(a):
    a = np.asarray(a, float); return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)


class Mesh:
    """Collects quads and triangles with a material number, a colour and a uv for each corner point."""
    def __init__(s, mats):
        s.names = list(mats); s.V = []; s.F = []; s.M = []; s.C = []; s.U = []; s.S = []; s.n = 0

    def add(s, V, F, m, col=(1, 1, 1), uv=None, smooth=False):
        V = np.asarray(V, np.float64).reshape(-1, 3); F = np.asarray(F, np.int64)
        if F.shape[1] == 3: F = np.concatenate([F, np.full((len(F), 1), -1)], 1)
        k = F >= 0; s.F.append(np.where(k, F + s.n, -1)); s.n += len(V); s.V.append(V)
        s.M.append(np.full(len(F), s.names.index(m) if isinstance(m, str) else m, np.int32) if np.ndim(m) == 0 else np.asarray(m, np.int32))
        c = np.asarray(col, float); s.C.append(np.broadcast_to(c, (len(V), 3)).astype(np.float32))
        s.U.append(np.zeros((len(V), 2), np.float32) if uv is None else np.asarray(uv, np.float32).reshape(-1, 2)); s.S.append(np.full(len(F), smooth, bool))

    def box(s, a, b, m, col=(1, 1, 1)):
        (x0, y0, z0), (x1, y1, z1) = a, b
        s.add([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], BOXF, m, col)

    def beam(s, p, q, w, h, m, col=(1, 1, 1), up=(0, 0, 1)):
        """A straight bar from p to q, w wide and h high."""
        p, q = np.asarray(p, float), np.asarray(q, float); d = norm(q - p); u = np.cross(d, up)
        if np.linalg.norm(u) < 1e-6: u = np.cross(d, (1, 0, 0))
        u = norm(u) * w / 2; v = norm(np.cross(u, d)) * h / 2
        s.add([p - u - v, p + u - v, p + u + v, p - u + v, q - u - v, q + u - v, q + u + v, q - u + v], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m, col)

    def tube(s, P, R, m, k=8, col=(1, 1, 1), cap=False):
        P = np.asarray(P, float); n = len(P); R = np.broadcast_to(np.asarray(R, float), (n,)); T = norm(np.gradient(P, axis=0)); h = np.array([.21, .33, .92]) if abs(T.mean(0)[2]) < .85 else np.array([.93, .2, .3])
        A = norm(np.cross(T, h)); B = np.cross(T, A); a = np.arange(k) * 2 * math.pi / k
        V = P[:, None] + R[:, None, None] * (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]); i = np.arange(n - 1)[:, None] * k; j = np.arange(k)[None]; q = (j + 1) % k
        F = np.stack([i + j, i + k + j, i + k + q, i + q], -1).reshape(-1, 4)
        c = np.asarray(col, float); c = np.repeat(c, k, 0) if c.ndim == 2 else c
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; uv = np.stack([np.broadcast_to(np.abs(np.arange(k) / k * 2 - 1) * R[:, None] * 3.1, (n, k)), np.broadcast_to(L[:, None], (n, k))], -1)
        s.add(V.reshape(-1, 3), F, m, c, uv, True)
        if cap: V2 = np.concatenate([V[-1], [P[-1]]]); s.add(V2, [(k, (x + 1) % k, x) for x in range(k)], m, c if np.ndim(c) == 1 else c[-1])

    def extrude(s, prof, path, frame, m, col=(1, 1, 1), closed=True):
        """Profile points (a outward, b up) carried along the path. frame(i) gives the outward direction."""
        prof = np.asarray(prof, float); path = np.asarray(path, float); n, k = len(path), len(prof); O = np.asarray([frame(i) for i in range(n)], float)
        V = path[:, None] + O[:, None] * prof[None, :, :1] + np.array([0, 0, 1.]) * prof[None, :, 1:]; i = np.arange(n - 1)[:, None] * k; j = np.arange(k if closed else k - 1)[None]; q = (j + 1) % k
        s.add(V.reshape(-1, 3), np.stack([i + j, i + k + j, i + k + q, i + q], -1).reshape(-1, 4), m, np.repeat(col, k, 0) if np.ndim(col) == 2 else col)
        if closed:
            for e in (0, n - 1): c = V[e].mean(0); s.add(np.concatenate([V[e], [c]]), [(k, (x + 1) % k, x) if e else (k, x, (x + 1) % k) for x in range(k)], m, col if np.ndim(col) == 1 else col[e])

    def slabs(s, O, U, V, us, vs, m, gap=.01, thick=.03, col=None, back=None, skip=None, tilt=0., rng=None, bevel=0.):
        """A wall of separate slabs in the plane O + u U + v V. The outside is U x V. Joints are real gaps with a dark ground behind."""
        O, U, V = (np.asarray(q, float) for q in (O, U, V)); N = norm(np.cross(U, V)); us, vs = np.asarray(us, float), np.asarray(vs, float); g = gap / 2; Q = []; C = []; W = []
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                if skip and skip((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2): continue
                a, b, c, d = us[i] + g, us[i + 1] - g, vs[j] + g, vs[j + 1] - g; e = np.zeros(4) if rng is None else rng.normal(0, tilt, 1) + np.array([-1, 1, 1, -1]) * rng.normal(0, tilt) + np.array([-1, -1, 1, 1]) * rng.normal(0, tilt)
                p = np.array([O + U * x + V * y + N * h for (x, y), h in zip(((a, c), (b, c), (b, d), (a, d)), e)]); Q.append(np.concatenate([p, p - N * thick])); k = np.ones(3) if col is None else np.asarray(col(i, j), float); C.append(np.tile(k, (8, 1))); W.append([(a, c), (b, c), (b, d), (a, d)] * 2)
        if not Q: return
        n = len(Q); F = (np.array([(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])[None] + np.arange(n)[:, None, None] * 8).reshape(-1, 4); s.add(np.concatenate(Q), F, m, np.concatenate(C), np.concatenate(W))
        if back:
            for i in range(len(us) - 1): # a dark ground behind the joints, column by column so that openings stay open
                for j in range(len(vs) - 1):
                    if skip and skip((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2): continue
                    s.add([O + U * x + V * y - N * thick * .8 for x, y in ((us[i], vs[j]), (us[i + 1], vs[j]), (us[i + 1], vs[j + 1]), (us[i], vs[j + 1]))], [(0, 1, 2, 3)], back)

    def build(s, name, M, col=None):
        V = np.concatenate(s.V); F = np.concatenate(s.F); L = F >= 0; cnt = L.sum(1); st = np.concatenate([[0], np.cumsum(cnt)[:-1]]); idx = F[L]
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(idx)); me.loops.foreach_set('vertex_index', idx.astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', st.astype(np.int32))
        for n in s.names: me.materials.append(M[n])
        me.polygons.foreach_set('material_index', np.concatenate(s.M)); me.polygons.foreach_set('use_smooth', np.concatenate(s.S)); u = me.uv_layers.new(name='UVMap'); u.uv.foreach_set('vector', np.concatenate(s.U)[idx].ravel())
        ca = me.attributes.new('Col', 'FLOAT_COLOR', 'POINT'); C = np.concatenate(s.C); ca.data.foreach_set('color', np.c_[C, np.ones(len(C), np.float32)].astype(np.float32).ravel()); me.update(calc_edges=True); me.validate(verbose=False)
        if col is None: return me
        o = bpy.data.objects.new(name, me); col.objects.link(o); return o


BOXF = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def instances(col, name, coll, P, rot, scale):
    """Many copies of a collection member, one empty each would cost memory: geometry nodes place them on a point cloud instead.
    coll: a collection whose objects are the variants. P (n,3), rot (n,3) euler, scale (n,) or (n,3), variant chosen by the attribute 'pick'."""
    raise NotImplementedError


def scatter(col, name, variants, P, eul, scale, pick):
    """Copies of the meshes in `variants` at the points P. eul: rotation, scale: one number or three each, pick: which variant."""
    c = bpy.data.collections.new(name + '_set')
    for i, me in enumerate(variants): o = bpy.data.objects.new('%s_%02d' % (name, i), me); c.objects.link(o)
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co', np.asarray(P, np.float32).ravel())
    scale = np.asarray(scale, np.float32); scale = np.repeat(scale[:, None], 3, 1) if scale.ndim == 1 else scale
    for nm, ty, arr in (('eul', 'FLOAT_VECTOR', eul), ('scl', 'FLOAT_VECTOR', scale)): a = me.attributes.new(nm, ty, 'POINT'); a.data.foreach_set('vector', np.asarray(arr, np.float32).ravel())
    a = me.attributes.new('pick', 'INT', 'POINT'); a.data.foreach_set('value', np.asarray(pick, np.int32)); me.update()
    o = bpy.data.objects.new(name, me); col.objects.link(o); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links; i_, o_ = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = c; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    ip = N.new('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value = True; mp = N.new('GeometryNodeMeshToPoints')

    def named(n, t): q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = t; q.inputs['Name'].default_value = n; return next(x for x in q.outputs if x.enabled and x.name == 'Attribute')
    L.new(i_.outputs[0], mp.inputs['Mesh']); L.new(mp.outputs[0], ip.inputs['Points']); L.new(ci.outputs[0], ip.inputs['Instance']); L.new(named('pick', 'INT'), ip.inputs['Instance Index']); e = N.new('FunctionNodeEulerToRotation'); L.new(named('eul', 'FLOAT_VECTOR'), e.inputs[0]); L.new(e.outputs[0], ip.inputs['Rotation']); L.new(named('scl', 'FLOAT_VECTOR'), ip.inputs['Scale']); L.new(ip.outputs[0], o_.inputs[0])
    m = o.modifiers.new('scatter', 'NODES'); m.node_group = g; return o


# ---------------------------------------------------------------- materials
def img(fn, data=False):
    i = bpy.data.images.load(os.path.join(ASSETS, fn), check_existing=True); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i


class T2(NT):
    """The little node writer of the scene, with a few more words."""
    def pos(s): return s.new('ShaderNodeNewGeometry').outputs['Position']
    def obj(s): return s.new('ShaderNodeTexCoord').outputs['Object']
    def uv(s): n = s.n.new('ShaderNodeUVMap'); n.uv_map = 'UVMap'; return n.outputs[0]
    def col(s): n = s.n.new('ShaderNodeAttribute'); n.attribute_name = 'Col'; return n.outputs['Color']
    def noise(s, vec, scale, detail=3., rough=.55): n = s.new('ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough); s.l.new(vec, n.inputs['Vector']); return n.outputs[0]
    def scale(s, vec, k): n = s.n.new('ShaderNodeVectorMath'); n.operation = 'MULTIPLY'; s.l.new(vec, n.inputs[0]); n.inputs[1].default_value = k; return n.outputs[0]
    def xyz(s, vec): return s.new('ShaderNodeSeparateXYZ', i0=vec).outputs
    def tex(s, fn, vec, data=False, proj=None):
        n = s.n.new('ShaderNodeTexImage'); n.image = img(fn, data)
        if proj: n.projection = 'BOX'; n.projection_blend = proj
        s.l.new(vec, n.inputs[0]); return n.outputs[0]
    def mul(s, a, b, f=1.): return s.mixc(f, a, b, 'MULTIPLY')
    def grey(s, v): return s.new('ShaderNodeCombineColor', i0=v, i1=v, i2=v).outputs[0]
    def span(s, v, a, b, lo, hi): n = s.n.new('ShaderNodeMapRange'); s.l.new(v, n.inputs[0]); n.inputs[1].default_value, n.inputs[2].default_value, n.inputs[3].default_value, n.inputs[4].default_value = a, b, lo, hi; return n.outputs[0]
    def bump(s, h, dist, strength=1.): b = s.new('ShaderNodeBump', Distance=dist, Strength=strength); s.l.new(h, b.inputs['Height']); return b.outputs[0]
    def out(s): return s.n['Material Output'].inputs[0]
    def bsdf(s): return s.n['Principled BSDF']


def solid(name, rgb, rough=.6, spec=.4, metal=0., vary=.08, scale=.7, streak=0., bump=0., attr=True):
    """Paint, metal or stone in one tone with the small unevenness of a real surface. streak: rain marks that run down."""
    m = mat(name); t = T2(m); b = t.bsdf(); p = t.obj(); c = t.mul(t.col(), (*rgb, 1)[:3]) if attr else rgb
    n = t.noise(p, scale, 4., .6); k = t.span(n, .3, .7, 1 - vary, 1 + vary); c = t.mul(c, t.grey(k))
    if streak: w = t.noise(t.scale(p, (3.1, 3.1, .22)), 1., 5., .65); c = t.mul(c, t.grey(t.span(w, .52, .78, 1., 1 - streak)))
    t.l.new(c, b.inputs['Base Color']); t.l.new(t.span(n, .3, .7, max(rough - .07, .02), rough + .07), b.inputs['Roughness']); b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    if bump: t.l.new(t.bump(t.noise(p, 30., 3.), bump), b.inputs['Normal'])
    return m


def glass(name, through, tint, r0, dirt=.02, rough=.018):
    """Coated facade glass: a mirror that grows toward grazing angles, tinted sight into the rooms, a trace of dust."""
    m = mat(name); t = T2(m); t.n.remove(t.bsdf()); lw = t.new('ShaderNodeLayerWeight', Blend=.5); f = lw.outputs[1]                    # facing: 0 straight on, 1 grazing
    s5 = t.math('POWER', f, 4.2); F = t.math('ADD', r0, t.math('MULTIPLY', s5, 1 - r0)); c = t.col()
    tr = t.new('ShaderNodeBsdfTransparent', i0=t.mul(c, through)); g = t.new('ShaderNodeBsdfGlossy', i0=t.mixc(t.smooth(f, .35, .95), t.mul(c, tint), (1., 1., 1.)), Roughness=rough); d = t.new('ShaderNodeBsdfDiffuse', i0=(.42, .45, .47, 1))
    a = t.new('ShaderNodeMixShader', i0=F); t.l.new(tr.outputs[0], a.inputs[1]); t.l.new(g.outputs[0], a.inputs[2]); n = t.noise(t.scale(t.obj(), (1.4, 1.4, .35)), 1., 5., .7); w = t.new('ShaderNodeMixShader', i0=t.span(n, .35, .8, dirt * .3, dirt * 2.2)); t.l.new(a.outputs[0], w.inputs[1]); t.l.new(d.outputs[0], w.inputs[2])
    t.l.new(w.outputs[0], t.out()); return m


def glow(name, rgb, e):
    m = mat(name); t = T2(m); q = t.new('ShaderNodeEmission', i0=(*rgb, 1), i1=e); t.l.new(q.outputs[0], t.out()); return m


def granite(name, a, b, dark, rough=.35, grain=55., spec=.45, slab=.10, stain=.10):
    """Polished or flamed granite: grains of three colours, a slow drift inside each slab, a tone for each slab from the vertex colour."""
    m = mat(name); t = T2(m); bs = t.bsdf(); p = t.obj(); v = t.new('ShaderNodeTexVoronoi', Scale=grain); t.l.new(p, v.inputs['Vector']); g = t.new('ShaderNodeSeparateColor', i0=v.outputs['Color']).outputs[0]
    c = t.mixc(t.smooth(g, .25, .75), a, b); c = t.mixc(t.smooth(g, .86, .94), c, dark); big = t.noise(p, .9, 5., .62); c = t.mul(c, t.grey(t.span(big, .3, .7, 1 - slab, 1 + slab))); c = t.mul(c, t.col()); w = t.noise(t.scale(p, (2.3, 2.3, .18)), 1., 5., .7); c = t.mul(c, t.grey(t.span(w, .5, .8, 1., 1 - stain)))
    t.l.new(c, bs.inputs['Base Color']); t.l.new(t.span(big, .3, .7, rough - .06, rough + .08), bs.inputs['Roughness']); bs.inputs['Specular IOR Level'].default_value = spec; return m
