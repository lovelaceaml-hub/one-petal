"""Paints the wear on the walls and the parking lot at true positions, and the plaster relief. python maps.py -> cache/*.png"""
import numpy as np, cv2, math, os, sys
from geo import *
from front import WIN, WWIN, WDOOR, EDOOR, EWIN, PWIN
rs = np.random.default_rng
def noise(h, w, px, seed, py=None):
    """Smooth random field, features about px pixels wide, mean 0, spread 1."""
    py = py or px; r = rs(abs(int(seed))).normal(size=(int(h/py)+4, int(w/px)+4)).astype('f4'); o = cv2.resize(r, (int((r.shape[1])*px), int((r.shape[0])*py)), interpolation=cv2.INTER_CUBIC)[int(py):int(py)+h, int(px):int(px)+w]; return (o-o.mean())/o.std()
def fbm(h, w, px, seed, n=5, g=.55, py=None): return sum(g**i*noise(h, w, max(px/2**i, 1.01), seed+i*17, max((py or px)/2**i, 1.01)) for i in range(n))/math.sqrt(sum(g**(2*i) for i in range(n)))
def ss(x, a, b): x = np.clip((x-a)/(b-a), 0, 1); return x*x*(3-2*x)
def save(n, a, bits=8): cv2.imwrite(CACHE+n+'.png', (np.clip(a, 0, 1)*(255 if bits == 8 else 65535)+.5).astype('u1' if bits == 8 else 'u2')[..., ::-1] if a.ndim == 3 else (np.clip(a, 0, 1)*(255 if bits == 8 else 65535)+.5).astype('u1' if bits == 8 else 'u2')); print(n, a.shape, flush=True)
# ---------------------------------------------------------------- plaster relief, tileable
def drag(n, seed, N=46000):
    """Skip trowelled plaster: a lace of short raised dabs, 1 to 6 cm long, laid closely along the sweep of the arm, thicker in some patches, over a sandy ground."""
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))); r = rs(seed)
    def low(s_): q = np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n)))*np.exp(-(f*s_)**2))); return (q/q.std()).astype('f4')
    th = .42*low(420)+.45*low(120)+.35*low(40)-.30; dens = .5+.5*np.tanh(low(150)*.7+.55*low(50)); nz = low(8); fine = low(3.2); gr = low(1.9); o = np.zeros((n, n), 'f4'); R = 30; V, U = np.mgrid[-R:R+1, -R:R+1].astype('f4'); k = 0
    while k < N:
        x, y = r.integers(0, n, 2)
        if r.random() > .30+.70*dens[y, x]: continue
        k += 1; L = min(2.6+r.gamma(1.7, 2.6), 22.); W = r.uniform(1.6, 3.4)*(1+.30*min(L/12, 1.4)); a = th[y, x]+r.normal(0, .60)+(1.4 if r.random() < .10 else 0); c, s_ = math.cos(a), math.sin(a); q = min(int(L+8), R); sl = slice(R-q, R+q+1); u, v = U[sl, sl], V[sl, sl]; iy, ix = np.arange(y-q, y+q+1) % n, np.arange(x-q, x+q+1) % n; ij = np.ix_(iy, ix)
        p = c*u+s_*v+1.8*nz[ij]; t = -s_*u+c*v+r.normal(0, .010)*(c*u+s_*v)**2+1.5*nz[ij]; w = W*np.sqrt(np.clip(1-(p/L)**2, 0, 1)); d = np.clip((t+w)/np.maximum(2*w, .5), 0, 1); h = np.clip(d/.38, 0, 1)**.8*np.clip((1-d)/.62, 0, 1)**.7*(w > .4)*np.minimum(w/2.2, 1); o[ij] = np.maximum(o[ij], h*r.uniform(.40, 1.)*(1+.16*fine[ij]))
    o = cv2.GaussianBlur(np.pad(o, 8, mode='wrap'), (0, 0), .7)[8:-8, 8:-8]; return o+.050*fine+.030*gr+.045*low(14)+.05*dens
