"""Puts the city into Blender: materials, meshes, plants, cars, sky. The sky, the lens and the film curve are those of the church scene, so both parts meet."""
import ctypes, math, os, subprocess, sys, time
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ('../..', '..', 'shared', '.'):                                  # shared: the Strip's own copy, see shared/README.md
    d = os.path.abspath(os.path.join(HERE, d))
    if d in sys.path: sys.path.remove(d)
    sys.path.insert(0, d)
import bpy, spec, path as P
import scene as S, mats
import town as C, shine as G, plants
from town import DATA, CACHE, to_plan, drop, ground, TURN, R_, t_
VAL = S.VAL; ENC = 20.
class Mt(mats.T):
    PARS = None
    def __init__(s, name): super().__init__(bpy, name); s.g = None
    def geo(s, k):
        if s.g is None: s.g = s.n('NewGeometry').outputs
        return s.g[k]
    def attr(s, k): o = s.n('Attribute', dict(attribute_name=k)).outputs; return o
    def par(s, k): return Mt.PARS[k](s)
    def map_uv(s, x0, y0, x1, y1):
        """Picture coordinates of a map box at the shading point."""
        l = -(R_.T@t_); q = s.n('Mapping', dict(vector_type='POINT'), Vector=s.geo('Position'), Rotation=(0, 0, -TURN), Location=(l[0], l[1], 0)).outputs[0]; return s.n('Mapping', dict(vector_type='POINT'), Vector=q, Location=(-x0/(x1-x0), -y0/(y1-y0), 0), Scale=(1/(x1-x0), 1/(y1-y0), 0)).outputs[0]
    def pic(s, f, box, colour=True, interp='Linear'):
        im = bpy.data.images.load(f, check_existing=True); im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; n = s.n('TexImage', dict(extension='EXTEND', interpolation=interp), Vector=s.map_uv(*box)); n.image = im; return n.outputs[0]
    def inside(s, x0, y0, x1, y1, e=25.):
        u, v, _ = s.sep(s.map_uv(x0, y0, x1, y1)); w, h = e/(x1-x0), e/(y1-y0); f = lambda q, d: s.mul(s.mr(q, 0., d), s.mr(q, 1., 1.-d)); return s.mul(f(u, w), f(v, h))
    def photo(s):
        """The air photograph under the shading point, at the best size there is."""
        a = s.pic(CACHE+'ground_wide.png', C.WIDE); a = s.mix(s.inside(*STRIP), a, s.pic(DATA+'ground_strip.jpg', STRIP)); a = s.mix(s.mul(s.inside(*SAHARA), s.par('porch')), a, s.pic(DATA+'ground_sahara.jpg', SAHARA)); return a
    def lamplight(s, up=1.):
        """Street light at this place, from the light map."""
        q = s.n('VectorMath', dict(operation='MULTIPLY_ADD'), i0=s.geo('True Normal'), i1=(1.6, 1.6, 0), i2=s.geo('Position')).outputs[0]; b = (G.LX0, G.LY0, G.LX1, G.LY1); uv = s.n('Mapping', dict(vector_type='POINT'), Vector=q, Location=(-b[0]/(b[2]-b[0]), -b[1]/(b[3]-b[1]), 0), Scale=(1/(b[2]-b[0]), 1/(b[3]-b[1]), 0)).outputs[0]
        im = bpy.data.images.load(CACHE+'light.png', check_existing=True); im.colorspace_settings.name = 'Non-Color'; n = s.n('TexImage', dict(extension='CLIP', interpolation='Linear'), Vector=uv); n.image = im; r, g, b_ = s.rgb(n.outputs[0]); f = lambda x: s.mul(s.m('POWER', x, 2.5), ENC); return s.scale(s.vec(f(r), f(g), f(b_)), up)
    def done(s, col, light=None, emit=None, rough=.85, spec=.25, normal=None, metal=0., air=True):
        """col: surface colour. light: light of the city on it, in units of the sky's. emit: what it gives off itself."""
        k = {}
        e = None
        if light is not None: e = s.scale(s.mix(1., col, light, 'MULTIPLY'), s.par('pool'))
        if emit is not None: emit = s.scale(emit, s.par('city')); e = emit if e is None else s.mix(1., e, emit, 'ADD')
        if e is not None: s.last = e
        sh = s.n('BsdfPrincipled', None, Base_Color=col, Roughness=rough, Specular_IOR_Level=spec, Normal=normal, Metallic=metal).outputs[0] if not np.isscalar(spec) or spec > 0 else s.n('BsdfDiffuse', None, Color=col, Normal=normal).outputs[0]
        if e is not None:
            for x in e.node.inputs: pass
            n = s.t.nodes.new('ShaderNodeAddShader'); em = s.n('Emission', None, Color=e, Strength=1.).outputs[0]; s.l.new(sh, n.inputs[0]); s.l.new(em, n.inputs[1]); sh = n.outputs[0]
        return s.finish(sh, air)
    def finish(s, sh, air=True):
        if air:                                          # air between the lens and the thing, seen by the camera only
            d = s.n('CameraData').outputs['View Distance']; k = s.sub(1., s.m('EXPONENT', s.m('DIVIDE', s.m('MINIMUM', s.sub(250., d), 0.), s.add(15000., s.mul(s.par('street'), 27000.))))); k = s.mul(k, s.n('LightPath').outputs['Is Camera Ray']); e = s.n('Emission', None, Color=s.mix(s.par('street'), (.22, .29, .43), (.30, .25, .27)), Strength=s.par('air')).outputs[0]; sh = s.n('MixShader', None, i0=k, i1=sh, i2=e).outputs[0]
        m = s.out(sh); m.cycles.emission_sampling = 'NONE'; return m
