"""Dress the existing articulated cast and expose it to real scene lighting."""
from dataclasses import replace
from functools import lru_cache
from unittest.mock import patch
from math import sin
import numpy as np
from heart.people import walking as w
from heart.people.tailoring import Wardrobe, curve
from recut.walking import color, shoulder, PELVIS, HEAD, CHEST, BAG

# Pair a muted jacket with a longer, moving skirt or a full suit. These are
# reflectance swatches, independent of the light falling on the fabric.
WOOL = [
    ('273a50',None),('dad3c9','464b57'),('484950',None),
    ('ab6d68','7d474a'),('e9e0ce','6b7a74'),('37353a',None),
    ('adb0a1','535454'),('626264',None),('293c50',None),
    ('b18f79','63434a'),('f0decd','7b5950'),('2e343e',None),('8b9f9e','394452')
]
# Altered ease, stoop and fit change each profile well before individual
# stitching is visible. Keep the soles, eyes and shoulders on the rig.
WIDTH = [.992,.944,1.103,.976,1.094,1.023,1.079,1.071,1.04,1.06,.948,1.118,1.01]
DEPTH = [1.066,.95,1.16,1.02,1.088,.96,1.072,1.118,1.05,.973,.954,1.10,1.08]
CLOTH,SKIN,HAIR,LEATHER,METAL = range(5)


class Guest(w.Route):
    @lru_cache(32)
    def joints(self,t):
        from .manners import shoulders
        return shoulders(self,t,super().joints(t))

    def downlook(self,s):
        return w.cue(s,-1.72,-1.09,-.75,-.05)

    def gaze(self,t,s,f):
        with patch.object(w,'routes',lambda:self.company):
            look,nod = super().gaze(t,s,f)
        if self.index==10:
            # Let the eyes lead the gesture. The companion is trailing
            # on the left. Return to the line of travel before the bend.
            reply = w.cue(t,3.56,4.38,5.13,6.45)
            look += reply*(1.394-look)
            look += .22*w.cue(t,5.25,5.77,5.92,6.4)
            nod += .082*w.cue(t,4.37,4.62,4.69,4.95)
        elif self.index==11:
            look -= .238*w.cue(t,3.15,3.82,4.98,5.62)
        return look,nod

    def gesture(self,t,side):
        # One hand keeps the lapel in place. A second hand lifts halfway
        # towards a companion. Stagger these actions around the turn.
        if self.index==10 and side<0:
            return w.cue(t,3.99,4.49,4.94,5.59),.13,.24,1.68+.20*sin(t*6),.39,-.86
        if self.index==11 and side>0:
            return w.cue(t,5.36,5.88,6.29,6.92),.21,.188,1.44+.102*sin(t*6),.119,-.53
        if self.index==12 and side<0:
            return w.cue(t,1.79,2.45,4.10,5.20),.015,.124,1.82,-.16,-.82
        return super().gesture(t,side)


