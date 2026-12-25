"""Pictures of the church part, 41.5 to 54.9 s: arrival, the still invitation, the lift."""
import math, os, sys, time, resource
import numpy as np, cv2
import scene as S, mats, site_, far, props
from scene import *
import lights as LT
FPS = spec.FPS; T0, T1 = 45.0, 52.5                      # the camera rests between these times
def amb(t): return float(mix(.075, 1., smooth(t, 41.2, 43.9))*mix(1., .82, smooth(t, 45.4, 49.0))*(1-.78*smooth(t, 52.9, 54.2)))
def dusk(t): return float(1-smooth(t, 41.6, 44.6))      # afterglow, joins the valley flight
def warm(t): return 1.3*float(smooth(t, 45.5, 48.5))
def street(t): return float(mix(1., .72, smooth(t, 42., 44.5)))
KLUX = 17.5                                             # .25 kilolux in the light maps, at this exposure
def pools(t): return .18*float(1-smooth(t, 42.8, 43.3)) if t < 45 else .30*float(smooth(t, 53.2, 54.05))      # street lamps on the ground: beside the evening sky, then alone in the night
def shut(t): return .4-.10*float(smooth(t, 41.5, 41.9))*(1-float(smooth(t, 52.5, 53.2)))-.18*float(smooth(t, 53.4, 54.0))-.16*float(smooth(t, 53.9, 54.3))
def camrow(c, W, H): R, U, F = CAM.basis(c); f = .5/np.tan(np.radians(c['hfov']/2))*W; return np.array([c['pos'], R, U, F, [f, f, c['s']]])
lin = lambda c: np.where(np.asarray(c, float)/255 <= .04045, np.asarray(c, float)/255/12.92, ((np.asarray(c, float)/255+.055)/1.055)**2.4)
def mode_of(f):
    t = f/FPS; return 'still' if T0 <= t <= T1 else ('near' if 1040 <= f < 1285 else 'far')
