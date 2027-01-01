"""The half-scale tower on the east side of the boulevard.

Real-space steelwork in the same map as the podium, including the parts
that run through its roof. Dimensions in metres above the plaza. Only
one quadrant is laid out here and repeated around the lift core.
"""
import numpy as np

from heart.boulevard.geometry import COPPER, GLOW, STEEL, matrix, norm

CENTER = np.array([6010., -3608., -83.18])
TURN = np.pi / 4
TIP = 541 * .3048
DINING = 110 * .3048
LOOKOUT = 460 * .3048

# Approximate outside rail of the half-scale profile. Change the slope
# at panel joints rather than revolving a straight cone about the axis.
LOWER = np.array([
    # height, outer and inner distances to the axes
    [3.3, 29.1, 18.75], [9.0, 26.2, 16.7], [14.5, 23.7, 14.7],
    [20., 21.23, 12.85], [25.5, 18.75, 11.0], [29., 17.37, 9.78],
    [34.5, 15.6, 8.35], [40., 14.1, 7.04], [45.5, 12.71, 5.8],
    [50.6, 11.52, 4.64], [55.6, 10.38, 3.49], [58., 9.83, 2.96],
    [62., 8.85, 2.5],
])
UPPER = np.array([
    [60., 8.0], [65.6, 7.22], [71., 6.52], [76.3, 5.98],
    [81.55, 5.46], [86.8, 5.07], [91.8, 4.69], [96.8, 4.41],
    [101.6, 4.17], [106.15, 3.95], [110.45, 3.74], [114.5, 3.54],
    [118.35, 3.36], [122., 3.18], [125.45, 3.01], [128.7, 2.85],
    [131.8, 2.7], [134.7, 2.56], [137.3, 2.56],
])
BRONZE = np.array([1., .333, .063])
AMBER = np.array([1., .43, .102])
HONEY = np.array([1., .535, .209])
PEARL = np.array([1., .708, .411])
WASH = 1.0


class _Iron:
    """Batch the thin steel sections, with the flood wash on each flange."""

    def __init__(self, city):
        self.city = city
        self.members = []
        self.lamps = []
        self.surfaces = []

    def member(self, a, b, width, level, hue=AMBER):
        self.members.append((a, b, width, level * hue))

    def chain(self, path, width, level, hue=AMBER):
        for a, b in zip(path, path[1:]):
            self.member(a, b, width, level, hue)

    def lamp(self, p, level, hue=HONEY, spread=.61):
        self.lamps.append((*p, *hue, level, spread))

    def panel(self, quad, colour):
        self.surfaces.append((quad, colour))

    def emit(self):
        # Two broad flanges, a darker web and narrow edges picking up
        # reflections. The four sides remain separate as the camera moves.
        a, b, w, rgb = map(np.asarray, zip(*self.members))
        d = norm(b - a)
        side = np.where((np.abs(d[:, 2]) > .88)[:, None], [1., 0., 0.], [0., 0., 1.])
        s = norm(np.cross(d, side))
        t = np.cross(d, s)
        u = s * (.5 * w[:, None])
        v = t * (.5 * w[:, None])
        # Bury the ends slightly inside the joints.
        a = a - d * (.23 * w[:, None])
        b = b + d * (.23 * w[:, None])
        edge = [u + v, -u + v, -u - v, u - v]
        # Lamps are below the girders. Outward flanges receive the strongest
        # wash, leaving bronze recesses behind the illuminated structure.
        normal = [t, -s, -t, s]
        out = a + b
        out[:, 2] = 0
        out = norm(out)
        surf, colour = map(np.asarray, zip(*self.surfaces))
        lamps = np.asarray(self.lamps)
        for k in range(4):
            turn = matrix(TURN + k * np.pi / 2)
            def world(p):
                return p @ turn + CENTER
            # Adjacent fixtures rake the frame from slightly different
            # distances. Keep the falloff fixed in the ironwork.
            mid = (a+b)*.5
            wash = (.92 + .112*np.sin(.68*mid[:,2] + k*1.17)
                    + .079*np.sin(1.17*mid[:,0] - .61*mid[:,1] + .22*mid[:,2]))
            for i, n in enumerate(normal):
                j = (i + 1) % 4
                light = (.42 + .56 * np.sum(n * out, axis=1) - .35 * n[:, 2]
                         + (.17 if i % 2 else -.03))
                tint = rgb * (wash * WASH * np.clip(light, .105, 1.35))[:, None]
                q = np.stack((a + edge[i], a + edge[j], b + edge[j], b + edge[i]), 1)
                self.city.add(world(q), GLOW, tint)
            self.city.add(world(surf), GLOW, colour * WASH)
            self.city.point(world(lamps[:, :3]), lamps[:, 3:6], lamps[:, 6] * WASH, lamps[:, 7])


