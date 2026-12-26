"""Builds the Blender scene: church, lot, evening sky, lamps, and the render helpers."""
import warnings; warnings.simplefilter('ignore')
import math, os, sys, time, tempfile
import numpy as np, cv2
import bpy
from mathutils import Matrix
from geo import *
import geo, front, mats, maps
sys.path.insert(0, os.path.join(HERE, '..', '..'))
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
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = .012; cy.adaptive_min_samples = 24; cy.max_bounces = 7; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 6; cy.transparent_max_bounces = 10; cy.sample_clamp_indirect = 6.; cy.caustics_reflective = cy.caustics_refractive = False; cy.use_light_tree = True; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'; cy.pixel_filter_type = 'BLACKMAN_HARRIS'; cy.filter_width = 1.35
    sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'Raw'; r = sc.render.image_settings; r.file_format = 'OPEN_EXR'; r.color_depth = '32'; r.exr_codec = 'NONE'; r.color_mode = 'RGBA'; sc.view_layers[0].cycles.denoising_store_passes = False
    g = bpy.data.node_groups.new('Params', 'ShaderNodeTree'); o = g.nodes.new('NodeGroupOutput')
    for k, v in (('lamp', 0.), ('pack', 0.), ('porch', 0.), ('street', 0.), ('city', 0.), ('air', 0.), ('pool', 0.)): g.interface.new_socket(k, in_out='OUTPUT', socket_type='NodeSocketFloat'); n = g.nodes.new('ShaderNodeValue'); n.outputs[0].default_value = v; g.links.new(n.outputs[0], o.inputs[k]); VAL[k] = n
    def par(k): return lambda t: (lambda n: (setattr(n, 'node_tree', g), n.outputs[k])[1])(t.t.nodes.new('ShaderNodeGroup'))
    return {k: par(k) for k in VAL}
def coll(name): c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
def put(Ms, MT, col):
    for k, m in Ms.items():
        if not m.V: continue
        V, F, bad, C = m.arrays(); T_ = tri_of(bad); mesh(bpy, 'ch_'+k, V, F, MT[k], m.smooth, T_, C if k in ('tile', 'conc', 'curb', 'yellow', 'blue', 'lens', 'plamp') else None, col=col)
