"""Builds the Blender scene: church, lot, evening sky, lamps, and the render helpers."""
import warnings; warnings.simplefilter('ignore')
import math, os, sys, time, tempfile
import numpy as np, cv2
import bpy
from mathutils import Matrix
from geo import *
import geo, front, mats, maps
sys.path.insert(0, os.path.join(HERE, '..'))
import path as CAM
smooth, mix = spec.smooth, spec.mix
# ---------------------------------------------------------------- ground height, from the USGS lidar ground points, half metre grid
GX0, GX1, GY0, GY1, GM = -140., 112., -145., 115., .5      # world metres
GZ = None
def gz(x, y):
    """Ground height at world x, y."""
    global GZ
    if GZ is None: GZ = np.load(DATA+'ground_height.npy')
    u = (np.asarray(x, 'f8')-GX0)/GM-.5; v = (GY1-np.asarray(y, 'f8'))/GM-.5; h, w = GZ.shape; u = np.clip(u, 0, w-1.001); v = np.clip(v, 0, h-1.001); i, j = v.astype(int), u.astype(int); a, b = v-i, u-j; return GZ[i, j]*(1-a)*(1-b)+GZ[i, j+1]*(1-a)*b+GZ[i+1, j]*a*(1-b)+GZ[i+1, j+1]*a*b
def lz(x, d):
    """Lot surface height in church axes, d metres out from the long wall. The strip beside the walk is held at the curb line value."""
    d = np.asarray(d, float); return gz(np.asarray(x)+EX, YWL-np.maximum(d, 3.9))
# ---------------------------------------------------------------- scene state
sc = bpy.context.scene; cy = sc.cycles; VAL = {}; LAMPS = []
def reset(threads=2):
    global sc, cy; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'; sc.render.threads_mode = 'FIXED'; sc.render.threads = threads
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = .012; cy.adaptive_min_samples = 24; cy.max_bounces = 7; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 6; cy.transparent_max_bounces = 10; cy.sample_clamp_indirect = 6.; cy.caustics_reflective = cy.caustics_refractive = False; cy.use_light_tree = True; cy.use_denoising = False; sc.render.use_lock_interface = True; cy.pixel_filter_type = 'BLACKMAN_HARRIS'; cy.filter_width = 1.35
    sc.render.use_persistent_data = False; sc.view_settings.view_transform = 'Raw'; r = sc.render.image_settings; r.media_type = 'MULTI_LAYER_IMAGE'; r.file_format = 'OPEN_EXR_MULTILAYER'; r.color_depth = '32'; r.exr_codec = 'NONE'; sc.view_layers[0].cycles.denoising_store_passes = True
    g = bpy.data.node_groups.new('Params', 'ShaderNodeTree'); o = g.nodes.new('NodeGroupOutput')
    for k, v in ((k, 0.) for k in ON+('street', 'city', 'air', 'pool', 'lotk')): g.interface.new_socket(k, in_out='OUTPUT', socket_type='NodeSocketFloat'); n = g.nodes.new('ShaderNodeValue'); n.outputs[0].default_value = v; g.links.new(n.outputs[0], o.inputs[k]); VAL[k] = n
    def par(k): return lambda t: (lambda n: (setattr(n, 'node_tree', g), n.outputs[k])[1])(t.t.nodes.new('ShaderNodeGroup'))
    return {k: par(k) for k in VAL}
def coll(name): c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
def put(Ms, MT, col):
    for k, m in Ms.items():
        if not m.V: continue
        V, F, bad, C = m.arrays(); T_ = tri_of(bad); mesh(bpy, 'ch_'+k, V, F, MT[k], m.smooth, T_, C if k in ('tile', 'conc', 'curb', 'yellow', 'blue', 'lens', 'plamp', 'blind') else None, col=col)
