"""The church at 6720 W Sahara Ave in full detail. Uses geo.py. build() returns the objects and lamps."""
import math, os, sys
import numpy as np
from geo import *
# the emblem on the wall, traced as plain points (x right, y down, in hundredths of its own picture)
EMB = [[(160,515),(166,478),(175,440),(188,395),(205,350),(224,308),(245,270),(266,234),(290,200),(314,169),(340,140),(366,115),(390,95),(410,84),(430,80),(449,82),(465,90),(477,107),(485,130),(487,165),(485,200),(481,232),(475,260),(465,306),(492,303),(520,300),(545,298),(565,298),(580,306),(590,320),(592,335),(590,350),(582,372),(570,395),(556,416),(540,435),(525,456),(558,462),(590,470),(622,482),(650,495),(675,508),(697,520),(679,540),(660,560),(644,583),(628,605),(610,588),(590,570),(566,551),(540,535),(511,522),(480,513),(446,506),(410,503),(370,502),(330,505),(294,511),(260,520),(224,529),(190,540),(154,554),(120,570),(84,587),(50,605),(69,588),(90,570),(109,557),(130,545),(145,534)],
       [(190,485),(195,456),(200,430),(211,390),(225,350),(243,315),(265,280),(287,250),(310,225),(331,209),(350,200),(361,200),(370,205),(378,220),(383,240),(386,266),(385,290),(382,311),(378,330),(370,355),(350,365),(330,375),(299,394),(270,415),(247,432),(225,450),(206,468)],
       [(185,505),(206,487),(230,470),(259,449),(290,430),(320,411),(350,395),(376,381),(400,370),(425,363),(450,360),(467,363),(480,370),(488,379),(490,390),(488,406),(485,420),(476,436),(465,450),(442,453),(420,455),(385,459),(350,465),(310,472),(270,482),(244,488),(220,495)]]
FT = A+'fonts/SourceSans3-Bold.ttf'; FTK = A+'fonts/SourceSans3-Black.ttf'; FN = A+'fonts/ArchivoBlack-Regular.ttf'
FACE = 2.715; ACX, AHW, ARI = 5.14, 1.46, .71; ARR = (AHW**2+ARI**2)/(2*ARI); ZB = 2.29
WIN = (-1.825, 1.825, .914, 2.324); WWIN = (-14.36, -12.47, .95, 2.31); WDOOR = (-12.47, -10.62, .165, 2.31); EDOOR = (20.18, 22.03, .10, 2.31); EWIN = (22.03, 23.92, .95, 2.31); PWIN = (4.62, 6.50, .73, 2.18)
def walkz(x): return float(np.interp(x, [-18, -8, 0, 8, 16, 27], [.165, .185, .165, .145, .09, .02]))
def arch(x): return ZB+np.sqrt(np.maximum(ARR**2-np.minimum(np.abs(np.abs(x)-ACX), AHW)**2, 0))-(ARR-ARI)
def frame(m, x0, x1, z0, z1, y, bars=(), t=.052, d=.112, b=.0035):
    """Aluminium storefront frame, uprights only. y: centre plane."""
    B = lambda a, c, e, f, dd=d, r=b: m.rbox(a, c, y-dd/2, y+dd/2, e, f, r=r)
    B(x0, x1, z0, z0+t); B(x0, x1, z1-t, z1); B(x0, x0+t, z0+t, z1-t, d-.001); B(x1-t, x1, z0+t, z1-t, d-.001)
    for x in bars: B(x-t/2, x+t/2, z0+t, z1-t, d-.001)
    c = [x0+t]+[v for x in bars for v in (x-t/2, x+t/2)]+[x1-t]
    for a, e in zip(c[::2], c[1::2]):                                   # glazing beads and black gaskets
        for q in ((a, e, z0+t, z0+t+.014), (a, e, z1-t-.014, z1-t), (a, a+.014, z0+t+.014, z1-t-.014), (e-.014, e, z0+t+.014, z1-t-.014)): m.rbox(q[0], q[1], y-.026, y+.026, q[2], q[3], r=.002)
    return list(zip(c[::2], c[1::2]))
def pane(g, x0, x1, z0, z1, y, rng, bow=.00012):
    """One sheet of glass, not quite flat, so reflections bend slightly from pane to pane."""
    X, Z = np.meshgrid(np.linspace(x0-.008, x1+.008, 25), np.linspace(z0-.008, z1+.008, 25)); a, b = rng.normal(0, .0021, 2); u = (X-x0)/(x1-x0); w = (Z-z0)/(z1-z0); s = bow*rng.uniform(.6, 1.3)*rng.choice([-1, 1]); Y = y+a*(X-(x0+x1)/2)+b*(Z-(z0+z1)/2)+s*16*u*(1-u)*w*(1-w)+.000012*np.sin(5*X+rng.uniform(0, 6))*np.sin(4*Z+rng.uniform(0, 6)); g.grid(np.stack([X, Y, Z], -1))
def door(P, x0, x1, z0, z1, y, side, rng, xf=None):
    """Storefront door leaf: stiles, rails, glass, pull, lock, hinges, sweep, closer. side: +1 hinges on the right. xf: turn and shift for doors in side walls."""
    f, me, gk, gl, rb, wh = P['frame'], P['metal'], P['gasket'], P['glassD'], P['gasket'], P['white']; T = lambda V: V if xf is None else np.asarray(V)@xf[0].T+xf[1]; kw = dict(xf=xf)
    st, tr, br = .055, .066, .255; f.rbox(x0, x0+st, y-.022, y+.022, z0, z1, r=.003, **kw); f.rbox(x1-st, x1, y-.022, y+.022, z0, z1, r=.003, **kw); f.rbox(x0+st, x1-st, y-.022, y+.022, z1-tr, z1, r=.003, **kw); f.rbox(x0+st, x1-st, y-.022, y+.022, z0, z0+br, r=.003, **kw)
    for q in ((x0+st, x1-st, z0+br, z0+br+.012), (x0+st, x1-st, z1-tr-.012, z1-tr), (x0+st, x0+st+.012, z0+br, z1-tr), (x1-st-.012, x1-st, z0+br, z1-tr)): gk.rbox(q[0], q[1], y-.012, y+.012, q[2], q[3], r=.002, **kw)
    G = M('g', 'x'); pane(G, x0+st, x1-st, z0+br, z1-tr, y, rng, .0001); gl.add(T(G.V[0]), G.F[0]); lx = x0+st/2 if side > 0 else x1-st/2; hx = x1-st/2 if side > 0 else x0+st/2; hd = 1 if side > 0 else -1
    px = lx+hd*.035; z = z0+.80
    me.rod(T([(px, y-.022, z), (px, y-.075, z), (px, y-.088, z+.02), (px, y-.090, z+.06), (px, y-.090, z+.26), (px, y-.088, z+.30), (px, y-.075, z+.32), (px, y-.022, z+.32)]), .0125, 14)
    for zz in (z, z+.32): C = M('c', 'x'); C.lathe([(0, 0), (.021, 0), (.021, .006), (.014, .010)], (0, 0, 0), ax=1, k=20); V = C.V[0]*[1, -1, 1]+[px, y-.022, zz]; me.add(T(V), C.F[0][:, ::-1])
    C = M('c', 'x'); C.lathe([(0, .012), (.013, .012), (.017, .008), (.019, 0)], (0, 0, 0), ax=1, k=20); me.add(T(C.V[0]*[1, -1, 1]+[lx, y-.022, z+.42]), C.F[0]); gk.rbox(lx-.0012, lx+.0012, y-.0352, y-.030, z+.413, z+.427, r=0, **kw)       # lock cylinder and key slot
    for zz in (z0+.17, (z0+z1)/2, z1-.17): me.rod(T([(hx+hd*.030, y-.026, zz-.052), (hx+hd*.030, y-.026, zz+.052)]), .0068, 10); me.rod(T([(hx+hd*.030, y-.026, zz-.058), (hx+hd*.030, y-.026, zz-.052)]), .0082, 10); me.rod(T([(hx+hd*.030, y-.026, zz+.052), (hx+hd*.030, y-.026, zz+.058)]), .0082, 10)
    rb.rbox(x0+.004, x1-.004, y-.030, y-.020, z0+.006, z0+.040, r=.002, **kw)
    cx = hx-hd*.12; me.rbox(min(cx, cx-hd*.23), max(cx, cx-hd*.23), y+.024, y+.078, z1-.060, z1-.004, r=.006, seg=2, **kw); me.rod(T([(cx-hd*.10, y+.05, z1-.002), (cx-hd*.33, y+.16, z1+.004)]), .008, 8)      # closer body and arm
    wh.rbox(min(lx+hd*.12, lx+hd*.21), max(lx+hd*.12, lx+hd*.21), y-.0065, y-.0055, z1-.30, z1-.245, r=0, **kw)                          # small plain sticker
