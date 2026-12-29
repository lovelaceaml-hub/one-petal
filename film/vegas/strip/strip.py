"""One Petal, Las Vegas from the air at dusk, 33.4 to 41.8 s. Called by film/vegas/render.py, and can be called alone:
python strip.py --start F0 --end F1 --step K --size 3840x2160 --out DIR [--quality draft|final] [--threads N] [--spp N] [--crop x0,x1,y0,y1] [--at T]
F are global frame numbers at 24 fps, F1 is exclusive. A frame that exists is passed over. --crop renders only a part (fractions of the frame from the top left)."""
import warnings; warnings.simplefilter('ignore')
import argparse, math, os, resource, sys, time
ap = argparse.ArgumentParser(); ap.add_argument('--start', type=int); ap.add_argument('--end', type=int); ap.add_argument('--step', type=int, default=1); ap.add_argument('--size', default='640x360'); ap.add_argument('--out', required=True); ap.add_argument('--quality', choices=('draft', 'final'), default='final'); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--spp', type=int, default=0); ap.add_argument('--force', action='store_true'); ap.add_argument('--crop', default=''); ap.add_argument('--raw', action='store_true')
a = ap.parse_args(); NT = a.threads or os.cpu_count(); os.environ['NUMBA_NUM_THREADS'] = str(NT); HERE = os.path.dirname(os.path.abspath(__file__)); os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(HERE, 'cache', 'numba'))
import numpy as np, cv2
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', '..')]
import spec, path as P
smooth, mix, FPS = spec.smooth, spec.mix, spec.FPS; W, H = map(int, a.size.split('x')); name = lambda f: os.path.join(a.out, '%05d.png' % f)
F0 = 802 if a.start is None else max(a.start, 802); F1 = 1004 if a.end is None else min(a.end, 1004); todo = [f for f in range(F0, F1, a.step) if a.force or not os.path.exists(name(f))]
if not todo: print('nothing to do'); sys.exit()
os.makedirs(a.out, exist_ok=True); SPP = a.spp or dict(draft=8, final=64 if W < 2500 else 28)[a.quality]
import scene_strip as SC, shine as G; S, VAL = SC.S, SC.VAL; bpy = SC.bpy
# ---- light over time: from the dark crest slowly up to an even dusk at 39 s, which stays until the church part takes over at the same level (its amb starts at .42)
def amb(t): return float(.42*mix(.16, .55, smooth(t, 33.75, 34.4))*mix(1., 1/.55, smooth(t, 34.2, 39.0)))
def on(t): return float(smooth(t, 33.8, 34.25))         # the lamps behind the crest
POOL, CITY, POINT = .16, .85, .0135
def shut(t): return .4-.10*float(smooth(t, 41.5, 41.9))
def levels(t):
    S.glow(1., 0.); [setattr(n.inputs['Saturation'], 'default_value', float(mix(.78, .90, smooth(t, 40.2, 41.8)))) for n in S.world.bg.id_data.nodes if n.type == 'HUE_SAT'];      # light from the whole sky is grayer than the sky the eye sees
    S.light(amb(t), 0., float(smooth(t, 37.8, 41.8))); VAL['pool'].outputs[0].default_value = POOL*on(t); VAL['city'].outputs[0].default_value = CITY*on(t); VAL['air'].outputs[0].default_value = amb(t)*float(mix(.42, .90, smooth(t, 39.6, 41.8)))
def move(t):
    p, z, u = CT.tr.at(t); k = CT.cn; me = CT.co.data; me.vertices.foreach_set('co', np.c_[p, z+.06][k].astype('f4').ravel()); me.attributes['rot'].data.foreach_set('value', np.arctan2(u[:, 1], u[:, 0])[k].astype('f4')); me.update(); CT.co.update_tag()
