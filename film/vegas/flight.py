"""One Petal, the flight across the valley, 33.4 to 41.8 s. Called by render.py.
python flight.py --start F0 --end F1 --step K --size 640x360 --out DIR      F are global frame numbers at 24 fps, F1 exclusive."""
import warnings; warnings.simplefilter("ignore")
import argparse, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--start', type=int, default=None); ap.add_argument('--end', type=int, default=None); ap.add_argument('--step', type=int, default=1); ap.add_argument('--size', default='640x360'); ap.add_argument('--out', required=True)
ap.add_argument('--threads', type=int, default=0); ap.add_argument('--spp', type=int, default=8); ap.add_argument('--force', action='store_true'); ap.add_argument('--debug', action='store_true')
a = ap.parse_args(); NT = a.threads or os.cpu_count(); os.environ['NUMBA_NUM_THREADS'] = str(NT)
import spec, path as P, lights as LT, church, city
from PIL import Image
from scipy.ndimage import gaussian_filter
smooth, mix = spec.smooth, spec.mix; W, H = map(int, a.size.split('x')); FPS = spec.FPS; shut = lambda t: .4-.18*float(smooth(t, 53.4, 54.0))+.28*float(smooth(t, 54.15, 54.5)); US = W/640
fr = spec.frames('vegas'); F0 = fr.start if a.start is None else max(a.start, fr.start); F1 = fr.stop if a.end is None else min(a.end, fr.stop)
os.makedirs(a.out, exist_ok=True); todo = [f for f in range(F0, F1, a.step) if a.force or not os.path.exists(os.path.join(a.out, '%05d.png' % f))]
if not todo: print('nothing to do'); sys.exit()
lin = lambda c: np.where(np.asarray(c, float)/255 <= .04045, np.asarray(c, float)/255/12.92, ((np.asarray(c, float)/255+.055)/1.055)**2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x*12.92, 1.055*x**(1/2.4)-.055)
def tone(x):
    f = lambda v: np.where(v < .8, v, .8+.2*(1-np.exp(-(np.maximum(v, .8)-.8)/.35)))
    m = np.maximum(x.max(-1, keepdims=True), 1e-6); return .55*x*(f(m)/m)+.45*f(x)
FOG = 15000.; HAZE = lin((58, 48, 56))
# ---- brightness over time: ambient light, city lights, warm church light, visible sky ----
def amb(t): return float(mix(.075, .76, smooth(t, 40.7, 44.5))*mix(1., .82, smooth(t, 45.4, 49.0))*(1-smooth(t, 52.7, 54.35))+.012*smooth(t, 53, 54.3))
def fullk(t): return float(smooth(t, 41.4, 42.8)) if t < 45 else 1.      # 0: flat daylight, 1: traced daylight
def cityg(t): return float(mix(.05, 1., smooth(t, 33.85, 34.5)))
def warm(t): return float(smooth(t, 45.5, 48.5))
def sky(az, el, t):
    """Linear sky colour. az, el in degrees. In flight it is the join sky: dusk_top at the frame top, dusk_low in a thin band at the horizon."""
    k = float(smooth(t, 41.0, 44.6)); A = .5+.5*np.cos(np.radians(az-292)); a_ = np.clip((A-.52)/.36, 0, 1); a_ = (a_*a_*(3-2*a_))[..., None]
    e = np.maximum(el, 0)[..., None]; top, low = lin(spec.C['dusk_top']), lin(spec.C['dusk_low'])
    w = np.exp(-(e/3.3)**1.15); s1 = top*(1-.35*np.clip((e-18)/60, 0, 1))+(mix(lin((120, 106, 126)), low, a_)-top)*w
    hi, md, lo = lin((37, 52, 98)), lin((84, 99, 146)), mix(lin((150, 134, 152)), low, a_); u = np.clip(e/30, 0, 1); s2 = mix(md, hi, u**.8)*(1-.4*np.clip((e-26)/60, 0, 1)); s2 = s2+(lo-s2)*np.exp(-(e/7.)**1.2)
    c = mix(s1, s2, k)*(1-.93*float(smooth(t, 52.6, 53.8)))
    c = c+np.array([.085, .046, .022])*np.exp(-((((az-321+180) % 360)-180)/15.)**2-(np.maximum(el, 0)/1.5)**2)[..., None]*(1-float(smooth(t, 35.0, 37.5)))
    # far mountains round the valley, faded in once the join is over
    x = np.radians(az); m = .75+.42*np.sin(3*x+1)+.28*np.sin(7*x+.4)+.16*np.sin(17*x)+.08*np.sin(41*x+1.3); m = np.maximum(m, .12)*(1.35-.5*np.cos(np.radians(az-270+180)))*.72
    g = 1/(1+np.exp(np.clip(-(m-el)/.05, -40, 40))); g = (g*float(smooth(t, 34.0, 35.0)))[..., None]; return c*(1-g)+g*mix(HAZE*.42, c, .03)