# ---------------------------------------------------------------- evening sky
SUN_AZ = 292.; SUN_EL = -4.4
def world():
    w = bpy.data.worlds.new('dusk'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = [n for n in t.nodes if n.type == 'BACKGROUND'][0]; q = t.nodes.new('ShaderNodeTexSky'); q.sky_type = 'MULTIPLE_SCATTERING'; q.sun_disc = False; q.sun_elevation = math.radians(SUN_EL); q.sun_rotation = math.radians(SUN_AZ); q.altitude = 620; q.air_density = 1.; q.aerosol_density = 1.6; q.ozone_density = 1.
    h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .80; t.links.new(q.outputs[0], h.inputs['Color'])
    # thin dusty veil near the horizon that lifts the dark earth shadow band, and a floor colour below it
    tc = t.nodes.new('ShaderNodeTexCoord'); sx = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], sx.inputs[0]); mr = t.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'; mr.inputs[1].default_value = -.02; mr.inputs[2].default_value = .16; mr.inputs[3].default_value = .55; mr.inputs[4].default_value = 0.; t.links.new(sx.outputs[2], mr.inputs[0])
    dt = t.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; t.links.new(tc.outputs['Generated'], dt.inputs[0]); dt.inputs[1].default_value = (math.sin(math.radians(SUN_AZ)), math.cos(math.radians(SUN_AZ)), 0); aw = t.nodes.new('ShaderNodeMapRange'); aw.interpolation_type = 'SMOOTHERSTEP'; aw.inputs[1].default_value = .10; aw.inputs[2].default_value = 1.; t.links.new(dt.outputs['Value'], aw.inputs[0]); vc = t.nodes.new('ShaderNodeMix'); vc.data_type = 'RGBA'; t.links.new(aw.outputs[0], vc.inputs[0]); vc.inputs[6].default_value = (.112, .104, .120, 1); vc.inputs[7].default_value = (.330, .150, .096, 1)      # the last glow stands over the ranges in the west and is gone in the north
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(mr.outputs[0], mx.inputs[0]); t.links.new(h.outputs[0], mx.inputs[6]); t.links.new(vc.outputs[2], mx.inputs[7]); g = t.nodes.new('ShaderNodeMix'); g.data_type = 'RGBA'; g.blend_type = 'MULTIPLY'; g.inputs[0].default_value = 1.; g.inputs[7].default_value = (1.06, 1.045, .90, 1); t.links.new(mx.outputs[2], g.inputs[6]); t.links.new(g.outputs[2], bg.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024; world.bg = bg; world.k = 7.0
def night(k):
    """One evening sky from the arrival to the lift. Only at the very end, k 0 to 1, does the blue leave it, as the eye goes over to white street light."""
    h = [q for q in world.bg.id_data.nodes if q.type == 'HUE_SAT'][0]; h.inputs['Saturation'].default_value = mix(.84, .40, k)
def quiet():
    """Glowing surfaces are only looked at. The light itself comes from the lamps beside them, which is far cleaner."""
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
KLUX = 17.5                                             # .25 kilolux in the light maps, at this exposure
ON = ('room', 'west', 'porchL', 'porchR', 'pack0', 'pack1', 'pack2', 'pack3')          # the lamps of the church, each with its own switch
def light(amb, warm, street=None, pool=None, cross=0.):
    """amb: evening sky, 1 is the level at 45 s. warm: lamps, 0 to 1, one number or one for each name in ON. cross: how far three lamps have passed from their true places to those of the next part."""
    w = warm if isinstance(warm, dict) else {k: warm for k in ON}
    world.bg.inputs[1].default_value = amb*world.k; VAL['air'].outputs[0].default_value = amb; 
    for k in ON: VAL[k].outputs[0].default_value = w[k]
    if street is not None: VAL['street'].outputs[0].default_value = street
    if pool is not None: VAL['pool'].outputs[0].default_value = pool*KLUX
    pl = pool or 0.; m = dict(w, pool=pl, poolT=pl*(1-cross), poolC=pl*cross, poolW=pl*w['west']/1.3, street=street or 0.)
    for l, p, k in LAMPS: l.energy = p*m[k]
    for o in bpy.data.objects:
        if o.name.startswith('stand_'): o.hide_render = (cross > .5) == ('_true_' in o.name)
WARM = (1., .83, .645)      # indoor lamps of about 4000 K seen by a camera set for shade
def lamp(col, kind, loc, power, size=.06, color=(1., .66, .36), angle=None, blend=.6, rot=(0, 0, 0), sy=None, tag='room'):
    l = bpy.data.lights.new('lamp', kind); l.color = color; l.energy = 0; l.cycles.use_multiple_importance_sampling = False
    if kind == 'AREA':
        l.shape = 'RECTANGLE' if sy else 'DISK'; l.size = size
        if sy: l.size_y = sy
        if angle: l.spread = math.radians(angle)
    else:
        l.shadow_soft_size = size
        if kind == 'SPOT': l.spot_size = math.radians(angle or 110); l.spot_blend = blend
    o = bpy.data.objects.new('lamp', l); o.location = np.array(loc)+ORG; o.rotation_euler = rot; o.visible_camera = False; o.visible_glossy = False; col.objects.link(o); LAMPS.append((l, power, tag)); return o
# ---------------------------------------------------------------- the lot near the lens
class Sampler:
    """Bilinear, tiled sampling of an image at metres per tile, with blurred copies for distance."""
    def __init__(s, path, tile, chan=None):
        a = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype('f4'); a = a if a.ndim == 2 else a[..., 0 if chan is None else chan]; a /= 65535. if a.max() > 255 else 255.; s.L = [a]; s.t = tile
        for _ in range(4): s.L.append(cv2.resize(s.L[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    def __call__(s, x, y, e):
        """e: footprint in metres."""
        o = np.zeros(x.shape, 'f4'); lv = np.clip(np.log2(np.maximum(e, 1e-4)/(s.t/s.L[0].shape[1])), 0, 3.999); i0 = lv.astype(int); f = (lv-i0).astype('f4')
        for k in range(5):
            w = np.where(i0 == k, 1-f, 0)+np.where(i0+1 == k, f, 0); q = w > 0
            if q.any(): a = s.L[k]; n = a.shape[0]; u = (np.mod(x[q]/s.t, 1)*n).astype('f4'); v = (np.mod(y[q]/s.t, 1)*n).astype('f4'); o[q] += w[q]*bil(np.pad(a, 2, mode='wrap'), u+1.5, v+1.5)
        return o
def bil(a, u, v): i, j = v.astype(int), u.astype(int); b, c = u-j, v-i; return a[i, j]*(1-b)*(1-c)+a[i, j+1]*b*(1-c)+a[i+1, j]*(1-b)*c+a[i+1, j+1]*b*c
def lotmap(img, x, d): h, w = img.shape[:2]; u = (x-maps.LX0)/maps.LM-.5; v = (d-maps.LD0)/maps.LM-.5; ok = (u > 0) & (u < w-1.01) & (v > 0) & (v < h-1.01); return np.where(ok, bil(img, np.clip(u, 0, w-1.01), np.clip(v, 0, h-1.01)), 0)
def lot_height(x, d, e, SA, ck):
    """Displacement of the asphalt: stones, worn mortar between them, cracks and small waves. e: mesh spacing."""
    a = SA[0](x*.94+.34*d, d*.94-.34*x, e)-.5; b = SA[1](x, -d, e)-.5; keep = np.clip(1.6-e/.012, .25, 1.); w = .0016*np.sin(x*2.1+1.3*np.sin(d*.9))+.0014*np.sin(d*2.7+x*.8+2.); return .0085*a*keep+.006*b+w-.0065*np.clip(ck, 0, 1)
def curb_d(x): x = np.asarray(x, float); a = np.abs(x); return np.interp(a, [3.7, 4.6, 6.3, 7.6, 30], [2.80, 2.86, 2.95, 2.985, 2.985])
CAM0, CAM1 = 25.285, 17.75          # how far from the long wall the lens is when the invitation begins and when it ends
def lot_half(d):
    """Half width of the finely modelled lot at d metres from the wall: all that the rolling camera sees of it, with some to spare."""
    d = np.asarray(d, float); return np.where(d < CAM0+.4, np.minimum(.66*np.maximum(CAM0-d, 0)+1.5, np.clip((CAM0+.4-d)*3., 0, 99)), 0.)
def lot_near(MT, col):
    """The asphalt under the lens as real relief: single stones, cracks, worn mortar. Rows and columns stand closer where the camera passes closer, which over the whole move is within a metre along the middle. Nearer than six metres the lens blurs anything under 6 mm, so nothing smaller is modelled there."""
    SA = [Sampler(CACHE+'asphalt_floor_height.png', 2.35), Sampler(mats.PH+'asphalt_04/Displacement.png', 4.04)]; ck = cv2.imread(CACHE+'lot_all.png')[..., 0].astype('f4')/255
    near = lambda d: max(1.05, CAM1-d) if d < CAM1 else max(1.05, min(1.05+.10*(d-CAM1), 9.)); e = lambda q: max(.0066, .0013*q); D = [CAM0+.35]
    while D[-1] > 2.62: D.append(D[-1]-1.6*e(near(D[-1])))
    D = np.array(D); br = [CAM0+.36, 23., 20.5, 18.6, 16.9, 15.8, 14.2, 12., 9., 5.6, 2.]; Vs, Fs, n0 = [], [], 0
    for a, b in zip(br, br[1:]):
        k = np.where((D <= a) & (D > b))[0]
        if len(k) < 2: continue
        if k[-1]+1 < len(D): k = np.append(k, k[-1]+1)
        first = k[0] > 0
        if first: k = np.insert(k, 0, k[0]-1)                         # each ring begins under the end of the nearer one, so no gap shows
        dd = D[k]; q = min(near(x) for x in dd); w = float(lot_half(dd).max()); us = math.asinh(w/q); nc = int(2*us*q/e(q)*1.02)+1; u = np.sinh(np.linspace(-us, us, nc))*q/w; X = np.clip(lot_half(dd), .02, None)[:, None]*u[None]; Dd = np.repeat(dd[:, None], nc, 1); ee = e(q)*np.hypot(1., X/q)
        c = lotmap(ck, X, Dd); Z = lz(X, Dd)+lot_height(X, Dd, ee, SA, c); Z[-1 if k[-1]+1 < len(D) else len(Z):] += .0003; Z[:int(first)] -= .003; edge = np.minimum(lot_half(dd)[:, None]-np.abs(X), (CAM0+.35-dd)[:, None]*2.); Z -= .06*(1-spec.smooth(edge, 0., .8))      # the rim slips under the plain ground sheet
        i = np.arange(X.size).reshape(X.shape); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1); keep = (Dd[:-1, :-1] > curb_d(X[:-1, :-1])-.06) | (np.abs(X[:-1, :-1]) < 3.75); f = f[keep]; Vs.append(np.stack([X, -Dd, Z], -1).reshape(-1, 3)); Fs.append(f.reshape(-1, 4)+n0); n0 += X.size
    V, F = np.concatenate(Vs), np.concatenate(Fs); print('lot relief %d vertices' % len(V), flush=True); return mesh(bpy, 'lot_near', V, F, MT['lot'], True, col=col)
def lot_mat(PAR):
    t = mats.T(bpy, 'lot'); P = t.P; x, y, z = t.sep(P); u = t.m('DIVIDE', t.sub(x, maps.LX0), maps.LX1-maps.LX0); v = t.sub(1., t.m('DIVIDE', t.sub(t.mul(y, -1.), maps.LD0), maps.LD1-maps.LD0)); uv = t.vec(u, v); r, g, c1, c2, c3 = maps.lot_tex(t, uv)
    A4 = mats.PH+'asphalt_04/Diffuse.jpg'; a = t.tex(A4, t.mapv(P, 1/4.04), True); a2 = t.tex(A4, t.mapv(P, 1/3.7, (0, 0, 1.1), (.3, .6, 0)), True); k = t.mr(t.noise(P, .45, 5), .44, .56); c = t.mix(k, a, a2); ag = t.tex(mats.PH+'asphalt_floor/Diffuse.jpg', t.mapv(P, 1/2.35, (0, 0, .347)), True); lum = t.n('RGBToBW', i0=ag).outputs[0]
    c = t.hsv(c, .5, .75, 1.12); c = t.scale(c, t.mr(lum, .08, .42, .72, 1.38, False)); 
    for sc_, lo, hi, cut, off in ((78., .42, 1.95, .50, 0.), (131., .55, 1.7, .42, 5.3)):      # bare stones, about 12 and 7 mm, where the tar has worn off them
        vn = t.n('TexVoronoi', dict(voronoi_dimensions='2D'), Vector=t.mapv(P, 1., (0, 0, off), (off, off, 0)), Scale=sc_); q1, q2, q3 = t.rgb(vn.outputs['Color']); on = t.mul(t.mr(vn.outputs['Distance'], .30, .48, 1., 0.), t.m('GREATER_THAN', q2, cut)); c = t.scale(c, t.m('MULTIPLY_ADD', on, t.sub(t.mr(t.mul(q1, q1), 0., 1., lo, hi, False), 1.), 1.))
    c = t.scale(c, t.mul(r, 2.)); c = t.mix(t.mul(c2, .42), c, (.085, .072, .058)); deb = t.mr(t.noise(P, 70., 4, .7), .45, .62); c = t.mix(t.m('MULTIPLY', c1, 1., clamp=True), c, t.mix(deb, (.018, .016, .014), (.13, .105, .075)))
    pn = t.noise(P, 30., 5, .65); white = t.scale((.56, .555, .53), t.mr(pn, .3, .7, .78, 1.06)); c = t.mix(t.mul(g, .93), c, white); c = t.mix(t.mul(c3, .85), c, (.05, .16, .30)); rough = t.mix(g, t.vec(.86, .86, .86), (.62, .62, .62)); from site_ import BH
    q = t.tex(CACHE+'blk_tar.png', t.vec(t.m('DIVIDE', t.add(x, EX+BH), 2*BH), t.m('DIVIDE', t.add(y, YWL+BH), 2*BH)), ext='EXTEND', cubic=True); d = t.mul(y, -1.); fade = t.mul(t.mul(t.mr(x, maps.LX0, maps.LX0+3.), t.mr(x, maps.LX1-3., maps.LX1, 1., 0.)), t.mr(d, 13.6, 19.4, 1., 0.)); c = t.mix(1., c, t.mix(fade, t.scale(t.mix(1., q, q, 'MULTIPLY'), 1/.29), (1., 1., 1.)), 'MULTIPLY')      # further out it takes the colour of the plain ground sheet, so the modelled part has no edge
    d1 = t.tex(CACHE+'asphalt_floor_height.png', t.mapv(P, 1/2.35, (0, 0, .347))); d2 = t.tex(mats.PH+'asphalt_04/Displacement.png', t.mapv(P, 1/4.04)); nr = t.bump(t.add(d1, t.mul(d2, .7)), .0034); nr = t.bump(t.mul(c1, -1.), .003, 1., nr); return t.out(t.bsdf(t.mix(1., c, (1.185, 1.16, 1.12), 'MULTIPLY'), rough, nr, spec=.42), (.185, .172, .155))
def walk(P, rng):
    """Concrete walk in slabs, with its curb face, joints, chips and the short ramps beside the tower."""
    co, cu = P['conc'], P['curb']; xs = [XW-.6]
    while xs[-1] < XE+4.: xs.append(xs[-1]+1.524)
    for a, b in zip(xs, xs[1:]):
        # Clip at the two faces of the tower. Testing the centre of a
        # slab used to discard the last 55 cm of the west walk.
        if a >= -3.70 and b <= 3.70: continue
        west = a < -3.70 < b
        a_ = 3.70 if a < 3.70 < b else a+.003
        b_ = -3.70 if west else b-.003
        # Keep the existing joints, curbs and wheel stops in their places.
        stone = np.random.default_rng(4254) if west else rng
        n = max(2, int((b_-a_)/.05)); X = np.linspace(a_, b_, n+1)
        dz = stone.normal(0, .0015); tl = stone.normal(0, .0012); dk = float(np.clip(stone.normal(.10, .10), 0, .4))
        dc = curb_d(X); wz = np.interp(X, [-18, -8, 0, 8, 16, 27, 31], [.165, .185, .165, .145, .09, .02, 0]); prof = []
        for f in np.linspace(0, 1, 34): prof.append((f, 0))
        G = np.stack([np.stack([X, -(dc-.155)*f+(.03 if f == 0 else 0.), wz+dz+tl*(f-.5)-.012*f+wob(np.stack([X, 0*X+f, 0*X], 1), .0012)], 1) for f in np.linspace(0, 1, 34)][::-1]); co.grid(G, a=(dk, 0, 0, 1))      # the slab runs on under the plaster, which is not flat
    for a, b in ((XW, front.WDOOR[0]), (front.WDOOR[1], -3.9), (3.9, front.EDOOR[0]), (front.EDOOR[1], XE)):      # dust and old mortar in the corner between wall and walk
        X = np.arange(a, b, .011); n_ = len(X); wz = np.interp(X, [-18, -8, 0, 8, 16, 27, 31], [.165, .185, .165, .145, .09, .02, 0]); u = np.clip(maps.noise(1, n_, 7, int(a)+61)[0]*.5+maps.noise(1, n_, 40, int(a)+62)[0]*.6+.3, 0., 1.8); v = np.clip(maps.noise(1, n_, 9, int(a)+63)[0]*.45+maps.noise(1, n_, 55, int(a)+64)[0]*.4+.8, .1, 2.); fn = lambda: rng.normal(0, .0005, n_)
        P['joint'].grid(np.stack([np.stack([X, 0*X-.0125*v*p+fn()+.010*(p < .1), wz+.0085*u*h_+fn()-.004*(p > .9)], 1) for p, h_ in ((1., 0.), (.7, .22), (.42, .50), (.2, .85), (0., 1.2))]))
    for q in (-1, 1):                                                   # the walk and its curb end in concrete against the tower columns
        z = float(np.interp(q*3.7, [-8, 0, 8], [.185, .165, .145])); y = -float(curb_d(3.7)); B = lambda a, c: (min(q*a, q*c), max(q*a, q*c))
        cu.rbox(*B(3.652, 3.712), y+.012, -.4, -.30, z-.017, r=.012, seg=3, res=.03, wb=.0022, a=(.35, 0, 0, 1)); cu.rbox(*B(3.688, 3.7045), y+.0025, y+.2, -.30, z-.0145, r=.006, seg=2, res=.03, wb=.0012, a=(.35, 0, 0, 1))
    xs = [XW-.6]                                                        # curb pieces, poured in longer lengths
    while xs[-1] < XE+4.: xs.append(xs[-1]+3.05)
    for a, b in zip(xs, xs[1:]):
        for a_, b_ in (((a, min(b, -3.70)), (max(a, 3.70), b)) if a < 3.7 and b > -3.7 else ((a, b),)):
            if b_-a_ < .05: continue
            n = max(2, int((b_-a_)/.014)); X = np.linspace(a_+.003, b_-.003, n+1); dc = curb_d(X); wz = np.interp(X, [-18, -8, 0, 8, 16, 27, 31], [.165, .185, .165, .145, .09, .02, 0])-.012; dk = float(np.clip(rng.normal(.18, .14), 0, .5)); r = .020; pr = [(-.155, 0)]+[(-r+r*math.sin(q), -r+r*math.cos(q)) for q in np.linspace(0, math.pi/2, 6)]+[(.004*f, -r-(.36-r)*f) for f in np.linspace(.04, 1, 16)]
            G = []
            nz = maps.noise(1, n+1, 5, int(a_*100)+900)[0]*.0014+maps.noise(1, n+1, 22, int(a_*100)+901)[0]*.0018; chip = np.maximum(maps.noise(1, n+1, 6, int(a_*100)+77)[0]-1.55, 0)*.018
            for i, (o, z) in enumerate(pr): k = 1. if 1 <= i <= 6 else (.45 if i > 6 else 0); fine = np.asarray(rng.normal(0, .0007, n+1)) if i else 0; G.append(np.stack([X, -(dc+o+nz*k+fine-chip*k*.8), wz+z-chip*k*(1 if i < 8 else 0)], 1))
            G = np.array(G); tint = np.zeros(G.shape[:2]+(4,)); tint[..., 0] = dk+.55*np.clip(np.array([0]+[0]*6+list(np.linspace(0, 1, 16)))[:, None]-.05, 0, 1)*.6; tint[..., 3] = 1; h, w = G.shape[:2]; i = np.arange(h*w).reshape(h, w); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); cu.add(G.reshape(-1, 3), q); cu.A[-1] = tint.reshape(-1, 4)
def stops(P, rng):
    """Concrete wheel stops: painted, chipped, pinned with steel bars."""
    for x, blue in maps.STOPS:
        m = P['blue' if blue else 'yellow']; L, wd, ht = 1.83+rng.normal(0, .004), .150, .118; yaw = rng.normal(0, .009); d0 = 3.13+rng.normal(0, .02) if abs(x) < 3 else 3.36+rng.normal(0, .05); r = .010
        pr = [(-.075, 0), (-.0745, .02), (-.074, .040), (-.073, .055), (-.066, .066), (-.050, .101), (-.044, .112), (-.034, ht), (0, ht+.001), (.034, ht), (.044, .112), (.050, .101), (.066, .066), (.073, .055), (.074, .04), (.0745, .02), (.075, 0)]; pr = np.array(pr); t_ = np.linspace(0, len(pr)-1, 57); pr = np.stack([np.interp(t_, np.arange(len(pr)), pr[:, k]) for k in (0, 1)], 1); n = 230; U = np.linspace(-L/2, L/2, n)
        endk = np.clip((L/2-np.abs(U))/.085, 0, 1); hk = .44+.56*endk**.75; G = np.zeros((n, len(pr), 3)); G[..., 0] = U[:, None]; G[..., 1] = pr[None, :, 0]*(.86+.14*endk[:, None]); G[..., 2] = np.where(pr[None, :, 1] > ht*.44, ht*.44+(pr[None, :, 1]-ht*.44)*((hk-.44)/.56)[:, None], pr[None, :, 1])
        nz = maps.noise(n, len(pr), 5, int(x*50)+300, 9)*.0008+maps.noise(n, len(pr), 14, int(x*50)+301, 30)*.0012; ed = np.exp(-((pr[:, 1]-.108)/.010)**2)[None]*(.6+.4*endk[:, None])+(1-endk[:, None])*.7; cp = np.maximum(maps.noise(n, len(pr), 4, int(x*50)+302, 7)+.55*ed-1.55, 0)*.010*np.clip(ed+.15, 0, 1); N = np.zeros(G.shape); N[..., 1] = np.sign(pr[:, 0])*(np.abs(pr[:, 0])/.075)**2; N[..., 2] = np.clip(pr[:, 1]/ht, 0, 1)**2; N[..., 0] = np.sign(U)[:, None]*(1-endk[:, None]); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6); G = G+N*(nz-cp)[..., None]
        T_ = np.zeros(G.shape[:2]+(4,)); T_[..., 0] = np.clip(ed+cp*160, 0, 1.6)/1.6; T_[..., 1] = np.clip(np.exp(-((pr[None, :, 1]-.10)/.03)**2)*(pr[None, :, 0] < 0)*(.5+.5*np.exp(-((np.abs(U)-.62)/.22)**2))[:, None], 0, 1); T_[..., 2] = pr[None, :, 1]/ht; T_[..., 3] = 1
        c, s = math.cos(yaw), math.sin(yaw); XY = G[..., :2]@np.array([[c, s], [-s, c]]); G[..., 0] = XY[..., 0]+x; G[..., 1] = XY[..., 1]-d0; G[..., 2] += lz(G[..., 0], d0*np.ones(G.shape[:2]))-.004; h, w = G.shape[:2]; i = np.arange(h*w).reshape(h, w); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); m.add(G.reshape(-1, 3), q); m.A[-1] = T_.reshape(-1, 4)
        for e in (0, n-1): ctr = G[e].mean(0); m.grid(np.stack([np.broadcast_to(ctr, G[e].shape), G[e]]) if e == 0 else np.stack([G[e], np.broadcast_to(ctr, G[e].shape)]), a=(.5, .1, .5, 1))
        for sx in (-.56, .56): p = np.array([x+sx, -d0, float(lz(x, d0))+ht]); P['hole'].lathe([(0, .0012), (.016, .0012)], p, 2, 18); P['rust'].lathe([(0, .0035), (.0085, .0035), (.0095, .001)], p, 2, 14)
