"""Street scale detail in front of the tower. Plan grid in metres."""
import numpy as np
from heart.boulevard.geometry import (
    xyz, norm, WALL, ROAD, MARK, MARBLE, UNIT, GLOW, GLASS, STEEL, CAR,
    GLAZING, COPPER, STONE, WHITE, WARM, GOLD)
from heart.boulevard.dressing import ground, strip, rim, cap, roll
from heart.boulevard.lakefront import circle, frustum, ring

TAU=np.pi*2
ORBIT, POOL, CANOPY, METAL, LANTERN, CORNICE, PATIO = range(23,30)
INK=(.064,.047,.063)
HONEY=(1.84,.991,.218)
PINK=(2.11,.026,.242)
IRIS=(.27,.15,2.41)
TILE=(.876,.614,.353)


def wing(c,detail,mansard,box):
    # The western return is absent from the point set in this quadrant.
    # Reflect the opposing wing through the centre of the X. Leave the
    # stem of the surveyed southern projection and the correct pool radius.
    north=np.array([6109.,-3559.])
    for xy,w,d,h in [([6129.1,-3579.1],21.38,41.8,23.38),(north,22.6,21.74,26.74)]:
        q=box(np.array(xy),w,d,np.pi*.25)
        g=-85.
        detail(c,182912,q,g,g,h)
        D=np.r_[0.,np.cumsum(np.linalg.norm(q-roll(q),axis=-1))]
        a,b=xyz(q,g),xyz(q,h)
        u0=np.c_[D[:-1],D[:-1]*0]
        u1=np.c_[D[1:],D[1:]*0]
        dv=np.array([0.,h-g])
        c.add(np.stack([a,roll(a),roll(b),b],1),WALL,TILE,
              np.stack([u0,u1,u1+dv,u0+dv],1),(1,h-g,182912,0))
        cap(c,q,h)
    for side in (-1.,1.):
        mansard(c,[6128.7,-3607.+28.6*side],44.2,20.48,-np.pi*.25*side,23.51,5.96)


def canopy(c):
    # Glass and steel terrace visible from above the western lanes.
    p0=5963.7
    for y,L in [(-3658.5,20.84),(-3636.7,18.2),(-3567.,14.3)]:
        p=np.c_[np.linspace(p0,p0+10.8,8),np.zeros(8)+y-L/2.]
        bottom=xyz(p,-77.54+np.arange(8)*.263)
        top=bottom+[0.,L,0.]
        for k in range(7):
            tint=(.393,.31,.448) if y< -3600 else (1.,.077,.038)
            c.add([bottom[k],bottom[k+1],top[k+1],top[k]],CANOPY,tint)
        for t in np.linspace(0.,1.,9):
            s=bottom+[0.,t*L,0.]
            c.path(s,.105,STEEL,(.52,.55,.64),4)
            c.path(s-.13*UNIT,.064,GLOW,(2.11,1.47,.92),4)
            c.pipes(s[0]-6.63*UNIT,s[0],.13,MARBLE,TILE,6)
            c.point(s[0]-.21*UNIT,WARM,1.23,.58)
            c.point(s[2]-1.71*UNIT,(1.,.282,.074),1.13,.62)
        c.pipes(bottom[0],top[0],.156,GLOW,PINK,6)
        c.pipes(bottom[0]-.36*UNIT,top[0]-.36*UNIT,.248,MARBLE,TILE,4)
        c.pipes(bottom[0]-3.73*UNIT,top[0]-3.73*UNIT,.197,GLOW,HONEY,4)
    # Lit brass returns and vertical balusters wrapping the entrance.
    for y in (-3675.,-3650.,-3587.,-3559.):
        p=np.array([5964.1,y,-82.93])
        c.pipes(p,p+4.23*UNIT,.223,MARBLE,TILE,7)
        c.pipes(p+4.27*UNIT,p+4.68*UNIT,.21,GLOW,HONEY,8,top=.43)
        c.point(p+4.42*UNIT,(1.,.421,.126),1.87,.81)


def curb(c,p,z0,z1,col,kind=CORNICE):
    c.add(np.stack([xyz(p,z0),xyz(roll(p),z0),xyz(roll(p),z1),xyz(p,z1)],1),kind,col)