def rays(c, W, H):
    R, U, F = P.basis(c); fx = .5/np.tan(np.radians(c['hfov']/2)); x = ((np.arange(W)+.5)/W-.5)/fx; y = -((np.arange(H)+.5)/H-.5-c['s'])/(fx*W/H)
    d = F+x[None, :, None]*R+y[:, None, None]*U; d /= np.linalg.norm(d, axis=-1, keepdims=True); return np.degrees(np.arctan2(d[..., 0], d[..., 1])) % 360, np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1)))
def camrow(c, W, H): R, U, F = P.basis(c); f = .5/np.tan(np.radians(c['hfov']/2))*W; return np.array([c['pos'], R, U, F, [f, f, c['s']]])
# ---- stars: few, even, tiny, fixed in the sky ----
_r = np.random.default_rng(11); _s = []
while len(_s) < 46:
    q = (_r.uniform(-34, 34), _r.uniform(9, 34))
    if all(math.hypot((q[0]-b[0])*.9, q[1]-b[1]) > 5.0 for b in _s) or _r.random() < .0004: _s.append(q)
STARS = np.array([(np.sin(np.radians(x))*np.cos(np.radians(y))*9e5+church.EX, np.cos(np.radians(x))*np.cos(np.radians(y))*9e5, np.sin(np.radians(y))*9e5, .92, .95, 1., _r.uniform(.6, 1.)) for x, y in _s])
# ---- Blender scene ----
import bpy
from mathutils import Matrix
t0 = time.time()
CITY = city.OUT if os.path.exists(city.OUT) else os.path.join(HERE, 'data', 'city.npz')
if not os.path.exists(CITY): city.main()
D = np.load(CITY); LAMPS = D['L'].astype('f8'); HG = D['hg']; TMP = '/dev/shm/vegas_%d' % os.getpid()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
PG = bpy.data.node_groups.new('Params', 'ShaderNodeTree'); VAL = {}
go = PG.nodes.new('NodeGroupOutput')
for n in ('amb', 'city', 'warm', 'full', 'sheen'):
    PG.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocketFloat'); v = PG.nodes.new('ShaderNodeValue'); VAL[n] = v; PG.links.new(v.outputs[0], go.inputs[n])
FL = bpy.data.node_groups.new('FlatLight', 'ShaderNodeTree'); FL.interface.new_socket('light', in_out='OUTPUT', socket_type='NodeSocketVector')
def _flat():
    # daylight on a face from its direction and height alone, no rays: used for the fast flight over the city
    N = FL.nodes; Lk = FL.links.new; ge = N.new('ShaderNodeNewGeometry'); nz = N.new('ShaderNodeSeparateXYZ'); Lk(ge.outputs['Normal'], nz.inputs[0]); pz = N.new('ShaderNodeSeparateXYZ'); Lk(ge.outputs['Position'], pz.inputs[0])
    def mr(v, a_, b, c, d): q = N.new('ShaderNodeMapRange'); q.clamp = True; Lk(v, q.inputs[0]); [setattr(q.inputs[i+1], 'default_value', x) for i, x in enumerate((a_, b, c, d))]; return q.outputs[0]
    def sc_(vec, k): q = N.new('ShaderNodeVectorMath'); q.operation = 'SCALE'; (Lk(vec, q.inputs[0]) if hasattr(vec, 'is_output') else setattr(q.inputs[0], 'default_value', vec)); Lk(k, q.inputs['Scale']); return q.outputs[0]
    dw = N.new('ShaderNodeVectorMath'); dw.operation = 'DOT_PRODUCT'; Lk(ge.outputs['Normal'], dw.inputs[0]); dw.inputs[1].default_value = (-.95, .28, .1)
    ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; Lk(sc_((.80, .90, 1.16), mr(nz.outputs[2], 0, 1, .42, .90)), ad.inputs[0]); Lk(sc_((.42, .19, .04), mr(dw.outputs['Value'], 0, 1, 0, 1)), ad.inputs[1])
    pg = N.new('ShaderNodeGroup'); pg.node_tree = PG; m_ = N.new('ShaderNodeMath'); m_.operation = 'MULTIPLY'; Lk(mr(pz.outputs[2], 0, 14, .72, 1.), m_.inputs[0]); Lk(pg.outputs['amb'], m_.inputs[1]); g_ = N.new('NodeGroupOutput'); Lk(sc_(ad.outputs[0], m_.outputs[0]), g_.inputs[0])