def relief():
    h = drag(2048, 5); h = (h-np.percentile(h, .1))/(np.percentile(h, 99.9)-np.percentile(h, .1)); save('plaster_drag', h, 16)
def crack(im, x0, y0, ang, L, w, rng, jit=.35, branch=.10, step=14, fade=True, depth=0, stop=False):
    """A wandering crack drawn with varying width, in pixels. stop: it ends where it meets an older crack."""
    x, y, a = x0, y0, ang; n = int(L/step); al = 0.; H_, W_ = im.shape[:2]
    for i in range(n):
        al = .82*al+rng.normal(0, jit); a2 = ang+al*.55; s = step*rng.uniform(.5, 1.5); X, Y = x+s*math.cos(a2), y+s*math.sin(a2); hit = False
        if stop and i > 4 and 2 < Y < H_-3 and 2 < X < W_-3 and im[int(Y)-2:int(Y)+3, int(X)-2:int(X)+3].max() > .3: hit = True
        f = min(1, 3*(1-i/n)) if fade else 1.; ww = max(.35, w*rng.uniform(.45, 1.35)*f); t = max(1, int(round(ww))); v = float(np.clip(ww, .3, 1)) if ww < 1 else 1.
        cv2.line(im, (int(x*16), int(y*16)), (int(X*16), int(Y*16)), v, t, cv2.LINE_AA, 4); x, y = X, Y
        if hit or not (-50 < x < W_+50 and -50 < y < H_+50): return
        if depth < 3 and rng.random() < branch: crack(im, x, y, a2+rng.choice([-1, 1])*rng.uniform(.5, 1.5), L*rng.uniform(.12, .5), w*.7, rng, jit, branch*.6, step, True, depth+1, stop)
