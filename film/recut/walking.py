"""Adults arriving for the service.

Local church axes in metres. +Y faces the entrance, Z is up. Each planted
foot has a fixed point on the surveyed ground. The knee follows two-bone IK.
The body, tailored clothing and personal items deform on the same skeleton.
No photographs or human scans are used.
"""
from functools import lru_cache
from pathlib import Path
import os
import math
import numpy as np

TWO_PI=2*math.pi
LEG=.433
HEEL=.084
HIP=.912
KNEE=.498
PELVIS,CHEST,HEAD=0,1,2
R_THIGH,R_SHIN,R_FOOT,R_UPPER,R_FORE=3,4,5,6,7
L_THIGH,L_SHIN,L_FOOT,L_UPPER,L_FORE=8,9,10,11,12
BAG=13
NB=14
Z=np.array([0.,0.,1.])
X=np.array([1.,0.,0.])
Y=np.array([0.,1.,0.])
I=np.eye(3)
ORG=(-13.7,-12.885,0.)

def ease(x):
    u=max(0.,min(1.,x))
    return u*u*(3.-2.*u)

def dot(a,b):
    return float(a[0]*b[0]+a[1]*b[1]+a[2]*b[2])

def norm(a):
    return math.sqrt(dot(a,a))

def unit(a):
    return a/max(norm(a),1.e-9)

def cross(a,b):
    return np.array([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]])

def rx(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def ry(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,0.,s],[0.,1.,0.],[-s,0.,c]])

