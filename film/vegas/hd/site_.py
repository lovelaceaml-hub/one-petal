"""Everything around the church: lots, beds, walks, avenue, neighbours, trees, cars, poles, roof plant. World metres.
Layout read from USDA NAIP aerial photographs and USGS lidar, both public domain. Buildings and cars are generic."""
import math, os
import numpy as np, cv2, bpy
from geo import *
import mats, maps
from maps import noise, fbm, ss, crack
import scene as S
from shapely.geometry import Polygon, LineString, Point, box as sbox_
from shapely.ops import unary_union
SX0, SX1, SY0, SY1, SM = -140., 100., -140., 52., .05
rs = np.random.default_rng
def rnd(p, r): return Polygon(p).buffer(-r).buffer(r*2).buffer(-r)          # rounded corners like real curb returns
GRAVEL = [rnd(p, r) for p, r in (
 ([(-41.6, -10), (-32.2, -10.2), (-31.2, -14), (-31.4, -22), (-34.8, -28), (-35.6, -45), (-36.6, -57.5), (-41, -57.8), (-41.6, -47)], .8), ([(-160, -70.2), (-41, -70.2), (-37.6, -66), (-36.4, -68), (-36.4, -73.5), (-39.5, -75.6), (-160, -75.6)], 1.2),
 ([(-27.6, -70.5), (-26, -73.4), (-23, -75.6), (37.4, -75.6), (40.2, -73), (40.4, -52), (35, -52), (34, -64), (26, -69), (4, -69.4), (-26, -69.4)], 1.), ([(33, -31.6), (36.6, -30.2), (39.2, -33), (40.2, -52), (33.8, -52)], .9), ([(32.8, 14), (35, 19.8), (38.2, 19), (38.6, -18.2), (36.2, -19.8), (31.4, -19.4), (33, -8)], .8),
 ([(-29.4, -30.6), (-26.4, -30.6), (-26.4, -36.6), (-29.4, -36.6)], .7), ([(-28.6, -46.6), (-25.2, -46.6), (-25.2, -52), (-28.6, -56)], .7), ([(-28.2, -61.6), (-24.6, -61.6), (-24.6, -67.4), (-28.2, -67.4)], .7), ([(-9.6, -46.8), (-6.8, -46.8), (-6.8, -56), (-9.6, -56)], .7), ([(-46, 24), (-43.8, 24), (-43.8, 14.6), (-46, 14.6)], .5), ([(-46.6, 5.6), (-44.4, 5.6), (-44.4, -2.6), (-46.6, -2.6)], .5), ([(-70, 5.6), (-67.6, 5.6), (-67.6, -2.6), (-70, -2.6)], .5), ([(-80, 6), (-77.6, 6), (-77.6, -3), (-80, -3)], .5),
 ([(-160, -97.4), (-88, -96), (-80, -93.2), (-60, -92.4), (-5, -92.6), (36.6, -93.4), (39, -94.4), (36.6, -95.6), (5, -96.3), (-20, -98.8), (-60, -99.6), (-160, -99.6)], .4), ([(68, -97.6), (74, -96.6), (160, -96.6), (160, -99.6), (74, -99.6), (68, -98.8)], .4), ([(43.6, 14), (45, 16), (47, 14.4), (49.4, -16), (48.4, -19), (46.6, -18), (44, -8)], .5), ([(48.4, -47), (50, -46.4), (51.4, -48), (53.4, -70), (52.4, -73.4), (50.8, -73.4), (48.4, -52)], .5),
 ([(-160, -117), (37.6, -117), (40.6, -120), (40.6, -123.2), (-160, -123.2)], .8), ([(62.4, -118), (64, -117), (160, -117), (160, -127), (62.4, -127)], .8), ([(-110, 34.2), (-30, 34.2), (35.6, 33.6), (35.6, 29.6), (24, 30.6), (4, 32.4), (-30, 32.6), (-110, 32.6)], .5), ([(-41, 24.6), (-32, 24.8), (-32, 22), (-38, 20), (-39.4, 12), (-41, 12)], .8),
 ([(56.6, -40.4), (60, -39), (160, -39), (160, -44), (62, -44), (61, -66), (160, -68), (160, -75.6), (66, -75.6), (59, -72)], 1.2), ([(53.6, 16.6), (58, 19), (59, -29.4), (56.6, -31), (54.6, -24)], .8))]
WALK = [rnd(p, r) for p, r in (([(-160, -75.7), (-40, -75.7), (-37.6, -77.4), (-38.4, -78.6), (-160, -78.6)], .5), ([(-24, -75.7), (37.4, -75.7), (41.2, -72), (41.4, -30), (40.8, -28.4), (42.4, -29.6), (43, -74), (38.4, -78.6), (-24.4, -78.6), (-26, -77)], .7), ([(-160, -113.9), (38.5, -113.9), (43.6, -118.6), (44.4, -140), (42.4, -140), (41.6, -120), (38, -116.9), (-160, -116.9)], .7), ([(38.7, 20), (40.6, 20), (40.9, -19), (38.9, -20)], .5), ([(64.4, -113.9), (160, -113.9), (160, -116.9), (65, -116.9), (62.2, -119.4), (62.2, -140), (60, -140), (60, -118)], .7), ([(58, -73), (63, -78.6), (160, -78.6), (160, -75.7), (65.4, -75.7), (59, -71)], .7))]
ROAD = [Polygon([(-160, -78.4), (160, -78.4), (160, -114.1), (-160, -114.1)]), Polygon([(40, 60), (55, 60), (58, -78), (42.6, -78)]), Polygon([(43, -112), (61, -112), (61, -150), (44, -150)])]
BLD = dict(b6700=[(3.2, -38.4), (24.8, -38.4), (24.6, -45.9), (14.0, -45.9), (14.0, -61.8), (5.2, -61.8), (5.2, -44.6), (3.2, -44.6)], b6750=[(-64.2, -19.2), (-42.2, -19.2), (-42.2, -47.2), (-64.2, -47.2)])
def raster(polys, ss_=2, w=int((SX1-SX0)/SM), h=int((SY1-SY0)/SM)):
    im = np.zeros((h, w), 'u1')
    for p in (polys if isinstance(polys, (list, tuple)) else [polys]):
        for q in (p.geoms if hasattr(p, 'geoms') else [p]):
            if q.is_empty: continue
            f = lambda c: np.round(np.stack([(np.array(c)[:, 0]-SX0)/SM, (SY1-np.array(c)[:, 1])/SM], 1)*16).astype(np.int32); cv2.fillPoly(im, [f(q.exterior.coords)], 255, cv2.LINE_AA, 4)
    return im.astype('f4')/255
