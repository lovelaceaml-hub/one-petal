"""Pictures of the church part, 41.5 to 54.9 s: arrival, the still invitation, the lift."""
import math, os, sys, time, resource
import numpy as np, cv2
import scene as S, mats, site_, far, props
from scene import *
import lights as LT
FPS = spec.FPS
# One dusk from 41.5 to 54.9 s. The eye opens to it on arrival, the sky sinks by a fifth while the lamps come on, and it closes to the brightness of the street lamps during the lift. Every change takes two seconds or more.
def amb(t): return float(mix(.42, 1., smooth(t, 41.6, 44.4))*mix(1., .80, smooth(t, 45.4, 50.0))*mix(1., .235, smooth(t, 52.2, 54.4)))
def street(t): return float(mix(1.15, .80, smooth(t, 41.5, 44.5)))
def pools(t): return float(mix(.19, .17, smooth(t, 41.5, 44.)) if t < 50 else mix(.17, .30, smooth(t, 52.2, 54.3)))      # street lamps on the ground
FULL = 1.3
def warm(t):
    """The church wakes: two banks of lights in the foyer, the west rooms, each porch when its own eye finds it dark enough, and the four wall lamps, which strike dimly and need two seconds to burn up."""
    up = lambda t0, d: float(1-np.exp(-max(t-t0, 0)/d*3.2)) if t > t0 else 0.; hid = lambda t0: (.10*up(t0, .15)+.90*float(smooth(t, t0+.45, t0+2.5)))*(1+.012*math.sin(t*2.1+t0*7)*float(smooth(t, t0+2, t0+3)))
    return {k: FULL*v for k, v in dict(room=.58*up(45.62, .22)+.42*up(46.08, .22), west=up(47.05, .25), porchL=up(46.55, .30), porchR=up(46.88, .30), pack0=hid(46.30), pack1=hid(45.95), pack2=hid(46.70), pack3=hid(46.42)).items()}