class Shot:
    def __init__(s, threads, mode='near', fine=2.4):
        """near: fine lot surface and the part of the valley behind the church. far: the whole valley, plain lot. still: no valley at all."""
        s.nt = threads; s.mode = mode; s.fine = fine; s.built = False
        if mode != 'still': s.build()
    def build(s):
        if s.built: return
        threads, mode, s.built = s.nt, s.mode, True; S.LAMPS.clear(); s.PAR = S.reset(threads); S.world(); S.camera(); s.PAR['moving'] = mode != 'still'; s.MT = mats.make(bpy, s.PAR); S.more_mats(s.MT, s.PAR); _, _, inf = S.church(s.MT, s.PAR); props.build(s.MT, s.PAR, inf, mode != 'far'); site_.build.fan = mode != 'far'
        if mode != 'far': S.lot_near(s.MT, S.coll('lot'), fine=s.fine if mode == 'still' else .6)
        s.cars = site_.build(s.MT, s.PAR); s.L, s.N = far.build(s.MT, s.PAR, mode == 'near') if mode != 'still' else (None, None); s.hg = far.shade_grid() if s.L is not None else None; half(mode); S.quiet(); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    def levels(s, a, w, t):
        S.glow(dusk(t), float(smooth(t, 53.1, 54.2))); S.light(a, w, street(t)); VAL['city'].outputs[0].default_value = 1.; VAL['pool'].outputs[0].default_value = pools(t)*KLUX
    # ------------------------------------------------ still camera: evening light and lamp light as two clean pictures per view
    VIEWS = dict(tight=(52.0, 1.12), wide=(45.0, 1.5))        # time whose view is framed, picture width over output width. The middle of the wide one is never made: the tight one lies there
    def plate(s, name, W, spp, light, tiles=True):
        t, k = s.VIEWS[name]; spp = spp if k < 1.3 else spp*2//3; w = int(round(W*k/16))*16; h = w*9//16; f = os.path.join(PLATES, '%s_%s_%d_%d.png' % (name, light, w, spp)); g = os.path.join(DATA, 'plates', '%s_%s.png' % (name, light))
        if tiles is True and os.path.exists(g):
            p = unpack(g)
            if p.shape[1] >= w: return p
        if tiles is True and os.path.exists(f): return unpack(f)
        def ready():                                         # the scene is only built when a tile is missing
            s.build()
            for o in (S.camera.o, S.camera.c): o.animation_data_clear()
            S.pose(CAM.cam(t), w, h, 22.57); s.move(49.); s.levels(1. if light == 'sky' else 0., 0. if light == 'sky' else 1., 49.)
            if light == 'sky': VAL['city'].outputs[0].default_value = 1.; S.light(1., 0., street(49.))
            else: VAL['city'].outputs[0].default_value = 0.; S.light(0., 1., 0.)
        p = big(w, h, spp, name, light, 48, tiles, ready)
        if p is None: return None
        pack(f, p); return p
    def hold(s, t, W, H, spp):
        c = CAM.cam(t); out = None
        if not hasattr(s, 'P') or s.P[0] != (W, spp): s.P = ((W, spp), {})
        def pl(n, l):
            if (n, l) not in s.P[1]: s.P[1][n, l] = s.plate(n, W, spp, l)
            return s.P[1][n, l]
        view = {}
        for n in ('tight', 'wide'):                              # where each picture covers the frame, and how much of it to use there
            t0, kw = s.VIEWS[n]; c0 = CAM.cam(t0); PW = int(round(W*kw/16))*16; PH = PW*9//16; k = np.tan(np.radians(c['hfov']/2))/np.tan(np.radians(c0['hfov']/2))
            X = .5-.5*k+(np.arange(W)+.5)*k/W; Y = .5+c0['s']-(.5+c['s'])*k+(np.arange(H)+.5)*k/H; e = np.minimum(np.minimum(X, 1-X)[None], np.minimum(Y, 1-Y)[:, None]*PH/PW)
            full = min(X[0], Y[0], 1-X[-1], 1-Y[-1]) > -1.5/W; view[n] = X, Y, np.clip(e/.0093, 0, 1)[..., None].astype('f4') if n == 'tight' and not full else np.float32(1)
            if n == 'tight' and full: break
        for n in ('wide', 'tight'):
            if n not in view or np.max(view[n][2]) <= 0: continue
            X, Y, wt = view[n]; A = pl(n, 'sky'); B = pl(n, 'lamp') if warm(t) > 0 else None; X, Y = X*A.shape[1], Y*A.shape[0]
            q = cubic(A, X, Y)*np.float32(amb(t))+(0 if B is None else cubic(B, X, Y)*np.float32(warm(t))); out = q if out is None else out*(1-wt)+q*wt
        g = .5*float(smooth(t, 52.1, T1)); return cv2.GaussianBlur(out, (0, 0), g) if g > .15 else out      # the clean pictures are a touch crisper than the moving camera: ease over before it takes off
    # ------------------------------------------------ moving camera
    def move(s, t, key=None):
        """Traffic on the avenue starts from where the aerial photograph shows it, once for the arrival and once for the lift, so no car ever has to jump back."""
        c = 42.7 if t < 47 else (53.7 if t > 52 else t)
        for o, x, y, z, v in s.cars:
            o.location.x = x+v*(t-c)
            if key is not None: o.keyframe_insert('location', frame=key)
    def moving(s, f, W, H, spp):
        t = f/FPS; c = CAM.cam(t); s.levels(amb(t), warm(t), t)
        for o in (S.camera.o, S.camera.c)+tuple(q[0] for q in s.cars): o.animation_data_clear()
        S.camera.q = None
        for u in (f-.5, f-.25, f, f+.25, f+.5): cu = CAM.cam(u/FPS); S.pose(cu, W, H, max(float(np.linalg.norm(cu['pos']-np.array([EX, EY, 2.]))), 5.), key=u); s.move(u/FPS, u)
        linear(); bpy.context.scene.frame_set(f); 
        if t > 54.72: q = np.zeros((H, W, 3), 'f4')      # the next part has taken over
        else: q = tiled(W, H, 2 if W > 2000 else 1, 40, lambda c: S.shoot(W, H, spp, c, shut(t))[..., :3])      # four parts keep a 4K frame inside a small machine
        return q
    def lamps(s, t, W, H):
        US = W/640; c = CAM.cam(t); sg = max(.30*US, .5); sh = shut(t)/2/FPS; ca, cb = camrow(CAM.cam(t-sh), W, H), camrow(CAM.cam(t+sh), W, H); up = float(smooth(t, 53.4, 54.2)); k = float(1-.45*smooth(t, 42, 44.6))
        if t > 52.6: k = float(smooth(t, 52.7, 53.7))
        K = 3.2*US*US*k; pw = 1.25
        if t > 52.6: K *= (max(np.linalg.norm(c['pos']-[EX, EY, 0]), 120.)/1000)**pw*mix(1., 1.3, up)
        L = s.L if t < 52.6 else s.N
        X0, Y1, m = s.hg[1:4]; e = LT.splat(L, ca, cb, W, H, s.hg[0], X0, Y1, m, float(s.hg[0].max()), K, sg*mix(1., 1.9, up), .16, 7500., pw, s.nt, t < 53.4).astype('f4'); b = lambda r: cv2.GaussianBlur(e, (0, 0), r*US); return e*.86+.09*b(1.3)+.05*b(5.)
    def frame(s, f, W, H, spp):
        t = f/FPS
        if T0 <= t <= T1: x = s.hold(t, W, H, spp)
        else:
            x = s.moving(f, W, H, spp); e = s.lamps(t, W, H) if t < 44.95 or t > 52.6 else None
            if e is not None: x = x+e*np.float32(1.9*(1-.5*smooth(t, 53.4, 54.2)))
        if t > 53: x = x*(np.array(mix(np.ones(3), np.array([.95, 1., 1.06]), float(smooth(t, 53.1, 54.1))))*mix(1., 1.2, float(smooth(t, 54.1, 54.5)))).astype('f4')      # the eye now rests on white street light, as in the next part
        if t > 53.95:                                    # the church stays a small warm point at the centre
            r = max(2.4*W/float(spec.W_large(t)), 2.0*W/640); X, Y = np.meshgrid(np.arange(W)+.5-W/2, np.arange(H)+.5-H/2); x = x+float(smooth(t, 54.0, 54.45))*.6*np.exp(-(X*X+Y*Y)/(2*r*r))[..., None].astype('f4')*lin((255, 206, 146)).astype('f4')
        d = S.film(x)
        return S.lens(d.astype('f4'), W, f, .0075*float(1-.6*smooth(t, 53.9, 54.5)))
