"""Materials. Every surface mixes at least two layers and carries wear at its true position."""
import math, os
import numpy as np
from geo import *
PH = A+'polyhaven/'
def slim(path):
    """A height scan in 8 bits with fine noise in place of the lost steps. As 16 bits each of them fills a quarter of a gigabyte in Blender."""
    import cv2; f = CACHE+(os.path.basename(os.path.dirname(path)) if path.endswith('Displacement.png') else 'asphalt_floor_height')+'_8bit.png'
    if not os.path.exists(f): a = cv2.imread(path, cv2.IMREAD_UNCHANGED); a = (a if a.ndim == 2 else a[..., 0]).astype('f4')/(65535. if a.dtype == np.uint16 else 255.); cv2.imwrite(f+'.tmp.png', np.clip(a*255+np.random.default_rng(2).random(a.shape, 'f4'), 0, 255).astype('u1')); os.replace(f+'.tmp.png', f)
    return f
class T:
    """Small helper that writes shader nodes as expressions."""
    def __init__(s, bpy, name): s.b = bpy; s.ma = bpy.data.materials.new(name); s.ma.use_nodes = True; s.t = s.ma.node_tree; s.t.nodes.clear(); s.l = s.t.links; s._p = None; s._n = {}
    def n(s, kind, props=None, **inp):
        n = s.t.nodes.new('ShaderNode'+kind)
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in inp.items(): s.set(n.inputs[int(k[1:]) if k[0] == 'i' and k[1:].isdigit() else k.replace('_', ' ')], v)
        return n
    def set(s, sock, v):
        if v is None: return
        if hasattr(v, 'is_output') or hasattr(v, 'links'): s.l.new(v, sock)
        else:
            try: sock.default_value = v
            except Exception: sock.default_value = tuple(v)+(1.,) if len(v) == 3 else v
    @property
    def P(s):
        if s._p is None: s._p = s.n('TexCoord').outputs['Object']
        return s._p
    def sep(s, v): o = s.n('SeparateXYZ', i0=v).outputs; return o[0], o[1], o[2]
    def rgb(s, c): o = s.n('SeparateColor', i0=c).outputs; return o[0], o[1], o[2]
    def vec(s, x, y, z=0.): return s.n('CombineXYZ', i0=x, i1=y, i2=z).outputs[0]
    def m(s, op, a, b=None, c=None, clamp=False): return s.n('Math', dict(operation=op, use_clamp=clamp), i0=a, i1=b, i2=c).outputs[0]
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def add(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mr(s, x, a, b, c=0., d=1., smooth=True): return s.n('MapRange', dict(interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR', clamp=True), Value=x, i1=a, i2=b, i3=c, i4=d).outputs[0]
    def mapv(s, v, scale=1., rot=(0, 0, 0), loc=(0, 0, 0)): return s.n('Mapping', None, Vector=v, Scale=(scale,)*3 if np.isscalar(scale) else scale, Rotation=rot, Location=loc).outputs[0]
    def tex(s, path, v, color=False, ext='REPEAT', box=None, cubic=False):
        if isinstance(path, str) and not color and path.endswith(('Displacement.png', 'asphalt_floor_height.png')): path = slim(path)
        im = path if not isinstance(path, str) else s.b.data.images.load(path, check_existing=True)
        if not color: im.colorspace_settings.name = 'Non-Color'
        n = s.n('TexImage', dict(extension=ext, interpolation='Cubic' if cubic else 'Linear'), Vector=v); n.image = im
        if box is not None: n.projection = 'BOX'; n.projection_blend = box
        return n.outputs[0]
    def noise(s, v, scale, detail=4., rough=.55, dist=0., out=0): return s.n('TexNoise', None, Vector=v, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[out]
    def mix(s, f, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_factor = True; s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b); return n.outputs[2]
    def scale(s, c, f): return s.mix(1., c, s.vec(f, f, f), 'MULTIPLY')
    def hsv(s, c, h=.5, sat=1., v=1.): return s.n('HueSaturation', None, Hue=h, Saturation=sat, Value=v, Color=c).outputs[0]
    def bump(s, h, dist, strength=1., normal=None): return s.n('Bump', None, Height=h, Distance=dist, Strength=strength, Normal=normal).outputs[0]
    PAR = None; pool = 'near'; up = .6; side = .4                                   # the moving camera sees the street lamps' light on everything, from the maps far.pool_maps() paints
    def bsdf(s, color, rough=.6, normal=None, metal=0., spec=.5, **k):
        if T.PAR and s.pool and not (np.isscalar(metal) and metal > .5) and 'Emission_Color' not in k:
            g = s.n('NewGeometry').outputs; n = g['True Normal']; q = s.n('VectorMath', dict(operation='MULTIPLY_ADD'), i0=n, i1=(2.4, 2.4, 0.), i2=g['Position']).outputs[0]; h = 640. if s.pool == 'near' else 1152.; im = s.b.data.images.load(CACHE+'pools_%s.png' % s.pool, check_existing=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
            e = s.n('TexImage', dict(extension='CLIP', image=im), Vector=s.mapv(q, (.5/h, .5/h, 1.), (0, 0, 0), (.5, .5, 0))).outputs; up = s.sub(s.sep(g['Position'])[2], s.m('MULTIPLY_ADD', e[1], 64., -32.)); e = s.mix(1., e[0], e[0], 'MULTIPLY'); wall = s.mr(up, .8, 6.5, s.side, s.side*.16)      # walls are lit near their foot
            k = dict(k, Emission_Color=s.mix(1., color, e, 'MULTIPLY'), Emission_Strength=s.mul(T.PAR['pool'](s), s.m('MULTIPLY_ADD', s.m('MAXIMUM', s.sep(n)[2], 0.), s.sub(s.up+s.side, wall), wall)))
        return s.n('BsdfPrincipled', None, Base_Color=color, Roughness=rough, Normal=normal, Metallic=metal, **{'Specular_IOR_Level': spec}, **k).outputs[0]
    def out(s, sh, avg=None):
        """avg: mean colour. Light that has already bounced off a rough surface sees only this, which halves the work and changes nothing the eye can find."""
        if avg is not None: sh = s.n('MixShader', None, i0=s.n('LightPath').outputs['Is Diffuse Ray'], i1=sh, i2=s.n('BsdfDiffuse', None, Color=tuple(avg)).outputs[0]).outputs[0]
        s.n('OutputMaterial', None, Surface=sh); return s.ma
def make(bpy, PAR):
    """PAR: dict of parameter sockets shared by every material (node group outputs), such as warm light level."""
    T.PAR = PAR if PAR.get('moving') else None
    M = {}; C = CACHE; EXW = np.load(C+'wall_ext.npy'); EXT = np.load(C+'tower_ext.npy')
    def stucco(name, tile, amp, tone, mp, ext, width=3.277, smooth_mask=None, band=False):
        t = T(bpy, name); P = t.P; x, y, z = t.sep(P); u = t.m('DIVIDE', t.sub(x, float(ext[0])), float(ext[1]-ext[0])); v = t.m('DIVIDE', t.sub(z, float(ext[2])), float(ext[3]-ext[2])); r, g, b = t.rgb(t.tex(C+mp+'.png', t.vec(u, v), ext='EXTEND', cubic=True))
        s1 = 1/width; h1 = t.tex(C+tile+'.png', t.mapv(P, s1, (.02, .03, .05)), box=.12); h2 = t.tex(C+tile+'.png', t.mapv(P, (-s1*.83, -s1*.83, -s1*.83), (0, 0, 0), (.37, .71, .19)), box=.12); k = t.mr(t.noise(P, .9, 3), .44, .56); h = t.m('MULTIPLY_ADD', t.sub(h2, h1), k, h1)
        press = t.mr(t.noise(P, 1.7, 4, .6), .32, .68, .84, 1.10); hh = t.mul(h, press)
        if band: hh = t.mul(hh, t.mr(z, 4.536, 4.548, 1., 2.05))
        if smooth_mask: sm = t.tex(C+smooth_mask+'.png', t.vec(u, v), ext='EXTEND'); hh = t.mul(hh, t.sub(1., t.mul(sm, .45)))
        nrm = t.bump(hh, amp, 1.); nrm = t.bump(g, -.0022, 1., nrm); cav = t.mr(h, .12, .60, .945, 1.02)
        col = t.scale(tone, t.mul(t.mul(r, 2.), cav)); mott = t.noise(P, 2.3, 6, .62); col = t.mix(t.mr(mott, .3, .72, 0., .10), col, tuple(np.array(tone)*(.90, .92, .95))); col = t.mix(t.mul(b, .55), col, (.30, .235, .165)); dust = t.mr(t.noise(P, 38, 5, .7), .52, .8, 0., .09); col = t.mix(dust, col, (.42, .385, .33))
        M[name] = t.out(t.bsdf(col, .92, nrm, spec=.25), np.array(tone)*.88); return t
    G = (.545, .545, .550)
    stucco('wall', 'plaster_drag', .0044, G, 'wall_map', EXW); stucco('tower', 'plaster_drag', .0029, (.565, .563, .562), 'tower_map', EXT, 2.4, 'tower_smooth', True)
    t = T(bpy, 'wallside'); P = t.P; h = t.tex(C+'plaster_drag.png', t.mapv(P, 1/3.277, (.02, .03, .05)), box=.12); n1 = t.noise(t.mapv(P, (1, 1, .18)), 1.6, 5); M['wallside'] = t.out(t.bsdf(t.scale((.62, .612, .60), t.mr(n1, .3, .7, .86, 1.04)), .92, t.bump(h, .0040), spec=.25), (.57, .56, .55))
    def simple(name, col, rough, metal=0., bump=0., bs=60., var=.10, dirt=.0, dcol=(.22, .18, .13), spec=.5, streak=False, rv=.12, **k):
        t = T(bpy, name); P = t.P; n1 = t.noise(P, 3.1, 6, .62); n2 = t.noise(P, 21., 4, .6); c = t.scale(col, t.mr(t.add(t.mul(n1, .6), t.mul(n2, .4)), .32, .68, 1-var, 1+var*.7)); nr = None
        if dirt: d = t.mr(t.noise(t.mapv(P, (1, 1, .22)) if streak else P, 7., 7, .68), .46, .78, 0., dirt); c = t.mix(d, c, dcol)
        if bump: nr = t.bump(t.noise(P, bs, 5, .6), bump)
        M[name] = t.out(t.bsdf(c, t.mr(n2, .3, .7, max(rough-rv, .02), min(rough+rv, 1.)), nr, metal, spec, **k), np.array(col)*.92 if metal < .5 and rough > .3 else None); return t
    simple('panel', (.575, .570, .562), .62, bump=.0006, bs=90, dirt=.16, var=.05); simple('fascia', (.60, .597, .585), .55, bump=.0006, bs=55, dirt=.26, var=.06, streak=True); simple('flash', (.72, .715, .70), .48, bump=.0005, bs=14, dirt=.30, var=.06, streak=True); simple('soffit', (.56, .55, .53), .85, bump=.0016, bs=120, dirt=.12)
    simple('frame', (.013, .019, .034), .34, bump=.00012, bs=300, var=.18, dirt=.16, dcol=(.16, .14, .11), spec=.5); simple('gasket', (.012, .012, .013), .55); simple('metal', (.62, .61, .59), .26, 1., bump=.00008, bs=420, dirt=.06, rv=.08); simple('gal', (.47, .48, .49), .42, .85, dirt=.22); simple('white', (.66, .655, .63), .42, bump=.0002, bs=90, dirt=.24, var=.05, streak=True); simple('pvc', (.70, .69, .66), .35, dirt=.22)
    simple('vent', (.56, .565, .565), .46, bump=.0002, bs=80, dirt=.30, var=.05, streak=True); simple('hole', (.006, .006, .007), .9); simple('vscreen', (.085, .088, .090), .8, bump=.0008, bs=700, dirt=.4); simple('joint', (.200, .172, .138), .95, bump=.004, bs=120, dirt=.4, var=.3); simple('grey', (.33, .34, .35), .5, dirt=.25); simple('letter', (.0072, .0125, .036), .38, bump=.00010, bs=240, var=.10, dirt=.10, dcol=(.10, .09, .08)); simple('letterk', (.012, .0125, .014), .45, bump=.0001, bs=240, dirt=.12, dcol=(.10, .09, .08)); simple('foot', (.33, .315, .285), .92, bump=.004, bs=45, dirt=.55, dcol=(.10, .085, .065), var=.18)
    # clay tiles
    t = T(bpy, 'tile'); t.up, t.side = .20, .25; P = t.P; at = t.n('Attribute', dict(attribute_name='tint')).outputs['Color']; a, b, c = t.rgb(at); base = t.mix(t.mr(a, 0., 1., 0., 1., False), (.385, .140, .082), (.560, .240, .148)); base = t.mix(t.mr(b, .80, 1., 0., .75), base, (.52, .33, .20)); base = t.mix(t.mr(c, .86, 1., 0., .6), base, (.21, .085, .06)); n1 = t.noise(P, 9., 7, .66); n2 = t.noise(P, 46., 5, .65); base = t.scale(base, t.mr(n2, .28, .72, .78, 1.14)); base = t.mix(t.mr(n1, .50, .74, 0., .50), base, (.50, .36, .285)); base = t.mix(t.mr(t.noise(P, 5.2, 8, .7), .56, .74, 0., .60), base, (.10, .062, .048)); base = t.mix(t.mr(t.noise(P, 130., 3, .6), .60, .74, 0., .35), base, (.60, .52, .44)); M['tile'] = t.out(t.bsdf(base, .84, t.bump(t.add(n2, t.mul(t.noise(P, 210., 3), .5)), .0022), spec=.3), (.37, .165, .11))
    simple('mortar', (.37, .25, .195), .95, bump=.006, bs=70, dirt=.4, var=.22)
    # glass
    def glass(name, tint, refl, dustk):
        t = T(bpy, name); P = t.P; fr = t.n('Fresnel', None, IOR=1.52).outputs[0]; f = t.m('ADD', t.mul(fr, refl), .012, clamp=True); tr = t.n('BsdfTransparent', None, Color=tint).outputs[0]; gl = t.n('BsdfGlossy', None, Color=(.96, .985, 1.), Roughness=.004).outputs[0]; s = t.n('MixShader', None, i0=f, i1=tr, i2=gl).outputs[0]
        x, y, z = t.sep(P); du = t.noise(P, 6., 8, .7); wipe = t.noise(t.mapv(P, (1., 1., .35), (0, .5, 0)), 3.4, 5, .6, 1.5); d = t.mul(t.mr(t.mul(du, t.add(wipe, .5)), .38, .95), dustk); s2 = t.n('MixShader', None, i0=d, i1=s, i2=t.n('BsdfDiffuse', None, Color=(.50, .47, .42)).outputs[0]).outputs[0]; M[name] = t.out(s2)
    glass('glassT', (.33, .352, .355), 1.12, .050); glass('glassD', (.25, .268, .272), 1.15, .06)      # bronze grey film on the panes: dark by day, and by night the room shows through it at a third
    t = T(bpy, 'lens'); x, y, z = t.sep(t.P); pk = PAR['pack0'](t)
    for k_, xm in (('pack1', -8.25), ('porchL', -3.), ('pack2', 5.), ('pack3', 17.)): q = t.m('GREATER_THAN', x, xm); pk = t.add(t.mul(pk, t.sub(1., q)), t.mul(PAR[k_](t), q))
    pk = t.mul(pk, 26.); s1 = t.bsdf((.62, .60, .54), .25, t.bump(t.noise(t.P, 160., 2), .002), spec=.5, Transmission_Weight=.35); e = t.n('Emission', None, Color=(1., .73, .48), Strength=t.mul(pk, t.add(.07, t.rgb(t.n('Attribute', dict(attribute_name='tint')).outputs['Color'])[0]))); M['lens'] = t.out(t.n('AddShader', None, i0=s1, i1=e.outputs[0]).outputs[0])
    # concrete walk and curb
    def concrete(name, tone, dirt):
        t = T(bpy, name); P = t.P; d = t.tex(PH+'concrete_floor_worn_001/Diffuse.jpg', t.mapv(P, 1/2.3, (0, 0, .4)), True, box=.2); l = t.n('RGBToBW', i0=d).outputs[0]; n1 = t.noise(P, 1.1, 7, .62); n2 = t.noise(P, 60., 4, .65); c = t.scale(tone, t.mul(t.mr(l, .05, .16, .84, 1.10, False), t.mul(t.mr(n1, .3, .7, .82, 1.08), t.mr(n2, .3, .7, .9, 1.06)))); x, y, z = t.sep(P); st = t.mr(t.noise(P, 4.3, 7, .7), .47, .72, 0., dirt); c = t.mix(st, c, (.085, .072, .058)); c = t.mix(t.mr(t.noise(P, 17., 5, .7), .60, .78, 0., .35), c, (.36, .29, .21)); at = t.n('Attribute', dict(attribute_name='tint')).outputs['Color']; a_, b_, c_ = t.rgb(at); c = t.mix(t.mul(a_, .75), c, (.055, .048, .04))
        M[name] = t.out(t.bsdf(c, .88, t.bump(t.add(n2, t.mul(t.noise(P, 240., 3), .6)), .0022), spec=.3), np.array(tone)*.72)
    concrete('conc', (.40, .375, .335), .34); concrete('curb', (.36, .335, .295), .62)
    # wheel stop paint: yellow over older coats, chipped to concrete, scuffed by tyres
    def stopm(name, col, col2):
        t = T(bpy, name); P = t.P; n1 = t.noise(P, 24., 8, .72); n2 = t.noise(P, 7., 5, .6); x, y, z = t.sep(P); at = t.n('Attribute', dict(attribute_name='tint')).outputs['Color']; e, sc, zz = t.rgb(at); chip = t.mr(t.add(t.mul(n1, .8), t.add(t.mul(n2, .3), t.mul(e, .27))), .662, .682); under = t.mr(t.add(t.mul(n1, .8), t.add(t.mul(n2, .3), t.mul(e, .27))), .628, .660); c = t.scale(col, t.mr(t.noise(P, 3., 6, .65), .3, .7, .78, 1.05)); c = t.mix(under, c, col2); con = t.scale((.34, .32, .285), t.mr(t.noise(P, 90., 4), .3, .7, .6, 1.2)); c = t.mix(chip, c, con); c = t.mix(t.mul(t.mr(t.noise(t.mapv(P, (.5, 1, 6.)), 9., 6, .7), .44, .66), t.add(.30, t.mul(sc, .62))), c, (.035, .032, .030)); c = t.mix(t.mr(zz, 0., .55, .60, 0.), c, (.13, .105, .075)); h = t.sub(t.mul(t.noise(P, 120., 4, .6), .25), chip); M[name] = t.out(t.bsdf(c, t.mr(n1, .3, .7, .45, .8), t.bump(h, .0016), spec=.4), np.array(col)*.8)
    stopm('yellow', (.74, .46, .028), (.56, .38, .08)); stopm('blue', (.022, .10, .26), (.05, .14, .28))
    # room
    simple('iwall', (.66, .60, .51), .9, var=.03); simple('iceil', (.70, .67, .61), .95, var=.05, bump=.001, bs=150); simple('ifloor', (.22, .165, .12), .35, var=.2); simple('iwood', (.16, .085, .045), .38, var=.35, bump=.0004, bs=40); simple('itrim', (.72, .69, .63), .5, var=.03); simple('imetal', (.62, .60, .57), .4, .6); simple('ifab', (.075, .085, .105), .85, var=.12, bump=.0006, bs=600); simple('icork', (.36, .235, .135), .9, var=.2, bump=.0008, bs=260); simple('ishade', (.75, .66, .50), .9); simple('stem', (.07, .10, .035), .6)
    t = T(bpy, 'blind'); P = t.P; a, b, c = t.rgb(t.n('Attribute', dict(attribute_name='tint')).outputs['Color']); wv = t.noise(t.mapv(P, (900., 900., 260.)), 1., 2); z = t.sep(P)[2]; c = t.scale((.66, .625, .555), t.mul(t.mr(a, 0., 1., .90, 1.05, False), t.mul(t.mr(wv, .3, .7, .90, 1.05), t.mr(t.noise(t.mapv(P, (1, 1, .25)), 5., 5), .35, .7, 1.03, .88)))); M['blind'] = t.out(t.n('MixShader', None, i0=.34, i1=t.bsdf(c, .85, t.bump(wv, .0003), spec=.2), i2=t.n('BsdfTranslucent', None, Color=t.scale(c, .95)).outputs[0]).outputs[0])
    t = T(bpy, 'ilamp'); q = t.m('LESS_THAN', t.m('ABSOLUTE', t.sep(t.P)[0]), 10.); e = t.n('Emission', None, Color=(1., .75, .50), Strength=t.mul(18., t.add(t.mul(PAR['room'](t), q), t.mul(PAR['west'](t), t.sub(1., q))))); M['ilamp'] = t.out(e.outputs[0])
    return M