def site_maps():
    """Tone, paint, cracks and ground kinds for the whole neighbourhood at 5 cm."""
    w, h = int((SX1-SX0)/SM), int((SY1-SY0)/SM); m = SM; rng = rs(5); P = lambda x, y: ((x-SX0)/m, (SY1-y)/m); gr, wk, rd = raster(GRAVEL), raster(WALK), raster(ROAD)
    pt = np.zeros((h, w), 'f4'); ye = np.zeros((h, w), 'f4')
    def bar(im, a, b, wd=.10, v=1.): a, b = np.array(a, float), np.array(b, float); t = (b-a)/np.linalg.norm(b-a); n = np.array([-t[1], t[0]])*wd/2; cv2.fillPoly(im, [np.round(np.array([P(*q) for q in (a+n, b+n, b-n, a-n)])*16).astype(np.int32)], v, cv2.LINE_AA, 4)
    def stalls(x0, x1, y0, y1, p=2.72):
        for x in np.arange(x0, x1+.1, p): bar(pt, (x, y0), (x, y1))
    stalls(-23, 1.5, -30.4, -36); stalls(-23, 1.5, -36, -41.6); stalls(-22.6, -10.4, -47, -52); stalls(-22.6, -10.4, -52, -57); stalls(-22.6, 1.6, -64.2, -69.3); stalls(6, 24, -33.4, -38.2); stalls(16, 34, -64, -69); stalls(-108, -47, 24.4, 19.2); stalls(-108, -47, 19.2, 14); stalls(-108, -80, 6.4, 1.6); stalls(-108, -80, 1.6, -3.4); stalls(-67, -47, 6.4, 1.6); stalls(-67, -47, 1.6, -3.4); stalls(-82, -52, -62.6, -68); stalls(-60, -36, 34.8, 40.2); stalls(0, 30, 51.8, 57); stalls(-140, 40, -123.6, -128.8)
    for y in np.arange(-14, 19, 2.72): bar(pt, (15.4, y), (20.6, y)); bar(pt, (27.8, y), (33, y))
    for y in np.arange(-46, -20, 2.72): bar(pt, (-72, y), (-66.6, y)); bar(pt, (-83, y), (-77.6, y))
    for y in (-81.7, -85.2, -88.8, -103.2, -106.8, -110.4):                                                                                     # lanes of the avenue: broken lines, edge lines
        for x in np.arange(-140, 40, 12.2): bar(pt, (x, y), (x+3.05, y), .12)
        for x in np.arange(64, 100, 12.2): bar(pt, (x, y), (x+3.05, y), .12)
    for a, b in (((-140, -92.0), (36, -92.8)), ((-140, -100.2), (36, -96.8))): bar(ye, a, b, .12)
    for x in (41.4, 60.6): 
        for y0, y1 in ((-79.2, -91.6), (-100.6, -113.4)): bar(pt, (x, y0), (x, y1), .32)
    for x in (47, 50.4, 53.8): bar(pt, (x-3, -76.8+0*x), (x-.2, -76.8), .3)
    ck = np.zeros((h, w), 'f4')
    for _ in range(620): crack(ck, rng.uniform(0, w), rng.uniform(0, h), rng.choice([0, math.pi/2, rng.uniform(0, 6.3)]), rng.uniform(3, 22)/m, rng.uniform(.5, 1.0), rng, .45, .07, 9, True, 0, True)
    for y in (-83.4, -87, -101.8, -108.6): crack(ck, 0, P(0, y)[1], .0, w, .9, rng, .12, .03, 9, False)
    n = cv2.imread(DATA+'naip_2024.jpg')[..., ::-1]; xf = np.load(DATA+'map_to_plan.npz'); R, t = xf['R'], xf['t']; q = 8; X, Y = np.meshgrid(SX0+(np.arange(w//q)+.5)*m*q, SY1-(np.arange(h//q)+.5)*m*q); p = (np.stack([X.ravel(), Y.ravel()], 1)-t)@R; na = cv2.remap(np.asarray(n[1000:5000, 1000:5000, :3]).astype('f4'), ((p[:, 0]+1500)/.5-.5-1000).reshape(X.shape).astype('f4'), ((1500-p[:, 1])/.5-.5-1000).reshape(X.shape).astype('f4'), cv2.INTER_CUBIC)/255.; na = np.clip(na, .02, 1)**2.2; l = na.mean(-1); med = cv2.medianBlur((np.clip(l*4, 0, 1)*255).astype('u1'), 41).astype('f4')/255/4; med = cv2.GaussianBlur(med, (0, 0), 5); lot = cv2.resize(med, (w, h), interpolation=cv2.INTER_CUBIC); lot = np.clip(lot/.155, .66, 1.3)
    tn = np.where(rd > .5, np.clip(lot, .8, 1.15), lot)*(1+.06*fbm(h, w, 90, 1)+.045*fbm(h, w, 14, 2, 3)); 
    for yy in (-80.0, -83.4, -87., -90.4, -101.8, -105., -108.6, -112.2):                                                                      # oil line in the middle of each lane, worn wheel paths
        yy_ = (SY1-yy)/m; g = np.exp(-((np.arange(h)[:, None]-yy_)/(.42/m))**2); tn -= .10*g*rd*(1+.3*noise(1, w, 200, int(-yy*10))[0][None]); 
        for s in (-.9, .9): g = np.exp(-((np.arange(h)[:, None]-yy_-s/m)/(.24/m))**2); tn += .05*g*rd
    dots = np.zeros((h, w), 'f4')
    for _ in range(5200): cv2.circle(dots, (int(rng.uniform(0, w)), int(rng.uniform(0, h))), int(abs(rng.normal(0, 1.4))), float(rng.uniform(.25, .8)), -1, cv2.LINE_AA)
    tn -= .4*dots*(1-gr); wear = .42+.30*fbm(h, w, 30, 7)+.36*fbm(h, w, 4, 8, 2); pt *= 1-ss(wear, .6, 1.2)*.85; ye *= 1-ss(wear, .7, 1.3)*.8; k = np.clip(1-gr-wk, 0, 1)
    maps.save('site_tone', np.stack([tn*.5, pt*k, np.clip(ck, 0, 1)*k], -1).astype('f4')); maps.save('site_kind', np.stack([wk, gr, rd], -1)); maps.save('site_yel', ye*k)
# ---------------------------------------------------------------- materials for the surroundings
def site_mats(MT, PAR):
    t = mats.T(bpy, 'ground'); P = t.P; x, y, z = t.sep(P); u = t.m('DIVIDE', t.sub(x, SX0), SX1-SX0); v = t.m('DIVIDE', t.sub(y, SY0), SY1-SY0); uv = t.vec(u, v); r, g, b = t.rgb(t.tex(CACHE+'site_tone.png', uv, ext='EXTEND')); wk, gr, rd = t.rgb(t.tex(CACHE+'site_kind.png', uv, ext='EXTEND')); ye = t.tex(CACHE+'site_yel.png', uv, ext='EXTEND')
    lx = t.sub(x, EX); ly = t.sub(YWL, y); luv = t.vec(t.m('DIVIDE', t.sub(lx, maps.LX0), maps.LX1-maps.LX0), t.sub(1., t.m('DIVIDE', t.sub(ly, maps.LD0), maps.LD1-maps.LD0))); r1, g1, b1 = t.rgb(t.tex(CACHE+'lot_tone.png', luv, ext='EXTEND')); c1, c2, c3 = t.rgb(t.tex(CACHE+'lot_crack.png', luv, ext='EXTEND')); inside = t.mul(t.mul(t.mr(lx, maps.LX0, maps.LX0+.8), t.mr(lx, maps.LX1-.8, maps.LX1, 1., 0.)), t.mul(t.mr(ly, 1., 1.2), t.mr(ly, 14.6, 16.4, 1., 0.))); sel = lambda a, b_: t.m('MULTIPLY_ADD', t.sub(b_, a), inside, a); r, g, b = sel(t.m('MULTIPLY_ADD', r, .66, .10), r1), sel(g, g1), sel(b, c1)
    A4 = mats.PH+'asphalt_04/Diffuse.jpg'; a = t.tex(A4, t.mapv(P, 1/4.04), True); a2 = t.tex(A4, t.mapv(P, 1/3.7, (0, 0, 1.1), (.3, .6, 0)), True); c = t.mix(t.mr(t.noise(P, .45, 5), .44, .56), a, a2); c = t.hsv(c, .5, .75, 1.12); c = t.mix(rd, c, t.scale(c, .62)); c = t.scale(c, t.mul(r, 2.)); c = t.mix(t.mul(b1, t.mul(inside, .7)), c, (.12, .075, .045)); c = t.mix(b, c, (.024, .021, .018)); c = t.mix(t.mul(g, .9), c, (.55, .545, .52)); c = t.mix(t.mul(ye, .85), c, (.50, .30, .03)); c = t.mix(t.mul(t.mul(c3, inside), .85), c, (.05, .16, .30))
    con = t.scale((.42, .385, .335), t.mul(t.mr(t.noise(P, .9, 7, .65), .3, .7, .78, 1.1), t.mr(t.noise(P, 40., 4), .3, .7, .9, 1.06))); jx = t.m('PINGPONG', t.add(x, t.mul(y, 0.)), .762); jy = t.m('PINGPONG', y, .762); j = t.m('MINIMUM', t.m('GREATER_THAN', jx, .007), t.m('GREATER_THAN', jy, .007)); con = t.scale(con, t.m('MULTIPLY_ADD', j, .55, .45)); c = t.mix(wk, c, con)
    gv = t.tex(mats.PH+'gravel_floor_02/Diffuse.jpg', t.mapv(P, 1/2.), True); gl = t.n('RGBToBW', i0=gv).outputs[0]; gc = t.scale(t.mix(t.noise(P, .35, 5), (.375, .262, .195), (.44, .33, .25)), t.mr(gl, .1, .6, .55, 1.5, False)); c = t.mix(gr, t.scale(c, 1.08), gc)
    h = t.add(t.mul(t.tex(CACHE+'asphalt_floor_height.png', t.mapv(P, 1/2.35, (0, 0, .347))), .6), t.mul(t.tex(mats.PH+'gravel_floor_02/Displacement.png', t.mapv(P, 1/2.)), t.mul(gr, 5.))); MT['ground'] = t.out(t.bsdf(c, .86, t.bump(h, .0045), spec=.4), (.20, .175, .15))
    def st(name, col, rough=.9, bump=.004, tile=True, dirt=.18):
        t = mats.T(bpy, name); P = t.P; n1 = t.noise(P, .8, 6, .6); n2 = t.noise(t.mapv(P, (1, 1, .15)), 3., 5, .6); c = t.scale(col, t.mul(t.mr(n1, .3, .7, .88, 1.06), t.mr(n2, .3, .7, .92, 1.04))); c = t.mix(t.mr(t.noise(P, 7., 6, .7), .5, .8, 0., dirt), c, (.2, .16, .11)); MT[name] = t.out(t.bsdf(c, rough, t.bump(t.tex(CACHE+'plaster_coarse.png', t.mapv(P, 1/3.3), box=.2), bump) if tile else None, spec=.3), np.array(col)*.9)
    st('s_tan', (.50, .40, .29)); st('s_tan2', (.55, .46, .36)); st('s_grey', (.47, .46, .45)); st('s_white', (.62, .60, .56)); st('s_brown', (.24, .15, .10)); st('s_block', (.40, .31, .235), .95, .003); st('s_roof', (.60, .60, .58), .8, .002, True, .55); st('s_rooft', (.46, .43, .39), .9, .002, True, .4); st('s_curb', (.42, .39, .34), .9, .002, False, .45); st('s_red', (.36, .075, .035), .7, .001, False, .2)
    t = mats.T(bpy, 's_rtile'); P = t.P; n = t.noise(P, 2.2, 6, .65); at = t.n('Attribute', dict(attribute_name='tint')).outputs['Color']; a, b, c_ = t.rgb(at); c = t.mix(a, (.42, .25, .15), (.56, .37, .245)); c = t.scale(c, t.mr(n, .3, .7, .75, 1.1)); MT['s_rtile'] = t.out(t.bsdf(c, .85, t.bump(t.noise(P, 60., 3), .003), spec=.3), (.44, .28, .18))
    t = mats.T(bpy, 's_glass'); P = t.P; fr = t.n('Fresnel', None, IOR=1.5).outputs[0]; at = t.n('Attribute', dict(attribute_name='tint')).outputs['Color']; a, b, c_ = t.rgb(at); room = t.noise(t.mapv(P, (1., 1., 1.6)), 1.1, 5, .6); e = t.n('Emission', None, Color=t.mix(b, (1., .62, .33), (1., .82, .62)), Strength=t.mul(t.mul(a, t.mr(room, .28, .72, .25, 1.4)), PAR['city'](t))).outputs[0]; dk = t.n('AddShader', None, i0=t.n('BsdfDiffuse', None, Color=(.02, .022, .026)).outputs[0], i1=e).outputs[0]; MT['s_glass'] = t.out(t.n('MixShader', None, i0=t.m('ADD', t.mul(fr, 1.4), .01, clamp=True), i1=dk, i2=t.n('BsdfGlossy', None, Roughness=.02).outputs[0]).outputs[0])
    for n, c, k in (('s_warm', (1., .66, .36), 14.), ('s_led', (1., .86, .68), 30.), ('s_redl', (1., .06, .03), 6.), ('s_head', (1., .93, .80), 60.), ('s_green', (.10, 1., .55), 12.)): t = mats.T(bpy, n); MT[n] = t.out(t.n('Emission', None, Color=c, Strength=t.mul(PAR['street'](t), k)).outputs[0])
    M_ = lambda n, c, r, m=0., s=.5: MT.__setitem__(n, (lambda t: t.out(t.bsdf(c, r, None, m, s)))(mats.T(bpy, n)))
    M_('s_pole', (.23, .225, .21), .5, .6); M_('s_dark', (.03, .03, .032), .5); M_('s_metal', (.52, .53, .53), .42, .7); M_('s_tyre', (.018, .018, .019), .85); M_('s_rim', (.45, .46, .47), .3, .9); M_('s_duct', (.55, .555, .55), .5, .35); M_('s_chrome', (.6, .6, .6), .15, 1.); M_('s_lens', (.42, .43, .45), .12); M_('s_tail', (.22, .010, .008), .15); M_('s_plastic', (.05, .05, .052), .6)
    t = mats.T(bpy, 's_cglass'); fr = t.n('Fresnel', None, IOR=1.5).outputs[0]; dust = t.mr(t.noise(t.P, 5., 6, .7), .42, .8, .02, .16); inner = t.n('MixShader', None, i0=dust, i1=t.n('BsdfTransparent', None, Color=(.36, .38, .375)).outputs[0], i2=t.n('BsdfDiffuse', None, Color=(.30, .26, .21)).outputs[0]).outputs[0]; MT['s_cglass'] = t.out(t.n('MixShader', None, i0=t.m('ADD', t.mul(fr, 1.25), .01, clamp=True), i1=inner, i2=t.n('BsdfGlossy', None, Roughness=.012).outputs[0]).outputs[0])
    t = mats.T(bpy, 's_part'); c = t.n('Attribute', dict(attribute_name='fcol')).outputs['Color']; MT['s_part'] = t.out(t.bsdf(t.mix(t.mr(t.noise(t.P, 9., 5, .7), .4, .8, 0., .2), c, (.22, .18, .14)), .42, spec=.45))
    t = mats.T(bpy, 's_paint'); oi = t.n('ObjectInfo'); c = oi.outputs['Color']; P = t.P; d = t.mr(t.noise(P, 3., 6, .7), .4, .8, 0., .25); MT['s_paint'] = t.out(t.bsdf(t.mix(d, c, (.25, .20, .15)), .28, None, .15, .5, Coat_Weight=.8, Coat_Roughness=.06))
    # palms: bark, live and dead fronds
    t = mats.T(bpy, 'p_bark'); t.up, t.side = 0., .22; P = t.P; x, y, z = t.sep(P); rg = t.m('SINE', t.add(t.mul(z, 42.), t.mul(t.noise(P, 4., 3), 5.))); n = t.noise(t.mapv(P, (6, 6, 1.2)), 3., 5, .65); MT['p_bark'] = t.out(t.bsdf(t.scale((.255, .19, .135), t.mul(t.mr(n, .3, .7, .6, 1.25), t.mr(rg, -1., 1., .80, 1.05))), .95, t.bump(t.add(n, t.mul(rg, .2)), .03), spec=.2))
    def leaf(name, c, c2):
        t = mats.T(bpy, name); t.up, t.side = 0., .07;      # crowns stand above most lamps
        n = t.noise(t.P, 2., 4); c_ = t.mix(n, c, c2); d = t.bsdf(c_, .55, spec=.35); tr = t.n('BsdfTranslucent', None, Color=t.scale(c_, 1.5)).outputs[0]; MT[name] = t.out(t.n('MixShader', None, i0=.32, i1=d, i2=tr).outputs[0])
    leaf('p_green', (.050, .085, .026), (.085, .115, .036)); leaf('p_dead', (.26, .185, .10), (.17, .115, .065))
# ---------------------------------------------------------------- plants
def palm_crown(rng, seed=0):
    """Fan palm crown: about 36 live fans, a skirt of dead ones."""
    g, d = M('g', 'p_green'), M('d', 'p_dead')
    def fan(m, az, el, L, R, droop, n=26):
        ca, sa = math.cos(az), math.sin(az); out = np.array([ca, sa, 0]); up = np.array([0, 0, 1.]); D = out*math.cos(el)+up*math.sin(el); side = np.array([-sa, ca, 0]); N = np.cross(side, D); s = np.linspace(0, 1, 6); pt = (s*L)[:, None]*D-(s**2*L*.16)[:, None]*up; m.add(np.concatenate([pt-side*.012, pt+side*.012]), [(i, i+1, i+7, i+6) for i in range(5)]); o = pt[-1]; tw = rng.normal(0, .35)
        for k in range(n):
            a = (k/(n-1)-.5)*4.1+rng.normal(0, .04); dr = D*math.cos(a)+(side*math.cos(tw)+N*math.sin(tw))*math.sin(a); l = R*(.80+.20*math.cos(a*.8))*rng.uniform(.88, 1.08); w = .026*R/.8; q = np.cross(dr, N); q /= max(np.linalg.norm(q), 1e-6); s = np.array([0, .35, .62, .84, 1.]); ww = np.array([.35, 1, .9, .55, .06])*w; dz = -droop*(s**2.6)*l*rng.uniform(.6, 1.3); p = o+(s*l)[:, None]*dr+dz[:, None]*up; m.add(np.concatenate([p-q*ww[:, None], p+q*ww[:, None]]), [(i, i+1, i+6, i+5) for i in range(4)])
    for i in range(40): f = i/39; fan(g, i*2.39996+rng.normal(0, .15), math.radians(82-112*f**.9)+rng.normal(0, .07), rng.uniform(.95, 1.35), rng.uniform(.72, .92), .25+.35*f)
    for i in range(34): fan(d, i*2.39996+rng.normal(0, .3), math.radians(-42-38*rng.random()), rng.uniform(.7, 1.1), rng.uniform(.55, .8), .5, 18)
    return g, d
def flat(m): return np.concatenate(m.V), np.concatenate(m.F)
def inst(ob, loc, rz=0., s=1., col=None, color=None, tilt=(0, 0)): o = bpy.data.objects.new(ob.name+'_i', ob.data); o.location = loc; o.rotation_euler = (tilt[0], tilt[1], rz); o.scale = (s,)*3 if np.isscalar(s) else s; col.objects.link(o); o.color = (*color, 1) if color is not None else (1, 1, 1, 1); return o
def ph(name, pick):
    """Load chosen Poly Haven meshes with their materials."""
    f = mats.PH+name+'/'+name+'.blend'
    with bpy.data.libraries.load(f) as (a, b): b.objects = [o for o in a.objects if o in pick]
    for o in b.objects:
        for ms in o.modifiers[:]: o.modifiers.remove(ms)
        o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.parent = None
    for m in {m for o in b.objects for m in o.data.materials if m}:          # seen from far off: colour and leaf shape are kept, the heavy normal and roughness scans are not
        for n in m.node_tree.nodes[:]:
            if n.type in ('NORMAL_MAP', 'DISPLACEMENT') or (n.type == 'TEX_IMAGE' and n.image and any(k in n.image.name for k in ('_nor_', '_rough', '_disp'))): m.node_tree.nodes.remove(n)
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = .62
    return {o.name.split('.')[0]: o for o in b.objects if o}
CARS = dict(suv=.42, sedan=.24, sedan80=.04, sedan83=.08, crew=.13, pickup=.09)
def real_car(name, MT, col, D=[None]):
    """One of the unmarked cars of data/cars.npz. Slots: paint, glass, coloured parts, red lamps, white lamps, chrome. The nose points to +x."""
    if D[0] is None: D[0] = np.load(DATA+'cars.npz')
    V, F, C, K = (D[0][name+'_'+k] for k in 'vtck'); V = V.astype('f8')/8000; C = C/255.; out_ = (K == 1) & (np.abs(V[F].mean(1)[:, 1]) > .84); K = np.where(out_, 4, K); lampc = K == 3; red = lampc & (C[:, 0] > .35) & (C[:, 1] < .45*C[:, 0]); white = lampc & (C.min(1) > .45) & (V[F].mean(1)[:, 0] > 0); slot = np.select([K == 0, K == 1, red, white, K == 4], [0, 1, 3, 4, 5], 2); C = np.where(C <= .04045, C/12.92, ((C+.055)/1.055)**2.4); C = C/(1+.9*C)
    o = mesh(bpy, 'car_'+name, V, np.zeros((0, 4), int), None, True, F, loc=(0, 0, -500), col=col); me = o.data; assert len(me.polygons) == len(F), (name, len(me.polygons), len(F))
    a = me.attributes.new('fcol', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', np.concatenate([C, np.ones((len(C), 1))], 1).astype('f4').ravel())
    for k in ('s_paint', 's_cglass', 's_part', 's_tail', 's_lens', 's_chrome'): me.materials.append(MT[k])
    me.polygons.foreach_set('material_index', slot.astype(np.int32)); me.set_sharp_from_angle(angle=math.radians(34)); return o
# ---------------------------------------------------------------- the build
COLORS = [(.62, .62, .60)]*5+[(.035, .036, .040)]*4+[(.20, .21, .22)]*3+[(.38, .39, .40)]*3+[(.16, .012, .012), (.025, .05, .13), (.05, .07, .10), (.22, .16, .10), (.30, .30, .28)]
def cars_list():
    """x, y, heading in degrees (0 faces east), taken from what stands in the aerial photograph."""
    r = rs(12); L = [(14.6, -18.4, 90), (-4.6, -37.7, 90), (.6, -37.6, 90), (-3.4, -42.8, 0), (32, -43.4, 90), (32.2, -53, 90), (34, -58, 90), (18, -51.6, 0), (17.6, -55.2, 0), (23, -61.6, 90), (26, -62, 90), (24.4, -66.8, 90), (28, -67, 90), (31.4, -67.4, 90)]
    L += [(x, -66.6, 90) for x in (-17.9, -12.4, -9.8, -7.1, -4.4, -1.6, 3.2)]+[(x, -65.6, 90) for x in (-101.8, -97, -93.5, -81.6, -58.4)]+[(-67.4, y, 0) for y in (-24.2, -32, -35.2, -37.8, -43.2)]+[(-79.6, y, 0) for y in (-20.8, -26.4, -29.4, -34.8, -37.4, -40.2, -43, -45.4)]
    for y, h in ((21.9, 90), (16.6, 90), (4.1, 90), (-1, 90)): L += [(x+r.normal(0, .12), y+r.normal(0, .2), h+r.choice([0, 180])+r.normal(0, 1)) for x in np.arange(-106.6, -47.4, 2.72) if r.random() < .86 and not (y < 6 and -80 < x < -67)]
    L += [(x+r.normal(0, .1), -126.2+r.normal(0, .2), 90+r.choice([0, 180])) for x in np.arange(-138, 36, 2.72) if r.random() < .8]; L += [(x, 37.6, 90) for x in (-33, -21.4, -18.6, -16, 0, 22.8, 28.4)]+[(x, 54.4, 90) for x in (1.2, 3.8, 6.4, 17, 20)]+[(-35.4, 14, 90), (-35.4, 6, 90), (-61, -12, 90), (-51, -13.2, 0), (0, 29.4, 0), (52.4, -44.4, 100), (53, -50, 98)]
    L += [(-39.6, -83.4, 180), (-23, -83.4, 180), (27, -83.5, 180), (52, -83.4, 180), (-67.6, -90.2, 180), (-31.4, -90.2, 180), (-10.4, -90.2, 180), (-96, -87, 180), (-52, -105, 0), (8, -108.6, 0), (-84, -101.8, 0), (70, -105, 0), (40.6, -97.8, 180)]
    return L
def build(MT, PAR, trees=True, church_only=False):
    if not os.path.exists(CACHE+'site_kind.png'): site_maps()
    site_mats(MT, PAR); col = S.coll('site'); lib = S.coll('site_lib'); rng = rs(4); gz = S.gz
    # ground sheet at half a metre, beds and walks raised behind their curbs
    m = .5; X, Y = np.meshgrid(np.arange(-160, 112.1, m), np.arange(115, -145.1, -m)); up = np.zeros(X.shape); allp = unary_union([p.buffer(-.28) for p in GRAVEL+WALK]); 
    import shapely; up = shapely.contains_xy(allp, X, Y)*.13; Z = gz(X, Y)+up; lx, ld = X-EX, YWL-Y; hole = (np.abs(lx) < 23) & (ld > -40) & (ld < 2.6); fan = getattr(build, 'fan', False); sf = lambda q, a, b: np.clip((q-a)/(b-a), 0, 1); rim = np.where(ld < 25.285, S.fan_w(np.maximum(25.285-ld, 0))-np.abs(lx), 0); Z = Z-.09*sf(rim, .05, .5)*(ld > 2.)*fan; i = np.arange(X.size).reshape(X.shape); q = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1); ins = (X[:-1, :-1] > EX+XW+.6) & (X[:-1, :-1] < EX+XE-1) & (Y[:-1, :-1] > YWL+.6) & (Y[:-1, :-1] < YWL+DEP-1); mesh(bpy, 'ground', np.stack([X, Y, Z], -1).reshape(-1, 3), q[~ins], MT['ground'], True, loc=(0, 0, 0), col=col)
    P = {k: M(k, k, k in ('s_tyre', 's_rim', 's_pole')) for k in ('s_tan', 's_tan2', 's_grey', 's_white', 's_brown', 's_block', 's_roof', 's_rooft', 's_curb', 's_red', 's_rtile', 's_glass', 's_warm', 's_led', 's_redl', 's_green', 's_pole', 's_dark', 's_metal', 's_duct', 's_plastic')}
    # curbs round every bed and walk
    for p in GRAVEL+WALK:
        L = p.length; n = max(8, int(L/.7)); pts = np.array([p.exterior.interpolate(k*L/n).coords[0] for k in range(n+1)]); t = np.roll(pts[:-1], -1, 0)-np.roll(pts[:-1], 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.stack([t[:, 1], -t[:, 0]], 1); sg = 1 if p.exterior.is_ccw else -1; nn = np.vstack([nn, nn[:1]])*sg; g_ = gz(pts[:, 0], pts[:, 1]); G = [np.concatenate([pts+nn*o, (g_+z)[:, None]], 1) for o, z in ((.02, -.10), (.0, .11), (-.03, .145), (-.15, .148), (-.16, .05))]; P['s_curb'].grid(np.array(G), flip=sg < 0)
    # ---- plain buildings ----
    def poly_walls(m_, pts, z0, z1, inward=False):
        pts = np.array(pts, float); a = np.sum(pts[:, 0]*np.roll(pts[:, 1], -1)-np.roll(pts[:, 0], -1)*pts[:, 1]); pts = pts if a > 0 else pts[::-1]
        for a, b in zip(pts, np.roll(pts, -1, 0)): n = max(1, int(np.linalg.norm(b-a)/3)); s = np.linspace(0, 1, n+1)[:, None]; e = a+(b-a)*s; m_.grid(np.array([np.concatenate([e, np.full((n+1, 1), z)], 1) for z in ((z0, z1) if not inward else (z1, z0))]))
        return pts
    def flat_roof(m_, pts, z):
        import triangle as tr; n = len(pts); d = tr.triangulate(dict(vertices=np.array(pts, float), segments=[(k, (k+1) % n) for k in range(n)]), 'p'); T_ = d['triangles']; V = np.concatenate([d['vertices'], np.full((len(d['vertices']), 1), z)], 1); a = V[T_[:, 1]]-V[T_[:, 0]]; b = V[T_[:, 2]]-V[T_[:, 0]]; f = a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0] < 0; T_[f] = T_[f][:, ::-1]; m_.add(V, np.concatenate([T_, T_[:, 2:]], 1))
    def bldg(pts, h, wall, roof='s_roof', par=.55):
        g0 = min(gz(x, y) for x, y in pts)-.3; p = poly_walls(P[wall], pts, g0, g0+.3+h); inn = np.array(Polygon(p).buffer(-.25, join_style=2).exterior.coords)[:-1]; poly_walls(P[wall], inn, g0+.3+h-par, g0+.3+h, True); flat_roof(P[roof], inn, g0+.3+h-par)
        o = np.array(Polygon(p).buffer(.02, join_style=2).exterior.coords)[:-1]; o = o if Polygon(o).exterior.is_ccw else o[::-1]
        for a, b in zip(o, np.roll(o, -1, 0)): d = (b-a)/np.linalg.norm(b-a); n_ = np.array([-d[1], d[0]]); q = np.array([[*(a+n_*w_), z] for w_, z in ((0, 0), (0, .05), (.3, .05))])+[0, 0, g0+.3+h-.03]; q2 = np.array([[*(b+n_*w_), z] for w_, z in ((0, 0), (0, .05), (.3, .05))])+[0, 0, g0+.3+h-.03]; P['s_metal'].grid(np.stack([q, q2], 1))
        return g0+.3
    def front_(a, b, z0, z1, g0, off=.03, bay=1.5, lit=.5, fr=.05):
        """A run of glass with upright bars from point a to b, facing right of the direction."""
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b-a); d = (b-a)/L; n_ = np.array([d[1], -d[0]]); R = np.array([[d[0], -n_[0], 0], [d[1], -n_[1], 0], [0, 0, 1]]); T_ = np.array([*a, g0]); nb = max(1, int(round(L/bay)))
        for k in range(nb): lv = float(rng.random() < .75)*lit*rng.uniform(.35, 1.2); P['s_glass'].rbox(k*L/nb+.02, (k+1)*L/nb-.02, -off, .02, z0, z1, r=0, a=(lv, rng.random(), 0, 1), xf=(R, T_), skip='N')
        for k in range(nb+1): P['s_dark'].rbox(k*L/nb-fr/2, k*L/nb+fr/2, -off-.04, .02, z0, z1, r=0, xf=(R, T_))
        for z in (z0, z1): P['s_dark'].rbox(-fr/2, L+fr/2, -off-.04, .02, z-fr/2, z+fr/2, r=0, xf=(R, T_))
    def unit(x, y, z, sx=2.5, sy=1.5, h=1.15, rz=0., tail=True):
        """Packaged roof unit: curb, cabinet with panel seams, louvres, fan guard, hood, duct elbow, pipe."""
        c, s = math.cos(rz), math.sin(rz); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); xf = (R, np.array([x, y, z])); B = lambda k, *q, **kw: P[k].rbox(*q, xf=xf, **{'r': .012, **kw}); B('s_metal', -sx/2+.1, sx/2-.1, -sy/2+.1, sy/2-.1, -.1, .32); B('s_duct', -sx/2, sx/2, -sy/2, sy/2, .30, .30+h)
        for k in np.linspace(-sx/2+sx/4, sx/2-sx/4, 3): B('s_dark', k-.006, k+.006, -sy/2-.004, sy/2+.004, .34, .28+h, r=0)
        for k in range(12): B('s_dark', sx/2-.72, sx/2-.06, -sy/2-.012, -sy/2+.01, .42+k*.066, .45+k*.066, r=0); B('s_dark', sx/2-.01, sx/2+.012, -sy/2+.1, sy/2-.1, .42+k*.066, .45+k*.066, r=0)
        C = M('c', 'x'); C.lathe([(.44, 0), (.44, .06), (.40, .10), (.38, .10), (.38, .02), (0, .02)], (sx/2-.55, 0, .30+h), 2, 28); P['s_dark'].add(C.V[0]@R.T+xf[1], C.F[0])
        for r_ in (.12, .2, .28, .36): C = M('c', 'x'); th = np.linspace(0, 2*np.pi, 25); C.rod(np.stack([sx/2-.55+r_*np.cos(th), r_*np.sin(th), 0*th+.40+h], 1), .006, 5, False); P['s_metal'].add(C.V[0]@R.T+xf[1], C.F[0])
        B('s_duct', -sx/2-.34, -sx/2+.02, -sy/2+.15, sy/2-.15, .62, .62+h*.5)
        if tail: B('s_duct', -.42, .42, -sy/2-1.25, -sy/2+.02, .34, .96); B('s_duct', -.42, .42, -sy/2-1.9, -sy/2-1.22, -.08, .97); B('s_metal', -.45, .45, -sy/2-.64, -sy/2-.60, .31, .99, r=0)
        P['s_metal'].rod(np.array([(sx/2+.02, .3, .55), (sx/2+.3, .3, .55), (sx/2+.32, .3, .05), (sx/2+.32, 2.6, .05)])@R.T+xf[1], .022, 8); P['s_pole'].rod(np.array([(sx/2-.2, sy/2+.02, .5), (sx/2-.2, sy/2+.35, .5), (sx/2-.2, sy/2+.37, .02), (sx/2-1.5, sy/2+1.4, .02)])@R.T+xf[1], .016, 8)
    g0 = bldg(BLD['b6700'], 5.2, 's_tan2'); front_((5.2, -61.8), (5.2, -46), .3, 2.9, g0); front_((3.2, -44.4), (3.2, -38.6), .3, 2.8, g0, bay=1.4); front_((24.6, -45.92), (14.2, -45.92), .1, 2.7, g0, bay=2.6, lit=.25); front_((24.6, -38.38), (8, -38.38), 1.2, 2.6, g0, bay=3.3, lit=.3) if False else front_((23, -38.38), (8, -38.38), 1.3, 2.5, g0, bay=3., lit=.3)
    for x, y in ((9, -41.8), (17, -42.6), (21.8, -41.4), (9.6, -50), (9.4, -56.6)): unit(x, y, g0+4.65, 1.9, 1.2, .95, rng.choice([0, math.pi/2]), False)
    rng2 = rs(9); P['tl'] = M('tl', 'tile', True); P['mt'] = M('mt', 'mortar', True); tl, mt = P['tl'], P['mt']; roof_tiles(tl, mt, (2.0, -38.2, g0+3.2), (2.0, -44.8, g0+3.2), (4.2, -44.8, g0+4.5), (4.2, -38.2, g0+4.5), rng2); P['s_tan2'].rbox(2.1, 5., -44.8, -38.2, g0+2.9, g0+3.2, r=.02)
    g0 = bldg(BLD['b6750'], 7.0, 's_grey'); front_((-64, -47.22), (-42.4, -47.22), .2, 3.0, g0, bay=1.8, lit=.8); roof_tiles(tl, mt, (-64.2, -50.4, g0+3.4), (-42.2, -50.4, g0+3.4), (-42.2, -47.2, g0+5.0), (-64.2, -47.2, g0+5.0), rng2); P['s_grey'].rbox(-64.2, -42.2, -50.2, -47.2, g0+3.1, g0+3.4, r=.02)
    for x in np.arange(-63.6, -42, 4.2): P['s_grey'].rbox(x, x+.5, -50., -49.5, g0, g0+3.1, r=.02)
    for x, y in ((-58, -25), (-49, -24), (-58, -34), (-47.6, -36), (-54, -41), (-61, -30)): unit(x, y, g0+6.45, 2.2, 1.3, 1.0, rng.choice([0, math.pi/2]), False)
    def gable(x0, x1, y0, y1, h, rise, wall='s_tan', along='x', eave=.45):
        g0 = float(gz((x0+x1)/2, (y0+y1)/2))-.2; poly_walls(P[wall], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], g0, g0+h); e = eave; m_ = P['s_rtile']; n = 24
        def slope(a, b, c, d):
            a, b, c, d = [np.array(q, float) for q in (a, b, c, d)]; Lr = np.linalg.norm(b-a); nn = max(2, int(Lr/.10)); s = np.linspace(0, 1, nn+1); nr = max(2, int(np.linalg.norm(d-a)/.37)); N = np.cross(b-a, d-a); N /= np.linalg.norm(N); wv = .03*np.sin(s*Lr/.30*2*np.pi)
            for r_ in range(nr): f0, f1 = r_/nr, (r_+1)/nr; rows = []
            G = []
            for r_ in range(nr):
                for f, o in ((r_/nr, .035), ((r_+1)/nr, .0)): p = (a+(d-a)*f)[None]+(((b-a)+((c-d)-(b-a))*f)[None])*s[:, None]; G.append(p+N*(wv+o)[:, None])
            G = np.array(G); h_, w_ = G.shape[:2]; m_.grid(G); i_ = np.random.default_rng(int(abs(x0*7)+r_)).random((h_, w_)); m_.A[-1] = np.stack([i_, i_, i_, i_*0+1], -1).reshape(-1, 4)
        if along == 'x': ym = (y0+y1)/2; k = min(rise*2.2, (x1-x0)/3); slope((x0-e, y0-e, g0+h), (x1+e, y0-e, g0+h), (x1-k, ym, g0+h+rise), (x0+k, ym, g0+h+rise)); slope((x1+e, y1+e, g0+h), (x0-e, y1+e, g0+h), (x0+k, ym, g0+h+rise), (x1-k, ym, g0+h+rise)); slope((x0-e, y1+e, g0+h), (x0-e, y0-e, g0+h), (x0+k, ym, g0+h+rise), (x0+k, ym+.01, g0+h+rise)); slope((x1+e, y0-e, g0+h), (x1+e, y1+e, g0+h), (x1-k, ym+.01, g0+h+rise), (x1-k, ym, g0+h+rise))
        else: xm = (x0+x1)/2; k = min(rise*2.2, (y1-y0)/3); slope((x1+e, y0-e, g0+h), (x1+e, y1+e, g0+h), (xm, y1-k, g0+h+rise), (xm, y0+k, g0+h+rise)); slope((x0-e, y1+e, g0+h), (x0-e, y0-e, g0+h), (xm, y0+k, g0+h+rise), (xm, y1-k, g0+h+rise)); slope((x0-e, y0-e, g0+h), (x1+e, y0-e, g0+h), (xm+.01, y0+k, g0+h+rise), (xm, y0+k, g0+h+rise)); slope((x1+e, y1+e, g0+h), (x0-e, y1+e, g0+h), (xm, y1-k, g0+h+rise), (xm+.01, y1-k, g0+h+rise))
        P['s_white'].rbox(x0-e, x1+e, y0-e, y1+e, g0+h-.16, g0+h, r=.01); return g0
    for x0, x1 in ((-74, -61.4), (-53.4, -40), (-14.8, -2), (6, 19)):                                     # carports
        g0 = gable(x0, x1, 34.8, 41.4, 2.7, 1.0) if False else float(gz((x0+x1)/2, 38)); g_ = gable(x0, x1, 34.8, 41.4, 3.9, 1.0, 's_tan')
    for x0, x1 in ((-74.6, -59.4), (-52.4, -32.4), (-25.4, -5.6)):
        g0 = gable(x0, x1, 52, 104, 6.0, 2.6, 's_tan', 'y')
        for y in np.arange(52, 54, 4):
            for x in np.arange(x0+1.2, x1-1.6, 3.4):
                for z in (.9, 3.8): front_((x, 51.97), (x+1.5, 51.97), z, z+1.25, g0+.2, bay=.75, lit=.6)
    gable(-126, -92, 42, 60, 7.6, 2.6, 's_tan', 'x'); gable(58, 84, 40, 49.6, 4.2, 1.6, 's_tan2'); gable(61, 68, 51, 58, 5.6, 1.4, 's_tan2'); gable(73, 80, 51, 58, 5.6, 1.4, 's_tan2'); gable(4, 20, 60, 74, 3.6, 2.2, 's_tan', 'x')
    g0 = bldg([(74, -24), (112, -24), (112, 17), (81, 17), (81, -4), (74, -4)], 5.6, 's_grey'); bldg([(-126, -47), (-84, -47), (-84, -20), (-126, -20)], 6.0, 's_tan2'); g0 = bldg([(-100, -46), (-88.6, -46), (-88.6, -20), (-100, -20)], 7.4, 's_brown', 's_rooft'); front_((-126, -47.02), (-84, -47.02), .3, 2.9, float(gz(-100, -48)), bay=2., lit=.8)
    for x0, x1, y0, y1, h in ((60, 73.4, -21, 14, 2.9),): 
        for y in np.arange(y0, y1, 5.8): gable(x0, x1, y, y+5.4, h, 1., 's_tan2')
    # block wall behind the lots, low wall and chain link at the west corner
    for a, b, h in (((-110, 34.6), (35, 34.0), 1.9), ((-32.2, -11.5), (-32.2, -16.2), .75), ((55, 33), (110, 33), 1.9)):
        a, b = np.array(a), np.array(b); L = np.linalg.norm(b-a); d = (b-a)/L; R = np.array([[d[0], -d[1], 0], [d[1], d[0], 0], [0, 0, 1]])
        for k in np.arange(0, L, 4.): e = min(k+4, L); p = a+d*k; z = float(gz(*p)); P['s_block'].rbox(0, e-k-.01, -.1, .1, -.3, h, r=.006, xf=(R, np.array([*p, z]))); P['s_block'].rbox(0, e-k-.01, -.13, .13, h, h+.06, r=.01, xf=(R, np.array([*p, z])))
    # ---- the church roof: deck with ridge, seams, drains, patches, units, pipes ----
    x0, x1, y0, y1 = EX+XW+.28, EX+XE-.28, YWL+.28, YWL+DEP-.28; U, V = np.meshgrid(np.linspace(x0, x1, 150), np.linspace(y0, y1, 110)); Zr = 5.58+.52*(1-np.abs((V-(y0+y1)/2)/((y1-y0)/2)))**1.0; Zr = Zr+.012*fbm(110, 150, 26, 60, 3)
    mesh(bpy, 'church_roof', np.stack([U, V, Zr], -1).reshape(-1, 3), (lambda i: np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1))(np.arange(U.size).reshape(U.shape)), roofmat(MT), True, loc=(0, 0, 0), col=col); zr = lambda y: 5.58+.52*(1-abs((y-(y0+y1)/2)/((y1-y0)/2)))
    px = [(292, 318), (735, 323), (1148, 330), (478, 402), (764, 478), (1110, 480), (255, 550), (284, 750), (544, 797), (727, 757), (1077, 762)]; xf_ = np.load(DATA+'map_to_plan.npz')
    for k, (u, v) in enumerate(px):
        p = xf_['R']@np.array([u/26-34, 24-v/26])+xf_['t']; big = k not in (3, 8); unit(p[0], p[1], zr(p[1]), 2.6 if big else 1.4, 1.75 if big else 1., 1.25 if big else .8, rng.normal(0, .01)+(0 if k % 3 else math.pi), big)
    for _ in range(16): x, y = rng.uniform(x0+2, x1-2), rng.uniform(y0+2, y1-2); z = zr(y); r_ = rng.choice([.04, .055, .08]); P['s_metal'].rod([(x, y, z-.02), (x, y, z+rng.uniform(.3, .7))], r_, 14); P['s_dark'].lathe([(r_*2.6, 0), (r_*1.3, .10), (r_, .11)], (x, y, z), 2, 16)
    for y in (y0+4.6, y0+13.4, y0+24.): 
        pts = [(x, y+.05*math.sin(x*1.7), zr(y)+.10) for x in np.arange(x0+3, x1-3, 1.)]; P['s_metal'].rod(pts, .021, 8)
        for x in np.arange(x0+3, x1-3, 2.4): P['s_block'].rbox(x-.10, x+.10, y-.12, y+.12, zr(y), zr(y)+.075, r=.006)
    for x, y in ((x0+9, y0+18), (x0+30, y0+9.6), (x0+21.6, y0+26.5)): P['s_metal'].rbox(x-.55, x+.55, y-.5, y+.5, zr(y), zr(y)+.34, r=.02); P['s_metal'].rbox(x-.6, x+.6, y-.55, y+.55, zr(y)+.33, zr(y)+.40, r=.02)      # hatches and curbs
    # east wing: porch with tile roof
    ex = EX+XE; g0 = float(gz(ex+2.4, -7)); P['s_grey'].rbox(ex, ex+4.6, -11.6, -1.0, g0-.2, g0+3.0, r=.02, res=.6); front_((ex+4.62, -10.8), (ex+4.62, -1.6), .15, 2.4, g0, bay=1.5, lit=.4); roof_tiles(tl, mt, (ex+5.2, -12.4, g0+3.1), (ex+5.2, -.2, g0+3.1), (ex, -.2, g0+4.9), (ex, -12.4, g0+4.9), rng2)
    # ---- poles, signals ----
    def pole(x, y, h, arm, az, led=True, k=1.):
        z = float(gz(x, y)); P['s_block'].lathe([(0, .5), (.24, .5), (.27, .45), (.27, -.3)], (x, y, z), 2, 20); P['s_pole'].rod([(x, y, z+.4), (x, y, z+h*.5), (x, y, z+h-.6)], .095, 14, taper=[1, .8, .6]); d = np.array([math.cos(az), math.sin(az)]); s = np.linspace(0, 1, 9); pt_ = [(x+d[0]*arm*q, y+d[1]*arm*q, z+h-.6+1.0*math.sin(q*math.pi/2)) for q in s]; P['s_pole'].rod(pt_, .045, 10); e = np.array(pt_[-1]); R = np.array([[d[0], -d[1], 0], [d[1], d[0], 0], [0, 0, 1]]); P['s_metal'].rbox(-.05, .72, -.16, .16, -.07, .06, r=.03, seg=2, xf=(R, e)); P['s_led'].rbox(.12, .66, -.12, .12, -.078, -.066, r=0, xf=(R, e)); l = e+np.array([*(d*.4), -.12]); S.lamp(col, 'SPOT', l-np.array(ORG), 260.*k, .16, (1., .80, .58), 150, .5, tag='s')
    for x in (-118, -73, -33.5, 12, ): pole(x, -77.6, 10.4, 2.6, -math.pi/2)
    for x in (-96, -52, -10.2, 30.): pole(x, -115.2, 10.4, 2.6, math.pi/2)
    for y in (22, -26.): pole(40.4, y, 8.8, 2., 0.)
    for x, y in ((-26.8, -33.6), (-26.8, -49), (-8.2, -51.2), (33.8, -38), (34.4, 2), (-44.8, 20), (-68.8, 1.6)): pole(x, y, 7.2, .8, rng.uniform(0, 6.28), k=.6)
    def signal(x, y, az, L):
        z = float(gz(x, y)); d = np.array([math.cos(az), math.sin(az)]); P['s_pole'].rod([(x, y, z), (x, y, z+6.2)], .15, 16, taper=[1, .8]); pt_ = [(x+d[0]*L*q, y+d[1]*L*q, z+5.9+.45*math.sin(q*math.pi/2)) for q in np.linspace(0, 1, 8)]; P['s_pole'].rod(pt_, .075, 12, taper=np.linspace(1, .55, 8)); n_ = np.array([-d[1], d[0]])
        for q in (.45, .7, .97):
            c = np.array([x+d[0]*L*q, y+d[1]*L*q, z+6.25]); R = np.array([[d[0], n_[0], 0], [d[1], n_[1], 0], [0, 0, 1]]); P['s_dark'].rbox(-.17, .17, -.11, .11, -.58, .52, r=.02, xf=(R, c))
            for k in range(3): P['s_redl' if k == 0 else 's_dark'].rbox(-.10, .10, .108, .114, .25-k*.34, .45-k*.34, r=0, xf=(R, c))
    signal(41.2, -80.2, -math.pi/2, 7.5); signal(61.6, -112.4, math.pi/2, 7.5)
    # utility boxes, hydrant, sign posts, bins, bollards
    for x, y, w_, h in ((-23, -74.4, .9, 1.2), (-21.6, -74.4, .6, .9), (36.8, -28.6, 1.1, 1.3), (30, 25.4, 1.8, 1.5), (-40, 21.6, 1.6, 1.5)): z = float(gz(x, y)); P['s_pole'].rbox(x-w_/2, x+w_/2, y-.35, y+.35, z, z+h, r=.02)
    for x, y in ((9.6, -13.2), (11.2, -13.2), (12.8, -13.2)): pass
    for k, m_ in P.items():
        if m_.V: V, F, bad, C = m_.arrays(); mesh(bpy, 'site_'+k, V, F, MT[m_.mat], m_.smooth, tri_of(bad), C if m_.mat in ('s_glass', 's_rtile', 'tile') else None, loc=(0, 0, 0), col=col)
    # ---- cars ----
    movers = []; lib_ = {k: real_car(k, MT, lib) for k in CARS}; kinds, share = list(CARS), np.array(list(CARS.values()))
    for x, y, h in cars_list():
        k = rng.choice(kinds, p=share/share.sum()); z = float(gz(x, y)); o = inst(lib_[k], (x, y, z), math.radians(h)+rng.normal(0, .012), 1., col, COLORS[rng.integers(len(COLORS))])
        if -112 < y < -80 and h in (0, 180):                     # on the avenue: lamps lit, rolling with the traffic
            for i, m_ in ((3, 's_redl'), (4, 's_head')): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = MT[m_]
            movers.append((o, x, y, z, (1 if h == 0 else -1)*float(rng.uniform(12, 16))))
    if trees: plants(MT, col, lib, rng)
    return movers