PLATES = os.path.join(CACHE, 'plates')
def half(mode):
    """The moving camera is content with the lot paintings at half size, 5 mm a pixel, which saves 300 MB."""
    if mode == 'still': return
    for n in ('lot_tone', 'lot_crack'):
        f = CACHE+n+'_half.png'
        if not os.path.exists(f): cv2.imwrite(f+'.tmp.png', cv2.resize(cv2.imread(CACHE+n+'.png', cv2.IMREAD_UNCHANGED), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)); os.replace(f+'.tmp.png', f)
        for im in bpy.data.images:
            if im.filepath.endswith(n+'.png'): im.filepath = f; im.reload()
def pack(f, p):
    """Linear light as a 16 bit picture with a cube root scale, 0 to 64. Steps stay under half a percent."""
    os.makedirs(os.path.dirname(f), exist_ok=True); g = f[:-4]+'.%d.png' % os.getpid(); cv2.imwrite(g, np.round(np.cbrt(np.clip(p[..., 2::-1], 0, 64)/64)*16383).astype('u2'), [cv2.IMWRITE_PNG_COMPRESSION, 7]); os.replace(g, f)
def unpack(f): return ((cv2.imread(f, cv2.IMREAD_UNCHANGED)[..., ::-1].astype('f4')/16383)**3*64)
def linear():
    """Straight lines between keys, so blur follows the path."""
    for o in [S.camera.o, S.camera.c]:
        ad = o.animation_data
        if ad and ad.action:
            for lay in ad.action.layers:
                for st in lay.strips:
                    for bag in st.channelbags:
                        for fc in bag.fcurves:
                            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def cubic(P, X, Y):
    mx, my = np.meshgrid((X-.5).astype('f4'), (Y-.5).astype('f4')); d = max(X[1]-X[0], Y[1]-Y[0])
    if d > 1.25: P = cv2.GaussianBlur(P, (0, 0), .42*math.sqrt(d*d-1))
    return np.maximum(cv2.remap(P, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0)
def tiled(w, h, n, o, fn):
    """n by n overlapping parts, blended. fn gets x0, x1, y0, y1 as fractions, or None for the whole picture."""
    if n == 1: return fn(None)
    out = np.zeros((h, w, 3), 'f4'); ws = np.zeros((h, w, 1), 'f4'); g = lambda a, b, m: np.minimum(np.where(a > 0, (np.arange(b-a)+.5)/(2*o), 1), np.where(b < m, (b-a-np.arange(b-a)-.5)/(2*o), 1)).clip(0, 1).astype('f4')
    for j in range(n):
        for i in range(n):
            x0, x1, y0, y1 = max(w*i//n-o, 0), min(w*(i+1)//n+o, w), max(h*j//n-o, 0), min(h*(j+1)//n+o, h); q = fn((x0/w, x1/w, y0/h, y1/h)); assert q.shape[:2] == (y1-y0, x1-x0), (q.shape, y1-y0, x1-x0); k = g(y0, y1, h)[:, None, None]*g(x0, x1, w)[None, :, None]; out[y0:y1, x0:x1] += q*k; ws[y0:y1, x0:x1] += k
    return out/ws
def big(w, h, spp, name='', light='', o=48, part=True, ready=None):
    """Large still in overlapping blended tiles so memory stays low. Finished tiles are kept, so a stopped run goes on where it was. part=(i, n): only every nth tile. part=(j, ..., 'rows'): only these rows."""
    n = max(1, int(math.ceil(w/1150))); out = np.zeros((h, w, 3), 'f4'); ws = np.zeros((h, w, 1), 'f4'); d = os.path.join(CACHE, 'tiles'); os.makedirs(d, exist_ok=True)
    for j in range(n):
        for i in range(n):
            if part is not True and (j not in part if part[-1] == 'rows' else (j*n+i) % part[1] != part[0]): continue
            if name == 'wide' and .23*n <= i <= .77*n-1 and .315*n <= j <= .86*n-1: continue
            x0, x1, y0, y1 = max(w*i//n-o, 0), min(w*(i+1)//n+o, w), max(h*j//n-o, 0), min(h*(j+1)//n+o, h); f = os.path.join(d, '%s_%s_%d_%d_%d%d.npy' % (name, light, w, spp, j, i))
            if os.path.exists(f): q = np.load(f).astype('f4')
            else:
                if ready: ready(); ready = None
                t = time.time(); q = S.shoot(w, h, spp, (x0/w, x1/w, y0/h, y1/h))[..., :3]; np.save(f, q.astype('f2')); print('tile %s %s %d %d %.0f s' % (name, light, j, i, time.time()-t), flush=True)
            if part is not True: continue
            assert y1-y0 == q.shape[0] and 0 <= x1-x0-q.shape[1] <= 1, (q.shape, y1-y0, x1-x0); x1 = x0+q.shape[1]; g = lambda a, b, m: np.minimum(np.where(a > 0, (np.arange(b-a)+.5)/(2*o), 1), np.where(b < m, (b-a-np.arange(b-a)-.5)/(2*o), 1)).clip(0, 1).astype('f4'); k = g(y0, y1, h)[:, None, None]*g(x0, x1, w)[None, :, None]; out[y0:y1, x0:x1] += q*k; ws[y0:y1, x0:x1] += k
    return out/np.maximum(ws, 1e-6) if part is True else None