STRIP = (4300., -6600., 7700., 800.); SAHARA = (-900., -1400., 4300., 800.)
def lin3(r, g, b): f = lambda v: v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4; return (f(r), f(g), f(b))
def add_mul(s, *c):
    o = c[0]
    for x in c[1:]: o = s.mix(1., o, x, 'ADD')
    return o
def wash(t, code, h, u=None):
    """Flood light on a front: strong at the foot, weaker up the wall."""
    i = t.m('FLOOR', code); k = t.sub(code, i); r = t.n('ValToRGB', None, Fac=t.m('DIVIDE', t.add(i, .5), 8.)); cr = r.color_ramp; cr.interpolation = 'CONSTANT'
    while len(cr.elements) < 8: cr.elements.new(.99)
    for n, c in enumerate(C.WASH): cr.elements[n].position = n/8; cr.elements[n].color = (*c, 1)
    px, py, pz = t.sep(t.geo('Position')); sp = t.mr(t.noise(t.vec(t.mul(px, .11), t.mul(py, .11), t.mul(pz, .003)), 1., 2), .3, .7, .82, 1.18)      # one lamp is stronger than the next, so it changes along the wall and not up the wall
    f = t.add(t.mul(t.m('EXPONENT', t.m('DIVIDE', h, -19.)), 1.5), t.mul(sp, .20))
    if u is not None:
        c = t.add(.5, t.mul(t.m('COSINE', t.mul(u, 2*math.pi/8.6)), .5)); f = t.add(f, t.mul(t.mul(t.m('POWER', c, 2.5), t.m('EXPONENT', t.m('DIVIDE', h, -9.))), 2.2)); f = t.mul(f, t.add(.72, t.mul(c, .28)))
    return t.scale(r.outputs[0], t.mul(t.mul(k, f), 6.5))
def m_wall():
    t = Mt('wall'); a = t.attr('a'); bid, h, w = t.sep(a.outputs['Vector'] if hasattr(a, 'outputs') else a['Vector']); crown = a['Alpha']; col = t.attr('c')['Color']; n1 = t.noise(t.geo('Position'), .35, 4); col = t.scale(col, t.mr(n1, .3, .7, .88, 1.08)); wl = wash(t, w, h, t.sep(t.n('UVMap').outputs[0])[0]); street = t.scale(t.lamplight(.45), t.m('EXPONENT', t.m('DIVIDE', h, -11.))); L = t.mix(1., wl, street, 'ADD')
    x = t.sep(t.geo('Position')); r = t.n('ValToRGB'); band = t.m('GREATER_THAN', crown, .01); e = t.scale(t.scale(wl, .0), 0.); glow = t.scale((1., .80, .58), t.mul(crown, .95)); return t.done(col, L, t.scale(glow, band), spec=.15, rough=.8)
def m_glass():
    """A hotel window: sky in the pane, and behind it a room with walls, ceiling, curtains and one of many kinds of light."""
    t = Mt('glass'); a = t.attr('a'); rn, lit, bw = t.sep(a['Vector']); fl = t.m('GREATER_THAN', lit, 1.); lit = t.sub(lit, fl); fh = a['Alpha']; tint = t.attr('c')['Color']; u, v, _ = t.sep(t.n('UVMap').outputs[0]); wn = t.n('TexWhiteNoise', dict(noise_dimensions='1D'), W=t.mul(rn, 917.31)); r1, r2, r3 = t.rgb(wn.outputs[1]); r4 = wn.outputs[0]
    I = t.geo('Incoming'); N = t.geo('True Normal'); T = t.n('VectorMath', dict(operation='CROSS_PRODUCT'), i0=(0, 0, 1), i1=N).outputs[0]; dot = lambda p, q: t.n('VectorMath', dict(operation='DOT_PRODUCT'), i0=p, i1=q).outputs['Value']; dn = t.m('MAXIMUM', dot(I, N), .02); du = t.mul(dot(I, T), -1.); dz = t.mul(t.sep(I)[2], -1.)
    X = t.mul(u, bw); Z = t.mul(v, fh); D = 5.; tb = t.m('DIVIDE', D, dn); hx = lambda p, d, size: t.m('DIVIDE', t.m('ADD', t.mul(t.m('GREATER_THAN', d, 0.), size), t.mul(p, -1.)), t.add(d, t.mul(t.m('SIGN', d), 1e-4))); tx, tz = hx(X, du, bw), hx(Z, dz, fh); tt = t.m('MINIMUM', tb, t.m('MINIMUM', tx, tz)); depth = t.m('DIVIDE', t.mul(tt, dn), D); zh = t.m('DIVIDE', t.add(Z, t.mul(dz, tt)), fh); ceil = t.m('LESS_THAN', tz, t.m('MINIMUM', tx, tb)); up = t.m('GREATER_THAN', dz, 0.)
    room = t.mul(t.sub(1.15, t.mul(depth, .55)), t.add(.55, t.mul(zh, .5))); room = t.mul(room, t.sub(1., t.mul(t.mul(ceil, t.sub(1., up)), .55)))      # floor darker than walls
    side = t.m('ABSOLUTE', t.sub(u, .5)); drape = t.m('GREATER_THAN', side, t.mr(r2, 0., 1., .03, .36, False)); fold = t.add(.8, t.mul(t.m('SINE', t.mul(X, 38.)), .2)); sheer = t.m('LESS_THAN', r3, .16); body = t.mix(drape, t.vec(room, room, room), t.vec(t.mul(fold, .20), t.mul(fold, .17), t.mul(fold, .12))); body = t.mix(t.mul(sheer, .8), body, t.vec(t.mul(fold, .78), t.mul(fold, .72), t.mul(fold, .62)))
    on = t.m('LESS_THAN', r4, t.mul(lit, .8)); r4 = t.m('FRACT', t.mul(r4, 91.3)); c = t.mix(t.mr(r1, .0, .75), (1., .56, .27), (1., .82, .60)); c = t.mix(t.m('GREATER_THAN', r1, .45), c, (1., .93, .82)); c = t.mix(t.m('GREATER_THAN', r1, .80), c, (.66, .80, 1.)); r5 = t.m('FRACT', t.mul(r4, 91.7)); lum = t.mul(t.mul(on, t.sub(1., t.mul(fl, .45))), t.add(.04, t.mul(t.m('POWER', r5, 2.6), .52)));      # many quiet rooms and no blazing ones, and flood light drowns them
    e = t.scale(t.mix(1., body, c, 'MULTIPLY'), t.mul(lum, t.par('city'))); shut = t.mul(t.sub(1., on), t.m('GREATER_THAN', r2, .45)); dark = t.mix(shut, (.006, .007, .008), t.vec(t.mul(fold, .16), t.mul(fold, .15), t.mul(fold, .135)))
    ins = t.n('AddShader', None, i0=t.n('BsdfDiffuse', None, Color=dark).outputs[0], i1=t.n('Emission', None, Color=e, Strength=1.).outputs[0]).outputs[0]; bmp = t.bump(t.noise(t.geo('Position'), .9, 1), .012, .5); tilt = lambda q: t.mul(t.sub(q, .5), .20); q1, q2, q3 = t.rgb(t.n('TexWhiteNoise', dict(noise_dimensions='1D'), W=t.mul(rn, 533.7)).outputs[1]); bmp = t.n('VectorMath', dict(operation='NORMALIZE'), i0=t.n('VectorMath', dict(operation='ADD'), i0=bmp, i1=t.vec(tilt(q1), tilt(q2), tilt(q3))).outputs[0]).outputs[0]      # no pane hangs quite straight: it breaks up the mirror image of the tower across the street
    gl = t.n('BsdfGlossy', None, Color=t.mix(.75, tint, (1., 1., 1.)), Roughness=.16, Normal=bmp).outputs[0]; fr = t.n('Fresnel', None, IOR=1.55, Normal=bmp).outputs[0]; k = t.add(t.mul(fr, 1.0), t.mr(t.rgb(tint)[2], .45, .6, .30, .46)); return t.finish(t.n('MixShader', None, i0=k, i1=ins, i2=gl).outputs[0])
