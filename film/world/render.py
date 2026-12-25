"""World section, 22.1 to 34.1 s: Great Wall, pyramids, Eiffel Tower, Grand Canyon, dark desert, on one stand-in globe.
render.py --start F0 --end F1 --step K --size 640x360 --out DIR [--quality draft|final]   (global 24 fps frame numbers, end exclusive)
Frames before 672 (Great Wall and Giza) come from wg/film.py, a path tracer with block by block scenes. From 672 on the simple renderer below is still used.
The seam is inside a cloud: frame 672 is the plain colour wg/look.py WHITE, and the next scene comes out of it until frame 677."""
import argparse, os, sys, time, struct, tempfile
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--start', type=int, required=True); ap.add_argument('--end', type=int, required=True); ap.add_argument('--step', type=int, default=1); ap.add_argument('--size', default='640x360'); ap.add_argument('--out', required=True); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--spp', type=int, default=0); ap.add_argument('--quality', choices=('draft', 'final'), default='final'); ap.add_argument('--force', action='store_true'); ap.add_argument('--verbose', action='store_true')
a = ap.parse_args(); W, H = map(int, a.size.split('x')); os.makedirs(a.out, exist_ok=True)
if a.threads: os.environ['NUMBA_NUM_THREADS'] = str(a.threads)
todo = [f for f in range(a.start, a.end, a.step) if a.force or not os.path.exists('%s/%05d.png' % (a.out, f))]
if not todo: sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if todo[0] < 672:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wg')); import film; film.render([f for f in todo if f < film.END], W, H, a.out, a.quality, a.threads or 2, a.spp, a.verbose); todo = [f for f in todo if f >= film.END]
    if not todo: sys.exit(0)
import subprocess                                                                        # from 672 on: pc/film.py, a path tracer too, in its own process because its modules share names with wg
sys.exit(subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pc', 'film.py'), '--frames', ','.join(map(str, todo)), '--size', a.size, '--out', a.out, '--quality', a.quality, '--threads', str(a.threads), '--spp', str(a.spp)]+(['--verbose'] if a.verbose else [])).returncode)
import bpy
from PIL import Image
from path import *
import sets, post, warnings
from exrio import read as exr
warnings.filterwarnings("ignore", category=DeprecationWarning)
T0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; vl = bpy.context.view_layer; col = sc.collection
def mat(name, water=False, bump=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; o = N('ShaderNodeOutputMaterial'); d = N('ShaderNodeBsdfDiffuse'); nt.links.new(d.outputs[0], o.inputs[0]); h = N('ShaderNodeOutputAOV'); h.aov_name = 'haze'; q = N('ShaderNodeOutputAOV'); q.aov_name = 'water'; q.inputs['Value'].default_value = 1. if water else 0.; h.inputs['Value'].default_value = 0.
    if water: d.inputs['Color'].default_value = (0, 0, 0, 1); return m
    at = N('ShaderNodeVertexColor'); at.layer_name = 'Col'; nt.links.new(at.outputs[0], d.inputs['Color']); c = N('ShaderNodeCameraData'); e = N('ShaderNodeMath'); e.operation = 'MULTIPLY'; e.inputs[1].default_value = -1/3000.; x = N('ShaderNodeMath'); x.operation = 'EXPONENT'; nt.links.new(c.outputs['View Distance'], e.inputs[0]); nt.links.new(e.outputs[0], x.inputs[0]); nt.links.new(x.outputs[0], h.inputs['Value']); return m
def mesh(name, V, Q, C, m, smooth):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.astype(np.int32).ravel()); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32))
    if C is not None: ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
    me.materials.append(m); me.update(); me.validate()
    if smooth: me.shade_smooth()
    else: me.shade_flat()
    return me
from mathutils import Matrix
def place(name, me, A, a_, b_, G):
    o = bpy.data.objects.new(name, me); M = np.eye(4); M[:3, :3] = A.T; M[:3, 3] = A[2]*R-ORG; o.matrix_world = Matrix(M.tolist()); col.objects.link(o); G.append((o, a_, b_))
def gridquads(ny, nx): i = np.arange((ny-1)*(nx-1)); r = i//(nx-1); c = i % (nx-1); p = r*nx+c; return np.c_[p, p+1, p+nx+1, p+nx]
for n in ('haze', 'water'): v = vl.aovs.add(); v.name = n; v.type = 'VALUE'
land = mat('land'); sea = mat('sea', True); G = []; ts = [f/spec.FPS for f in todo]
for k, (fn, A, a_, b_) in sets.SETS.items():
    if ts[-1] < a_ or ts[0] > b_: continue
    soup, fields = fn(); 
    if soup is not None:
        V, Cc = soup; P_ = bend(V[..., 0], V[..., 1], V[..., 2]).reshape(-1, 3); place(k, mesh(k, P_, np.arange(len(P_)).reshape(-1, 4), np.repeat(Cc, 4, 0), land, False), A, a_, b_, G)
    for i, (X, Y, Z, Cc, *lim) in enumerate(fields): place('%s_ground%d' % (k, i), mesh(k+'g%d' % i, bend(X, Y, Z).reshape(-1, 3), gridquads(*X.shape), Cc.reshape(-1, 3), land, True), A, max(a_, lim[0]) if lim else a_, min(b_, lim[1]) if lim else b_, G)