class DayCoat(Wardrobe):
    def __init__(self, route):
        self.kind = CLOTH
        self.surfaces = []
        super().__init__(route)
        self.materials = np.concatenate(self.surfaces).astype(np.int32)
        x,y,z = self.xyz.T
        # Shape the clothing between shoulders, hips and cuffs, never rescale
        # the skeleton or footprints. Vary jacket length with build.
        torso = curve((z-.77)/.14)*curve((1.507-z)/.15)
        loose = curve((1.56-z)/.295)*curve((z-.74)/.136)
        suit = self.weights[:,PELVIS]+self.weights[:,CHEST]
        torso *= suit
        loose *= suit
        x *= 1.+torso*(WIDTH[self.id]-1.)
        y *= 1.+torso*(DEPTH[self.id]-1.)
        y += loose*(.0045*np.sin(x*28.+1.2*self.id+z*5.)+.0031*np.cos(80.*z+13.*x))
        # The shoulders drop away from the neck, and the shirt collar
        # wraps behind the nape. Leave a visible span between chin and suit.
        cloth = np.unique(self.faces[self.materials==CLOTH])
        u = curve((z[cloth]-1.215)/.244)
        z[cloth] -= u*(.012+.020*curve((np.abs(x[cloth])-.075)/.135))
        if not self.fit:
            # Let the deltoid fall below the collar and slope forward at
            # the seam. A little left/right difference survives the turn.
            side = curve((np.abs(x[cloth])-.083)/.138)
            sleeve = side*curve((z[cloth]-1.195)/.205)
            bias = .004*np.sin(1.31*self.id)*np.tanh(30.*x[cloth])
            z[cloth] -= sleeve*((.015 if self.id==11 else .010)+bias)
            y[cloth] += sleeve*(.014-bias)
            x[cloth] *= 1.-.041*sleeve
        # Round the spine and shape the back of the jacket over the blades.
        back = curve((-y[cloth]-.019)/.084)
        fold = np.sin(35*z[cloth]+19*x[cloth]+self.id)*np.sin(86*z[cloth]+6*x[cloth])
        shoulder = np.exp(-((z[cloth]-1.29)/.17)**2)
        gather = np.exp(-((z[cloth]-1.08)/.15)**2)
        y[cloth] += back*(-.016*shoulder+.0071*gather*fold)
        # Restrain the collar and the upper panels of the sleeves while
        # allowing a free elbow and independent lower arm.
        for k in (w.R_THIGH+3,w.L_THIGH+3):
            arm = self.weights[:,k]*curve((z-1.26)/.18)*.71
            self.weights[:,k] -= arm
            self.weights[:,CHEST] += arm
        # Fit the jacket over the upper leg without raising the waist.
        # Keep track of the facing, jacket seam and vent as a single hem.
        coat = (suit>.75)&(z<1.035)&(z>.774)&(np.abs(x)<.221)
        if self.hanger is not None:
            coat[self.hanger] = False
        self.panels = idx = np.flatnonzero(coat)
        self.ease = curve((1.01-z[idx])/.184)
        length = [.021,-.031,-.012,.014,-.022,.020,.031,
                  .015,.015,-.012,-.019,.032,-.033][self.id]
        z[idx] -= self.ease*length
        # Bind again after the alterations.
        hom = np.pad(self.xyz,((0,0),(0,1)),constant_values=1)
        self.binding = (self.weights[:,:,None]*hom[:,None,:]).reshape(len(hom),-1)

    def add(self,V,F,material,bone,tint=None):
        index = self.kind
        super().add(V,F,material,bone,tint)
        if index in (SKIN,CLOTH):
            shade = color(material)
            if np.allclose(shade,self.skin,rtol=.11):
                index = SKIN
            elif self.kind==SKIN and shade.max()<.06:
                index = HAIR
        self.surfaces.append(np.full(len(self.f[-1]),index,'i4'))

    def crown(self,style,width):
        old,self.kind = self.kind,HAIR
        from .groom import grow
        grow(self,style,width)
        self.kind = old

    def head(self,haircut):
        self.kind = SKIN
        from .figure import Sections
        self.anatomy = Sections(self)
        self.anatomy.head()
        self.crown(haircut,self.anatomy.width)
        self.kind = CLOTH

    def hands(self,side,k,a):
        self.kind = SKIN
        self.anatomy.hand(side,k,a)
        self.kind = CLOTH

    def footwear(self,k,side,x):
        self.kind = LEATHER
        super().footwear(k,side,x)
        self.kind = CLOTH

    def handbag(self,side):
        self.kind = LEATHER
        super().handbag(side)
        x = shoulder(side,self.fit)[0]+side*.063
        self.kind = METAL
        for y in (-.079,.079):
            self.globe((x,y,.682),(.006,.009,.012),'b88d54',BAG,9,6)
        self.kind = CLOTH

    def pose(self,r,t):
        v = super().pose(r,t)
        j = r.joints(t)
        # Raise the free edges over each thigh. The two panels move in
        # opposing directions as a leg advances, then settle at a stop.
        ids = self.panels
        x,y,z = self.xyz[ids].T
        turn = j[PELVIS,:3]
        shift = np.zeros_like(x)
        for k,side in ((w.R_THIGH,1),(w.L_THIGH,-1)):
            wt = curve((.056+x*side)/.112)
            displacement = j[k,3]+side*.093*j[k,0]-j[PELVIS,3]-side*.093*turn[0]
            dy = (displacement@turn[1]+z*((j[k,2]-turn[2])@turn[1]))/r.scale**2
            shift += wt*dy*(.5+.46*np.tanh(54.*dy*y))
        below = self.ease*(shift+.013*np.tanh(y*26.))
        v[ids] += below[:,None]*turn[1]
        v[ids] += (self.ease*(np.sign(x)*.0064))[:,None]*turn[0]
        v[ids] += (self.ease*.18*np.abs(shift))[:,None]*turn[2]
        if self.hanger is not None:
            # Light breeze across the parking area. The coat stays pinned
            # at the waist while successive folds catch the air.
            cloth = self.xyz[self.hanger]
            x,y,z = cloth.T
            u = curve((.78-z)/(.78-self.hemline))
            w0 = 2.30*t+.83*self.id+7.8*x
            w1 = 5.40*t+.77*self.id+6.5*y
            lift = .0062*np.sin(w1)+.0049*np.cos(w0)
            v[self.hanger,0] -= u*(.017+.0085*np.sin(w0)+.007*np.sin(w1))
            v[self.hanger,1] += u*(.006*np.cos(w0)+.006*np.sin(w1))
            v[self.hanger,2] += lift*u
        return v