def m_front(name, tall):
    """Fronts too far away or too low for modelled windows: the same rooms, painted at true size."""
    t = Mt(name); a = t.attr('a'); seed, lit, w = t.sep(a['Vector']); H = a['Alpha']; col = t.attr('c')['Color']; u, z, _ = t.sep(t.n('UVMap').outputs[0]); col = t.scale(col, t.mr(t.noise(t.geo('Position'), .25, 4), .3, .7, .82, 1.1)); bw, fh = (4.1, 3.1) if tall else (3.4, 3.5); cu, cv = t.m('DIVIDE', u, bw), t.m('DIVIDE', z, fh); fu, fv = t.m('FRACT', cu), t.m('FRACT', cv); wn = t.n('TexWhiteNoise', dict(noise_dimensions='4D'), Vector=t.vec(t.m('FLOOR', cu), t.m('FLOOR', cv), 0.), W=t.mul(seed, 531.7)); r1, r2, r3 = t.rgb(wn.outputs[1]); r4 = wn.outputs[0]
    steep = t.m('LESS_THAN', t.m('ABSOLUTE', t.sep(t.geo('True Normal'))[2]), .5)
    if tall:
        win = t.mul(t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fu, .5)), .29), t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fv, .55)), .28)); win = t.mul(win, t.m('LESS_THAN', z, t.sub(H, 1.5))); on = t.mul(win, t.m('LESS_THAN', r4, lit)); lum = t.mul(t.add(.05, t.mul(t.m('POWER', r3, 3.5), .85)), t.sub(1., t.mul(t.m('GREATER_THAN', t.m('FRACT', w), .2), .60))); L = t.mix(1., wash(t, w, z, u), t.scale(t.lamplight(.45), t.m('EXPONENT', t.m('DIVIDE', z, -11.))), 'ADD')
    else:
        shop = t.m('GREATER_THAN', lit, .5); wn2 = t.n('TexWhiteNoise', dict(noise_dimensions='2D'), Vector=t.vec(t.m('FLOOR', t.m('DIVIDE', u, 9.)), t.mul(seed, 317.), 0.)); front = t.mul(t.mul(shop, t.m('LESS_THAN', wn2.outputs[0], .26)), t.mul(t.m('LESS_THAN', z, 3.1), t.m('GREATER_THAN', z, .4))); mull = t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(t.m('FRACT', t.m('DIVIDE', u, 1.5)), .5)), .47); front = t.mul(front, mull); front = t.mul(front, t.mr(t.m('ABSOLUTE', t.sub(z, 1.9)), .3, 1.5, 1., .45))
        up = t.mul(t.m('GREATER_THAN', H, 5.2), t.m('LESS_THAN', z, t.sub(H, 1.))); pun = t.mul(t.mul(t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fu, .5)), .22), t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fv, .52)), .21)), t.m('MAXIMUM', t.sub(1., shop), t.mul(up, t.m('GREATER_THAN', t.m('FRACT', t.mul(seed, 7.7)), .5)))); win = t.m('MAXIMUM', front, t.mul(pun, t.m('LESS_THAN', r2, .8))); on = t.m('MAXIMUM', t.mul(front, t.add(.05, t.mul(wn2.outputs[0], 1.3))), t.mul(pun, t.m('LESS_THAN', r4, .20))); win = t.mul(win, t.m('GREATER_THAN', lit, .01)); on = t.mul(on, t.m('GREATER_THAN', lit, .01)); lum = t.add(.05, t.mul(t.m('POWER', r3, 3.), .95)); lu, lv = t.m('DIVIDE', t.sub(fu, .5), .22), t.m('DIVIDE', t.sub(fv, .52), .21); r6 = t.m('FRACT', t.mul(r4, 57.3)); cur = t.m('GREATER_THAN', t.m('ABSOLUTE', lu), t.mr(r6, 0., 1., .35, 1.05, False)); room = t.mul(t.mr(lv, -1., 1., .45, 1.05, False), t.sub(1., t.mul(cur, .62))); room = t.mul(room, t.sub(1., t.mul(t.m('LESS_THAN', t.m('ABSOLUTE', lu), .07), .85))); room = t.mul(room, t.sub(1., t.mul(t.m('GREATER_THAN', lv, t.mr(t.m('FRACT', t.mul(r4, 211.)), 0., 1., -.6, 1.6, False)), .5))); lum = t.mul(lum, t.add(t.mul(pun, room), t.sub(1., pun)));      # curtains, a bar in the middle, blinds half down
        L = t.scale(t.lamplight(.55), t.m('EXPONENT', t.m('DIVIDE', z, -7.)))
    c = t.mix(t.m('GREATER_THAN', r1, .45), (1., .60, .30), (1., .86, .66)); c = t.mix(t.m('GREATER_THAN', r1, .82), c, (.74, .86, 1.)); base = t.mix(t.mul(win, steep), col, (.02, .023, .027)); return t.done(base, L, t.scale(c, t.mul(t.mul(on, steep), lum)), spec=.3, rough=t.sub(.85, t.mul(win, .7)))