xs = np.arange(-24000, 24001, 300.); X, Y = np.meshgrid(xs, xs); place('sea', mesh('sea', bend(X, Y, 0*X).reshape(-1, 3), gridquads(*X.shape), None, sea, True), frame(28.5), 0, 99, G)
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col.objects.link(cam); sc.camera = cam; cd.clip_start = .5; cd.clip_end = 60000; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
ld = bpy.data.lights.new('sun', 'SUN'); lamp = bpy.data.objects.new('sun', ld); col.objects.link(lamp)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes.get('Background') or wd.node_tree.nodes.new('ShaderNodeBackground'); wd.cycles.sampling_method = 'NONE'
r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; r.use_persistent_data = True; r.film_transparent = True; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; r.threads_mode = 'FIXED' if a.threads else 'AUTO'
if a.threads: r.threads = a.threads
c.use_adaptive_sampling = False; c.samples = a.spp or 6; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_quality = 'BALANCED'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'NONE'; c.max_bounces = 2; c.diffuse_bounces = 2; c.glossy_bounces = 0; c.transmission_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4; vl.use_pass_z = True
sc.view_settings.view_transform = 'Standard'; r.use_compositing = False; r.use_sequencer = False; im = r.image_settings
try: im.media_type = 'MULTI_LAYER_IMAGE'
except Exception: pass
im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '32'; im.exr_codec = 'NONE'
tmp = tempfile.mkdtemp(prefix='world_', dir='/dev/shm' if os.path.isdir('/dev/shm') else None); fn = tmp+'/f.exr'
print('scene ready %.1f s' % (time.time()-T0), flush=True)
def setup(t):
    for o, a_, b_ in G: o.hide_render = not (a_ <= t < b_)
    p, Q, alt = camera(t); M = np.eye(4); M[:3, :3] = Q.T; M[:3, 3] = p; cam.matrix_world = Matrix(M.tolist()); cd.angle = np.radians(float(spec.hfov(t)))
    az, el = lampdir(t); s = sundir(t, el=el, az=az); z = s/np.linalg.norm(s); x = np.cross([0, 1., .1], z); x /= np.linalg.norm(x); M = np.eye(4); M[:3, :3] = np.c_[x, np.cross(z, x), z]; lamp.matrix_world = Matrix(M.tolist())
    ld.energy = max(float(lamp_e(t)), 0)*1.; ld.color = lamp_c(t).tolist(); ld.angle = np.radians(float(lamp_soft(t))); bg.inputs[0].default_value = (*fill_c(t).tolist(), 1); bg.inputs[1].default_value = float(fill_e(t))
for f in todo:
    t = f/spec.FPS; t1 = time.time()
    if t <= post.T_OPEN: L = None
    else:
        setup(t); c.seed = f; r.filepath = fn; bpy.ops.render.render(write_still=True); D = exr(fn); g = lambda *s: next(v for k, v in D.items() if all(q in k.lower() for q in s))
        if a.verbose and f == todo[0]: print(list(D))
        L = dict(C=np.stack([g('combined.r'), g('combined.g'), g('combined.b')], -1), A=g('combined.a'), T=g('haze'), W=g('water'), Z=g('depth'))
        for k in ('C', 'T', 'W'): L[k] = np.nan_to_num(L[k])
    t2 = time.time()
    if L is None: o = np.empty((H, W, 3), np.uint8); I = np.empty((H, W, 3)); I[:] = srgb2lin(C['cloud']); post.finish(I, o, f)
    else: o = post.compose(t, L, W, H)
    k = 1-float(spec.smooth(t, 28.0, 28.2))                                  # out of the cloud that the Giza scene ends in
    if k > 0: o = np.clip(o*(1-k)+np.array((238, 233, 226))*k+.5, 0, 255).astype(np.uint8)
    q = '%s/.%05d.tmp.png' % (a.out, f); Image.fromarray(o).save(q, compress_level=3); os.replace(q, '%s/%05d.png' % (a.out, f))
    if a.verbose: print('%d %.2f render %.2f post %.2f' % (f, t, t2-t1, time.time()-t2), flush=True)
if os.path.exists(fn): os.remove(fn)
os.rmdir(tmp); print('done %d frames %.1f s' % (len(todo), time.time()-T0), flush=True)