def roofmat(MT):
    t = mats.T(bpy, 'croof'); P = t.P; x, y, z = t.sep(P); b = t.tex(mats.PH+'bitumen/Diffuse.jpg', t.mapv(P, 1/9.), True); l = t.n('RGBToBW', i0=b).outputs[0]; c = t.scale((.62, .615, .59), t.mr(l, .02, .30, .82, 1.06, False)); n = t.noise(P, .22, 7, .62); pond = t.mr(n, .50, .60, 0., .55); ring = t.mul(t.mr(n, .49, .505), t.mr(n, .515, .53, 1., 0.)); c = t.mix(pond, c, (.36, .325, .27)); c = t.mix(t.mul(ring, .5), c, (.22, .19, .15)); s = t.m('PINGPONG', t.add(y, t.mul(t.noise(P, .8, 3), .05)), .915); c = t.mix(t.m('LESS_THAN', s, .035), c, (.70, .69, .66)); c = t.mix(t.m('LESS_THAN', s, .009), c, (.20, .18, .15)); pt = t.mr(t.noise(P, .55, 2, .4), .66, .67); c = t.mix(t.mul(pt, .38), c, (.74, .735, .71)); c = t.mix(t.mr(t.noise(P, 5., 7, .7), .52, .8, 0., .5), c, (.25, .21, .16)); return t.out(t.bsdf(c, .7, t.bump(t.noise(P, 30., 5), .004), spec=.35), (.52, .50, .46))
