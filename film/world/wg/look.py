"""Light, sky, haze, camera and film response for the Great Wall to Giza flight. Everything is a function of film time."""
import os, sys, subprocess
import numpy as np
from wgio import *
import path as P, spec
K, ss_ = P.K, spec.smooth
SKY = ASSETS+'/wall_giza/sky/'; BIN = os.path.join(HERE, 'wg'); _S = {}
def _hdri(n):
    """8K sky photograph (CC0), sun disc removed; returns sharp part up to 40 degrees and a small full copy."""
    c = CACHE+'/sky_%s.npz' % n
    if not os.path.exists(c):
        import OpenEXR; h = OpenEXR.File(SKY+n+'_puresky_8k.exr'); C = h.channels(); k = list(C); a = C[k[0]].pixels if len(k) == 1 else np.stack([C[next(q for q in k if q.split('.')[-1] == w)].pixels for w in 'RGB'], -1); a = np.asarray(a, np.float32)[..., :3]; H, W, _ = a.shape
        L = a.sum(-1); j, i = np.unravel_index(L.argmax(), L.shape); v, u = np.mgrid[0:H, 0:W]; el = np.pi*(.5-(v+.5)/H); az = 2*np.pi*((u+.5)/W); e0 = np.pi*(.5-(j+.5)/H); a0 = 2*np.pi*(i+.5)/W; ang = np.degrees(np.arccos(np.clip(np.sin(el)*np.sin(e0)+np.cos(el)*np.cos(e0)*np.cos(az-a0), -1, 1))); ring = np.median(a[(ang > 5) & (ang < 6)], 0); a = np.where((ang < 5)[..., None], np.minimum(a, ring*1.6), a)
        lo = a.reshape(H//64, 64, W//64, 64, 3).mean((1, 3)); hi = a[int(H*50/180):int(H*92/180)]; np.savez(c, lo=lo.astype(np.float32), hi=hi.astype(np.float16), suna=(i+.5)/W*360-180, sune=np.degrees(e0), e1=90-180*int(H*50/180)/H, e0=90-180*int(H*92/180)/H)
    return np.load(c)
def hd(n):
    if n not in _S: z = _hdri(n); _S[n] = {k: z[k] for k in z}
    return _S[n]
from scipy.optimize import least_squares
# ---- keys
giza = K(22,0, 25.45,0, 26.3,1, 28.2,1)                                   # 0: clear mountain spring sky, 1: dusty desert afternoon
sun_e = K(22,7.0, 25.4,7.0, 26.3,7.6, 28.1,7.2); expo = K(22,1.27, 24.8,1.27, 25.25,1.30, 25.42,1.58, 25.7,1.68, 26.35,1.95, 28.1,1.95)
contr = K(22,1.20, 24.7,1.20, 25.3,1.36, 26.35,1.48, 28.1,1.48)                       # contrast of the film response
skyk = K(22,1.6, 25.4,1.6, 26.3,1.35, 28.1,1.35)                             # sky seen by the lens against sky as a lamp
SHUTTER = 90.                                                            # degrees, the same for every moving frame. Single stills may use a short one (render.py --shutter)
shut = lambda t: float(os.environ.get('WG_SHUTTER') or SHUTTER)
bRk = K(22,1.45, 24.4,1.45, 25.2,.42, 25.6,.33, 26.3,.45, 28.1,.45); bMk = K(22,1.0, 24.6,1.0, 25.2,.72, 25.6,.70, 26.3,1.0, 28.1,1.0)
RAY = np.array([5.8, 13.5, 33.1])*1e-6
def tone(x, look=(1.20, 1.18)):
    """AgX style film response (public formula), scene light in, 0..1 display values out."""
    x = np.asarray(x, np.float32); A = np.array([[.842479062253094,.0423282422610123,.0423756549057051],[.0784335999999992,.878468636469772,.0784336],[.0792237451477643,.0791661274605434,.879142973793104]], np.float32); v = np.maximum(x@A, 1e-10); v = np.clip((np.log2(v)+12.47393)/(4.026069+12.47393), 0, 1)
    v2 = v*v; v4 = v2*v2; v = 15.5*v4*v2-40.14*v4*v+31.96*v4-6.868*v2*v+.4298*v2+.1191*v-.00232; l = v@np.array([.2126,.7152,.0722], np.float32); v = np.maximum(v, 0)**look[0]; v = l[..., None]+look[1]*(v-l[..., None]); B = np.array([[1.19687900512017,-.0528968517574562,-.0529716355144438],[-.0980208811401368,1.15190312990417,-.0980434501171241],[-.0990297440797205,-.0989611768448433,1.15107367264116]], np.float32); v = np.clip(v@B, 0, 1)**2.2
    return np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)