# ---------------------------------------------------------------- camera and picture
def camera(): cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .3; cam.clip_end = 60000; cam.sensor_width = 36.; co.rotation_mode = 'QUATERNION'; camera.o, camera.c = co, cam; camera.q = None
APER = .0045          # radius of the lens opening in metres, constant, so blur stays fixed to the world while the lens zooms
def pose(c, w, h, focus=None, key=None):
    co, cam = camera.o, camera.c; R, U, F = CAM.basis(c); co.location = c['pos']; q = Matrix(np.array([R, U, -F]).T.tolist()).to_quaternion()
    if camera.q is not None and q.dot(camera.q) < 0: q.negate()
    camera.q = q.copy(); co.rotation_quaternion = q; cam.angle_x = math.radians(c['hfov']); cam.shift_y = c['s']*h/w; cam.shift_x = c.get('sx', 0.); cam.dof.use_dof = focus is not None
    if focus: cam.dof.focus_distance = focus; cam.dof.aperture_fstop = (cam.lens/1000)/(2*APER); cam.dof.aperture_blades = 9; cam.dof.aperture_rotation = .3
    if key is not None:
        for o, k in ((co, 'location'), (co, 'rotation_quaternion'), (cam, 'lens'), (cam, 'shift_y'), (cam, 'shift_x')): o.keyframe_insert(k, frame=key)