_flat()
class Mat:
    """Tiny helper to write shader maths."""
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.par = s.nt.nodes.new('ShaderNodeGroup'); s.par.node_tree = PG
    def n(s, k, **kw):
        q = s.nt.nodes.new(k)
        for a_, b in kw.items(): setattr(q, a_, b)
        return q
    def put(s, sock, v): s.nt.links.new(v, sock) if hasattr(v, 'is_output') else setattr(sock, 'default_value', v)
    def mth(s, op, *v):
        q = s.n('ShaderNodeMath', operation=op)
        for i, x in enumerate(v): s.put(q.inputs[i], x)
        return q.outputs[0]
    def attr(s, name, out='Fac'): return s.n('ShaderNodeAttribute', attribute_name=name).outputs[out]
    def mixc(s, f, x, y, bt='MIX'):
        q = s.n('ShaderNodeMix', data_type='RGBA', blend_type=bt); s.put(q.inputs[0], f); s.put(q.inputs[6], x); s.put(q.inputs[7], y); return q.outputs[2]
    def noise(s, scale, detail=2., vec=None):
        q = s.n('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = detail; s.put(q.inputs['Vector'], vec or s.n('ShaderNodeNewGeometry').outputs['Position']); return q.outputs[0]
    def done(s, base, emit=None, power=1., rough=.9, spec_=.2, bump=None, metal=0., fog=True):
        b = s.n('ShaderNodeBsdfPrincipled') if hasattr(rough, 'is_output') or rough < .85 or bump is not None else s.n('ShaderNodeBsdfDiffuse')
        s.put(b.inputs[0], base)
        if b.bl_idname.endswith('Principled'): s.put(b.inputs['Roughness'], rough); s.put(b.inputs['Specular IOR Level'], spec_)
        if bump is not None: q = s.n('ShaderNodeBump'); q.inputs['Strength'].default_value = bump[1]; q.inputs['Distance'].default_value = bump[2]; s.put(q.inputs['Height'], bump[0]); s.nt.links.new(q.outputs[0], b.inputs['Normal'])
        fl = s.n('ShaderNodeGroup'); fl.node_tree = FL; vm = s.n('ShaderNodeVectorMath', operation='MULTIPLY'); s.put(vm.inputs[0], base if hasattr(base, 'is_output') else tuple(base)[:3]); s.nt.links.new(fl.outputs[0], vm.inputs[1])
        fe = s.n('ShaderNodeEmission'); s.nt.links.new(vm.outputs[0], fe.inputs[0]); mx = s.n('ShaderNodeMixShader'); s.nt.links.new(s.par.outputs['full'], mx.inputs[0]); s.nt.links.new(fe.outputs[0], mx.inputs[1]); s.nt.links.new(b.outputs[0], mx.inputs[2]); sh = mx.outputs[0]
        if emit is not None: e = s.n('ShaderNodeEmission'); s.put(e.inputs[0], emit); s.put(e.inputs[1], power); q = s.n('ShaderNodeAddShader'); s.nt.links.new(sh, q.inputs[0]); s.nt.links.new(e.outputs[0], q.inputs[1]); sh = q.outputs[0]
        if fog:
            d = s.n('ShaderNodeCameraData').outputs['View Distance']; k = s.mth('SUBTRACT', 1., s.mth('EXPONENT', s.mth('DIVIDE', s.mth('MINIMUM', s.mth('SUBTRACT', 900., d), 0.), FOG))); k = s.mth('MULTIPLY', k, s.n('ShaderNodeLightPath').outputs['Is Camera Ray'])
            e = s.n('ShaderNodeEmission'); e.inputs[0].default_value = (*HAZE, 1); q = s.n('ShaderNodeMixShader'); s.nt.links.new(k, q.inputs[0]); s.nt.links.new(sh, q.inputs[1]); s.nt.links.new(e.outputs[0], q.inputs[2]); sh = q.outputs[0]
        o = s.n('ShaderNodeOutputMaterial'); s.nt.links.new(sh, o.inputs[0]); s.m.cycles.emission_sampling = 'NONE'; return s.m
def fmesh(name, V, Lp, T, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(Lp)); me.loops.foreach_set('vertex_index', Lp); me.polygons.add(len(T)); st = np.concatenate([[0], np.cumsum(T)[:-1]]).astype('i4')
    me.polygons.foreach_set('loop_start', st); me.update(calc_edges=True); me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o); return me, o
