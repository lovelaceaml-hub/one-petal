"""Full-size body panels for the two rows either side of the walk.

Retain the wheel centres, the tyre contact patches, the door seams and
the fit in the marked bays. The new roof rails, fasciae and curved inserts
share a reference surface so the brightwork follows the sheet metal.
"""
from math import pi, sin, cos, atan2, radians
import numpy as np
from scipy.interpolate import PchipInterpolator
from heart.cars.coach import (
    Coach, points, span, stations, ease, sqr, GLASS, CHROME,
    TRIM, LIGHT, SPORT, GRILLE, INK, LENS, SATIN, WINE
)
from heart.cars.fleet import DESIGNS, arrange
from . import HOME

CLEAR, TRACER, LEATHER, GRAPHITE, FROST, GLINT, GARNET, SHADOW = range(16, 24)

# Lengths are set by the original axle spans. Make the rake, sill,
# quarter light, tumblehome and tail unique to each silhouette.
BODIES = {
    'lift': (1.435, .898, .729, 1.20, -1.930, (-.91, .240), False, True),
    'coupe': (1.375, .889, .716, .961, -1.768, (-.93, -.006), False, False),
    'tour': (1.482, .943, .786, 1.026, -1.749, (-1.071, .125), False, False),
    'urban': (1.536, .912, .795, 1.115, -1.974, (-1.435, .333), False, False),
    'utility': (1.687, .966, .889, 1.074, -2.127, (-1.614, .336), True, True),
    'cross': (1.608, .971, .787, 1.326, -2.062, (-1.234, .323), False, True),
    'van': (1.806, 1.003, .864, 1.464, -2.35, (-1.942, .580), True, False),
    'trail': (1.802, 1.076, 1.014, 1.060, -2.257, (-1.994, .529), True, False),
}
FLEET = {
    k:DESIGNS[k]._replace(height=h, waist=b, hood=c, windshield=a,
                          rear_window=d, rafters=edges, rails=rail, glass=g)
    for k,(h,b,c,a,d,edges,rail,g) in BODIES.items()
}

# Colour in sRGB, then which end faces the aisle. A short dark car on either
# side of the main window keeps the paths to both recesses open in projection.
NEAR = [
    ('urban','8c999e',False), ('trail','ecece9',True), ('tour','292c32',False),
    ('utility','d9d6ce',False), ('urban','899196',True), ('coupe','edece8',False),
    ('tour','323840',True), ('lift','384f63',False), ('utility','e5e2df',True),
    ('trail','515959',False), ('cross','752729',False), ('coupe','a6a7aa',False),
    ('van','ecebe7',False), ('tour','565452',True),
    ('urban','6b3342',True), ('van','c4c3bc',False), ('trail','24262b',True),
    ('coupe','edede7',True), ('utility','364248',False), ('lift','e9e5db',True),
    ('tour','877c70',False), ('cross','24394b',True), ('van','c4c7c7',False),
    ('lift','bcbebc',True), ('cross','465857',False), ('trail','ece9e4',True),
    ('tour','6e6f71',False), ('urban','eeebe5',True), ('coupe','282832',False),
    ('van','dcdedc',True), ('cross','c2b7ae',True), ('utility','515558',False),
]


def layout(stalls):
    assigned = arrange(stalls)
    rng = np.random.default_rng(712)
    for i,(kind,colour,reverse) in enumerate(NEAR):
        rec,_ = assigned[i]
        x,y,a,_,scale,row = rec
        x += rng.uniform(-.015,.015) + {5:-.028,6:-.052,7:.055}.get(i,0.)
        y += rng.uniform(-.12,.14) if row else rng.uniform(-.041,.060)
        a = (a % pi) + (pi if reverse else 0) + radians(rng.uniform(-.56,.56))
        code = np.array(list(bytes.fromhex(colour)))/255.
        paint = np.where(code>.04045, ((code+.055)/1.055)**2.4, code/12.92)
        assigned[i] = ([x,y,a,kind,scale,row],paint)
    return assigned


