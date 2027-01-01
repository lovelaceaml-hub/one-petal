"""West additions to the survey. All dimensions are survey metres.

The model keys here are polygon groups in the original data. Vertical
surfaces, trims, shells and glass are geometry, including the distant
orbs. No lettering, emblems or ad cards in this scene.
"""
from pathlib import Path
import os
import sys
import numpy as np

from heart.boulevard import district, lakefront, dressing, landmarks
from heart.boulevard.geometry import (xyz, xmul, norm, UNIT, GLOW, GLASS,
                                      STEEL, STONE, MARBLE, COPPER, DECO,
                                      CROWN, WARM, WHITE, GOLD)
from heart.boulevard.dressing import ground, strip, rim, cap, roll
from heart.boulevard.lakefront import circle, frustum, vault, cupola

ORBIT, POOL, CANOPY, METAL, LANTERN, CORNICE, PATIO = range(23,30)
SLATE = (.174,.203,.286)
BRASS = (.81,.41,.127)
MILK = (.956,.718,.456)
GLINT = (2.93,1.008,.203)
PAPRIKA = (2.57,.044,.021)
SKYLIGHT = (.07,.54,2.97)
ROSE = (2.17,.06,.826)
PLUM = (.71,.068,1.92)
SHADOW = (.054,.051,.076)
TAU = 2*np.pi


def include(gid, height, x, y):
    # Replace the stacked lidars of the sphere with a single curved skin.
    return (gid!=184362) | (height<12.)


def box(xy, length, width, angle=0.):
    tx=np.array([np.cos(angle),np.sin(angle)])
    ty=np.array([-tx[1],tx[0]])
    return xy+np.outer([-.5,.5,.5,-.5],tx*length)+np.outer([-.5,-.5,.5,.5],ty*width)


def mould(c,p,z,r,tint,kind=GLOW):
    rim(c,p,z,r,tint,kind=kind,close=True)


def globe(c):
    # Survey centre of the upper canopy. Its full LED skin is a segment
    # of a 516-foot sphere, truncated at the plaza, 366 feet to crown.
    xy=np.array([6914.3,-2641.6])
    radius=516*.3048/2
    z=-95.24+366*.3048-radius
    theta=np.linspace(-np.arcsin((366*.3048-radius)/radius),np.pi/2.,65)
    p=circle(xy,1.,164)-xy
    for a,b in zip(theta[:-1],theta[1:]):
        s=xyz(xy+p*(radius*np.cos(a)),z+radius*np.sin(a))
        t=xyz(xy+p*(radius*np.cos(b)),z+radius*np.sin(b))
        c.add(np.stack([s,roll(s),roll(t),t],1),ORBIT,(1.,1.,1.),opt=(*xy,z,radius))


def mansard(c,xy,l,w,angle,z,h,attic=False):
    p=box(xy,l+.69,w+.69,angle)
    q=box(xy,l-.49,w-.49,angle)
    top=box(xy,l-3.72,w-3.72,angle)
    strip(c,p,z-.25,z+.59,CORNICE,MILK,close=True)
    mould(c,p,z+.56,.145,GLINT)
    frustum(c,p,q,z+.6,z+.88,COPPER,BRASS)
    frustum(c,q,top,z+.86,z+h,METAL,SLATE)
    cap(c,top,z+h,SLATE)
    mould(c,top,z+h,.18,MILK,CORNICE)
    c.pipes(xyz(q,z+.85),xyz(top,z+h),.117,CORNICE,(.85,.60,.34))
    if attic:
        for a,b in zip(q,roll(q)):
            t=norm(b-a)
            d=np.linalg.norm(b-a)
            n=np.array([t[1],-t[0]])
            count=max(1,int(np.round((d-3.23)/4.39)))
            pts=np.linspace(a+1.67*t,b-1.67*t,count+1)
            m=pts-n*.12
            c.block(xyz(m,z+.42),(1.64,1.13),1.86,MARBLE,MILK,np.arctan2(t[1],t[0]))
            c.block(xyz(m+.612*n,z+.81),(1.09,.11),1.14,GLASS,SHADOW,np.arctan2(t[1],t[0]))
            g=xyz(m+.34*n,z+2.23)
            c.add(np.stack([g-.977*xyz(t,0.),g+.977*xyz(t,0.),g+.86*UNIT],1),CORNICE,MILK)
            c.point(xyz(m+.73*n,z+.75),WARM,.28,.65)
    else:
        c.pipes(xyz(top,z+h),xyz(top,z+h+1.44),.195,MARBLE,MILK,7,top=.08)


