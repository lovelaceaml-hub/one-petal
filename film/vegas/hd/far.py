"""The valley beyond the lots: lidar surface with aerial photo colour to 640 m, mapped blocks and streets past that, real mountains.
Sources: USGS lidar and USDA NAIP 2024 (public domain), Copernicus GLO-30 heights, OpenStreetMap and Overture (ODbL)."""
import math, os
import numpy as np, numba as nb, cv2, bpy
from geo import *
import mats, maps
import scene as S
from scipy.ndimage import median_filter, gaussian_filter, map_coordinates, distance_transform_edt
XF = np.load(DATA+'map_to_plan.npz'); R_, t_ = XF['R'], XF['t']
to_plan = lambda p: np.asarray(p, float)@R_.T+t_          # map metres to the squared-up plan of the church
to_map = lambda p: (np.asarray(p, float)-t_)@R_
BOX = (-158., 110., -143., 113.)                          # the part modelled by hand in site_.py
FOG = 42000.; HAZE = (.30, .25, .27)
_dem = None
def dem(x, y):
    """Height above the church lot, metres, from the 30 m survey, with the curve of the Earth."""
    global _dem
    if _dem is None: d = np.load(DATA+'dem_150m.npz'); z = d['z'].astype('f4'); z = np.where(z < -9000, 600., z); _dem = z-float(d['base']), float(d['half']), float(d['step'])
    z, h, m = _dem; p = to_map(np.stack([np.ravel(x), np.ravel(y)], 1)); r2 = (p**2).sum(1); o = map_coordinates(z, [(h-p[:, 1])/m-.5, (p[:, 0]+h)/m-.5], order=1, mode='nearest'); k = np.clip((np.sqrt(r2)-150)/400, 0, 1); return (o*k-r2/(2*7.3e6)).reshape(np.shape(x))
class Tf(mats.T):
    def finish(s, sh, fog=True):
        """Air between the lens and the thing, seen by camera rays only."""
        if fog: d = s.n('CameraData').outputs['View Distance']; k = s.sub(1., s.m('EXPONENT', s.m('DIVIDE', s.m('MINIMUM', s.sub(250., d), 0.), FOG))); k = s.mul(k, s.n('LightPath').outputs['Is Camera Ray']); e = s.n('Emission', None, Color=HAZE, Strength=s.par['air'](s)).outputs[0]; sh = s.n('MixShader', None, i0=k, i1=sh, i2=e).outputs[0]
        m = s.out(sh, getattr(s, 'avg', (.24, .20, .16))); m.cycles.emission_sampling = 'NONE'; return m
def windows(t, PAR, lit, w=3.4, h=2.9, seed=0.):
    """Warm lit window cells on steep faces from position alone. Returns emission strength and colour."""
    x, y, z = t.sep(t.n('NewGeometry').outputs['Position']); N = t.n('NewGeometry').outputs['True Normal']; nx, ny, nz = t.sep(N); al = t.sub(t.mul(x, t.m('ABSOLUTE', ny)), t.mul(y, t.m('ABSOLUTE', nx))); a = t.m('DIVIDE', al, w); b = t.m('DIVIDE', z, h); fa, fb = t.m('FRACT', a), t.m('FRACT', b); cell = t.vec(t.m('FLOOR', a), t.m('FLOOR', b), t.m('FLOOR', t.mul(nx, 3.))); wn = t.n('TexWhiteNoise', dict(noise_dimensions='3D'), Vector=cell); on = t.m('LESS_THAN', wn.outputs[0], lit); r, g, b_ = t.rgb(wn.outputs[1]); win = t.mul(t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fa, .5)), .17), t.m('LESS_THAN', t.m('ABSOLUTE', t.sub(fb, .55)), .19)); return t.mul(t.mul(on, win), t.add(.4, t.mul(g, 1.2))), t.mix(r, (1., .58, .28), (1., .80, .58)), win