def text(bpy, col, s, font, wid, cap, z, y, xc, mat, depth=.008, gap=.002, bold=0., posts=None, track=1.):
    """Cut letters with a small bevel, standing off the wall."""
    def H1(f): c = bpy.data.curves.new('cap', 'FONT'); c.body = 'H'; c.font = f; o = bpy.data.objects.new('cap', c); col.objects.link(o); bpy.context.view_layer.update(); h = np.array(o.bound_box)[:, 1].max(); bpy.data.objects.remove(o); return h
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = bpy.data.fonts.load(font, check_existing=True); c.align_x = 'CENTER'; c.size = 1; c.resolution_u = 10; c.offset = bold; c.space_character = track; hc = H1(c.font); o = bpy.data.objects.new('t_'+s[:5], c); col.objects.link(o); bpy.context.view_layer.update(); bb = np.array(o.bound_box); w0 = np.ptp(bb[:, 0]); k = cap/hc; c.extrude = depth/2/k; c.bevel_depth = .0016/k; c.bevel_resolution = 1
    dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); n = len(me.vertices); v = np.zeros(n*3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v -= [(bb[:, 0].max()+bb[:, 0].min())/2, 0, 0]
    W = np.stack([v[:, 0]*wid/w0+xc, y-gap-depth/2-v[:, 2]*k, z+v[:, 1]*k], 1); me.vertices.foreach_set('co', W.astype('f4').ravel()); me.materials.clear(); me.materials.append(mat); me.update(); o = bpy.data.objects.new('sign_'+s[:5], me); o.location = ORG; col.objects.link(o); return o
def sign(bpy, col, y, mat, depth=.008, gap=.002):
    """The two lines of the sign from data/sign_letters.npz: outlines of Hind Bold (OFL) drawn in until their ink covers the same share of the letter boxes as on the real wall
    (58.9 and 55.4 percent), every letter at the place and width it has there."""
    d = np.load(DATA+'sign_letters.npz'); P = np.split(d['p'].astype('f8'), np.cumsum(d['n'])[:-1]); a = int(d['lines'][0])
    for name, L in (('sign_a', P[:a]), ('sign_b', P[a:])):
        c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = depth/2-.0011; c.bevel_depth = .0011; c.bevel_resolution = 1; c.offset = -.0011
        for q in L:
            sp = c.splines.new('POLY'); sp.points.add(len(q)-1); sp.use_cyclic_u = True; sp.points.foreach_set('co', np.c_[q, np.zeros(len(q)), np.ones(len(q))].astype('f4').ravel())
        c.materials.append(mat); o = bpy.data.objects.new(name, c); o.rotation_euler = (math.pi/2, 0, 0); o.location = (EX, YWL+y-gap-depth/2, 0); col.objects.link(o)
def lens_(m, V, nu=30, nv=14):
    V = [np.array(v, float) for v in V]; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); G = ((1-u)*(1-v))[..., None]*V[0]+(u*(1-v))[..., None]*V[1]+(u*v)[..., None]*V[2]+((1-u)*v)[..., None]*V[3]; k = np.exp(-((u-.5)/.23)**2-((v-.40)/.30)**2)+.10*(1-v); t = np.stack([k, k, k, 0*k+1], -1); m.grid(G, flip=True, a=t.reshape(-1, 4))