def elevation(c,k,A,g,zb,zt):
    """Keep all offsets tied to a wall. Avoid trimming proxy survey sheds."""
    h=zt-g
    if k<0 and 5.6<h<10.:
        from heart.west.parterre import crossing
        crossing(c,A,zt)
    if k<0 or h<6.:return
    paris=k==182912 and h>68.
    palace=k in (182834,182836,182837,182831)
    arcade=k in (182910,182911,182905)
    corner=k in (182872,182874,182875,182881,182891,182782,182783,182789)
    rear=k==182908 or k==184189
    far=k in (184380,184382,182766,184393,184403,182804,184379,184381)
    if not (paris or palace or arcade or corner or rear or far):return
    if h<12 and not (arcade or corner):return
    if rear:
        tint=(2.8,.872,.164)
    elif corner:
        tint={182872:ROSE,182874:(2.32,.016,.232),182875:ROSE,
              182881:SKYLIGHT,182891:SKYLIGHT,182782:PLUM,
              182783:(1.47,.15,.76),182789:PAPRIKA}[k]
    elif far:tint=PLUM if k==184379 else GLINT
    else:tint=GLINT
    actual=A.astype('f8')
    long=roll(actual)-actual
    area=np.sum(actual[:,0]*roll(actual)[:,1]-roll(actual)[:,0]*actual[:,1])
    sign=1. if area>0 else -1.
    dirs=norm(long)
    normals=np.c_[dirs[:,1],-dirs[:,0]]*sign
    d=np.linalg.norm(long,axis=1)
    if h>18:
        mould(c,A,zt+.29,.226 if not far else .34,tint)
        if not far:
            mould(c,A,zt-.87,.39,MILK,CORNICE)
            mould(c,A,zt-1.33,.14,tint)
    if paris and h>107:
        # Hip roofs, lead roll ridges and dormers on the four broad wings.
        for a,b,t,n,length in zip(actual,roll(actual),dirs,normals,d):
            if length<6.:continue
            if length>15.:
                q=np.stack([a,b])
                p=q-3.88*n
                c.add([xyz(a,zt+.13),xyz(b,zt+.13),xyz(p[1],zt+5.42),xyz(p[0],zt+5.42)],METAL,SLATE)
                rim(c,p,zt+5.42,.163,MILK,kind=MARBLE)
            if length<13.5:continue
            N=max(2,round(length/3.92))
            m=np.linspace(a,b,N+1)
            angle=np.arctan2(t[1],t[0])
            c.block(xyz(m+.19*n,g+12.),(.41,.55),h-13.,CORNICE,(.74,.471,.29),angle)
            c.block(xyz(m+.23*n,zt-3.76),(.79,.83),1.88,CORNICE,MILK,angle)
            c.block(xyz(m+.28*n,g+12.),(.77,.87),3.27,CORNICE,MILK,angle)
            for height,radius,kind,color in [(17.,.172,GLOW,GLINT),(18.2,.34,CORNICE,BRASS),
                                             (42.76,.134,CORNICE,MILK),(h-5.74,.189,CORNICE,MILK),
                                             (h-2.15,.176,GLOW,GLINT)]:
                rim(c,m+.33*n,g+height,radius,color,kind=kind)
            c.point(xyz(m+.68*n,zt-2.01),WARM,.8,.68)
            middle=.5*(m[:-1]+m[1:])-.41*n
            c.block(xyz(middle,zt+.37),(1.81,1.5),2.34,MARBLE,(1.08,.69,.44),angle)
            c.block(xyz(middle+.805*n,zt+.72),(1.22,.14),1.47,GLASS,(.052,.04,.07),angle)
            a0=xyz(middle+.57*n,zt+2.63)
            tv=xyz(t,0.)
            c.add(np.stack([a0-1.23*tv,a0+1.23*tv,a0+1.2*UNIT],1),CORNICE,MILK)
    if h<14.:return
    for a,b,t,n,length in zip(actual,roll(actual),dirs,normals,d):
        if length<11.:continue
        count=max(2,int(round(length/(5.1 if palace else 5.6))))
        p=np.linspace(a,b,count+1)
        if palace and h>45.:
            q=p+.47*n
            c.pipes(xyz(q,g+13.),xyz(q,zt-6.),.397,CORNICE,(.83,.56,.284),7)
            c.pipes(xyz(q,zt-8.1),xyz(q,zt-6.34),.56,CORNICE,MILK,7,top=.83)
            c.point(xyz(q+.57*n,zt-5.96),WARM,.65,.83)
            for y,rad,kind,color in [(11.,.49,CORNICE,MILK),(13.1,.21,GLOW,GLINT),
                                      (14.,.72,CORNICE,MILK),(h-8.4,.32,CORNICE,MILK),
                                      (h-7.7,.153,GLOW,GLINT),(h-6.66,.31,CORNICE,MILK)]:
                rim(c,q,g+y,rad,color,kind=kind)
        if rear:
            q=p+.177*n
            c.pipes(xyz(q,g+11.),xyz(q,zt-2.2),.29,CORNICE,(.94,.651,.24),6)
            c.pipes(xyz(q+.218*n,g+13.),xyz(q+.218*n,zt-2.3),.097,GLOW,(1.14,.61,.133),4)
        if corner or far:
            q=p+.34*n
            for off in (.15,1.47,3.42):
                rim(c,q,zt-off,.132,tint)
            if not far and h>32 and k in (182872,182874,182782,182789):
                c.pipes(xyz(q[::2],g+11),xyz(q[::2],zt-3.8),.127,GLOW,tint,4)
            c.point(xyz(q,zt-.25),tint,.53,.7)
        if arcade and length>14 and a[0]<6100:
            q=p+.24*n
            c.pipes(xyz(q,g+1.1),xyz(q,zt-.33),.281,CORNICE,MILK,6)
            c.point(xyz(q+.67*n,zt-.81),WARM,.81,.63)
            rim(c,q,zt-.33,.114,GLINT)
            if k!=182905:
                rim(c,q,g+5.9,.159,GLINT)