def rdexr(f):
    """Picture, surface colour and surface direction of one raw render, nine channels."""
    import OpenEXR; c = {k: v for p in OpenEXR.File(f, separate_channels=True).parts for k, v in p.channels.items()}; g = lambda p, q: np.array(next(v for k, v in c.items() if k.endswith(p+'.'+q)).pixels, 'f4')
    return np.stack([g('Combined', q) for q in 'RGB']+[g('Denoising Albedo', q) for q in 'RGB']+[g('Denoising Normal', q) for q in 'XYZ'], -1)
_dn = {}
def denoise(x, threads):
    """Intel Open Image Denoise, the library inside Blender, on the finished whole frame: colour and direction are cleaned first and then guide the picture. Outside of Cycles it needs far less memory and leaves no seams between the parts of a frame."""
    import ctypes as ct, glob
    if not _dn:
        p = os.path.join(os.path.dirname(np.__file__), '..', 'bpy', 'lib', 'libOpenImageDenoise.so.2'); p = p if os.path.exists(p) else glob.glob(os.path.join(os.path.dirname(np.__file__), '..', 'bpy', '**', 'libOpenImageDenoise.so*'), recursive=True)[0]; L = ct.CDLL(os.path.abspath(p)); vp, cp, st, ci = ct.c_void_p, ct.c_char_p, ct.c_size_t, ct.c_int
        for n, a, r in (('oidnNewDevice', [ci], vp), ('oidnSetDeviceInt', [vp, cp, ci], None), ('oidnCommitDevice', [vp], None), ('oidnNewFilter', [vp, cp], vp), ('oidnSetSharedFilterImage', [vp, cp, vp, ci, st, st, st, st, st], None), ('oidnSetFilterBool', [vp, cp, ct.c_bool], None), ('oidnSetFilterInt', [vp, cp, ci], None), ('oidnCommitFilter', [vp], None), ('oidnExecuteFilter', [vp], None), ('oidnReleaseFilter', [vp], None), ('oidnGetDeviceError', [vp, ct.POINTER(cp)], ci)): q = getattr(L, n); q.argtypes = a; q.restype = r
        d = L.oidnNewDevice(1); L.oidnSetDeviceInt(d, b'numThreads', threads); L.oidnCommitDevice(d); _dn.update(L=L, d=d)
    L, d = _dn['L'], _dn['d']; h, w = x.shape[:2]; im = [np.ascontiguousarray(x[..., k:k+3], 'f4') for k in (0, 3, 6)]
    def run(inp, out, **flag):
        f = L.oidnNewFilter(d, b'RT')
        for n, a in list(inp.items())+[('output', out)]: L.oidnSetSharedFilterImage(f, n.encode(), a.ctypes.data, 3, w, h, 0, 0, 0)
        for n, v in flag.items(): L.oidnSetFilterBool(f, n.encode(), v)
        L.oidnSetFilterInt(f, b'maxMemoryMB', 1800); L.oidnCommitFilter(f); L.oidnExecuteFilter(f); L.oidnReleaseFilter(f); e = ct.c_char_p(); c = L.oidnGetDeviceError(d, ct.byref(e))
        if c: raise RuntimeError('denoiser: %s' % e.value)
    al, no = np.empty_like(im[1]), np.empty_like(im[2]); run(dict(albedo=im[1]), al); run(dict(normal=im[2]), no); o = np.empty_like(im[0]); run(dict(color=im[0], albedo=al, normal=no), o, hdr=True, cleanAux=True); return o