def ground():
    """The measured surface with its trees taken off, the smooth ground below it, and the raw ground. Half a metre a cell, 640 m each way."""
    d = np.load(DATA+'lidar_half_metre.npz'); top = d['top'].astype('f4')/100; g = d['g'].astype('f4')/100; bad = top < -300; i = distance_transform_edt(bad, return_distances=False, return_indices=True); top = top[tuple(i)]; bg = g < -300; w = (~bg).astype('f4'); G0 = gaussian_filter(np.where(bg, 0, g), 10)/np.maximum(gaussian_filter(w, 10), 1e-4); far = gaussian_filter(w, 10) < 1e-3; G1 = gaussian_filter(np.where(bg, 0, g), 60)/np.maximum(gaussian_filter(w, 60), 1e-6); G = np.where(far, G1, G0); g = np.where(bg, G, g)
    m3 = median_filter(top, 3); top = np.where(np.abs(top-m3) > 1.2, m3, top); top = np.where(top-g < .35, .3*top+.7*np.minimum(g, G+.3), top); top = np.maximum(top, G-.4); lone = (top-G > 9) & (median_filter(top, 7)-G < 2.5); top = np.where(lone, G, top); tz = np.load(DATA+'trees_640m.npz'); veg = np.unpackbits(tz['mask'])[:top.size].reshape(top.shape).astype(bool); top = np.where(veg, np.minimum(top, G+.05), top)      # trees stand there as trees
    return top, G, g
def surface(MT, PAR, col, lite=False):
    """Roofs, walls and ground from 240 to 640 m, with the colours the next part of the film uses: no cars, no sun shadows. Cars and trees stand on it as things of their own."""
    G = ground()[1]; hf, m = 640., .5; b = np.load(DATA+'block_wide.npz'); h = b['h'].astype('f4')/100; kd = b['kind']; top = G+np.where(kd == 1, median_filter(h, 3), np.where(kd == 3, np.minimum(h, .5)*.4, 0.)); tz = np.load(DATA+'trees_640m.npz')
    t = Tf(bpy, 'mid'); t.par = PAR; P = t.n('NewGeometry').outputs['Position']; x, y, _ = t.sep(P); u = t.vec(t.add(t.m('DIVIDE', x, 2*hf), .5), t.add(t.m('DIVIDE', y, 2*hf), .5)); q = t.tex(CACHE+'blk_wide.png', u, ext='EXTEND', cubic=True); c = t.mix(1., q, q, 'MULTIPLY'); nx, ny, nz = t.sep(t.n('NewGeometry').outputs['True Normal']); steep = t.mr(nz, .30, .55, 1., 0.); wall = t.mix(t.noise(P, .035, 2), (.46, .36, .27), (.40, .35, .29)); wall = t.scale(wall, t.mr(t.noise(P, .9, 4), .3, .7, .85, 1.08)); e, ec, win = windows(t, PAR, .10); c = t.mix(steep, c, t.mix(t.mul(win, .8), wall, (.05, .055, .06))); c = t.scale(c, t.mr(t.noise(P, 1.6, 6, .6), .3, .7, .88, 1.12)); bs = t.bsdf(c, .9, spec=.1); em = t.n('Emission', None, Color=ec, Strength=t.mul(t.mul(t.mul(e, steep), PAR['city'](t)), 1.6)).outputs[0]; mt = t.finish(t.n('AddShader', None, i0=bs, i1=em).outputs[0])
    def sheet(name, x0, x1, y0, y1, s, holes):
        j0, j1, i0, i1 = int((x0+hf)/m), int((x1+hf)/m), int((hf-y1)/m), int((hf-y0)/m); Z = top[i0:i1+1:s, j0:j1+1:s]; X, Y = np.meshgrid(-hf+(np.arange(j0, j0+Z.shape[1]*s, s)+.5)*m, hf-(np.arange(i0, i0+Z.shape[0]*s, s)+.5)*m); keep = np.ones((X.shape[0]-1, X.shape[1]-1), bool); cx, cy_ = X[:-1, :-1]+.5*m*s, Y[:-1, :-1]-.5*m*s
        for h in holes: keep &= ~((cx > h[0]) & (cx < h[1]) & (cy_ > h[2]) & (cy_ < h[3]))
        i = np.arange(X.size).reshape(X.shape); f = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1)[keep]; used = np.unique(f); re = np.zeros(X.size, np.int64); re[used] = np.arange(len(used)); mesh(bpy, name, np.stack([X, Y, Z], -1).reshape(-1, 3)[used], re[f], mt, False, loc=(0, 0, 0), col=col)
    near = (-420., 380., -380., 420.); hole = (-239.6, 239.6, -239.6, 239.6)
    woods(MT, PAR, col, tz['trees'], G, lite)
    if lite: sheet('mid', -639., 330., -160., 639., 2, [hole])
    else: sheet('mid_near', *near, 1, [hole]); sheet('mid', -639., 638., -638., 639., 2, [(near[0]+1.6, near[1]-1.6, near[2]+1.6, near[3]-1.6)])      # a little overlap, so no gap opens between the two