def _lace(f, lo, hi, width, level, count):
    """Open Warren web between the two bright rails of a built-up beam."""
    a, b = np.asarray(lo), np.asarray(hi)
    # The first rail is already part of the corner post.
    f.member(*b, width, level * .71, BRONZE)
    nodes = np.linspace([a[0], b[0]], [a[1], b[1]], count + 1)
    # Interpolate along the rails, alternating which one carries the joint.
    path = [np.array(row[i % 2]) for i, row in enumerate(nodes)]
    f.chain(path, width * .62, level * .65)


def _web(f, a, b, c, d, width, level):
    """A diamond opening and lighter knee braces on a quadrilateral bay."""
    a, b, c, d = map(np.asarray, (a, b, c, d))
    corners = [a, b, c, d]
    joints = [(p + q) / 2 for p, q in zip(corners, corners[1:] + [a])]
    for j, corner in enumerate(corners):
        p, q = joints[j-1], joints[j]
        col = level * (1. if j % 2 else .75)
        f.member(p, q, width, col)
        # Each diagonal has its own short string of lacing angles.
        u, v = (.79*x + .21*corner for x in (p, q))
        f.member(u, v, width * .44, col * .62, HONEY)
        f.chain([p, .7*u+.3*v, .5*(p+q), .3*u+.7*v, q],
                width * .32, col * .55, BRONZE)
        f.member(corner, (u+v)/2, .48*width, col * .58, BRONZE)


def _splice(f, p, q, width):
    """Short reinforcement plates and rivet heads over the main joints."""
    axis = norm(q-p)
    front = norm(p * [1.,1.,0.])
    across = np.array([-front[1],front[0],0.])
    pad = 1.14*width
    a, b = p-.18*width*axis, p+.76*width*axis
    f.member(a, b, pad, .77, BRONZE)
    f.member(b, b+axis*.061, 1.18*width, 1.26, HONEY)
    for side in (-1, 1):
        # Never extend the fasteners past the edge of the plate.
        face = norm(front+side*across)
        for offset in (-.27, .27):
            head = (a+b)*.5 + .55*pad*face + offset*width*norm(front-side*across)
            f.member(head, head+.087*face, .138*width, 1.06, HONEY)


def _legs(f):
    # The legs point towards the four compass points on the survey.
    # Each is a hollow square truss carrying four built-up posts.
    for i, ((h, r, s), (z, t, u)) in enumerate(zip(LOWER, LOWER[1:])):
        lo = np.array([[r,r,h], [s,r,h], [s,s,h], [r,s,h]])
        hi = np.array([[t,t,z], [u,t,z], [u,u,z], [t,u,z]])
        w = .49 - h * .00325
        for j in range(4):
            k = (j+1) % 4
            outer = j in (0, 3)
            level = (1.32 if outer else .45) * (.92 + .22 * np.cos(i * 1.77))
            a, b, c, d = lo[j], lo[k], hi[k], hi[j]
            f.member(a, d, w * 1.69, 1.51 if j != 2 else .54, AMBER)
            edge = np.array([[1,1], [-1,1], [-1,-1], [1,-1]])[j]
            offset = np.r_[edge * w * .86, 0.]
            f.member(a+offset, d+offset, .162, 1.74 if j == 0 else .94, HONEY)
            # Paired diagonal structural members, then fine lacing.
            f.member(a, b, w * .8, level * .71, BRONZE)
            _web(f, a, b, c, d, w * .83, level)
            if j != 2 and i:
                _splice(f, a, d, w*1.69)
            if outer:
                _lace(f, [a, d], [.85*a+.15*b, .85*d+.15*c],
                      w*.47, level*.95, 8)
                f.lamp((a+b)*.5, .43)
        f.lamp(lo[0] + np.array([.5,.5,0.]), 1.18, PEARL, .87)