def roofline(c):
    for xy,z in [((6110.,-3655.),26.64),((6206.,-3557.),26.72),
                 ((6109.,-3559.),26.84),((6205.,-3656.),26.98)]:
        mansard(c,np.array(xy),19.34,18.70,np.pi*.25,z,6.47,True)
    mansard(c,np.array([6157.,-3607.]),32.4,33.9,np.pi*.25,27.95,8.21,True)
    # North colonnade, front pediments and a stepped roof. No lettering.
    for x,y,z,l in [(5721.,-3314.8,22.4,37.),(5576.,-3306.,10.9,26.)]:
        c.block([x,y+2.2,z-6.77],(l,8.91),8.11,CORNICE,(.65,.399,.18))
        q=np.c_[np.linspace(x-l*.49,x+l*.49,11),np.full(11,y-2.9)]
        c.pipes(xyz(q,z-5.9),xyz(q,z+1.17),.67,CORNICE,MILK,7,top=.56)
        c.point(xyz(q-[0.,1.1],z-5.7),WARM,1.07,.73)
        for side in (1.,-1.):
            u=np.array([x,y+side*5.+1.,z+1.47])
            c.add([u-[l*.54,0.,0.],u+[l*.54,0.,0.],u+[0.,0.,5.37]],CORNICE,(1.,.44,.108))
            c.path(np.array([u-[l*.54,0.,0.],u+[0.,0.,5.37],u+[l*.54,0.,0.],
                             u-[l*.54,0.,0.]]),.19,GLOW,GLINT,5)
        c.block([x,y+4.,z+1.16],(l*1.1,16.),.54,CORNICE,MILK)
        for direction in [-1.,1.]:
            edge=np.array([x+direction*l*.538,y-4.0,z+1.6])
            ridge=np.array([x,y-4.0,z+6.82])
            c.add([edge,ridge,ridge+[0.,15.,0.],edge+[0.,15.,0.]],COPPER,(.57,.28,.143))