def fattr(me, name, typ, v): at = me.attributes.new(name, typ, 'FACE'); at.data.foreach_set('color' if 'COLOR' in typ else 'value', np.asarray(v, 'f4').ravel())
def image(name, arr, alpha=False):
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, float_buffer=True, is_data=True); q = np.ones((h, w, 4), 'f4'); q[..., :3] = arr if arr.ndim == 3 else arr[..., None]; im.pixels.foreach_set(q[::-1].ravel()); im.pack(); return im
WARM = (*lin((255, 196, 120)), 1)
def mat_building():
    m = Mat('building'); uv = m.n('ShaderNodeSeparateXYZ'); m.nt.links.new(m.n('ShaderNodeUVMap', uv_map='UV').outputs[0], uv.inputs[0]); lit, bid = m.attr('lit'), m.attr('bid'); d = m.n('ShaderNodeCameraData').outputs['View Distance']
    cu, cv = m.mth('DIVIDE', uv.outputs[0], 4.6), m.mth('DIVIDE', uv.outputs[1], 3.7); fu, fv = m.mth('FRACT', cu), m.mth('FRACT', cv)
    cell = m.n('ShaderNodeCombineXYZ'); m.put(cell.inputs[0], m.mth('FLOOR', cu)); m.put(cell.inputs[1], m.mth('FLOOR', cv)); m.put(cell.inputs[2], m.mth('MULTIPLY', bid, 917.))
    wn = m.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); m.nt.links.new(cell.outputs[0], wn.inputs['Vector']); on = m.mth('LESS_THAN', wn.outputs[0], lit); sp = m.n('ShaderNodeSeparateColor'); m.nt.links.new(wn.outputs[1], sp.inputs[0])
    win = m.mth('MULTIPLY', m.mth('LESS_THAN', m.mth('ABSOLUTE', m.mth('SUBTRACT', fu, .5)), .36), m.mth('LESS_THAN', m.mth('ABSOLUTE', m.mth('SUBTRACT', fv, .52)), .30))
    pat = m.mth('MULTIPLY', m.mth('MULTIPLY', on, win), m.mth('ADD', .5, m.mth('MULTIPLY', sp.outputs[1], 1.0))); mean = m.mth('MULTIPLY', lit, .26)
    far = m.mth('MINIMUM', m.mth('MAXIMUM', m.mth('DIVIDE', m.mth('SUBTRACT', d, 500.), 1300.), 0.), 1.); e = m.mth('ADD', m.mth('MULTIPLY', pat, m.mth('SUBTRACT', 1., far)), m.mth('MULTIPLY', mean, far))
    foot = m.mth('MULTIPLY', m.mth('EXPONENT', m.mth('DIVIDE', uv.outputs[1], -11.)), m.mth('MULTIPLY', m.mth('GREATER_THAN', lit, .09), m.mth('MULTIPLY', lit, .7)))      # light washing up from the ground
    tint = m.mixc(m.mth('MULTIPLY', sp.outputs[0], 1.), (*lin((255, 178, 96)), 1), (*lin((255, 226, 178)), 1)); tint = m.mixc(far, tint, (*lin((255, 203, 140)), 1))
    hg = m.attr('hgt'); tall = m.mth('GREATER_THAN', hg, 45.); r2 = m.mth('FRACT', m.mth('MULTIPLY', bid, 13.7)); crown = m.mth('MULTIPLY', m.mth('MULTIPLY', m.mth('GREATER_THAN', uv.outputs[1], m.mth('SUBTRACT', hg, 6.5)), tall), m.mth('LESS_THAN', r2, .6)); crown = m.mth('MULTIPLY', crown, m.mth('GREATER_THAN', lit, .001))
    acc = m.mixc(m.mth('LESS_THAN', r2, .13), (*lin((255, 214, 150)), 1), (*lin((206, 184, 250)), 1)); acc = m.mixc(m.mth('LESS_THAN', r2, .05), acc, (*lin((255, 178, 190)), 1)); tint = m.mixc(crown, tint, acc); e = m.mth('ADD', e, m.mth('MULTIPLY', crown, .42))
    return m.done(m.attr('col', 'Color'), tint, m.mth('MULTIPLY', m.mth('ADD', m.mth('MULTIPLY', e, 1.5), foot), m.par.outputs['city']))
def ground_uv(m, g, im):
    x0, y0, x1, y1 = g[:4]; p = m.n('ShaderNodeNewGeometry').outputs['Position']; q = m.n('ShaderNodeMapping', vector_type='POINT'); q.inputs['Location'].default_value = (-x0/(x1-x0), -y0/(y1-y0), 0); q.inputs['Scale'].default_value = (1/(x1-x0), 1/(y1-y0), 1); m.nt.links.new(p, q.inputs[0])
    t = m.n('ShaderNodeTexImage', extension='EXTEND'); t.image = im; m.nt.links.new(q.outputs[0], t.inputs[0]); return t.outputs[0]