def shoot(w, h, spp, crop=None, blur=None, seed=5):
    """crop: x0, x1, y0, y1 as fractions from the top left. Returns the raw render: linear light, surface colour, surface direction."""
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; cy.samples = spp; cy.seed = seed; r.use_motion_blur = bool(blur); r.motion_blur_shutter = blur or .5; r.use_border = r.use_crop_to_border = crop is not None
    if crop: u, v = .5/w, .5/h; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = crop[0]+u*(crop[0] > 0), min(crop[1]+u, 1.), 1-crop[3]+v*(crop[3] < 1), min(1-crop[2]+v, 1.)      # half a pixel in, so rounding never loses a row
    f = os.path.join(tempfile.gettempdir() if not os.path.isdir('/dev/shm') else '/dev/shm', 'hd_%d.exr' % os.getpid()); r.filepath = f; bpy.ops.render.render(write_still=True); q = rdexr(f); os.remove(f); return q
# ---------------------------------------------------------------- film response
_ocio = {}
EV = .72            # exposure of the whole church part, in stops
WB = np.array([1.10, 1., .88], 'f4')      # camera set a little towards shade, as a phone or film camera would at dusk
def film(x, look='AgX - Medium High Contrast', ev=0.):
    """Linear light to display values through Blender's AgX."""
    import PyOpenColorIO as oc
    if look not in _ocio:
        import glob; cf = glob.glob(os.path.join(os.path.dirname(np.__file__), '..', 'bpy', '*', 'datafiles', 'colormanagement', 'config.ocio'))[0]; c = oc.Config.CreateFromFile(cf); g = oc.LookTransform(src='Linear Rec.709', dst='AgX Base sRGB', looks=look) if look else oc.ColorSpaceTransform(src='Linear Rec.709', dst='AgX Base sRGB'); _ocio[look] = c.getProcessor(g).getDefaultCPUProcessor()
    a = np.ascontiguousarray((np.maximum(x[..., :3], 0)*WB*2**(ev+EV)).astype('f4')).copy(); _ocio[look].applyRGB(a); return np.clip(a, 0, 1)