def salon(c,a,b,z,h,base=4.9):
    """Projecting arches, cornice, doubled columns and lit lower gallery."""
    a=np.array(a)
    b=np.array(b)
    t=norm(b-a)
    n=np.array([t[1],-t[0]])
    length=np.linalg.norm(b-a)
    count=max(2,round(length/4.2))
    bays=np.linspace(a,b,count+1)
    m=(bays[:-1]+bays[1:])*.5
    T,N=np.broadcast_to(t,m.shape),np.broadcast_to(n,m.shape)
    strip(c,np.stack([a,b]),z-1,z+h,DECO,MILK)
    r=.38*length/count
    vault(c,m,T,N,.14,r,z+.7,z+base-1.74,1.47,SHADOW,True)
    vault(c,m,T,N,.21,r*.83,z+base+1.03,z+h-3.37,1.6,SHADOW,True)
    for dx in (-.28,.28):
        cols=bays+n*.68+t*dx
        c.pipes(xyz(cols,z+base+.26),xyz(cols,z+h-1.14),.257,CORNICE,MILK,8,top=.21)
        c.pipes(xyz(cols,z+h-1.71),xyz(cols,z+h-.92),.25,CORNICE,MILK,8,top=.443)
        c.pipes(xyz(cols,z+.27),xyz(cols,z+base+.16),.29,CORNICE,MILK,8)
    for rise,off,radius,kind,color in [
            (base,.53,.38,CORNICE,MILK),(base+.35,.86,.106,GLOW,GLINT),
            (h-1.,.84,.415,CORNICE,(1.2,.87,.57)),(h-.6,.88,.098,GLOW,GLINT),
            (h+.15,.64,.31,CORNICE,BRASS),(h+.48,.78,.063,GLOW,(2.64,1.78,.62))]:
        rim(c,bays+n*off,z+rise,radius,color,kind=kind)
    c.point(xyz(m+n*.59,z+base-.23),WARM,1.13,.79)
    c.point(xyz(bays+n*.72,z+base+.86),GOLD,.89,.67)
    # Folded fabric awnings with a backlit hem.
    front,bottom=xyz(m+n*.66,z+base-.19),xyz(m+n*3.19,z+base-1.17)
    e=xyz(t*(length*.495/count),0)
    c.add(np.stack([front-e,front+e,bottom+e,bottom-e],1),PATIO,(1.,.151,.061))
    c.pipes(bottom+e,bottom-e,.088,GLOW,GLINT,4)
    c.add(np.stack([bottom-e,bottom+e,bottom+e-.43*UNIT,bottom-e-.43*UNIT],1),PATIO,(.72,.067,.033))


def terrace(c):
    xy=np.array([6071.4,-3606.7])
    z=-72.65
    tips=np.arange(96)*TAU/96
    direction=np.c_[np.cos(tips),np.sin(tips)]
    # The round raised pool at the foot of the ironwork and the stone apron.
    p=xy+direction*16.47
    s=xy+direction*26.52
    frustum(c,p,s,z+.49,z+.49,PATIO,(.37,.215,.094))
    c.add(np.stack([xyz(p,z+.33),xyz(roll(p),z+.33),xyz(p*0.+xy,z+.33)],1),POOL,(.0,.32,.58))
    strip(c,p,z-.77,z+.51,CORNICE,MILK,close=True)
    mould(c,p,z+.44,.24,(.079,.625,1.41))
    rng=np.random.default_rng(6442)
    for j in range(23):
        theta=j*TAU/23
        n=np.array([np.cos(theta),np.sin(theta)])
        t=np.array([n[1],-n[0]])
        for i in (-1.,1.):
            center=xy+19.12*n+t*i*.82
            c.block([*center,z+.5],(2.4,.958),.38,STEEL,(.3,.33,.51),theta)
            c.block([*center,z+.86],(2.36,.977),.169,CORNICE,(.54,.64,.79),theta)
        if j%3==0:
            m=xy+n*22.5
            c.pipes(xyz(m,z+.42),xyz(m,z+3.),.061,MARBLE,MILK,6)
            w=circle(m,1.98,10)
            c.add(np.stack([xyz(w,z+2.57),xyz(roll(w),z+2.57),xyz(w*0.+m,z+3.16)],1),PATIO,(.49,.52,.62))
        else:
            c.point(xyz(xy+n*20.,z+.41),(.07,.33,1.),.32,.72)
    # The low, curved Parisian frontage around the ironwork, north to south.
    for x,y,L,w,roof,base in [(5979.,-3570.,28.,14.,16.2,4.88),
                              (5971.5,-3602.,36.,12.,14.1,4.76),
                              (5976.,-3633.,27.,14.,13.35,4.75),
                              (5988.,-3661.,22.,15.,24.,5.72)]:
        a,b=np.array([x-w*.5,y+L*.5]),np.array([x-w*.5,y-L*.5])
        c.block([x,y,-83.94],(w,L),roof+1.,STONE,(.35,.24,.18))
        salon(c,a,b,-83.,roof,base)
        salon(c,b,b+[w,0.],-83.,roof,base)
        mansard(c,np.array([x,y]),w,L,0.,roof-83.,3.94,True)
    x,y=6006.2,-3666.
    mansard(c,np.array([x,y]),29.56,20.1,0.,-57.08,3.2,True)
    salon(c,[5992.,-3676.3],[6020.6,-3676.3],-83.12,25.6,8.1)
    # Two corner pavilions behind the portico.
    for x,y,r,z in [(5982.31,-3672.1,4.57,-58.),(5991.4,-3672.,3.62,-58.),
                    (5982.1,-3652.42,3.5,-58.4)]:
        p=circle([x,y],r,18)
        strip(c,p,z-23.32,z-4.84,DECO,MILK,close=True)
        strip(c,p,z-4.86,z+.14,CROWN,MILK,close=True)
        mould(c,p,z-4.6,.17,GLINT)
        mould(c,p,z+.18,.16,GLINT)
        cupola(c,np.array([x,y]),r*1.05,z+.24,r*.72,(.26,.36,.48))
        c.point(xyz(p[::2],z-4.8),WARM,.66,.75)
    # Green glass porte-cochere running around the oval drive.
    th=np.linspace(.04*np.pi,.90*np.pi,84)
    xi=np.array([6057.4,-3704.1])
    def e(path,r,h):
        return xyz(xi+np.c_[np.cos(path)*(40.+r),np.sin(path)*(33.+r)],-75.+h)
    w=np.arange(21)*np.pi/20.
    p=np.stack([e(th,6.22*np.cos(a),5.22*np.sin(a)) for a in w])
    c.add(np.stack([p[:-1,:-1],p[1:,:-1],p[1:,1:],p[:-1,1:]],2),CANOPY,(.077,.40,.348))
    for i in range(0,len(th),4):
        c.path(p[:,i],.126,CORNICE,MILK,6)
        for side in (-1,0):
            c.pipes(p[side,i]-8.9*UNIT,p[side,i],.177,CORNICE,MILK,6)
            c.point(p[side,i],WARM,1.32,.65)
    for i in [0,5,10,15,20]:
        c.path(p[i],.116 if i%10 else .186,GLOW,GLINT if i%10 else (2.17,1.21,.52),5)
    # Express the actual curved drive, the paved apron and small recessed
    # luminaires instead of leaving black space around the monument.
    for y in [-3682.6,-3717.42]:
        pts=np.array([[5962.,y],[6007.,y]])
        c.path(xyz(pts,-82.85),.125,CORNICE,MILK,6)
    for x in (5987.,6031.,6079.):
        pts=np.c_[x+np.arange(8)*.93,np.full(8,-3681.4)]
        c.point(xyz(pts,-82.),WARM,rng.uniform(.54,.89,len(pts)),.73)


