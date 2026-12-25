"""Small things: grit and dry leaves on the lot, weeds in joints, and the furnishing seen through the glass. Church axes unless said."""
import math
import numpy as np, bpy
from geo import *
import mats, site_
import scene as S
rs = np.random.default_rng
def pebble(rng, n=0):
    """Rough little stone of 42 corners."""
    import itertools
    g = (1+5**.5)/2; V = np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float); F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]; V /= np.linalg.norm(V[0]); mid = {}; V = list(V); T = []
    def m(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid: v = V[a]+V[b]; V.append(v/np.linalg.norm(v)); mid[k] = len(V)-1
        return mid[k]
    for a, b, c in F: ab, bc, ca = m(a, b), m(b, c), m(c, a); T += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    V = np.array(V); V = V*(1+rng.normal(0, .13, (len(V), 1)))*np.array([1, rng.uniform(.6, .95), rng.uniform(.4, .7)]); return V, np.array(T)
def tri_mesh(name, V, T, mat, smooth, C=None, col=None, loc=ORG): return mesh(bpy, name, V, np.zeros((0, 4), int), mat, smooth, T, C, loc=loc, col=col)
def materials(MT):
    t = mats.T(bpy, 'grit'); a, b, c = t.rgb(t.n('Attribute', dict(attribute_name='tint')).outputs['Color']); col = t.mix(a, (.13, .115, .10), (.42, .33, .245)); MT['grit'] = t.out(t.bsdf(t.scale(col, t.add(.6, t.mul(b, .7))), .9, spec=.3))
    t = mats.T(bpy, 'leaf'); a, b, c = t.rgb(t.n('Attribute', dict(attribute_name='tint')).outputs['Color']); col = t.mix(a, (.16, .085, .038), (.36, .235, .105)); MT['leaf'] = t.out(t.n('MixShader', None, i0=.2, i1=t.bsdf(t.scale(col, t.add(.6, t.mul(b, .7))), .7, spec=.3), i2=t.n('BsdfTranslucent', None, Color=col).outputs[0]).outputs[0])
    t = mats.T(bpy, 'weed'); a, b, c = t.rgb(t.n('Attribute', dict(attribute_name='tint')).outputs['Color']); col = t.mix(a, (.10, .115, .035), (.40, .31, .14)); MT['weed'] = t.out(t.bsdf(col, .7, spec=.3))
    t = mats.T(bpy, 'shade'); z = t.sep(t.P)[2]; MT['shade'] = t.out(t.n('AddShader', None, i0=t.bsdf((.70, .60, .45), .9), i1=t.n('Emission', None, Color=(1., .60, .30), Strength=t.mul(MT['_par']['lamp'](t), t.mr(z, 1.60, 1.95, .115, .055))).outputs[0]).outputs[0])
    t = mats.T(bpy, 'petal'); a, b, c = t.rgb(t.n('Attribute', dict(attribute_name='tint')).outputs['Color']); col = t.mix(a, (.86, .74, .78), (.80, .46, .56)); MT['petal'] = t.out(t.n('MixShader', None, i0=.4, i1=t.bsdf(col, .5, spec=.3), i2=t.n('BsdfTranslucent', None, Color=col).outputs[0]).outputs[0])
def lot_litter(MT, col, rng):
    """Grit thick against the curb, the wheel stops and in the drains of the surface, thin in the open. Leaves gather behind the stops."""
    Vs, Ts, Cs, n0 = [], [], [], 0; shapes = [pebble(rng) for _ in range(9)]
    def put(x, d, r, k=None):
        nonlocal n0; V, T = shapes[rng.integers(9)]; a = rng.uniform(0, 6.28); c, s = math.cos(a), math.sin(a); W = (V@np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]))*r; W = W+[x, -d, float(S.lz(x, d))+r*.28]; Vs.append(W); Ts.append(T+n0); n0 += len(W); t = np.array([rng.random(), rng.random(), 0, 1]); Cs.append(np.broadcast_to(t, (len(W), 4)))
    N = 0
    while N < 9000:                                          # uneven drifts from slow noise
        d = 2.62+rng.exponential(1.1) if rng.random() < .55 else rng.uniform(3, 22.5); x = rng.uniform(-10.5, 10.5)
        if d > 22.8 or d < float(S.curb_d(x))+.01 or abs(x) > 1.+.62*(26-d): continue
        q = .5+.5*math.sin(x*1.9+2.1*math.sin(d*.8))*math.sin(d*1.3+1.7*math.sin(x*.7))
        if rng.random() > .12+q*q: continue
        near = max(25.2-d, 2.); r = min(.0011+rng.exponential(.0014)+(.0035 if rng.random() < .04 else 0), .009)
        if r < near*.00012: r = near*.00012+rng.exponential(.0008)
        put(x, d, r); N += 1
    tri_mesh('grit', np.concatenate(Vs), np.concatenate(Ts), MT['grit'], False, np.concatenate(Cs), col)
    m = M('leaf', 'leaf', True)
    def leaf(p, L, w, az, rng, tilt=0.):
        u = np.linspace(0, 1, 7); v = np.linspace(-1, 1, 5); U, V = np.meshgrid(u, v); wd = w*np.sin(np.pi*np.clip(U, 0, 1)**.8)**.8; k1, k2 = rng.uniform(.1, .9), rng.uniform(.2, 1.2); X = (U-.5)*L; Y = V*wd; Z = k1*L*.5*(2*U-1)**2+k2*Y**2/w+rng.normal(0, .02*w, U.shape); c, s = math.cos(az), math.sin(az); G = np.stack([X*c-Y*s, X*s+Y*c, Z-Z.min()+.001], -1)+p; m.grid(G, a=(rng.random(), rng.random(), 0, 1))
    for _ in range(150):
        k = rng.random()
        if k < .45: x0, _b = STOPS_[rng.integers(len(STOPS_))]; x = x0+rng.uniform(-1.1, 1.1); d = 3.13-.12-abs(rng.normal(0, .07)) if rng.random() < .6 else 3.13+.11+abs(rng.normal(0, .06))
        elif k < .85: x = rng.uniform(-9, 9); d = float(S.curb_d(x))+.02+abs(rng.normal(0, .06))
        else: x = rng.uniform(-6, 6); d = rng.uniform(4, 21)
        if abs(x) > 1.+.62*(26-d): continue
        leaf(np.array([x, -d, float(S.lz(x, d))]), rng.uniform(.02, .055), rng.uniform(.006, .014), rng.uniform(0, 6.28), rng)
    put_(m, MT['leaf'], col, 'leaves')
    w = M('weed', 'weed', True)
    for x, d, n, h in ((-3.76, 2.70, 16, .10), (3.74, 2.72, 12, .07), (-2.74, 2.66, 9, .06), (6.31, 2.99, 14, .09), (-6.20, 2.97, 10, .07), (-1.31, 2.66, 8, .05), (9.1, 3.0, 16, .12), (-8.8, 3.0, 12, .08), (.92, 3.28, 7, .045), (-3.52, 3.26, 8, .05)):
        for _ in range(n): az = rng.uniform(0, 6.28); L = h*rng.uniform(.5, 1.1); b = rng.uniform(.1, .9); s_ = np.linspace(0, 1, 6); c, s = math.cos(az), math.sin(az); r = L*b*s_**1.7; p = np.array([x+rng.normal(0, .02), -d-abs(rng.normal(0, .008)), float(S.lz(x, d))-.005])+np.stack([c*r, s*r, L*(s_-.25*b*s_**2)], 1); wd = .0016*(1-s_**2)+.0002; q = np.stack([-s*wd, c*wd, 0*wd], 1); w.grid(np.stack([p-q, p+q]), a=(rng.random(), 0, 0, 1))
    put_(w, MT['weed'], col, 'weeds')