def m_house():
    t = Mt('house'); a = t.attr('a'); seed, lit, _ = t.sep(a['Vector']); H = a['Alpha']; col = t.attr('c')['Color']; u, z, _ = t.sep(t.n('UVMap').outputs[0]); cu = t.m('DIVIDE', u, 3.7); cv = t.m('DIVIDE', z, 2.95); fu, fv = t.m('FRACT', cu), t.m('FRACT', cv); wn = t.n('TexWhiteNoise', dict(noise_dimensions='4D'), Vector=t.vec(t.m('FLOOR', cu), t.m('FLOOR', cv), t.m('FLOOR', t.mul(t.sep(t.geo('True Normal'))[0], 3.))), W=t.mul(seed, 733.)); r1, r2, r3 = t.rgb(wn.outputs[1]); r4 = wn.outputs[0]
    win = t.mul(t.mul(t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fu, .5)), .20), t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fv, .53)), .20)), t.mul(t.m('LESS_THAN', r2, .62), t.m('LESS_THAN', z, t.sub(H, .4)))); on = t.mul(win, t.m('LESS_THAN', r4, .30)); c = t.mix(t.m('GREATER_THAN', r1, .75), (1., .60, .29), (.95, .88, .74)); return t.done(t.mix(win, col, (.03, .033, .038)), t.scale(t.lamplight(.5), t.m('EXPONENT', t.m('DIVIDE', z, -6.))), t.scale(c, t.mul(on, t.add(.12, t.mul(r3, .55)))), spec=.2)
def tame(t, c, sat=.62, val=.50):
    """From the bright midday picture to the true colour of the ground."""
    return t.scale(t.hsv(c, .5, sat, 1.), val)
def m_roof(high=False, tile=False):
    t = Mt('roof%d%d' % (high, tile)); a = t.attr('a'); seed = t.sep(a['Vector'])[0]; p = t.geo('Position')
    if high: c = t.mix(t.mr(seed, .2, .8), (.36, .35, .33), (.20, .20, .205)); c = t.scale(c, t.mr(t.noise(p, .12, 5), .3, .7, .72, 1.15)); return t.done(c, None, spec=.1)
    c = tame(t, t.photo(), .74, .46)
    if tile:                                             # courses of clay tile, lighter ridges, a little dust
        x, y, z = t.sep(p); c = t.scale(c, t.add(.93, t.mul(t.m('SINE', t.mul(z, 48.)), .07))); c = t.scale(c, t.mr(t.noise(p, 1.7, 3), .3, .7, .86, 1.1))
    else: c = t.scale(c, t.mr(t.noise(p, .5, 4), .3, .7, .84, 1.08)); c = t.scale(c, t.m('DIVIDE', 1.08, t.add(1., t.mul(t.sep(c)[1], 1.1))))      # white roofs are dusty
    return t.done(c, t.lamplight(.30), spec=.12)
def m_plain(): t = Mt('plain'); col = t.attr('c')['Color']; return t.done(t.scale(col, t.mr(t.noise(t.geo('Position'), .6, 3), .3, .7, .85, 1.1)), t.lamplight(.06), spec=.2)
def m_ground(far=False):
    t = Mt('ground%d' % far); p = t.geo('Position')
    if far:
        b = tuple(C.MB); c = t.pic(DATA+'land.jpg', b, interp='Cubic'); c = tame(t, c, .75, .45); return t.done(c, t.lamplight(1.), spec=0.)
    raw = t.photo(); r, g, b_ = t.rgb(raw); c = tame(t, raw); d = t.n('CameraData').outputs['View Distance']; c = t.scale(c, t.mr(t.noise(p, 1.3, 5, .65), .25, .75, .86, 1.12)); c = t.scale(c, t.mr(t.noise(p, .055, 4), .3, .7, .93, 1.06))
    # pools: bright turquoise in the photograph is water, and some are lit from below
    cy = t.sub(t.m('MINIMUM', g, b_), r); w = t.mr(cy, .13, .24); wn = t.n('TexWhiteNoise', dict(noise_dimensions='2D'), Vector=t.n('VectorMath', dict(operation='SNAP'), i0=p, i1=(45., 45., 45.)).outputs[0]).outputs[0]; e = t.scale(t.mix(.35, (.08, .70, .80), raw), t.mul(w, t.mul(t.m('LESS_THAN', wn, .36), .55)))
    nb = None; return t.done(c, t.lamplight(1.), e, rough=t.sub(.86, t.mul(w, .72)), spec=t.add(.18, t.mul(w, .35)), normal=None)