def paving(c,rng):
    # Outer ring for passenger drop-off. Warm grazing lights illuminate
    # the jambs, arch, studs and corners of the central island.
    m=np.array([6057.4,-3704.1])
    ang=np.linspace(0.,TAU,121)[:-1]
    def ellipse(w,h):
        return m+np.c_[w*np.cos(ang),h*np.sin(ang)]
    def skirt(w,h,z,width,dz,kind,color):
        a=ellipse(w,h); b=ellipse(w+width,h+width)
        frustum(c,a,b,z,z+dz,kind,color)
    # Lane surface follows the ground under the arch. The open street
    # remains visible through the gap under the carved soffit.
    z=-83.49
    island=ellipse(19.7,24.32)
    curb(c,island,z-1.13,z+.57,TILE)
    c.add(np.stack([xyz(island,z+.58),xyz(roll(island),z+.58),
                    xyz(np.tile(m,(len(ang),1)),z+.58)],1),PATIO,(.31,.168,.074))
    for radius in [0.,.42,1.03]:
        skirt(19.+radius,23.78+radius,z+.605,.21,0.,CORNICE,TILE)
    skirt(19.9,24.5,z+.13,11.5,.04,STONE,(.226,.211,.22))
    skirt(29.26,33.86,z+.22,.14,.0,CORNICE,(.61,.54,.49))
    # The west road mouth and practical lane reflectors.
    for dd in [-1.,1.]:
        x=np.linspace(5962.,6028.,28)
        p=np.c_[x,-3701.8+dd*(8.76+.0017*(x-5988.)**2)]
        q=xyz(p,ground(p)+.34)
        c.path(q,.12,CORNICE,TILE,4)
        c.path(q-UNIT*.12,.108,CORNICE,TILE,4)
        c.point(q[::5]+UNIT*.05,WARM,.24,.5)
    lamps=ellipse(17.39,22.41)[::4]
    c.pipes(xyz(lamps,z+.55),xyz(lamps,z+1.40),.107,STEEL,INK,6)
    c.pipes(xyz(lamps,z+1.35),xyz(lamps,z+1.67),.129,GLOW,HONEY,7)
    c.point(xyz(lamps,z+1.57),WARM,.626,.68)
    for sign in (-1.,1.):
        for dx in (-1.,1.):
            pts=np.c_[np.full(6,6057.4+dx*8.84),-3704.1+sign*np.linspace(5.69,14.46,6)]
            c.point(xyz(pts,z+.84),GOLD,1.43,.68)
            c.pipes(xyz(pts,z+19.3),xyz(pts,z+24.66),.165,CORNICE,(1.17,.716,.186),5)
        for k in (-1.,1.):
            p=np.array([6057.4+k*8.38,-3704.1+sign*14.72])
            c.point(xyz(p,-62.47),GOLD,1.87,.76)
            c.pipes(xyz(p,z+20.5),xyz(p,z+24.52),.569,CORNICE,TILE,6,top=.447)
    for width,height,dz in [(16.99,31.61,20.47),(17.91,31.98,23.84),(16.98,31.0,27.92)]:
        x,y=m
        q=m+np.c_[[-.5,.5,.5,-.5],[-.5,-.5,.5,.5]]*[width,height]
        rim(c,q,z+dz,.145,(2.64,.812,.147),close=True)
    # A queue waiting under the covered drive.
    for j in range(14):
        t=(j+.17)*TAU/14.
        if 2.49<t<3.89:continue
        radius=rng.uniform(26.,28.6)
        xy=m+[radius*np.cos(t),(radius+3.12)*np.sin(t)]
        if xy[1]<-3737:continue
        Z=max(z+.23,float(ground(xy[None])[0])+.16)
        saloon(c,rng,xy,Z,t+np.pi*.5)
    for j in range(6):
        xy=np.array([5973.+j*8.62,-3696.56-.46*rng.random()])
        saloon(c,rng,xy,float(ground(xy[None])[0])+.27,0.)


def saloon(c,rng,p,z,a):
    w=rng.uniform(1.72,1.92)
    high=rng.random()<.56
    h=1.7 if high else 1.47
    color=[(.052,.058,.074),(.78,.78,.72),(.16,.18,.21),(.37,.39,.44)][rng.integers(4)]
    t=np.array([np.cos(a),np.sin(a)])
    n=np.array([-t[1],t[0]])
    def body(length,r,offset):
        return p+np.outer([-.5,.5,.5,-.5],t)*length+np.outer([-.5,-.5,.5,.5],n)*r+offset*t
    P=body(4.62,w,.0)
    Q=body(4.53,w,.0)
    R=body(3.14 if high else 2.73,w*.93,-.351)
    S=body(2.58 if high else 1.84,w*.84,-.40)
    frustum(c,P,Q,z+.12,z+.84,CAR,color)
    frustum(c,Q,R,z+.84,z+.96,CAR,color)
    frustum(c,R,S,z+.96,z+h,GLAZING,(.04,.044,.061))
    c.add(xyz(S,z+h),CAR,color)
    for k in (-1.,1.):
        m=P[0 if k<0 else 1]+.26*n
        pair=xyz(np.stack([m,m+n*(w-.52)]),z+.71)
        col=WHITE if k>0 else (1.,.014,.005)
        c.point(pair,col,.73,.47)
        c.pipes(pair-.21*xyz(n,0.),pair+.21*xyz(n,0.),.086,GLOW,col,4)