def put_(m, mat, col, name): V, F, bad, C = m.arrays(); return mesh(bpy, name, V, F, mat, m.smooth, tri_of(bad), C, col=col)
def furnish(MT, col, desk, rng):
    """A reception desk lamp, a floor lamp, a vase with a cherry branch, a plant by the window."""
    w, me, sh = M('vase', 'white', True), M('stand', 'imetal', True), M('shade', 'shade', True); x, y, z = desk; vx, vy = x-.62, y-.05
    w.lathe([(0, 0), (.052, 0), (.064, .02), (.082, .09), (.078, .16), (.050, .225), (.034, .262), (.038, .285), (.034, .285), (.030, .262)], (vx, vy, z), 2, 40)
    for cx, cy, z0, h, r0, r1 in ((x+.72, y+.02, z, .30, .15, .105), (-2.30, 7.62, .16, 1.42, .22, .16)):
        me.lathe([(0, .02), (.10, .02), (.10, .0)], (cx, cy, z0), 2, 28); me.rod([(cx, cy, z0+.01), (cx, cy, z0+h+.05)], .010, 12); sh.lathe([(r0, h-.02), (r1, h+.25)], (cx, cy, z0), 2, 40); sh.lathe([(r1-.003, h+.25), (r0-.003, h-.02)], (cx, cy, z0), 2, 40); S.lamp(col, 'POINT', (cx, cy, z0+h+.11), 9., .05, (1., .60, .30))
    bk, pe = M('branch', 'iwood', True), M('petal', 'petal', True)
    def flower(c, n, r):
        n = n/np.linalg.norm(n); a = np.cross(n, (0, 0, 1.)); a /= max(np.linalg.norm(a), 1e-6); b = np.cross(n, a); f0 = rng.uniform(0, 6.28); t = (rng.random()*.6, 0, 0, 1)
        for k in range(5): th = f0+k*1.2566; d = a*math.cos(th)+b*math.sin(th); s = np.cross(n, d); u = np.array([0, .3, .65, .9, 1.]); wd = np.array([.12, .62, 1., .72, .16])*r*.48; pt = c+(u*r)[:, None]*d+(.42*r*u**1.5)[:, None]*n; pe.grid(np.stack([pt-wd[:, None]*s+.10*wd[:, None]*n, pt, pt+wd[:, None]*s+.10*wd[:, None]*n]), a=t)
    def twig(p, d, L, r, lev):
        n = 9; P_ = [np.array(p, float)]; d = np.array(d, float)
        for i in range(n-1): d = d+rng.normal(0, .13, 3)+np.array([0, 0, .03]); d /= np.linalg.norm(d); P_.append(P_[-1]+d*L/(n-1))
        P_ = np.array(P_); bk.rod(P_, r, 7, taper=np.linspace(1, .45, n))
        for i in range(2, n):
            if lev < 2 and rng.random() < .5: q = P_[i]-P_[i-1]; q = q/np.linalg.norm(q)+rng.normal(0, .55, 3); twig(P_[i], q/np.linalg.norm(q), L*rng.uniform(.3, .5), r*.55, lev+1)
            if lev > 0 or i > 4:
                for _ in range(rng.integers(1, 4)): f = rng.normal(0, 1, 3); f /= np.linalg.norm(f); flower(P_[i]+f*.018, f, rng.uniform(.013, .017))
    for k in range(4): a = rng.uniform(0, 6.28); twig((vx, vy, z+.27), (math.cos(a)*.45, math.sin(a)*.35, 1.), rng.uniform(.42, .72), .0055, 0)
    for m, k in ((w, 'white'), (me, 'imetal'), (sh, 'shade'), (bk, 'iwood'), (pe, 'petal')): put_(m, MT[k], col, 'room_'+m.name)
    pl = site_.ph('potted_plant_02', ['potted_plant_02_pot', 'potted_plant_02_leaves', 'potted_plant_02_dirt'])
    for m in pl['potted_plant_02_leaves'].data.materials:                # an indoor plant in lamp light: deeper, less yellow green
        nt = m.node_tree
        for n in [n for n in nt.nodes if n.type in ('BSDF_PRINCIPLED', 'BSDF_TRANSLUCENT')]:
            thru = n.type == 'BSDF_TRANSLUCENT'; i = n.inputs['Color' if thru else 'Base Color']
            if i.links: h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .62; h.inputs['Value'].default_value = .22 if thru else .50; h.inputs['Hue'].default_value = .515; f = i.links[0].from_socket; nt.links.new(f, h.inputs['Color']); nt.links.new(h.outputs['Color'], i)
    for x_, y_, s_ in ((1.62, -1.72, 1.55), (-4.6, 7.4, 1.8), (5.9, 1.1, 1.6)):
        for o in pl.values(): site_.inst(o, np.array(ORG)+[x_, y_, .16], x_*2, s_, col)
from maps import STOPS as STOPS_
def build(MT, PAR, inf, lot=True):
    MT['_par'] = PAR; materials(MT); col = S.coll('props'); rng = rs(31); furnish(MT, col, inf['desk'], rng)
    if lot: lot_litter(MT, col, rng)