def _arches(f):
    # The spandrels are on the raked faces of the legs. The two curved
    # bands remain visibly separated when viewed obliquely from the road.
    def arc(a, r):
        x, z = r * np.sin(a), 4.8 + r * np.cos(a)
        return np.array([x, np.interp(z, LOWER[:,0], LOWER[:,1]) + .24, z])

    angles = np.linspace(-1.10, 1.10, 49)
    for r, w, e, col in ((17.,.39,1.62,HONEY), (17.36,.14,.84,AMBER),
                          (18.67,.27,1.37,AMBER), (18.98,.18,.75,BRONZE)):
        f.chain([arc(a,r) for a in angles], w, e, col)
    for i, a in enumerate(angles[:-1]):
        b = angles[i+1]
        p, q = arc(a,17.3), arc(b,17.3)
        v = arc((a+b)/2,18.75)
        f.chain([p,v,q], .149, .79)
        if i % 2 == 0:
            f.lamp(arc(a,17.05) + [0,.22,0.], .29)
    # Radial fans under the truss which carries the dining room.
    for a, b in zip(angles[::2], angles[2::2]):
        p, q = arc(a,18.89), arc(b,18.89)
        v = np.array([(p[0]+q[0])*.5,18.24,26.74])
        f.chain([p,v,q], .163, .76, HONEY)
        if abs(a) > .52:
            f.member((p+q)/2, v, .107, .45, BRONZE)
    f.member([-18.4,18.31,26.7], [18.4,18.31,26.7], .52, 1.36)


def _shaft(f):
    for i, ((h, r), (z, t)) in enumerate(zip(UPPER, UPPER[1:])):
        a, b = np.array([[-r, r, h], [r, r, h]])
        c, d = np.array([[t, t, z], [-t, t, z]])
        w = .117 + .025*r
        level = 1.12 + .36 * np.cos(i * 1.52)
        # Four tapered girders define the long silhouette. In the upper
        # half they close toward the elevator enclosure but never merge.
        f.member(b, c, 2.22*w, 1.78, AMBER)
        _splice(f, b, c, 2.22*w)
        f.member(a, b, .95*w, .89, BRONZE)
        f.member(a+[0.,0.,.26], b+[0.,0.,.26], .099, .67, HONEY)
        for p, q, s, v in ((a,d,b,c), (b,c,a,d)):
            # Narrow repeating lattice woven just inside each corner.
            da, db = p*.887 + s*.113, q*.887 + v*.113
            _lace(f, [p,q], [da,db], .66*w, 1.25, 8)
        # Side-by-side webs on the lower, wider stretch of the shaft.
        if i < 9:
            m, n = (a+b)/2, (c+d)/2
            f.member(m, n, .72*w, .95, BRONZE)
            _web(f, a, m, n, d, w, level)
            _web(f, m, b, c, n, w, level)
        else:
            _web(f, a, b, c, d, w, 1.19 * level)
        f.lamp(b + [.17,.17,0.], .59+.18*np.cos(i*2.53))
        if i % 3 == 0:
            f.lamp((a+b)/2 + [0.,.10,.06], .22)
    # The small collar at the shaft's change in slope.
    _rim(f, 4.74, 94.44, .43, .49)
    _rim(f, 4.9, 94.83, .125, 1.45, HONEY)


def _rim(f, r, h, thick, level, hue=AMBER, reach=0.):
    """One side each of a sloped cornice, straight band or flared apron."""
    v, z = r + reach, h + thick
    f.panel([[-r,r,h], [r,r,h], [v,v,z], [-v,v,z]], hue * level)