def points(f, w, h):
    t = f/FPS; sh = shut(t)/2/FPS; ts = np.linspace(t-sh, t+sh, 6); CA = np.stack([G.cam_rays(P.cam(x), w, h, P) for x in ts]); us = w/3840; sig = max(.62*us*1.15, .50); c = P.cam(t)['pos']; b0, b1 = G.beams(CT.tr, ts[0], c), G.beams(CT.tr, ts[-1], c)
    L0 = np.concatenate([CT.F, b0]).astype('f8'); L1 = np.concatenate([CT.F, b1]).astype('f8'); K = POINT*on(t)
    # From high up the distant street grid is visible. As the lens comes
    # down, roofs hide a growing fraction of those points.
    if f > 970:
        d = np.linalg.norm(L0[:, :2] - c[:2], axis=1)
        fade = 1 - .30*float(smooth(f, 970, 1004))*smooth(d, 240., 1800.)
        L0[:, 6] *= fade
        L1[:, 6] *= fade
    e = G.splat(L0, L1, CA, w, h, CT.hg, G.LX0, G.LY1, G.LM, K*1000., sig, 8500., NT, 4.)
    for i in range(3):                                   # the glass of the lens: a tight foot and a very faint wide one, no stars
        b = np.minimum(e[..., i], 40.); f = lambda r: cv2.GaussianBlur(b, (0, 0), r*us) if r*us > .3 else b
        e[..., i] *= .90; e[..., i] += f(3.)*.075; e[..., i] += f(14.)*.022
    return e
def lens(x, seed, grain=.0085):
    """Softness and grain as in the church scene (scene.lens), in place, one colour at a time, because a 4K frame has to fit in 10 GB."""
    k = W/3840; s = .55*max(k, .35); r = np.random.default_rng(seed); no = lambda blur: (lambda n: n/n.std())(cv2.GaussianBlur(r.standard_normal(x.shape[:2], dtype='f4'), (0, 0), blur) if blur else r.standard_normal(x.shape[:2], dtype='f4'))
    if s > .2:
        for i in range(3): x[..., i] = cv2.GaussianBlur(x[..., i], (0, 0), s)
    l = (x[..., 0]+x[..., 1]+x[..., 2])/3; amp = grain*(.35+1.3*np.sqrt(np.clip(l, 0, 1))*(1-.55*l)); del l; g = no(.62 if k > .7 else 0)
    if k <= .7: g *= 1.
    for i in range(3): x[..., i] += (g+.35*no(.8))*amp
    return np.clip(x, 0, 1, out=x)
_inv = {}
def unfilm(c):
    """Scene light that the film curve turns into the display colours c (rows of three)."""
    x = np.maximum(c, .004).astype('f4')**2.2*.4
    for _ in range(90): x = np.clip(x*((c+.002)/(S.film(x[None])[0]+.002))**.9, 1e-6, 40)
    return x
# How much of the join's sky is left, at these frames. Fitted on the finished colours, so that the top of the sky gets brighter by the same small step every second
# (red 32 at 817, 57 at 850, 94 at 900, 120 at 936) and never darker. A plain curve does not do that, because the camera turns toward the glow on the way.
SKY_F, SKY_K = (802, 810, 817, 826, 838, 850, 863, 876, 888, 900, 912, 924, 936, 948), (1., 1., .982, .722, .568, .365, .195, .149, .198, .229, .197, .111, .017, 0.)
def join_left(t): return float(np.mean([np.interp((t+d)*24, SKY_F, SKY_K) for d in np.linspace(-.3, .3, 13)]))
def sky_join(sky0, t, h, w, crop):
    """At the join the sky takes the colours both sides agreed on, spec.C, on the picture itself."""
    k = join_left(t)
    if k <= 0: return sky0
    c = P.cam(t)
    R, U, Fw = P.basis(c)
    fx = .5/np.tan(np.radians(c['hfov']/2))
    x0, x1, y0, y1 = crop or (0, 1, 0, 1)
    u = (x0+(np.arange(w)+.5)/w*(x1-x0)-.5)/fx
    v = -(y0+(np.arange(h)+.5)/h*(y1-y0)-.5-c['s'])/(fx*W/H)
    # The warm band belongs to the visible horizon. Roll and pitch it
    # with the rays that reach the actual sky and the mountains.
    z = u[None, :]*R[2] + v[:, None]*U[2]
    el = np.degrees(np.arcsin(Fw[2]) + np.arctan2(z, np.hypot(*Fw[:2])))
    if 'dusk' not in _inv:
        top, low, mid = [np.array(q, 'f4')/255 for q in (spec.C['dusk_top'], spec.C['dusk_low'], (70, 58, 78))]
        heights = np.linspace(0., 60., 1201)
        g, m = np.exp(-heights[:, None]/2.35), np.exp(-(heights[:, None]/9.)**1.5)
        _inv['dusk'] = heights, unfilm(((top*(1-m)+mid*m)*(1-g)+low*g).astype('f4'))
    heights, colours = _inv['dusk']
    band = np.stack([np.interp(el, heights, ch) for ch in colours.T], -1).astype('f4')
    return np.exp(np.log(sky0+1e-5)*(1-k)+np.log(band+1e-5)*k).astype('f4')