def entrance(c,rng):
    # Market roofline, deep projecting arcade in front of the junction
    # and light on the west wall leading down to the lake.
    for y0,y1,x,h in [(-3388.,-3424.,5977.,11.2),(-3431.,-3460.,5988.,10.9),
                      (-3487.,-3510.,5966.,10.1),(-3513.,-3524.,5974.,9.5)]:
        a=np.array([x,y0])
        b=np.array([x,y1])
        pts=np.linspace(a,b,round((y0-y1)/2.41)+1)
        z=-84.+h
        c.block([x+8.47,(y0+y1)*.5,-84.],(17.,y0-y1),h,GLASS,(.034,.036,.11))
        for dz,col in [(0.,IRIS),(-.68,PINK),(-.98,IRIS),(-5.88,PINK)]:
            rim(c,pts+[-.46,0.],z+dz,.222 if dz==0 else .163,col)
        c.pipes(xyz(pts,-84.),xyz(pts,z-.42),.183,CORNICE,TILE,6)
        c.point(xyz(pts+[-.56,0.],z-1.02),PINK,1.66,.64)
        c.point(xyz(pts+[-.56,0.],z-3.46),IRIS,1.21,.74)
        c.point(xyz(pts+[-.56,0.],z-6.49),WHITE,1.51,.71)
    for y in (-3465.2,-3383.5,-3338.):
        # The cross street is wide enough for both banks of traffic. The
        # white bars are kept off the median and the curved gutter.
        for side in (-1.,1.):
            q=np.c_[5939.+side*np.linspace(5.41,23.,10),np.full(10,y)]
            z=ground(q)
            c.block(xyz(q,z+.34),(.921,4.07),.055,MARK,(.55,.56,.55))
    for x in (5911.,5966.):
        for y in (-3384.,-3334.,-3719.):
            z=float(ground(np.array([[x,y]]))[0])
            left=1. if x<5939. else -1.
            p=np.array([x,y,z+.36])
            q=p+UNIT*7.6
            c.pipes(p,q,.142,STEEL,INK,7)
            c.pipes(q,q+[left*19.,0.,0.],.113,STEEL,INK,6,top=.062)
            heads=q+[0,0,-1.11]+np.outer([5.3,11.,17.],np.array([left,0.,0.]))
            c.block(heads,(.433,.31),1.11,STEEL,INK)
            c.point(heads+[0.,-.21,.33],(.013,1.43,.619),2.44,.48)


def crowd(c,rng):
    # Small silhouette clusters remain on the two sidewalks. At this focal
    # length heads are a fraction of a pixel. Different groups leave gaps.
    for x0 in (5903.5,5964.3):
        q=[]
        for y0 in np.arange(-3725.,-3350.,4.83):
            if abs(y0+3718.)<14. or abs(y0+3361.)<26.:continue
            for _ in range(rng.integers(0,8)):
                q.append([x0+.007*(y0+3600.)+rng.uniform(-1.51,1.46),y0+rng.uniform(-2.,2.)])
        q=np.array(q)
        z=ground(q)+.24
        h=rng.uniform(1.49,1.9,len(q))
        keep=(z>-85.5)&(z< -78.)
        h=h[keep];q=q[keep];z=z[keep]
        t=rng.uniform(.049,.61,len(q))[:,None]
        t=t*np.array([.78,.56,.466])+rng.uniform(.001,.198,(len(t),3))
        c.pipes(xyz(q,z),xyz(q,z+.46*h),.142,STEEL,INK,4,top=.16)
        c.pipes(xyz(q,z+.42*h),xyz(q,z+.855*h),.189,STONE,t,5,top=.226)
        c.pipes(xyz(q,z+.83*h),xyz(q,z+1.00*h),.116,COPPER,(.31,.207,.18),6,top=.131)


def populate(c,detail,mansard,box):
    rng=np.random.default_rng(75971)
    wing(c,detail,mansard,box)
    canopy(c)
    paving(c,rng)
    entrance(c,rng)
    crowd(c,rng)
    junction(c,rng)