def build(bpy, mats, col, seed=3):
    rng = np.random.default_rng(seed); smooth = {'wall', 'wallside', 'tower', 'panel', 'tile', 'mortar', 'conc', 'curb', 'glassT', 'glassD', 'metal', 'gal', 'white', 'lens', 'pvc', 'joint', 'yellow', 'imetal', 'ishade', 'stem', 'blind', 'ifab'}
    P = {k: M(k, k, k in smooth) for k in ('wall', 'wallside', 'tower', 'panel', 'tile', 'mortar', 'fascia', 'flash', 'frame', 'gasket', 'glassT', 'glassD', 'metal', 'gal', 'white', 'lens', 'pvc', 'vent', 'hole', 'vscreen', 'joint', 'conc', 'curb', 'soffit', 'grey', 'iwall', 'iceil', 'ifloor', 'iwood', 'itrim', 'ilamp', 'imetal', 'ishade', 'ifab', 'icork', 'blind', 'foot')}
    w, tw, ti, mo = P['wall'], P['tower'], P['tile'], P['mortar']
    # ================= long wall =================
    holes = [WWIN+(.14, 'E'), WDOOR+(.14, 'W'), EDOOR+(.14, 'E'), EWIN+(.14, 'W'), PWIN+(.12,), (-2.60, 2.60, -.3, 3.05, .2, 'B')]
    # the low sill side of the door opening belongs to the panel below the window
    wall(w, XW, XE, -.30, H-.012, 0., holes, r=.010, wb=.0032, res=.055)
    w.rbox(WWIN[1]-.02, WWIN[1], .0, .14, .10, .95, r=.004, skip='W'); w.rbox(EWIN[0], EWIN[0]+.02, .0, .14, .0, .95, r=.004, skip='E')
    P['wallside'].rbox(XW, XE, .0, DEP, -.4, H-.012, r=0, res=.4, skip='SBT')
    x = XW-.012                                                          # thin metal coping in lengths, each a little off the next
    while x < XE: e = min(x+3.05, XE+.012); dz, dy = rng.normal(0, .0022, 2); P['flash'].rbox(x+.0012, e-.0012, -.023+dy, .28, H-.034+dz, H+.010+dz, r=.003, skip='B'); x = e
    y = 0.
    while y < DEP:
        e = min(y+3.05, DEP); dz = rng.normal(0, .002)
        for a in (XW-.022, XE-.26): P['flash'].rbox(a, a+.282, y+.001, e-.001, H-.034+dz, H+.010+dz, r=.003, skip='B')
        y = e
    P['flash'].rbox(XW, XE, DEP-.28, DEP+.012, H-.034, H+.010, r=.003, skip='B')
    for q in ((XW+.27, XE-.27, .27, .275), (XW+.27, XE-.27, DEP-.275, DEP-.27), (XW+.27, XW+.275, .27, DEP-.27), (XE-.275, XE-.27, .27, DEP-.27)): P['wallside'].rbox(*q, 5.3, H-.03, r=0, res=1.)
    # flat square ornaments set on their points, 25 mm proud, plaster edges
    def orn(x, z, y, h=.305, m=None, th=.024):
        c = math.sqrt(.5); R = np.array([[c, 0, -c], [0, 1, 0], [c, 0, c]]); s_ = h*c; (m or P['panel']).rbox(-s_, s_, -th, .01, -s_, s_, r=.007, seg=2, res=.05, wb=.0015, skip='N', xf=(R, np.array([x, y, z])))
    for q in ((-16.965, 5.735), (-16.985, 2.75), (-7.19, 5.735), (9.1, 5.735)): orn(q[0], q[1], 0.)
    for s in (-1, 1): orn(s*7.085, 2.775, -2.478, .262, P['panel'], .020)
    text(bpy, col, '6720', FN, 1.30, .335, 5.58, 0., -15.79, mats['letterk'], .030, .012, track=1.04)
    # painted-over square tiles below the windows
    def tiles_panel(x0, x1, z0, z1, y, s=.152, m=P['panel']):
        nx = max(1, int(round((x1-x0)/s))); nz = max(1, int(round((z1-z0)/s))); X = np.linspace(x0, x1, nx+1); Z = np.linspace(z1, z1-nz*s if abs((z1-z0)-nz*s) < .02 else z0, nz+1)
        for i in range(nx):
            for j in range(nz): d = rng.normal(0, .00013); t = rng.normal(0, .00022, 2); a, b, c, e = X[i]+.0005, X[i+1]-.0005, Z[j+1]+.0005, Z[j]-.0005; R = np.array([[1, t[0], 0], [0, 1, t[1]], [0, 0, 1.]]); ce = np.array([(a+b)/2, y+d, (c+e)/2]); m.rbox(-(b-a)/2, (b-a)/2, -.008, .006, -(e-c)/2, (e-c)/2, r=.0004, seg=1, skip='N', xf=(R, ce))
        m.rbox(x0-.004, x1+.004, y-.0074, y+.01, z0-.004, z1+.002, r=.001, skip='N')
    tiles_panel(-14.33, -12.475, .33, .945, 0.); tiles_panel(22.06, 23.89, .33, .945, 0.); tiles_panel(PWIN[0]-.02, PWIN[1]+.02, .235, .725, 0.)
    # ================= tower =================
    F_ = -FACE; tw.rbox(-3.70, 3.70, F_-.08, .02, 4.54, 5.185, r=.021, seg=3, res=.035, wb=.0026, skip='N'); tw.rbox(-3.565, 3.565, F_, .02, 3.25, 4.55, r=.019, seg=3, res=.035, wb=.0024, skip='NT')
    y = F_+.079; wall(tw, -3.565, 3.565, .095, 3.262, y, [WIN+(.105,), (-3.565, -2.700, .095, ZB, .63, 'WB'), (2.700, 3.565, .095, ZB, .63, 'EB')], r=.016, wb=.0024, res=.035)
    for s in (-1, 1): X = np.array([[s*3.565, s*3.565]]*2); tw.grid(np.stack([X, np.array([[0, 0], [y, y]]), np.array([[ZB, 3.27], [ZB, 3.27]])], -1), flip=s < 0)
    tiles_panel(-1.86, 1.86, .452, .908, y)
    # back of the small room and the porch doors in its side walls
    DX = 2.70; dd = (-1.62, -.22)       # opening in the side walls, y range
    for s in (-1, 1):
        R = np.array([[0, -s, 0], [s, 0, 0], [0, 0, 1.]]) if s > 0 else np.array([[0, 1., 0], [-1, 0, 0], [0, 0, 1]])
        # a wall drawn as if it faced the street, then turned to face the porch
        t = M('t', 'tower', True); o = (lambda v: v) if s > 0 else (lambda v: v); L_ = (0., 2.0); hz = .165
        wall(t, 0., 2.05, .05, 3.06, 0., [(.22, 1.62, hz, 2.30, .10, 'B')], r=.010, wb=.002, res=.05)
        # local (u, depth, z): u runs away from the main wall for the west side and toward it for the east side
        def turn(V, s=s): u, d, z = V[:, 0], V[:, 1], V[:, 2]; return np.stack([s*(DX-d), (-u if s < 0 else -(2.05-u)), z], 1)
        if s > 0:
            t = M('t', 'tower', True); wall(t, 0., 2.05, .05, 3.06, 0., [(2.05-1.62, 2.05-.22, hz, 2.30, .10, 'B')], r=.010, wb=.002, res=.05)
        tw.add(turn(t.V[0]), t.F[0]) if len(t.V) == 1 else [tw.add(turn(v), f-o0) for v, f, o0 in zip(t.V, t.F, np.cumsum([0]+[len(v) for v in t.V])[:-1])]
        rot = (np.array([[0, -s*1., 0], [-1. if s < 0 else 1., 0, 0], [0, 0, 1]]), np.array([s*DX, 0. if s < 0 else -2.05, 0]))
        u0, u1 = (.22, 1.62) if s < 0 else (2.05-1.62, 2.05-.22); Q = {k: M(k, k) for k in ('frame', 'glassD')}; ld = (u0+.04, u0+.97) if s < 0 else (u1-.97, u1-.04); sl = (ld[1]+.005, u1) if s < 0 else (u0, ld[0]-.005)
        for q in ((u0, u1, 2.25, 2.30), (u0, u0+.04, hz, 2.25), (u1-.04, u1, hz, 2.25), ((sl[0], sl[0]+.045, hz, 2.25) if s < 0 else (sl[1]-.045, sl[1], hz, 2.25)), (sl[0], sl[1], hz, hz+.10)): P['frame'].rbox(q[0], q[1], .02, .10, q[2], q[3], r=.003, xf=rot)
        G = M('g', 'x'); pane(G, sl[0]+(.045 if s < 0 else .04), sl[1]-(.04 if s < 0 else .045), hz+.10, 2.25, .06, rng, .0002); P['glassD'].add(G.V[0]@rot[0].T+rot[1], G.F[0]); door(P, ld[0], ld[1], hz+.012, 2.245, .055, -1 if s < 0 else 1, rng, rot)
        P['metal'].rbox(ld[0]-.02, ld[1]+.02, -.01, .11, hz-.006, hz+.010, r=.003, xf=rot)
    # pilasters beside the infill wall
    for s in (-1, 1):
        b = lambda a, c: (min(s*a, s*c), max(s*a, s*c)); tw.rbox(*b(2.78, 3.668), -2.603, -1.735, .10, 1.089, r=.024, seg=4, res=.035, wb=.003, skip='B'); tw.rbox(*b(2.889, 3.577), -2.485, -1.87, 1.07, ZB+.02, r=.018, seg=3, res=.035, wb=.0025, skip='BT')
        tw.rbox(*b(2.70, 3.58), -2.45, -1.99, ZB+.004, 3.06, r=.01, res=.08, wb=.002, skip='S')
        # porch column with its base and the stepped cap. The east one stands further in than the west one, as built
        q = 0. if s < 0 else -.66; tw.rbox(*b(7.032+q, 7.901+q), -2.585, -1.70, walkz(s*7.4)-.02, 1.089, r=.024, seg=4, res=.035, wb=.003, skip='B'); tw.rbox(*b(7.123+q, 7.774+q), -2.485, -1.80, 1.07, 2.10, r=.018, seg=3, res=.035, wb=.0025, skip='BT')
        tw.rbox(*b(7.045+q, 7.852+q), -2.560, -1.725, 2.052, 2.165, r=.012, seg=2, res=.035, wb=.0016); tw.rbox(*b(6.975+q, 7.922+q), -2.625, -1.665, 2.155, 2.292, r=.012, seg=2, res=.035, wb=.0016)
        # beam with the arch cut out of it: front face, back face and the curved underside
        n = 84; th_ = np.linspace(-1, 1, n+1); xa = ACX+AHW*np.sin(th_*np.pi/2); xs = np.concatenate([np.linspace(3.55, ACX-AHW, 6)[:-1], xa, np.linspace(ACX+AHW, 7.80, 25)[1:]]); zl = np.where((xs > ACX-AHW) & (xs < ACX+AHW), arch(xs), ZB); rr = .016; y0, y1 = -2.478, -2.478+.46
        for yy, sg in ((y0, 1), (y1, -1)):
            rows = [(rr, 0.), (rr*.5, .134*rr*1.), (0., rr*.9)]; G = []
            for off_y, up in ((rr, 0.), (rr*.29, rr*.29), (0., rr)): G.append(np.stack([s*xs, yy+sg*off_y*np.ones_like(xs), zl+up], 1))
            for f in np.linspace(0, 1, 20)[1:]: G.append(np.stack([s*xs, np.full_like(xs, yy), (zl+rr)*(1-f)+3.10*f], 1))
            G = np.array(G); G[2:, :, 1] -= sg*wob(G[2:], .0024); tw.grid(G, flip=(s < 0) != (sg < 0))
        G = np.stack([np.stack([s*xs, np.full_like(xs, yy), zl-0*xs], 1) for yy in np.linspace(y0+rr, y1-rr, 12)]); G[1:-1, :, 2] += wob(G[1:-1], .002); tw.grid(G, flip=s > 0)
        tw.rbox(*b(7.34, 7.80), y0, .02, ZB, 3.10, r=.016, seg=3, res=.04, wb=.0022, skip='NT')            # side beam back to the wall
        P['soffit'].rbox(*b(3.0, 7.6), -2.2, .0, 3.045, 3.06, r=0, res=.3, skip='T')                      # porch ceiling
    # fascia boards, soffits, tile roofs
    fa = P['fascia']; ef = 3.10
    for s in (-1, 1):
        b = lambda a, c: (min(s*a, s*c), max(s*a, s*c)); fa.rbox(*b(3.572, 8.2285), -2.984, -2.945, 3.085, 3.275, r=.003, skip='N'); fa.rbox(*b(8.23, 8.27), -2.985, .0, 3.085, 3.275, r=.003, skip=''); P['soffit'].rbox(*b(3.565, 8.25), -2.95, 0., 3.086, 3.105, r=0, res=.5, skip='T'); fa.rbox(*b(3.60, 8.29), -3.0, -2.95, 3.262, 3.300, r=.003)
        fa.rbox(*b(3.5685, 3.6055), -2.9862, -2.60, 3.0835, 3.3015, r=.003); mo.rbox(*b(3.570, 3.66), -2.955, -2.55, 3.285, 3.375, r=.012, seg=2, res=.03, wb=.005); mo.rbox(*b(3.570, 3.66), -2.80, -2.40, 3.33, 3.44, r=.012, seg=2, res=.03, wb=.005)
        for q_ in (3.35, 5.9): fa.rbox(*b(q_+.0-.0008+1.2, q_+1.2+.0008), -2.9852, -2.98, 3.09, 3.27, r=0)
        z0, z1 = 3.300, 4.38; yo, xo = -3.045, 8.27; run = 3.045
        A_ = lambda x, y, z: (s*x, y, z); hipn = np.array([-s*1., 1., 0])/math.sqrt(2)      # inward normal of the hip plane for the front slope
        f_ = ((A_(xo, yo, z0), (-hipn[0]*-1, 0, 0)),); q = np.array(A_(xo, yo, z0)); nf = np.array([-s, 0, 0.])+np.array([0, -1., 0]); nf = nf/np.linalg.norm(nf); ns = -nf
        if s > 0: roof_tiles(ti, mo, A_(3.585, yo, z0), A_(xo, yo, z0), A_(xo-run, 0, z1), A_(3.585, 0, z1), rng, clip=((q, nf),)); roof_tiles(ti, mo, A_(xo, yo, z0), A_(xo, 0, z0), A_(xo-run, 0, z1), A_(xo-run, yo, z1), rng, clip=((q, ns),))
        else: roof_tiles(ti, mo, A_(xo, yo, z0), A_(3.585, yo, z0), A_(3.585, 0, z1), A_(xo-run, 0, z1), rng, clip=((q, nf),)); roof_tiles(ti, mo, A_(xo, 0, z0), A_(xo, yo, z0), A_(xo-run, yo, z1), A_(xo-run, 0, z1), rng, clip=((q, ns),))
        lr = lambda a, b: (a, b) if s > 0 else (b, a); hip(ti, mo, A_(xo+.03, yo-.03, z0+.012), A_(xo-run, 0, z1+.012), rng, eaves=(lr(A_(3.585, yo, z0), A_(xo, yo, z0)), lr(A_(xo, yo, z0), A_(xo, 0, z0)))); P['mortar'].rbox(*b(3.6, 8.2), -2.95, -.01, 3.28, 3.29, r=0)
        hip(ti, mo, A_(3.655, yo-.01, z0-.004), A_(3.655, 0, z1-.004), rng, .088); mo.rbox(*b(3.572, 3.74), yo+.05, yo+.12, z0-.02, z0+.085, r=.012, seg=2, res=.02, wb=.004)      # barrel row against the tower, its end bedded in cement
        # flashing where the tiles meet the plaster
        fl = P['flash']; X_ = np.linspace(3.60, xo-run+.12, 3); fl.rbox(*b(3.57, xo-run+.05), -.16, .0, z1+.075, z1+.085, r=.002); fl.rbox(*b(3.57, xo-run+.05), -.012, .0, z1+.07, z1+.17, r=.003)
        nst = 9
        for i in range(nst): f0, f1 = i/nst, (i+1.08)/nst; fl.add(np.array([A_(xo-run*f0, -.004-.002*(i % 2), z0+(z1-z0)*f0+.06), A_(xo-run*min(f1, 1), -.004-.002*(i % 2), z0+(z1-z0)*min(f1, 1)+.06), A_(xo-run*min(f1, 1), -.004-.002*(i % 2), z0+(z1-z0)*min(f1, 1)+.165), A_(xo-run*f0, -.004-.002*(i % 2), z0+(z1-z0)*f0+.165)]), [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)])
        for i in range(8): f0, f1 = i/8, (i+1.08)/8; yy = lambda f: yo+.05-(yo+.05)*f; zz = lambda f: z0+(z1-z0)*f; x_ = 3.565+.004+.002*(i % 2); fl.add(np.array([A_(x_, yy(f0), zz(f0)+.05), A_(x_, yy(min(f1, 1)), zz(min(f1, 1))+.05), A_(x_, yy(min(f1, 1)), zz(min(f1, 1))+.13), A_(x_, yy(f0), zz(f0)+.13)]), [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)])
    # tower roof
    xo, yo, z0, z1 = 3.53, -2.925, 5.232, 6.36; run = -yo; tL, tR = -.66, 1.50; fa.rbox(-3.555, 3.555, yo+.075, .0, 5.18, 5.236, r=.003, skip='N'); mo.rbox(-3.53, 3.53, yo+.1, -.01, 5.225, 5.232, r=0)
    for s in (-1, 1): mo.rbox(*sorted((s*3.44, s*3.560)), yo+.05, -.01, 5.226, 5.290, r=.010, seg=2, res=.04, wb=.004)
    qL, qR = np.array([-xo, yo, z0]), np.array([xo, yo, z0]); nL = np.array([run, -(xo+tL), 0]); nL /= np.linalg.norm(nL); nR = np.array([-run, -(xo-tR), 0]); nR /= np.linalg.norm(nR)
    roof_tiles(ti, mo, (-xo, yo, z0), (xo, yo, z0), (tR, 0, z1), (tL, 0, z1), rng, clip=((qL, nL), (qR, nR))); roof_tiles(ti, mo, (-xo, 0, z0), (-xo, yo, z0), (tL, yo, z1), (tL, 0, z1), rng, clip=((qL, -nL), (qL+[0, .12, 0], np.array([0, 1., 0])))); roof_tiles(ti, mo, (xo, yo, z0), (xo, 0, z0), (tR, 0, z1), (tR, yo, z1), rng, clip=((qR, -nR), (qR+[0, .12, 0], np.array([0, 1., 0]))))
    for s, tx in ((-1, tL), (1, tR)): hip(ti, mo, (s*(xo+.02), yo-.02, z0+.012), (tx, 0, z1+.012), rng, eaves=((qL, qR), ((-xo, 0, z0), qL) if s < 0 else (qR, (xo, 0, z0))))
    P['flash'].rbox(tL-.1, tR+.1, -.17, 0., z1+.080, z1+.090, r=.002); P['flash'].rbox(tL-.1, tR+.1, -.012, 0., z1+.07, z1+.165, r=.003)
    for s in (-1, 1):
        for i in range(9): f0, f1 = i/9, min((i+1.08)/9, 1); X = lambda f: s*xo+((tL if s < 0 else tR)-s*xo)*f; zz = lambda f: z0+(z1-z0)*f; y_ = -.004-.002*(i % 2); P['flash'].add(np.array([(X(f0), y_, zz(f0)+.06), (X(f1), y_, zz(f1)+.06), (X(f1), y_, min(zz(f1)+.165, 6.56)), (X(f0), y_, min(zz(f0)+.165, 6.56))]), [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)])
    # ================= sign =================
    sign(bpy, col, F_, mats['letter'])
    c = bpy.data.curves.new('emblem', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; k = .60/647; c.extrude = .0095; c.bevel_depth = .0016
    for lp in EMB:
        lp = np.array(lp, float); n = len(lp); sp = c.splines.new('POLY'); d = np.hypot(*(np.roll(lp, -1, 0)-lp).T)       # round the traced points, keep the sharp tips
        ang = [abs(math.atan2(*np.cross(np.append(lp[i]-lp[i-1], 0), np.append(lp[(i+1) % n]-lp[i], 0))[2:3], np.dot(lp[i]-lp[i-1], lp[(i+1) % n]-lp[i]))) for i in range(n)]; T_ = np.array([(lp[(i+1) % n]-lp[i-1])/2 if ang[i] < .8 else (0, 0) for i in range(n)]); out = []
        for i in range(n):
            p0, p1, t0, t1 = lp[i], lp[(i+1) % n], T_[i], T_[(i+1) % n]; L0 = d[i]; t0 = t0/max(np.linalg.norm(t0), 1e-9)*L0 if ang[i] < .8 else (p1-p0); t1 = t1/max(np.linalg.norm(t1), 1e-9)*L0 if ang[(i+1) % n] < .8 else (p1-p0)
            for u in np.arange(6)/6: out.append((2*u**3-3*u*u+1)*p0+(u**3-2*u*u+u)*t0+(-2*u**3+3*u*u)*p1+(u**3-u*u)*t1)
        sp.points.add(len(out)-1); sp.use_cyclic_u = True
        for q, (a, b_) in zip(sp.points, out): q.co = ((a-373)*k, (342-b_)*k, 0, 1)
    c.materials.append(mats['letter']); o = bpy.data.objects.new('emblem', c); o.rotation_euler = (math.pi/2, 0, 0); o.location = (EX+.06, YWL+F_-.08-.012-.0095, 4.845); col.objects.link(o)
    # vents: frame, sloped level slats, dark box behind
    for s in (-1, 1):
        xc = s*3.055; zc = 3.838; h = .345; y = F_; vt = P['vent']
        for a, b, c_, d in ((-h, h, -h, -h+.042), (-h, h, h-.042, h), (-h, -h+.042, -h+.042, h-.042), (h-.042, h, -h+.042, h-.042)): vt.rbox(xc+a, xc+b, y-.046, y+.004, zc+c_, zc+d, r=.003)
        P['vscreen'].rbox(xc-h+.04, xc+h-.04, y-.0015, y-.0005, zc-h+.04, zc+h-.04, r=0); n = 9; p = (2*h-.084)/n
        for i in range(n):
            z = zc-h+.042+(i+.5)*p; an = math.radians(57+rng.normal(0, .7)); R = np.array([[1, 0, 0], [0, math.cos(an), -math.sin(an)], [0, math.sin(an), math.cos(an)]]); t = rng.normal(0, .0016); vt.rbox(-h+.043, h-.043, -.0375, .0375, -.0016, .0016, r=.001, xf=(R@np.array([[1, 0, 0], [0, 1, 0], [t, 0, 1.]]), np.array([xc, y-.0225, z])))
        for a in (-1, 1):
            for b_ in (-1, 1): C = M('c', 'x'); C.lathe([(0, .0032), (.005, .0026), (.0065, 0)], (0, 0, 0), ax=1, k=10); P['metal'].add(C.V[0]*[1, -1, 1]+[xc+a*(h-.021), y-.046, zc+b_*(h-.021)], C.F[0])
    # small square light on the sign band, box light and cameras on the long wall
    P['white'].rbox(2.17, 2.39, F_-.125, F_, 3.635, 3.850, r=.012, seg=3); P['lens'].rbox(2.185, 2.375, F_-.118, F_-.01, 3.622, 3.640, r=.004, a=(.55, 0, 0, 1)); P['white'].rbox(2.16, 2.40, F_-.012, F_, 3.625, 3.860, r=.004)
    def pack(x, z):                                                      # wall pack: cast body, sloped prismatic lens below, conduit stub
        g = P['white']; y1 = -.235; pr = [(0, .19), (y1+.02, .19), (y1, .165), (y1, .02), (-.02, -.07), (0, -.07)]; W_ = .225
        g.rbox(x-W_, x+W_, y1, 0., z+.015, z+.185, r=.014, seg=2); V = [(x-W_+.01, y1+.012, z+.018), (x+W_-.01, y1+.012, z+.018), (x+W_-.01, -.03, z-.15), (x-W_+.01, -.03, z-.15)]; lens_(P['lens'], V); g.rbox(x-W_+.004, x+W_-.004, -.036, 0., z-.165, z+.03, r=.004)
        for sx in (-1, 1): X = x+sx*(W_-.010); g.add([(X, y1+.012, z+.02), (X, -.03, z-.15), (X, -.03, z+.02), (X, -.03, z+.02)], [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)]); g.add([(X, y1+.012, z+.02), (X, -.03, z-.15), (X, -.03, z+.02), (X, -.03, z+.02)], [(3, 2, 1, 0) if sx > 0 else (0, 1, 2, 3)])
        for i in range(9): zz = i/8; yy = y1+.012+(-.03-y1-.012)*zz; P['lens'].rbox(x-W_+.012, x+W_-.012, yy-.004, yy+.004, z+.018-.168*zz-.004, z+.018-.168*zz+.004, r=.002, a=(.25*math.exp(-((zz-.4)/.3)**2), 0, 0, 1))
    pack(-10.26, 4.20); pack(-6.24, 5.19); pack(15.94, 5.08); pack(18.03, 4.05)
    def cam_(x, z, y=0., s=1):                                           # plain bullet camera on a round base with a short bent arm
        C = M('c', 'x'); C.lathe([(0, .030), (.030, .030), (.042, .022), (.044, 0)], (0, 0, 0), ax=1, k=24); P['white'].add(C.V[0]*[1, -1, 1]+[x, y, z], C.F[0]); P['white'].rod([(x, y-.02, z), (x, y-.07, z+.005), (x+s*.015, y-.10, z-.02)], .012, 10); d = np.array([s*.55, -.75, -.32]); d /= np.linalg.norm(d); p = np.array([x+s*.015, y-.085, z-.035]); P['white'].rod([p-d*.05, p+d*.12], .034, 20); P['white'].rod([p+d*.02, p+d*.150], .038, 20, cap=False); P['hole'].rod([p+d*.121, p+d*.123], .031, 20); P['gasket'].rod([(x, y-.001, z-.03), (x, y-.006, z-.06), (x-.004, y-.004, z-.10)], .0028, 6)
    cam_(-17.20, 4.69, 0., 1); cam_(-3.92, 3.045, -2.985, 1); cam_(4.05, 3.045, -2.985, -1); cam_(26.55, 4.72, 0., -1)
    # cleanout cap on the west pilaster, outlet boxes, conduit, hose tap, plain blue and white panels
    C = M('c', 'x'); C.lathe([(0, .046), (.030, .046), (.044, .043), (.050, .036), (.051, .012), (.056, .010), (.056, 0)], (0, 0, 0), ax=1, k=36); P['pvc'].add(C.V[0]*[1, -1, 1]+[-3.24, -2.603, .372], C.F[0]); P['pvc'].rbox(-3.24-.030, -3.24+.030, -2.603-.051, -2.603-.045, .372-.0045, .372+.0045, r=.0015)
    for x, z, y in ((-9.89, .53, 0.), (25.2, .40, 0.), (-6.9, .50, 0.), (6.96, .46, 0.)): P['grey'].rbox(x-.038, x+.038, y-.045, y, z-.062, z+.062, r=.005, seg=2); P['grey'].rbox(x-.034, x+.034, y-.052, y-.043, z-.056, z+.056, r=.004, seg=2)
    P['gal'].rod([(25.2, -.022, .46), (25.2, -.022, 1.4), (25.2, -.022, 2.72), (25.2, -.022, 4.3)], .0135, 12)
    for z in (.9, 1.8, 2.6): P['gal'].rbox(25.2-.030, 25.2+.030, -.037, -.0, z-.010, z+.010, r=.002)
    P['white'].rbox(15.80, 16.12, -.006, 0., .90, 1.52, r=.002); P['iwood'].n
    P['gal'].rod([(18.74, 0, .62), (18.74, -.06, .62), (18.74, -.085, .59)], .012, 10); P['gal'].lathe([(0, .0), (.026, 0), (.026, .008), (0, .008)], (18.74, -.05, .66), 2, 14)
    # expansion and control joint beads in the plaster
    # ================= windows and doors =================
    fr, gT, gD = P['frame'], P['glassT'], P['glassD']; y = F_+.079+.062; a, b, c_, d = WIN
    for q in frame(fr, a+.004, b-.004, c_+.003, d-.004, y, [a+(b-a)*k/4 for k in (1, 2, 3)], t=.054, d=.10): pane(gT, q[0], q[1], c_+.057, d-.058, y+.004, rng)
    P['gasket'].rbox(a, b, y-.052, y-.044, c_-.002, c_+.005, r=.002); P['gasket'].rbox(a, b, y-.052, y-.044, d-.006, d+.001, r=.002)
    for hw_, hd_, side in ((WWIN, WDOOR, 1), (EWIN, EDOOR, -1)):
        a, b, c_, d = hw_; y = .075; mx = [-13.447, -12.893] if side > 0 else [22.447, 23.0]
        for q in frame(fr, a+.004, b-(.0 if side > 0 else .004), c_+.003, d-.004, y, mx, t=.052): pane(gD, q[0], q[1], c_+.055, d-.056, y+.004, rng)
        a, b, c_, d = hd_; ld = (-11.975, -10.672) if side > 0 else (20.232, 21.535); ld = (ld[1]-1.02, ld[1]) if side > 0 else (ld[0], ld[0]+1.02); jx = ld[0]-.028 if side > 0 else ld[1]+.028
        fr.rbox(a, b, y-.05, y+.05, d-.056, d-.004, r=.003); fr.rbox(a, a+.05, y-.05, y+.05, c_, d-.056, r=.003); fr.rbox(b-.05, b, y-.05, y+.05, c_, d-.056, r=.003); fr.rbox(jx-.026, jx+.026, y-.049, y+.049, c_, d-.056, r=.003); sl = (a+.05, jx-.026) if side > 0 else (jx+.026, b-.05); fr.rbox(*sl, y-.049, y+.049, c_, c_+.10, r=.003); pane(gD, *sl, c_+.10, d-.056, y+.004, rng)
        door(P, ld[0], ld[1], c_+.012, d-.060, y-.012, side, rng); P['metal'].rbox(ld[0]-.03, ld[1]+.03, y-.07, y+.05, c_-.006, c_+.010, r=.003)
    a, b, c_, d = PWIN; y = .062
    for q in frame(fr, a+.004, b-.004, c_+.003, d-.004, y, [(a+b)/2], t=.052): pane(gT, q[0], q[1], c_+.055, d-.056, y+.004, rng)
    # sealant lines around the openings
    # ================= footing, walk, curb =================
    P['foot'].rbox(-2.74, 2.74, F_+.035, F_+.5, -.30, .090, r=.012, seg=2, res=.05, wb=.004); P['foot'].rbox(-3.72, -2.70, -2.655, -1.6, -.30, .098, r=.012, seg=2, res=.05, wb=.004); P['foot'].rbox(2.70, 3.72, -2.655, -1.6, -.30, .098, r=.012, seg=2, res=.05, wb=.004)
    return P