def woods(MT, PAR, col, T, G, lite):
    """Every tree the survey found between the hand-built part and 640 m, at its own height and width."""
    import site_; rng = np.random.default_rng(77); lib = S.coll('site_lib'); A = [o for o in bpy.data.objects if o.name.startswith('tree_small_02_LOD')]; tr = A[0] if A else site_.ph('tree_small_02', ['tree_small_02_LOD1'])['tree_small_02_LOD1']; P_ = [o for o in bpy.data.objects if o.name.startswith('palm') and len(o.name) == 5]
    P_ = P_ or [None]; n = 0; kd = np.load(DATA+'block_wide.npz')['kind']; pole = bpy.data.objects.get('far_trunk')
    if pole is None: q = M('ft', 'p_bark', True); q.rod(np.array([(0, 0, -.5), (0, 0, .5), (0, 0, 1.)]), .5, 9, taper=np.array([1.25, 1., .85])); V, F, bad, C = q.arrays(); pole = mesh(bpy, 'far_trunk', V, F, MT['p_bark'], True, tri_of(bad), None, loc=(0, 0, -900), col=lib)
    for x, y, h, r, nd in T:
        if BOX[0] < x < BOX[1] and BOX[2] < y < BOX[3]: continue
        if lite and not (x < 330 and y > -160): continue
        i, j = int((640-y)*2), int((x+640)*2); z = float(G[min(max(i, 0), 2559), min(max(j, 0), 2559)])
        if kd[min(max(i, 0), 2559), min(max(j, 0), 2559)] == 1: continue
        if h > 22: continue      # a mast, not a tree
        if h > 8.5 and r < 2.5 and P_[0] is not None:
            k = P_[rng.integers(len(P_))]; q = rng.normal(0, .06, 2); site_.inst(k, (x+q[1]*h, y-q[0]*h, z+h-1.0), rng.uniform(0, 6.28), rng.uniform(.8, 1.3), col, tilt=(q[0], q[1])); site_.inst(pole, (x, y, z), 0., (.40, .40, h-1.0), col, tilt=(q[0], q[1]))
        elif h > 2.: s = min(h, 17.)/4.56; w = np.clip(r*1.12/(2.*s), .55, 1.6); site_.inst(tr, (x, y, z-.05), rng.uniform(0, 6.28), (s*w, s*w*rng.uniform(.88, 1.12), s), col)
        n += 1
    print('trees', n, flush=True)
def low(t, c):
    """Seen from a low flight the valley shows the shaded sides of its trees, walls and roofs, not the bright flat ground between them, so level ground darkens towards a grazing view."""
    return t.mix(t.mr(t.m('ABSOLUTE', t.sep(t.n('NewGeometry').outputs['Incoming'])[2]), .015, .30), t.mix(1., c, (.36, .33, .30), 'MULTIPLY'), c)