def shut(t): return .4-.10*float(smooth(t, 41.5, 41.9))*(1-float(smooth(t, 52.5, 53.2)))-.18*float(smooth(t, 53.4, 54.0))-.16*float(smooth(t, 53.9, 54.3))
def camrow(c, W, H): R, U, F = CAM.basis(c); f = .5/np.tan(np.radians(c['hfov']/2))*W; R = R-c.get('sx', 0.)*W/f*F; return np.array([c['pos'], R, U, F, [f, f, c['s']]])
lin = lambda c: np.where(np.asarray(c, float)/255 <= .04045, np.asarray(c, float)/255/12.92, ((np.asarray(c, float)/255+.055)/1.055)**2.4)
def mode_of(f): return 'near' if 1040 <= f < 1285 else 'far'
class Shot:
    def __init__(s, threads, mode='near'):
        """near: fine lot surface and the part of the valley behind the church. far: the whole valley, plain lot."""
        s.nt = threads; s.mode = mode; s.built = False; s.build()
    def build(s):
        if s.built: return
        threads, mode, s.built = s.nt, s.mode, True; S.LAMPS.clear(); s.PAR = S.reset(threads); S.world(); S.camera(); s.PAR['moving'] = True; s.MT = mats.make(bpy, s.PAR); S.more_mats(s.MT, s.PAR); _, _, inf = S.church(s.MT, s.PAR); props.build(s.MT, s.PAR, inf, mode != 'far'); site_.build.fan = mode != 'far'
        if mode != 'far': S.lot_near(s.MT, S.coll('lot'))
        s.cars, s.palms = site_.build(s.MT, s.PAR); s.L, s.N = far.build(s.MT, s.PAR, mode == 'near'); s.hg = far.shade_grid(); half(mode); slim_all(); S.quiet(); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
        import gc, ctypes; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)      # hands back what the building took
    def levels(s, t):
        S.night(float(smooth(t, 53.0, 54.4))); S.light(amb(t), warm(t), street(t), pools(t), float(smooth(t, 52.45, 53.1))); VAL['city'].outputs[0].default_value = 1.; VAL['lotk'].outputs[0].default_value = float(smooth(t, 53.5, 54.4))
    # ------------------------------------------------ moving camera
    def move(s, t, key=None):
        """Traffic flows along the avenue the whole time and reaches the places where the next part of the film has the same cars just as that part takes over. The palms sway."""
        c = -.3*math.log1p(math.exp(min((54.4-t)/.3, 60.)))
        for o, x, y, z, vx, vy in s.cars:
            o.location.x = x+vx*c; o.location.y = y+vy*c
            if key is not None: o.keyframe_insert('location', frame=key)
        for i, (o, a, b) in enumerate(s.palms):
            o.rotation_euler[0] = a+.010*math.sin(1.31*t+i*1.7)+.005*math.sin(3.7*t+i*2.9); o.rotation_euler[1] = b+.009*math.sin(1.13*t+i*2.3)+.005*math.sin(4.1*t+i*.7)
            if key is not None: o.keyframe_insert('rotation_euler', frame=key)
    def moving(s, f, W, H, spp, crop=None):
        t = f/FPS; c = CAM.cam(t); s.levels(t)
        for o in (S.camera.o, S.camera.c)+tuple(q[0] for q in s.cars)+tuple(q[0] for q in s.palms): o.animation_data_clear()
        S.camera.q = None
        for u in (f-.5, f-.25, f, f+.25, f+.5): cu = CAM.cam(u/FPS); S.pose(cu, W, H, max(float(np.linalg.norm(cu['pos']-np.array([EX, EY, 2.]))), 5.), key=u); s.move(u/FPS, u)
        linear(); bpy.context.scene.frame_set(f)
        if crop is not None: return S.denoise(S.shoot(W, H, spp, crop, shut(t)), s.nt)
        if t > 54.72: return np.zeros((H, W, 3), 'f4')      # the next part has taken over
        return S.denoise(tiled(W, H, 2 if W > 2000 else 1, lambda c: S.shoot(W, H, spp, c, shut(t))), s.nt)      # four parts keep a 4K frame inside a small machine
    def thin(s, L, C):
        """From a low camera most lamps of a city stand behind trees and walls, the more so the flatter one looks. Each lamp has its own luck, so they go one by one, and whole neighbourhoods are darker than others."""
        if not hasattr(s, 'luck'):
            r = np.random.default_rng(31); s.luck = r.random(len(L)); g = far.gaussian_filter(r.normal(size=(400, 400)), 1.6, mode='wrap'); g /= g.std(); i, j = (np.floor(L[:, 1]/330).astype(int) % 400), (np.floor(L[:, 0]/330).astype(int) % 400); s.town = np.clip(.55+.5*g[i, j], .10, 1.35)
        d = np.hypot(L[:, 0]-C[0], L[:, 1]-C[1]); p = np.clip((C[2]-L[:, 2]+3)/np.maximum(d, 1)*42, .035, 1)*np.clip(s.town, 0, 1); k = np.clip((p-s.luck)/.06+.5, 0, 1); o = L.copy(); o[:, 6] *= np.where(d < 260, 1., k*s.town)*np.exp(-d/9000.); q = np.clip(d/9000, 0, 1)[:, None]; o[:, 3:6] = o[:, 3:6]*(1-.55*q)+np.array([1., .62, .36])*(.55*q); return o      # dust in the air reddens the far ones
    def lamps(s, t, W, H):
        US = W/640; c = CAM.cam(t); sg = max(.30*US, .5); sh = shut(t)/2/FPS; ca, cb = camrow(CAM.cam(t-sh), W, H), camrow(CAM.cam(t+sh), W, H); up = float(smooth(t, 53.4, 54.2)); k = float(1-.35*smooth(t, 42, 44.6))
        if t > 52.6: k = float(smooth(t, 52.7, 53.7))
        K = 3.2*US*US*k; pw = 1.25
        if t > 52.6: K *= (max(np.linalg.norm(c['pos']-[EX, EY, 0]), 120.)/1000)**pw*mix(1., 1.3, up)
        L = s.L if t < 52.6 else s.N
        if t < 52.6: L = s.thin(L, c['pos'])
        X0, Y1, m = s.hg[1:4]; e = LT.splat(L, ca, cb, W, H, s.hg[0], X0, Y1, m, float(s.hg[0].max()), K, sg*mix(1., 1.9, up), .16, 7500., pw, s.nt, t < 53.4).astype('f4'); b = lambda r: cv2.GaussianBlur(e, (0, 0), r*US); return e*.86+.09*b(1.3)+.05*b(5.)
    def finish(s, x, t, f, W, H, crop=None):
        """Lamps of the valley, colour of the night, lens and film."""
        x0, y0 = (0, 0) if crop is None else (int(round(crop[0]*W)), int(round(crop[2]*H))); e = s.lamps(t, W, H) if t < 44.95 or t > 52.6 else None
        if e is not None: x = x+e[y0:y0+x.shape[0], x0:x0+x.shape[1]]*np.float32(1.9*(1-.5*smooth(t, 53.4, 54.2)))
        if 996 <= f < 1028:
            # The two scenes have different local lights. Their shared traffic
            # keeps its actual speed and position as the city falls out of view.
            strip = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'strip'))
            if strip not in sys.path: sys.path.append(strip)
            import shine
            bridge = shine.road_glow(s, t, W, H, CAM, shut(t)/FPS)
            x += bridge[y0:y0+x.shape[0], x0:x0+x.shape[1]] * np.float32(.69*(1-smooth(f, 997, 1028)))
        if t > 52.6: x = x*(np.array(mix(np.ones(3), np.array([1.01, 1., .985]), float(smooth(t, 53.0, 54.4))))*mix(1., 1.62, float(smooth(t, 52.6, 54.4)))*mix(1., .83, float(smooth(t, 54.3, 54.5)))).astype('f4')      # the eye now rests on white street light, as in the next part
        if t > 53.95:                                    # the church stays a small warm point at the centre
            r = max(2.4*W/float(spec.W_large(t)), 2.0*W/640); X, Y = np.meshgrid(np.arange(x0, x0+x.shape[1])+.5-W/2, np.arange(y0, y0+x.shape[0])+.5-H/2); x = x+float(smooth(t, 54.0, 54.45))*.18*np.exp(-(X*X+Y*Y)/(2*r*r))[..., None].astype('f4')*lin((255, 206, 146)).astype('f4')
        return S.lens(S.film(S.glare(x, W)).astype('f4'), W, f, .0075*float(1-.6*smooth(t, 53.9, 54.5)))
    def frame(s, f, W, H, spp): return s.finish(s.moving(f, W, H, spp), f/FPS, f, W, H)