def blinds(P, x0, x1, y, z0, z1, rng, turn=.55, gap=None, pitch=.079):
    """Vertical blinds of 89 mm fabric slats on a track, each hanging and turned a little differently, joined by a fine chain near the foot. gap: a stretch where slats are missing or pushed aside."""
    n = int((x1-x0)/pitch); drift = rng.normal(0, .05, n).cumsum()*.35
    for i in range(n):
        x = x0+(i+.5)*pitch+rng.normal(0, .003)
        if gap and gap[0] < x < gap[1] and rng.random() < .8: continue
        an = turn+rng.normal(0, .045)+drift[i]+(rng.choice([-1, 1])*rng.uniform(.25, .6) if rng.random() < .05 else 0); sw = rng.normal(0, .005); c, s = math.cos(an), math.sin(an); u = np.linspace(-.0445, .0445, 7); z = np.linspace(z0+rng.normal(0, .003), z1, 12); U, Z = np.meshgrid(u, z); f = (z1-Z)/(z1-z0); tw = rng.normal(0, .06)*f; B = .004*(1-(U/.0445)**2)+rng.normal(0, .002)*f**2; X = U*np.cos(tw)-B*np.sin(tw); Y = U*np.sin(tw)+B
        P['blind'].grid(np.stack([x+c*X-s*Y+sw*f, y+s*X+c*Y+sw*.5*f, Z], -1), a=(rng.random(), rng.random(), 0, 1))
    P['itrim'].rod([(x0+.02, y-.02, z0+.012), (x1-.02, y-.02, z0+.012)], .0012, 5)