@lru_cache(1)
def cast():
    # Offset the trailing couple from the group ahead on the right. For a
    # camera on this side the second person would otherwise mask the first.
    parts = list(w.CAST)
    parts[8] = replace(parts[8],lane=-.303,cue=7.21)
    parts[9] = replace(parts[9],lane=.309,cue=9.93)
    parts[11] = replace(parts[11],cue=19.60)
    parts[12] = replace(parts[12],cue=22.18)
    with patch.object(w,'CAST',tuple(parts)):
        routes = [Guest(i) for i in range(len(parts))]
    for r in routes:
        r.company = routes
    # Preserve two distinct greetings and individually planted feet. A more
    # relaxed carrying arm, greater variation in upper body inclination and a
    # later reply from the second arrival soften the walk.
    fitted = []
    for i,r in enumerate(routes):
        r.style = WOOL[i]+r.style[2:]
        r.part = replace(r.part,wardrobe=r.style,
                         stoop=r.part.stoop+[.008,.025,.038,.006,.031,.022,.007,
                                             .025,.001,.021,.015,.035,.024][i],
                         swing=r.part.swing*(.82+.112*sin(i)))
        fitted.append(DayCoat(r))
    starts = np.cumsum([0]+[len(a.xyz) for a in fitted])
    faces = np.concatenate([a.faces+i for i,a in zip(starts,fitted)]).astype('i4')
    colour = np.concatenate([a.rgb for a in fitted]).astype('f4')
    surface = np.concatenate([a.materials for a in fitted])
    return routes,fitted,faces,colour,surface


def pose(t):
    routes,coats,faces,colour,_ = cast()
    return np.concatenate([a.pose(r,t) for r,a in zip(routes,coats)]),faces,colour


def shaders():
    import bpy
    import mats
    result = []
    for tag,rough,metal,sheen,coat in [
        ('Tailoring',.692,0.,.091,0.),('Complexion',.486,0.,.027,.035),
        ('Hair',.458,0.,.053,.004),('Leather',.316,0.,.075,.246),
        ('Hardware',.212,.892,0.,.082)
    ]:
        m = mats.T(bpy,tag)
        a = m.n('Attribute',dict(attribute_name='dye')).outputs['Color']
        # Pattern coordinates come from the material in its rest pose so
        # the subtle variation stays sewn to the cloth through every step.
        uv = m.n('Attribute',dict(attribute_name='pattern')).outputs['Vector']
        weave = m.noise(uv,150. if tag!='Hair' else 75.,2.,.63)
        n = m.bump(weave,.00054 if tag=='Tailoring' else .00028,.58)
        tex = m.scale(a,m.mr(weave,.28,.72,.881,1.083))
        params = dict(Subsurface_Weight=.146,Subsurface_Scale=.0032) if tag=='Complexion' else {}
        sh = m.bsdf(tex,rough,n,metal=metal,spec=.234,Sheen_Weight=sheen,**params,
                    Coat_Weight=coat,Coat_Roughness=.203)
        result.append(m.out(sh))
    return result


class Visitors:
    """One deforming triangle mesh for Cycles with persistent topology."""
    def __init__(self, t):
        import geo
        import bpy
        import scene
        v,f,c = pose(t)
        obj = geo.mesh(bpy,'Arrivals',v,[],None,False,T=f,loc=geo.ORG,col=scene.coll('Guests'))
        _,wardrobes,_,_,surfaces = cast()
        me = obj.data
        assert len(me.polygons)==len(f)==len(surfaces)
        for m in shaders():
            me.materials.append(m)
        me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
        me.polygons.foreach_set('material_index',surfaces)
        rgb = me.attributes.new('dye','FLOAT_COLOR','CORNER')
        rgba = np.ones((len(c),3,4),'f4')
        rgba[:,:,:3] = c[:,None,:]
        rgb.data.foreach_set('color',rgba.ravel())
        coord = me.attributes.new('pattern','FLOAT_VECTOR','POINT')
        coord.data.foreach_set('vector',np.concatenate([a.xyz for a in wardrobes]).ravel())
        me.update()
        self.obj = obj
        self.obj.pass_index = 1
        self.obj.cycles.use_deform_motion = False

    def move(self,t):
        v = pose(t)[0]
        self.obj.data.vertices.foreach_set('co',v.ravel())
        self.obj.data.update()