def grid_plane(name, x0, y0, x1, y1, z, mat): me = bpy.data.meshes.new(name); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o)
def build():
    lamps = church.build(bpy, church_mats(), col)
    me, _ = fmesh('city', D['bV'], D['bL'], D['bT'], mat_building()); uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', D['bUV'].ravel()); fattr(me, 'col', 'FLOAT_COLOR', D['bC']); fattr(me, 'lit', 'FLOAT', D['bLit']); fattr(me, 'bid', 'FLOAT', D['bId']); fattr(me, 'hgt', 'FLOAT', D['bH'])
    m = Mat('plants'); me, _ = fmesh('plants', D['pV'], D['pL'], D['pT'], m.done(m.attr('col', 'Color'))); fattr(me, 'col', 'FLOAT_COLOR', D['pC'])
    st = (*lin(spec.C['street']), 1)
    m = Mat('ground'); al = ground_uv(m, city.G1, image('g1', lin(D['g1'].astype('f4')).astype('f4'))); gl = ground_uv(m, city.G1, image('g1e', D['g1e'].astype('f4'))); grid_plane('ground', *city.G1[:2], *city.G1[2:4], -.06, m.done(al, st, m.mth('MULTIPLY', m.mth('MULTIPLY', gl, .075), m.par.outputs['city'])))
    m = Mat('desert'); grid_plane('desert', -70000, -70000, 70000, 70000, -1.2, m.done((*lin((70, 60, 52)), 1), st, m.mth('MULTIPLY', m.par.outputs['city'], .006)))
    m = Mat('lot'); al = ground_uv(m, city.G2, image('g2', lin(D['g2'].astype('f4')).astype('f4'))); gl = ground_uv(m, city.G2, image('g2e', D['g2e'].astype('f4')))
    d = m.n('ShaderNodeCameraData').outputs['View Distance']; n1 = m.noise(1.1, 3.); n2 = m.noise(95., 2.); near = m.mth('EXPONENT', m.mth('DIVIDE', d, -30.)); k = m.mth('ADD', .80, m.mth('ADD', m.mth('MULTIPLY', n1, .4), m.mth('MULTIPLY', near, m.mth('MULTIPLY', m.mth('SUBTRACT', n2, .5), .9))))
    q = m.n('ShaderNodeVectorMath', operation='SCALE'); m.nt.links.new(al, q.inputs[0]); m.nt.links.new(k, q.inputs['Scale']); grid_plane('lot', *city.G2[:2], *city.G2[2:4], 0., m.done(q.outputs[0], st, m.mth('MULTIPLY', m.mth('MULTIPLY', gl, .075), m.par.outputs['city']), rough=m.mth('SUBTRACT', .60, m.mth('MULTIPLY', m.par.outputs['sheen'], .24)), spec_=m.mth('ADD', .10, m.mth('MULTIPLY', m.par.outputs['sheen'], .40))))
    # ridge
    h = math.radians(P.RIDGE_HEAD); f = np.array([math.sin(h), math.cos(h)]); r = np.array([math.cos(h), -math.sin(h)]); A = np.concatenate([np.linspace(-3000, -400, 40), np.linspace(-380, 380, 60), np.linspace(400, 800, 22)]); Bq = np.linspace(-5900, 5900, 240); aa, bb = np.meshgrid(A, Bq)
    X = P.CREST[0]+aa*f[0]+bb*r[0]; Y = P.CREST[1]+aa*f[1]+bb*r[1]; Z = city.ridge(X, Y); Z = np.where(Z < 1., -8., Z); na, nb_ = len(A), len(Bq); i = np.arange((nb_-1)*(na-1)); u = i//(na-1)*na+i % (na-1); m = Mat('ridge')
    me, _ = fmesh('ridge', np.stack([X, Y, Z], -1).reshape(-1, 3).astype('f4'), np.stack([u, u+1, u+na+1, u+na], 1).ravel().astype('i4'), np.full(len(i), 4, 'i4'), m.done((.035, .030, .030, 1), fog=False)); me.polygons.foreach_set('use_smooth', np.ones(len(i), bool))
    # the tall observation tower, a plain dark outline
    V, Lp, T = [], [], []; k = 12; prof = [(16, 0), (9.5, 60), (6.8, 150), (6.2, 232), (13, 243), (20, 252), (21, 262), (17, 272), (9, 282), (4, 292), (1.6, 300), (1.0, 345)]
    for r_, z in prof: V += [(7503+r_*math.cos(i*2*math.pi/k), 270+r_*math.sin(i*2*math.pi/k), z) for i in range(k)]
    for j in range(len(prof)-1):
        for i in range(k): Lp += [j*k+i, j*k+(i+1) % k, (j+1)*k+(i+1) % k, (j+1)*k+i]; T.append(4)
    m = Mat('needle'); fmesh('needle', np.array(V, 'f4'), np.array(Lp, 'i4'), np.array(T, 'i4'), m.done((.06, .06, .07, 1)))
    # daylight that is left: a soft painted dome
    eh, ew = 64, 128; v, u = np.meshgrid((np.arange(eh)+.5)/eh, (np.arange(ew)+.5)/ew, indexing='ij'); el = (0.5-v)*180; th = -(u-.5)*2*np.pi; az = 90-np.degrees(th); g = (.5+.5*np.cos(np.radians(az-285)))[..., None]; e = np.clip(el, 0, 90)[..., None]
    env = mix(np.array([.86, .90, 1.10]), np.array([.72, .86, 1.28]), np.clip(e/45, 0, 1))+np.array([1.25, .55, .10])*g**4*np.exp(-e/11); env = np.where(el[..., None] < 0, .25*np.array([1., .9, .8]), env)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; q = nt.nodes.new('ShaderNodeTexEnvironment'); q.image = image('env', env.astype('f4')); bg = [n for n in nt.nodes if n.type == 'BACKGROUND'][0]; nt.links.new(q.outputs[0], bg.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 128
    im = nt.nodes.new('ShaderNodeTexImage'); im.extension = 'EXTEND'; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Window'], im.inputs[0]); b2 = nt.nodes.new('ShaderNodeBackground'); nt.links.new(im.outputs[0], b2.inputs[0]); mx = nt.nodes.new('ShaderNodeMixShader'); lp = nt.nodes.new('ShaderNodeLightPath'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0].inputs[0])
    return lamps, bg, im
def church_mats():
    M = {}
    def simple(k, c, **kw): m = Mat(k); M[k] = m.done((*lin(c), 1), **kw)
    m = Mat('wall'); b = m.noise(26., 3.); M['wall'] = m.done(m.mixc(m.noise(1.3, 3.), (*lin((176, 174, 172)), 1), (*lin((196, 194, 190)), 1)), rough=.88, spec_=.15, bump=(b, .55, .02))
    simple('trim', (196, 194, 190)); simple('roof', (186, 186, 182)); simple('walk', (166, 160, 150)); simple('yellow', (214, 176, 40)); simple('white', (188, 188, 184)); simple('slat', (188, 188, 186)); simple('hole', (30, 32, 36))
    m = Mat('tile'); M['tile'] = m.done(m.mixc(m.noise(3.2, 2.), (*lin((150, 78, 58)), 1), (*lin((196, 110, 82)), 1)))
    simple('frame', (26, 25, 27), rough=.5); simple('letter', (14, 17, 34), rough=.6)
    for k, pw in (('glass', 1.0), ('glass2', .13)):
        m = Mat(k); z = m.n('ShaderNodeSeparateXYZ'); m.nt.links.new(m.n('ShaderNodeNewGeometry').outputs['Position'], z.inputs[0]); s = m.mth('ADD', .55, m.mth('MULTIPLY', m.mth('SUBTRACT', z.outputs[2], .9), .38)); s = m.mth('MULTIPLY', s, m.mth('ADD', .72, m.mth('MULTIPLY', m.noise(1.5, 1.), .56)))
        M[k] = m.done((.012, .014, .018, 1), (*lin((255, 190, 118)), 1), m.mth('MULTIPLY', m.mth('MULTIPLY', s, pw*1.05), m.par.outputs['warm']), rough=.12, spec_=.5)
    return M
LAMP, BG, SKYN = build()
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; sc.render.threads_mode = 'FIXED'; sc.render.threads = NT; sc.render.use_persistent_data = True; sc.render.film_transparent = True
cy.use_adaptive_sampling = False; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'FAST'; cy.denoising_quality = 'BALANCED'
cy.max_bounces = 2; cy.diffuse_bounces = 2; cy.glossy_bounces = 1; cy.transmission_bounces = 0; cy.transparent_max_bounces = 2; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 3; cy.seed = 5; cy.use_light_tree = False; cy.pixel_filter_type = 'BLACKMAN_HARRIS'; cy.filter_width = 1.5
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '32'; sc.render.image_settings.exr_codec = 'NONE'; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = spec.N
cam = bpy.data.cameras.new('cam'); cam.sensor_fit = 'HORIZONTAL'; cam.clip_start = .02; cam.clip_end = 2e5; co = bpy.data.objects.new('cam', cam); col.objects.link(co); sc.camera = co; co.rotation_mode = 'QUATERNION'
def pose(c, w, h):
    R, U, F = P.basis(c); co.location = c['pos']; q = Matrix(np.array([R, U, -F]).T.tolist()).to_quaternion()
    if pose.q is not None and q.dot(pose.q) < 0: q.negate()
    pose.q = q.copy(); co.rotation_quaternion = q; cam.angle_x = math.radians(c['hfov']); cam.shift_y = c['s']*h/w
pose.q = None
def exr(path):
    """Reader for one uncompressed 32 bit scanline EXR."""
    b = open(path, 'rb').read(); i = 8; at = {}
    def s0(): nonlocal i; j = b.index(b'\0', i); s = b[i:j].decode(); i = j+1; return s
    while b[i] != 0: n = s0(); ty = s0(); k = int.from_bytes(b[i:i+4], 'little'); at[n] = b[i+4:i+4+k]; i += 4+k
    i += 1; ch = []; j = 0; c = at['channels']
    while c[j] != 0: e = c.index(b'\0', j); ch.append((c[j:e].decode(), int.from_bytes(c[e+1:e+5], 'little'))); j = e+17
    x0, y0, x1, y1 = np.frombuffer(at['dataWindow'], '<i4'); w, h = x1-x0+1, y1-y0+1; assert at['compression'] == b'\0'; assert all(q[1] == 2 for q in ch), ch
    off = np.frombuffer(b, '<u8', h, i); row = w*4*len(ch)+8; a_ = np.frombuffer(b, 'u1')[int(off[0]):int(off[0])+row*h].reshape(h, row)[:, 8:].copy().view('<f4').reshape(h, len(ch), w); nm = [q[0].split('.')[-1] for q in ch]; return np.stack([a_[:, nm.index(k)] for k in 'RGBA'], -1)
def shoot(w, h, spp, blur=True, seed=5):
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100; cy.samples = spp; cy.seed = seed; sc.render.use_motion_blur = blur; sc.render.filepath = TMP+'.exr'; bpy.ops.render.render(write_still=True); q = exr(TMP+'.exr'); os.remove(TMP+'.exr'); return q
def shoot_big(w, h, spp, o=32):
    """A big still picture in tiles that overlap and are blended, so the denoiser never needs much memory at once."""
    if w < 2400: return shoot(w, h, spp, False)
    n = 3; out = np.zeros((h, w, 4), 'f4'); ws = np.zeros((h, w, 1), 'f4'); r = sc.render; r.use_border = r.use_crop_to_border = True
    for j in range(n):
        for i in range(n):
            x0, x1, y0, y1 = max(w*i//n-o, 0), min(w*(i+1)//n+o, w), max(h*j//n-o, 0), min(h*(j+1)//n+o, h)
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0/w, x1/w, 1-y1/h, 1-y0/h; q = shoot(w, h, spp, False); assert q.shape[:2] == (y1-y0, x1-x0), (q.shape, y1-y0, x1-x0)
            f = lambda a, b, m: np.minimum(np.where(a > 0, (np.arange(b-a)+.5)/(2*o), 1), np.where(b < m, (b-a-np.arange(b-a)-.5)/(2*o), 1)).clip(0, 1).astype('f4')
            k = f(y0, y1, h)[:, None, None]*f(x0, x1, w)[None, :, None]; out[y0:y1, x0:x1] += q[..., :4]*k; ws[y0:y1, x0:x1] += k
    r.use_border = r.use_crop_to_border = False; out /= ws; return out
def light(am, cg, wm, full=1., sheen=1.):
    VAL['full'].outputs[0].default_value = full; VAL['sheen'].outputs[0].default_value = sheen
    VAL['amb'].outputs[0].default_value = am; VAL['city'].outputs[0].default_value = cg; VAL['warm'].outputs[0].default_value = wm; BG.inputs[1].default_value = am
    for l, p in LAMP: l.energy = p*wm
# ---- the invitation: the camera is still, so two clean pictures (evening light, warm light) are zoomed and mixed ----
PW = int(round(W*24/14*1.22/16))*16; PH = PW*9//16; PLATE = os.path.join(HERE, 'cache', 'hold_%d.npz' % PW); SRC = max(os.path.getmtime(os.path.join(HERE, f)) for f in ('church.py', 'path.py', 'flight.py', 'city.py'))
def plates():
    if os.path.exists(PLATE) and os.path.getmtime(PLATE) > SRC: q = np.load(PLATE); return q['a'], q['b']
    co.animation_data_clear(); cam.animation_data_clear(); pose(P.cam(45.0), PW, PH); s = 32 if W < 1000 else 16; cy.use_denoising = True; sc.render.film_transparent = True; light(1., 0., 0.); A = shoot_big(PW, PH, s).astype('f2'); light(0., 0., 1.); B_ = shoot_big(PW, PH, s*3//2)
    os.makedirs(os.path.dirname(PLATE), exist_ok=True); np.savez(PLATE+'.%d.npz' % os.getpid(), a=A.astype('f2'), b=B_.astype('f2')); os.replace(PLATE+'.%d.npz' % os.getpid(), PLATE); return A.astype('f2'), B_.astype('f2')
def hold(t, A, B_):
    c, c0 = P.cam(t), P.cam(45.0); k = np.tan(np.radians(c['hfov']/2))/np.tan(np.radians(c0['hfov']/2)); dx = k*PW/W; x0 = PW*(.5-.5*k); y0 = PH*(.5+c0['s']-(.5+c['s'])*k); dy = k*PH/H
    q = LT.resample(A, W, H, x0, dx, y0, dy, 3)*np.float32(amb(t)); q[..., 3] /= amb(t); q[..., :3] += LT.resample(B_, W, H, x0, dx, y0, dy, 3)[..., :3]*np.float32(warm(t)); return q
def skypic(t):
    az, el = rays(P.cam(t), W, H); s = sky(az, el, t); st = float(smooth(t, 45.6, 47.6)*(1-smooth(t, 52.55, 52.95)))
    if st > 0: c = camrow(P.cam(t), W, H); s = s+st*LT.splat(STARS, c, c, W, H, HG, 0., 0., 1., 0., .62*US*US, .6*US, 0., 1e12, 0., NT, False)
    return s
def set_sky(t):
    old = SKYN.image; SKYN.image = image('sky%.4f' % t, skypic(t).astype('f4'))
    if old: bpy.data.images.remove(old)
def finish(q, t, f):
    c = P.cam(t); q = q.astype('f8'); al = np.clip(q[..., 3:], 0, 1); img = q[..., :3]
    if al.min() < 1: img = img+(1-al)*skypic(t)
    if t < 34.3:                                                               # join in: the strip of valley above the ridge starts in the same warm tone as the last frame of the part before
        u = (np.arange(W)+.5)/W; v = ((np.arange(H)+.5)/H)[:, None]; g = float(1-smooth(t, 33.7, 34.25))*smooth(v, .415, .425)*(1-smooth(v, .52, .60))*(.45+.55*np.exp(-((u-.52)/.30)**2)); img = img*(1+g[..., None]*(np.array([2.25, 1.3, .52])-1))
    sg = .62*US; sh = shut(t)/2/FPS; ca, cb = camrow(P.cam(t-sh), W, H), camrow(P.cam(t+sh), W, H); e = np.zeros((H, W, 3))
    if t < 44.9 or t > 52.6:
        k = cityg(t)*float(1-.55*smooth(t, 42, 44)+0*t); L = LAMPS
        if t > 52.6: k = float(smooth(t, 52.7, 53.7))
        up = float(smooth(t, 53.4, 54.2)); K = 3.2*US*US*k; pw = 1.25
        if t > 52.6: K *= (max(np.linalg.norm(c['pos']-[church.EX, church.EY, 0]), 120.)/1000)**pw*mix(1., 2.6, up)       # from above every dot keeps its strength while we rise
        e = LT.splat(L, ca, cb, W, H, HG, city.G1[0], city.G1[3], city.G1[4], 226., K, sg*mix(1., 1.15, up), .30, FOG*.9, pw, NT, t < 53.4).astype('f8')
    if t > 53.6:                                                               # the church stays a small warm point at the centre
        g = float(smooth(t, 54.0, 54.45)); r = max(2.4*W/float(spec.W_large(t)), 2.0*US); x, y = np.meshgrid(np.arange(W)+.5-W/2, np.arange(H)+.5-H/2); e += g*1.15*np.exp(-(x*x+y*y)/(2*r*r))[..., None]*lin((255, 206, 146))
        img = mix(img, lin(spec.C['night'])*np.ones(3), float(smooth(t, 53.95, 54.55)))
    if e.any(): e = e+.10*gaussian_filter(e, (2.6*US, 2.6*US, 0))+.05*gaussian_filter(e, (9*US, 9*US, 0)); img = img+e
    out = srgb(tone(img)); out += (np.random.default_rng(f).random(out.shape[:2])[..., None]-.5)/255
    Image.fromarray((np.clip(out, 0, 1)*255+.5).astype('u1')).save(os.path.join(a.out, 'tmp%05d_%d.png' % (f, os.getpid())), compress_level=2); os.replace(os.path.join(a.out, 'tmp%05d_%d.png' % (f, os.getpid())), os.path.join(a.out, '%05d.png' % f))
isl = lambda f: 45.0 <= f/FPS <= 52.5
move = [f for f in todo if not isl(f)]; still = [f for f in todo if isl(f)]; print('scene %.1f s, frames %d moving %d still' % (time.time()-t0, len(move), len(still)), flush=True)
if still:
    t1 = time.time(); A, B_ = plates(); A, B_ = A.astype('f4'), B_.astype('f4'); print('plates %.1f s' % (time.time()-t1), flush=True); t1 = time.time()
    for f in still: finish(hold(f/FPS, A, B_), f/FPS, f)
    print('still frames %.2f s each' % ((time.time()-t1)/len(still)), flush=True); del A, B_
if move:
    pose.q = None; co.animation_data_clear(); cam.animation_data_clear()
    for f in move:
        for u in (f-.2, f, f+.2):
            pose(P.cam(u/FPS), W, H); co.keyframe_insert('location', frame=u); co.keyframe_insert('rotation_quaternion', frame=u); cam.keyframe_insert('lens', frame=u); cam.keyframe_insert('shift_y', frame=u)
    ts = []; cpu = []
    for f in move:
        t = f/FPS; t1 = time.time(); c1 = time.process_time(); sc.frame_set(f); fk = fullk(t); cy.use_denoising = fk > 0; sc.render.film_transparent = fk == 0; sc.render.motion_blur_shutter = shut(t); fk > 0 and set_sky(t); light(amb(t), cityg(t), warm(t), fk, float(smooth(t, 44.0, 44.95)*(1-smooth(t, 52.6, 53.3)))); n = a.spp*3 if fk == 0 else (a.spp if not (44.0 < t < 45 or 52.5 < t < 53.2) else a.spp*2)
        if t >= 54.55: q = np.zeros((H, W, 4), 'f4'); q[..., 3] = 1
        else: q = shoot(W, H, n)
        t2 = time.time(); finish(q, t, f); ts.append(time.time()-t1); cpu.append(time.process_time()-c1)
        if a.debug: print(f, '%.2f' % t, 'cycles %.2f comp %.2f' % (t2-t1, time.time()-t2), flush=True)
    print('moving frames %.2f s each, first %.2f, cpu seconds each %.2f' % (np.mean(ts[1:]) if len(ts) > 1 else ts[0], ts[0], np.mean(cpu[1:] or cpu)), flush=True)
import resource; print('peak memory %.2f GB, total %.1f s' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6, time.time()-t0))