def interior(P, bpy, col, rng):
    """The small room behind the window and the hall behind it. Generic furnishings, seen dimly through tinted glass."""
    iw, ic, fl, wd, tr, la, me = P['iwall'], P['iceil'], P['ifloor'], P['iwood'], P['itrim'], P['ilamp'], P['imetal']
    # front room, y -2.5..0.2
    y0 = -FACE+.079+.19
    for s in (-1, 1): iw.rbox(*(sorted((s*2.60, s*2.62))), y0, -1.63, .1, 2.75, r=0, res=.6); iw.rbox(*(sorted((s*2.60, s*2.62))), -.21, .2, .1, 2.75, r=0, res=.6); iw.rbox(*(sorted((s*2.60, s*2.62))), -1.63, -.21, 2.31, 2.75, r=0, res=.6)
    iw.rbox(-2.6, WIN[0], y0-.02, y0, .1, 2.75, r=0); iw.rbox(WIN[1], 2.6, y0-.02, y0, .1, 2.75, r=0); iw.rbox(WIN[0], WIN[1], y0-.02, y0, .1, WIN[2], r=0); iw.rbox(WIN[0], WIN[1], y0-.02, y0, WIN[3], 2.75, r=0); wd.rbox(WIN[0]-.05, WIN[1]+.05, y0-.06, y0+.06, WIN[2]-.035, WIN[2]-.003, r=.006, seg=2)
    ic.rbox(-2.62, 2.62, y0-.1, .22, 2.75, 2.76, r=0); fl.rbox(-14.6, 7.5, .06, 9.2, .150, .160, r=0); fl.rbox(-2.62, 2.62, y0-.1, .06, .150, .160, r=0)      # the floor stays inside: in one piece it ran out under the porches
    # wide cased opening to the hall
    iw.rbox(-2.62, -2.05, .20, .34, .1, 2.75, r=0); iw.rbox(2.05, 2.62, .20, .34, .1, 2.75, r=0); iw.rbox(-2.05, 2.05, .20, .34, 2.42, 2.75, r=0)
    for q in ((-2.14, -2.04, .16, 2.50), (2.04, 2.14, .16, 2.50)): tr.rbox(q[0], q[1], .178, .362, q[2], q[3], r=.006, seg=2)
    tr.rbox(-2.18, 2.18, .172, .368, 2.405, 2.52, r=.006, seg=2)
    # hall, y .34..8.2, ceiling 2.95
    XA, XB, YB, ZC = -7.2, 7.4, 8.2, 2.95; ic.rbox(XA, XB, .30, YB, ZC, ZC+.01, r=0, res=1.); iw.rbox(XA, XB, YB, YB+.02, .1, ZC, r=0, res=1.); iw.rbox(XA-.02, XA, .3, YB, .1, ZC, r=0, res=1.); iw.rbox(XB, XB+.02, .3, YB, .1, ZC, r=0, res=1.); iw.rbox(XA, -2.62, .27, .30, .1, ZC, r=0, res=1.)
    iw.rbox(2.62, PWIN[0], .24, .30, .1, ZC, r=0); iw.rbox(PWIN[1], XB, .24, .30, .1, ZC, r=0); iw.rbox(PWIN[0], PWIN[1], .24, .30, .1, PWIN[2], r=0); iw.rbox(PWIN[0], PWIN[1], .24, .30, PWIN[3], ZC, r=0); iw.rbox(-2.62, 2.62, .30, .34, 2.75, ZC, r=0)
    for x in np.arange(XA+.6, XB, .605): me.rbox(x-.010, x+.010, .34, YB, ZC-.004, ZC+.001, r=.001)               # ceiling grid
    for yy in np.arange(.34+.6, YB, .605): me.rbox(XA, XB, yy-.010, yy+.010, ZC-.0035, ZC+.001, r=.001)
    tr.rbox(XA, XB, YB-.016, YB, .16, .28, r=.004); wd.rbox(-6.9, -5.95, YB-.05, YB+.01, .16, 2.26, r=.004); tr.rbox(-7.0, -6.9, YB-.03, YB, .16, 2.36, r=.005); tr.rbox(-5.95, -5.85, YB-.03, YB, .16, 2.36, r=.005); tr.rbox(-7.0, -5.85, YB-.03, YB, 2.26, 2.36, r=.005)
    # a double doorway in the back wall into a passage that is hardly lit, a plain cork board with blank sheets, hooks on a rail
    P['hole'].rbox(1.90, 3.70, YB-.004, YB-.002, .16, 2.30, r=0)
    for q in ((1.80, 1.90, .16, 2.40), (3.70, 3.80, .16, 2.40)): tr.rbox(q[0], q[1], YB-.05, YB, q[2], q[3], r=.005)
    tr.rbox(1.80, 3.80, YB-.05, YB, 2.30, 2.40, r=.005); wd.rbox(1.92, 2.78, YB-.03, YB-.012, .17, 2.29, r=.004); me.rbox(2.66, 2.70, YB-.075, YB-.03, 1.02, 1.32, r=.004)
    wd.rbox(-3.95, -2.45, YB-.03, YB, 1.30, 2.24, r=.005); P['icork'].rbox(-3.90, -2.50, YB-.034, YB-.028, 1.35, 2.19, r=0)
    for _ in range(11): u, v = rng.uniform(-3.8, -2.75), rng.uniform(1.42, 1.86); h_ = rng.choice([.20, .28, .14]); an = rng.normal(0, .03); P['itrim'].rbox(0, h_*.76, -.0385, -.0375, 0, h_, r=0, xf=(np.array([[math.cos(an), 0, -math.sin(an)], [0, 1, 0], [math.sin(an), 0, math.cos(an)]]), np.array([u, YB, v])))
    wd.rbox(-1.75, -.35, YB-.03, YB, 1.72, 1.84, r=.004)
    for k in range(7): x = -1.65+k*.20; me.rod([(x, YB-.03, 1.76), (x, YB-.075, 1.755), (x, YB-.09, 1.79)], .006, 8)
    # a row of plain stacking chairs along the back wall and two by the desk
    def chair(x, y, a):
        c, s_ = math.cos(a), math.sin(a); R = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1.]]); o_ = np.array([x, y, .16]); T = lambda V: np.asarray(V, float)@R.T+o_
        for sx in (-.22, .22): me.rod(T([(sx, -.21, 0), (sx, -.17, .42), (sx, .17, .44), (sx, .235, .82)]), .011, 10); me.rod(T([(sx, .24, 0), (sx, .15, .43)]), .011, 10)
        P['ifab'].rbox(-.225, .225, -.21, .20, .435, .475, r=.016, seg=3, xf=(R, o_)); X, Z = np.meshgrid(np.linspace(-.215, .215, 9), np.linspace(.52, .84, 7)); Y = .20+.10*(Z-.45)+.05*(1-(X/.215)**2); P['ifab'].grid(T(np.stack([X, Y, Z], -1).reshape(-1, 3)).reshape(7, 9, 3)); P['ifab'].grid(T(np.stack([X, Y+.018, Z], -1).reshape(-1, 3)).reshape(7, 9, 3), flip=True)
    for k in range(6): chair(-5.4+k*.56, 7.72+rng.normal(0, .02), rng.normal(0, .05))
    chair(-2.0, 3.1, 2.7); chair(-1.35, 3.3, 3.0); chair(4.9, 7.72, .04); chair(5.5, 7.74, -.03)
    # reception desk with a vase, console, floor lamp
    wd.rbox(-1.05, 1.25, 5.4, 6.1, .16, 1.17, r=.008, seg=2); tr.rbox(-1.12, 1.32, 5.33, 6.16, 1.17, 1.21, r=.006, seg=2)
    # recessed downlights: ring, reflector and lamp disc
    spots = [(x, yy, ZC) for x in (-5.4, -3.0, -.6, 1.8, 4.2, 6.4) for yy in (1.6, 4.0, 6.6)]+[(x, yy, 2.75) for x in (-1.5, 0., 1.5) for yy in (-1.6, -.5)]
    for x, yy, z in spots:
        me.lathe([(.088, 0.), (.084, -.006), (.070, -.006), (.066, 0.)], (x, yy, z-.0005), 2, 32); la.lathe([(0, -.001), (.066, -.001)], (x, yy, z-.001), 2, 32)
    # exit light free wall fittings: thermostat, switch plates
    for x, z in ((2.35, 1.35), (-2.35, 1.35)): tr.rbox(x-.06, x+.06, .188, .20, z-.045, z+.045, r=.004)
    # west room behind the old shop window: blinds and a plain back wall
    XC, XD = -14.8, -10.2; iw.rbox(XC, XD, 4.2, 4.22, .1, 2.8, r=0, res=1.); iw.rbox(XC-.02, XC, .2, 4.2, .1, 2.8, r=0); iw.rbox(XD, XD+.02, .2, 4.2, .1, 2.8, r=0); ic.rbox(XC, XD, .2, 4.2, 2.8, 2.81, r=0)
    blinds(P, -14.34, -12.45, .24, .98, 2.24, rng, gap=(-13.50, -13.16)); tr.rbox(-14.34, -12.45, .20, .27, 2.24, 2.29, r=.004)
    # the same blinds hang in the main window, drawn over its outer panes and gathered beside the open middle, and in the shop front on the east side
    yb = y0+.075; blinds(P, -1.90, -.50, yb, WIN[2]+.035, WIN[3]+.10, rng, turn=.72); blinds(P, 1.16, 1.90, yb, WIN[2]+.035, WIN[3]+.10, rng, turn=.60); tr.rbox(-1.95, 1.95, yb-.03, yb+.03, WIN[3]+.10, WIN[3]+.15, r=.004)
    blinds(P, PWIN[0]-.03, PWIN[0]+1.16, .37, PWIN[2]+.03, PWIN[3]+.08, rng, turn=.66); tr.rbox(PWIN[0]-.05, PWIN[1]+.05, .34, .40, PWIN[3]+.08, PWIN[3]+.13, r=.004)
    XC, XD = 19.7, 24.3; iw.rbox(XC, XD, 4.2, 4.22, .1, 2.8, r=0, res=1.); iw.rbox(XC-.02, XC, .2, 4.2, .1, 2.8, r=0); iw.rbox(XD, XD+.02, .2, 4.2, .1, 2.8, r=0); ic.rbox(XC, XD, .2, 4.2, 2.8, 2.81, r=0); fl.rbox(XC, XD, .1, 4.2, .09, .10, r=0); blinds(P, 20.24, 23.90, .26, .98, 2.24, rng); tr.rbox(20.2, 23.92, .22, .29, 2.24, 2.29, r=.004)
    for x in (-13.4, -11.6): la.lathe([(0, 0), (.066, 0)], (x, 2.2, 2.795), 2, 32); me.lathe([(.088, 0), (.066, -.006)], (x, 2.2, 2.799), 2, 32)
    return dict(spots=spots, desk=(.35, 5.75, 1.21))