class Saloon(Coach):
    def __init__(self, name):
        super().__init__(name)
        c = self.car = FLEET[name]
        self.a,self.b = c.rafters
        self.deck = c.waist + [.123,.083,.101,.068,.090,.126,.071,.055][self.id]
        self.electric = self.id in (0,5)
        self.shoulder = PchipInterpolator(
            [self.tail,-self.axle,-.52,.54,self.axle,self.bow],
            [self.deck,c.waist+.074,c.waist+.004,c.waist-.038,
             max(c.waist-.021,2*c.tyre+.107),c.hood+.058])
        self.width = PchipInterpolator(
            [self.tail,-self.axle,-.59,.56,self.axle,self.bow],
            [(.916 if not self.tall else .944),1.,.972,.958,1.,(.941 if self.tall else .897)])

    def side_width(self,x,z):
        h = np.clip((z-self.floor)/(self.edge(x)-self.floor),0.,1.)
        a = .021*np.exp(-sqr((h-.61)/.125))+.013*np.exp(-sqr((h-.25)/.091))
        r = (.007 if self.tall else .021)*np.cos((x-.35)*2.1)
        return super().side_width(x,z) - (a+r*h*(1.-h))*np.sin(pi*h)

    def cabin(self,f,t):
        p = super().cabin(f,t)
        q = np.sin(pi*t)
        a = 2*f-1
        # Crown the glass along both axes. Panel normals change continuously
        # from the cowl to the roof, including the two rear quarters.
        p[...,0] += q*a*(.057 if self.tall else .094)
        p[...,1] -= (t**2*.053 if not self.tall else .012*t) + .042*a*a*t
        p[...,2] += (.069 if not self.tall else .038)*q
        p[...,2] -= [.035,.050,.026,.021,.012,.046,.018,.004][self.id]*t*a*a
        return p

    def shield(self,d,u,t):
        p = super().shield(d,u,t)
        k = (1.-u*u)*np.sin(pi*t)
        p[...,0] += d*.027*k
        p[...,2] += .014*k
        return p

    def bonnet(self,d,u,t):
        p = super().bonnet(d,u,t)
        v = np.abs(u)
        ridges = np.exp(-sqr((v-.555+.12*t)/.057))
        chamfer = np.exp(-sqr((v-.796)/.10))
        p[...,2] += (.014*ridges-.015*chamfer+.009*(1.-v*v))*np.sin(pi*t)
        return p

    def endcap(self,d,u,t,over=0.):
        p = super().endcap(d,u,t,over)
        v = np.abs(u)
        front = d>0
        if front:
            lip = .018*np.exp(-sqr((t-.348)/.065))
            # An open grille sinks below a lip. The smooth-nosed electric
            # models meet the bonnet on a longer, steeper curve.
            dip = .044*np.exp(-sqr((t-.60)/.22))*ease((.69-v)/.25)
            if self.electric:
                dip *= .16
            peak = (.068 if self.electric else .022)*ease((t-.71)/.29)
            wrap = [.118,.140,.081,.066,.047,.115,.063,.025][self.id]
            p[...,2] -= (1-v*v)*(.043 if not self.tall else .019)*t*t
        else:
            lip = .015*np.exp(-sqr((t-.627)/.043))+.023*np.exp(-sqr((t-.938)/.044))
            dip = .062*ease((.47-v)/.17)*ease((t-.278)/.095)*ease((.651-t)/.065)
            peak = -.009*ease((t-.88)/.12)
            wrap = .045 if self.tall else .092
        p[...,0] += d*(lip-dip-peak-wrap*v**3)*np.sqrt(np.maximum(0.,1.-v**6))
        return p

    def lamps(self,d):
        """Actual tessellated lens edges, projector bowls, ribs and housings."""
        p,i = self.p,self.id
        def band(sign,lo,hi,y,height,mat,h=.012,rise=0.,curve=0.,wedge=0.,radius=.051,n=37):
            s = stations(0.,1.,n)[None,:]
            v = np.array([0.,.04,.14,.39,.58,.78,.94,1.])[:,None]
            trim = radius*(1.-np.sqrt(np.maximum(0.,1.-sqr(2.*v-1.))))
            w = trim+s*(1.-2.*trim)+wedge*(.5-s)*(v-.5)
            y0 = y+rise*(w-.5)+curve*np.sin(pi*w)
            u = sign*(lo+(hi-lo)*w)
            z = y0+height*(v-.5)
            lens = h+.0028*np.sin(v*pi)
            p.grid(self.endcap(d,u,z,lens),mat,flip=sign*d<0)
        def line(sign,lo,hi,y,thick,mat,off=.015,rise=0.,curve=0.):
            band(sign,lo,hi,y,thick,mat,off,rise,curve,radius=.021,n=33)
        def rim(s,a,b,y,h,m1,m2,rise=0.,curve=0.,tap=.0):
            band(s,a,b,y,h,m1,.010,rise,curve,tap)
            band(s,a+.015,b-.015,y,h-.035,m2,.019,rise*.94,curve*.94,tap)
        if d>0:
            w = [.67,.48,.53,.52,.52,.72,.54,.61][i]
            rim(1,-w,w,.246,.229,SHADOW,GRILLE,tap=.25 if i in (0,2) else -.175)
            for y in np.linspace(.17,.324,5):
                line(1,-w+.078,w-.078,y,.009,GRAPHITE,.025)
            if not self.electric:
                top = [.0,.365,.460,.340,.454,.0,.47,.469][i]
                wide = [.28,.265,.305,.27,.38,.31,.325,.43][i]
                y = .815-wide/2
                rim(1,-top,top,y,wide,SATIN,GRILLE,tap=-.33 if i in (1,7) else .32)
                if i in (4,7):
                    for a in span(-top+.052,top-.052,13 if i==7 else 19):
                        band(1,a-.007,a+.007,y,wide*.78,GRAPHITE,.028,radius=.09,n=4)
                else:
                    for j,t in enumerate(span(-.38,.38,8)):
                        v = top-.056+.028*t
                        line(1,-v,v,y+t*wide,.014 if j%3 else .018,
                             GRAPHITE if j%3 else SATIN,.033)
                line(1,-top,top,.818,.017,CHROME,.034)
            else:
                line(1,-.46,.46,.772,.008,INK,.009)
            for s in (-1,1):
                a = [.383,.349,.422,.307,.458,.405,.432,.529][i]
                rise = [.171,.121,.093,.03,.064,.148,.035,.021][i]
                y = [.799,.78,.768,.792,.791,.825,.748,.716][i]
                h = [.106,.154,.139,.175,.122,.083,.154,.188][i]
                bend = -.022 if i in (0,4,5,6) else .013
                rim(s,a,.965,y,h,SPORT,LENS,rise,bend,-.12)
                line(s,a+.018,.918,y+h*.28,.014,FROST,.031,rise*.90,bend)
                for j in range(3 if i in (1,4,7) else 2):
                    u = .585+.114*j
                    k = (u-a)/(.965-a)
                    z = y+rise*(k-.5)+bend*sin(k*pi)
                    r = .036 if i in (0,5) else .053
                    band(s,u-r,u+r,z-.009,r*1.18,CHROME,.03,rise*.17,
                         radius=.41,n=12)
                    band(s,u-.73*r,u+.73*r,z-.012,r*.82,GLINT,.038,rise*.11,
                         radius=.39,n=12)
                line(s,a+.07,.88,y-h*.33,.011,SATIN,.034,rise*.89,bend)
                rv = .63 if i in (2,3,5) else .691
                vent = .43 if self.tall else .362
                rim(s,rv,.89,vent,.225 if self.tall else .198,SPORT,GRILLE,
                    .061,.005,-.26)
                if self.tall:
                    line(s,rv+.034,.852,vent+.014,.021,LIGHT,.029,.043)
                    line(s,.847,.87,vent,.153,GRAPHITE,.025)
                else:
                    for y0 in (.321,.356,.391):
                        line(s,rv+.036,.853,y0,.011,GRAPHITE,.031,.05)
                line(s,.023,.798,.12,.022,SATIN if self.tall else SPORT,.02,.023)
        else:
            y = [.468,.441,.47,.43,.46,.446,.428,.524][i]
            rim(1,-.246,.246,y,.202,TRIM,SHADOW)
            band(1,-.183,.183,y,.158,SATIN,.030,radius=.054)
            band(1,-.168,.168,y,.136,FROST,.04,radius=.053)
            line(1,-.243,.243,y+.117,.019,CHROME,.033)
            if i in (0,5):
                line(1,-.868,.868,.831,.055,SPORT,.011,0.,-.035)
                line(1,-.801,.801,.835,.013,GARNET,.019,0.,-.034)
            elif i in (2,4,6):
                line(1,-.72,.72,.682,.018,SATIN,.014,0.,-.015)
            for s in (-1,1):
                a = [.418,.392,.316,.529,.465,.446,.661,.674][i]
                y0 = [.80,.792,.768,.745,.779,.818,.733,.735][i]
                h = [.096,.112,.139,.201,.164,.081,.239,.254][i]
                tilt = [.087,.107,.114,.171,.096,.105,.069,.052][i]
                bend = -.018 if i in (0,2,5) else .012
                rim(s,a,.954,y0,h,SPORT,WINE,tilt,bend,.18)
                for z in (-1,1):
                    line(s,a+.041,.917,y0+z*h*.239,.021,GARNET,.032,tilt*.84,bend)
                line(s,a+.028,.793,y0-.008,.023,TRACER,.035,tilt*.72,bend)
                if i in (3,4,6,7):
                    rim(s,.811,.936,y0-h*.51,.229,WINE,GARNET,.043,tap=-.16)
                    line(s,.829,.881,y0-h*.55,.045,LIGHT,.031,.019)
                # Return edges disappear around the rear haunches.
                z = self.floor+(self.deck-self.floor)*(y0+tilt*.5)
                end = self.endcap(d,s*.949,y0+tilt*.5,.023)
                strip = span(0.,1.,28)
                v = self.flank(self.tail+.295*strip,z+.028*strip,s,.004)
                v = np.vstack((end,self.endcap(d,s*.99,y0+tilt*.5,.007),v))
                p.tube(v,np.linspace(.023,.003,len(v)),WINE)
                line(s,.638,.847,.284,.015,GARNET,.017,.041)
                if i not in (0,3,5,6):
                    rim(s,.510,.796,.144,.095,SATIN,INK,.006,tap=.094)
                line(s,.02,.729,.215,.012,GRAPHITE,.011,.008)
            # Tailgate panel gap and seam under the lip.
            for s in (-1,1):
                t = span(.333,.96,30)
                u = s*(.622+.081*t-.103*ease((.423-t)/.125))
                p.tube(self.endcap(-1,u,t,.002),.0041,INK)
                p.tube(self.endcap(-1,span(0.,s*.52,16),.333,.003),.004,TRIM)

    def inside(self):
        p,c = self.p,self.car
        super().inside()
        for side in (-1,1):
            for x in [.079,-.84]:
                v = .431*side
                z = c.waist+.042
                p.cushion((x-.032,v,z),(.105,.213,.211),LEATHER,tilt=-.214,res=22)
                p.cushion((x-.082,v,z+.236),(.074,.131,.102),LEATHER,tilt=-.16,res=24)
                for off in [-.073,.073]:
                    p.tube([[x-.06,v+off,z+.158],[x-.089,v+off,z+.252]],.005,CHROME)
        p.cushion((.873,0,c.waist-.031),(.238,.695,.071),GRAPHITE,res=21)
        for side in (-1,1):
            p.cushion((-.625,side*.782,c.waist+.04),(.202,.039,.025),TRIM)
        p.cushion((self.b+.184,.0,c.height-.179),(.045,.142,.035),GRAPHITE,res=19)
        p.tube([[self.b+.095,0,c.height-.082],[self.b+.175,0,c.height-.164]],.012,TRIM)
        if self.tall:
            p.tube(self.shield(-1,span(-.473,.302,29),span(.162,.117,29))+[-.011,0,0],.011,SPORT)
        else:
            for z in span(.18,.697,11):
                p.tube(self.shield(-1,span(-.797,.797,25),z)+[.003,0,0],.00087,GRAPHITE)