def _deck(f, h, r, deep, size, bays):
    # Cantilevered beams beneath the sill, visible from the low camera.
    bottom = h-deep
    _rim(f, .82*r, bottom, deep * .61, .135, BRONZE, .167*r)
    _rim(f, .987*r, bottom + deep*.61, deep*.39, .34, AMBER)
    _rim(f, r, h-.35, .27, .99, HONEY)
    _rim(f, r+.04, h-.08, .165, 1.94, PEARL)
    _rim(f, r, h+.085, .34, .52, BRONZE, -.23)
    for x in np.linspace(-.97, .97, bays+1):
        a, b = [x*r*.82, .82*r+.02, bottom], [x*r, r, h-.29]
        f.member(a, b, .179, 1.07)
        f.lamp(b, .36)
    # Window reflections are split between a warmer ceiling and cool
    # glass. The lights sit back inside the row of arched bays.
    width = r - .32
    top = h + size
    xx = np.linspace(-width, width, bays+1)
    sill, head = h+.47, top-.19
    for i, (a,b) in enumerate(zip(xx,xx[1:])):
        y = width-.15
        glow = .5 + .5*np.sin(2.17*i + h)*np.cos(.81*i + .41*h)
        warm = BRONZE * (.16 + .79 * glow**2.8)
        cold = np.array([.012,.034,.087]) * (.61 + .79 * np.sin(.7*i)**2)
        for low, high, tint in ((h+.08, sill, .25*BRONZE), (sill, sill+.64, cold+.28*warm),
                                (sill+.64, top-.92, cold+.66*warm),
                                (top-.92, head, cold+1.33*warm), (head, top, .37*BRONZE)):
            f.panel([[a,y,low],[b,y,low],[b,y,high],[a,y,high]], tint)
        f.member([a,width,h+.28], [a,width,top-.16], .182, .76, AMBER)
        if r > 8:
            # A second, slimmer frame just in front of the glass.
            f.member([a,width+.12,sill], [a,width+.12,head], .086, 1.21, HONEY)
            t = np.linspace(0.,np.pi,9)
            arch = [[(a+b)/2+(b-a)*.5*np.cos(v), width+.08,
                     top-.83+.53*np.sin(v)] for v in t]
            f.chain(arch, .12, .93, HONEY)
            room = (a+b)*.5
            if glow > .22:
                f.lamp([room,y+.064,top-.79], .23+.4*glow, PEARL, .46)
            if r > 13:
                # A suggestion of table light and the projecting cast rail.
                f.lamp([room+.18,y+.047,sill+1.05], .11+.17*glow, AMBER)
                f.member([a,r+.08,sill+.74], [b,r+.08,sill+.74], .098, .58)
                f.member([a,r+.04,sill+.06], [a,r+.08,sill+.74], .118, .79, HONEY)
                f.chain([[a,r+.03,sill+.02], [room,r+.08,sill+.73],
                         [b,r+.03,sill+.02]], .064, .48, BRONZE)
                if i % 4 == 2:
                    f.lamp([a,r+.1,sill+.76], .27, PEARL)
    _rim(f, r-.03, h+.32, .24, .39, AMBER)
    _rim(f, r-.07, top-.21, .32, .53, AMBER)
    _rim(f, r, top+.1, .18, 1.51, HONEY)
    _rim(f, r, top+.27, .52, .44, BRONZE, -.58)
    _rim(f, r-.56, top+.79, .135, .93)
    # Thin guardrail with the slim uprights ending at the rail.
    f.member([-r+.65,r-.65,top+1.62], [r-.65,r-.65,top+1.62], .091, .62)
    for x in np.linspace(-r+.65, r-.65, 2*bays, endpoint=False):
        f.member([x,r-.65,top+.89], [x,r-.65,top+1.62], .069, .36, HONEY)
    # Cantilever soffit, roof, and the narrow lower lip of each cornice.
    for z, w, v in ((bottom,.82*r,.054), (top+.88,r-.60,.094)):
        f.panel([[0.,w,z], [w,w,z], [w,0.,z], [0.,0.,z]], BRONZE*v)
    for z, w, v in ((h-.35, r, .33), (top-.21,r-.06,.24), (h+.54,r-.03,.31)):
        u = w - .75
        f.panel([[-w,w,z], [w,w,z], [u,u,z], [-u,u,z]], BRONZE*v)
    # Small access sheds and steps break up the flat roof of the lower deck.
    if r > 13:
        for x in (-13.9, -11.55, 9.2, 11.55):
            y, z = width-4.55, top+.89
            f.panel([[x,y,z], [x+1.96,y,z], [x+1.96,y,z+.78], [x,y,z+.78]], .14*BRONZE)
            f.panel([[x,y,z+.78], [x+1.96,y,z+.78],
                     [x+1.96,y-2.1,z+.78], [x,y-2.1,z+.78]], .26*BRONZE)
            for a in (x, x+1.96):
                f.panel([[a,y,z], [a,y-2.1,z], [a,y-2.1,z+.78], [a,y,z+.78]], .078*AMBER)
            for q in (.2,.38,.56):
                f.member([x+.15,y+.04,z+q], [x+1.81,y+.04,z+q], .079, .24)


def _elevators(f):
    # Tall narrow guide rails, behind the exterior trusses.
    for h, z, half, n in ((.13, 30.9, 2.28, 10), (34., 58., 1.9, 8),
                           (61., LOOKOUT, 1.33, 24)):
        for u in (-half, .83*half):
            f.member([u,half,h], [u,half,z], .179, .63, BRONZE)
        zs = np.linspace(h, z, n+1)
        for i, (a,b) in enumerate(zip(zs,zs[1:])):
            q = half * .955
            y = half - .106
            colour = BRONZE * (.079 + .086*np.sin(i*2.37)**2) + [.009,.01,.019]
            f.panel([[-q,y,a], [q,y,a], [q,y,b], [-q,y,b]], colour)
            f.member([-half,half,a], [half,half,a], .116, .38)
            f.member([-half,half,a], [0.,half,b], .128, .47, HONEY)
            f.member([0.,half,b], [half,half,a], .128, .47, HONEY)
            if i % 2 == 0:
                f.lamp([.46,half+.25,a+.3], .125, AMBER)


