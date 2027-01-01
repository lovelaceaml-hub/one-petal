"""Clothing and anatomy for the walk to the two side doors.

The earlier base patterns establish the shirt collar, lapels, jacket, lower
leg, tie and button positions. All dimensions are in the neutral 1.752 m rig.
Skirts move after skinning, using the two actual knee and ankle trajectories.
"""
from math import pi
import numpy as np
from recut.walking import (
    Tailor, rings_connect, color, blend, ease, shoulder,
    PELVIS, CHEST, HEAD, HIP, KNEE, HEEL, L_THIGH, R_THIGH, BAG
)


def curve(x):
    u = np.clip(x,0.,1.)
    return u*u*(3.-2.*u)


def band(x,where,width):
    return np.exp(-((x-where)/width)**2)


class Wardrobe(Tailor):
    def __init__(self,route):
        self.locks = None
        self.fingers = []
        self.hem = None
        self.accessories = route.style[-1]
        super().__init__(route)

    def cloth(self,xyz,a):
        """Tension below the arms and loosely diagonal creases at the waist."""
        z = xyz[...,2]
        phase = self.id*2.05
        behind = np.maximum(0.,-np.sin(a))
        front = np.maximum(0.,np.sin(a))
        stretch = band(z,1.113,.148)
        fold = np.cos(38.*z+3.94*np.cos(a)+.76*np.cos(a*3+phase)+phase)
        belt = np.cos(63.*z-4.1*np.cos(a)+phase)
        slight = np.sin(a*8+1.55*np.sin(5.5*z)+phase)
        hips = curve((1.18-z)/.28)
        tension = np.cos(26.*z+2.1*np.cos(a*2)+phase)
        sides = np.abs(np.cos(a))**7
        radial = .00068*slight+.00256*(fold+.37*belt)*stretch+.00193*tension*sides
        radial += .0023*hips*np.cos(a*5+3.*z+phase)
        radial -= .0044*(behind**48)*band(z,1.200,.24)
        xyz[...,0] += radial*np.cos(a)
        xyz[...,1] += radial*np.sin(a)
        # A small variation in the cut from the hip to the shoulder.
        xyz[...,0] *= 1.+.036*np.cos(2.5*phase)+.036*np.sin(phase)*hips
        edge = .85+.077*curve((z-1.04)/.27)
        shade = .985-.123*sides*band(z,1.22,.25)-.064*behind**42
        weave = .019*slight+.072*stretch*fold+.041*tension*sides
        return np.maximum(.45,(shade+weave)*(edge+.047*front))

    def tailor_body(self):
        start = self.idx
        super().tailor_body()
        # Keep an index of the jacket flaps so that they can follow the stride.
        # Shape the two lapel fronts over the convex chest. Keep a narrow
        # ridge along the folded edge and the shirt visible between them.
        for i,v in enumerate(self.v):
            if len(v)==12 and i>=4:
                x,y,z = v.T
                y += .007*(abs(x)/.12)+.009*curve((z-1.40)/.063)
            if len(v)==36 and i>=4 and not self.fit:
                v[:,1] += .012*curve((v[:,2]-1.36)/.09)
        z = self.v[0][:,2]
        self.hem = np.flatnonzero(z<1.00)+start
        jacket = self.coat
        if self.id in (3,4,10):
            # Slim dress belt, with a brushed clasp and a turned back edge.
            shade = {3:'88404b',4:'996245',10:'8f816b'}[self.id]
            self.loft([(1.071,0.,-.001,.157,.117),(1.075,0.,-.001,.159,.119),
                       (1.098,0.,-.001,.160,.119),(1.102,0.,-.001,.157,.117)],
                      shade,(PELVIS,CHEST,1.,1.20),28,soft=.93)
            self.loft([(1.072,.025,.116,.022,.005),(1.102,.025,.116,.022,.005)],
                      'ba9965',CHEST,8,soft=.34)
        if self.id in (1,9):
            # Fine contrasting piping near the collar, and a narrow silk scarf.
            silk = '5b7089' if self.id==1 else 'caa081'
            self.loft([(1.458,0.,.006,.113,.099),(1.483,.004,.009,.102,.084),
                       (1.5,-.004,.008,.083,.079),(1.516,0.,.006,.069,.069)],
                      silk,CHEST,22)
            self.ribbon([(.044,.087,1.501,.016),(.041,.12,1.423,.024),
                         (.014,.149,1.352,.022),(.029,.154,1.301,.009)],silk,CHEST,7)
        if not self.fit:
            # A narrow centre seam breaks into the two sides of the vent.
            v = self.v[0].reshape(-1,20,3)
            r = v[:,15,:]+np.array([0.,-.0012,0.])
            self.ribbon([(*p,.00155) for p in r[1:-3]],jacket*.55,
                        (PELVIS,CHEST,.98,1.19),4)
            self.ribbon([(.125,.092,1.326,.006),(.161,.063,1.337,.009),
                         (.171,.045,1.339,.003)],'e3d8bd',CHEST,5)
        # Tailoring at the back. Cup the collar over the seam at the nape.
        self.ribbon([(-.091,-.046,1.478,.0037),(-.044,-.072,1.466,.004),
                     (0.,-.077,1.46,.004),(.044,-.072,1.466,.004),
                     (.091,-.046,1.478,.0037)],jacket*.72,CHEST,5)

    def head(self,haircut):
        # Anatomical sections, chin to crown. Y is the centre of the section.
        profile = np.array([
            (1.515,.019,.025,.066),(1.521,.035,.044,.053),
            (1.532,.049,.056,.044),(1.546,.060,.066,.039),
            (1.557,.065,.072,.031),(1.573,.069,.083,.022),
            (1.587,.075,.093,.014),(1.597,.075,.095,.013),
            (1.606,.074,.095,.011),(1.615,.073,.093,.012),
            (1.624,.074,.098,.013),(1.639,.074,.101,.012),
            (1.657,.075,.1,.011),(1.678,.071,.098,.007),
            (1.701,.062,.080,.005),(1.725,.043,.055,.004),
            (1.736,.019,.025,.003)])
        width = (.98 if self.fit else 1.043)+.023*np.cos(self.id*4.21)
        def details(v,angle):
            x,y,z = np.moveaxis(v,2,0)
            u = np.abs(x)
            front = np.maximum(0.,np.sin(angle))
            orbit = band(z,1.608,.010)*band(u,.032,.017)*front
            bridge = band(z,1.600,.026)*band(x,0.,.009)*front
            cheeks = band(z,1.583,.014)*band(u,.042,.020)*front
            y += -.0045*orbit+.0052*cheeks+.0048*bridge
            jaw = band(z,1.538,.030)
            x *= 1.+.046*jaw*(.3+front**3)
            return (.89+.105*front+.075*cheeks-.29*orbit
                    -.11*jaw-.17*band(z,1.654,.017)*front)
        self.loft([(z,0.,y,x*width,d) for z,x,d,y in profile],self.skin,HEAD,24,details)
        self.loft([(1.568,0.,.105,.010,.008),(1.574,0.,.111,.015,.014),
                   (1.581,0.,.115,.012,.017),(1.588,0.,.113,.010,.014),
                   (1.610,0.,.108,.008,.005),(1.622,0.,.107,.005,.003)],
                  self.skin*1.02,HEAD,10)
        for side in (-1,1):
            ear = side*.074*width
            self.globe((ear,.012,1.587),(.013,.018,.031),self.skin*.80,HEAD,8,6)
            self.ribbon([(ear+side*.006,.022,1.601,.002),
                         (ear+side*.011,.015,1.605,.003),
                         (ear+side*.012,.005,1.593,.002),
                         (ear+side*.010,.009,1.579,.004)],self.skin*.91,HEAD)
            if self.fit:
                self.globe((ear+side*.009,.015,1.563),(.0047,.0055,.0054),
                           'e8ddbc',HEAD,7,5)
            self.ribbon([(side*.012,.111,1.619,.0015),
                         (side*.024,.108,1.626,.0036),
                         (side*.038,.099,1.627,.0038),
                         (side*.051,.085,1.623,.0015)],self.hair*.72,HEAD,4)
            self.ribbon([(side*.016,.104,1.605,.0014),
                         (side*.028,.100,1.607,.0032),
                         (side*.041,.091,1.608,.0022),
                         (side*.046,.086,1.609,.0010)],'483230',HEAD,5)
            self.globe((side*.030,.101,1.604),(.0046,.0032,.0053),'301f1b',HEAD,6,4)
            self.globe((side*.008,.123,1.573),(.0033,.002,.0015),self.skin*.48,HEAD,5,4)
        lip = self.skin*[.88,.55,.63]
        self.ribbon([(-.022,.100,1.554,.0018),(-.011,.104,1.549,.003),
                     (0.,.106,1.548,.0038),(.012,.104,1.550,.003),
                     (.022,.100,1.554,.0016)],lip,HEAD)
        self.ribbon([(-.017,.104,1.551,.0013),(0.,.109,1.549,.0017),
                     (.017,.104,1.551,.0013)],lip*.55,HEAD)
        if self.id in (2,7):
            for side in (-1,1):
                points=[]
                for t in np.linspace(0.,2.*pi,13):
                    x = .034+.024*np.cos(t)
                    points.append((x*side,.130-.34*x,1.605+.015*np.sin(t),.00195))
                self.ribbon(points,'463932',HEAD,4)
                self.ribbon([(side*.058,.111,1.612,.0019),(side*.073,.072,1.613,.0019),
                             (side*.080,.014,1.611,.0022)],'503c2c',HEAD,4)
            self.ribbon([(-.012,.126,1.609,.0019),(0.,.129,1.613,.0019),
                         (.012,.126,1.609,.0019)],'574737',HEAD,4)
        self.crown(haircut,width)

    def crown(self,style,width):
        """Directional ridges and taper, with a broken edge to the hairline."""
        n = 36
        a = np.arange(n)[None,:]*(2.*pi/n)
        u = np.linspace(0.,1.,15)[:,None]
        h = np.sin(a)
        ph = self.id*2.491
        front = curve((h-.03)*1.73)
        ear = band(h,.13,.236)
        low = 1.528+.129*front+.035*ear
        if style==1:
            low += .017*front+.014
        if style in (2,3):
            low += .009*front
        low += .010*np.sin(2.*a+.8*ph)+.004*np.cos(7.*a+ph)
        high = 1.748+(.009 if self.fit else .002)+.005*np.cos(ph)
        z = low+(high-low)*u
        d = (z-1.644)/(high-1.644+.0002)
        r = np.where(d<0,1.-.33*d*d,np.sqrt(np.maximum(.001,1.-d*d)))
        waves = np.cos(12.*a-2.1*d+ph)+.54*np.cos(5.*a+5.4*d+ph)
        ripple = .016*waves+.022*np.sin(3.*a+2.41*d+ph)
        r *= 1.+ripple+.08*front*u
        w = (.089 if self.fit else .082)*width
        x = w*r*np.cos(a)+.013*np.cos(ph)*u**2
        y = .006+.111*r*h-.016*curve(-h)+.012*u
        # A swept side part that leaves short sections above each ear.
        z += .004*np.maximum(0.,np.sin(a+ph))*(1.-u)*front+.0016*waves*(1.-u)
        cap = np.stack((x,y,z),axis=2)
        tone = .77+.27*u+.21*waves+.09*np.cos(a*15.-u*2.)
        if style==1:
            tone += .55*ear
        self.add(cap,rings_connect(n,len(u)),self.hair,HEAD,tone)
        # Small locks run from the temples back over the part. On cropped
        # styles these form a ridge where the hair changes direction.
        stride = 2 if self.fit else 3
        for j in range(0,n,stride):
            path = []
            for row in (1,3,5,7,9,11,13):
                k = (j+int(np.sin(ph)*row*.41))%n
                v = cap[row,k].copy()
                v[:2] *= .993
                path.append((*v,.0029+.0017*np.sin(row*.28)))
            self.ribbon(path,self.hair*(.89+.32*np.cos(j*1.26)),HEAD,4)
        if style<2:
            return
        start = self.idx
        # A bun, a low ponytail and two lengths of softly waved hair.
        length = {2:.256,3:.111,4:.156,5:.259}[style]
        n = 29
        a = np.linspace(pi*.78,pi*2.22,n)[None,:]
        v = np.linspace(0.,1.,14)[:,None]
        fall = 1.-v
        r = .96+.13*np.cos(v*3.)-.31*curve((v-.72)/.33)
        if style==2:
            r *= .455+.495*curve((v-.58)/.40)
        if style==3:
            r *= .30+.75*v
        strand = np.cos(11.*a+np.sin(v*5.+ph)+ph)
        curl = np.cos(5.*a+v*3.63+ph)
        z = 1.665-fall*(length+.008*strand+.012*curl-.021*np.cos(a*2.))
        ripples = .004*strand+.006*curl+.003*np.cos(8.*a-6.*v)
        x = r*(.103+ripples)*np.cos(a)+.012*np.sin(4.52*fall+ph)*fall
        y = (.113+ripples)*np.sin(a)-.007-.032*fall
        if style in (2,3):
            y -= (.014+(.061 if style==2 else .026)*fall)*(-np.sin(a)*-.55+.6)
            if style==3:
                y = blend(y,-.095+.031*np.sin(a)+ripples,curve(fall*2.))
            else:
                y = blend(y,-.113-.029*fall+.032*np.sin(a)+ripples,curve(fall*2.))
        else:
            y += .018*np.sin(7.*fall+ph)*fall
        outside = np.stack([x,y,z],axis=2)
        inside = np.stack([x*.79,y+.018,z+.008],axis=2)[:,::-1]
        strand_shade = .89+.18*strand+.15*curl+.11*v
        self.add(np.concatenate([outside,inside],1),rings_connect(2*n,len(v)),
                 self.hair,HEAD,np.concatenate([strand_shade,strand_shade[:,::-1]*.55],1))
        if style==3:
            self.globe((.004,-.110,1.554),(.059,.056,.053),self.hair*.78,HEAD,13,8)
            for k in range(4):
                path = [(r*.055*np.cos(t),-.156+.007*np.sin(t*2.),1.554+r*.048*np.sin(t),.005)
                        for r,t in zip(np.linspace(.3,.98,11),np.linspace(k,3.+k,11))]
                self.ribbon(path,self.hair*(.65+.12*k),HEAD,4)
        if style==2:
            self.globe((.002,-.110,1.564),(.055,.049,.026),'302426',HEAD,10,6)
        self.locks = slice(start,self.idx)

    def sleeve(self,side,k):
        a = shoulder(side,self.fit)[0]
        bulk = (.877 if self.fit else 1.)*(1.+.036*np.cos(self.id*.9))
        joint = (k+1,k,1.071,1.173)
        radius = [
            (.918,.045),(.931,.046),(.973,.046),(1.019,.049),(1.051,.051),
            (1.072,.052),(1.088,.056),(1.096,.055),(1.103,.058),(1.119,.053),
            (1.144,.059),(1.162,.056),(1.189,.059),(1.233,.064),(1.300,.070),
            (1.356,.072),(1.389,.073),(1.416,.068),(1.441,.053),
            (1.458,.031),(1.464,.013)]
        def compress(p,t):
            z = p[...,2]
            bend = band(z,1.113,.062)
            wave = np.sin(138.*z+1.7*np.sin(t)+.74*np.sin(3.*t+self.id))
            fold = .006*bend*wave+.0016*np.cos(6*t-5*z+.3*self.id)
            p[...,0] += fold*np.cos(t)
            p[...,1] += fold*np.sin(t)
            p[...,2] += .004*wave*bend
            return .945+.082*wave*bend+.043*np.cos(5.*t-z*4)
        self.loft([(z,a-.016*ease((z-1.405)*21.)*side,-.003,r*bulk,(r+.014)*bulk)
                   for z,r in radius],self.coat,joint,14,compress)
        self.globe((a,-.006,1.12),(.051*bulk,.06*bulk,.055*bulk),self.coat*.86,k,10,6)
        self.loft([(.899,a,0.,.033,.037),(.902,a,.001,.036,.043),
                   (.928,a,0.,.036,.041)],'ece8dc',k+1,11)
        for z in (.942,.960,.978):
            self.globe((a+side*.042*bulk,-.020,z),(.004,.0048,.0048),
                       self.coat*.55,k+1,6,4)
        if self.id in (1,3,7,10,11) and side<0:
            self.loft([(.880,a,0.,.025,.036),(.892,a,0.,.025,.036)],
                      '916f49',k+1,10)
            self.globe((a-.023,.0,.885),(.005,.013,.012),'c7af75',k+1,7,5)
        self.hands(side,k+1,a)

    def hands(self,side,k,a):
        # A tilted palm and individual finger joints. Fingers curl back around
        # a bag's handle. For a greeting, fan them open at the first knuckle.
        skin = self.skin
        carrying = side==self.accessories
        self.loft([(.804,a,.001,.012,.032),(.811,a,.002,.020,.038),
                   (.842,a,.004,.021,.042),(.867,a,.002,.019,.034),
                   (.890,a,0.,.021,.029),(.917,a,0.,.023,.032)],skin,k,10)
        self.ribbon([(a,.027,.852,.014),(a-.009*side,.043,.840,.012),
                     (a-.019*side,.045,.818,.011),(a-.024*side,.040,.806,.007)],
                    skin*.94,k,7)
        for i,(d,length) in enumerate(((.030,.070),(.011,.077),(-.008,.071),(-.026,.055))):
            shift = np.array([0.,.004,.014,.042,.054]) if carrying else np.array([0.,0.,.003,.007,.013])
            z = np.array([.817,.811,.793,.788,.798]) if carrying else .822-length*np.array([0.,.27,.64,.88,1.])
            path = [(a-side*x,d*(1.+.013*j),z[j],y) for j,(x,y) in enumerate(
                     zip(shift,(.009,.0096,.009,.0083,.0055)))]
            start = self.idx
            self.ribbon(path,skin*(1.-.024*i),k,6)
            if (self.id,side) in ((3,1),(4,-1)):
                self.fingers.append((slice(start,self.idx),side,d))

    def leg(self,side,k):
        x = side*.093
        if self.fit:
            # Stretched hosiery from the shaping at the calf down to the shoe.
            pr = [(.042,.031,.041,.014),(.073,.034,.042,.008),(.106,.032,.038,.002),
                  (.144,.030,.037,-.002),(.17,.032,.041,-.002),(.212,.037,.045,-.007),
                  (.267,.048,.057,-.008),(.317,.054,.061,-.011),(.352,.052,.058,-.010),
                  (.387,.050,.055,-.006),(.43,.045,.053,-.001),(.465,.047,.055,.003),
                  (.49,.052,.057,.007),(.51,.054,.061,.004),(.55,.056,.065,.0)]
            shade = self.skin*[.83,.81,.79]
            if self.id in (1,12):
                shade *= .58
            self.loft([(z,x,d,w,r) for z,w,r,d in pr],shade,(k+1,k,.463,.534),14)
        else:
            def trousers(p,a):
                z = p[...,2]
                lower = curve((.25-z)/.13)
                knee = band(z,.475,.092)
                ankle = np.cos(143.*z+2.1*np.cos(2.*a)+self.id)
                pleat = .0054*ankle*lower+.0045*knee*np.cos(z*111.+1.5*np.sin(a))
                pleat += .0022*np.cos(5.*a+z*8.17)
                p[...,0] += pleat*np.cos(a)
                p[...,1] += np.sin(a)*(pleat+.0069*np.abs(np.sin(a))**12)
                p[...,2] -= .014*lower*np.sin(a)
                return .92+.071*np.cos(2.*a)+.05*lower*ankle+.039*knee*np.sin(z*112.)
            profile = [(.077,.055,.068),(.086,.056,.069),(.114,.058,.075),(.129,.060,.079),
                       (.148,.058,.076),(.162,.062,.077),(.176,.057,.074),(.196,.060,.079),
                       (.253,.056,.078),(.35,.061,.081),(.42,.063,.08),(.45,.063,.079),
                       (.465,.066,.079),(.486,.063,.08),(.509,.067,.083),(.541,.069,.084),
                       (.604,.070,.088),(.665,.078,.094),(.731,.087,.103),(.800,.093,.104),
                       (.85,.096,.114),(.917,.098,.118)]
            self.loft([(z,x,0.,w,r) for z,w,r in profile],
                      self.coat*(.86 if self.id!=7 else .58),(k+1,k,.42,.57),16,trousers)
            self.globe((x,.02,.088),(.036,.045,.059),'201f24',k+1,8,6)
        self.footwear(k+2,side,x)

    def footwear(self,k,side,x):
        shoe = color(['372824','45332f','1d2029','573738','633d2d','322c29'][self.id%6])
        heel = .026 if self.fit else .012
        # Cross sections follow the length of the shoe. The heel, sole and
        # upper are separate, and the vamp narrows over the toe box.
        y = np.array([-.074,-.066,-.052,-.032,.010,.045,.072,.096,.119,.143,.164,.182,.195,.203])
        w = np.array([.018,.031,.039,.041,.040,.039,.043,.049,.052,.051,.048,.039,.026,.012])
        outside = side*.008*np.sin((y+.023)*19)
        if self.fit:
            y *= .956
            w *= .847
        z = heel*curve((.091-y)/.092)
        n = 12
        a = 2.*pi*np.arange(n)[None,:]/n
        def section(cx,cy,cz,r,top,soft):
            co = np.cos(a)
            sn = np.sin(a)
            xx = np.copysign(abs(co)**soft,co)
            zz = np.copysign(abs(sn)**soft,-sn)
            return np.stack([cx[:,None]+r[:,None]*xx,cy[:,None]+0.*co,
                             cz[:,None]+.5*top[:,None]*(1.+zz)],axis=2)
        def sole(cx,cy,cz,r,top,material,soft):
            self.add(section(cx,cy,cz,r,top,soft),rings_connect(n,len(cx)),material,k)
        sole(x+outside[:4],y[:4],np.zeros(4),w[:4]*.98,z[:4]+.005,shoe*.38,.48)
        t = .007 if self.fit else .013
        sole(x+outside,y,z,w*1.03,np.full_like(z,t),'211f22',.43)
        upper = np.array([.044,.059,.068,.079,.090,.081,.072,.060,.050,.046,.041,.035,.029,.020])
        if self.fit:
            upper *= np.array([1.,.96,.72,.48,.25,.19,.43,.74,.81,.86,.90,.89,.91,.92])
            self.globe((x,.058,.053),(.032,.056,.022),self.skin*.78,k,10,5)
        sole(x+outside,y,z+t*.61,w,upper,shoe,.81)
        if not self.fit:
            for d in (.043,.057,.070):
                h = .112-.43*d
                self.ribbon([(x-.024,d,h-.005,.0024),(x,d+.005,h+.001,.0024),
                             (x+.026,d,h-.005,.0024)],shoe*.48,k,4)
            self.ribbon([(x-.043,.129,.038,.0019),(x-.022,.136,.060,.002),
                         (x+.011,.137,.061,.002),(x+.043,.132,.044,.0019)],shoe*.65,k,4)
        else:
            self.globe((x,.113,.050),(.019,.009,.0035),'c49d71',k,7,4)

    def handbag(self,side):
        x = shoulder(side,self.fit)[0]+side*.018
        if self.id in (5,8):
            # Slim portfolios with a small leather tab on the flap.
            shade = color('4f3624' if self.id==5 else '243244')
            self.loft([(z,x+.021*side,0.,w,d) for z,w,d in
                       [(.557,.023,.141),(.57,.032,.152),(.791,.032,.148),
                        (.810,.022,.135)]],shade,BAG,14,soft=.28)
            self.ribbon([(x+.045*side,-.14,.693,.004),(x+.051*side,0.,.676,.004),
                         (x+.045*side,.14,.693,.004)],shade*.56,BAG)
            self.globe((x+.05*side,-.021,.695),(.009,.016,.021),'987151',BAG,7,4)
        else:
            super().handbag(side)
            # Contrasting gussets, and two narrow stitched edges.
            for s in (-1,1):
                y = s*(.135+.018*np.cos(self.id*1.5))
                self.ribbon([(x+.042*side,y,.503,.003),
                             (x+.035*side,y*.989,.586,.003),
                             (x+.027*side,y*.862,.663,.003)],'907466',BAG)

    def dress(self):
        hem,span,pleats = {
            1:(.423,.220,6), 3:(.364,.253,12), 4:(.312,.284,16),
            6:(.387,.237,9), 9:(.445,.212,6), 10:(.365,.282,13),
            12:(.412,.238,8)
        }[self.id]
        self.hemline = hem
        self.ncloth = n = 48
        z = np.r_[hem,hem+.008,np.linspace(hem+.025,.903,15)]
        widths = .161+.030*curve((.887-z)/.133)+(span-.19)*np.clip((.79-z)/(.79-hem),0.,1.)
        depths = .113+.026*curve((.91-z)/.139)+.012*curve((.69-z)/.32)
        def folds(p,a):
            z = p[...,2]
            down = np.clip((.887-z)/(.887-hem),0.,1.)
            wave = np.cos(a*pleats+.58*np.cos(a*3)+self.id*.48+.44*(1.-down))
            soft = np.sin(4.*a+z*7.1+self.id)
            value = np.sin(8.*a+3.*z+self.id)
            ripple = (.0087*wave+.003*value+.0045*soft)*down
            p[...,0] += np.cos(a)*ripple
            p[...,1] += np.sin(a)*ripple
            p[...,2] += (.0056*soft+.0025*wave)*down
            shade = .904+.106*wave*down+.036*soft-.17*curve((z-.77)/.122)
            shade[:1] *= .72
            return shade
        start = self.idx
        self.loft([(a,0.,0.,b,c) for a,b,c in zip(z,widths,depths)],
                  self.skirt,PELVIS,n,folds)
        self.hanger = slice(start,self.idx)

    def skirt_shape(self,r,t,j,vertices,step,strength):
        R = j[PELVIS,:3]
        offset = j[PELVIS,3]
        rest = self.xyz[self.hanger].reshape(-1,self.ncloth,3)
        u,depth,z = np.moveaxis(rest,2,0)
        def axes(k,side):
            def local(p):
                return ((p-offset)@R.T)/(r.scale*r.scale)
            ankle = local(j[k+1,3]+j[k+1,0]*side*.093+j[k+1,2]*HEEL)
            knee = local(j[k+1,3]+j[k+1,0]*side*.093+j[k+1,2]*KNEE)
            low = np.clip((knee[2]-z)/max(.12,knee[2]-ankle[2]),0.,1.)
            high = np.clip((z-knee[2])/max(.14,HIP-knee[2]),0.,1.)
            x = knee[0]+low*(ankle[0]-knee[0])+high*(.093*side-knee[0])
            y = knee[1]+low*(ankle[1]-knee[1])-high*knee[1]
            return x,y
        xl,yl = axes(L_THIGH,-1.)
        xr,yr = axes(R_THIGH,1.)
        dx,dy = .5*(xr-xl), .5*(yr-yl)
        alpha = curve((.893-z)/.18)
        drape = curve((.72-z)/(.72-self.hemline))
        base = .154
        den = dx*dx+base**2
        a = u*np.sqrt(den/(.093**2+base**2))
        b = depth*np.sqrt(1.+1.79*(dy/.151)**2)+a*(dx*dy/den)
        # Lag and an irregular ripple are confined to the free edge.
        ripple = np.sin(2.*step+u*19.+depth*12.+.2*self.id)*strength
        wind = np.sin(t*2.6+u*11.-z*9.)
        ax = blend(u,a+.5*(xl+xr),alpha)+drape*(.008*wind+.004*ripple)
        ay = blend(depth,b+.5*(yl+yr),alpha)+drape*(.007*ripple-.009*strength)
        az = z+drape*(.006*ripple+.003*wind+.055*np.abs(dy))
        cloth = np.stack([ax,ay,az],-1).reshape(-1,3)
        vertices[self.hanger] = cloth@R+offset

    def pose(self,r,t):
        j = r.joints(t)
        v = self.binding@j.reshape(-1,3)
        q = r.phase(t)
        step = (q-r.part.lead)*pi
        strength = 1.-r.waiting(q)
        if self.hanger is not None:
            self.skirt_shape(r,t,j,v,step,strength)
        if self.locks is not None:
            z = self.xyz[self.locks,2]
            w = curve((1.594-z)/.159)
            v[self.locks] += (w*(.009*np.sin(step-.95)*strength+.005*np.sin(2.53*t)))[:,None]*j[HEAD,0]
            v[self.locks] += (w*(.007*np.sin(2.*step-.69)*strength-.005))[:,None]*j[HEAD,1]
        if not self.fit:
            x,_,z = self.xyz[self.hem].T
            motion = curve((1.01-z)/.193)*strength
            v[self.hem] += (motion*(.009*np.sin(step)*x/.19+.004*np.sin(2.*step)))[:,None]*j[PELVIS,1]
        if self.fingers:
            u = r.gesture(t,self.fingers[0][1])[0]
            for sl,side,d in self.fingers:
                k = (R_THIGH if side>0 else L_THIGH)+4
                factor = curve((.819-self.xyz[sl,2])/.074)*u
                v[sl] += factor[:,None]*(.013*side*j[k,0]+.58*d*j[k,1])
        return v