# ---------------------------------------------------------------- evening sky
SUN_AZ = 292.; SUN_EL = -4.4
def world():
    w = bpy.data.worlds.new('dusk'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = [n for n in t.nodes if n.type == 'BACKGROUND'][0]; q = t.nodes.new('ShaderNodeTexSky'); q.sky_type = 'MULTIPLE_SCATTERING'; q.sun_disc = False; q.sun_elevation = math.radians(SUN_EL); q.sun_rotation = math.radians(SUN_AZ); q.altitude = 620; q.air_density = 1.; q.aerosol_density = 1.6; q.ozone_density = 1.
    h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .80; t.links.new(q.outputs[0], h.inputs['Color'])
    # thin dusty veil near the horizon that lifts the dark earth shadow band, and a floor colour below it
    tc = t.nodes.new('ShaderNodeTexCoord'); sx = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], sx.inputs[0]); mr = t.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'; mr.inputs[1].default_value = -.02; mr.inputs[2].default_value = .16; mr.inputs[3].default_value = .55; mr.inputs[4].default_value = 0.; t.links.new(sx.outputs[2], mr.inputs[0])
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(mr.outputs[0], mx.inputs[0]); t.links.new(h.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.112, .104, .120, 1); g = t.nodes.new('ShaderNodeMix'); g.data_type = 'RGBA'; g.blend_type = 'MULTIPLY'; g.inputs[0].default_value = 1.; g.inputs[7].default_value = (1.06, 1.045, .90, 1); t.links.new(mx.outputs[2], g.inputs[6]); t.links.new(g.outputs[2], bg.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024; world.bg = bg; world.k = 7.0
def glow(k, night=0.):
    """How strongly the afterglow burns above the western ranges: 1 as the camera leaves the bright valley, 0 once the eye has settled on the lot. night: the blue goes out of the sky."""
    n = world.bg.id_data.nodes; h = [q for q in n if q.type == 'HUE_SAT'][0]; m = [q for q in n if q.type == 'MAP_RANGE'][0]; x = [q for q in n if q.type == 'MIX' and q.blend_type == 'MIX'][0]
    h.inputs['Saturation'].default_value = (.80+GLOW[0]*k)*(1-night)+.34*night; m.inputs[3].default_value = .55+GLOW[1]*k; m.inputs[2].default_value = .16+GLOW[2]*k; x.inputs[7].default_value = tuple(a+(b-a)*k for a, b in zip((.112-.012*night, .104, .120+.006*night), GLOW[3]))+(1.,)
GLOW = [.20, .14, .02, (.36, .145, .085)]
def quiet():
    """Glowing surfaces are only looked at. The light itself comes from the lamps beside them, which is far cleaner."""
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
def light(amb, warm, street=None):
    """amb: evening sky, 1 is the level at 45 s. warm: lamps, 0 to 1."""
    world.bg.inputs[1].default_value = amb*world.k; VAL['air'].outputs[0].default_value = amb; VAL['lamp'].outputs[0].default_value = 16*warm; VAL['pack'].outputs[0].default_value = 8.*warm; VAL['porch'].outputs[0].default_value = 5.*warm
    if street is not None: VAL['street'].outputs[0].default_value = street
    for l, p, k in LAMPS: l.energy = p*(warm if k == 'w' else (street or 0.))
def lamp(col, kind, loc, power, size=.06, color=(1., .66, .36), angle=None, blend=.6, rot=(0, 0, 0), sy=None, tag='w'):
    l = bpy.data.lights.new('lamp', kind); l.color = color; l.energy = 0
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
def fan_w(s):
    """Half width of the fan at s metres before the resting camera: wide at its feet, then 37 degrees to each side."""
    s = np.asarray(s, float); return np.maximum(.7536*s, np.minimum(1.1918*s, 1.96))
def lot_near(MT, col, cam_y=25.285, s0=.30, fine=1.):
    """Fan shaped mesh seen from the resting camera: fine where the lens is close, coarser beyond. fine: how many times closer the columns stand
    inside the middle 19 degrees, where the long lens looks and single stones break the skyline of the surface."""
    SA = [Sampler(CACHE+'asphalt_floor_height.png', 2.35), Sampler(mats.PH+'asphalt_04/Displacement.png', 4.04)]; ck = cv2.imread(CACHE+'lot_crack.png')[..., 2].astype('f4')/255
    wide = max(1., 1/fine); fine = max(fine, 1.); e = lambda s: np.maximum(.0032, .00078*s)*wide; S = [s0]
    while S[-1] < cam_y-2.35: S.append(S[-1]+(1.75 if fine > 1 else 1.25)*float(e(S[-1])))
    S = np.array(S)
    # rings of constant column count, stitched where the count changes
    br = [s0, .55, 1., 1.6, 2.6, 4.2, 7., 11., 16., S[-1]+.01]; Vs, Fs, n0 = [], [], 0
    for a, b in zip(br, br[1:]):
        k = np.where((S >= a-1e-9) & (S <= b))[0]
        if len(k) < 2: continue
        if k[-1]+1 < len(S): k = np.append(k, k[-1]+1)
        first = k[0] > 0
        if first: k = np.insert(k, 0, k[0]-1)                         # each ring begins under the end of the nearer one, so no gap shows
        ss_ = S[k]; w0 = float(fan_w(ss_[0])/ss_[0]); th = math.atan(w0); nc = int(2*th*ss_[0]/float(e(ss_[0]))*1.0)+1; an = np.linspace(-th, th, nc)
        if fine > 1: t1 = math.radians(18.); n1 = int(nc*t1/th*fine); n2 = int(nc*(1-t1/th)/2*.8)+1; an = np.concatenate([np.linspace(-th, -t1, n2, endpoint=False), np.linspace(-t1, t1, n1, endpoint=False), np.linspace(t1, th, n2+1)]); nc = len(an)
        X = fan_w(ss_)[:, None]*np.tan(an)[None]/w0; Dd = np.repeat((cam_y-ss_)[:, None], nc, 1); ee = np.repeat(np.asarray(e(ss_))[:, None], nc, 1); c = lotmap(ck, X, Dd); Z = lz(X, Dd)+lot_height(X, Dd, ee/fine, SA, c); Z[-1 if k[-1]+1 < len(S) else len(Z):] += .0003; Z[:int(first)] -= .003; edge = np.minimum((fan_w(ss_)[:, None]-np.abs(X))/ss_[:, None], (ss_[:, None]-s0)*1.5/ss_[:, None]); Z -= .06*(1-spec.smooth(edge, 0., .10))      # the rim slips under the plain ground sheet
        i = np.arange(X.size).reshape(X.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1); keep = (Dd[:-1, :-1] > curb_d(X[:-1, :-1])-.06) | (np.abs(X[:-1, :-1]) < 3.75); q = q[keep]; Vs.append(np.stack([X, -Dd, Z], -1).reshape(-1, 3)); Fs.append(q.reshape(-1, 4)+n0); n0 += X.size
    V, F = np.concatenate(Vs), np.concatenate(Fs); print('lot fan %d vertices' % len(V), flush=True); return mesh(bpy, 'lot_near', V, F, MT['lot'], True, col=col)
def lot_mat(PAR):
    t = mats.T(bpy, 'lot'); P = t.P; x, y, z = t.sep(P); u = t.m('DIVIDE', t.sub(x, maps.LX0), maps.LX1-maps.LX0); v = t.sub(1., t.m('DIVIDE', t.sub(t.mul(y, -1.), maps.LD0), maps.LD1-maps.LD0)); uv = t.vec(u, v); r, g, b = t.rgb(t.tex(CACHE+'lot_tone.png', uv, ext='EXTEND')); c1, c2, c3 = t.rgb(t.tex(CACHE+'lot_crack.png', uv, ext='EXTEND'))
    A4 = mats.PH+'asphalt_04/Diffuse.jpg'; a = t.tex(A4, t.mapv(P, 1/4.04), True); a2 = t.tex(A4, t.mapv(P, 1/3.7, (0, 0, 1.1), (.3, .6, 0)), True); k = t.mr(t.noise(P, .45, 5), .44, .56); c = t.mix(k, a, a2); ag = t.tex(mats.PH+'asphalt_floor/Diffuse.jpg', t.mapv(P, 1/2.35, (0, 0, .347)), True); lum = t.n('RGBToBW', i0=ag).outputs[0]
    c = t.hsv(c, .5, .75, 1.12); c = t.scale(c, t.mr(lum, .08, .42, .72, 1.38, False)); 
    for sc_, lo, hi, cut, off in ((78., .42, 1.95, .50, 0.), (131., .55, 1.7, .42, 5.3)):      # bare stones, about 12 and 7 mm, where the tar has worn off them
        vn = t.n('TexVoronoi', dict(voronoi_dimensions='2D'), Vector=t.mapv(P, 1., (0, 0, off), (off, off, 0)), Scale=sc_); q1, q2, q3 = t.rgb(vn.outputs['Color']); on = t.mul(t.mr(vn.outputs['Distance'], .30, .48, 1., 0.), t.m('GREATER_THAN', q2, cut)); c = t.scale(c, t.m('MULTIPLY_ADD', on, t.sub(t.mr(t.mul(q1, q1), 0., 1., lo, hi, False), 1.), 1.))
    c = t.scale(c, t.mul(r, 2.)); c = t.mix(t.mul(b, .7), c, (.12, .075, .045)); c = t.mix(t.mul(c2, .42), c, (.085, .072, .058)); deb = t.mr(t.noise(P, 70., 4, .7), .45, .62); c = t.mix(t.m('MULTIPLY', c1, 1., clamp=True), c, t.mix(deb, (.018, .016, .014), (.13, .105, .075)))
    pn = t.noise(P, 30., 5, .65); white = t.scale((.56, .555, .53), t.mr(pn, .3, .7, .78, 1.06)); c = t.mix(t.mul(g, .93), c, white); c = t.mix(t.mul(c3, .85), c, (.05, .16, .30)); rough = t.mix(g, t.vec(.86, .86, .86), (.62, .62, .62)); d1 = t.tex(CACHE+'asphalt_floor_height.png', t.mapv(P, 1/2.35, (0, 0, .347))); d2 = t.tex(mats.PH+'asphalt_04/Displacement.png', t.mapv(P, 1/4.04)); nr = t.bump(t.add(d1, t.mul(d2, .7)), .0034); nr = t.bump(t.mul(c1, -1.), .003, 1., nr); return t.out(t.bsdf(t.scale(c, 1.28), rough, nr, spec=.42), (.185, .172, .155))
def walk(P, rng):
    """Concrete walk in slabs, with its curb face, joints, chips and the short ramps beside the tower."""
    co, cu = P['conc'], P['curb']; xs = [XW-.6]
    while xs[-1] < XE+4.: xs.append(xs[-1]+1.524)
    for a, b in zip(xs, xs[1:]):
        if -3.72 < (a+b)/2 < 3.72 and abs(a) < 4.4 and abs(b) < 4.4: continue
        a_, b_ = a+.003, b-.003
        if a < -3.70 < b: b_ = -3.70
        if a < 3.70 < b: a_ = 3.70
        n = max(2, int((b_-a_)/.05)); X = np.linspace(a_, b_, n+1); dz = rng.normal(0, .0015); tl = rng.normal(0, .0012); dk = float(np.clip(rng.normal(.10, .10), 0, .4))
        dc = curb_d(X); wz = np.interp(X, [-18, -8, 0, 8, 16, 27, 31], [.165, .185, .165, .145, .09, .02, 0]); prof = []
        for f in np.linspace(0, 1, 34): prof.append((f, 0))
        G = np.stack([np.stack([X, -(dc-.155)*f, wz+dz+tl*(f-.5)-.012*f+wob(np.stack([X, 0*X+f, 0*X], 1), .0012)], 1) for f in np.linspace(0, 1, 34)][::-1]); co.grid(G, a=(dk, 0, 0, 1))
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
    camera.q = q.copy(); co.rotation_quaternion = q; cam.angle_x = math.radians(c['hfov']); cam.shift_y = c['s']*h/w; cam.dof.use_dof = focus is not None
    if focus: cam.dof.focus_distance = focus; cam.dof.aperture_fstop = (cam.lens/1000)/(2*APER); cam.dof.aperture_blades = 9; cam.dof.aperture_rotation = .3
    if key is not None:
        for o, k in ((co, 'location'), (co, 'rotation_quaternion'), (cam, 'lens'), (cam, 'shift_y')): o.keyframe_insert(k, frame=key)
def rdexr(f):
    import OpenEXR; p = OpenEXR.File(f).parts[0].channels
    for k in p:
        if k in ('RGBA', 'RGB'): return np.array(p[k].pixels)
    ks = {k.split('.')[-1]: k for k in p}; return np.stack([p[ks[c]].pixels for c in 'RGBA' if c in ks], -1)
def shoot(w, h, spp, crop=None, blur=None, seed=5):
    """crop: x0, x1, y0, y1 as fractions from the top left. Returns linear light."""
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; cy.samples = spp; cy.seed = seed; r.use_motion_blur = bool(blur); r.motion_blur_shutter = blur or .5; r.use_border = r.use_crop_to_border = crop is not None
    if crop: u, v = .5/w, .5/h; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = crop[0]+u*(crop[0] > 0), min(crop[1]+u, 1.), 1-crop[3]+v*(crop[3] < 1), min(1-crop[2]+v, 1.)      # half a pixel in, so rounding never loses a row
    f = os.path.join(tempfile.gettempdir() if not os.path.isdir('/dev/shm') else '/dev/shm', 'hd_%d.exr' % os.getpid()); r.filepath = f; bpy.ops.render.render(write_still=True); q = rdexr(f); os.remove(f); return q.astype('f4')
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
def lens(x, W, seed, grain=.010, full=(1., 0., 0.)):
    """What a real lens and sensor add after the film curve: slight softness and fine grain. x display values."""
    k = W/3840; s = .55*max(k, .35); y = cv2.GaussianBlur(x, (0, 0), s) if s > .2 else x; r = np.random.default_rng(seed); g = r.normal(size=x.shape[:2]).astype('f4'); g = cv2.GaussianBlur(g, (0, 0), .62) if k > .7 else g*.6; g /= g.std(); c = r.normal(size=x.shape).astype('f4'); c = cv2.GaussianBlur(c, (0, 0), .8); c /= c.std(); l = y.mean(-1); amp = grain*(.35+1.3*np.sqrt(np.clip(l, 0, 1))*(1-.55*l)); return np.clip(y+(g*amp)[..., None]+c*amp[..., None]*.35, 0, 1)
def save(p, x): os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); cv2.imwrite(p+'.tmp.png', (np.clip(x, 0, 1)*255+.5).astype('u1')[..., ::-1]); os.replace(p+'.tmp.png', p)
# ---------------------------------------------------------------- assembly
def church(MT, PAR, near=True, rng=None):
    rng = rng or np.random.default_rng(8); col = coll('church'); P = front.build(bpy, MT, col); inf = front.interior(P, bpy, col, rng)
    for k in ('yellow', 'blue', 'rust', 'plamp'): P[k] = M(k, k, k in ('yellow', 'blue'))
    walk(P, rng); stops(P, rng); porch_lamps(P, col); put(P, MT, col)
    for x, y, z in inf['spots']: lamp(col, 'SPOT', (x, y, z-.03), 120. if y > .3 else 66., .055, (1., .64, .34), 128, .75)
    for x in (-13.4, -11.6): lamp(col, 'SPOT', (x, 2.2, 2.77), 42., .055, (1., .64, .34), 128, .75)
    for x, z in ((-10.26, 4.20), (-6.24, 5.19), (15.94, 5.08), (18.03, 4.05)): lamp(col, 'AREA', (x, -.17, z-.09), 7., .36, (1., .70, .42), 150, rot=(math.radians(-32), 0, 0), sy=.14)
    return col, P, inf