def _summit(f):
    h = LOOKOUT
    _deck(f, h-1.2, 4.86, 2.6, 2.64, 10)
    # The rollover of the protective mesh follows a chamfered plan.
    r, a = 4.27, h + 2.31
    corner = r*.69
    path = np.array([[-corner, r, a], [corner, r, a], [r, corner, a]])
    for i, n in enumerate((19,6)):
        x, y = path[i:i+2]
        shift = np.array([0.,0.,a])
        for j, point in enumerate(np.linspace(x, y, n, endpoint=False)):
            def rim(s, z):
                return (point-shift)*s + [0.,0.,a+z]
            f.chain([point, rim(1.,1.09), rim(.94,1.65), rim(.81,2.18), rim(.63,2.37)],
                    .144 if j % 6 == 0 else .071, .77)
        for dz, w, e, t in ((.36,.073,.49,1.), (1.02,.111,1.23,1.), (1.62,.074,.64,.94),
                             (2.34,.196,1.23,.63)):
            f.member((x-shift)*t+[0.,0.,a+dz], (y-shift)*t+[0.,0.,a+dz], w, e, HONEY)
    _rim(f, r*.63, a+2.29, .32, 1.35)
    _rim(f, r*.63, a+2.6, 1.57, .29, AMBER, -.73)
    _rim(f, r*.63-.73, a+4.17, .26, 1.13, HONEY)
    for x in np.linspace(-r*.6,r*.6,7):
        f.member([x,r*.63,a+2.58], [.76*x,r*.63-.73,a+4.21], .106, .58, HONEY)
    # Cap the lift and observation cabin beneath the crown.
    f.panel([[0.,0.,a+4.35], [0.,2.,a+4.35], [2.,2.,a+4.35],
             [2.,0.,a+4.35]], .14*AMBER)
    # Tapering lattice around the antenna housing, with no lateral aerials.
    stations = ((146.9,1.37),(148.11,1.34),(149.29,1.15),(150.66,.91),
                (152.22,.73),(153.91,.62),(155.53,.56),(157.22,.51),
                (158.78,.41),(160.35,.33),(161.83,.28))
    for i, ((a,b),(c,d)) in enumerate(zip(stations,stations[1:])):
        u,v = [-b,b,a],[b,b,a]
        x,y = [-d,d,c],[d,d,c]
        f.member(v,y,.136,1.04)
        f.member(u,v,.118,.62,BRONZE)
        if i < 5:
            f.chain([u,[0.,d,c],v],.101,.91,HONEY)
        else:
            f.member(u,y,.091,.92,HONEY)


def _spire(c):
    for a, b, r, u, e in ((145.4,147.7,1.32,1.27,.37),
                          (147.7,148.2,1.31,1.28,1.19),
                          (148.2,150.5,.77,.41,.092),
                          (150.5,154.6,.39,.32,.21),
                          (154.6,157.4,.31,.29,.42),
                          (157.4,161.,.27,.24,.18),
                          (161.,TIP-.34,.27,.174,.89)):
        c.pipes(CENTER+[0.,0.,a], CENTER+[0.,0.,b], r, GLOW, e*AMBER*WASH, 16, top=u)
    red = np.array([1.,.052,.017])
    c.pipes(CENTER+[0.,0.,TIP-.34], CENTER+[0.,0.,TIP], .186, GLOW, red*1.2, 12, top=.06)
    c.point(CENTER+[0.,0.,TIP-.1], red, .91, .97)


def tower(c):
    """Add one surveyed Strip landmark to the existing City object."""
    f = _Iron(c)
    _legs(f)
    _arches(f)
    _deck(f, DINING-2.7, 19.56, 4.08, 4.81, 24)
    _deck(f, 57.8, 10.43, 2.61, 3.14, 16)
    _shaft(f)
    _elevators(f)
    _summit(f)
    f.emit()
    # Stone footings continue down through the slab of the host building.
    for k in range(4):
        rot = matrix(TURN+k*np.pi/2)
        p = np.array([24.9,24.9,0.]) @ rot + CENTER
        c.block(p, [12.5,12.5], 3.14, COPPER, (.87,.58,.33), TURN)
        c.block(p+[0.,0.,3.12], [12.71,12.71], .63, STEEL, (.91,.62,.37), TURN)
    _spire(c)