def m_water():
    t = Mt('water'); p = t.geo('Position'); b = t.bump(t.add(t.mul(t.noise(p, .35, 3), .7), t.mul(t.noise(p, 1.9, 3), .3)), .10, 1.); return t.finish(t.n('BsdfPrincipled', None, Base_Color=(.014, .040, .045), Roughness=.07, IOR=1.9, Normal=b).outputs[0])
def m_mark():
    t = Mt('mark'); k = t.sep(t.attr('a')['Vector'])[0]; c = t.mix(k, (.46, .46, .44), (.48, .32, .06)); c = t.mix(t.mr(t.noise(t.geo('Position'), 3., 4), .42, .62), c, (.13, .13, .13)); return t.done(c, t.lamplight(1.), spec=.2)
def m_leaf(name, a_, b_, wood=False):
    t = Mt(name); oi = t.n('ObjectInfo').outputs; r = oi['Random']; c = t.mix(r, a_, b_); z = t.sub(t.sep(t.geo('Position'))[2], t.sep(oi['Location'])[2]); up = t.mr(t.sep(t.geo('Normal'))[2], -1., 1., .35, .8, False); L = t.scale(t.lamplight(1.), t.mul(up, t.m('EXPONENT', t.m('DIVIDE', z, -7.5))))
    if not wood: c = t.scale(c, t.mr(t.n('NewGeometry').outputs['Random Per Island'], 0., 1., .65, 1.35, False))
    return t.done(c, L, spec=0.)
def m_car(kind):
    t = Mt('car%d' % kind); oi = t.n('ObjectInfo').outputs; r = oi['Random']; z = t.sub(t.sep(t.geo('Position'))[2], t.sep(oi['Location'])[2]); L = t.scale(t.lamplight(1.), t.mr(t.sep(t.geo('Normal'))[2], -1., 1., .2, 1., False))
    if kind == 0:
        q = t.n('ValToRGB', None, Fac=r); cr = q.color_ramp; cr.interpolation = 'CONSTANT'; cs = [(0, (.62, .62, .60)), (.25, (.012, .012, .014)), (.43, (.36, .37, .38)), (.58, (.13, .135, .14)), (.72, (.03, .06, .16)), (.81, (.26, .02, .018)), (.89, (.30, .26, .20)), (.95, (.05, .10, .07))]
        while len(cr.elements) < 8: cr.elements.new(.99)
        for n, (x, c) in enumerate(cs): cr.elements[n].position = x; cr.elements[n].color = (*c, 1)
        return t.done(q.outputs[0], L, rough=.28, spec=.6)
    return t.done(((.02, .022, .025), (.05, .05, .052), (.45, .45, .44))[kind-1], L, rough=(.08, .6, .2)[kind-1], spec=.6)
def m_ridge():
    t = Mt('ridge'); p = t.geo('Position'); c = t.mix(t.mr(t.noise(p, .02, 8, .65), .35, .65), (.055, .042, .036), (.10, .080, .066)); c = t.scale(c, t.mr(t.noise(p, .35, 6, .7), .3, .7, .6, 1.25)); return t.done(c, None, spec=0., air=False)
