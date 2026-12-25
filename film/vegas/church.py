"""The church at 6720 W Sahara Ave, modelled by hand from the county sketch and photos (looked at only). Metres, asphalt at z 0."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import spec
EX, EY = spec.CHURCH_ENTRANCE                # middle of the entrance tower face
YW = EY+2.44; XW = EX-2.745-14.63; XE = XW+44.2; YN = YW+32.6; HT = 5.8
STALL_X = [EX+1.37+2.74*k for k in (-6, -5, -4, -1, 0, 3, 4, 5, 6, 7, 8, 9, 10)]; STALL_Y = (EY-6.2, EY-.75)
STOP_X = [EX+2.74*k for k in (-5, -4, 0, 4, 5, 6, 7, 8, 9, 10)]
FONT = '/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf'; FONT_NUM = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
# the emblem on the wall, traced as plain points (x right, y down, in hundredths of its own picture)
EMB = [[(160,515),(166,478),(175,440),(188,395),(205,350),(224,308),(245,270),(266,234),(290,200),(314,169),(340,140),(366,115),(390,95),(410,84),(430,80),(449,82),(465,90),(477,107),(485,130),(487,165),(485,200),(481,232),(475,260),(465,306),(492,303),(520,300),(545,298),(565,298),(580,306),(590,320),(592,335),(590,350),(582,372),(570,395),(556,416),(540,435),(525,456),(558,462),(590,470),(622,482),(650,495),(675,508),(697,520),(679,540),(660,560),(644,583),(628,605),(610,588),(590,570),(566,551),(540,535),(511,522),(480,513),(446,506),(410,503),(370,502),(330,505),(294,511),(260,520),(224,529),(190,540),(154,554),(120,570),(84,587),(50,605),(69,588),(90,570),(109,557),(130,545),(145,534)],
       [(190,485),(195,456),(200,430),(211,390),(225,350),(243,315),(265,280),(287,250),(310,225),(331,209),(350,200),(361,200),(370,205),(378,220),(383,240),(386,266),(385,290),(382,311),(378,330),(370,355),(350,365),(330,375),(299,394),(270,415),(247,432),(225,450),(206,468)],
       [(185,505),(206,487),(230,470),(259,449),(290,430),(320,411),(350,395),(376,381),(400,370),(425,363),(450,360),(467,363),(480,370),(488,379),(490,390),(488,406),(485,420),(476,436),(465,450),(442,453),(420,455),(385,459),(350,465),(310,472),(270,482),(244,488),(220,495)]]
class Mesh:
    def __init__(s): s.v = []; s.f = []
    def quad(s, *p): n = len(s.v); s.v += [tuple(q) for q in p]; s.f.append(tuple(range(n, n+len(p))))
    def box(s, x0, x1, y0, y1, z0, z1):
        n = len(s.v); s.v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        s.f += [(n, n+3, n+2, n+1), (n+4, n+5, n+6, n+7), (n, n+1, n+5, n+4), (n+1, n+2, n+6, n+5), (n+2, n+3, n+7, n+6), (n+3, n, n+4, n+7)]
    def wall(s, x0, x1, z0, z1, y, holes=(), depth=.12):
        """South facing wall in the plane y with rectangular openings and their reveals."""
        xs = sorted({x0, x1, *[h[i] for h in holes for i in (0, 1)]}); zs = sorted({z0, z1, *[h[i] for h in holes for i in (2, 3)]})
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                if any(h[0] <= a and b <= h[1] and h[2] <= c and d <= h[3] for h in holes): continue
                s.quad((a, y, c), (b, y, c), (b, y, d), (a, y, d))
        for a, b, c, d in holes:
            e = y+depth; s.quad((a, y, c), (a, e, c), (b, e, c), (b, y, c)); s.quad((a, y, d), (b, y, d), (b, e, d), (a, e, d)); s.quad((a, y, c), (a, y, d), (a, e, d), (a, e, c)); s.quad((b, y, c), (b, e, c), (b, e, d), (b, y, d))
def tiles(m, a, b, c, d, pitch=.25, course=.37, r=.055):
    """Barrel tiles over a slope: eave from a to b (left to right seen from outside), top edge from d to c."""
    a, b, c, d = map(lambda p: np.array(p, float), (a, b, c, d)); U = (b-a)/np.linalg.norm(b-a); N = np.cross(U, d-a); N /= np.linalg.norm(N); V = np.cross(N, U)
    H = np.dot(d-a, V); W = np.linalg.norm(b-a); ul, ur = np.dot(d-a, U), np.dot(c-a, U); nr = max(1, int(round(H/course)))
    u = np.linspace(0, W, max(2, int(W/pitch*6))+1); h = r*np.abs(np.sin(np.pi*u/pitch))**.75
    for j in range(nr):
        v0, v1 = H*j/nr, H*(j+1)/nr+.02; n = len(m.v); lo = lambda v: ul*min(v/H, 1); hi = lambda v: W+(ur-W)*min(v/H, 1)
        for v, lift in ((v0, -.02), (v0, .035), (v1, .0)):
            uu = np.clip(u, lo(v), hi(v)); k = h*((lift > -.01)) + lift+.02; pts = a+uu[:, None]*U+v*V+k[:, None]*N; m.v += [tuple(p) for p in pts]
        k = len(u)
        for s in (0, 1):
            for i in range(k-1):
                if hi(v0)-1e-4 > u[i] and u[i+1] > lo(v0)+1e-4: q = n+s*k+i; m.f.append((q, q+1, q+k+1, q+k))
def rod(m, p, q, r, k=8):
    p, q = np.array(p, float), np.array(q, float); d = (q-p)/np.linalg.norm(q-p); a = np.cross(d, (0, 0, 1)); a = a/np.linalg.norm(a) if np.linalg.norm(a) > 1e-3 else np.array((1., 0, 0)); b = np.cross(d, a); n = len(m.v)
    for e in (p, q):
        for i in range(k): t = 2*math.pi*i/k; m.v.append(tuple(e+r*(a*math.cos(t)+b*math.sin(t))))
    m.f += [(n+i, n+(i+1) % k, n+k+(i+1) % k, n+k+i) for i in range(k)]+[tuple(range(n+k-1, n-1, -1)), tuple(range(n+k, n+2*k))]
def build(bpy, M, col):
    """M: dict of materials. Adds objects to the collection."""
    P = {k: Mesh() for k in ('wall', 'trim', 'tile', 'frame', 'glass', 'glass2', 'letter', 'roof', 'walk', 'yellow', 'white', 'slat', 'hole')}
    w, tr, ti, fr, gl, g2 = (P[k] for k in ('wall', 'trim', 'tile', 'frame', 'glass', 'glass2'))
    X = lambda v: EX+v
    # ---- the long plain box ----
    dr = [(XW+3.47, XW+5.5, .95, 2.2), (XW+5.5, XW+7.37, .12, 2.2), (X(-5.75), X(-3.75), .12, 2.25), (X(3.75), X(5.75), .12, 2.25), (XW+37.95, XW+39.35, .12, 2.2), (XW+39.35, XW+41.0, .95, 2.2)]
    w.wall(XW, XE, 0, HT, YW, dr, .14)
    w.quad((XW, YN, 0), (XW, YW, 0), (XW, YW, HT), (XW, YN, HT)); w.quad((XE, YW, 0), (XE, YN, 0), (XE, YN, HT), (XE, YW, HT)); w.quad((XE, YN, 0), (XW, YN, 0), (XW, YN, HT), (XE, YN, HT))
    t = .28
    for a, b, c, d in ((XW, XE, YW, YW+t), (XW, XE, YN-t, YN), (XW, XW+t, YW, YN), (XE-t, XE, YW, YN)):
        w.quad((a, c, HT), (b, c, HT), (b, d, HT), (a, d, HT))
    w.quad((XE, YW+t, HT-.45), (XW, YW+t, HT-.45), (XW, YW+t, HT), (XE, YW+t, HT)); w.quad((XW, YN-t, HT-.45), (XE, YN-t, HT-.45), (XE, YN-t, HT), (XW, YN-t, HT))
    w.quad((XW+t, YW, HT-.45), (XW+t, YN, HT-.45), (XW+t, YN, HT), (XW+t, YW, HT)); w.quad((XE-t, YN, HT-.45), (XE-t, YW, HT-.45), (XE-t, YW, HT), (XE-t, YN, HT))
    P['roof'].quad((XW, YW, HT-.42), (XE, YW, HT-.42), (XE, YN, HT-.42), (XW, YN, HT-.42))
    for x, y, a, b, h in ((-24, 11, 1.1, .8, 1.0), (-25, 3, 1.0, .8, .9), (-8, 12, 1.2, .9, 1.0), (-6, 5, .9, .8, .9), (2, 12.5, 2.6, 1.1, .9), (6, 5, 1.0, .9, 1.0), (-24.5, -6, 1.2, .7, .8), (-7, -6.5, 1.1, .7, .8), (7, -7, 1.3, .8, .8)):
        P['roof'].box(x-a, x+a, y-b, y+b, HT-.42, HT-.42+h)
    for s, z in ((.95, 4.95), (.95, 2.95), (12.0, 4.95)):       # flat square ornaments set on their points
        q = .27*math.sqrt(2)/1.0; x = XW+s; tr.quad((x, YW-.03, z-q), (x+q, YW-.03, z), (x, YW-.03, z+q), (x-q, YW-.03, z))
    # east wing with its tile roof
    w.box(XE, XE+4.88, YW+1.5, YW+11.9, 0, 2.9); a, b, c, d = XE, XE+5.3, YW+1.1, YW+12.3; tr.box(a, b-.12, c+.12, d-.12, 2.72, 3.0)
    tiles(ti, (b, c, 3.0), (b, d, 3.0), (a, d-3.4, 4.75), (a, c+3.4, 4.75)); tiles(ti, (a, c, 3.0), (b, c, 3.0), (a+.01, c+3.4, 4.75), (a, c+3.4, 4.75)); tiles(ti, (b, d, 3.0), (a, d, 3.0), (a, d-3.4, 4.75), (a+.01, d-3.4, 4.75))
    # ---- entrance tower ----
    f = EY; hw = 2.745; win = (X(-1.46), X(1.46), .93, 2.08)
    w.wall(X(-hw), X(hw), 0, 2.86, f+.07, [win], .16); w.quad((X(-hw), YW, 0), (X(-hw), f+.07, 0), (X(-hw), f+.07, 2.86), (X(-hw), YW, 2.86)); w.quad((X(hw), f+.07, 0), (X(hw), YW, 0), (X(hw), YW, 2.86), (X(hw), f+.07, 2.86))
    w.box(X(-hw-.05), X(hw+.05), f, YW, 2.86, 3.87); w.box(X(-hw-.13), X(hw+.13), f-.08, YW, 3.87, 4.43)
    tr.quad((X(-1.5), f+.055, .5), (X(1.5), f+.055, .5), (X(1.5), f+.055, .9), (X(-1.5), f+.055, .9))
    for s in (-1, 1):
        a, b = sorted((X(s*2.14), X(s*2.80))); w.box(a, b, f-.03, f+.5, 0, 2.07); a, b = sorted((X(s*2.20), X(s*2.98))); w.box(a, b, f-.13, f+.55, 0, .93)
    e = 4.47; y0 = f-.26; x0, x1 = X(-3.06), X(3.06); r0, r1 = X(-1.75), X(1.75); top = 5.42; tr.box(x0+.1, x1-.1, y0+.1, YW, 4.40, 4.50)
    tiles(ti, (x0, y0, e), (x1, y0, e), (r1, YW, top), (r0, YW, top)); tiles(ti, (x0, YW, e), (x0, y0, e), (r0, YW, top), (r0, YW, top)); tiles(ti, (x1, y0, e), (x1, YW, e), (r1, YW, top), (r1, YW, top))
    for p, q in (((x0, y0, e+.05), (r0, YW, top+.05)), ((x1, y0, e+.05), (r1, YW, top+.05)), ((r0, YW-.05, top+.04), (r1, YW-.05, top+.04))): rod(ti, p, q, .085)
    # four panes: a frame and three upright bars, nothing across
    y = f+.16; a, b, c, d = win
    for q in ((a, b, c, c+.07), (a, b, d-.07, d), (a, a+.07, c, d), (b-.07, b, c, d)): fr.box(q[0], q[1], y-.05, y+.06, q[2], q[3])
    for k in (1, 2, 3): x = a+(b-a)*k/4; fr.box(x-.035, x+.035, y-.04, y+.05, c, d)
    gl.quad((a, y+.02, c), (b, y+.02, c), (b, y+.02, d), (a, y+.02, d))
    # ---- doors and windows in the long wall: upright bars only ----
    for n, (a, b, c, d) in enumerate(dr):
        y = YW+.10; g2.quad((a, y+.02, c), (b, y+.02, c), (b, y+.02, d), (a, y+.02, d))
        for q in ((a, b, d-.09, d), (a, b, c, c+.09), (a, a+.08, c, d), (b-.08, b, c, d)): fr.box(q[0], q[1], y-.05, y+.05, q[2], q[3])
        bars = 2 if n in (1, 2, 3, 4) else 3
        for k in range(1, bars): x = a+(b-a)*k/bars; fr.box(x-.045, x+.045, y-.04, y+.05, c, d)
        if n in (1, 2, 3, 4):
            for q in (-.11, .11): x = (a+b)/2+q; tr.box(x-.014, x+.014, y-.10, y-.07, .75, 1.35)
    # ---- arched porches, one each side ----
    for s in (-1, 1):
        def bx(m, a, b, *r): a, b = sorted((X(s*a), X(s*b))); m.box(a, b, *r)
        yf = f+.10
        bx(w, 7.32, 7.86, yf-.02, yf+.52, 0, 2.02); bx(w, 7.18, 8.0, yf-.15, yf+.66, 0, .93); bx(tr, 7.22, 7.96, yf-.10, yf+.62, 1.98, 2.10)
        # front beam with a flat arch cut in it
        a0, a1, zs, rise, zt = 2.98, 7.32, 2.07, .60, 2.86; n = 22; xs = np.linspace(a0, a1, n+1); zz = zs+rise*np.sqrt(np.maximum(0, 1-((xs-(a0+a1)/2)/((a1-a0)/2))**2))**.85
        for i in range(n):
            p = [(X(s*xs[i]), yf, zz[i]), (X(s*xs[i+1]), yf, zz[i+1]), (X(s*xs[i+1]), yf, zt), (X(s*xs[i]), yf, zt)]; q = [(v[0], yf+.5, v[2]) for v in p]
            if s < 0: p, q = p[::-1], q[::-1]
            w.quad(*p); w.quad(*q[::-1]); w.quad(p[0], q[0], q[1], p[1]) if s > 0 else w.quad(p[3], p[2], q[2], q[3])
        bx(w, 7.32, 7.86, yf, yf+.5, 2.07, zt); bx(w, 2.745, 2.99, yf, yf+.5, 1.9, zt)
        yb = np.linspace(yf+.5, YW, 13); zb = 2.07+.5*np.sqrt(np.maximum(0, 1-((yb-(yf+.5+YW)/2)/((YW-yf-.5)/2))**2))
        for i in range(12): bx(w, 7.34, 7.84, yb[i], yb[i+1], (zb[i]+zb[i+1])/2, zt)
        bx(tr, 2.75, 7.95, yf, YW, 2.80, 2.86)                                  # ceiling
        bx(tr, 2.75, 8.12, f-.10, YW, 2.84, 3.04)                               # pale fascia under the tiles
        e = 3.05; y0 = f-.24; xo = 8.28; xr = 6.35; top = 4.12; A = lambda v: X(s*v)
        if s > 0: tiles(ti, (A(2.80), y0, e), (A(xo), y0, e), (A(xr), YW, top), (A(2.80), YW, top)); tiles(ti, (A(xo), y0, e), (A(xo), YW, e), (A(xr), YW, top), (A(xr), YW, top))
        else: tiles(ti, (A(xo), y0, e), (A(2.80), y0, e), (A(2.80), YW, top), (A(xr), YW, top)); tiles(ti, (A(xo), YW, e), (A(xo), y0, e), (A(xr), YW, top), (A(xr), YW, top))
        rod(ti, (A(xo), y0, e+.05), (A(xr), YW, top+.05), .085)
    # ---- sign ----
    def text(s, font, wid, cap, z, y, xc, depth=.035):
        c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = bpy.data.fonts.load(font, check_existing=True); c.align_x = 'CENTER'; c.size = 1; c.extrude = depth/2; c.resolution_u = 6
        o = bpy.data.objects.new('t_'+s[:5], c); col.objects.link(o); bpy.context.view_layer.update(); bb = np.array(o.bound_box); w0 = np.ptp(bb[:, 0]); h0 = bb[:, 1].max()
        c2 = bpy.data.curves.new('cap', 'FONT'); c2.body = 'H'; c2.font = c.font; o2 = bpy.data.objects.new('cap', c2); col.objects.link(o2); bpy.context.view_layer.update(); hc = np.array(o2.bound_box)[:, 1].max(); bpy.data.objects.remove(o2)
        o.scale = (wid/w0, cap/hc, 1); o.rotation_euler = (math.pi/2, 0, 0); o.location = (xc-(bb[:, 0].max()+bb[:, 0].min())/2*wid/w0, y-depth/2, z); c.materials.append(M['letter']); return o
    text('WORLD MISSION SOCIETY', FONT, 2.66, .185, 3.425, f, EX); text('CHURCH OF GOD', FONT, 2.70, .25, 3.09, f, EX)
    text('6720', FONT_NUM, 1.32, .46, 4.70, YW, XW+1.85)
    c = bpy.data.curves.new('emblem', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = .016; k = .47/647
    for lp in EMB:
        sp = c.splines.new('POLY'); sp.points.add(len(lp)-1); sp.use_cyclic_u = True
        for q, (a, b) in zip(sp.points, lp): q.co = ((a-373)*k, (342-b)*k, 0, 1)
    c.materials.append(M['letter']); o = bpy.data.objects.new('emblem', c); o.rotation_euler = (math.pi/2, 0, 0); o.location = (EX, f-.08-.016, 4.15); col.objects.link(o)
    for s in (-1, 1):                                                          # louvred vents, level slats only
        xc = X(s*2.30); q = .235; z = 3.33; P['hole'].box(xc-q, xc+q, f-.012, f, z-q, z+q)
        for a, b, c_, d in ((-q-.035, q+.035, -q-.035, -q), (-q-.035, q+.035, q, q+.035), (-q-.035, -q, -q, q), (q, q+.035, -q, q)): tr.box(xc+a, xc+b, f-.035, f, z+c_, z+d)
        for i in range(7): zz_ = z-q+.035+i*(2*q-.02)/7; P['slat'].box(xc-q, xc+q, f-.03, f-.008, zz_, zz_+.036)
    tr.box(X(1.66), X(1.82), f-.11, f, 3.20, 3.36)                              # small white fitting beside the sign
    for x in (XW+10.2, XW+26, XW+34.5): tr.box(x-.14, x+.14, YW-.2, YW, 4.15, 4.4)
    # ---- walk, stops, stall lines ----
    wk = P['walk']; wk.box(XW-.1, X(-2.98), f-.32, YW, 0, .12); wk.box(X(2.98), XE+6.6, f-.32, YW, 0, .12); wk.box(XE+4.9, XE+6.6, YW, YW+12, 0, .12)
    for x in STOP_X:
        n = len(P['yellow'].v); a, b, y0, y1 = x-.9, x+.9, EY-1.12, EY-.95; P['yellow'].v += [(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0), (a+.05, y0+.035, .12), (b-.05, y0+.035, .12), (b-.05, y1-.035, .12), (a+.05, y1-.035, .12)]
        P['yellow'].f += [(n+4, n+5, n+6, n+7), (n, n+1, n+5, n+4), (n+1, n+2, n+6, n+5), (n+2, n+3, n+7, n+6), (n+3, n, n+4, n+7)]
    for x in STALL_X: P['white'].quad((x-.05, STALL_Y[0], .006), (x+.05, STALL_Y[0], .006), (x+.05, STALL_Y[1], .006), (x-.05, STALL_Y[1], .006))
    for k, m in P.items():
        if not m.f: continue
        me = bpy.data.meshes.new('ch_'+k); me.from_pydata(m.v, [], m.f); me.materials.append(M[k]); me.update(); o = bpy.data.objects.new('ch_'+k, me); col.objects.link(o)
    # ---- warm lamps: under both porches, inside the tower window, a little from the end doors ----
    lamps = []
    def area(name, loc, rot, sx, sy, power, spread=math.pi):
        l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.color = (1., .60, .30); l.energy = 0; l.spread = spread; o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = rot; o.visible_camera = False; col.objects.link(o); lamps.append((l, power)); return o
    for s in (-1, 1): area('porch%d' % s, (X(s*5.1), f+1.25, 2.74), (0, 0, 0), 2.4, .8, 74)
    area('window', (EX, f-.02, 1.5), (math.radians(62), 0, 0), 2.7, .95, 60, math.radians(160))
    area('ldoor', (XW+5.4, YW-.03, 1.3), (math.radians(65), 0, 0), 3.4, 1.6, 9, math.radians(150)); area('rdoor', (XW+39.5, YW-.03, 1.3), (math.radians(65), 0, 0), 2.8, 1.6, 9, math.radians(150))
    return lamps