def slim_all():
    """The 16 bit pictures of the plant and furniture models go in as 8 bit ones, a quarter of the memory. Leaves, bark and pots show no difference."""
    for im in bpy.data.images:
        p = bpy.path.abspath(im.filepath)
        if not im.users or not p.endswith('.png') or os.path.dirname(os.path.abspath(p)) == os.path.dirname(CACHE): continue
        f = CACHE+'lib_'+os.path.basename(p)[:-4]+'_8bit.png'
        if not os.path.exists(f):
            a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
            if a is None or a.dtype != np.uint16: continue
            cv2.imwrite(f+'.tmp.png', np.clip(a/257.+np.random.default_rng(3).random(a.shape)-.5, 0, 255).round().astype('u1')); os.replace(f+'.tmp.png', f)
        im.filepath = f; im.reload()
def half(mode):
    """The far camera is content with the lot paintings at half size, 5 mm a pixel, which saves 150 MB."""
    if mode == 'near': return
    for n in ('lot_all',):
        f = CACHE+n+'_half.png'
        if not os.path.exists(f): cv2.imwrite(f+'.tmp.png', cv2.resize(cv2.imread(CACHE+n+'.png', cv2.IMREAD_UNCHANGED), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)); os.replace(f+'.tmp.png', f)
        for im in bpy.data.images:
            if im.filepath.endswith(n+'.png'): im.filepath = f; im.reload()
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
def tiled(w, h, n, fn):
    """n by n parts side by side. fn gets x0, x1, y0, y1 as fractions, or None for the whole picture."""
    if n == 1: return fn(None)
    X, Y = [w*i//n for i in range(n+1)], [h*j//n for j in range(n+1)]; R = []
    for j in range(n):
        q = [fn((X[i]/w, X[i+1]/w, Y[j]/h, Y[j+1]/h)) for i in range(n)]; assert all(a.shape[:2] == (Y[j+1]-Y[j], X[i+1]-X[i]) for i, a in enumerate(q)), [a.shape for a in q]; R.append(np.concatenate(q, 1))
    return np.concatenate(R)
