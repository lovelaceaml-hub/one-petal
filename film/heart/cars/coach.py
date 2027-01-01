"""Lofted sheet metal, glazed cabin and running gear of the independent vehicle designs.

All dimensions are in metres. Each design builds one reusable mesh. The coarse
opaque copy for the shadow renderer is sampled from the same curved panels.
"""
from math import cos, sin, pi
import numpy as np
from scipy.interpolate import PchipInterpolator
from .fleet import DESIGNS

PAINT, RUBBER, GLASS, CHROME, TRIM, LIGHT, RED, SPORT, GRILLE, INK, RIM, CABIN, LENS, SKY, SATIN, WINE = range(16)


def points(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)


def ease(x):
    t = np.clip(x,0,1)
    return t*t*(3-2*t)


def span(lo,hi,n):
    return np.linspace(lo,hi,n)


def stations(lo,hi,n):
    return (lo+hi)*.5+(hi-lo)*.5*np.cos(span(pi,0,n))


def sqr(x):
    return x*x


def units(x):
    return x/np.maximum(1.e-10,np.linalg.norm(x,axis=-1,keepdims=True))


def faces(m,n):
    k = np.arange(m*n,dtype=np.int32).reshape(m,n)[:-1,:-1].ravel()
    return np.column_stack((k,k+1,k+n+1,k+n))