def porch_lamps(P, col):
    for s in (-1, 1):
        x, y = s*5.12, -1.12; P['white'].rbox(x-.165, x+.165, y-.165, y+.165, 3.022, 3.046, r=.004); P['plamp'].rbox(x-.150, x+.150, y-.150, y+.150, 2.945, 3.024, r=.020, seg=4); lamp(col, 'AREA', (x, y, 2.935), 62., .28, (1., .66, .37), 176, sy=.28)
def more_mats(MT, PAR):
    MT['lot'] = lot_mat(PAR); t = mats.T(bpy, 'rust'); MT['rust'] = t.out(t.bsdf(t.mix(t.noise(t.P, 200., 3), (.10, .035, .015), (.05, .03, .022)), .8)); t = mats.T(bpy, 'plamp'); x, y, z = t.sep(t.P); dx = t.sub(t.m('ABSOLUTE', x), 5.12); dy = t.add(y, 1.12); r2 = t.add(t.mul(dx, dx), t.mul(dy, dy)); e = t.n('Emission', None, Color=(1., .68, .39), Strength=t.mul(PAR['porch'](t), t.add(.34, t.m('EXPONENT', t.mul(r2, -115.))))).outputs[0]; MT['plamp'] = t.out(t.n('AddShader', None, i0=t.bsdf((.62, .60, .55), .4), i1=e).outputs[0])