def glare(x, W):
    """Light that scatters inside a real lens before it reaches the film: a little over two percent, most of it close by, round and soft, never a star or a ring. x linear light."""
    k = W/3840; o = x*np.float32(.977); h, w = x.shape[:2]; p = np.minimum(x, 400.)
    for sg, am in ((2.6*k, .0135), (15.*k, .0055), (72.*k, .0028), (330.*k, .0012)):
        n = max(1, int(sg/4)); q = cv2.resize(p, (max(w//n, 1), max(h//n, 1)), interpolation=cv2.INTER_AREA) if n > 1 else p; q = cv2.GaussianBlur(q, (0, 0), max(sg/n, .3)); o = o+np.float32(am)*(cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR) if n > 1 else q)
    return o.astype('f4')
def lens(x, W, seed, grain=.010, full=(1., 0., 0.)):
    """What a real lens and sensor add after the film curve: slight softness and fine grain. x display values."""
    k = W/3840; s = .55*max(k, .35); y = cv2.GaussianBlur(x, (0, 0), s) if s > .2 else x; r = np.random.default_rng(seed); g = r.normal(size=x.shape[:2]).astype('f4'); g = cv2.GaussianBlur(g, (0, 0), .62) if k > .7 else g*.6; g /= g.std(); c = r.normal(size=x.shape).astype('f4'); c = cv2.GaussianBlur(c, (0, 0), .8); c /= c.std(); l = y.mean(-1); amp = grain*(.35+1.3*np.sqrt(np.clip(l, 0, 1))*(1-.55*l)); return np.clip(y+(g*amp)[..., None]+c*amp[..., None]*.35, 0, 1)
def save(p, x): os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); cv2.imwrite(p+'.tmp.png', (np.clip(x, 0, 1)*255+.5).astype('u1')[..., ::-1]); os.replace(p+'.tmp.png', p)
# ---------------------------------------------------------------- assembly
def church(MT, PAR, near=True, rng=None):
    rng = rng or np.random.default_rng(8); col = coll('church'); P = front.build(bpy, MT, col); inf = front.interior(P, bpy, col, rng)
    for k in ('yellow', 'blue', 'rust', 'plamp'): P[k] = M(k, k, k in ('yellow', 'blue'))
    walk(P, rng); stops(P, rng); porch_lamps(P, col); put(P, MT, col)
    for x, y, z in inf['spots']: lamp(col, 'SPOT', (x, y, z-.03), 62. if y > .3 else 40., .055, WARM, 128, .75)
    for x in (-13.4, -11.6, 21.2, 23.1): lamp(col, 'SPOT', (x, 2.2, 2.77), 34., .055, WARM, 128, .75, tag='west')
    for i, (x, z) in enumerate(((-10.26, 4.20), (-6.24, 5.19), (15.94, 5.08), (18.03, 4.05))): lamp(col, 'AREA', (x, -.165, z-.09), 8.5, .36, (1., .72, .46), 150, rot=(math.radians(-32), 0, 0), sy=.14, tag='pack%d' % i)
    return col, P, inf
def porch_lamps(P, col):
    for s in (-1, 1):
        x, y = s*5.12, -1.12; P['white'].rbox(x-.165, x+.165, y-.165, y+.165, 3.022, 3.046, r=.004); P['plamp'].rbox(x-.150, x+.150, y-.150, y+.150, 2.945, 3.024, r=.020, seg=4); k = 'porchL' if s < 0 else 'porchR'; c_ = (1., .69, .41)      # the light leaves the milky box on all five sides, so the ceiling beside it is the brightest part of the porch
        lamp(col, 'AREA', (x, y, 2.940), 38., .27, c_, 178, sy=.27, tag=k)
        for a in range(4): lamp(col, 'AREA', (x+.158*math.cos(a*math.pi/2), y+.158*math.sin(a*math.pi/2), 2.981), 6., .27, c_, 178, rot=(math.pi/2, 0, a*math.pi/2+math.pi/2), sy=.062, tag=k)
def more_mats(MT, PAR):
    MT['lot'] = lot_mat(PAR); t = mats.T(bpy, 'rust'); MT['rust'] = t.out(t.bsdf(t.mix(t.noise(t.P, 200., 3), (.10, .035, .015), (.05, .03, .022)), .8)); t = mats.T(bpy, 'plamp'); x, y, z = t.sep(t.P); dx = t.sub(t.m('ABSOLUTE', x), 5.12); dy = t.add(y, 1.12); r2 = t.add(t.mul(dx, dx), t.mul(dy, dy)); on = t.mix(t.m('GREATER_THAN', x, 0.), t.vec(*(PAR['porchL'](t),)*3), t.vec(*(PAR['porchR'](t),)*3)); e = t.n('Emission', None, Color=(1., .75, .50), Strength=t.mul(t.mul(on, 34.), t.add(.45, t.m('EXPONENT', t.mul(r2, -90.))))).outputs[0]; MT['plamp'] = t.out(t.n('AddShader', None, i0=t.bsdf((.62, .60, .55), .4), i1=e).outputs[0])