# ---------------------------------------------------------------- the long wall
TONE = .42       # the wall is one even coat: measured on the photograph its slow changes of tone stay near one percent
def wall_map():
    m = .005; x0, x1, z1 = XW-.05, XE+.05, 6.66; w, h = int((x1-x0)/m), int((z1+.3)/m); X = (x0+(np.arange(w)+.5)*m)[None].astype('f4'); Z = (z1-(np.arange(h)+.5)*m)[:, None].astype('f4'); rng = rs(21)
    P = lambda x, z: ((x-x0)/m, (z1-z)/m)
    d = 1+.035*fbm(h, w, 260, 1)+.022*fbm(h, w, 30, 2)+.02*noise(h, w, 900, 3); st = np.zeros((h, w), 'f4'); cr = np.zeros((h, w), 'f4')
    # rain streaks from the coping
    for px, am, L, sd in ((22, .055, .55, 4), (7, .040, .30, 5), (70, .05, 1.3, 6)):
        s = np.maximum(noise(1, w, px, sd)[0]-.2, 0); ln = L*(1+.5*np.tanh(noise(1, w, px*1.7, sd+40)[0])); sway = noise(h, w, 200, sd+60, 300)*2.2; gx = np.clip(np.arange(w)[None]+sway, 0, w-1).astype(int); f = s[gx]*np.exp(-(H-Z)/np.maximum(ln[gx], .05)); d -= am*f; st += .30*f*am/.055*.3
    # splash and dust along the foot of the wall
    b = Z-.17; hh = .16+.07*noise(1, w, 90, 8)+.03*noise(1, w, 12, 9); f = np.exp(-np.maximum(b, 0)/np.maximum(hh, .05)); d -= .13*f*(1+.3*fbm(h, w, 14, 10)); st += .34*f
    # runs under fittings and openings
    for x, z, wd, L, am in ((-10.26, 4.03, .40, .9, .10), (-6.24, 5.02, .40, .8, .11), (15.94, 4.9, .4, .9, .1), (18.03, 3.88, .4, .9, .1), (-17.2, 4.6, .06, .6, .12), (-7.19, 5.44, .10, .5, .06), (-16.965, 5.43, .1, .6, .06), (-16.98, 2.44, .1, .5, .06), (PWIN[0]+.02, PWIN[2]-.5, .05, .2, .08), (WWIN[0]+.02, .95, .05, .7, .10), (-9.89, .47, .06, .25, .06), (25.2, .34, .06, .3, .08)):
        g = np.exp(-((X-x)/wd*2)**2*.7)*(.55+.45*np.clip(noise(1, w, 6, int(abs(x*31)))[0][None], -1, 1.4)); f = g*np.exp(-np.maximum(z-Z, 0)/L)*(Z < z); d -= am*f; st += .5*f*am/.1*.5
    # faint lift lines, block courses telegraphing through, control joints
    for z, a in ((4.57, .8), (5.18, .8), (3.96, .28), (3.35, .30), (2.74, .24), (1.52, .22), (5.79, .3)):
        y = (z1-z)/m+1.1*noise(1, w, 160, int(z*100))[0]; k = np.clip(noise(1, w, 300, int(z*100)+1)[0]*.5+.6, 0, 1)*a; yy = np.arange(h)[:, None]; g = np.exp(-((yy-y[None])/1.1)**2)*k[None]; cr = np.maximum(cr, g*.40); d -= .05*g
    for x in (-9.0, -1.2+3.0, 9.55, 17.1): xx = (x-x0)/m; g = np.exp(-((np.arange(w)[None]-xx-.8*noise(h, 1, 60, int(abs(x)*10)))/1.3)**2); cr = np.maximum(cr, .5*g); d -= .06*g
    c = np.zeros((h, w), 'f4')
    for x, z, a, L in ((WWIN[0], WWIN[3], 2.25+math.pi, 1.3), (WDOOR[1], WDOOR[3], -.95, 1.1), (WWIN[0], WWIN[2], 2.3, .7), (PWIN[1], PWIN[3], -.8, .8), (EDOOR[0], EDOOR[3], -2.2, .9), (-13., 6.6, 1.5, 1.6), (-4.6, 6.6, 1.65, 1.0), (5.2, 6.6, 1.5, 1.4), (12.4, 6.6, 1.6, 1.9), (-11.5, .17, -1.5, .9), (11., .1, -1.6, 1.3), (22.5, 6.6, 1.55, 1.3)): u, v = P(x, z); crack(c, u, v, a, L/m, .8, rng, .30, .05, 9)
    for _ in range(26): crack(c, rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.3), rng.uniform(.2, .8)/m, .5, rng, .5, .10, 7)
    # patched and repainted areas
    for x, z, a, b_, t in ((-15.79, 5.75, .95, .30, .02), (-8.4, 3.4, .8, .5, -.02), (5.4, 5.6, 1.2, .5, .025), (-12.0, 5.0, .7, .9, .018), (13.2, 2.4, 1.0, .7, -.02), (-5.2, 1.3, .6, .5, .02)): e = np.maximum(np.abs(X-x)/a, np.abs(Z-z)/b_)+.04*fbm(h, w, 40, int(abs(x)*7)); d += t*(1-ss(e, .93, 1.04))
    d -= .16*np.clip(c, 0, 1); d = 1+(d-1)*TONE; save('wall_map', np.stack([d*.5, np.clip(cr+c*.9, 0, 1), np.clip(st*.5, 0, 1)], -1).astype('f4')); np.save(CACHE+'wall_ext.npy', np.array([x0, x1, -.3, z1]))