def set_sky(t):
    """The sky the camera sees, laid behind the city inside the render, so that roofs and ranges have clean edges against it."""
    h, w = H//4, W//4; p = np.ones((h, w, 4), 'f4'); p[..., :3] = sky_join(SKY(t, None, (h, w)), t, h, w, None); nt = bpy.context.scene.world.node_tree
    if 'SkyPic' not in nt.nodes:
        n = nt.nodes.new('ShaderNodeTexImage'); n.name = 'SkyPic'; n.extension = 'EXTEND'; n.interpolation = 'Linear'; nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Window'], n.inputs[0]); b = nt.nodes.new('ShaderNodeBackground'); nt.links.new(n.outputs[0], b.inputs[0]); m = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(nt.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], m.inputs[0]); nt.links.new(S.world.bg.outputs[0], m.inputs[1]); nt.links.new(b.outputs[0], m.inputs[2]); nt.links.new(m.outputs[0], [q for q in nt.nodes if q.type == 'OUTPUT_WORLD'][0].inputs[0])
    n = nt.nodes['SkyPic']; old = n.image; im = bpy.data.images.new('sky%.4f' % t, w, h, float_buffer=True, is_data=True); im.pixels.foreach_set(p[::-1].ravel()); im.update(); im.pack(); n.image = im
    if old: bpy.data.images.remove(old)
