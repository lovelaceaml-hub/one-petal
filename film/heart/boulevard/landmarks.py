"""Street architecture in the same map as the city and the lake.

Only the shape and light of the landmarks are present. The balloon has no
script, branding or advertising face. Lengths on this street are in metres.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from heart.boulevard.geometry import (xyz, xmul, norm, UNIT, STEEL,
    ENAMEL, GLOW, STONE, COPPER, MARBLE, GLASS, DECO, CROWN, WARM, GOLD, WHITE)
from heart.boulevard.dressing import strip, rim, ground, cap

BALLOON = np.array([5972.2,-3729.])
SLATE=(.185,.238,.352)
BRONZE=(.71,.455,.228)
HONEY=(2.40,1.32,.32)
RUBY=(1.54,.014,.031)
CREAM=(1.14,.906,.722)
NIGHT=(.028,.046,.112)
TAU=2*np.pi

def radial(a):
    return np.stack([np.cos(a),np.sin(a)],-1)

def cylinder(c,centre,a,b,r,s,k,col,n=48):
    c.pipes([*centre,a],[*centre,b],r,k,col,n,top=s)

def rings(c,centre,z,r,thickness,col,k=GLOW):
    a=np.linspace(0,TAU,97)
    c.path(xyz(centre+r*radial(a),z),thickness,k,col,6)

def balloon(c):
    # Set the neck, paired vertical ribbons, crown and scalloped pelmet
    # around a fluted envelope. The maximum outside diameter is 72 feet.
    centre=BALLOON
    z=float(ground(centre[None])[0])+.27
    w=72*.3048/2
    gores=16
    h=np.array([25.6,26.5,28.5,31.2,34.,37.,39.9,42.1,44.7,
                46.7,48.4,49.9,51.,51.8,52.3,52.6])
    r=np.array([2.62,2.77,3.80,5.88,8.19,9.86,10.63,10.94,10.71,
                10.03,9.02,7.58,6.,4.37,2.9,1.9])
    shape=PchipInterpolator(h,r*(w-.12)/r.max())
    def envelope(a,b,lift=0.):
        corrugation=.158*(.5+.5*np.cos(a*gores))
        radius=shape(b)-corrugation+lift
        return xyz(centre+radial(a)*np.asarray(radius)[...,None],z+b)
    angles=np.linspace(0,TAU,gores*12+1)
    for low,high,tone in [
        (25.6,28.23,(.012,.024,.23)),(28.23,29.16,(.98,.016,.016)),
        (29.16,35.,(.012,.041,.41)),(35.,49.65,(.009,.056,.67)),
        (49.65,51.54,(.66,.022,.031)),(51.54,52.6,(.014,.069,.41))]:
        s=np.linspace(low,high,2+int((high-low)/.53))
        for a,b in zip(s[:-1],s[1:]):
            p,q=envelope(angles,a),envelope(angles,b)
            u=angles*gores/TAU
            v=np.stack([p[:-1],p[1:],q[1:],q[:-1]],1)
            uv=np.stack([u[:-1],u[1:],u[1:],u[:-1]],1)
            c.add(v,ENAMEL,tone,np.stack([uv,np.zeros_like(uv)],-1))
    neck=np.linspace(25.6,52.60,56)
    for a in angles[:-1:12]:
        for offset,radius,tint in [
            (0.,.097,(.12,.62,3.4)),(.026,.049,(.039,.231,1.6)),
            (-.026,.049,(.039,.231,1.6)),(.196,.057,(.012,.14,1.52))]:
            c.path(envelope(a+offset,neck,.061),radius,GLOW,tint,5)
    for y,r,tint in [(25.68,.138,HONEY),(26.31,.12,HONEY),(28.23,.096,HONEY),
                     (29.16,.103,HONEY),(49.6,.10,HONEY),(50.06,.080,HONEY),
                     (51.59,.122,HONEY),(52.28,.16,HONEY)]:
        c.path(envelope(angles,y,.137),r,GLOW,tint,5)
    for i in range(gores):
        a=np.linspace(0.,1.,25)
        arc=(i+a)*TAU/gores
        chain=np.sin(a*np.pi)**.75
        for y,drop,size,tint in ((49.45,1.89,.13,HONEY),(49.04,1.89,.117,RUBY),
                                  (48.67,1.89,.091,HONEY),(38.26,2.83,.09,HONEY),
                                  (37.88,2.83,.065,HONEY),(37.49,2.83,.072,RUBY)):
            c.path(envelope(arc,y-drop*chain,.161),size,GLOW,tint,5)
        q=i*TAU/gores
        # Inlaid gilt drops and luminous folds below the swags.
        psi=np.linspace(0,TAU,29)
        for y,dy in [(38.2,1.15),(45.15,.94)]:
            v=envelope(q+.085*np.cos(psi),y+dy*np.sin(psi),.16)
            c.path(v,.093,GLOW,HONEY,5)
            c.pipes(envelope(q,y-.61,.182),envelope(q,y+.61,.182),.248,GLOW,RUBY,7,top=.094)
        for j in (-1.,1.):
            c.path(envelope(q+.18+.032*np.sin(np.pi*a)*j,35.3-6.*a,.13),.06,GLOW,HONEY,5)
        c.point(envelope(arc[::4],49.40-1.89*chain[::4],.265),WARM,.142,.35)
    # Painted scalloped crown, overhanging cap and small beacon.
    for low,high,r0,r1,tone,kind in [
        (52.53,53.,2.18,2.38,BRONZE,COPPER),(53.,53.25,2.44,2.44,HONEY,GLOW),
        (53.25,53.68,2.38,.83,RUBY,GLOW),(53.68,54.3,.68,.34,BRONZE,COPPER),
        (54.3,54.86,.34,.082,(2.72,1.65,.77),GLOW),
        (24.48,25.62,2.15,2.68,BRONZE,COPPER),(24.26,24.6,2.34,2.37,HONEY,GLOW),
        (22.15,24.38,1.81,2.1,NIGHT,GLASS),(21.38,22.36,2.1,2.27,RUBY,GLOW),
        (17.25,21.39,2.8,2.1,SLATE,STEEL),(16.8,17.31,2.97,2.97,HONEY,GLOW)]:
        cylinder(c,centre,z+low,z+high,r0,r1,kind,tone)
    # The cobalt uprights widen beneath the decorative crown, followed by
    # twin cords and a small tear-shaped pendant in each golden swag.
    for j in range(gores):
        knot=(j+.5)*TAU/gores
        b=np.linspace(46.47,42.36,13)
        c.path(envelope(knot,b,.18),.046,GLOW,(.75,.27,.044),4)
        psi=np.linspace(0.,TAU,23)
        o=knot+.057*np.sin(psi)*(.78+.26*np.cos(psi))
        c.path(envelope(o,41.28+1.13*np.cos(psi),.187),.078,GLOW,(1.72,.63,.119),5)
        c.point(envelope(knot,41.28,.212),WARM,.22,.53)
    a=angles[:-1:12]
    c.pipes(xyz(centre+radial(a)*3.07,z+17.1),
            xyz(centre+radial(a)*3.62,z+27.25),.082,GLOW,HONEY,5)
    for j,col in [(17.96,RUBY),(18.47,HONEY),(21.2,HONEY),(21.7,HONEY)]:
        rings(c,centre,z+j,3.17,.129,col)
    # A faceted flaring base of illuminated cobalt strips and bronze pilasters.
    for low,high,r0,r1,tint in [(-.8,2.3,4.26,4.26,BRONZE),(2.3,5.1,4.05,2.86,SLATE),
                                (5.1,14.6,2.86,2.86,NIGHT),(14.6,16.92,2.86,3.3,BRONZE)]:
        cylinder(c,centre,z+low,z+high,r0,r1,COPPER,tint,16)
    for j in (2.3,5.12,14.6,16.46):
        rings(c,centre,z+j,4.29 if j<4. else 3.18,.14,HONEY)
    p=centre+3.01*radial(a)
    c.pipes(xyz(p,z+2.95),xyz(p,z+16.43),.129,GLOW,(.026,.259,2.6),6)
    c.point(xyz(p,z+14.6),GOLD,.73,.89)

def triumph(c):
    """Open main arch, coffered soffit, projecting lintel and stone relief."""
    x,y=6057.4,-3704.1
    z=float(ground(np.array([[x,y]]))[0])
    cream=(1.34,1.14,.80)
    def block(dx,dy,h,w,b,r,t=cream,k=MARBLE):
        c.block([x+dx,y+dy,z+h],(w,b),r,k,t)
    for e in (-1.,1.):
        block(0,e*10.10,-.8,16.,9.75,14.2)
        block(0,e*10.10,.1,16.8,10.22,.8)
        block(0,e*10.10,12.65,16.94,10.48,.66)
        for k in (-1.,1.):
            block(k*8.26,e*10.1,1.01,.6,7.83,11.54,(.83,.66,.45))
            for j in (-1.,1.):
                block(k*8.66,e*10.1+j*3.56,.96,.45,.6,11.76)
            for j in range(6):
                block(k*8.89,e*10.1+1.47*np.sin(j*2.),2.45+1.33*j,.64,3.04+.7*np.sin(j),1.46)
    th=np.linspace(0.,np.pi,41)
    dy=5.22*np.cos(th)
    dh=13.+5.22*np.sin(th)
    def span(a,b):
        c.add(np.stack([a[:-1],a[1:],b[1:],b[:-1]],1),MARBLE,cream)
    arch=[]
    for e in (-1.,1.):
        pts=np.c_[x+np.full_like(th,e*8),y+dy,z+dh]
        span(pts,np.c_[pts[:,:2],np.full_like(dh,z+19.)])
        arch.append(pts)
        for r,col,kind,thickness in [(5.28,HONEY,GLOW,.072),(5.81,CREAM,MARBLE,.31)]:
            c.path(np.c_[pts[:,0]+e*.17,y+r*np.cos(th),z+13.+r*np.sin(th)],thickness,kind,col,7)
        block(0,e*10.1,13.30,16.,9.75,5.7)
    span(*arch)
    for h,w,b,r,t,k in [
            (19.,16.,29.94,1.18,cream,MARBLE),(20.18,16.68,30.7,.7,cream,MARBLE),
            (20.88,16.,30.,2.65,(.91,.68,.48),MARBLE),(23.53,17.32,31.12,.46,cream,MARBLE),
            (24.,17.34,31.19,.13,HONEY,GLOW),(24.13,16.46,30.58,3.58,cream,MARBLE),
            (27.71,17.,31.,.51,cream,MARBLE)]:
        block(0,0,h,w,b,r,t,k)
    for e in (-1,1):
        for j in np.arange(-14.,15.,1.95):
            block(e*8.43,j,24.26,.43,1.37,2.99,(.64,.55,.45))
            block(e*8.49,j,21.13,.36,.91,2.23)
        c.point([x-8.,y+e*10.,z+2.36],WARM,3.,1.08)

def wheel(c):
    # The wheel stands above the east side of the valley. Small glazed pods
    # and crossed cables give its rim a readable thickness on the skyline.
    x,y=6372.,-3032.
    z=float(ground(np.array([[x,y]]))[0])
    ctr=np.array([x,y,z+88.39])
    spoke=np.array([.126,.992,0.])
    axle=np.array([.992,-.126,0.])
    def hoop(a,r=79.25,dx=0.):
        return ctr+xmul(r*np.cos(a),spoke)+xmul(r*np.sin(a),UNIT)+dx*axle
    arcs=np.linspace(0.,TAU,28*9+1)
    c.path(hoop(arcs),1.22,STEEL,(.89,.94,.92),6)
    for d in (-1.,1.):
        c.path(hoop(arcs,79.25,1.19*d),.57,GLOW,(.28,.39,2.57),6)
        for e in (-1.,1.):
            base=ctr+axle*d*26.+spoke*e*18.-UNIT*89.
            c.pipes(base,ctr+axle*7.5*d,2.64,MARBLE,CREAM,9,top=1.54)
        c.pipes(hoop(arcs[:-1:3]),np.broadcast_to(ctr+axle*6.5*d,(84,3)),.135,STEEL,WHITE,4)
    c.pipes(ctr-axle*9.,ctr+axle*9.,4.,MARBLE,CREAM,16)
    pods=hoop(arcs[:-1:9],82.)
    c.pipes(pods-axle*2.1,pods+axle*2.1,2.68,GLASS,(.07,.14,.37),12)
    for d in (-1.,1.):
        p=pods+axle*2.22*d
        c.pipes(p,p+axle*.34*d,2.69,GLOW,(.27,.71,2.05),12)
        c.pipes(p,p+axle*.40*d,2.11,GLASS,NIGHT,12)
    c.point(pods-axle*2.2,(.29,.39,1.),2.56,1.8)

def plaza(c):
    balloon(c)
    triumph(c)
    wheel(c)
    fronts(c)

def fronts(c):
    # The glazed pedestrian frontage is set behind the line of palms.
    # It curves in and out with the plaza and has projecting radial ribs.
    for x,y,length,h,bend in [
        (5989.,-3965.,40.,26.,17.),(5987.,-3926.,30.,24.,18.),
        (5985.,-3882.,54.,23.9,20.),(5986.,-3831.,44.,25.4,19.4),
        (5988.,-3780.,43.,29.9,15.8)]:
        entrance=length==54.
        th=np.linspace(-np.pi/2.,np.pi/2.,57)
        near=np.array([x,y])+np.c_[-np.cos(th)*bend,np.sin(th)*length*.5]
        z=float(ground(np.array([[x-bend,y]]))[0])+.26
        outward=norm(near-[x,y])
        strip(c,near,z-1.,z+h,STEEL,SLATE)
        strip(c,near+.18*outward,z+.3,z+7.9,DECO,BRONZE)
        strip(c,near+.185*outward,z+10.35,z+h-.37,DECO,NIGHT)
        for ht,r,skin,color in [
            (7.67,.31,MARBLE,CREAM),(8.17,.15,GLOW,(.96,.044,.17)),
            (8.55,.23,STEEL,SLATE),(10.17,.1,GLOW,(.40,.092,1.57)),
            (10.52,.16,MARBLE,CREAM),(h-.59,.19,STEEL,SLATE),
            (h-.23,.12,GLOW,(.16,.41,1.05)),(h,.24,MARBLE,CREAM)]:
            rim(c,near+.32*outward,z+ht,r,color,kind=skin)
        seams=near+.38*outward
        c.pipes(xyz(seams,z+10.25),xyz(seams,z+h-.33),.119,STEEL,(.53,.44,.45),5)
        posts=seams[::4]
        c.pipes(xyz(posts,z),xyz(posts,z+8.),.313,MARBLE,CREAM,7)
        c.point(xyz(posts,z+7.51),WARM,.91,.6)
        if entrance:
            # Glass fins and a scalloped fan over the recessed entrance.
            rise=6.1+1.56*np.cos(2*th)
            p=xyz(near+outward*.62,z+10.8)
            q=xyz(near+outward*3.7,z+h-2.+rise)
            c.add(np.stack([p[:-1],q[:-1],q[1:],p[1:]],1),GLASS,(.036,.014,.068))
            c.path(q,.182,GLOW,(.56,.04,1.33),5)
            c.pipes(p,q,.194,STEEL,SLATE,6)
            c.pipes(p+xyz(.161*outward,0.),q+xyz(.161*outward,0.),.137,GLOW,
                    (.083,.084,.246)+np.c_[1.31*np.cos(2*th)**2,.02+0*th,1.32*np.sin(2*th)**2],6)
            c.point(q[::3],(.56,.14,.77),1.32,.68)
        else:
            for ht in np.arange(12.,h-1.,3.84):
                rim(c,near+outward*.61,z+ht,.10,(.54,.55,.64),kind=STEEL)
                rim(c,near+outward*.69,z+ht+.25,.054,(.24,.26,.81))
                c.point(xyz(seams[::2],z+ht-.29),WHITE,.184,.46)
        cap(c,near,z+h)
        # White railing around the upper terrace with a patterned glass edge.
        strip(c,near,z+h+.05,z+h+1.08,GLASS,(.18,.36,.52))
        rim(c,near,z+h+1.16,.093,CREAM,kind=MARBLE)
        c.pipes(xyz(near[::3],z+h),xyz(near[::3],z+h+1.18),.064,STEEL,CREAM,5)
        c.point(xyz(near[::5],z+h+.23),WARM,.33,.56)
        for j in range(3):
            xy=near[17+10*j]-outward[17+10*j]*5.
            pergola(c,xy,z+h,1.84 if entrance else 2.37)
    balconies(c)
    mansard(c)
    terrace(c)

def pergola(c,xy,z,r):
    # Flat, scalloped parasol above low outdoor seating.
    cylinder(c,xy,z,z+2.38,.063,.052,STEEL,BRONZE,6)
    cylinder(c,xy,z+2.21,z+2.82,r,.064,MARBLE,(1.23,1.039,.867),9)
    cylinder(c,xy,z+2.12,z+2.21,r,r,MARBLE,CREAM,9)
    cylinder(c,xy,z+.035,z+.71,.69,.714,COPPER,BRONZE,9)
    c.point([*xy,z+1.63],WARM,.38,.81)
    a=np.arange(4)*TAU/4
    c.block(xyz(xy+1.12*radial(a),z+.11),(.62,.46),.41,MARBLE,CREAM,a)

def balconies(c):
    # Slender horizontal slabs in front of receding sea-green glass.
    for x,y0,y1,h,depth in [
        (5899.,-3950.,-3916.,27.88,14.),(5899.1,-3916.,-3841.,24.42,15.6),
        (5893.,-3832.,-3810.,15.26,14.)]:
        z=float(ground(np.array([[x,y0]]))[0])
        p=np.array([[x-depth,y0],[x-2.96,y0],[x,y0+3.24],[x,y1-3.24],
                    [x-2.96,y1],[x-depth,y1]])
        strip(c,p,z-.78,z+h,DECO,SLATE)
        cap(c,p,z+h)
        inset=np.array([[-.2,-.63],[.21,-.63],[.68,-.26],[.68,.26],[.21,.63],[-.2,.63]])
        for j,y in enumerate(np.linspace(z+4.,z+h,int((h-4.)/3.71)+1)):
            strip(c,p+inset,y-.27,y+.18,STEEL,(.47,.48,.42))
            rim(c,p+1.08*inset,y+.18,.08,(.198,.61,.65) if j%3 else (.61,.48,.29))
            strip(c,p+inset,y+.2,y+1.16,GLASS,(.041,.135,.196))
            rim(c,p+inset,y+1.18,.071,(.71,.62,.54),kind=STEEL)
            pts=[]
            for a,b in zip(p+inset,np.roll(p+inset,-1,axis=0)):
                pts.extend(np.linspace(a,b,1+int(np.linalg.norm(a-b)/2.),endpoint=False))
            v=np.asarray(pts)
            c.pipes(xyz(v,y-.21),xyz(v,y+1.23),.074,STEEL,(.67,.57,.42),4)
            c.point(xyz(v[::3],y-.39),WHITE,.14,.51)
    # The survey includes a thin blank service block between the lake
    # approach and the western corner. Give it receding glass and louvers.
    for x,y,w,d,h in [(5863.,-3798.,12.4,12.8,67.5),(5878.,-3798.,20.68,8.,51.63)]:
        z=float(ground(np.array([[x,y]]))[0])
        xy=np.array([x,y])
        q=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*.5*[w,d]
        p=q+xy
        strip(c,p,z+22.,z+h,DECO,NIGHT,close=True)
        for j,v in enumerate(np.linspace(22.,h,2+int((h-22.)/2.4))):
            rim(c,xy+q*1.04,z+v,.156,(.50,.54,.62),kind=STEEL,close=True)
            rim(c,xy+q*1.07,z+v-.24,.063,(.078,.167,.196) if j%6 else (.088,.43,.62),close=True)
        c.pipes(xyz(xy+q*1.06,z+19.),xyz(xy+q*1.06,z+h),.094,GLOW,(.16,.31,.47),5)
        cap(c,p,z+h)
    # Four lit bands on the exposed corner of the western glass tower.
    for y in (-3886.,-3843.):
        x=5864.6
        z=float(ground(np.array([[x,y]]))[0])
        for dx in range(4):
            p=np.array([x+dx*.36,y+dx*.29,z+21.])
            c.pipes(p,p+UNIT*126.59,.082,GLOW,(.128,.26,.54),5)

def mansard(c):
    # Low French street on both sides of the tower. Narrow zinc roofs sit
    # above lit stone string courses and a separate layer of dormer windows.
    bone=(1.08,.916,.73)
    for x,y,width,depth,h in [
        (5981.,-3660.,36.,24.,19.6),(5981.,-3629.5,23.,24.,16.2),
        (5982.,-3595.,43.,24.,15.7),(5984.,-3557.5,30.,25.,26.1),
        (6014.,-3665.,28.,37.2,21.2),(6048.,-3661.5,26.,30.,18.4)]:
        z=float(ground(np.array([[x,y]]))[0])
        p=np.array([x,y])+np.array([[-.5,-.5],[-.5,.5],[.5,.5],[.5,-.5]])*[depth,width]
        q=p.copy()
        q[:,0]+=[-.53,-.53,.53,.53];q[:,1]+=[-.53,.53,.53,-.53]
        strip(c,p,z-1.4,z+h,CROWN,bone,close=True)
        for level,ht,kind,tint in [(6.62,.49,MARBLE,bone),(7.14,.093,GLOW,(1.5,.69,.174)),
                                  (h*.71,.39,MARBLE,bone),(h-.98,.33,MARBLE,bone),
                                  (h-.58,.12,GLOW,(2.52,1.42,.68)),(h-.41,.63,MARBLE,CREAM)]:
            strip(c,q,z+level,z+level+ht,kind,tint,close=True)
        top=(q-[x,y])*(1.-5./np.array([depth,width]))+[x,y]
        for u,v,height,rise,tone in [(q,top,h,5.08,(.124,.204,.31)),
                                    (top,top*.75+np.array([x,y])*.25,h+5.08,1.13,(.18,.26,.36))]:
            a=xyz(u,z+height);b=xyz(v,z+height+rise)
            c.add(np.stack([a,np.roll(a,1,0),np.roll(b,1,0),b],1),STEEL,tone)
            c.pipes(a,b,.15,MARBLE,bone,5)
            rim(c,u,z+height,.179,bone,kind=MARBLE,close=True)
        cap(c,top*.75+np.array([x,y])*.25,z+h+6.21)
        for j in (0,1,3):
            q1,q2=q[j],q[(j+1)%4]
            n=1+int(np.linalg.norm(q2-q1)/3.7)
            bays=np.linspace(q1,q2,n+1,endpoint=False)[1:]
            angle=0. if j==0 else TAU/4
            c.block(xyz(bays,z+h+.17),(1.64,1.78),2.72,MARBLE,bone,angle)
            c.block(xyz(bays,z+h+.34),(1.78,1.16),2.06,GLASS,NIGHT,angle)
            c.block(xyz(bays,z+h+2.81),(2.,2.12),.266,MARBLE,bone,angle)
            c.pipes(xyz(bays,z+.2),xyz(bays,z+6.87),.315,MARBLE,bone,8)
            c.point(xyz(bays,z+6.33),WARM,.75,.77)
            c.point(xyz(bays,z+h-.34),GOLD,.48,.71)
    # The arced porte cochère turns toward the triumphal arch.
    a=np.linspace(.35,2.83,43)
    q=[6057.,-3704.]+radial(a)*34.
    p=[6057.,-3704.]+radial(a)*46.
    z=-72.
    c.add(np.stack([xyz(q[:-1],z),xyz(q[1:],z),xyz(p[1:],z+4.4),xyz(p[:-1],z+4.4)],1),GLASS,(.10,.32,.43))
    c.pipes(xyz(q,z),xyz(p,z+4.4),.123,MARBLE,CREAM,5)
    rim(c,q,z,.16,HONEY)
    c.pipes(xyz(q[::4],z),xyz(q[::4],z-11.4),.43,MARBLE,CREAM,7)
    c.point(xyz(q,z-.165),WHITE,.63,.58)

def terrace(c):
    # Pools, terraces and arcaded access south of the plaza, seen from above.
    for x,y,z,w,h in [(5998.,-3857.,-51.1,11.,23.),(6022.,-3799.,-49.7,18.,29.)]:
        p=np.array([x,y])+radial(np.linspace(0,TAU,65)[:-1])*[w,h]
        cylinder(c,[x,y],z-29.,z-1.,w,w,STONE,BRONZE,36)
        strip(c,p,z-24.,z-6.,DECO,NIGHT,close=True)
        strip(c,p,z-6.,z,DECO,SLATE,close=True)
        cap(c,p,z)
        q=xyz(.76*(p-[x,y])+[x,y],z+.12)
        c.add(np.stack([q,np.roll(q,-1,axis=0),np.broadcast_to(q.mean(0),q.shape)],1),
              GLOW,(.014,.276,.42))
        rim(c,p,z+.18,.15,CREAM,kind=MARBLE,close=True)
        rim(c,q[:,:2],z+.14,.15,WHITE,kind=MARBLE,close=True)
        c.point(q[::4]+UNIT*.14,(.035,.68,.77),.21,.71)
        for xy in p[::6]:
            pergola(c,.92*xy+.08*np.array([x,y]),z,1.42)