def rz(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def frame(front):
    return np.column_stack(([front[1],-front[0],0.],front,Z))

def bone(a,b,right):
    up=unit(a-b)
    front=unit(cross(up,right))
    return np.column_stack((cross(front,up),front,up))

def shoulder(side,fitted):
    return np.array([( .181 if fitted else .212 )*side,0.,1.418])

def hip(side):
    return np.array([.093*side,0.,HIP])

def floor_data():
    base=Path(__file__).resolve().parent
    roots=[base,*base.parents]
    for key in ('ONE_PETAL_ROOT','F'):
        if key in os.environ: roots.append(Path(os.environ[key]))
    for root in roots:
        for folder in ('film/vegas/data','vegas/data','data'):
            p=root/folder/'ground_height.npy'
            if p.is_file():return np.load(p)
    raise FileNotFoundError('The church ground survey, ground_height.npy, is required.')

@lru_cache(None)
def ground():
    return floor_data()

def curb(x):
    return float(np.interp(abs(x),[3.7,4.6,6.3,7.6,30],[2.80,2.86,2.95,2.985,2.985]))

def level(x,y):
    if y>=-curb(x):
        if abs(x)<=3.70:return .160
        return float(np.interp(x,[-18,-8,0,8,16,27,31],[.165,.185,.165,.145,.09,.02,0])-.012*max(0.,-y)/(curb(x)-.155))
    # The asphalt and the final four metres of the forecourt use this same sample.
    u=(x+ORG[0]+140)*2-.5
    v=(115-ORG[1]+max(-y,3.9))*2-.5
    i,j=int(v),int(u)
    a,b=v-i,u-j
    gz=ground()
    return float((gz[i,j]*(1-a)+gz[i+1,j]*a)*(1-b)+(gz[i,j+1]*(1-a)+gz[i+1,j+1]*a)*b)

# side, crossing time, lane, approach from lateral offset, extra distance
# down the aisle, height, coat, skirt (or trousers), hair, skin, hair shape,
# bag hand, gait speed. The direction of travel changes smoothly in the lot.
_GUESTS=[
 (-1, 1.05,-.31, 6.5,3.8, 1.79,'293952',None,    '292222','c99377',0, 0,1.12),
 (-1, 2.09, .34, 6.8,3.7, 1.64,'edd2bc','864f54','40231f','aa6e51',2,-1,1.08),
 (-1, 5.84, .33, 7.0,4.2, 1.68,'b4d5e2','42577c','251c1d','ce9775',3, 1,1.20),
 (-1, 7.18,-.25,-1.7,5.8, 1.82,'4a4d50',None,    '211f21','88583f',1, 0,1.15),
 (-1,10.78, .31,10.8,3.1, 1.63,'ede7dd','5d705e','47352b','ba8662',4,-1,1.18),
 (-1,13.28,-.24,10.0,4.6, 1.76,'283645',None,    '2b2225','efbe99',0, 0,1.11),
 (-1,14.94, .18,-4.2,8.1, 1.70,'b46f77','9b5761','624334','e5b792',5, 1,1.02),
 ( 1,  .43,-.28,-4.1,4.8, 1.65,'d9d5bf','444041','302126','b5795c',4,-1,1.13),
 ( 1, 1.81, .05,-4.0,6.1, 1.85,'30323a',None,    '1c181b','855136',0, 0,1.16),
 ( 1, 4.38,-.32, 4.5,4.2, 1.73,'49495a',None,    '7b7368','d19974',1, 0,1.13),
 ( 1, 5.61, .29, 4.2,5.3, 1.60,'deb5b7','725267','342324','cc9277',3, 1,1.08),
 ( 1, 9.98,-.32,-4.6,5.7, 1.72,'eae4d4','c4aaa1','34231d','e6b28c',2, 0,1.18),
 ( 1,11.38, .31,-4.8,7.5, 1.81,'354961',None,    '241d1b','a87051',0, 0,1.13),
 ( 1,13.65, .22,13.5,4.4, 1.62,'60938c','354b52','241b1b','ad7657',5,-1,1.14),
]

class Route:
    def __init__(self,index):
        self.index=index
        side,when,lane,off,reach,h,*style,pace=_GUESTS[index]
        self.side=side
        self.when=when
        self.lane=lane
        self.style=style
        self.fitted=style[1] is not None
        self.scale=h/1.752
        self.reach=.588*self.scale*(1+.036*math.cos(2.4*index))
        self.period=self.reach/pace
        self.strike=index%2
        self.gesture=(-1 if index in [0,2,5,7,9,12,13] else 1)
        # The two diagonal-striped access paths narrow under the arches.
        gate=5.63 if side<0 else 5.47
        center=5.44 if side<0 else 5.30
        gate+=lane
        center+=.55*lane
        t=np.linspace(1.56,0.,257)
        x=gate+off*t*t*(1.55-.55*t)
        y=-8.64-reach*t
        s1=np.stack((x,y),1)
        t=np.linspace(0.,1.,179)[1:]
        x=gate+(center-gate)*t*t*(3.-2.*t)
        y=-8.64+(8.64-1.78)*t
        # Cross curb at a prescribed phase with a shoe planted on each side.
        f=np.interp(0.,y+np.array([curb(w) for w in x]),t)
        s2=np.stack((x,y),1)
        # Turn past the pilaster and into the open side leaf.
        a=np.linspace(0.,math.pi*.5,101)[1:]
        rad=1.78-.739
        s3=np.stack((center+rad*(np.cos(a)-1),-1.78+rad*np.sin(a)),1)
        s4=np.array([[2.33,-.739]])
        r=.945
        s5=np.stack((2.33-r*np.sin(a),-.739+r*(1.-np.cos(a))),1)
        # Continue in two lanes through the hall rather than disappearing at the door.
        s6=np.array([[2.33-r,7.90]])
        self.xy=np.concatenate((s1,s2,s3,s4,s5,s6))
        self.xy[:,0]*=side
        a0=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(self.xy,axis=0),axis=1))]
        k=slice(len(s1),len(s1)+len(s2))
        self.arc=a0-np.interp(f,t,a0[k])
        # Follow the actual asphalt and gain the curb height through the
        # leading step. A raw height field at the hips would pop up by the
        # full curb rise just as the rear shoe lifts.
        self.basez=np.array([level(*q) for q in self.xy])
        lo,hi=-.34,.43
        low,high=np.interp([lo,hi],self.arc,self.basez)
        for i,s in enumerate(self.arc):
            if lo<s<hi:self.basez[i]=blend(low,high,ease((s-lo)/(hi-lo)))
        self.footprints=[]
        # Cache contacts on fixed points through the shot. Time zero lies
        # within a stride, not necessarily at heel strike.
        self.start=int(self.phase(0))-6
        stop=int(self.phase(10.5))+6
        self.footprints=[self.contact(i) for i in range(self.start,stop+1)]
    def phase(self,t):
        return .5+(t-self.when)/self.period
    def distance(self,q):
        s=(q-.5)*self.reach
        # Shorten steps slightly in the narrow entrances.
        def soften(u):
            if u<-.54:return 0.
            if u>.54:return u
            return (u+.54)**2/2.16
        return s-.14*(soften(s)-soften(s-5.))
    def point(self,s):
        return np.array([np.interp(s,self.arc,self.xy[:,0]),np.interp(s,self.arc,self.xy[:,1]),0.])
    def heading(self,s,d=.15):
        return unit(self.point(s+d)-self.point(s-d))
    def contact(self,q):
        s=self.distance(q)
        forward=self.heading(s,.19)
        side=1 if q%2==self.strike else -1
        lateral=.077*side
        p=self.point(s)+lateral*cross(forward,Z)
        p[2]=level(p[0],p[1])+.002
        return p,forward
    def footprint(self,q):
        i=q-self.start
        return self.footprints[i] if 0<=i<len(self.footprints) else self.contact(q)
    def foot(self,q,side):
        # A shoe occupies a fixed footprint 53 percent of the stride.
        k=self.strike if side>0 else 1-self.strike
        i=k+2*math.floor((q-k+.53)/2.)
        k=q-i
        p,f=self.footprint(i)
        if k>.53:
            h,g=self.footprint(i+2)
            u=(k-.53)/.94
            t=ease(u)
            z=(h[2]-p[2])
            v=p+(h-p)*t
            if z>.055:
                # Lift the whole foot clear before its toe reaches the curb.
                v[2]=p[2]+z*ease(u/.32)
            v[2]+=(.089+.10*max(0.,z))*math.sin(math.pi*u)**1.35
            pitch=-.43*(1.-ease((u-.16)/.72))+.16*ease((u-.16)/.72)
            f=unit(f+(g-f)*t)
        else:
            v=p.copy()
            pitch=.16*(1.-ease((k+.53)/.18))-.43*ease((k-.22)/.31)
        F=frame(f)@rz(-side*.079)
        r=rx(pitch)
        pivot=np.array([0.,(-.077 if self.fitted else -.080) if pitch>0 else (.195 if self.fitted else .206),0.])*self.scale
        ankle=v+F@(pivot+r@(Z*HEEL*self.scale-pivot))
        return ankle,F@r
    def joints(self,t):
        scale=self.scale
        q=self.phase(t)
        s=self.distance(q)
        center=self.point(s)
        F=frame(self.heading(s,.24))
        fr,rt=F[:,1],F[:,0]
        # Positive when the right foot is centered under the hips.
        st=math.pi*(q-self.strike)
        sway=math.cos(st)
        step=math.sin(st)
        roll=.019*sway
        center+=rt*(.024*sway*scale)
        center[2]=float(np.interp(s,self.arc,self.basez))
        # A moderate counterrotation between the hips and ribcage.
        pelvis=F@rz(-.093*step)@ry(-roll)
        chest=F@rz(.092*step)@rx(-.054-.018*math.sin(.73*t+self.index))@ry(.016*sway)
        legs=[]
        ground_z=center[2]
        highpoint=ground_z+scale*(.921+.025*math.cos(2.*st))
        for k,side in [(R_THIGH,1),(L_THIGH,-1)]:
            ankle,shoe=self.foot(q,side)
            of=pelvis@hip(side) - (HIP*Z)
            P=center+of*scale
            legs.append((k,side,ankle,shoe,P))
            # The posterior knee can extend but will not invert.
            leg2=((LEG*2-.004)*scale)**2-(P[0]-ankle[0])**2-(P[1]-ankle[1])**2
            avail=ankle[2]+math.sqrt(max(.20,leg2))-of[2]*scale
            highpoint=.5*(highpoint+avail-math.hypot(highpoint-avail,.017))
        center[2]=highpoint
        out=np.empty((NB,4,3),np.float32)
        def bind(i,r,p,ref):
            out[i,:3]=r.T*scale
            out[i,3]=p-r@(scale*ref)
        bind(PELVIS,pelvis,center,Z*HIP)
        spine=center+pelvis@(Z*.13*scale)
        bind(CHEST,chest,spine,Z*(HIP+.13))
        C=spine+chest@(Z*(1.487-HIP-.13)*scale)
        # Small glances toward a companion, then anticipate the turn.
        look=self.gesture*(.018+.161*ease(math.sin(.91*t+self.index*1.8)*1.5))+.022*step
        if s>0:look*=1.-ease(s/1.5)
        G=frame(self.heading(s+.24,.35))
        bind(HEAD,G@rz(look)@ry(-.04*sway)@rx(-.016+.019*math.sin(2.*st+.61)),C,Z*1.487)
        for k,side,foot,shoe,P in legs:
            P[2]+=highpoint-ground_z
            ray=foot-P
            length=norm(ray)
            bend=unit(ray)
            front=unit(fr+side*.045*rt)
            rise=math.sqrt(max(1.e-8,(LEG*scale)**2-(.5*length)**2))
            knee=(P+foot)*.5+rise*unit(front-dot(front,bend)*bend)
            bind(k, bone(P,knee,rt)*[1.,1.,LEG/(HIP-KNEE)], P,hip(side))
            bind(k+1,bone(knee,foot,rt)*[1.,1.,LEG/(KNEE-HEEL)],foot,np.array([.093*side,0.,HEEL]))
            bind(k+2,shoe,foot,np.array([.093*side,0.,HEEL]))
            # A slight soft lag from elbow to cuff. The hand with the bag
            # swings less, and gravity keeps the bottom of the bag nearly level.
            hasbag=self.style[-1]==side
            amplitude=(.119 if hasbag else .279)*(.97+.093*math.sin(self.index*2.3))
            theta=side*amplitude*math.sin(st+.095)
            abduction=(.158 if hasbag else .089)+.018*math.sin(st+.54)
            flex=.213+(.101 if hasbag else .069)*math.sin(st-.16)*side
            shut=chest@ry(-abduction*side)@rx(theta-.136)
            lower=shut@ry(.055*side)@rx(flex)
            sh=shoulder(side,self.fitted)
            P0=spine+chest@((sh-Z*(HIP+.13))*scale)
            P1=P0+shut@(-.297*scale*Z)
            bind(k+3,shut,P0,sh)
            bind(k+4,lower,P1,sh-.297*Z)
            if hasbag:
                handle=sh+np.array([side*.007,0.,-.606])
                P2=P1+lower@((handle-(sh-.297*Z))*scale)
                bind(BAG,F@ry(-.038*side)@rx(theta*.68+.024*step),P2,handle)
        if not self.style[-1]:out[BAG]=out[PELVIS]
        return out