class Parts:
    def __init__(self):
        self.v,self.q,self.p,self.n = [],[],[],0
        self.low,self.lq,self.ln = [],[],0

    def grid(self,p,material,flip=False,shadow=False):
        rows,cols = p.shape[:2]
        q = faces(rows,cols)
        if flip:
            q = q[:,::-1]
        self.v.append(p.reshape(-1,3))
        self.q.append(q+self.n)
        self.n += p.size//3
        self.p.append(np.broadcast_to(material,(rows-1,cols-1)).ravel())
        if shadow:
            # Views into the car are dark. The daylight walkers see the whole
            # canopy as an occluder, including the deeply tinted glass roof.
            def ix(n,k):
                return np.unique(np.rint(span(0,n-1,min(k,n))).astype(int))
            a,b = shadow
            pv = p[ix(rows,a)][:,ix(cols,b)]
            q = faces(*pv.shape[:2])
            self.low.append(pv.reshape(-1,3))
            self.lq.append((q[:,::-1] if flip else q)+self.ln)
            self.ln += pv.size//3

    def tube(self,path,radius,material,sides=6):
        p = np.asarray(path,float)
        tangent = units(np.gradient(p,axis=0))
        axis = np.eye(3)[np.argmin(np.abs(tangent[0]))]
        normals = []
        for d in tangent:
            axis = units(axis - d*np.dot(d,axis))
            normals.append(axis)
        n = np.array(normals)
        b = np.cross(tangent,n)
        a = span(0,2*pi,sides+1)[None,:,None]
        r = np.broadcast_to(np.asarray(radius,float),(len(p),))[:,None,None]
        self.grid(p[:,None]+r*(n[:,None]*np.cos(a)+b[:,None]*np.sin(a)),material)

    def cushion(self,xyz,radii,material,tilt=0.,shadow=False,power=.43,res=12,yaw=0.):
        """Seats, trim, soft mirror covers. The poles are on the vertical axis."""
        def sp(x):
            return np.sign(x)*np.abs(x)**power
        q,a = span(-pi*.4997,pi*.4997,res//2+1)[:,None],span(-pi,pi,res+1)[None]
        x,y,z = sp(np.cos(a))*sp(np.cos(q))*radii[0],sp(np.sin(a))*sp(np.cos(q))*radii[1],sp(np.sin(q))*radii[2]
        X,Z = x*cos(tilt)+z*sin(tilt),z*cos(tilt)-x*sin(tilt)
        xyzs = points(X*cos(yaw)-y*sin(yaw),X*sin(yaw)+y*cos(yaw),Z)+xyz
        self.grid(xyzs,material,shadow=shadow)

    def finish(self):
        v,q,paint = np.concatenate(self.v),np.concatenate(self.q),np.concatenate(self.p)
        v0,q0 = np.concatenate(self.low),np.concatenate(self.lq)
        tri = np.concatenate([q0[:,[0,1,2]],q0[:,[0,2,3]]])
        assert np.isfinite(v).all() and len(q)==len(paint)
        assert q.min()>=0 and q.max()<len(v)
        assert np.abs(v0).max()<4.
        return v.astype('f4'),q.astype('i4'),paint.astype('i4'),np.int16(np.rint(v0*8000)),tri.astype('i4')


class Coach:
    def __init__(self,kind):
        c = self.car = DESIGNS[kind]
        self.id = c.pattern
        self.van = c.pattern==6
        self.electric = c.pattern in (0,3,5)
        self.tall = c.height>1.55
        self.sports = c.pattern in (1,2)
        self.h = c.length*.5
        self.w = c.width*.5
        self.axle = c.wheelbase*.5
        self.floor = .182 if self.tall else .14
        self.deck = c.waist+.085
        self.bow = self.h-.392
        self.tail = -self.h+.348
        self.a = c.rafters[0]
        self.b = c.rafters[1]
        self.p = Parts()
        self.shoulder = PchipInterpolator(
            [self.tail,-self.axle,-.5,.69,self.axle,self.bow],
            [self.deck,c.waist+.055,c.waist+.009,c.waist-.016,c.waist-.009,c.hood+.058])
        self.width = PchipInterpolator(
            [self.tail,-self.axle,-.62,.45,self.axle,self.bow],
            [.948,1.,.977,.971,.996,.943])

    @property
    def ends(self):
        return ((-1,self.tail,self.deck),(1,self.bow,self.car.hood+.058))

    def wheel_x(self,direction):
        return self.axle*direction+.041

    def edge(self,x):
        return self.shoulder(x)

    def arch(self,x):
        centre = np.abs(np.abs(x-.041)-self.axle)
        a = self.car.tyre+.047
        arc = np.sqrt(np.maximum(0.,a*a-sqr(centre)))+self.car.tyre-.006
        return self.floor+(arc-self.floor)*ease((a+.035-centre)/.054)

    def side_width(self,x,z):
        low = self.floor
        t = np.clip((z-low)/(self.edge(x)-low),0,1)
        curve = np.interp(t,[0,.06,.115,.21,.52,.58,.76,.845,.92,.98,1.],
                          [.895,.949,.964,.958,.984,.993,1.0,.998,.987,.961,.914])
        arch_dist = np.hypot(np.abs(x-.041)-self.axle,z-self.car.tyre)
        flare = .018*np.exp(-sqr((arch_dist-self.car.tyre-.092)/.085))
        bevel = .011*np.exp(-sqr((z-.315-.031*(self.h-x))/.052))
        return self.w*self.width(x)*curve+(flare-bevel)*np.sin(t*pi)

    def flank(self,x,z,d,over=0.):
        return points(x,d*(self.side_width(x,z)+over),z)

    def endcap(self,d,u,t,over=0.):
        """Front/rear bumper: u across, t from sill to shoulder."""
        x,z = (self.bow,self.car.hood+.058) if d==1 else (self.tail,self.deck)
        dx = self.h-abs(x)
        a = np.abs(u)
        # Keep the corners tangent to the flanks. Small undercuts mark
        # the impact beam, and the lower lip curls back beneath the car.
        profile = np.interp(t,[0,.055,.11,.205,.33,.48,.72,.925,1],
                            [-.101,-.042,-.034,-.055,-.019,0,-.037,-.056,-.109])
        z0 = self.floor+(z-self.floor)*t-(.051 if d==1 else -.017)*(1-a*a)*t*t
        f = np.sqrt(np.clip(1-a**6,0,1))
        s = d*(self.h-dx*(1-f)-.065*a*a*f+f*profile+over)
        w = self.side_width(x,self.floor+(z-self.floor)*t)
        return points(s,w*u,z0)

    def flanks(self):
        c,p = self.car,self.p
        xt = span(self.tail,self.bow,83)
        r = c.tyre+.047
        for direction in (-1,1):
            centre = self.wheel_x(direction)
            xt = np.r_[xt,centre+r*np.cos(span(0,pi,43)),centre+np.array([-.035,-.017,.0,.018,.035])+r,
                       centre+np.array([-.035,-.017,.0,.018,.035])-r]
        x = np.unique(np.round(np.clip(xt,self.tail,self.bow),7))[None,:]
        low,high = self.arch(x), self.edge(x)
        t = np.array([0,.04,.062,.108,.14,.21,.295,.401,.52,.58,.68,.74,.815,.864,.905,.92,.945,.962,.98,.99,1.])[:,None]
        z = low+t*(high-low)
        for d in (-1,1):
            side = self.flank(x,z,d)
            k = np.where((z[:-1,:-1]<self.floor+(.082 if self.tall else .047)),TRIM,PAINT)
            p.grid(side,k,flip=d>0,shadow=(7,32))
            # The arch has a rolled lip, a dark inner liner and a flat sill below.
            q = side[0]
            offsets = np.array([.0,.005,-.013,-.057,-.327])[:,None]
            rim = q[None]+points(0,d*offsets,np.array([.0,-.009,-.015,-.007,.012])[:,None])
            p.grid(rim,np.array([TRIM if self.tall else PAINT,TRIM,RUBBER,RUBBER])[:,None],
                   flip=d<0,shadow=(3,27))
            p.grid(np.stack([rim[-1],points(x[0],d*.425,.184)]),RUBBER,flip=d<0,shadow=(2,21))
            # Restricted to the upper half of each opening to avoid running into the sill.
            for e in (-1,1):
                arc = span(-.34,pi+.34,39)[None]
                rr = r+np.array([-.009,.0,.007,.028,.035,.045])[:,None]
                rx = self.wheel_x(e)+rr*np.cos(arc)
                rz = c.tyre-.006+rr*np.sin(arc)
                cap = self.flank(rx,rz,d,np.array([-.016,.006,.011,.013,.007,.0])[:,None])
                p.grid(cap,TRIM if self.tall else PAINT,flip=d<0)
            # Door shut lines, handles and lower sill brightwork.
            rear = min(-.84,c.rear_window+.48)
            front = c.windshield-.157
            center = -.226 if not self.van else .106
            for j,l in enumerate((rear,center,front)):
                h = self.floor+.103
                u = span(0,1,27)
                v = l + ((.165 if j==0 else .044 if j==2 else -.062)*sqr(1-u))
                y = h+u*(self.edge(v)-h)
                y = np.maximum(y,self.arch(v)+.056)
                p.tube(self.flank(v,y,d,.0),.004,INK)
                if j==2:
                    continue
                xx = l+.205
                zz = self.edge(xx)-.099
                yy = self.side_width(xx,zz)
                p.cushion((xx,d*(yy+.001),zz),(.106,.009,.022),INK,res=12)
                p.cushion((xx,d*(yy+.009),zz+.004),(.094,.013,.016),SATIN if self.sports else PAINT,res=12)
            sx = span(self.wheel_x(-1)+r+.09,self.wheel_x(1)-r-.09,20)
            p.tube(self.flank(sx,self.floor+.064,d,.0),.009,SATIN if self.tall else TRIM)
        p.grid(points(np.array([-self.bow,self.bow])[None,:],np.array([-.5,.5])[:,None],.176),RUBBER,flip=True,shadow=(2,2))

    def bumpers(self):
        p = self.p
        for d,x,z in self.ends:
            u = stations(-1,1,65)[None,:]
            t = np.array([0,.025,.055,.091,.11,.149,.205,.261,.33,.41,.48,.56,.68,.72,.79,.875,.925,.96,.98,1])[:,None]
            k = np.where(t[:-1]<(.149 if self.tall else .109),TRIM,PAINT)
            p.grid(self.endcap(d,u,t),k,flip=d<0,shadow=(6,19))
            p.grid(np.stack([self.endcap(d,u[0],0.), points(x,u[0]*.745,.176)]),
                   RUBBER,flip=d>0,shadow=(2,12))
            # End panels curve toward the rain channels. The outer edge of each
            # mirror is just inside the maximum measurable width of the car.
            self.lamps(d)

    def lamps(self,d):
        """Independent running-light signatures over fitted lenses and cutouts."""
        p,k = self.p,self.id
        def patch(lo,hi,a,b,mat,offset=.006,rake=0.,rounded=.0,taper=0.,repeat=15):
            u = stations(0,1,repeat)[None]
            v = np.array([0.,.12,.36,.64,.88,1.])[:,None]
            corner = rounded*(1.-np.sqrt(np.maximum(0.,1.-sqr(2*v-1))))
            y = lo+(hi-lo)*(u+corner*(1-2*u)+taper*(.5-u)*(v-.5))
            z = a+(b-a)*v+rake*(u-.5)
            p.grid(self.endcap(d,y,z,offset+.0015*np.sin(v*pi)),mat,flip=d*(hi-lo)<0)
        def line(lo,hi,t,h,mat,offset=.009,rake=0):
            patch(lo,hi,t-h*.5,t+h*.5,mat,offset,rake,.044)
        front = d>0
        if front:
            # Air dam, louvres, and an anodized lower lip.
            j = [.61,.47,.54,.64,.59,.68,.53,.54][k]
            top = [.365,.429,.393,.383,.446,.329,.355,.378][k]
            patch(-j,j,.13,top,GRILLE,.006,.0,.045,.22 if k in (0,1,2,5) else -.2)
            for h in np.linspace(.17,top-.048,4):
                line(-j+.039,j-.039,h,.014,TRIM)
            line(-j+.014,j-.014,.13,.021,SATIN if self.tall else SPORT)
            if not self.electric:
                w = [.0,.45,.47,.0,.407,.0,.50,.44][k]
                g = .49 if k!=7 else .38
                patch(-w,w,g,.856,SPORT,.007,.0,.09,.29 if k==1 else -.21)
                patch(-w+.026,w-.026,g+.021,.826,GRILLE,.011,.0,.074,.22 if k==1 else -.14)
                if k in (4,7):
                    for y in span(-w+.064,w-.064,15):
                        patch(y-.009,y+.009,g+.064,.79,SATIN,.013,0,0,0,3)
                else:
                    for h in span(g+.062,.77,4):
                        line(-w+.061,w-.061,h,.011,SATIN,.014)
                line(-w,w,.85,.018,CHROME,.016)
            elif k==3:
                line(-.85,.85,.805,.146,SPORT,.006)
                line(-.84,.84,.855,.019,LIGHT,.012)
            elif k==5:
                line(-.63,.63,.816,.028,SPORT,.006)
            # Body colour continues between the low apertures on the EVs.
            for e in (-1,1):
                shift = [.12,.068,.055,.0,.065,.021,.056,.029][k]
                a = [.486,.474,.481,.53,.402,.502,.503,.435][k]
                b = [.938,.942,.936,.917,.949,.935,.955,.946][k]
                high = [.835,.84,.826,.85,.844,.884,.834,.84][k]
                low = high-[.136,.168,.133,.137,.151,.091,.143,.163][k]
                patch(e*a,e*b,low,high,SPORT,.01,shift,.066)
                patch(e*(a+.021),e*(b-.025),low+.018,high-.026,LENS,.014,shift,.06)
                line(e*(a+.013),e*(b-.018),high-.025,.027,LIGHT,.018,shift)
                for j in range(3):
                    h = (high+low)*.5-.011
                    u = .56+.079*j
                    line(e*u,e*(u+.047),h+shift*((u-a)/(b-a)-.5),.033,CHROME,.017)
                if k in (3,4,5,7):
                    patch(.761*e,.898*e,.314,low-.034,GRILLE,.011,-.044,.12,.07)
                    patch(.842*e,.869*e,.356,low-.05,LIGHT,.016,.0,.21)
                    if k!=3:
                        line(.741*e,.861*e,low-.074,.024,LIGHT,.014,.007)
                else:
                    patch(.632*e,.858*e,.198,.482,SPORT,.008,.073,.067,.17)
                    patch(.714*e,.823*e,.236,.44,GRILLE,.011,.063,.13,.66)
                    line(.658*e,.835*e,.462,.016,SATIN,.012,.071)
        else:
            # Recessed panel holds a deliberately blank nameless insert.
            center = .448 if k!=3 else .415
            patch(-.257,.257,center-.109,center+.094,TRIM,.006,.0,.075)
            patch(-.225,.225,center-.079,center+.062,SATIN,.011,.0,.056)
            line(-.78,.78,.159,.022,SATIN,.005)
            q = [.807,.808,.827,.784,.835,.808,.778,.866][k]
            joined = k in (0,3,5,6,7)
            if joined:
                line(-.84,.84,q,.106,SPORT,.006)
                line(-.823,.823,q+.018,.041,RED,.009)
            for e in (-1,1):
                tilt = [.074,.122,.085,-.004,.092,.038,.008,.04][k]
                a = .324 if not joined else .489
                patch(a*e,.958*e,q-.117,q+.067,WINE,.012,tilt,.079,.19)
                patch((a+.012)*e,.931*e,q-.095,q+.052,RED,.016,tilt,.075,.182)
                line((a+.058)*e,.916*e,q-.037,.025,WINE,.021,tilt)
                line(.597*e,.802*e,q-.069+tilt*.04,.025,LIGHT,.024,tilt*.28)
                if k in (3,4,6,7):
                    patch(.804*e,.935*e,q-.294,q-.049,WINE,.011,.055,.14,-.535)
                    patch(.84*e,.91*e,q-.267,q-.039,RED,.015,.053,.21,-.279)
                line(.60*e,.84*e,.267,.033,RED,.009,.020)
                if k in (1,2,4,7):
                    patch(.55*e,.813*e,.099,.201,SATIN,.011,.018,.118)
                    patch(.572*e,.795*e,.118,.18,INK,.016,.011,.107)

    def base(self,d):
        return self.car.windshield if d==1 else max(self.tail+.035,self.car.rear_window)

    def roof_edge(self,d):
        return self.b if d==1 else max(self.a,self.base(-1)+.137)

    def cabin(self,f,t):
        """Two rail curves interpolate front and rear door pillars."""
        x0 = self.base(-1)*(1-f)+self.base(1)*f
        x1 = self.roof_edge(-1)*(1-f)+self.roof_edge(1)*f
        q = (.044 if self.tall else .069)*np.sin(t*pi)
        x = x0*(1-t)+x1*t+q*(2*f-1)
        base = self.edge(x0)
        roof = self.car.height-.076-(.045 if self.tall else .077)*sqr(2*f-1)
        y = self.side_width(x0,base)*(1-t)+self.w*(.787+.033*np.sin(pi*f))*t+.024*np.sin(t*pi)
        z = (1-t)*base+t*roof+.022*np.sin(pi*t)
        return points(x,y,z)

    def shield(self,d,u,t):
        x,y,z = np.moveaxis(self.cabin(.5+d*.5,t),-1,0)
        # The windscreen wraps around the car and the leading edge of the roof.
        s = (1-u*u)
        return points(x+d*s*(.109+.045*np.sin(t*pi)),y*u,z+s*(.036+.017*t))

    def bonnet(self,d,u,t):
        x = (self.bow if d>0 else self.tail)
        pos = (1-t)*self.base(d)+t*x
        root = self.shield(d,u,0.)
        tip = self.endcap(d,u,1.)
        real = self.edge(pos)
        sg = (1-t)*self.edge(self.base(d))+t*self.edge(x)
        sw = self.side_width(pos,real)-(1-t)*self.side_width(self.base(d),self.edge(self.base(d)))-t*self.side_width(x,self.edge(x))
        # Raised shoulder lines by the lamps catch the sun.
        rib = (.023*np.exp(-sqr((np.abs(u)-(.674+t*.09))/.12))+.011*(1-u*u))*np.sin(pi*t)
        return root*(1-t[...,None])+tip*t[...,None]+points(0,sw*u,real-sg+rib)

    def greenhouse(self):
        p,c = self.p,self.car
        for d in (-1,1):
            u,t = stations(-1,1,45)[None],stations(0.,1.,16)[:,None]
            b = self.bonnet(d,u,t)
            p.grid(b,PAINT,flip=d>0,shadow=(6,13))
            for e in (-1,1):
                p.tube(self.bonnet(d,e*(.752+t[:,0]*.086),t[:,0]),.0033,TRIM)
            p.tube(self.bonnet(d,u[0],np.full_like(u[0],.982)),.0035,INK)
            # Rubber gasket and painted pillars are part of the glass surface.
            u,t = stations(-1,1,43)[None],stations(0,1,22)[:,None]
            y,r = np.abs(u[:,:-1]+u[:,1:])*.5,(t[:-1]+t[1:])*.5
            g = np.where((y<.915)&(r>.046)&(r<.956),GLASS,
                         np.where((y<.958)&(r>.021),SPORT,PAINT))
            u = u-.029*u**5*sqr(2*t-1)*(1-np.abs(u)**14)
            p.grid(self.shield(d,u,t),g,flip=d<0,shadow=(7,12))
            if d>0:
                for e in (-1,1):
                    path = self.shield(1,span((e-1)*.42+.072,(e-1)*.42+.75,17),span(.063,.093,17))
                    p.tube(path,.008,TRIM)
            else:
                q = self.shield(d,span(-.259,.259,15),.888)
                p.tube(q,.012,RED)
                if self.tall:
                    q = self.shield(d,span(-.992,.992,29),.989)
                    lip = q[None]+np.array([[.018,0,0],[-.081,0,.008],[-.117,0,.007],[-.13,0,-.024],[-.077,0,-.042]])[:,None]
                    p.grid(lip,SPORT if self.electric else PAINT,flip=False,shadow=(3,10))
        u,t = stations(-1,1,39)[None],stations(0.,1.,32)[:,None]
        cap = self.top(u,t)
        g = np.abs((u[:,:-1]+u[:,1:])*.5)
        f = (t[:-1]+t[1:])*.5
        paint = np.where((g<.876)&(f>.059)&(f<.961)&c.glass,
                         np.where((g<.832)&(f>.09)&(f<.92),SKY,SPORT),
                         PAINT)
        p.grid(cap,paint,flip=True,shadow=(8,9))
        for d in (-1,1):
            p.tube(self.top(.927*d,span(.06,.98,22)),.005,TRIM)
            if c.rails:
                r = span(.027,.937,25)
                lift = ease((r-.027)*10)*ease((.937-r)*10)
                q = self.top(.879*d,r)+points(0,0,.055*lift)
                p.tube(q,.026,SPORT)
                p.tube(q+[.0,.0,.012],.018,SATIN)
            self.side_glass(d)
        # Short, moulded aerial mounted in the wake of the roof.
        p.cushion(self.top(0,.083)+np.array([0,0,.014]),(.091,.032,.047),SPORT,tilt=-.52,res=12,power=.83)

    def top(self,u,t):
        x,y,z = np.moveaxis(self.cabin(t,1.),-1,0)
        a = 1-u*u
        return points(x+a*.109*(2*t-1),u*y,z+a*(.053+.022*np.sin(pi*t)))

    def side_glass(self,d):
        p,c = self.p,self.car
        # Each door pillar, rubber gasket and belt trim follows its own
        # rail. Never colour a diagonal boundary by selecting whole cells
        # from a regular grid. That leaves a visible staircase in reflections.
        t = np.r_[.0,.036,.058,span(.081,.930,21),.953,.972,1.][:,None]
        s = np.clip((t-.081)/(.930-.081),0.,1.)
        wrap = np.sqrt(np.maximum(0.,1.-sqr(2*s-1)))
        left = (.114 if self.tall else .164)-.043*s+.075*(1.-wrap)
        right = .969-.039*s-.061*(1.-wrap)
        x0 = self.cabin(.0,t)[...,0]
        x1 = self.cabin(1.,t)[...,0]
        mid = ((.089 if self.van else -.212)-s*.122-x0)/(x1-x0)
        sep = np.minimum(mid-.112,np.maximum(left+.045,(-1.201-.154*s-x0)/(x1-x0)))
        half = .059/(x1-x0)
        bar = .021/(x1-x0)
        bounds = [np.zeros_like(t),left-.014,left-.007,left]
        cuts = [(7,PAINT),(1,SATIN if not self.electric else SPORT),(1,INK)]
        if self.tall:
            bounds.extend([sep-bar,sep+bar])
            cuts.extend([(9,GLASS),(2,SPORT)])
        bounds.extend([mid-half,mid+half,right,right+.008,right+.014,np.ones_like(t)])
        cuts.extend([(16,GLASS),(3,SPORT),(23,GLASS),(1,INK),
                     (1,SATIN if not self.electric else SPORT),(6,PAINT)])
        bands = []
        tags = []
        for (a,b),(count,tag) in zip(zip(bounds,bounds[1:]),cuts):
            assert np.all(a<b)
            bands.append(a+(b-a)*span(0.,1.,count+1)[:-1])
            tags.extend([tag]*count)
        f = np.concatenate([*bands,bounds[-1]],axis=1)
        # Raise the rear corner and round the top front corner. The prism of
        # stamped steel between the glass and sill remains watertight.
        edge = ease((.385-f)/.264)
        brow = ease((f-.776)/.169)
        lift = .146*edge+.017*ease((f-.62)/.3)
        lower = .083*edge+.120*brow
        floor = .081+lift
        ceil = .930-lower
        v = np.where(t<.081,floor*t/.081,np.where(t>.93,
                     ceil+(1.-ceil)*(t-.93)/.07,floor+(ceil-floor)*s))
        pane = self.cabin(f,v)*[1,d,1]
        mat = np.tile(np.array(tags),(len(t)-1,1))
        mat[:1] = mat[-1:] = PAINT
        mat[1:2,7:-6] = mat[-2:-1,7:-6] = SATIN if not self.electric else SPORT
        mat[2:3,8:-7] = mat[-3:-2,8:-7] = INK
        p.grid(pane,mat,flip=d>0,shadow=(6,17))
        p.tube(pane[2,7:-6],.007,SATIN if not self.electric else TRIM)
        # Flush door mirror with stalk and inset silvered face.
        x = c.windshield-.342
        z = self.edge(x)+.094
        y = self.w+.051
        p.tube([[x+.046,d*(self.w-.136),z-.071],[x+.071,d*(y-.091),z-.055],[x+.032,d*(y-.035),z-.049]],.022,TRIM)
        p.cushion((x,y*d,z),(.074,.096,.059),SPORT,shadow=(4,6),res=20,yaw=-d*.2)
        p.cushion((x+.019,y*d,z+.021),(.059,.095,.043),PAINT,res=20,yaw=-d*.2)
        p.cushion((x-.071,(y+.014)*d,z-.002),(.005,.077,.048),CHROME,res=16,yaw=-d*.2)
        p.tube([[x+.074,d*(y-.008),z],[x+.063,d*(y+.056),z],[x+.029,d*(y+.093),z]],.006,LIGHT)

    def running_gear(self):
        p,c = self.p,self.car
        # The pattern, width and angle of the split spokes differ for each design.
        R = c.tyre
        tyre_half = .117 if self.tall else .109
        rim = R*[.698,.716,.673,.655,.65,.716,.637,.651][self.id]
        for e in (-1,1):
            x = self.wheel_x(e)
            z = R-.006
            for d in (-1,1):
                y = c.track*.5*d
                def ring(profile,material,n=40,shadow=False):
                    a = span(0,2*pi,n+1)[None,:]
                    b,r = np.transpose(profile)
                    q = points(x+r[:,None]*np.cos(a),
                               y+d*b[:,None],np.maximum(0.,z+r[:,None]*np.sin(a)))
                    p.grid(q,material,flip=d>0,shadow=shadow)
                h = tyre_half
                ring([(-h,.058),(-h,rim),(-h*.982,R*.882),(-h*.89,R*.955),(-h*.76,R*.992),
                      (-h*.47,R),(.0,R),(h*.48,R),(h*.77,R*.993),(h*.901,R*.962),
                      (h,R*.885),(h,R*.834),(h*.976,rim+.015),(h*.92,rim-.003)],RUBBER,
                     55,shadow=(8,16))
                ring([(h*.969,rim+.021),(h*.983,rim+.03),(h*.991,rim+.035)],TRIM)
                ring([(.0,rim*.976),(h*.908,rim*.975),(h*.954,rim),(h*.984,rim-.003),
                      (h*.984,rim-.017),(h*.921,rim-.025)],RIM,48)
                ring([(.0,.0001),(.0,rim),(h*.85,rim-.024)],SPORT,28,shadow=(2,9))
                ring([(.026,.0001),(.026,rim*.705),(.034,rim*.749),(.037,rim*.61),(.039,.038)],SATIN,30)
                ring([(.054,.068),(.11,.06),(.113,.031),(.115,.025),(.115,.0001)],RIM,21)
                ring([(.116,.031),(.116,.023),(.117,.0001)],SPORT,19)
                for j in range(c.rim):
                    mid = (j+.235)*2*pi/c.rim
                    for split in (-1,1):
                        r = np.array([.032,.069,.129,rim-.036,rim-.009])[:,None]
                        fan = ([.019,.041,.057,.101,.116] if c.rim<8 else [.021,.033,.045,.055,.066])
                        pinch = [.032,.024,.013,.016,.021] if self.electric else [.023,.017,.011,.011,.014]
                        bend = np.array([0,.001,.02,.043,.068])[:,None]*(-1 if self.id in (1,4,5) else 1)
                        delta = np.array(fan)[:,None]*split+np.array(pinch)[:,None]*np.array([-1.,-.88,.75,1.])/r
                        a = mid+bend+delta
                        q = points(x+r*np.cos(a),
                                   y+d*(np.array([.106,.095,.097,.107,.107])[:,None]+[-.024,.0,.0,-.014]),
                                   z+r*np.sin(a))
                        p.grid(q,RIM if split>0 or c.rim<7 else SATIN,flip=d<0)

    def inside(self):
        c,p = self.car,self.p
        p.cushion((-.09,.0,.546),(self.axle+.15,self.w*.89,.328),TRIM,power=.18)
        for x in (.086,-.886):
            for d in (-1,1):
                base = .439*d
                z = c.waist-.116
                p.cushion((x,base,z),(.104,.226,.31),CABIN,tilt=-.19,res=12)
                p.cushion((x-.084,base,z+.386),(.078,.147,.093),CABIN,tilt=-.194,res=12)
        p.cushion((c.windshield-.139,0,c.waist-.189),(.23,.784,.107),TRIM)
        a = span(0,2*pi,21)
        p.tube(points(c.windshield-.394-.081*np.sin(a),.433+.173*np.cos(a),c.waist-.143+.141*np.sin(a)),.017,TRIM)
        p.cushion((self.b+.158,.0,c.height-.171),(.037,.126,.041),TRIM)

    def build(self):
        self.flanks()
        self.bumpers()
        self.greenhouse()
        self.inside()
        self.running_gear()
        return self.p.finish()