def plants(MT, col, lib, rng):
    gz = S.gz; T_ = np.load(DATA+'trees.npy'); tr = ph('tree_small_02', ['tree_small_02_LOD1'])['tree_small_02_LOD1']; sh = ph('searsia_lucida', ['searsia_lucida_%s_LOD2' % k for k in 'abc']); sb = ph('searsia_burchellii', ['searsia_burchellii_small_LOD2', 'searsia_burchellii_medium_LOD2']); ot = ph('othonna_cerarioides', ['othonna_cerarioides_%s_LOD2' % k for k in 'bcd']); crowns = []
    for k in range(3): g, d = palm_crown(rs(40+k)); a, b = flat(g); c, e = flat(d); V = np.concatenate([a, c]); F = np.concatenate([b, e+len(a)]); o = mesh(bpy, 'palm%d' % k, V, F, None, True, loc=(0, 0, -500), col=lib); o.data.materials.append(MT['p_green']); o.data.materials.append(MT['p_dead']); o.data.polygons.foreach_set('material_index', np.concatenate([np.zeros(len(b)), np.ones(len(e))]).astype(np.int32)); crowns.append(o)
    trunk = M('trunk', 'p_bark', True); palms = []
    def palm(x, y, h):
        z = float(gz(x, y)); r = rng.uniform(.17, .23); a = rng.uniform(0, 6.28); b = rng.normal(0, .035)*h; s = np.linspace(0, 1, 16); p = np.stack([x+math.cos(a)*b*s**2, y+math.sin(a)*b*s**2, z-.1+(h+.1)*s], 1); trunk.rod(p, r, 14, taper=1.45-.62*s**.35+.12*np.exp(-s*18)); k = rng.integers(3); inst(crowns[k], tuple(p[-1]), rng.uniform(0, 6.28), rng.uniform(.95, 1.25), col); palms.append((x, y))
    fixed = [(46.4, 11.8, 10.8), (44.6, 5.2, 12.4), (45, 9, 11.4), (42.6, -4.6, 12), (47.2, -7.8, 13), (43.2, -14.4, 11.6), (47.2, -18.2, 12.5), (45.4, -48.6, 11.2), (44.8, -53.4, 11.6), (47.8, -59.2, 10.9), (51.2, -60.2, 11), (49.8, -56.2, 11.2), (50.8, -71.2, 14.1), (45.6, -68, 11.4), (44.4, -74.8, 12), (53.4, 13.4, 10.2), (55, 5, 10.4), (65.8, -23.8, 11.1), (68.8, -23.8, 10.7), (60.2, -23.8, 10.6), (56.8, 9.2, 10.7)]
    for q in fixed: palm(*q)
    foot = [Polygon(p) for p in BLD.values()]
    def big(x, y, h, r): s = h/4.56; w = np.clip(r/(2.*s), .7, 1.5); inst(tr, (x, y, float(gz(x, y))-.05), rng.uniform(0, 6.28), (s*w, s*w*rng.uniform(.9, 1.1), s), col)
    for x, y, h, r, nd in T_:
        if any(math.hypot(x-a, y-b) < 2.6 for a, b in palms) or any(p.buffer(1.5).contains(Point(x, y)) for p in foot) or (EX+XW-2 < x < EX+XE+6 and YWL-3.5 < y < YWL+DEP+1): continue
        if not (-140 < x < 112 and -144 < y < 114) and h < 5: continue
        if y < -112 and h > 7.5 and r <= 2.1: palm(x, y, h); continue
        if h > 9.2 and r <= 2.6: palm(x, y, h); continue
        if h > 3.2: big(x, y, min(h, 11), max(r, 1.5))
    for q in ((14, -70.6, 7.2, 5.4), (18.6, -71.6, 6.2, 4.6), (10.4, -69.4, 5.8, 4.2), (18, 22.6, 5.6, 3.4), (33.6, 16.6, 6.8, 4.2), (-35.4, -16, 3.8, 2.3), (-36.6, -23, 4.2, 2.4), (-37.6, -54.6, 4.4, 2.4), (-27.6, -34, 3.2, 1.5), (-26.2, -49.4, 3.4, 1.8), (-25.8, -66, 3.6, 1.8), (-41, -71.4, 4.0, 1.9), (-45, -73, 4.2, 2.4)): big(*q)
    ks, ko, kb = list(sh.values()), list(ot.values()), list(sb.values())
    for g in GRAVEL:
        a = g.buffer(-.7)
        if a.is_empty: continue
        x0, y0, x1, y1 = a.bounds
        for _ in range(int(a.area/7.5)):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if not a.contains(Point(x, y)): continue
            k = rng.random(); o = kb[rng.integers(len(kb))] if k < .12 else (ks[rng.integers(len(ks))] if k < .45 else ko[rng.integers(len(ko))]); s = rng.uniform(.5, .85) if k < .45 else rng.uniform(1.1, 2.0); inst(o, (x, y, float(gz(x, y))+.11), rng.uniform(0, 6.28), s, col)
    V, F = flat(trunk); mesh(bpy, 'palm_trunks', V, F, MT['p_bark'], True, loc=(0, 0, 0), col=col)
if __name__ == '__main__': site_maps()