def untone(rgb8):
    """Scene light that the film response turns into the given 8 bit colour."""
    from scipy.optimize import least_squares
    t = np.asarray(rgb8, float)/255; r = least_squares(lambda q: tone(np.exp(q)[None].astype(np.float64))[0]-t, np.log([.8, .8, .8]), diff_step=.01); return np.exp(r.x)
def sun_vec(t): return P.sundir(t)@P.A_WALL.T
def frame_file(f, W, H, spp, out, d, crop=None, bounces=2, denoise=1., adapt=.012, seed=None, extra='', t=None, aux=None):
    """Writes the settings of one global frame for the tracer. d: folder for its small sky files."""
    t = f/spec.FPS if t is None else t; o, Q, h = camera_rows(t); L = P.frame(t)@P.A_WALL.T; s = sun_vec(t); sl = L@s; az = np.arctan2(sl[0], sl[1]); g = float(giza(t)); A, B = hd('kloofendal_43d_clear'), hd('qwantani_afternoon')
    def sky(Z, k, rot, daz): W_ = Z[k].shape[1]; q = np.roll(Z[k], int(round(rot/360*W_)), 1); return q
    # both skies are turned so their own sun sits where ours does: image column of azimuth 0 in the middle
    rot = [np.degrees(az)-float(Z['suna']) for Z in (A, B)]; warm = np.array([1.10, 1.0, .84]); G = (1.0, 1.55)
    def dusty(c, w):                                                        # thicker, warmer dust near the horizon at Giza
        e = np.linspace(*w, c.shape[0])[:, None, None]; k = np.exp(-np.maximum(e, 0)/9.); l = c@np.array([.2126,.7152,.0722]); return P.spec.mix(c, l[..., None]*warm, .72*k)*(1+.18*k)
    lo = sky(A, 'lo', rot[0], 0)*G[0]*(1-g)+dusty(sky(B, 'lo', rot[1], 0)*G[1], (90, -90))*g; n = lo.shape[0]; gr = lo[n//2-1].mean(0)*.35; lo = lo.copy(); lo[n//2:] = gr
    np.save(d+'/env.npy', lo.astype(np.float32)); W_ = A['hi'].shape[1]; c0, c1 = int(W_*(180-62)/360), int(W_*(180+84)/360); hi = sky(A, 'hi', rot[0], 0)[:, c0:c1].astype(np.float32)*G[0]*(1-g)
    if g > 0: hi += dusty(sky(B, 'hi', rot[1], 0)[:, c0:c1].astype(np.float32)*G[1], (float(B['e1']), float(B['e0'])))*g
    np.save(d+'/sky.npy', hi.astype(np.float16)); skb = [np.radians(c0/W_*360-180), np.radians(c1/W_*360-180), np.radians(float(A['e1'])), np.radians(float(A['e0']))]
    r = RAY*float(bRk(t))*3.6; m = np.array([1., 1.02, 1.05])*mix(9.5e-5, 1.9e-4, g)*float(bMk(t)); se = np.array([1., .945, .85]) if g < .5 else np.array([1., .92, .79]); se = (np.array([1., .945, .86])*(1-g)+np.array([1., .915, .78])*g)*float(sun_e(t)); fv = lambda v: ' '.join('%.7g' % q for q in np.ravel(v)); T = []
    T += ['size %d %d' % (W, H)]+(['crop %d %d %d %d' % tuple(crop)] if crop else [])+['spp %d' % spp, 'seed %d' % (f if seed is None else seed), 'out '+out, 'tan %.7g' % np.tan(np.radians(float(spec.hfov(t)))/2), 'sun '+fv(s), 'sune '+fv(se), 'sunsize .27', 'env %s/env.npy 0 1' % d, 'sky %s/sky.npy %s %g' % (d, fv(skb), float(skyk(t))), 'dip %.7g' % np.arccos(R/(R+h)), 'haze0 %g' % mix(0, 420, g), 'local '+fv(L), 'haze %s 2400 %s %g %s %g' % (fv(r), fv(m), mix(900, 620, g), fv(np.ones(3)*float(skyk(t))), .0), 'bounces %d' % bounces, 'denoise %g' % denoise, 'adapt %g' % adapt, 'filter .8']
    if aux: T.append('aux '+aux)
    T += [cam_text(t, float(shut(t))/360/spec.FPS).rstrip(), extra]; p = d+'/frame.txt'; open(p, 'w').write('\n'.join(T)+'\n'); return p
def mix(a, b, k): return a+(b-a)*k
def edge_density(t):
    """Soft scattering close to the lens. The volume behind it still moves.
    At the wall its far end once cleared in two frames. At Giza the top
    of the climb needs to meet the first Paris frame at the same white."""
    f = t * spec.FPS
    if 550 < f < 563:
        # A very short, thin layer remains near the lens as we accelerate.
        density = float(ss_(f, 550., 556.) * (1-ss_(f, 555., 563.))) * .43
        return density, spec.C['cloud']
    elif 660 < f <= 672:
        density = .20 * float(ss_(f, 660., 664.) * (1-ss_(f, 665., 668.)))
        density += float(ss_(f, 668., 672.))
        return density, WHITE
    return 0., WHITE

def cloud_edge(rgb, t):
    density, colour = edge_density(t)
    if not density: return rgb
    return rgb*(1-density) + np.asarray(colour, np.float32)*density

def finish(I, t, W, H, x0=0, y0=0):
    """Scene light to an 8 bit picture: exposure, faint lens falloff, film response, dither."""
    h, w, _ = I.shape; y, x = np.mgrid[y0:y0+h, x0:x0+w]; r2 = ((x+.5)/W*2-1)**2+(((y+.5)/H*2-1)*H/W)**2; v = 1-.075*r2; o = tone(I*float(expo(t))*v[..., None], (float(contr(t)), 1.18)); rng = np.random.default_rng(int(t*24)); return np.clip(cloud_edge(o*255, t)+rng.random(o.shape, np.float32), 0, 255).astype(np.uint8)
def trace(scene, files, threads=2):
    r = subprocess.run([BIN, scene]+files, env=dict(os.environ, WG_THREADS=str(threads)), capture_output=True, text=True); print(r.stdout+r.stderr, flush=True); r.check_returncode()
def extras(t, d):
    """Cloud sea with thin scraps over it, the cloud we come out of at the start, and the bank we climb into at the end, as extra lines for the tracer."""
    import clouds; o = []; c = CACHE+'/clouds'; os.makedirs(c, exist_ok=True); s = float(sun_e(t))
    def line(name, make):
        f = c+'/%s.txt' % name
        if not os.path.exists(f): l = make(); open(f, 'w').write(l)
        return open(f).read()
    if t < 27.0: k = ' %g %g %g .40 .52 .70' % (s*1.05, s*1.0, s*.93); o += [line('sea', lambda: clouds.build(c, sun_vec(25.2)))+k, line('veil', lambda: clouds.veil(c, sun_vec(25.2)))+k]
    if t > BANK[0]: k = float(ss_(t, *BANK)); o.append(line('bank', lambda: clouds.exit_bank(c, sun_vec(27.8)))+' %g %g %g 1.55 1.52 1.50 0 %g' % (s*1.02, s*.97, s*.90, -84*(1-k)))
    if t < 23.35: o.append('fog %.6g %.6g %.6g %.6g 12 92 0 1 %.4g 1' % ((.034+.022*float(ss_(t, 22.65, 22.85)))*(1-float(ss_(t, 22.80, 23.35))), *(untone(spec.C['cloud'])*1.12/float(expo(t))), 1-.4*float(ss_(t, 22.8, 23.3))))       # we come out of cloud: soft folds first, then it thins out evenly
    if t > MIST[0]: k = float(ss_(t, *MIST)); o.append('fog %.6g %.6g %.6g %.6g 9e6 9e7 0 0 %.4g 4.5' % (.0125*k**1.75, *(untone(WHITE)*1.27/float(expo(t))), 1.35-.55*float(ss_(t, 27.88, 28.02))))
    return '\n'.join(o)
MIST = (27.60, 27.95)                                                     # inside that cloud the view closes over six frames, with folds, never as a plain card
BANK = (27.52, 27.80)                                                     # the exit cloud swells while the climb begins
WHITE = (238, 233, 226)                                                    # mean colour of the cloud at the end (at the start it is spec.C['cloud'])
