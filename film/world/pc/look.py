"""Light, sky, haze, camera, clouds and film response from the way out of the Giza cloud (28.0 s) to the join into Las Vegas (34.1 s). Everything is a function of film time."""
import subprocess
from pcio import *
import path as P, spec
K, ss_ = P.K, spec.smooth
BIN = os.path.join(HERE, 'pc'); SKY = ASSETS+'/sky/'; _S = {}; CUT = 30.40                    # the Paris set gives way to the ocean behind a passing cloud (frame 730 is the first one at sea)
CUT2 = 31.36                                                                             # and the ocean to the canyon behind a second one (753 is the first in the canyon)
def light(t):
    """Film time that light, exposure and sky are read at. Over the sea the clock of the light runs slower: the sun touches the horizon for the whole passage"""
    return float(np.interp(t, [CUT, CUT2], [30.72, 30.93])) if CUT <= t < CUT2 else t
def frame_of(t): return ('paris', P.A_TOWER) if t < CUT else ('sea' if t < CUT2 else 'west', P.A_CANYON)
DUSK = 33.41                                                                             # from here on (frame 802) every curve is the one Las Vegas is matched to
def late(new, old): return lambda t: old(t) if t >= DUSK else new(t)
SK = {'wasteland_clouds': K(28,1, 30.55,1, 30.7,0, 34,0), 'industrial_sunset_02': K(28,0, 30.55,0, 30.7,1, 31.1,1, 31.45,0, 34,0), 'belfast_sunset': late(K(28,0, 31.1,0, 31.45,1, 32.2,1, 32.46,.86, 32.71,.60, 32.88,.375, 32.96,.30, 33.04,.265, 33.13,.205, 33.21,.15, 33.29,.075, 33.4,0), lambda t: 0.)}
JOIN = late(K(28,0, 32.2,0, 32.71,.06, 32.96,.25, 33.13,.50, 33.29,.84, 33.4,1), lambda t: 1.)                                                      # the plain dusk sky that Las Vegas starts with
def sky(n):
    """8K sky photograph (CC0), sun disc removed: sharp part up to 50 degrees, small full copy, brightness set to 1"""
    if n in _S: return _S[n]
    c = CACHE+'/sky_%s.npz' % n
    if not os.path.exists(c):
        import OpenEXR
        C = OpenEXR.File(SKY+n+'_puresky_8k.exr').channels(); k = list(C); a = C[k[0]].pixels if len(k) == 1 else np.stack([C[next(q for q in k if q.split('.')[-1] == w)].pixels for w in 'RGB'], -1); a = np.asarray(a, np.float32)[..., :3]; H, W, _ = a.shape; up = a[:H//2+20]; L = up[::4, ::4].sum(-1); j, i = np.unravel_index(L.argmax(), L.shape); j, i = j*4, i*4
        v, u = np.mgrid[0:H, 0:W].astype(np.float32); el = np.pi*(.5-(v+.5)/H); az = 2*np.pi*((u+.5)/W); e0, a0 = np.pi*(.5-(j+.5)/H), 2*np.pi*(i+.5)/W; ang = np.degrees(np.arccos(np.clip(np.sin(el)*np.sin(e0)+np.cos(el)*np.cos(e0)*np.cos(az-a0), -1, 1))); ring = np.median(a[(ang > 3) & (ang < 4) & (el > 0)], 0); a = np.where((ang < 4)[..., None], np.minimum(a, ring*7), a); import cv2; b_ = a[:H//2]; l_ = np.log(np.maximum(b_@np.array([.2126, .7152, .0722], np.float32), 1e-6)); d_ = cv2.morphologyEx(l_, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))-l_; q_ = (d_ > .10).astype(np.uint8); n_, lb_, st_, _ = cv2.connectedComponentsWithStats(q_); sm_ = np.isin(lb_, [i for i in range(1, n_) if st_[i, 4] < 260 and st_[i, 2] < 40 and st_[i, 3] < 40]); sm_ = cv2.dilate(sm_.astype(np.uint8), np.ones((5, 5), np.uint8)); fill_ = np.stack([cv2.morphologyEx(b_[..., i], cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)) for i in range(3)], -1); a[:H//2] = np.where(sm_[..., None] > 0, fill_, b_); print(n, 'specks taken out of the sky', int(sm_.sum()))                       # birds and the like
        lo = a.reshape(H//64, 64, W//64, 64, 3).mean((1, 3)); w = np.cos(np.linspace(np.pi/2, -np.pi/2, lo.shape[0]))[:lo.shape[0]//2]; m = float((lo[:len(w)].mean(1)@[.2126, .7152, .0722]*w).sum()/w.sum()); j0, j1 = int(H*40/180), int(H*92/180)
        np.savez(c, lo=(lo/m).astype(np.float32), hi=(a[j0:j1]/m).astype(np.float16), suna=(i+.5)/W*360-180, sune=np.degrees(e0), e1=90-180*j0/H, e0=90-180*j1/H)
    z = np.load(c); _S[n] = {k: z[k] for k in z}; return _S[n]
amb = K(28,.36, 30.5,.36, 30.75,.34, 31.1,.27, 31.6,.24, 32.6,.20, 33.0,.13, 33.4,.075, 34.3,.07)                                    # mean sky light
sun_e = K(28,7.6, 28.6,7.4, 30.3,6.8, 30.62,3.6, 30.9,2.7, 31.0,1.2, 31.02,0, 34.3,0); sun_c = P.KC(28,(255,214,168), 28.6,(255,200,146), 30.3,(255,192,134), 30.8,(255,150,84), 31,(255,120,60))
expo = K(28,1.30, 30.5,1.40, 30.8,1.45, 31.2,1.65, 31.7,2.45, 32.6,2.75, 33.1,2.8, 33.45,2.6, 34.3,2.6); contr = K(28,1.20, 29.4,1.18, 29.9,1.02, 30.3,1.05, 30.6,1.22, 31.5,1.36, 32.7,1.36, 33.4,1.2, 34.3,1.2)
shut = K(28,110, 28.45,60, 28.7,11, 29.2,11, 29.8,6.5, 30.2,6.5, 30.5,45, 30.66,40, 30.75,8, 31.2,9, 31.5,16, 31.9,12, 32.25,4.5, 33.25,4.5, 33.5,18, 34.3,18)
SHUTSEA = K(30.4,24, 30.6,12, 31.3,9)
dust = K(28,.7, 28.6,.80, 30.4,.80, 30.7,.75, 31.2,.5, 31.6,.75, 33,.8, 34.3,.8); blue = K(28,.8, 30.4,.8, 31.2,.9, 31.6,1.5, 34.3,1.5)       # one scene unit in the canyon stands for 3.6 m of real air
RAY = np.array([5.8, 13.5, 33.1])*1e-6
def sun_vec(t, M): return P.sundir(t)@M.T
def join_sky(el):
    """Match the Strip renderer's dusk gradient in display space first.
    The distant ridge is 2.2 degrees above the plateau horizon."""
    e = np.maximum(el + 2.2, 0)[..., None]
    g, m = np.exp(-e/2.35), np.exp(-(e/9.)**1.5)
    top, low, mid = map(np.asarray, (spec.C['dusk_top'], spec.C['dusk_low'], (70, 58, 78)))
    return lin((top*(1-m)+mid*m)*(1-g)+low*g)
LANDZ = 408.                                                                             # height of the plateau that makes the horizon at the end: the glow starts there, not at the hidden sea level
def join_light(el, t):
    e = np.r_[0, .5, 1, 1.6, 2.3, 3.2, 4.3, 5.7, 7.5, 10, 14, 20, 30, 50, 90.]; c = join_sky(e); c = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055)*255; q = np.array([untone(v, t) for v in c]); return np.stack([np.interp(np.maximum(el, 0), e, q[:, i]) for i in range(3)], -1)
skyw = late(K(28,1.0, 30.6,1.0, 30.9,.9, 31.4,.46, 32.6,.44, 33.2,.44, 33.4,1.0), lambda t: 1.); _envk = K(28,1, 31.2,1.0, 31.7,1.15, 32.7,1.25, 33.4,3.0, 33.55,2.2, 33.75,1.0, 33.95,.45, 34.3,.45); envk = late(K(28,1, 31.2,1.0, 31.7,1.15, 32.4,1.22, 32.71,1.6, 32.8,2.15, 32.88,2.8, 32.96,2.75, 33.13,2.6, 33.29,2.75, 33.41,float(_envk(33.41))), _envk)       # sky seen by the lens; strength of the sky as a lamp
fv = lambda v: ' '.join('%.7g' % q for q in np.ravel(v))
def frame_file(f, W, H, spp, out, d, crop=None, bounces=3, denoise=1., adapt=.012, seed=None, extra='', t=None, shutter=None):
    t = f/spec.FPS if t is None else t; nm, M = frame_of(t); o, Q, h = camera_rows(t, M); L = P.frame(t)@M.T; T0 = t; t = light(T0); se = float(P.sun_el(t)) if t == T0 else float(sky('industrial_sunset_02')['sune']); s = sun_vec(t, M) if t == T0 else P.sundir(T0, el=se-np.degrees(np.arccos(R/(R+h))), az=float(P.sun_az(t))-float(P.HD(T0)))@M.T; sl = L@s; glow = float(K(28,0, 31.0,0, 31.02,.75, 31.7,1, 32.6,.95, 33.15,.35, 33.5,0, 34.3,0)(t)); az = np.degrees(np.arctan2(sl[0], sl[1])); lo = hi = 0; off = 0.; e1, e0 = 50., -2.; W_ = 8192; c0, c1 = int(W_*(180-88)/360), int(W_*(180+88)/360)
    for n, k in SK.items():
        k = float(k(t))
        if k <= 0: continue
        Z = sky(n); off = abs(float(Z['sune'])-se); r = int(round((az-float(Z['suna']))/360*W_)); lo = lo+np.roll(Z['lo'], int(round(r/64)), 1)*k; hi = hi+np.roll(Z['hi'], r, 1)[:, c0:c1].astype(np.float32)*k; e1, e0 = float(Z['e1']), float(Z['e0'])
    k = float(JOIN(t)); a = float(amb(t)); nl = 128; ng = 64
    if k > 0:
        off_ = np.degrees(np.arccos(R/(R+h))-np.arccos(R/(R+max(h-LANDZ, 5.)))); J = join_light(np.linspace(90, -90, ng)-off_, t)[:, None]; hh = hi.shape[0] if np.ndim(hi) else 1024; Jh = join_light(np.linspace(e1, e0, hh)-off_, t)[:, None]/float(skyw(t)); g = 1.; lo = lo*a+np.broadcast_to(J, (ng, nl, 3))*g*k; hi = hi*a+np.broadcast_to(Jh, (hh, c1-c0, 3))*g*k; fd = .30*k*(1-float(ss_(t, 33.45, 33.62)))
        if fd > 0:                                                             # thin streaks of dusk cloud, gone before the join
            from gen import fbm; ee = np.linspace(e1, e0, hh)[::4]-off_; aa = np.linspace(-88, 88, c1-c0)[::8]; n_ = fbm(aa[None]/21+.6*fbm(aa[None]/40, ee[:, None]/9, 2, 5), ee[:, None]/1.7, 4, 77); n_ = np.repeat(np.repeat(n_, 4, 0), 8, 1)[:hh, :c1-c0]; ez = np.linspace(e1, e0, hh)[:, None]-off_; from scipy.ndimage import gaussian_filter; n_ = gaussian_filter(n_, (3, 6)); hi = hi*(1+(fd*n_*2.2*np.exp(-np.maximum(ez, 0)/11.)*ss_(ez, .3, 2.))[..., None]*np.array([1.2, .9, .7]))
        a = 1.
    lo = np.array(lo*a*np.array([1, 1, 1])*(1+(np.array([1.13, 1., .84])-1)*float(K(28,0, 30.6,0, 31.0,1, 31.4,.35, 32.9,.25, 33.3,.0, 34.3,.0)(t))), np.float32); lo[ng//2:] = lo[ng//2-1].mean(0)*.4; lo = np.array(lo*(1-.45*k)+(lo@np.array([.2126, .7152, .0722]))[..., None]*np.array([.52, .43, .42])*k, np.float32); np.save(d+'/env.npy', lo); from scipy.ndimage import gaussian_filter1d; hz = gaussian_filter1d(lo, float(K(28,4, 30.6,5, 31.4,26, 34.3,26)(t)), axis=1, mode='wrap')*float(K(28,1, 31,.9, 31.5,.62, 32.7,.60, 33.3,.7, 33.95,.40, 34.3,.40)(t)); hz = hz*(1+(np.array([1.05, .955, 1.02])-1)*float(1-ss_(t, 30.5, 31.0)))*(1+(np.array([1.04, .88, 1.14])-1)*float(K(28,0, 31.0,0, 31.5,1, 32.9,1, 33.5,.1, 34.3,0)(t))); hz = hz+(hz@np.array([.2126, .7152, .0722]))[..., None]*np.array([.42, .36, .40])*k-hz*.40*k; np.save(d+'/hz.npy', hz.astype(np.float32)); np.save(d+'/sky.npy', np.asarray(hi*a, np.float16)); skb = np.radians([c0/W_*360-180, c1/W_*360-180, e1, e0])
    r = RAY*float(blue(t))*2.2; m = np.array([1., 1.02, 1.06])*5.2e-5*float(dust(t)); sc = sun_c(t); sc = sc/sc.max()*float(sun_e(t)); real = s
    if glow > 0: H_ = float(P.HD(t)); s = P.sundir(t, el=20., az=-112-H_*.6)@M.T; sc = np.array([1.0, .60, .36])*2.2*glow       # the wide warm afterglow of the western sky, as in the approved light
    T = ['size %d %d' % (W, H)]+(['crop %d %d %d %d' % tuple(crop)] if crop else [])
    T += ['spp %d' % spp, 'seed %d' % (f if seed is None else seed), 'out '+out, 'tan %.7g' % np.tan(np.radians(float(spec.hfov(t)))/2), 'sun '+fv(s), 'sune '+fv(sc), 'sunsize %g' % (13. if glow > 0 else .27), 'env %s/env.npy 0 %g' % (d, float(envk(t))), 'hzenv %s/hz.npy' % d, 'sky %s/sky.npy %s %g' % (d, fv(skb), float(skyw(t))), 'dip %.7g' % np.arccos(R/(R+h)), 'local '+fv(L), 'haze %s 2400 %s %g 1 1 1 0' % (fv(r), fv(m), 700), 'bounces %d' % bounces, 'denoise %g' % denoise, 'adapt %g' % adapt, 'filter .8']
    seen = 1-float(ss_(off, 1.6, 3.0)) if t < 30.4 else 1.                                # the photograph shows its own veiled sun: ours is drawn only where both agree
    if se > -1 and glow == 0 and seen > .01: T.append('disc %s .27 %.3g' % (fv(seen*sun_c(t)/sun_c(t).max()*np.array([1, .9, .72])*float(K(28,16, 30.4,14, 30.9,7, 31.05,5)(t))), 1-.30*float(1-ss_(se, 0, 4))))
    if nm == 'sea': T.append('seasun %g' % max(se, .4))
    sh = ((float(shut(t)) if t == T0 else float(SHUTSEA(T0))) if shutter is None else shutter)/360/spec.FPS; T += [cam_text(T0, sh, M), extra]; p = d+'/frame.txt'; open(p, 'w').write('\n'.join(T)+'\n'); return p
def tone(x, look=(1.20, 1.16)):
    """AgX style film response (public formula), the same as ../wg/look.py"""
    x = np.asarray(x, np.float32); A = np.array([[.842479062253094,.0423282422610123,.0423756549057051],[.0784335999999992,.878468636469772,.0784336],[.0792237451477643,.0791661274605434,.879142973793104]], np.float32); v = np.maximum(x@A, 1e-10); v = np.clip((np.log2(v)+12.47393)/(4.026069+12.47393), 0, 1); v2 = v*v; v4 = v2*v2; v = 15.5*v4*v2-40.14*v4*v+31.96*v4-6.868*v2*v+.4298*v2+.1191*v-.00232; l = v@np.array([.2126,.7152,.0722], np.float32); v = np.maximum(v, 0)**look[0]; v = l[..., None]+look[1]*(v-l[..., None])
    B = np.array([[1.19687900512017,-.0528968517574562,-.0529716355144438],[-.0980208811401368,1.15190312990417,-.0980434501171241],[-.0990297440797205,-.0989611768448433,1.15107367264116]], np.float32); v = np.clip(v@B, 0, 1)**2.2; return np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)
def finish(I, t, W, H, x0=0, y0=0):
    n_ = int(round(t*24)); I = bank(np.asarray(I, np.float32), t) if I.shape[:2] == (H, W) else I; t = light(t); h, w, _ = I.shape; y, x = np.mgrid[y0:y0+h, x0:x0+w]; r2 = ((x+.5)/W*2-1)**2+(((y+.5)/H*2-1)*H/W)**2; m = np.minimum(I, 1.5).mean((0, 1)) if h == H else np.float32(.25); o = tone((I+.012*m)*float(expo(t))*(1-.075*r2)[..., None], (float(contr(t)), 1.16)); return np.clip(o*255+np.random.default_rng(n_).random(o.shape, np.float32), 0, 255).astype(np.uint8)
def trace(scene, files, threads=4, quiet=False):
    r = subprocess.run([BIN, scene]+files, env=dict(os.environ, WG_THREADS=str(threads)), capture_output=True, text=True); quiet or print(r.stdout+r.stderr, flush=True); r.check_returncode()

WHITE = (238, 233, 226); IN = (28.0, 28.75)                                             # the plain cloud colour the Giza part ends on (../wg/look.py)
def untone(rgb, t):
    """scene light that the film response turns into this 8 bit colour"""
    from scipy.optimize import least_squares
    c = np.asarray(rgb, float)/255; r = least_squares(lambda q: tone(np.exp(q)[None].astype(np.float64), (float(contr(t)), 1.16))[0]-c, np.log([.8, .8, .8]), diff_step=.01); return np.exp(r.x)/float(expo(t))
FOG = K(28,.03, 28.042,.004, 28.084,.0004, 28.125,0, 34.3,0)      # density per metre, on the way out of the Giza cloud
def low_sun():
    """Sun for the light inside the clouds: a few degrees up, as the eye expects; on the small stand-in globe it would come from below"""
    v = sun_vec(30.8, P.A_CANYON); v = np.array([v[0], v[1], 0.])/np.hypot(v[0], v[1]); return np.array([v[0], v[1], .045])
def extras(t, d):
    """The cloud at both seams and the cloud banks over the sea, as extra lines for the tracer"""
    import clouds; o = []; c = CACHE+'/clouds'; os.makedirs(c, exist_ok=True); g = float(FOG(t))
    if CUT <= t < 31.6:
        nm = 'sea2' if t < CUT2 else 'low'; t = light(t); f = c+'/%s.txt' % nm
        if not os.path.exists(f): l = (clouds.build_sea if nm == 'sea2' else clouds.build)(c, low_sun()); open(f, 'w').write(l)
        l = open(f).read(); q = l.split(); q[1] = c+'/%s_d.npy' % nm; q[2] = c+'/%s_o.npy' % nm; s = float(K(30.6,9.0, 30.9,7.0, 31.1,2.6, 31.3,.9, 31.6,.5)(t)); a = float(amb(t)); col = P.KC(30.6,(255,190,128), 30.9,(255,150,92), 31.1,(255,120,92), 31.6,(240,110,110))(t); o.append(' '.join(q)+' %g %g %g %g %g %g 0' % (*(col*s), a*1.02, a*1.04, a*1.30))
    if g > 1e-5: w = untone(WHITE, t); o.append('fog %.6g %.6g %.6g %.6g 1e6 2e6 0 0' % (g, *w))
    return '\n'.join(o)
# The two clouds that hide the changes of set. The camera covers over 300 m from one picture to the next, so a cloud standing in the world could keep no shape: it would only flash.
# These two move with the picture (outward from the point of flight, turning with the horizon), open and close over about six pictures and take their brightness from what lies behind.
BANKS = [dict(f0=723.5, f1=729.5, f2=737., seed=31, lit=(206, 194, 180), dark=(126, 130, 140), mean=K(723,152, 726,150, 729.5,146, 737,148)), dict(f0=746.5, f1=752.5, f2=759.5, seed=57, lit=(196, 160, 146), dark=(104, 96, 112), mean=K(746,132, 752.5,121, 759.5,112))]
def _noise(x, y, z, s):
    """Billows of three sizes with fine edges, 0 to about 1"""
    from gen import fbm; from clouds import billows; wx = .16*fbm(x*1.3, y*1.3, 3, s+1); wy = .16*fbm(x*1.3+7, y*1.3, 3, s+2); return billows(x+wx, y+wy, z, s)+.22*fbm(x*2.2, y*2.2, 5, s+3)
def _norm(b):
    """Mean and spread of the noise on one fixed piece of it, so that a frame looks the same whichever frames were rendered before it, and at any size"""
    if 'norm' not in b: Y, X = np.mgrid[-.7:.7:270j, -1.1:1.1:480j]; n = _noise(X, Y, 0., b['seed']); b['norm'] = float(n.mean()), float(n.std())
    return b['norm']
def bank(I, t):
    """Lays the cloud over the picture in scene light, before the film response: mixed afterwards, the bright sun behind it would break into colours"""
    f = t*spec.FPS; b = next((b for b in BANKS if b['f0'] < f < b['f2']), None)
    if b is None: return I
    import cv2; H, W, _ = I.shape; w = min(W, 1920); h = int(round(w*H/W)); M = frame_of(t)[1]; tn = np.tan(np.radians(float(spec.hfov(t)))/2); c0, Q, _ = camera_rows(t, M); c1, _, _ = camera_rows(t+.01, M); v = Q@(c1-c0); v = v/np.linalg.norm(v); up = Q@(P.frame(t)@M.T)[2]; ro = np.arctan2(up[0], up[1]); z = -v[2] if v[2] < -.2 else .2; cx, cy = np.clip([v[0]/z/tn, v[1]/z/tn], -1.2, 1.2)
    y, x = np.mgrid[0:h, 0:w]; x = ((x+.5)/w*2-1)-cx; y = -(((y+.5)/h*2-1)*h/w)-cy; k = np.exp(-.075*(f-b['f1'])); c, s = np.cos(ro), np.sin(ro); X = (x*c-y*s)*k; Y = (x*s+y*c)*k*1.25; zz = .05*(f-b['f1']); n = _noise(X, Y, zz, b['seed']); m, sd = _norm(b); q = .5+.5*np.tanh((n-m)/sd*.62)
    dk = 0.                                                                    # how much cloud lies towards the light, upper left
    for i, e in enumerate((.04, .09, .17)): dk = dk+(_noise(X-.7*e, Y+.7*e, zz, b['seed'])-m)/sd/3
    e = (f-b['f0'])/(b['f1']-b['f0']) if f < b['f1'] else (b['f2']-f)/(b['f2']-b['f1']); a = ss_(q-1+e*1.8, 0, .8); lt = np.clip(.5-.20*(dk-.5*(n-m)/sd), 0, 1); lt = cv2.GaussianBlur(lt.astype(np.float32), (0, 0), w*.004)[..., None]; C = np.array(b['dark'], float)*(1-lt)+np.array(b['lit'], float)*lt
    q = light(t); X_, ct = float(expo(q)), (float(contr(q)), 1.16); w2, h2 = w//2, h//2; bl = tone(cv2.resize(I, (w2, h2), interpolation=cv2.INTER_AREA)*X_, ct)*255; bl = cv2.GaussianBlur(bl.astype(np.float32), (0, 0), w2*.14).mean(-1, keepdims=True)
    C = cv2.resize(C.astype(np.float32), (w2, h2), interpolation=cv2.INTER_AREA); C = C*(float(b['mean'](f))/C.mean())+.35*(bl-bl.mean()); G = lin(np.clip(C, 4, 250)).astype(np.float32); L = G.copy()
    for _ in range(9): L = L*np.clip(G/np.maximum(lin(tone(L, ct)*255), 1e-4), .25, 4)                                                    # scene light that the film response turns into these colours
    a = cv2.resize(a.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); a = np.clip(a, 0, 1)[..., None]; k = np.clip(a*2, 0, 1)
    b_ = cv2.resize(np.minimum(I, 1.6), (w2, h2), interpolation=cv2.INTER_AREA); b_ = cv2.resize(cv2.GaussianBlur(b_, (0, 0), w2*.022), (W, H), interpolation=cv2.INTER_CUBIC); I = I*(1-k)+b_*k                 # cloud scatters what lies behind it
    return I*(1-a)+cv2.resize((L/X_).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)*a
def veil(o, t):
    # The far skyline saw kilometres of fog vanish in a single shutter.
    # Let the volume clear while the camera is still in the near cloud.
    # Its last thin folds open outwards at the same speed as the climb.
    if t >= IN[1]: return o
    h, w = o.shape[:2]
    u = (t - IN[0]) / (IN[1] - IN[0])
    y, x = np.ogrid[-.5:.5:h*1j, -.5:.5:w*1j]
    scale = 1.0 / (1 + 1.35*u)
    wisps = np.sin(11*x*scale + 2*y - u) * np.cos(9*y*scale - 2.6*x + u)
    v = np.clip(u + .18*u*(1-u)*wisps, 0., 1.)
    clear = (v*v*(3 - 2*v))[..., None]
    return np.clip(np.array(WHITE) + (o.astype(np.float32) - WHITE)*clear + .5, 0, 255).astype(np.uint8)
