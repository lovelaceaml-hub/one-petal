"""Rusticated masonry, loggia, friezes and the observation terrace above Fort Wood.

All measurements are in the statue's local frame. Aligned to the modeled fort
and the published dimensions and elevation photographs listed in the notes.
"""
import numpy as np

GRANITE, LIMESTONE, FORT, IRON, WINDOW, ROOF = range(2, 8)
TAU = 2*np.pi


class Faces:
    """Batch panels in front elevation, then revolve to the four sides."""
    def __init__(self):
        self.patches = []
        self.types = []

    def quad(self, a, b, c, d, mat=GRANITE):
        self.patches.append([a,b,c,d])
        self.types.append(mat)

    def prism(self, x, width, z0, z1, depth0, depth1, mat=GRANITE,
              *, lip=0., slope=0., back=True):
        # y is decreasing towards the viewer, depth increases.
        x0, x1 = x-.5*width, x+.5*width
        d, D = -depth0, -depth1
        a, b, c, h = (x0,D,z0),(x1,D,z0),(x1-lip,D+slope,z1),(x0+lip,D+slope,z1)
        e, f, g, i = (x0,d,z0),(x1,d,z0),(x1-lip,d,z1),(x0+lip,d,z1)
        self.quad(a,b,c,h,mat)
        self.quad(e,a,h,i,mat)
        self.quad(b,f,g,c,mat)
        self.quad(h,c,g,i,mat)
        self.quad(e,f,b,a,mat)
        if back:
            self.quad(f,e,i,g,mat)

    def band(self, r, z0, z1, mat=GRANITE, rtop=None):
        if rtop is None:
            rtop = r
        self.quad((-r,-r,z0),(r,-r,z0),(rtop,-rtop,z1),(-rtop,-rtop,z1),mat)

    def ledge(self, r, inner, z, mat=GRANITE):
        self.quad((-r,-r,z),(r,-r,z),(inner,-inner,z),(-inner,-inner,z),mat)

    def molding(self, profile, mat=GRANITE):
        for (z0,r0), (z1,r1) in zip(profile, profile[1:]):
            self.band(r0,z0,z1,mat,r1)

    def course(self, span, depth, z0, z1, count, rng, mat=GRANITE, rough=.024):
        """Give each block its own shallow bevels, joints and projection."""
        a,b = span
        xs = np.linspace(a,b,count+1)
        xs[1:-1] += rng.uniform(-.18,.18, count-1)*min(1.,(b-a)/count)
        for x0,x1 in zip(xs,xs[1:]):
            x0 += .010
            x1 -= .010
            d = depth+rng.uniform(.006,.043)
            bevel = min(rough*.88, .05)
            a = (x0,-d,z0+.012)
            b = (x1,-d,z0+.012)
            c = (x1,-d,z1-.012)
            e = (x0,-d,z1-.012)
            p = (x0+bevel,-d-rough,z0+.012+bevel)
            q = (x1-bevel,-d-rough,z0+.012+bevel)
            r = (x1-bevel,-d-rough,z1-.012-bevel)
            s = (x0+bevel,-d-rough,z1-.012-bevel)
            self.quad(p,q,r,s,mat)
            for m, n, u, v in ((a,b,q,p),(b,c,r,q),(c,e,s,r),(e,a,p,s)):
                self.quad(m,n,u,v,mat)
                self.quad((m[0],-depth+.06,m[2]),(n[0],-depth+.06,n[2]),n,m,mat)

    def bosses(self):
        # The monumental circular motifs below the rusticated shaft.
        for x in np.linspace(-8.05,8.05,10):
            s = np.arange(20)*TAU/20
            rows = []
            for r,d in ((.81,9.45),(.84,9.62),(.79,9.69),(.57,9.78),(.20,9.83),(.001,9.84)):
                rows.append(np.stack([x+r*np.cos(s), -d+0*s, -24.33+r*np.sin(s)],axis=1))
            for a,b in zip(rows,rows[1:]):
                for i,j in zip(range(20), np.roll(np.arange(20), -1)):
                    self.quad(a[i],a[j],b[j],b[i])

    def base(self, rng):
        self.band(9.43, -29.04, -25.37)
        for i, z in enumerate(np.linspace(-28.93,-26.04,5)):
            for x0,x1 in ((-9.44,-1.12), (1.12,9.44)):
                self.course((x0,x1),9.44,z,z+.725,4+i%2,rng,rough=.041)
        self.prism(0,1.84,-28.92,-26.72,9.41,9.55,WINDOW)
        for x in (-1.12,1.12):
            self.prism(x,.43,-28.99,-26.53,9.33,9.77)
        self.prism(0,3.83,-26.72,-26.38,9.40,9.82)
        self.prism(0,3.17,-26.38,-26.17,9.40,9.70)
        for sign in (-1,1):
            x = 2.22*sign
            a,b,c = (x,-9.83,-26.47),(.0,-9.83,-25.78),(-.01*sign,-9.83,-26.47)
            # The repeated apex is discarded when batching the triangular face.
            if sign==1:
                self.quad(c,a,b,b)
            else:
                self.quad(a,c,b,b)
            for d in (-9.82,-9.72):
                p,q=(x,d,-26.45),(0.,d,-25.78)
                if sign==1:
                    self.quad(p,q,(0.,d,-25.54),(x,d,-26.21))
                else:
                    self.quad(q,p,(x,d,-26.21),(0.,d,-25.54))
            cap = [(x,-9.88,-26.21),(0.,-9.88,-25.54),
                   (0.,-9.30,-25.54),(x,-9.30,-26.21)]
            self.quad(*cap[::-sign])
        self.molding([(-25.4,9.46),(-25.26,9.57),(-25.17,9.54),(-23.45,9.50),
                      (-23.34,9.68),(-23.21,9.68),(-23.21,9.38),(-22.44,9.20),
                      (-22.31,9.17),(-22.31,9.36),(-22.16,9.36),(-22.16,8.89)])
        self.bosses()
        # Horizontal courses have larger facing stones on the centre panels.
        self.band(8.84,-22.16,-12.42,GRANITE,7.76)
        edges = np.linspace(-22.16,-17.66,7)
        for i,(a,b) in enumerate(zip(edges,edges[1:])):
            self.course((-8.74,8.74),8.83,a,b,7+i%2,rng,rough=.042)
        for i in range(6):
            a = -17.66+i*.76
            r = 8.34-i*.086
            for lo,hi in ((-r,-4.98), (-4.96,4.96),(4.98,r)):
                self.course((lo,hi),r,a,a+.76,2 if lo==-r or hi==r else 4+i%2,rng,rough=.039)
        self.molding([(-13.12,7.75),(-13.11,8.05),(-12.93,8.05),(-12.86,7.97),
                      (-12.69,7.97),(-12.58,8.18),(-12.44,8.18),(-12.44,7.68)])

    def gallery(self, rng):
        # Three openings, four pairs of piers including the outer pilasters.
        self.band(7.04,-12.48,-6.71)
        for sign in (-1,1):
            self.prism(sign*6.215,3.03,-12.48,-6.71,6.98,7.68)
            for i,a in enumerate(np.linspace(-12.45,-7.38,8)):
                self.course((4.74,7.71) if sign>0 else (-7.71,-4.74),
                            7.691,a,a+.73,1+i%2,rng,rough=.05)
        for x in (-2.93,0.,2.93):
            self.prism(x,2.66,-12.44,-6.93,7.02,7.065,WINDOW)
            self.prism(x,2.63,-12.44,-11.92,7.05,7.57,GRANITE)
            self.prism(x,2.47,-11.92,-11.827,7.05,7.57,GRANITE)
        self.prism(0.,10.0,-12.46,-11.78,7.06,7.965)
        for x in (-4.395,-1.465,1.465,4.395):
            self.prism(x,1.36,-11.81,-11.61,6.96,8.00)
            self.prism(x,1.19,-11.62,-7.58,6.98,7.935,GRANITE,lip=.055)
            for i in range(-3,4):
                t = i*.149
                self.prism(x+t,.084,-11.62,-7.54,7.907,7.965)
            self.prism(x,1.29,-7.63,-7.42,6.98,8.02)
            self.prism(x,1.57,-7.45,-7.18,6.98,8.09)
            self.prism(x,1.72,-7.19,-6.88,6.98,8.13,GRANITE,lip=-.1)
        self.molding([(-6.94,7.62),(-6.85,7.94),(-6.41,7.94),(-6.39,8.10),
                      (-6.11,8.11),(-6.04,8.26),(-5.91,8.28),(-5.48,8.59),
                      (-5.33,8.61),(-5.33,8.82),(-5.22,8.82),(-5.22,8.61),
                      (-4.95,8.61),(-4.88,8.73),(-4.72,8.73),(-4.72,8.36)])
        for x in np.linspace(-7.6,7.6,20):
            self.prism(x,.34,-6.36,-6.09,7.93,8.23,back=False)
        self.prism(0,16.72,-4.74,-4.62,7.03,8.37)
        # The terrace has a solid granite parapet with regular raised panels.
        self.prism(0,16.78,-4.75,-3.76,7.97,8.385)
        self.prism(0,16.88,-3.80,-3.70,7.93,8.45)
        for x in np.linspace(-8.16,8.16,7):
            self.prism(x,.46,-4.8,-3.51,7.90,8.49)
            self.prism(x,.52,-3.58,-3.42,7.88,8.52)
        self.ledge(8.17, 5.77,-4.68)
        self.band(6.30,-4.79,-1.19,GRANITE,6.28)
        for i,z in enumerate(np.linspace(-4.68,-1.96,5)):
            self.course((-6.31,6.31),6.34,z,z+.685,5+i%2, rng,rough=.035)
        self.prism(0,1.08,-4.67,-2.67,6.30,6.45,WINDOW)
        self.molding([(-1.5,6.22),(-1.5,6.61),(-1.34,6.61),(-1.23,6.57),
                      (-1.23,6.68),(-1.12,6.68),(-1.12,5.67)])

    def emit(self, obj):
        p = np.asarray(self.patches, dtype='f4').reshape(-1,3)
        f = np.arange(len(p), dtype='i4').reshape(-1,4)[:, [0,1,2,0,2,3]].reshape(-1,3)
        mat = np.repeat(np.asarray(self.types,dtype='u1'),2)
        for i in range(4):
            obj.part(p,f,mat,faceted=True)
            p = p[:,[1,0,2]]*[-1.,1.,1.]


def pedestal(obj):
    rng = np.random.default_rng(1729)
    faces = Faces()
    faces.base(rng)
    faces.gallery(rng)
    faces.emit(obj)