def markets(c):
    # Scalloped translucent market roofs, separated by open lanes.
    for row,(y,w) in enumerate([(-3397.,7.9),(-3407.3,7.1),(-3431.,7.25),
                                (-3441.,7.43),(-3451.,7.07),(-3460.6,7.08)]):
        x=np.linspace(6003.,6054.,17)
        z=-78.1
        t=np.linspace(-1.,1.,11)
        R=np.stack([xyz(np.c_[x,np.full_like(x,y+s*w*.5)],z+2.11*(1.-s*s)) for s in t])
        rgb=np.array([SKYLIGHT,ROSE,PLUM,SKYLIGHT,PAPRIKA])
        for j in range(16):
            a=R[:,j]; b=R[:,j+1]
            c.add(np.stack([a[:-1],a[1:],b[1:],b[:-1]],1),CANOPY,rgb[(row+j//3)%5]*.51)
        for i in range(0,17,2):
            c.path(R[:,i],.114,CORNICE,(.64,.62,.61),5)
        for i in (0,10):
            c.path(R[i],.119,GLOW,ROSE if row%2 else SKYLIGHT,5)
            c.pipes(R[i,::2],R[i,::2]-6.8*UNIT,.164,STEEL,SLATE)
            c.point(R[i,1::2],rgb[(np.arange(8)+row)%5],1.52,.78)
    for y in (-3400.,-3443.):
        q=box([6067.,y],21.,27.)
        strip(c,q,-85.,-73.,DECO,MILK,close=True)
        cap(c,q,-73.)
        mould(c,q,-73.1,.16,SKYLIGHT)
        mould(c,q,-75.03,.19,ROSE)
        mould(c,q,-77.73,.14,PLUM)


def finish(c):
    globe(c)
    roofline(c)
    markets(c)
    terrace(c)
    from heart.west.parterre import populate
    populate(c,elevation,mansard,box)


if __name__=='__main__':
    directory=Path(os.environ['ONE_PETAL_WORK'])/'boulevard'/'west'
    district.build(directory,sys.modules[__name__])