def finishes():
    """Layered paint, windows with Fresnel transmission and deep lamp lenses."""
    import mats
    import bpy

    def surface(name, base, rough, metal=0., coat=0., finish=.063):
        m = mats.T(bpy,'Day '+name)
        b = m.bsdf(base,rough,metal=metal,Coat_Weight=coat,Coat_Roughness=finish)
        return m.out(b)

    def glazing(name, density, edge):
        m = mats.T(bpy,'Day '+name)
        # Two air / glass interfaces with a light loss travelling through
        # the laminate. No refraction offset for these single-panel panes.
        f = m.n('Fresnel',None,IOR=1.51).outputs[0]
        reflect = m.m('DIVIDE',m.mul(f,2.),m.add(1.,f))
        tint = m.mix(m.n('ObjectInfo').outputs['Random'],(.71,.85,.86),(.82,.91,.93))
        tinted = m.scale(tint,density)
        tint = m.scale(tinted,m.mr(f,.04,.75,1.,.43))
        thin = m.n('BsdfTransparent',None,Color=tint).outputs[0]
        mirror = m.bsdf((.934,.968,.998),edge,metal=1.)
        return m.out(m.n('MixShader',None,i0=reflect,i1=thin,i2=mirror).outputs[0])

    mat = mats.T(bpy,'Day enamel')
    coat = mat.n('ObjectInfo').outputs['Color']
    wear = mat.noise(mat.P,4.,3.)
    grain = mat.noise(mat.P,310.,3.)
    z = mat.sep(mat.P)[2]
    dust = mat.mul(mat.mr(z,.135,.611,.108,0.),mat.mr(wear,.29,.618,.27,.92))
    light = mat.n('RGBToBW',None,i0=coat).outputs[0]
    paint = mat.mix(dust,coat,(.22,.183,.141))
    paint = mat.scale(paint,mat.mr(grain,.30,.70,.905,1.085))
    # Dark metallics show a wide flake reflection underneath the clear film.
    metal = mat.mr(light,.028,.72,.596,.189)
    base = mat.bsdf(paint,mat.mr(wear,.34,.65,.201,.271),metal=metal,
                    Coat_Weight=1.,Coat_Roughness=.067,Coat_IOR=1.56)
    enamel = mat.out(base)
    rub = mats.T(bpy,'Day rubber')
    tint = rub.mix(rub.noise(rub.P,24.),(.006,.006,.007),(.019,.018,.017))
    tire = rub.out(rub.bsdf(tint,.64,rub.bump(rub.noise(rub.P,328.),.00032)))
    return [
        enamel,tire,glazing('laminate',.565,.042),
        surface('chrome',(.865,.863,.849),.080,1.),
        surface('plastic',(.014,.016,.018),.41,.08),
        surface('white marker',(.646,.699,.736),.135,.54,.86),
        surface('third light',(.228,.002,.005),.183,.34,.71),
        surface('black glass',(.004,.006,.009),.139,.28,.87),
        surface('air intake',(.003,.004,.005),.63,.16),
        surface('seams',(.004,.003,.003),.61),
        surface('machined faces',(.585,.579,.547),.239,.945,.09),
        surface('cloth',(.059,.047,.038),.697),
        surface('headlamp bowl',(.142,.163,.195),.176,.90,.91),
        glazing('panoramic glass',.221,.052),
        surface('anodised trim',(.396,.418,.445),.201,.919),
        surface('lamp housing',(.069,.003,.007),.15,.32,.8),
        glazing('clear glass',.877,.032),
        surface('frosted reflector',(.494,.162,.141),.17,.55,.88),
        surface('saddle',(.175,.134,.096),.393,.045),
        surface('graphite',(.035,.040,.047),.243,.58),
        surface('opal',(.355,.337,.316),.29,.26),
        surface('crystal',(.315,.379,.419),.087,.948,.122),
        surface('tail reflector',(.332,.003,.007),.169,.349,.837),
        surface('reveal',(.018,.016,.015),.482,.149)
    ]