def tower_map():
    m = .0025; x0, x1, z0, z1 = -8.4, 8.4, 0., 5.4; w, h = int((x1-x0)/m), int((z1-z0)/m); X = (x0+(np.arange(w)+.5)*m)[None].astype('f4'); Z = (z1-(np.arange(h)+.5)*m)[:, None].astype('f4'); rng = rs(33); P = lambda x, z: ((x-x0)/m, (z1-z)/m)
    d = 1+.03*fbm(h, w, 340, 1)+.020*fbm(h, w, 50, 2)+.012*noise(h, w, 9, 3); st = np.zeros((h, w), 'f4'); c = np.zeros((h, w), 'f4'); inT = (np.abs(X) < 3.72)
    # dark runs under the tile eave on the upper band, and thinner runs from each band edge
    for ztop, zbot, sc, reg in ((5.19, 4.53, 1.25, np.abs(X) < 3.72), (4.54, 3.24, .62, np.abs(X) < 3.58), (3.25, .0, .45, np.abs(X) < 3.6), (3.08, 2.2, .7, (np.abs(X) > 3.6)), (2.29, 1.09, .5, np.abs(X) > 2.7), (1.09, .1, .75, (np.abs(X) > 2.7))):
        for px, am, L, sd in ((40, .060, .30, 4), (13, .045, .18, 5), (150, .050, .5, 6)):
            s = np.maximum(noise(1, w, px, sd+int(ztop*50))[0]-.1, 0); ln = L*(1+.6*np.tanh(noise(1, w, px*1.6, sd+90)[0])); sway = noise(h, w, 260, sd+60, 400)*3; gx = np.clip(np.arange(w)[None]+sway, 0, w-1).astype(int); f = s[gx]*np.exp(-(ztop-Z)/np.maximum(ln[gx], .03))*(Z < ztop)*(Z > zbot)*reg; d -= sc*am*f; st += .28*sc*f*am/.05*.5
        g = np.exp(-np.maximum(ztop-.0-Z, 0)/.028)*(Z < ztop)*(Z > zbot)*reg*(.75+.25*noise(1, w, 60, int(ztop*99))[0][None]); st += .62*g; d -= .035*g      # the tan line tucked under every edge
    f = np.exp(-np.maximum(Z-.10, 0)/(.11+.045*noise(1, w, 120, 8)+.02*noise(1, w, 25, 9)).clip(.04)); d -= .15*f*(1+.35*fbm(h, w, 20, 10)); st += .42*f
    for x, z, wd, L, am in ((-3.24, .33, .05, .16, .12), (2.28, 3.62, .10, .3, .05), (WIN[0]+.01, .905, .05, .4, .07), (WIN[1]-.01, .905, .05, .45, .07), (-3.055, 3.49, .30, .20, .05), (3.055, 3.49, .30, .24, .05)): g = np.exp(-((X-x)/wd*2)**2*.7)*(.6+.4*np.clip(noise(1, w, 10, int(abs(x*31)))[0][None], -1, 1.4)); f = g*np.exp(-np.maximum(z-Z, 0)/L)*(Z < z); d -= am*f; st += .5*f*am/.1*.5
    # the smoother cleared patch behind the emblem, old sign ghosts, patched holes
    e = np.hypot((X-.05)/.47, (Z-4.86)/.34)+.05*fbm(h, w, 60, 70); g = 1-ss(e, .8, 1.05); sm = g*(np.abs(X) < 3.7); d += .028*g
    for _ in range(12): x, z = rng.uniform(-3.3, 3.3), rng.uniform(3.35, 4.45); u, v = P(x, z); cv2.circle(c, (int(u), int(v)), int(rng.uniform(1, 2.2)), .5, -1, cv2.LINE_AA)
    e = np.maximum(np.abs(X)/1.95, np.abs(Z-3.80)/.46)+.03*fbm(h, w, 50, 71); d += .010*(1-ss(e, .96, 1.02))
    for x, z, a, L in ((WIN[0], WIN[3], -2.3, .75), (WIN[1], WIN[3], -.85, .6), (WIN[1], .45, .8, .4), (-3.6, 2.29, -.5, .5), (3.6, 2.29, -2.6, .5), (0.6, 3.25, 1.4, .7), (-1.1, 4.54, 1.6, .55), (2.2, 5.18, 1.5, .5), (-2.7, 5.18, 1.7, .6)): u, v = P(x, z); crack(c, u, v, a, L/m, .75, rng, .3, .05, 9)
    for _ in range(22): crack(c, rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.3), rng.uniform(.12, .5)/m, .5, rng, .5, .10, 7)
    d -= .13*np.clip(c, 0, 1); d = 1+(d-1)*TONE; save('tower_map', np.stack([d*.5, np.clip(c*.8+.0*sm, 0, 1), np.clip(st*.6, 0, 1)], -1).astype('f4')); save('tower_smooth', cv2.resize(sm.astype('f4'), (w//4, h//4), interpolation=cv2.INTER_AREA)); np.save(CACHE+'tower_ext.npy', np.array([x0, x1, z0, z1]))
# ---------------------------------------------------------------- the lot in front
LX0, LX1, LD0, LD1, LM = -22., 22., 2.4, 30.4, .005
STOPS = [(-11.05, 0), (-8.10, 0), (-2.42, 0), (.03, 0), (2.48, 0), (7.45, 0), (11.55, 1), (16.0, 1)]        # centre x, 1 = blue
STALLS = [-17.6, -15.07, -12.40, -9.62, -2.43, 0., 2.52, 8.75, 10.2, 12.9, 14.6, 17.3]
def lot_map():
    m = LM; w, h = int((LX1-LX0)/m), int((LD1-LD0)/m); rng = rs(77); P = lambda x, d: ((x-LX0)/m, (d-LD0)/m); X = (LX0+(np.arange(w)+.5)*m)[None].astype('f4'); D = (LD0+(np.arange(h)+.5)*m)[:, None].astype('f4')
    pt = np.zeros((h, w), 'f4'); bl = np.zeros((h, w), 'f4')
    def bar(im, a, b, wd=.102, v=1.):
        a, b = np.array(a, float), np.array(b, float); t = (b-a)/np.linalg.norm(b-a); n = np.array([-t[1], t[0]])*wd/2; q = np.array([P(*p) for p in (a+n, b+n, b-n, a-n)]); cv2.fillPoly(im, [np.round(q*16).astype(np.int32)], v, cv2.LINE_AA, 4)
    for x in STALLS: bar(pt, (x+rng.normal(0, .01), 3.02 if abs(x) < 3 else 2.75), (x+rng.normal(0, .015), 8.15+rng.normal(0, .03)))
    for s, a, b in ((-1, -6.42, -4.88), (1, 4.72, 6.22)):
        bar(pt, (a, 2.70), (a, 8.15)); bar(pt, (b, 2.70), (b, 8.15)); bar(pt, (a-.05, 8.12), (b+.05, 8.12))
        for k in range(4): d0 = 2.72+k*1.46; p, q = ((b, d0), (a, min(d0+1.62, 8.1))); bar(pt, p if s < 0 else (a, d0), q if s < 0 else (b, min(d0+1.62, 8.1)))
    for a, b in ((8.75, 10.2), (12.9, 14.6)):
        for k in range(5): d0 = 2.8+k*1.1; bar(bl, (a, d0), (b, d0+1.0))
    # second row across the drive aisle
    for k in range(10): x = -9.3+2.72*k; bar(pt, (x, 17.515), (x, 23.115)); bar(pt, (x, 23.115), (x, 28.715))      # the same places as in site_.stall_rows()
    ck = np.zeros((h, w), 'f4')
    # seams of the paving pulls: long, nearly straight, opened by years of heat
    for x, a, W_ in ((-13.4, .010, 2.4), (-9.8, -.006, 2.0), (-5.9, .012, 2.6), (-1.05, -.012, 2.4), (2.75, .009, 2.0), (6.7, -.010, 2.6), (10.6, .004, 2.2), (15.1, -.01, 2.2)): u, v = P(x, LD0); crack(ck, u, v, math.pi/2+a, (LD1-LD0)/m*1.02, W_, rng, .16, .035, 16, False)
    for d, a, W_ in ((5.3, .02, 1.6), (9.1, -.012, 2.6), (13.6, .010, 2.2), (17.9, -.006, 2.4), (24.6, .01, 2.2)): u, v = P(LX0, d); crack(ck, u, v, a, (LX1-LX0)/m*1.02, W_, rng, .20, .05, 16, False)
    for k in range(64):                                                                                                                                                                      # a network: each new crack runs until it meets an older one
        x, y, a, W_ = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.3), rng.uniform(.8, 2.0)*(1.2 if k < 20 else .8)
        for q in (a, a+math.pi+rng.normal(0, .3)): crack(ck, x, y, q, rng.uniform(1.5, 6)/m*(1 if k < 30 else .4), W_, rng, .62, .05, 12, True, 0, True)
    for x, d, r in ((-1.0, 6.5, 1.1), (3.4, 10.5, 1.4), (-6.5, 11.0, 1.2), (8.5, 7.5, 1.0), (.8, 17.0, 1.3), (-3.6, 20.4, .9)):                                                              # alligator cracking
        for _ in range(26): a = rng.uniform(0, 6.3); q = r*math.sqrt(rng.random()); u, v = P(x+q*math.cos(a), d+q*math.sin(a)); crack(ck, u, v, rng.uniform(0, 6.3), rng.uniform(.15, .5)/m, 1.1, rng, .6, .10, 9, True, 0, True)
    big = cv2.GaussianBlur(ck, (0, 0), 2.6); ck2 = np.clip(ck, 0, 1)
    # tone: patchy oxidised binder, wheel paths, oil, tar, gum, drag marks. In the aerial photograph the open aisle varies by 6.6 percent from metre to metre
    t = 1+.060*fbm(h, w, 420, 1)+.042*fbm(h, w, 70, 2)+.032*noise(h, w, 1300, 3); br = np.zeros((h, w), 'f4')
    for x in STALLS[:-1]:
        for sx in (-.78, .78): cx = x+1.3+sx; t -= .05*np.exp(-((X-cx-.06*noise(h, 1, 300, int(abs(x*9))))/.16)**2)*ss(D, 3., 4.)*(1-ss(D, 8, 11))
    t -= .06*np.exp(-((D-12.6)/1.1)**2)+.06*np.exp(-((D-14.6)/1.0)**2)
    def blot(x, d, a, b, am, sd, soft=.35, brown=0.): e = np.hypot((X-x)/a, (D-d)/b)+.30*fbm(h, w, 60, sd, 5, .6); f = (1-ss(e, 1-soft, 1+soft))*am; return f, brown*f
    for i, (x, d, a, b, am, bw) in enumerate(((-8.3, 5.4, .62, .52, .34, .2), (-8.1, 6.4, .55, .30, .22, .6), (-1.25, 4.9, .42, .36, .36, 0), (1.35, 4.75, .50, .30, .33, 0), (1.2, 6.2, .28, .24, .25, 0), (-1.4, 6.6, .30, .20, .28, 0), (4.0, 5.1, .30, .26, .22, 0), (7.4, 5.0, .55, .42, .34, 0), (-11.0, 5.0, .6, .45, .30, 0), (-13.8, 5.2, .5, .4, .25, 0), (11.6, 5., .5, .4, .25, 0), (3.1, 14., .25, .2, .2, 0), (-2.6, 9.6, .22, .16, .25, 0), (.55, 11.8, .30, .16, .25, 0), (-5.4, 13., .8, .4, .10, .4), (6., 19., .6, .5, .2, 0), (-9., 19.5, .6, .5, .2, 0))):
        f, b_ = blot(x, d, a, b, am, 100+i*7); t -= f; br += b_
    dots = np.zeros((h, w), 'f4')
    for _ in range(900): u, v = rng.uniform(0, w), rng.uniform(0, h); r = abs(rng.normal(0, 1))*2.2+1.2; cv2.ellipse(dots, (int(u*16), int(v*16)), (int(r*16*rng.uniform(.8, 1.5)), int(r*16)), rng.uniform(0, 180), 0, 360, float(rng.uniform(.4, 1)), -1, cv2.LINE_AA, 4)
    for _ in range(26):                                                                                                                                                                       # drips in a line under parked cars
        x, d = rng.uniform(-14, 14), rng.uniform(3.8, 7.5)
        for _ in range(rng.integers(4, 16)): u, v = P(x+rng.normal(0, .10), d+rng.normal(0, .16)); cv2.circle(dots, (int(u), int(v)), int(rng.uniform(1, 5)), float(rng.uniform(.3, .9)), -1, cv2.LINE_AA)
    t -= .42*cv2.GaussianBlur(dots, (0, 0), .8)
    # tyre marks: pairs of soft dark arcs from cars backing out
    tm = np.zeros((h, w), 'f4')
    for x, sg, R in ((-1.2, 1, 6.2), (1.3, -1, 6.0), (6.8, 1, 5.6), (-8.2, 1, 6.4), (-11., -1, 6.2), (3.9, 1, 7.5)):
        for off in (-.75, .75): r = R+off*sg; a = np.linspace(0, 1.25, 60); u = [P(x+sg*(R-r*math.cos(q))*1., 7.2+r*math.sin(q)) for q in a]; cv2.polylines(tm, [np.round(np.array(u)*16).astype(np.int32)], False, .8, int(.17/m), cv2.LINE_AA, 4)
    tm = cv2.GaussianBlur(tm, (0, 0), 5)*np.clip(.6+.4*fbm(h, w, 30, 300, 4), 0, 1.2); t -= .11*tm
    dust = np.exp(-(D-2.4)/.55)*(.6+.4*fbm(h, w, 60, 310)); t += .16*np.clip(dust, 0, 1.3)*(1-.6*br)
    # paint wears off the high stones, along cracks and under the wheels
    wear = .46+.30*fbm(h, w, 110, 320)+.42*fbm(h, w, 7, 321, 3)+.30*noise(h, w, 2.4, 322); wear += .55*big; paint = pt*(1-ss(wear, .62, 1.10)); paintb = bl*(1-ss(wear, .55, 1.0)); ghost = cv2.GaussianBlur(np.roll(pt, (3, int(.07/m)), (0, 1)), (0, 0), 1.5)*(1-ss(wear, .15, .6))*.28; paint = np.maximum(paint, ghost*(1-ck2))*(1-.9*np.clip(ck2*1.3, 0, 1))
    t -= .30*np.clip(big*1.2, 0, 1)*.6; blue = np.clip(paintb, 0, 1); a = np.stack([ck2, np.clip(paint, 0, 1), t*.5, np.where(blue > .12, .5+.5*blue, .49*np.clip(big*1.6, 0, 1))], -1)      # tone, white paint, cracks, and in the fourth channel stains up to a half, blue paint above it
    cv2.imwrite(CACHE+'lot_all.png', (np.clip(a, 0, 1)*255+.5).astype('u1')); print('lot_all', a.shape, flush=True)
def lot_tex(t, uv):
    """Tone, white paint, cracks, stains, blue paint of the lot at uv."""
    q = t.tex(CACHE+'lot_all.png', uv, ext='EXTEND'); q.node.image.alpha_mode = 'CHANNEL_PACKED'; r, g, b = t.rgb(q); a = q.node.outputs[1]; return r, g, b, t.m('MULTIPLY', t.m('MINIMUM', a, .5), t.m('MULTIPLY', t.m('LESS_THAN', a, .56), 2.)), t.m('MULTIPLY_ADD', a, 2., -1., clamp=True)
def grey():
    """One channel copy of a height scan that ships as colour, to save memory."""
    a = cv2.imread(A+'polyhaven/asphalt_floor/Displacement.png', cv2.IMREAD_UNCHANGED); cv2.imwrite(CACHE+'asphalt_floor_height.png', a if a.ndim == 2 else a[..., 1]); print('asphalt height', a.shape, a.dtype)
if __name__ == '__main__':
    k = sys.argv[1:] or ['grey', 'relief', 'wall_map', 'tower_map', 'lot_map']
    for n in k: globals()[n]()