def crossing(c,p,z):
    """Trace the glass rails on the four existing pedestrian decks."""
    lo=p.min(0)
    hi=p.max(0)
    if lo[0]>6010 or hi[0]<5830 or hi[1]<-3420 or lo[1]>-3270:return
    rim(c,p,z+.17,.148,(2.41,.92,.305),close=True)
    rim(c,p,z+1.52,.118,(.594,.914,1.247),close=True)
    strip(c,p,z+.24,z+1.45,GLASS,(.127,.27,.321),close=True)
    q=roll(p)
    length=np.linalg.norm(q-p,axis=1)
    stems=np.vstack([np.linspace(u,v,max(1,int(r/1.91)),endpoint=False) for u,v,r in zip(p,q,length)])
    c.pipes(xyz(stems,z+.19),xyz(stems,z+1.51),.062,STEEL,TILE,4)
    c.point(xyz(stems[::2],z+.31),WHITE,1.43,.73)


def junction(c,rng):
    """East and west approach queues at the lights on Flamingo."""
    for side in [-1.,1.]:
        k=0 if side==1. else 1
        for lane in range(5):
            y=-3359.2-side*(3.34+3.67*lane)
            x=5938.-side*rng.uniform(30.5,34.2)
            for _ in range(rng.integers(5,17)):
                if x>6074 or x<5819:break
                a=np.array([x,y-.008*(x-5938.)+rng.normal(0.,.12)])
                g=float(ground(a[None])[0])
                saloon(c,rng,a,g+.21,k*np.pi-.008)
                pair=xyz(np.array([a+[side*2.55,-.67],a+[side*2.55,.67]]),g+1.02)
                c.point(pair,(1.,.89,.63),2.84,.76)
                c.point(pair-[4.96*side,0.,0.],(1.,.03,.009),2.36,.53)
                x-=side*rng.uniform(5.73,9.18)
        for n in range(5):
            x=np.arange(5710.,5911.,8.86) if side>0 else np.arange(5969.,6105.,8.86)
            y=-3359.2-side*(1.51+n*3.67)
            a=np.c_[x,y-(x-5938.)*.008]
            z=ground(a)+.131
            c.block(xyz(a,z),(3.31,.153),.057,MARK,(.86,.79,.59),-.008)
        p=np.c_[np.arange(5724.,6083.,27.),np.full(14,-3359.2-20.12*side)]
        p=p[np.abs(p[:,0]-5938.)>30.]
        p[:,1]-=.008*(p[:,0]-5938.)
        z=ground(p)
        top=xyz(p,z+11.9)
        arm=top+[.06,side*3.2,.67]
        c.pipes(xyz(p,z),top,.122,STEEL,TILE,6,top=.074)
        c.pipes(top,arm,.079,STEEL,TILE,5)
        c.block(arm,(.37,.93),.17,GLOW,(3.,2.46,1.57))
        c.point(arm-.14*UNIT,WHITE,4.91,.81)
    # Three public fountains and one smaller oval at the west driveway.
    for x,y,w,d in [(5827.,-3201.,5.67,9.35),(5865.,-3201.,10.,10.15),
                    (5887.,-3201.,10.,10.15),(5904.,-3201.,10.17,10.15),
                    (5903.,-3327.,3.56,3.48)]:
        center=np.array([x,y])
        z=float(ground(center[None])[0])+.34
        p=circle(center,1.,36)-center
        q=center+p*[w,d]
        c.add(np.stack([xyz(q,z),xyz(roll(q),z),xyz(p*0.+center,z)],1),GLOW,(.015,.33,.583))
        rim(c,q,z+.15,.231,(1.62,.911,.314),close=True)
        jets=xyz(center+.62*(q[::2]-center),z+.12)
        c.pipes(jets,jets+1.21*UNIT,.264,GLOW,(.894,1.57,2.31),4,top=.117)
        c.point(jets+.72*UNIT,(.722,.859,1.),1.43,.72)
    # Edge lights at the end of the plaza, following the return to the deck.
    for a,b in [((5806.,-3337.),(5857.,-3337.)),((5871.,-3337.),(5902.,-3337.)),
                ((5914.,-3316.),(5914.,-3220.)),((5914.,-3220.),(5832.,-3220.)),
                ((5906.,-3178.),(5848.,-3178.)),((5821.,-3233.),(5833.,-3278.))]:
        p=np.linspace(a,b,int(np.linalg.norm(np.subtract(b,a))/3.4)+1)
        g=ground(p)
        c.pipes(xyz(p,g),xyz(p,g+2.25),.112,STEEL,INK,4)
        c.point(xyz(p,g+2.31),WARM,3.11,.82)