def meshes():
    for name in FLEET:
        body = Saloon(name)
        v,q,ids,sv,st = body.build()
        # Clearer glass in front and on both driver doors. The stamped tint
        # remains across the rear bench, luggage area and tailgate.
        g = np.where(ids==GLASS)[0]
        ids[g[v[q[g],0].mean(axis=1) > (-.24 if not body.van else .068)]] = CLEAR
        yield name,v,q,ids,sv,st


def bounds(layout):
    from shapely.geometry import Polygon
    for (x,y,a,k,s,_),paint in layout:
        h,w,_ = FLEET[k].envelope*s
        matrix = [[cos(a),sin(a)],[-sin(a),cos(a)]]
        yield Polygon(np.array([[-h,-w],[-h,w],[h,w],[h,-w]])@matrix+[x,y])


def pitch_for(x,y,a,k,s,zfunc):
    car = FLEET[k]
    dx,dy = car.wheelbase*.5*s,car.track*.5*s
    floor = np.array([[zfunc(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
                       for v in (-dy,dy)] for u in (-dx,dx)])
    pitch = atan2(floor[0].mean()-floor[1].mean(),dx*2.)
    roll = atan2(floor[:,1].mean()-floor[:,0].mean(),dy*2.)
    # Flatten the loaded sidewall against the most distant of the four
    # contact planes. A tyre cannot cast a disconnected shadow.
    z = floor.mean()-.008-abs(floor[0,0]+floor[1,1]-floor[1,0]-floor[0,1])*.25
    return z, (roll,pitch)


def populate(_):
    import bpy
    from shapely.geometry import Point
    from shapely.ops import unary_union
    from recut import daylight
    import geo
    import scene
    import site_
    saved = {}
    assigned = layout(daylight.parking())
    outline = list(bounds(assigned))
    if any(a.intersects(b) for i,a in enumerate(outline) for b in outline[i+1:]):
        raise ValueError('Two vehicles overlap in plan')
    far = unary_union(outline).buffer(2.32)
    for o in bpy.data.objects:
        if not o.name.startswith('car_') or o.location.z < -20:
            continue
        x,y,_ = o.location
        if (-25.8<x<38.5 and -72<y<-15.5) or (13.8<x<35.2 and -17<y<21) or far.contains(Point(x,y)):
            o.hide_render = True
    group = scene.coll('Court')
    paints = finishes()
    stock = {}
    for name,v,q,ids,sv,st in meshes():
        o = geo.mesh(bpy,'Coach '+name,v,q,None,False,loc=(0,0,-500),col=group)
        me = o.data
        assert len(me.polygons)==len(ids)
        for mat in paints:
            me.materials.append(mat)
        me.polygons.foreach_set('material_index',ids)
        me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
        me.set_sharp_from_angle(angle=radians(37))
        o.hide_render = True
        stock[name] = o
        saved[name+'_v'],saved[name+'_t'] = sv,st
    for (x,y,a,k,s,row),clr in assigned:
        z,tilt = pitch_for(x,y,a,k,s,scene.gz)
        site_.inst(stock[k],(x,y,z),a,s,group,clr,tilt)
    HOME.mkdir(parents=True,exist_ok=True)
    np.savez(HOME/'cars.npz',**saved)
    return [r for r,_ in assigned]