def valley(MT, PAR, col):
    """Ground sheet to 75 km from the survey heights: aerial photo colour inside 9 km, dry range colours beyond."""
    A = np.concatenate([-np.geomspace(74000, 640, 330), np.linspace(-632, 632, 80), np.geomspace(640, 74000, 330)]); X, Y = np.meshgrid(A, A[::-1]); Z = dem(X, Y); r = np.maximum(np.abs(X), np.abs(Y)); Z = Z-np.where(r < 700, .7, 0); i = np.arange(X.size).reshape(X.shape); f = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1); keep = r[:-1, :-1] > 630; keep |= r[1:, 1:] > 630; keep |= r[:-1, 1:] > 630; p = to_map(np.stack([X.ravel(), Y.ravel()], 1)); uv = p/18000+.5
    t = Tf(bpy, 'valley'); t.par = PAR; t.pool = 'far'; u = t.n('UVMap', dict(uv_map='UVMap')).outputs[0]; im = bpy.data.images.load(DATA+'naip_wide_4m.jpg', check_existing=True); n = t.n('TexImage', dict(extension='EXTEND', interpolation='Cubic'), Vector=u); n.image = im; im2 = bpy.data.images.load(CACHE+'naip_1m.jpg', check_existing=True); n2 = t.n('TexImage', dict(extension='EXTEND', interpolation='Cubic'), Vector=t.mapv(u, 6., (0, 0, 0), (-2.5, -2.5, 0))); n2.image = im2; a, b, _ = t.sep(u); d = t.m('MAXIMUM', t.m('ABSOLUTE', t.sub(a, .5)), t.m('ABSOLUTE', t.sub(b, .5))); c = t.mix(t.mr(d, .0800, .0825, 1., 0.), n.outputs[0], n2.outputs[0]); c = t.scale(t.hsv(c, .5, .8, 1.), .8); P = t.n('NewGeometry').outputs['Position']; x, y, z = t.sep(P); ny = t.sep(t.n('NewGeometry').outputs['True Normal'])[2]; rk = t.mix(t.mr(t.noise(P, .0011, 6, .62), .35, .65), (.235, .165, .125), (.17, .135, .12)); rk = t.mix(t.mr(t.noise(t.mapv(P, (1, 1, 5.)), .0016, 5, .6), .5, .62), rk, (.30, .215, .165)); c = t.mix(t.mr(d, .46, .499), c, rk); MT['valley'] = t.finish(t.bsdf(low(t, c), .95, spec=0.)); mesh(bpy, 'valley', np.stack([X, Y, Z], -1).reshape(-1, 3), f[keep], MT['valley'], True, uv=uv, loc=(0, 0, 0), col=col)
