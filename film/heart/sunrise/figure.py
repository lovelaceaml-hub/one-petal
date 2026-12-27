"""Fit anonymous head and hand sections to the existing church suits.

MakeHuman base and macro targets, CC0. See the asset manifest. The point
order stays fixed throughout the shot. Only clothed guests enter the set.
"""
from collections import defaultdict
from functools import lru_cache
from math import pi, sin
import numpy as np
from recut.walking import HEAD, CHEST, color
from heart.people.tailoring import curve, band
from .reference import checked


@lru_cache(None)
def topology():
    groups = defaultdict(list)
    points = []
    with checked('base.obj').open() as f:
        for line in f:
            if line.startswith('v '):
                points.append([float(t) for t in line.split()[1:]])
            elif line.startswith('g '):
                group = line.split()[1]
            elif line.startswith('f '):
                groups[group].append([int(t.split('/')[0])-1 for t in line.split()[1:]])
    return np.array(points),{k:np.array(q) for k,q in groups.items()}


@lru_cache(None)
def adjustment(label):
    change = np.loadtxt(checked(label+'.target'))
    v = np.zeros_like(topology()[0])
    v[change[:,0].astype(int)] = change[:,1:]
    return v


def unit(v):
    return v/np.linalg.norm(v)


class Sections:
    def __init__(self,coat):
        v,self.parts = topology()
        self.coat = coat
        i = coat.id
        maturity = [.21,.36,.79,.18,.48,.31,.32,.96,.11,.51,.13,.65,.57][i]
        family = 'female' if coat.fit else 'male'
        rng = np.random.default_rng(2308+93*i)
        morph = rng.dirichlet([1.24,1.39,1.44])
        points = v.copy()
        for label,factor in zip(('african','asian','caucasian'),morph):
            for age,weight in (('young',1.-maturity),('old',maturity)):
                points += adjustment('-'.join((label,family,age)))*weight*factor
        self.xyz = points
        self.s = .105 if coat.fit else .100
        self.eye = self.at('l-eye')*[0,1,1]
        # The neck leans forward slightly with respect to the shirt.
        self.origin = np.array([0.,.089 if coat.fit else .096,1.621])
        self.size = self.s*np.array([rng.uniform(.976,1.045),1.,rng.uniform(.986,1.031)])
        self.width = self.size[0]/.105

    def at(self,name):
        return self.xyz[self.parts['joint-'+name]].mean(axis=(0,1))

    def face(self,v):
        a = v-self.eye
        x,y,z = (a[:,[0,2,1]]*self.size+self.origin).T
        # Compress the nape to the inside of the jacket and turn the
        # corners of the mouth up very slightly during the greeting.
        low = curve((1.548-z)/.073)
        x = x*(1.-.18*low)
        y = y*(1.-.19*low)+.013*low
        mouth = 1.558 if self.coat.fit else 1.555
        smile = band(z,mouth,.013)*band(np.abs(x),.022,.013)*curve((y-.08)/.029)
        z = z+smile*(.0057 if self.coat.id in (3,4,10,11) else .0021)
        return np.stack([x,y,z],-1)

    def emit(self,points,q,shade,bone,reverse=False,tint=None):
        ids,indices = np.unique(q.ravel(),return_inverse=True)
        quads = indices.reshape(-1,4)
        tri = np.concatenate([quads[:,[0,1,2]],quads[:,[2,3,0]]])
        if reverse:
            tri = tri[:,::-1]
        self.coat.add(points[ids],tri,shade,bone,tint[ids] if tint is not None else None)

    def head(self):
        a = self.coat
        points = self.face(self.xyz)
        x,y,z = points.T
        q = self.parts['body']
        sel = (np.abs(x)<.121)&(z>1.442)&(y>-.145)&(y<.155)
        use = q[sel[q].all(1)]
        # Folds around the eyes, cheeks, nose, lips and lower jaw.
        front = curve((y-.05)/.048)
        socket = band(z,1.621,.018)*band(abs(x),.031,.022)*front
        ear = curve((abs(x)-.058)/.023)
        flush = band(z,1.589,.025)*band(abs(x),.043,.023)*front
        mouth = band(z,1.558 if a.fit else 1.555,.0079)*band(x,0.,.025)*front
        lip = curve((y-.104)/.010)*mouth
        shade = (.93-.24*socket-.147*ear+.041*flush-.205*lip
                 -.135*curve((1.542-z)/.053))*(.962+.054*front)
        n = len(a.c)
        self.emit(points,use,a.skin,(CHEST,HEAD,1.445,1.53),True,shade)
        idx = a.f[n]-a.idx+len(a.v[n])
        ids = np.unique(use)
        red = np.column_stack([.07*ear+.155*lip+.047*flush,
                               -.11*ear-.43*lip-.056*flush,-.25*lip-.052*flush])
        a.c[n] *= 1.+red[ids][idx].mean(1)
        # Cropped hair below the part blends into the nape. Keep a dark
        # undercoat below the loose locks at the back and over each ear.
        temple = curve((.075-y)/.038)
        border = 1.668-.091*curve((.031-y)/.103)+.013*np.sin(37*x+.54*a.id)
        taper = (.92*curve((z-border+.008)/.033)*temple)[ids][idx].mean(1)
        a.c[n] += (a.hair*.89-a.c[n])*taper[:,None]
        for side,key in ((-1,'r'),(1,'l')):
            eye = self.face(self.at(key+'-eye')[None,:])[0]
            eye[1] += .0042
            a.globe(eye,(.0129,.0131,.0122),'a89a8d',HEAD,15,11)
            a.globe(eye+[0.,.012,0.],(.0059,.0018,.0058),'432921',HEAD,14,8)
            a.globe(eye+[0.,.0131,0.],(.003,.0011,.003),'140e0d',HEAD,8,6)
            a.globe(eye+[.0019,.0139,.0024],(.001,.0006,.0008),'ddd8cf',HEAD,5,4)
            for i in (1,2):
                lashes = self.parts['helper-'+key+'-eyelashes-'+str(i)]
                self.emit(points,lashes,a.hair*.72,HEAD,True)
            # Place the brow and spectacle temples against the actual
            # surface of this head. Do not use the same width for every face.
            surface = points[ids]
            def skin(cx,cz):
                d = np.linalg.norm(surface[:,[0,2]]-[cx,cz],axis=1)
                return surface[d<max(.005,d.min()+.002),1].max()
            row = []
            for j,(u,h,r) in enumerate(((.012,.015,.0014),(.021,.019,.0032),
                                       (.032,.021,.0036),(.045,.020,.0029),(.055,.016,.001))):
                px,pz = side*u,eye[2]+h
                row.append((px,skin(px,pz)+.0007,pz,r))
            a.ribbon(row,a.hair*.74,HEAD,6)
            if a.fit:
                a.globe((side*.076,.010,1.571),(.0038,.0035,.0041),'dcc9a3',HEAD,6,5)
            if a.id in (2,7):
                ring = []
                for ang in np.linspace(0.,2.*pi,26):
                    d = .034+.025*np.cos(ang)
                    ring.append((side*d,.134-.32*d,1.620+.016*np.sin(ang),.0014))
                a.ribbon(ring,'51443b',HEAD)
                a.ribbon([(side*.059,.115,1.626,.0019),(side*.076,.072,1.625,.0019),
                          (side*.079,.006,1.623,.002)],'564b42',HEAD)
        if a.id in (2,7):
            a.ribbon([(-.012,.131,1.625,.0015),(0.,.134,1.628,.0016),
                      (.012,.131,1.625,.0015)],'705847',HEAD)

    def hand(self,side,k,center):
        # Robust anatomical axes from wrist and three metacarpals. This is
        # a local rest frame with the thumb in front, fingertips down.
        a = self.coat
        w = self.at('l-hand')
        u = unit(self.at('l-finger-3-1')-w)
        across = unit(np.cross(u,self.at('l-finger-2-1')-self.at('l-finger-5-1')))
        mat = np.column_stack((across,np.cross(across,u),-u))
        pt = (self.xyz-w)@mat
        q = self.parts['body']
        keep = ((abs(pt[:,0])<.79)&(abs(pt[:,1])<.86)&
                (pt[:,2]>-2.3)&(pt[:,2]<.52)&(self.xyz[:,0]>2.8))
        faces = q[keep[q].all(1)]
        x,y,z = pt.T*(.091 if a.fit else .089)
        sleeve = curve((z+.004)/.040)
        x = x-.013*sleeve
        y = y*(1.-.27*sleeve)+.007
        # A relaxed hand has a sequence of increasingly curled fingers.
        # The gripping hand wraps instead around the existing bag handle.
        carry = side==a.accessories
        open_palm = (a.id,side) in ((3,1),(4,-1),(10,-1),(11,1))
        d = np.maximum(0.,-z-.075)
        # In the original neutral hand the thumb is opposed and spread
        # well away from the palm. Adduct it on a resting hand and draw
        # the little finger in. Preserve a little space during the wave.
        thumb = curve((y-.025)/.018)*curve((x-.009)/.017)
        fingers = curve((-z-.056)/.066)
        closed = .34 if open_palm else 1.
        y -= closed*thumb*.023
        z -= closed*thumb*.016
        x -= closed*thumb*.009
        outside = curve((-.009-y)/.034)
        y += fingers*(.004+.010*outside)*(.30+.70*closed)
        if carry:
            phase = np.minimum(d*38.,2.76)
            x = x+.017*(1.-np.cos(phase))-.42*d-.003
            z = z+(d-.018*np.sin(phase))-.003
            y = y*.831
        elif not open_palm:
            bend = (.61+curve((.021-y)/.054)*.51)*curve(d/.071)
            x = x+.014*bend
            z = z+.009*bend
        else:
            x -= .17*d
            y = y*(1.+.065*curve(d/.067))
        skin = np.column_stack([center-side*x,y,.901+z])
        self.emit(skin,faces,a.skin,k,side>0,.94-.099*curve(d/.063))