# ---------------------------------------------------------------- meshes
def mesh(name, V, F, mats_, M=None, UV=None, A=None, col=None, a4=None, smooth=False, coll=None):
    me = bpy.data.meshes.new(name); n = len(F); k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); me.loops.add(n*k); me.loops.foreach_set('vertex_index', np.asarray(F, 'i4').ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype='i4')*k)
    if M is not None: me.polygons.foreach_set('material_index', np.asarray(M, 'i4'))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    if UV is not None: u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.asarray(UV, 'f4').ravel())
    if a4 is not None: at = me.attributes.new('a', 'FLOAT_COLOR', 'FACE'); at.data.foreach_set('color', np.asarray(a4, 'f4').ravel())
    if col is not None: at = me.attributes.new('c', 'BYTE_COLOR', 'FACE'); at.data.foreach_set('color', np.c_[(np.asarray(col)/255. if np.asarray(col).dtype == np.uint8 else col), np.ones(n)].astype('f4').ravel())
    me.update(calc_edges=False)
    for m in mats_: me.materials.append(m)
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o
def scatter(name, lib, p, rot, scl, idx):
    """Many copies of the models in lib without a Blender object for each."""
    me = bpy.data.meshes.new(name); n = len(p); me.vertices.add(n); me.vertices.foreach_set('co', np.asarray(p, 'f4').ravel())
    for k, ty, v in (('rot', 'FLOAT', rot), ('idx', 'INT', idx)): at = me.attributes.new(k, ty, 'POINT'); at.data.foreach_set('value', np.asarray(v, 'f4' if ty == 'FLOAT' else 'i4'))
    at = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.asarray(scl, 'f4').ravel()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; L = g.links.new
    i, u, q, c = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeCollectionInfo'); c.inputs['Collection'].default_value = lib; c.inputs['Separate Children'].default_value = True; c.inputs['Reset Children'].default_value = True; mp = N('GeometryNodeMeshToPoints'); L(i.outputs[0], mp.inputs[0]); L(mp.outputs[0], q.inputs['Points']); L(c.outputs[0], q.inputs['Instance']); q.inputs['Pick Instance'].default_value = True
    def at(k, ty): a = N('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs['Name'].default_value = k; return a.outputs[0]
    L(at('idx', 'INT'), q.inputs['Instance Index']); e = N('ShaderNodeCombineXYZ'); L(at('rot', 'FLOAT'), e.inputs[2]); L(e.outputs[0], q.inputs['Rotation']); L(at('scl', 'FLOAT_VECTOR'), q.inputs['Scale']); L(q.outputs[0], u.inputs[0]); md = o.modifiers.new('scatter', 'NODES'); md.node_group = g; return o
def library(name): c = bpy.data.collections.new(name); return c
def rss(): return '%.1f GB' % (int(open('/proc/self/statm').read().split()[1])*4096/1e9)
class City:
    def __init__(s, threads, log=print):
        t0 = time.time(); s.R = G.roads(); PP = C.path_points(); f = CACHE+'city.done'; src = max(os.path.getmtime(os.path.join(HERE, x)) for x in ('town.py', 'shine.py'))
        s.par = S.reset(threads); Mt.PARS = s.par; S.world(); s.pano(); S.camera(); s.L = G.lamps(s.R)
        if not (os.path.exists(f) and os.path.getmtime(f) > src and os.path.exists(CACHE+'light.png')): subprocess.check_call([sys.executable, os.path.join(HERE, 'town.py')]); log('city made %.1f s' % (time.time()-t0))      # a program of its own, so its memory is free again
        s.spots, s.edges, s.signs, s.deck, s.hs, s.HD, tl, *d = (np.load(CACHE+'city_%s.npy' % k, mmap_mode='r' if k in 'VFMAC' or k == 'UV' else None) for k in ('spots', 'edges', 'signs', 'deck', 'hs', 'HD', 'tiles', 'V', 'F', 'M', 'UV', 'C', 'A')); V, F, Mi, UV, Co, At = d
        MM = [m_wall(), m_glass(), m_plain(), m_roof(), m_roof(True), m_front('low', False), m_front('tall', True), m_plain(), m_house(), m_roof(tile=True)]
        s.tiles = [[None, V[v0:v1].min(0), V[v0:v1].max(0), side, (i0, i1, v0, v1)] for i0, i1, v0, v1, side in tl]; s.data = MM; log('city in %.1f s, %.1f M faces, %s' % (time.time()-t0, len(Mi)/1e6, rss())); del d, V, F, Mi, UV, Co, At
        (V, F, _), (V2, F2, _) = C.sheets(); mesh('ground', V, F, [m_ground()], smooth=True); mesh('land', V2, F2, [m_ground(True)], smooth=True)
        m = s.R['marks'].astype('f8'); u = np.stack([np.cos(m[:, 5]), np.sin(m[:, 5])], 1); n = np.stack([-u[:, 1], u[:, 0]], 1); q = np.stack([m[:, :2]+u*(a*m[:, 3]/2)[:, None]+n*(b*m[:, 4]/2)[:, None] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1); V = np.concatenate([to_plan(q.reshape(-1, 2)), np.repeat(ground(m[:, 0], m[:, 1])-drop(m[:, 0], m[:, 1])+.09, 4)[:, None]], 1); mesh('marks', V, np.arange(len(V)).reshape(-1, 4), [m_mark()], a4=np.c_[m[:, 6], m[:, 6]*0, m[:, 6]*0, m[:, 6]*0])
        w = np.load(DATA+'lakes.npz'); v = w['v'].astype('f8'); mesh('water', np.c_[to_plan(v[:, :2]), v[:, 2]-drop(v[:, 0], v[:, 1])+.25], w['t'], [m_water()])
        s.ridge(); s.trees(PP); s.cars(PP); s.poles(PP); s.boards(); s.sources(); s.hg = s.heights(); S.quiet(); s.t = None; log('scene %.1f s, %s' % (time.time()-t0, rss()))
    def show(s, cams):
        """Squares of the city that no camera of this frame can see are left out, which saves memory. A little more than the picture stays, for reflections."""
        V, F, Mi, UV, Co, At = (np.load(CACHE+'city_%s.npy' % k, mmap_mode='r') for k in ('V', 'F', 'M', 'UV', 'C', 'A')); MM = s.data
        for tile in s.tiles:
            o, lo, hi, side, (i0, i1, v0, v1) = tile
            p = np.array([(x, y) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]); seen = False
            for c in cams:
                q = p-c['pos'][:2]; h = math.radians(c['h']); f, r = q@[math.sin(h), math.cos(h)], q@[math.cos(h), -math.sin(h)]; w = math.tan(math.radians(c['hfov']/2+9)); seen |= not ((f < -300).all() or (r-w*f > 260).all() or (-r-w*f > 260).all())
            if seen and side:                            # walls that turn their back to every camera of the frame, wherever they stand in the square
                a = math.radians(45*(side-1)); n = np.array([(math.cos(a+x), math.sin(a+x)) for x in (-math.pi/8, 0, math.pi/8)]); seen = any(((c['pos'][:2]-p)@n.T > -2).any() for c in cams)
            if seen and o is None: tile[0] = mesh('city', V[v0:v1], F[i0:i1]-v0, MM, Mi[i0:i1], UV[i0:i1], None, Co[i0:i1], At[i0:i1])      # it is only in memory while it can be seen
            elif not seen and o is not None: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); tile[0] = None
        del V, F, Mi, UV, Co, At
        try: ctypes.CDLL('libc.so.6').malloc_trim(0)     # give back what is free, a 4K frame needs it
        except (OSError, AttributeError): pass
    def fine(s, on):
        im = [i for i in bpy.data.images if i.name.startswith(('ground_sahara', 'none.png'))][0]; f = DATA+'ground_sahara.jpg' if on else CACHE+'none.png'
        if not on and not os.path.exists(f): cv2.imwrite(f, np.zeros((8, 8, 3), 'u1'))
        if im.filepath != f: im.filepath = f; im.reload()
        VAL['porch'].outputs[0].default_value = float(on)
    def pano(s):
        """The evening sky once as a round picture, so that every frame can lay it behind the city without noise."""
        S.glow(1., 0.); S.light(1., 0., 0.); c = bpy.data.cameras.new('pano'); c.type = 'PANO'; o = bpy.data.objects.new('pano', c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; c.panorama_type = 'EQUIRECTANGULAR'; o.rotation_euler = (math.pi/2, 0, 0); cy = bpy.context.scene.cycles; d = cy.use_denoising; cy.use_denoising = False; s.sky = S.shoot(1440, 720, 16)[..., :3]; cy.use_denoising = d; bpy.data.objects.remove(o)
    def ridge(s):
        """The dark crest the world scene comes over."""
        A = np.concatenate([np.linspace(-3000, -400, 80), np.linspace(-390, 800, 240)]); a, b = np.meshgrid(A, np.linspace(-5900, 5900, 900)); h = math.radians(P.RIDGE_HEAD); X = P.CREST[0]+a*math.sin(h)+b*math.cos(h); Y = P.CREST[1]+a*math.cos(h)-b*math.sin(h); Z = s.crest(X, Y)
        i = np.arange(X.size).reshape(X.shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)[:, ::-1]; mesh('ridge', np.stack([X, Y, Z], -1).reshape(-1, 3), q, [m_ridge()], smooth=True)
    def crest(s, X, Y):
        """Height of the crest at plan metres X, Y, far below the ground where there is none."""
        h = math.radians(P.RIDGE_HEAD); a = (X-P.CREST[0])*math.sin(h)+(Y-P.CREST[1])*math.cos(h); b = (X-P.CREST[0])*math.cos(h)-(Y-P.CREST[1])*math.sin(h)
        pr = np.where(a < 0, .5+.5*np.cos(np.pi*np.clip(a/3000, -1, 0)), .5+.5*np.cos(np.pi*np.clip(a/760, 0, 1))); top = P.CREST_H+5*np.sin(b/410+.6)+3*np.sin(b/173+2); g = np.random.default_rng(5); no = 0
        for w, k in ((160., 7.), (64., 4.), (26., 2.), (9., .8)): t = g.normal(size=(256, 256)).astype('f4'); no = no+k*cv2.remap(t, ((a/w) % 256).astype('f4'), ((b/w) % 256).astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
        z0 = -86.; Z = z0+(top-z0)*pr*np.clip(1.15-np.abs(b)/5200, 0, 1)+no*np.clip(pr*3, 0, 1)*np.clip(np.abs(a)/150, .12, 1); return np.where(pr < .015, z0-20, Z)
    def trees(s, PP):
        lib = library('trees'); W = m_leaf('wood', (.10, .075, .055), (.16, .125, .09), True); G_ = [m_leaf('leaf0', (.085, .110, .048), (.15, .165, .075)), m_leaf('leaf1', (.065, .090, .048), (.115, .135, .070)), m_leaf('leaf2', (.10, .12, .058), (.16, .17, .095))]; K = [plants.broad(1), plants.broad(2, squash=1.05), plants.broad(3, squash=.65), plants.broad(4, squash=.9), plants.broad(5, squash=1.2), plants.broad(6, pine=True), plants.palm(7), plants.palm(8), plants.palm(9, False)]
        for i, (q, l) in enumerate(K): mesh('t%02d' % i, q.reshape(-1, 3), np.arange(len(q)*4).reshape(-1, 4), [W, G_[1 if i in (1, 5) else (2 if i > 5 else 0)]], l, coll=lib)
        T = np.load(DATA+'trees.npz')['t'].astype('f8'); T = T[T[:, 2] < 24.]; x, y, h, r, nd, pm = T.T; D = C.dist_path(T[:, :2], PP); g = np.random.default_rng(31); n = len(T); z = ground(x, y)-drop(x, y); u = g.random(n); idx = np.where(pm > .5, np.where(u < .8, 6+(u*20).astype(int) % 2, 8), np.where((h > 9) & (r < h*.26), 5, (u*4.99).astype(int))); sc_ = np.where(pm[:, None] > .5, np.c_[h/.98, h/.98, h/.98]*np.where(h > 13, 1., 1.)[:, None], np.c_[r*2.35, r*2.35*g.uniform(.85, 1.15, n), np.maximum(h, 2.)]); far = np.clip(1-(D-2500)/9000, .35, 1); k = g.random(n) < np.maximum(far, .7); s.T = np.c_[to_plan(T[:, :2]), z, h, r][k]
        # the scan only covers the ground near the flight. Beyond it trees stand as thickly as inside, on every lot
        scatter('forest', lib, np.c_[to_plan(T[:, :2]), z-.1][k], g.uniform(0, 6.28, n)[k], sc_[k], idx[k])
    def cars(s, PP):
        lib = library('cars'); d = np.load(os.path.join(HERE, '..', 'data', 'cars.npz')); M = [m_car(i) for i in range(4)]
        for n in ('suv', 'sedan80', 'sedan83', 'crew', 'pickup'):
            k = d[n+'_k']; mesh('car_'+n, d[n+'_v']/8000., d[n+'_t'].astype('i4'), M, np.array([0, 1, 2, 3, 2])[k], coll=lib)
        st = s.R['stalls'].astype('f8'); D = C.dist_path(st[:, :2], PP); g = np.random.default_rng(41); n = len(st); blk = np.modf(np.abs(np.sin(np.floor(st[:, 0]/140)*12.9+np.floor(st[:, 1]/140)*78.2))*43758.5)[0]; k = (g.random(n) < .15+.65*blk) & (D < 3200); st = st[k]; n = len(st); g2 = g.random(n) < .75; s.nstall = n
        scatter('parked', lib, np.c_[to_plan(st[:, :2])+g.normal(0, .12, (n, 2)), st[:, 2]-drop(st[:, 0], st[:, 1])+.05], st[:, 3]+TURN+np.pi*g2+g.normal(0, .02, n), np.repeat(g.uniform(.96, 1.04, n)[:, None], 3, 1), g.integers(0, 5, n))
        s.tr = G.Cars(s.R); p, z, u = s.tr.at(37.5); s.cn = C.dist_path(C.to_map(p), PP) < 3000; s.co = scatter('moving', lib, np.c_[p, z+.06][s.cn], np.arctan2(u[:, 1], u[:, 0])[s.cn], np.ones((s.cn.sum(), 3)), (s.tr.kind[s.cn]*4.99).astype(int))
    def poles(s, PP):
        lib = library('poles'); q, _ = plants.pole(); t = Mt('steel'); mesh('pole', q.reshape(-1, 3), np.arange(len(q)*4).reshape(-1, 4), [t.done((.22, .22, .21), None, spec=.3)], coll=lib); k = C.dist_path(C.to_map(s.L[:, :2]), PP) < 1300; L = s.L[k]; g = np.random.default_rng(2); scatter('lamps', lib, L[:, :3], g.uniform(0, 6.28, len(L)), np.repeat(L[:, 3:4], 3, 1), np.zeros(len(L), int))
    def boards(s):
        """Screens and signs without words: slow fields of colour, as they look from the air."""
        t = Mt('board'); u = t.n('UVMap').outputs[0]; seed = t.sep(t.attr('a')['Vector'])[0]; n = t.noise(t.vec(t.add(t.sep(u)[0], t.mul(seed, 37.)), t.mul(t.sep(u)[1], .7), seed), 2.1, 2.5); c = t.mix(t.mr(n, .38, .62), t.hsv(t.attr('c')['Color'], .5, 1.25, .30), t.hsv(t.attr('c')['Color'], .53, .9, .9)); c = t.mix(t.mr(t.noise(u, 5., 1.), .60, .70, 0., .55), c, (.9, .88, .80)); m = t.finish(t.n('Emission', None, Color=t.scale(c, t.par('city')), Strength=1.05).outputs[0]); Q = C.Soup(); g = np.random.default_rng(6)
        for x, y, a, w, h in s.signs:
            z = float(ground(np.array([x]), np.array([y]))[0]-drop(x, y)); c = to_plan(np.array([[x, y]])); hh = min(h*.55, w*1.1, 16); C.box(Q, c, np.array([z+h-hh]), np.array([w]), np.array([1.1]), np.array([hh]), a+TURN, 0, (g.random(), 0, 0, 0), np.array([(.95, .30, .06), (.06, .22, .95), (.95, .55, .10), (.75, .05, .28), (.05, .55, .60)][g.integers(5)])); C.box(Q, c, np.array([z-1]), np.array([w*.96]), np.array([.8]), np.array([h-hh+1]), a+TURN, 1, (0, 0, 0, 0), (.3, .3, .3))
        d = Q.out(); n = len(d['M']); uv = np.tile(np.array([(0, 0), (1, 0), (1, 1), (0, 1)], 'f4'), (n, 1, 1)); mesh('boards', d['V'], np.arange(len(d['V'])).reshape(-1, 4), [m, bpy.data.materials['plain']], d['M'], uv, None, d['C'], d['A'])
    def sources(s): s.F = G.fixed(s.R, s.L, s.hs, s.HD, s.edges, s.signs, s.spots, s.deck)
    def heights(s):
        """Roofs and tree tops on a grid, to know which lamps are hidden."""
        B = dict(np.load(DATA+'blocks.npz')); m = G.LM; X, Y = np.meshgrid(G.LX0+(np.arange(G.LW)+.5)*m, G.LY1-(np.arange(G.LH)+.5)*m); p = C.to_map(np.stack([X.ravel(), Y.ravel()], 1)); g = (ground(p[:, 0], p[:, 1])-drop(p[:, 0], p[:, 1])).reshape(X.shape).astype('f4'); h = np.zeros_like(g); v = to_plan(B['v']/20.); px = lambda q: np.round(np.c_[(q[:, 0]-G.LX0)/m-.5, (G.LY1-q[:, 1])/m-.5]*16).astype(np.int32)
        for x, y, z, hh, r in s.T: cv2.circle(h, (int((x-G.LX0)/m), int((G.LY1-y)/m)), int(r*.6/m+.3), float(hh*.85), -1)
        a = s.hs; u = np.stack([np.cos(a[:, 3]), np.sin(a[:, 3])], 1); n = np.stack([-u[:, 1], u[:, 0]], 1); q = np.stack([a[:, :2]+u*(i*a[:, 4]/2)[:, None]+n*(j*a[:, 5]/2)[:, None] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1); q = np.round(np.stack([(q[..., 0]-G.LX0)/m-.5, (G.LY1-q[..., 1])/m-.5], -1)*16).astype(np.int32); ok = (q.min((1, 2)) > 0) & (q[..., 0].max(1) < G.LW*16) & (q[..., 1].max(1) < G.LH*16)
        for k in np.nonzero(ok)[0]: cv2.fillConvexPoly(h, q[k], float(a[k, 6]+.6), shift=4)
        for i in np.argsort(B['h']):
            r = v[B['ro'][B['pr'][i]]:B['ro'][B['pr'][i]+1]]; w = px(r)
            if w.min() > 0 and w[:, 0].max() < G.LW*16 and w[:, 1].max() < G.LH*16: cv2.fillPoly(h, [w], float(B['h'][i]), shift=4)
        q = max(1, 4); r = cv2.resize(s.crest(X[::q, ::q], Y[::q, ::q]).astype('f4'), (G.LW, G.LH), interpolation=cv2.INTER_LINEAR); return np.maximum(g+h, r)