def frame(f):
    t = f/FPS; levels(t); move(t); CT.fine(f >= 858); set_sky(t); CT.show([P.cam((f+u)/FPS) for u in (-.5, 0, .5)])
    for o in (S.camera.o, S.camera.c): o.animation_data_clear()
    S.camera.q = None
    for u in (f-.5, f-.25, f, f+.25, f+.5): S.pose(P.cam(u/FPS), W, H, None, key=u)
    for o in (S.camera.o, S.camera.c):
        for lay in o.animation_data.action.layers:
            for st in lay.strips:
                for bag in st.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    bpy.context.scene.frame_set(f); crop = tuple(map(float, a.crop.split(','))) if a.crop else None; parts = 1 if crop or W < 2400 else 4; t1 = time.time()
    if parts == 1: q = S.shoot(W, H, SPP, crop, shut(t))
    else:
        o = 40; q = np.zeros((H, W, 3), 'f4'); g = lambda x, y, m: np.minimum(np.where(x > 0, (np.arange(y-x)+.5)/(2*o), 1), np.where(y < m, (y-x-np.arange(y-x)-.5)/(2*o), 1)).clip(0, 1).astype('f4')
        for j in range(parts):
            for i in range(3):
                x0, x1, y0, y1 = max(W*i//3-o, 0), min(W*(i+1)//3+o, W), max(H*j//parts-o, 0), min(H*(j+1)//parts+o, H); r = S.shoot(W, H, SPP, (x0/W, x1/W, y0/H, y1/H), shut(t)); k = g(y0, y1, H)[:, None, None]*g(x0, x1, W)[None, :, None]; r = r[..., :3]*k; q[y0:y1, x0:x1] += r; del r      # the ramps of neighbours add up to one
    t2 = time.time(); x = q[..., :3].copy(); del q; e = points(f, W, H)
    if crop: y0, x0 = int(round(crop[2]*H)), int(round(crop[0]*W)); e = e[y0:y0+x.shape[0], x0:x0+x.shape[1]]
    if a.raw: np.savez(name(f)+'.npz', x=x, e=e)
    x += e; del e; d = np.empty_like(x)
    for j in range(0, len(x), 180): d[j:j+180] = S.film(x[j:j+180])
    del x; d = lens(d, f); S.save(name(f), d); print('frame %d %.1f s (picture %.1f, lights %.1f), peak %.2f GB' % (f, time.time()-t1, t2-t1, time.time()-t2, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6), flush=True)
_g = np.random.default_rng(8); _n = [cv2.GaussianBlur(np.tile(_g.normal(size=(256, 256)).astype('f4'), (3, 3)), (0, 0), 1.3)[256:512, 256:512] for _ in range(6)]; _n = [n/n.std() for n in _n]
def cloud(d, t):
    """High thin cloud, torn into long streaks, on a sheet 9 km up. Dark against the glow, a little warm underneath. It is gone at both joins, where the other parts have a clear sky."""
    k = float(smooth(t, 34.0, 36.0)*(1-smooth(t, 40.0, 41.6)))
    if k <= 0: return np.float32(1)
    z = np.maximum(d[..., 2], 0)+.035; x, y = d[..., 0]/z, d[..., 1]/z; u, v = x*.83+y*.56, y*.83-x*.56; o = 0
    for i, (n, a) in enumerate(zip(_n, (1., .62, .42, .28, .19, .12))): q = 2.**i*.16; o = o+a*cv2.remap(n, ((u*q*.42+31*i) % 256).astype('f4'), ((v*q*1.9+17*i+.5*np.sin(u*q)) % 256).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    c = np.clip((o-.15)/1.9, 0, 1)**1.2*smooth(d[..., 2], .012, .07); return (1-k*.40*c[..., None]*np.array([.75, .95, 1.], 'f4')).astype('f4')
def SKY(t, crop, sh):
    c = P.cam(t); R, U, Fw = P.basis(c); fx = .5/np.tan(np.radians(c['hfov']/2)); x0, x1, y0, y1 = crop or (0, 1, 0, 1); h, w = sh[:2]; u = (x0+(np.arange(w)+.5)/w*(x1-x0)-.5)/fx; v = -(y0+(np.arange(h)+.5)/h*(y1-y0)-.5-c['s'])/(fx*W/H); d = Fw+u[None, :, None]*R+v[:, None, None]*U; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    az = np.degrees(np.arctan2(d[..., 0], d[..., 1])); el = np.degrees(np.arcsin(d[..., 2])); s = np.concatenate([CT.sky[:, -8:], CT.sky, CT.sky[:, :8]], 1).astype('f4'); return cv2.remap(s, ((az/360+.5) % 1*1440+7.5).astype('f4'), ((.5-el/180)*720-.5).astype('f4'), cv2.INTER_CUBIC)*cloud(d, t)*np.float32(amb(t)*float(mix(.60, 1., smooth(t, 39.4, 41.8))))
CT = SC.City(NT); sc = bpy.context.scene; cy = sc.cycles; sc.render.film_transparent = False
cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 2; cy.transmission_bounces = 0; cy.transparent_max_bounces = 4; cy.use_adaptive_sampling = False; cy.use_light_tree = False; cy.sample_clamp_indirect = 2.; cy.sample_clamp_direct = 0.; cy.denoising_prefilter = 'FAST'; cy.pixel_filter_type = 'BLACKMAN_HARRIS'; cy.filter_width = 1.5; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
cy.debug_use_compact_bvh = True; S.camera.c.clip_start = 2.; S.camera.c.clip_end = 150000.
for f in todo: frame(f)