def color(code):
    if isinstance(code,str):
        levels=np.array(tuple(bytes.fromhex(code)),dtype=float)/255.
        return np.where(levels>.04045,((levels+.055)/1.055)**2.4,levels/12.92)
    return np.array(code)

def blend(a,b,w):
    return a+(b-a)*w

def rings_connect(n,m):
    I=np.arange(m*n).reshape(m,n)
    a,b=I[:-1],np.roll(I[:-1],-1,axis=1)
    f=np.concatenate([np.stack((a,b,b+n),-1),np.stack((a,b+n,a+n),-1)],1).reshape(-1,3)
    k=np.arange(1,n-1)
    cap=np.stack([np.zeros_like(k),k+1,k],1)
    return np.concatenate((f,cap,cap[:,::-1]+(m-1)*n))

class Tailor:
    """A common garment template with each shape driven by its own joints."""
    def __init__(self,route):
        self.id=route.index
        self.fit=route.fitted
        self.coat,self.skirt,self.hair,self.skin,haircut,purse=route.style
        self.coat=color(self.coat)
        self.hair=color(self.hair)
        self.skin=color(self.skin)
        if self.fit:self.skirt=color(self.skirt)
        self.rng=np.random.default_rng(9701+self.id)
        self.hanger=None
        self.idx=0
        self.v=[]
        self.f=[]
        self.c=[]
        self.w=[]
        self.tailor_body()
        self.head(haircut)
        for k,side in ((R_THIGH,1),(L_THIGH,-1)):
            self.sleeve(side,k+3)
            self.leg(side,k)
        if self.fit:
            self.dress()
        if purse:self.handbag(purse)
        self.xyz=np.concatenate(self.v).astype(np.float32)
        self.faces=np.concatenate(self.f).astype(np.int32)
        self.rgb=np.concatenate(self.c).astype(np.float32)
        self.weights=np.concatenate(self.w).astype(np.float32)
        assert np.allclose(self.weights.sum(axis=1),1.)
        # Linear blend skinning in homogeneous coordinates. One matrix
        # product per actor per sample, including the small cuff details.
        V=np.pad(self.xyz,((0,0),(0,1)),constant_values=1)
        self.binding=(self.weights[:,:,None]*V[:,None,:]).reshape(len(V),-1)
        del self.v,self.w,self.c,self.f
    def add(self,V,F,material,bone,tint=None):
        verts=np.asarray(V).reshape(-1,3)
        faces=np.asarray(F).reshape(-1,3)
        self.v.append(verts)
        self.f.append(faces+self.idx)
        self.idx+=len(verts)
        col=np.tile(color(material),(len(faces),1))
        if tint is not None:col*=np.asarray(tint).ravel()[faces].mean(1)[:,None]
        self.c.append(col)
        W=np.zeros((len(verts),NB))
        if callable(bone):
            for i,w in bone(verts):W[:,i]+=w
        elif isinstance(bone,tuple):
            a,b,lo,hi=bone
            q=np.clip((verts[:,2]-lo)/(hi-lo),0.,1.)
            q*=q*(3-2*q)
            W[:,a]=1.-q
            W[:,b]=q
        else: W[:,bone]=1.
        self.w.append(W)
    def loft(self,profile,shade,bone,sides=10,fold=None,soft=1.,rotate=0.):
        # Each horizontal section has an individually chosen centre and radii.
        z,x,y,u,v=np.asarray(profile,float).T[:,:,None]
        ang=(np.arange(sides)/sides*TWO_PI+rotate)[None,:]
        co,si=np.cos(ang),np.sin(ang)
        a,b=co,si
        if soft!=1:
            a=np.copysign(abs(a)**soft,a)
            b=np.copysign(abs(b)**soft,b)
        points=np.stack([x+a*u,y+b*v,z+ang*0],2)
        alpha=fold(points,ang) if fold else None
        self.add(points,rings_connect(sides,len(z)),shade,bone,alpha)
    def globe(self,point,r,shade,bone,n=8,m=6):
        x,y,h=point
        a,b,c=r
        self.loft([(h+c*math.sin(phi),x,y,a*math.cos(phi),b*math.cos(phi))
                   for phi in np.linspace(-1.45,1.45,m)],shade,bone,n)
    def ribbon(self,profile,shade,bone,n=5):
        # A tube around a polyline. Reproject one transverse axis at each
        # point so that the sections don't spin around a tight corner.
        p=np.array(profile)
        d=np.gradient(p[:,:3],axis=0)
        d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1.e-8)
        a=np.array([0.,0.,1.]) if abs(d[0,2])<.8 else X
        aa=[]
        for e in d:
            a=unit(a-e*dot(e,a))
            aa.append(a)
        aa=np.array(aa)
        bb=np.cross(d,aa)
        k=np.arange(n)/n*TWO_PI
        self.add(p[:,None,:3]+p[:,None,3:]*(aa[:,None,:]*np.cos(k)[None,:,None]+bb[:,None,:]*np.sin(k)[None,:,None]),rings_connect(n,len(p)),shade,bone)
    def cloth(self,xyz,a):
        z=xyz[...,2]
        h=np.cos(z*34.+np.sin(a*4.)*1.5+self.id*1.6)
        wave=.0018*h+.001*np.sin(a*7+z*9)
        xyz[...,0]+=wave*np.cos(a)
        xyz[...,1]+=wave*np.sin(a)
        return 1.+.032*h
    def tailor_body(self):
        fitted=self.fit
        upper=(PELVIS,CHEST,.98,1.19)
        # Offset each size in breadth as well as height.
        Xw=(.88 if fitted else 1.)*(1.+.042*math.sin(self.id*5.24))
        D=(.92 if fitted else 1.)*(1.+.04*math.cos(self.id*8.07))
        if fitted:
            jacket=[(.873,.211,.131,-.003),(.883,.211,.133,-.003),
                    (.917,.206,.134,-.005),(.972,.191,.132,-.005),
                    (1.035,.174,.117,-.004),(1.070,.169,.114,-.005),
                    (1.100,.170,.110,0.),(1.115,.172,.112,.002),
                    (1.168,.176,.110,0.),(1.225,.185,.121,.006),
                    (1.290,.194,.141,.015),(1.335,.190,.141,.008),
                    (1.399,.194,.118,.002),(1.439,.197,.090,-.005),
                    (1.460,.180,.076,-.004),(1.485,.113,.073,.003),
                    (1.499,.072,.062,.004)]
        else:
            jacket=[(.794,.196,.129,.001),(.803,.197,.129,.001),
                    (.845,.196,.130,.002),(.89,.189,.132,0.),
                    (.948,.184,.129,-.005),(.995,.177,.125,-.002),
                    (1.073,.166,.120,.002),(1.099,.165,.121,.003),
                    (1.145,.166,.119,.005),(1.225,.177,.122,.003),
                    (1.285,.187,.127,.002),(1.343,.202,.129,-.002),
                    (1.406,.21,.116,-.007),(1.438,.222,.098,-.009),
                    (1.46,.213,.078,-.006),(1.485,.120,.074,.004),
                    (1.496,.073,.068,.008)]
        def folds(q,a):
            tint=self.cloth(q,a)
            z=q[...,2]
            # Pull from shoulder blades and the jacket vent.
            lap=np.cos(a*4.0+z*1.3)**16
            q[...,1]+=.0034*np.sin(z*18)*lap
            q[...,2]+=.0062*np.cos(2*a+1.2)*np.clip((1.-z)*9.,0.,1.)
            return tint*(1.-.06*lap)
        self.loft([(z,0.,y,w*Xw,d*D) for z,w,d,y in jacket],self.coat,upper,20,folds,.92)
        fy=lambda z:float(np.interp(z,[p[0] for p in jacket],[p[3]+p[2]*D for p in jacket]))
        linen='ede7d9' if fitted else ['f3f4ee','e7ecf3','f0f1f6'][self.id%3]
        self.loft([(1.412,0.,.008,.060,.071),(1.494,0.,.010,.061,.063),
                   (1.534,0.,.012,.051,.053),(1.593,0.,.013,.058,.057)],self.skin,HEAD,11)
        # Shirt collar, then the upturned back of the lapels.
        self.loft([(1.449,0.,.023,.099,.083),(1.489,0.,.010,.083,.068),
                   (1.510,0.,.009,.067,.067),(1.520,0.,.009,.063,.062)],linen,CHEST,13)
        self.loft([(1.468,0.,.0,.120,.081),(1.474,0.,.0,.126,.083),
                   (1.498,0.,.004,.089,.079),(1.505,0.,.004,.083,.077)],
                  self.coat*.92,CHEST,15)
        for side in (-1,1):
            # Triangles on a subtle convex shirt front and lapels.
            points=[]
            for z,a,b in [(1.208,.0001,.014),(1.299,.026,.066),(1.34,.043,.089),
                          (1.399,.066,.111),(1.437,.074,.114),(1.473,.070,.090)]:
                y=fy(z)
                points.append([[0.,y+.007,z],[a*side,y+.006-.035*(a/.12)**2,z],
                               [b*side,y+.007-.029*(b/.123)**2,z]])
            p=np.array(points).reshape(-1,3)
            for i,sh in enumerate((linen,self.coat*1.11)):
                f=[]
                for k in range(5):
                    t=k*3+i
                    f.extend([(t,t+3,t+4),(t,t+4,t+1)])
                f=np.array(f)[:,::side]
                used,inverse=np.unique(f.ravel(),return_inverse=True)
                self.add(p[used],inverse.reshape(-1,3),sh,upper)
            # A slit pocket with a welt and a visible lower edge.
            if not fitted:
                x=side*.117
                self.ribbon([(x-.049,.120 if side>0 else .063,1.028,.0055),
                             (x,.097,1.022,.006),(x+.049,.063 if side>0 else .120,1.018,.005)],self.coat*.74,upper)
        if not fitted:
            tie=['8d3843','9bb7c7','486791','8e6b55'][self.id%4]
            self.loft([(z,0.,fy(z)+.012,w,.005) for z,w in
                       [(1.217,.001),(1.271,.023),(1.36,.010),(1.411,.011),
                        (1.428,.021),(1.456,.017)]],tie,upper,6)
            self.ribbon([(0.,-D*.131,.804,.0025),(0.,-D*.132,.889,.002),
                         (0.,-D*.135,.950,.0015)],self.coat*.41,PELVIS,4)
        else:
            # Bound hem on the fitted jacket.
            self.loft([(.879,0.,-.004,.212*Xw,.133*D),(.888,0.,-.003,.212*Xw,.133*D)],
                      self.coat*.79,PELVIS,18,soft=.92)
        for z in (1.115,1.195):
            self.globe((.008,fy(z)+.004,z),(.0065,.003,.0065),
                       'af9073' if fitted else '302925',upper,6,4)
    def head(self,haircut):
        # Forehead, bridge, jaw, hairline and a high cheek plane.
        w0=.967 if self.fit else 1.044
        rings=[(1.512,.022,.033,.062),(1.520,.046,.058,.048),
               (1.549,.064,.076,.039),(1.580,.075,.092,.029),
               (1.609,.080,.094,.021),(1.635,.079,.098,.017),
               (1.660,.079,.099,.016),(1.687,.076,.094,.016),
               (1.718,.062,.073,.019),(1.737,.038,.042,.015),
               (1.741,.012,.018,.015)]
        self.loft([(z,0.,y,w*w0,d) for z,w,d,y in rings],self.skin,HEAD,14)
        self.loft([(1.565,0.,.106,.011,.008),(1.576,0.,.118,.017,.016),
                   (1.583,0.,.120,.013,.018),(1.622,0.,.11,.008,.007)],self.skin,HEAD,7)
        for s in (-1,1):
            self.globe((s*.079*w0,.008,1.588),(.012,.019,.032),self.skin*.86,HEAD,7,6)
            self.ribbon([(s*.009,.108,1.627,.0035),(s*.032,.108,1.632,.004),
                         (s*.054,.092,1.624,.002)],self.hair,HEAD,4)
            self.globe((s*.031,.106,1.609),(.012,.005,.0045),self.hair*.42,HEAD,6,4)
            if self.fit:
                self.globe((s*.084,.009,1.559),(.005,.005,.0065),'dec79c',HEAD,6,4)
        self.globe((0.,.109,1.547),(.022,.0025,.0035),self.skin*[.72,.48,.55],HEAD,7,4)
        # Shape a continuous cap around the face; longer styles extend into
        # a contoured bob, a ponytail or a gathered bun below the ears.
        n=20
        a=(TWO_PI*np.arange(n)/n)[None,:]
        u=np.linspace(0.,1.,10)[:,None]
        h=np.sin(a)
        rear=np.clip((.53-h)/.9,0.,1.)
        blend_front=np.clip((h+.02)*1.92,0.,1.)
        blend_front=blend_front**2*(3.-2*blend_front)
        low=1.53+.14*blend_front
        if haircut==1:low+=.035*blend_front+.010
        low+=.014*np.sin(a*2.+.34)+.006*np.cos(5.*a+.3*self.id)
        cap_top=1.747+(.014 if self.fit else .006)
        zz=low+(cap_top-low)*u
        ht=np.clip((zz-1.65)/(.001+cap_top-1.65),-1,1)
        r=np.sqrt(1-ht*ht)
        r=np.where(ht<0,1.-(.215-.085*self.fit)*ht*ht,r)
        r+=.025*np.sin(a*3-ht*2.9)*np.maximum(0,1.-ht**2)+.029
        width=.086*w0+(.006 if self.fit else 0.)
        xx=width*r*np.cos(a)+(.006 if self.id%2 else -.007)*(u-.4)
        yy=.014+.112*r*h+.009*(1.-u)
        yy-=.014*rear*(.75-.55*u)
        vv=np.stack([xx,yy,zz],2)
        tint=(.82+.20*u+.119*np.cos(a*9+ht*2.3+self.id))
        self.add(vv,rings_connect(n,len(u)),self.hair,HEAD,tint)
        if haircut==1:
            # Cropped silver crown.
            self.globe((0.,.016,1.667),(.086,.107,.082),self.hair,HEAD,11,6)
        if haircut>=2:
            length={2:.20,3:.09,4:.13,5:.240}[haircut]
            levels=10
            sweep=np.linspace(math.pi*.77,math.pi*2.21,17)[None,:]
            v=np.linspace(0.,1.,levels)[:,None]
            taper=np.where(v<.75,.89+.20*v,.99-.64*(v-.75))
            if haircut==2:
                # Draw into the clasp.
                taper*=.60+.51*v
            if haircut==3:
                taper*=.34+.72*v
            z=1.653-(1.-v)*(length+.025*(.6+.4*np.cos(sweep*2.5)))
            curl=.005*np.cos(7*sweep+v*4.5)+.004*np.cos(4*sweep+v*-2)
            x=(taper*.104+curl)*np.cos(sweep)+.007*np.sin(5*v+self.id)*(1.-v)
            y=(.106+curl)*np.sin(sweep)-.006-.05*(1.-v)
            if haircut in (2,3):y-=.030*(1.-v)
            # Open surface, wrapped around shoulders, with a turned inside.
            m=x.shape[1]
            interior=np.stack([x*.84,y+.009,z+.004],-1)[:,::-1]
            exterior=np.stack([x,y,z],-1)
            V=np.concatenate([exterior,interior],1)
            val=.9+.11*np.cos(sweep*12+v*2.6)+.09*v
            self.add(V,rings_connect(m*2,levels),self.hair,HEAD,np.concatenate([val,val*.63],1))
            if haircut==3:
                self.globe((0.,-.103,1.555),(.068,.056,.065),self.hair*.75,HEAD,11,8)
            if haircut==2:
                self.globe((0.,-.115,1.55),(.04,.031,.034),'302523',HEAD,8,5)
    def sleeve(self,side,k):
        coat=self.coat
        side_x=shoulder(side,self.fit)[0]
        bulk=.90 if self.fit else 1.
        a=side_x
        t=(k+1,k,1.066,1.178)
        pr=[(.914,.044),(.925,.047),(.948,.047),(.995,.048),
            (1.023,.050),(1.072,.053),(1.093,.055),(1.109,.053),
            (1.123,.056),(1.136,.056),(1.155,.054),(1.191,.060),
            (1.248,.064),(1.307,.070),(1.352,.069),(1.391,.072),
            (1.414,.068),(1.443,.055),(1.456,.029),(1.459,.014)]
        self.loft([(z,a-.016*ease((z-1.405)*21)*side,-.004,r*bulk,(r+.013)*bulk)
                   for z,r in pr],coat,t,9,self.cloth)
        # Light border at the wrist, followed by skin and a curled thumb.
        self.loft([(.895,a,0.,.035,.044),(.901,a,0.,.037,.045),
                   (.931,a,0.,.034,.045)],'ede9df',k+1,9)
        self.loft([(.760,a-.017*side,.0,.007,.018),(.773,a-.012*side,.003,.017,.031),
                   (.798,a-.003*side,.002,.019,.040),(.826,a,.002,.021,.043),
                   (.85,a,.0,.023,.041),(.879,a,.0,.022,.031),
                   (.908,a,.0,.024,.03)],self.skin,k+1,8)
        self.ribbon([(a,.025,.860,.014),(a-.013*side,.044,.832,.013),
                     (a-.017*side,.042,.804,.010)],self.skin*.94,k+1,6)
        for z in (.943,.962,.981):
            self.globe((a+side*.041*bulk,-.019,z),(.004,.005,.005),
                       coat*.63,k+1,5,4)
    def leg(self,side,k):
        x=side*.093
        if self.fit:
            profile=[(.065,.035,.038,.000),(.125,.033,.041,-.002),
                     (.179,.035,.041,-.004),(.205,.038,.044,-.007),
                     (.262,.046,.055,-.009),(.311,.055,.060,-.010),
                     (.344,.055,.061,-.009),(.391,.052,.054,-.007),
                     (.436,.046,.052,-.001),(.467,.048,.055,.002),
                     (.488,.051,.058,.007),(.506,.053,.059,.004),
                     (.535,.056,.061,.000)]
            self.loft([(z,x,d,w,r) for z,w,r,d in profile],self.skin*.86,
                      (k+1,k,.459,.543),10)
        else:
            # The pressed crease tapers below the knee. Preserve space
            # at the cuff for the shoe even in the lifted swing.
            def trouser_fold(q,a):
                z=q[...,2]
                crease=np.abs(np.sin(a))**8
                crease*=.0068
                wave=.0032*np.sin(4*a+z*15.9)
                waves=np.cos(z*136.+np.cos(a*2.)*1.6)*np.clip((.25-z)*10.,0.,1.)
                knee=np.cos(z*99.+np.sin(a)*2.1)*np.clip((.18-np.abs(z-.46))*8.,0.,1.)
                wr=waves*.005+knee*.0033+wave
                q[...,0]+=np.cos(a)*wr
                q[...,1]+=np.sin(a)*(wr+crease)
                return 1.+.053*np.cos(a*2)+.035*knee+.05*waves
            profile=[(.091,.058,.079),(.099,.06,.081),(.13,.058,.075),
                     (.149,.060,.082),(.178,.059,.081),(.205,.059,.082),
                     (.254,.058,.08),(.35,.064,.08),(.407,.063,.079),
                     (.446,.064,.08),(.462,.064,.079),(.478,.064,.08),
                     (.501,.066,.081),(.542,.067,.082),(.60,.071,.087),
                     (.666,.08,.092),(.728,.085,.101),(.798,.092,.111),
                     (.855,.092,.107),(.918,.094,.116)]
            self.loft([(z,x,.0,w,r) for z,w,r in profile],
                      self.coat*(.85 if self.id!=9 else .53),(k+1,k,.42,.57),12,trouser_fold)
        # Waist of the sole and rounded cap-toe. From the side the heel
        # stays on the road at contact and lifts around the ball of the foot.
        sole='201e21'
        shoe=['312524','302325','181d23','342a26','492f24'][self.id%5]
        shape=[(-.038,-.069),(.0,-.080),(.037,-.071),(.045,-.045),
               (.043,.02),(.051,.083),(.054,.135),(.047,.184),
               (.031,.202),(-.012,.209),(-.042,.194),(-.053,.161),
               (-.054,.1),(-.046,.054),(-.041,-.028)]
        P=np.array(shape)
        if self.fit:
            P[:,0]*=.88;P[:,1]*=.951
        z0=.012 if self.fit else .018
        levels=[(0.,.957),(z0*.71,1.0),(z0,1.)]
        def section(z,scale,off=0.,toe=None):
            u=P[:,0]*scale+x
            v=P[:,1]*scale+off
            z=np.full_like(u,z)
            if toe is not None:
                z*=1.-toe*np.clip((v-.002)*6.,0.,1.)
            return np.column_stack((u,v,z))
        self.add(np.vstack([section(a,b)for a,b in levels]),
                 rings_connect(len(P),len(levels)),sole,k+2)
        shoe_profile=[(z0,.958,0.,0.),(.036,.986,0.,.18),
                      (.066,.946,-.003,.34),(.086,.82,-.012,.45),
                      (.102,.587,-.023,.32),(.108,.29,-.014,.15)]
        self.add(np.vstack([section(*s) for s in shoe_profile]),
                 rings_connect(len(P),len(shoe_profile)),shoe,k+2)
        if not self.fit:
            self.globe((x,.083,.071),(.047,.03,.006),color(shoe)*.71,k+2,8,4)
    def dress(self):
        # Pleats are skinned to each leg according to their side. Front
        # folds follow the leading knee while the rear stays over the trailing calf.
        hem=[.384,.435,.324,.431,.392,.358][self.id%6]
        base=[(hem,.249,.147),(hem+.009,.249,.147),(hem+.036,.243,.145),
              (.502,.236,.141),(.572,.224,.138),(.642,.213,.133),
              (.704,.204,.137),(.782,.192,.132),(.844,.177,.113),
              (.887,.156,.100),(.913,.140,.091)]
        if self.id%3==1:base=[(z,w-.023*(z<.55),d) for z,w,d in base]
        def folds(p,a):
            z=p[:,:,2]
            l=np.clip((.867-z)/.48,0,1)
            q=np.cos(a*11+.53*np.cos(a*3)+self.id*.64+.66*(1.-l))
            fade=1.-(1.-l)**2
            u=.014*q*fade+.0035*np.cos(a*7.+z*3.)
            p[:,:,0]+=np.cos(a)*u
            p[:,:,1]+=np.sin(a)*u
            p[:,:,2]+=.0075*np.cos(a*3+.72*self.id)*l+.002*q
            return .95+.09*q*fade
        def joints(v):
            x,y,z=v.T
            w=np.clip((z-.536)/.323,0.,1.)
            w=w*w*(3.-2.*w)
            j=np.clip((.570-z)/.151,0.,1.)
            j=j*j*(3.-2.*j)
            r=np.clip(.50+x/.37,0.,1.)
            return [(PELVIS,w),(R_THIGH,(1.-w)*r*(1-j)),
                    (L_THIGH,(1.-w)*(1.-r)*(1.-j)),
                    (R_SHIN,(1.-w)*r*j),(L_SHIN,(1.-w)*(1.-r)*j)]
        start=self.idx
        self.loft([(z,0.,0.,w,d) for z,w,d in base],self.skirt,PELVIS,32,folds)
        self.hanger=slice(start,self.idx)
        self.width=np.array([row[1] for row in base])[:,None]
    def pose(self,r,t):
        j=r.joints(t)
        v=self.binding@j.reshape(-1,3)
        if self.hanger is None:return v
        # A skirt is one continuous garment over two independent knees.
        # At each height, follow the two leg axes where they intersect
        # the horizontal plane. Expand the cloth along the stride, allowing
        # the hem to move freely. The waist remains under the fitted coat.
        R=j[PELVIS,:3]
        offset=j[PELVIS,3]
        rest=self.xyz[self.hanger].reshape(-1,32,3)
        u=rest[:,:,0]
        depth=rest[:,:,1]
        z=rest[:,:,2]
        def centers(k,side):
            def point(p):
                return ((p-offset)@R.T)/(r.scale*r.scale)
            ankle=point(j[k+1,3]+j[k+1,0]*side*.093+j[k+1,2]*HEEL)
            knee=point(j[k+1,3]+j[k+1,0]*side*.093+j[k+1,2]*KNEE)
            low=np.clip((knee[2]-z)/max(.14,knee[2]-ankle[2]),0.,1.)
            high=np.clip((z-knee[2])/max(.14,HIP-knee[2]),0.,1.)
            x=knee[0]+low*(ankle[0]-knee[0])+high*(.093*side-knee[0])
            y=knee[1]+low*(ankle[1]-knee[1])-high*knee[1]
            return x,y
        xl,yl=centers(L_THIGH,-1.)
        xr,yr=centers(R_THIGH,1.)
        dx=.5*(xr-xl)
        dy=.5*(yr-yl)
        m=np.clip((.865-z)/.139,0.,1.)
        alpha=m*m*(3.-2.*m)
        drape=np.clip((.669-z)/.30,0.,1.)
        drape=drape*drape*(3.-2.*drape)
        den=dx*dx+.098**2
        a=u*(1.+.61*(np.sqrt(den)/.135-.99))
        b=depth*np.sqrt(1.+(dy/.115)**2*.60)+a*(dx*dy/den)
        ax=blend(u,a+.5*(xl+xr),alpha)
        ay=blend(depth,b+.5*(yl+yr),alpha)
        az=z+drape*(.01*np.sin(r.phase(t)*math.pi+u*5.)+.015*np.abs(dy))
        cloth=np.stack([ax,ay,az],-1).reshape(-1,3)
        v[self.hanger]=cloth@R+offset
        return v
    def handbag(self,side):
        k=BAG
        x=shoulder(side,self.fit)[0]+side*.021
        size=.95+.14*math.cos(1.5*self.id)
        shade=['513632','352c31','90594b','4b3536','263145'][self.id%5]
        if self.id==2:
            # A slim navy portfolio with a contrast edge.
            self.loft([(z,x+.019*side,0.,w,d)for z,w,d in
                       [(.612,.021,.131),(.619,.029,.139),(.812,.026,.133),
                        (.821,.021,.125)]],shade,k,12,soft=.29)
            self.loft([(.63,x+.021*side,0.,.031,.137),
                       (.637,x+.021*side,0.,.031,.137)],'8a7467',k,12,soft=.29)
            return
        for off in (.011,-.011):
            self.ribbon([(x+off,.105,.688,.006),(x+off,.084,.766,.006),
                         (x+off,.052,.806,.008),(x+off,.017,.818,.009),
                         (x+off,-.033,.814,.009),(x+off,-.080,.772,.007),
                         (x+off,-.107,.680,.007)],shade,k)
        self.loft([(z,x+.028*side,0.,a*size,b*size)for z,a,b in
                   [(.482,.042,.137),(.496,.054,.147),(.616,.046,.139),
                    (.65,.042,.132),(.679,.037,.124),(.691,.026,.107)]],
                  shade,k,12,soft=.52)
        self.globe((x+.020*side,-.127,.645),(.017,.004,.011),'af7d49',k,6,4)
        for dy in (-.10,.10):
            self.globe((x+side*.040,dy,.679),(.008,.012,.012),'c49e56',k,6,4)

@lru_cache(maxsize=1)
def actors():
    people=[Route(k) for k in range(len(_GUESTS))]
    wardrobes=[Tailor(g) for g in people]
    offsets=np.cumsum([0]+[len(w.xyz) for w in wardrobes])
    tris=np.concatenate([w.faces+n for w,n in zip(wardrobes,offsets)]).astype('i4')
    colors=np.concatenate([w.rgb for w in wardrobes]).astype('f4')
    return people,wardrobes,tris,colors

def geometry(t):
    """Return XYZ vertices (m), outward triangles and linear RGB per face.

    Face and vertex order are constant. Faces and colors are shared by
    successive calls, so callers should regard those two arrays as read-only.
    """
    people,wardrobes,tri,colors=actors()
    vertices=np.concatenate([w.pose(g,t) for g,w in zip(people,wardrobes)])
    return vertices,tri,colors