def blocks(MT, PAR, col, D):
    """Mapped buildings past the measured surface, and the taller planting."""
    V = D['bV'].copy(); L, T_ = D['bL'], D['bT']; st = np.concatenate([[0], np.cumsum(T_)[:-1]]); xy = to_plan(V[:, :2]); V[:, :2] = xy; c0 = xy[L[st]]; k = (np.maximum(np.abs(c0[:, 0]), np.abs(c0[:, 1])) > 645) & (np.hypot(c0[:, 0], c0[:, 1]) < 9000)
    def pick(V, L, T_, st, k): ids = np.repeat(np.arange(len(T_)), T_); kl = k[ids]; L2 = L[kl]; T2 = T_[k]; u, inv = np.unique(L2, return_inverse=True); return u, inv, T2, kl
    u, inv, T2, kl = pick(V, L, T_, st, k); W_ = V[u]; W_[:, 2] += dem(W_[:, 0], W_[:, 1])
    def poly(name, V, L, T_, mat): me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype('i4')); me.polygons.add(len(T_)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(T_)[:-1]]).astype('i4')); me.polygons.foreach_set('loop_total', T_.astype('i4')); me.update(calc_edges=True); me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o); return me
    t = Tf(bpy, 'blocks'); t.par = PAR; t.pool = 'far'; t.up = -.35; at = t.n('Attribute', dict(attribute_name='col')).outputs['Color']; li = t.n('Attribute', dict(attribute_name='lit')).outputs['Fac']; P = t.n('NewGeometry').outputs['Position']; e, ec, win = windows(t, PAR, t.mul(li, 1.)); nz = t.sep(t.n('NewGeometry').outputs['True Normal'])[2]; st_ = t.mr(nz, .4, .6, 1., 0.); x, y, z = t.sep(P); uvw = t.vec(t.add(t.m('DIVIDE', x, 18000.), .5), t.add(t.m('DIVIDE', y, 18000.), .5)); im = bpy.data.images.load(DATA+'naip_wide_4m.jpg', check_existing=True); n = t.n('TexImage', dict(extension='EXTEND'), Vector=uvw); n.image = im; roof = t.scale(t.hsv(n.outputs[0], .5, .8, 1.), .8); c = t.mix(st_, low(t, roof), t.scale(at, 1.4)); em = t.n('Emission', None, Color=ec, Strength=t.mul(t.mul(t.mul(e, st_), PAR['city'](t)), 2.6)).outputs[0]
    me = poly('blocks', W_, inv, T2, t.finish(t.n('AddShader', None, i0=t.bsdf(c, .85, spec=.2), i1=em).outputs[0])); a = me.attributes.new('col', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', D['bC'][k].astype('f4').ravel()); a = me.attributes.new('lit', 'FLOAT', 'FACE'); a.data.foreach_set('value', D['bLit'][k].astype('f4'))
    V = D['pV'].copy(); L, T_ = D['pL'], D['pT']; st = np.concatenate([[0], np.cumsum(T_)[:-1]]); V[:, :2] = to_plan(V[:, :2]); c0 = V[L[st]][:, :2]; k = np.maximum(np.abs(c0[:, 0]), np.abs(c0[:, 1])) > 645; u, inv, T2, kl = pick(V, L, T_, st, k); W_ = V[u]; W_[:, 2] += dem(W_[:, 0], W_[:, 1]); t = Tf(bpy, 'far_plants'); t.par = PAR; poly('far_plants', W_, inv, T2, t.finish(t.bsdf(t.scale(t.n('Attribute', dict(attribute_name='col')).outputs['Color'], 1.), .8, spec=.2))); me = bpy.data.meshes['far_plants']; a = me.attributes.new('col', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', D['pC'][k].astype('f4').ravel())
def lamps(D):
    """Street and building lights as points: x y z r g b strength, lifted onto the real ground, none inside the hand-built part."""
    L = D['L'].astype('f8').copy(); L[:, :2] = to_plan(L[:, :2]); k = (L[:, 0] > BOX[0]) & (L[:, 0] < BOX[1]) & (L[:, 1] > BOX[2]) & (L[:, 1] < BOX[3]); L = L[~k]; L[:, 2] += dem(L[:, 0], L[:, 1]); rng = np.random.default_rng(5); n = len(L); q = rng.random(n)      # the valley today: white and warm white LED, old sodium, a few coloured signs
    warmw, cool, sign = q < .40, (q >= .40) & (q < .56), q > .965; L[warmw, 3:6] = np.array([1., .80, .56])*rng.uniform(.92, 1.08, (warmw.sum(), 3)); L[cool, 3:6] = np.array([.92, .95, 1.])*rng.uniform(.92, 1.08, (cool.sum(), 3)); pal = np.array([(1., .16, .10), (.25, .65, 1.), (.35, 1., .5), (1., .35, .7)]); L[sign, 3:6] = pal[rng.integers(4, size=sign.sum())]; L[:, 6] *= np.exp(rng.normal(-.12, .62, n)); L[sign, 6] *= .6; return L
def calm(A):
    """The lamps over the one large junction are held back, so that it does not draw the eye from above."""
    k = (A[:, 6] < 2) & (np.hypot(A[:, 0]-50, A[:, 1]+92) < 36); A[k, 3:6] *= .36; return A
def night_lamps():
    """The real street, lot, wall and porch lamps round the church: x y z r g b strength, z above the ground they stand on. For the glints seen from above."""
    L = np.load(DATA+'night_lamps.npz')['L'].astype('f8'); L[:, :2] = to_plan(L[:, :2]); L = calm(L); z = dem(L[:, 0], L[:, 1]); near = np.hypot(L[:, 0], L[:, 1]) < 150; z[near] = np.maximum(z[near], S.gz(L[near, 0], L[near, 1])); P = L[:, [0, 1, 2, 3, 4, 5, 7]].copy(); P[:, 2] += z; m = P[:, 3:6].max(1); P[:, 3:6] /= m[:, None]; P[:, 6] *= m; return P
@nb.njit(parallel=True, fastmath=True, cache=True)
def _pools(E, Z, L, x0, y1, m):
    """Light of every lamp on the measured surface: a downward lamp with a soft edge, stopped by walls between."""
    R, C = Z.shape; T = 16
    for q in nb.prange(T):
        for i in range(len(L)):
            x, y, z = L[i, 0], L[i, 1], L[i, 2]; h = L[i, 6]; rad = min(5.*h, 62.); u = (x-x0)/m-.5; v = (y1-y)/m-.5; r0 = max(R*q//T, int(v-rad/m)); r1 = min(R*(q+1)//T, int(v+rad/m)+2); c0 = max(0, int(u-rad/m)); c1 = min(C, int(u+rad/m)+2)
            for r in range(r0, r1):
                for c in range(c0, c1):
                    dx, dy = (c-u)*m, (r-v)*m; k = z-Z[r, c]; d2 = dx*dx+dy*dy
                    if k < .25 or d2 > rad*rad: continue
                    n = int(max(abs(c-u), abs(r-v))*.8); vis = 1.
                    for s in range(1, n):
                        w = s/n; a = Z[int(v+(r-v)*w+.5), int(u+(c-u)*w+.5)] if 0 <= int(v+(r-v)*w+.5) < R and 0 <= int(u+(c-u)*w+.5) < C else -99.
                        if a > z-k*w+.35 and w > .08: vis = 0.; break
                    if vis == 0.: continue
                    e = k*k/(d2+k*k)**2*.31831*min(1., (rad*rad-d2)/(rad*rad*.4))
                    for b in range(3): E[r, c, b] += e*L[i, 3+b]
def pool_maps():
    """Paints cache/pools_near.png (half a metre, 640 m round the church) and pools_far.png (two metres, 1152 m): lamp light on the ground, square root of kilolux over .25."""
    if os.path.exists(CACHE+'pools_far.png'): return
    A = np.load(DATA+'night_lamps.npz')['L'].astype('f8'); A = A[A[:, 6] < 4]; A[:, :2] = to_plan(A[:, :2]); A = calm(A); import site_; A = A[np.hypot(A[:, 0]-EX, A[:, 1]-EY) >= site_.REAL];      # lamps nearer than that hang in the scene as real lamps
    L = np.zeros((len(A), 7)); L[:, :2] = A[:, :2]; L[:, 3:6] = A[:, 3:6]; L[:, 6] = np.maximum(A[:, 2], 2.); top, G, g = ground(); nz = map_coordinates(G, [(640-L[:, 1])*2-.5, (L[:, 0]+640)*2-.5], order=1, mode='nearest'); L[:, 2] = L[:, 6]+nz
    def put(n, E, Z): E = E+.35*np.stack([gaussian_filter(E[..., b], 9 if n == 'near' else 3) for b in range(3)], -1); f = CACHE+'pools_%s' % n; r = np.random.default_rng(1); cv2.imwrite(f+'.tmp.png', np.concatenate([np.clip(np.sqrt(np.clip(E[..., ::-1]*1.2/.25, 0, 1))*255+r.random(E.shape), 0, 255), np.clip((Z[..., None]+32)/64*255+r.random(Z.shape+(1,)), 1, 255)], -1).astype('u1')); os.replace(f+'.tmp.png', f+'.png')      # a third again for light that has bounced between ground and walls. The fourth channel is the height of the ground, a quarter metre a step, so that walls can grow darker upward
    E = np.zeros(top.shape+(3,), 'f4'); _pools(E, top.astype('f8'), L, -640., 640., .5); put('near', E, G); q = (np.arange(1152)+.5)*2-1152; X, Y = np.meshgrid(q, -q); E = np.zeros((1152, 1152, 3), 'f4'); L[:, 2] = L[:, 6]; _pools(E, np.zeros((1152, 1152)), L, -1152., 1152., 2.); put('far', E, dem(X, Y))
def shade_grid():
    """Height of whatever stands there on a 4 m grid, so lights behind buildings and hills stay hidden. Returns grid, west edge, north edge, step."""
    m = 4.; x0, x1, y0, y1 = -2400., 6400., -2600., 2600.; X, Y = np.meshgrid(np.arange(x0, x1, m)+m/2, np.arange(y1, y0, -m)-m/2); Z = dem(X, Y); D = np.load(DATA+'city.npz'); hg = D['hg']; p = to_map(np.stack([X.ravel(), Y.ravel()], 1)); i = ((2600-p[:, 1])/4).astype(int); j = ((p[:, 0]+2200)/4).astype(int); k = (i >= 0) & (i < hg.shape[0]) & (j >= 0) & (j < hg.shape[1]); b = np.zeros(X.size); b[k] = hg[i[k], j[k]]; Z = Z+b.reshape(X.shape); d = np.load(DATA+'lidar_half_metre.npz')['top'].astype('f4')/100; d = np.where(d < -300, -30, d)[:2560, :2560].reshape(320, 8, 320, 8); d = np.partition(d.transpose(0, 2, 1, 3).reshape(320, 320, 64), 40, -1)[..., 40]; i0, j0 = int((y1-640)/m), int((-640-x0)/m); Z[i0:i0+320, j0:j0+320] = d; return Z.astype('f8'), x0, y1, m
def build(MT, PAR, lite=False):
    col = S.coll('far'); D = np.load(DATA+'city.npz'); surface(MT, PAR, col, lite); valley(MT, PAR, col); blocks(MT, PAR, col, D); return lamps(D), night_lamps()
if __name__ == '__main__': pool_maps()
