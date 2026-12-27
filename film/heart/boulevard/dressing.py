"""Elevations along the actual boulevard, in local survey metres."""
import math
import numpy as np
from vegas.strip import town
from heart.boulevard.geometry import *
from heart.boulevard.lens import PANEL

rng=np.random.default_rng(70231)
def ground(p):
    return town.ground(*p.T)-town.drop(*p.T)
def roll(p):
    return np.roll(p,-1,0)

def strip(c,p,z0,z1,kind,tint,opt=(0.,0.,0.,0.),close=False,offs=0.):
    p=vec(p)
    if close:p=np.concatenate([p,p[:1]])
    a,b=p[:-1],p[1:]
    ss=np.r_[0,np.cumsum(np.linalg.norm(b-a,axis=1))]+offs
    p0,p1=xyz(p,z0),xyz(p,z1)
    uv0,uv1=np.c_[ss,np.broadcast_to(z0+81,len(p))],np.c_[ss,np.broadcast_to(z1+81,len(p))]
    c.add(np.stack([p0[:-1],p0[1:],p1[1:],p1[:-1]],1),kind,tint,
          np.stack([uv0[:-1],uv0[1:],uv1[1:],uv1[:-1]],1),opt)
def rim(c,p,z,r,col,k=5,kind=GLOW,close=False):
    p=xyz(p,z)
    if close:p=np.concatenate([p,p[:1]])
    c.path(p,r,kind,col,k)
def cap(c,p,top,col=(.46,.362,.234)):
    q=xyz(p,top)
    c.add(np.stack([q,roll(q),np.broadcast_to(q.mean(0),q.shape)],1),COPPER,col)

def lantern(c,center,rad,z0,z1,steps=20,tint=(.83,.60,.29),angle=0.):
    theta=np.arange(steps)*2.*np.pi/steps+angle
    P=np.array(center)+rad*np.c_[np.cos(theta),np.sin(theta)]
    strip(c,P,z0,z1,CROWN,tint,close=True)
    for z,scale,dz,k,col in ((z0,1.07,.72,MARBLE,(.95,.81,.62)),
                            (z0+.30,1.08,.19,GLOW,(1.8,.96,.41)),
                            (z1-.84,1.045,.73,MARBLE,(.87,.64,.47)),
                            (z1-.26,1.068,.18,GLOW,(1.86,.95,.36))):
        strip(c,center+(P-center)*scale,z,z+dz,k,col,close=True)
    p0=xyz(P,z1)
    for j,(f,h) in enumerate(((.96,.09),(.790,.232),(.68,.31),(.473,.376),(.222,.40))):
        p1=xyz(center+f*(P-center),z1+h*rad)
        c.add(np.stack([p0,roll(p0),roll(p1),p1],1),COPPER,(.29,.20,.122))
        if j<3:c.pipes(p0[::2],p1[::2],.084,MARBLE,(.85,.59,.31),4)
        p0=p1
    cap(c,p0[:,:2],p0[0,2])
def resort(c):
    # Centre drum and the two concave wings of the principal lake-front elevation.
    # The survey's stepped seams are faired into individual masonry bays.
    bone=(.92,.80,.625)
    for s in (-1,1):
        a=np.linspace(0,1,29)
        p=np.c_[5635+21.*a**1.68,-3535+s*(6+88*a)]
        u=norm(np.gradient(p,axis=0))
        n=np.c_[u[:,1],-u[:,0]]*s
        P=p-n*28
        # Projecting window surrounds, small uprights and recessed glazing.
        strip(c,p,-62,39,CURTAIN,(.80,.654,.47),opt=(0,0,0,s))
        strip(c,P,-62,42,WALL,(.65,.48,.35),opt=(1.,124,7826,20))
        for j in (0,-1):
            strip(c,np.array([p[j],P[j]]),-62,42,WALL,(.78,.64,.49),opt=(1.,124,7826,20))
        c.add(np.stack([xyz(p[:-1],42),xyz(p[1:],42),xyz(P[1:],42),xyz(P[:-1],42)],1),ROOF,bone)
        strip(c,p+n*.11,-62,-55.3,MARBLE,bone)
        for j in range(4):
            z=-54.+j*22.1
            strip(c,p+n*.32,z,z+.54,MARBLE,bone)
            strip(c,p+n*.64,z+.50,z+.685,STONE,(.51,.35,.23))
        c.pipes(xyz(p+n*.25,-60),xyz(p+n*.25,39),.295,MARBLE,bone,7)
        c.pipes(xyz(p[::4]+n[::4]*.56,-57),xyz(p[::4]+n[::4]*.56,38.8),.479,MARBLE,bone,8)
        for z,h,dd,kind,col in [
            (31.8,.58,.36,MARBLE,bone),(32.33,.10,.57,GLOW,(.89,.51,.21)),
            (36.7,1.25,.33,MARBLE,bone),(38.,2.,.4,COPPER,(.71,.36,.15)),
            (39.,2.74,.56,CROWN,(.876,.69,.47)),
            (41.74,1.,.65,MARBLE,bone),(42.64,.24,.72,GLOW,(1.96,.91,.33)),
            (42.99,2.,.50,MARBLE,(.75,.60,.47)),(44.91,.30,.8,GLOW,(1.98,.93,.31)),
            (45.15,1.42,.11,COPPER,(.69,.519,.341))]:
            strip(c,p+n*dd,z,z+h,kind,col)
        c.pipes(xyz(p+n*.84,42.9),xyz(p+n*.84,45.9),.21,MARBLE,bone,6)
        lights=xyz(p+n*.91,45.3)
        c.point(lights,WARM,1.75,1.2)
        for j in (0,-1):c.point(xyz(p[j]+n[j],47.5),WHITE,3.1,1.35)
        lantern(c,np.array([5641.,-3535+99*s]),15.,-61.,31.,12)
        for j in range(2):
            m=np.array([5653.1+(-1)**j*1.3,-3535+s*(93.+j*12.)])
            lantern(c,m,4.2,-61.,33.-j*4.,12)
        strip(c,np.array([[5620.,-3535+s*14],[5511.,-3535+s*14]]),-61,44,
              CURTAIN,bone,opt=(1,1,1,s))
        # Balustrades and arched loggias descending to the pool.
        for rad,z0,z1 in [(5660.,-76.,-53.),(5681.,-78.,-60.),(5712.,-80.,-66.)]:
            pp=np.c_[rad+np.linspace(0.,7.,15)**1.30,-3535+s*np.arange(0.,122.,8.7)]
            strip(c,pp,z0,z1,CROWN,bone)
            strip(c,pp+.25,z1,z1+.24,GLOW,(1.3,.79,.38))
            cap(c,np.r_[pp,pp[::-1]-[56.,0]],z1+.24)
    lantern(c,np.array([5629.,-3535.]),13.5,-57.,51.,20)
    lantern(c,np.array([5629.,-3535.]),11.,50.,61.25,20)
    # Terrace rotundas, no turrets or spikes.
    for x,y,r,z in [(5740,-3542,7.2,-64.),(5744,-3587,13.,-61.),(5728.,-3475.,14.,-65.),(5722.,-3511.,6.,-63.),(5708.,-3601.,11.,-62.)]:
        lantern(c,np.array([x,y]),r,-81.,z,14)
    # Actual edge of the surveyed basin. Do not close a light loop behind a building.
    W=dict(np.load(town.DATA+'lakes.npz'))
    v=W['v']
    t=W['t'].astype('i4')
    e=np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]
    edge,count=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    x,y=v[edge[:,0],:2].T
    edge=edge[(count==1)&(x>5700)&(x<5932)&(y<-3380)&(y>-3760)]
    pts=v[edge,:2]
    p0,p1=pts[:,0],pts[:,1]
    z=-83.4; low=z-.6; top=z+3.22
    c.add(np.stack([xyz(p0,low),xyz(p1,low),xyz(p1,top),xyz(p0,top)],1),MARBLE,(.49,.41,.31))
    c.pipes(xyz(p0,top),xyz(p1,top),.28,MARBLE,(.91,.77,.52),5)
    c.pipes(xyz(p0,top-.17),xyz(p1,top-.17),.085,GLOW,(1.96,.92,.29),5)
    s=np.random.default_rng(777)
    for a,b in zip(p0,p1):
        count=int(np.linalg.norm(a-b)/4.2)
        if count<1:continue
        q=np.linspace(a,b,count,endpoint=False)
        c.point(xyz(q,top+.38),WARM,s.uniform(.31,1.05,count),.73)

def canopy(c,center,a,w,h,pattern,tint,sheet=.9,bend=0.,foot=True,framed=True):
    center=np.array(center)
    r,n=rotate(a),rotate(a+np.pi/2)
    p=c.tapestry(center,a,w,h,pattern,sheet,bend,24 if bend!=0 else 1)
    # A clad casing backs the LED surface, with thin illuminated bevels.
    if bend==0:
        c.block(center+n*.43-UNIT*(h*.5+.13),(w+.32,.83),h+.26,STEEL,(.275,.32,.37),a)
    if framed:
        for e in (-1,1):
            c.path(p+UNIT*e*(h*.5+.13),.109,GLOW,intens(tint,1.78),5)
        c.pipes(p[[0,-1]]-UNIT*(h*.5+.13),p[[0,-1]]+UNIT*(h*.5+.13),.116,GLOW,intens(tint,1.80),5)
    if foot:
        q=center+n*.84
        z=float(ground(q[None,:2])[0])
        h0=max(.1,center[2]-h*.5-z)
        c.block([*q[:2],z-.6],(w*.35,1.65),h0+.55,STEEL,(.19,.21,.24),a)
        for f in (-.19,-.15,.15,.19):
            t=q+r*(w*f)-n*.88
            c.pipes([*t[:2],z],[*t[:2],z+h0],.09,GLOW,intens(tint,.87),5)

def marquees(c,signs):
    x,y,z,w=PANEL
    canopy(c,[x,y,z],0,w,w*9./16,0,(.94,.43,.14),sheet=1.,framed=False)
    # A genuine small theatre-style sign, not a title superimposed over the street.
    a=.24;w=38.;h=w*848/2400
    p=np.array([5895.5,-3742.,-45.5])
    u,n=rotate(a),rotate(a+np.pi/2)
    canopy(c,p,a,w,h,1,GOLD,sheet=1.,foot=False)
    for sign in (-1,1):
        s=np.linspace(0.,1.,58)
        for k,tint in enumerate((GOLD,ICE)):
            line=p+xmul((s-.5)*w,u)+xmul(np.ones_like(s)*sign*(h*.50+.32+k*.58),UNIT)+n*.08
            c.path(line,.11,GLOW,intens(tint,1.96),6)
            if k==0:c.point(line-n*.12-UNIT*sign*.57,WHITE,.26,.27)
        for j in range(3):
            q=p+u*sign*(w*.5+.41+j*.65)+n*.23
            c.block(q-UNIT*(h*.5+1.-j*.63),(.67,1.8),h+2.86-j*1.5,STEEL,(.39,.34,.26),a)
            q-=n*.93
            c.pipes(q-UNIT*(h*.5+.77-j*.72),q+UNIT*(h*.5+1.72-j*.81),.14,GLOW,
                    intens([GOLD,ICE,GOLD][j],2.1),6)
    for dx in (-.38,-.32,.32,.38):
        base=p+u*dx*w+n*.56
        c.block([*base[:2],-83.5],(.7,1.),31.3,STEEL,(.27,.33,.34),a)
        c.pipes([*(base-.56*n)[:2],-82.9],[*(base-.56*n)[:2],-52.3],.118,GLOW,intens(GOLD,1.),6)
    # Faceted back supports catch the red of passing tail lights.
    for side in (-1,1):
        b=p+u*side*w*.208+n*.84
        base=ground(b[None,:2])[0]
        top=-54.21
        c.block([*b[:2],base-.26],(3.8,2.26),top-base+.26,STEEL,(.37,.31,.24),a)
        for k in (0,1,2):
            lo=b+u*side*(1.34-.50*k)-n*1.19
            c.pipes([*lo[:2],base],[*lo[:2],top],.124,GLOW,intens(GOLD,1.08-.15*k),6)
        for j in range(8):
            pos=b-UNIT*(p[2]-base-j*3.13)
            c.block(pos,(4.04,2.43),.81,MARBLE,(.23,.198,.17),a)
            c.block(pos+UNIT*.71,(4.11,2.47),.102,GLOW,(.51,.212,.047),a)
    # A stepped illuminated plinth in classic streamlined style.
    for j in range(4):
        s=.97-j*.083
        c.block(p+n*.12-UNIT*(h/2+1.1+j*.62),(w*s,2.14),.61,STEEL,(.41,.36,.28),a)
        ends=xmul(np.array([-1.,1.])*s*w*.5,u)+p-n*.98-UNIT*(h/2+.79+j*.62)
        c.path(ends,.122,GLOW,intens([ICE,GOLD,ICE,GOLD][j],1.74))
    for j,(xx,yy,top,ww,hh,degs,num,bend) in enumerate([
        (5968.,-3982.,-46.,21.,15.,-28,8,-2.),
        (5885.,-3947.,-49.,20.,11.,41,4,0.),
        (5964.,-3934.,-42.,12.,22.,-43,7,0.),
        (5966.,-3870.,-41.,25.,14.,-50,10,-3.),
        (5894.,-3845.,-41.,13.,24.,24,3,0.),
        (5967.,-3807.,-45.,31.,16.,-58,2,-4.),
        (5886.3,-3909.,-43.,31.,16.,67,5,-9.),
        (5972.,-3751.,-41.,21.,19.,-35,4,0.),
        (5972.,-3584.,-43.,35.,16.,-49,9,-7.),
        (5974.,-3382.,-53.,26.,11.,-45,3,0.),
        (5914.,-3292.,-48.,32.,27.,40,6,0.),
        (5969.,-3271.,-36.,20.,41.,-17,4,0.),
        (5921.,-3135.,-49.,26.,30.,24,7,0.),
        (5982.,-2952.,-52.,36.,20.,-57,4,-4.),
    ]):
        canopy(c,[xx,yy,top],np.deg2rad(degs),ww,hh,num,PALETTE[(j+3)%7],
               sheet=.57+.18*(j%4),bend=bend)
    for j,(x,y,a,w,h) in enumerate(signs):
        if (x-5900)**2+(y+3500)**2>3600000:continue
        if abs(x-5930)<88 and -4200<y<-2800:continue
        if 5370<x<6080 and -3800<y<-3050:continue
        z=float(ground(np.array([[x,y]]))[0])
        hh=min(h*.60,w*1.12,16.)
        canopy(c,[x,y,z+h-hh*.5],a,w,hh,j%8+2,PALETTE[j%7],sheet=.61)

def street(c):
    # Lidar road profile with the measured lane offsets of both carriageways.
    yy=np.arange(-4150,-2850,1.8)
    line=np.array([[-4150,5931],[-4070,5931.6],[-3940,5932.39],[-3820,5933.],
                   [-3715,5933.8],[-3512,5935.1],[-3446,5937.6],[-3310,5939.],
                   [-3100,5939.5],[-3050,5941],[-2990,5946],[-2850,5968.]])
    def x(ys):return np.interp(ys,*line.T)
    def contour(ys,dd,offset):
        p=np.c_[x(ys)+dd,ys]
        z=ground(p)
        return xyz(p,z+offset)
    p=contour(yy,0.,0.)
    np.c_[yy,p[:,0],p[:,2]].astype('f4').tofile(c.dir/'median.bin')
    for side in (-1,1):
        for u,v in [(.0,4.),(4.,10.),(10.,15.),(15.,20.),(20.,24.5),(24.5,27.)]:
            a=contour(yy,u*side,.22);b=contour(yy,v*side,.22)
            c.add(np.stack([a[:-1],a[1:],b[1:],b[:-1]],1),ROAD,(.13,.133,.141)if u>0 else(.19,.177,.151))
        for sep in (4.25,23.95,24.08):
            a=contour(yy,(sep-.055)*side,.289)
            b=contour(yy,(sep+.055)*side,.289)
            c.add(np.stack([a[:-1],a[1:],b[1:],b[:-1]],1),MARK,(.86,.65,.26) if sep<10 else (.64,.65,.68))
        for j in range(4):
            sep=(8.28+3.63*j)*side
            ym=np.arange(-4100,-2880,10.25)
            ym=ym[(np.abs(ym+3344)>32)&(np.abs(ym+3717)>16)]
            a=contour(ym,sep-.072,.306);b=contour(ym,sep+.072,.306)
            aa=contour(ym+3.21,sep-.072,.306);bb=contour(ym+3.21,sep+.072,.306)
            c.add(np.stack([a,b,bb,aa],1),MARK,(.78,.785,.765))
            # Reflective lane dots.
            c.point((a+b)*.5,WHITE,.009,.50)
        for s in (3.7,24.47):
            a=contour(yy,side*s,.41)
            c.path(a,.22,MARBLE,(.46,.41,.37),5)
        m=contour(yy,side*2.,.47)
        c.path(m,1.29,SHRUB,(.169,.194,.093),5)
        # Low curved hoods and inset pool lights. No arm through a pole.
        yl=np.arange(-4100,-3050,25.)+7.9*side
        poles=contour(yl,25.2*side,.34)
        head=poles+UNIT*11.
        c.pipes(poles,head,.092,STEEL,(.32,.31,.29),8,top=.061)
        c.pipes(poles,poles+UNIT*.72,.24,STEEL,(.26,.25,.25),9,top=.184)
        for i in range(5):
            r=np.array([.0,.129,.555,1.048,1.82,2.29])
            v=np.array([.0,.452,.964,1.312,1.428,1.442])
            a=head+[-side*r[i],0,v[i]];b=head+[-side*r[i+1],0,v[i+1]]
            c.pipes(a,b,.063,STEEL,(.65,.61,.55),5)
        c.block(b-(0,0,.077),(.922,.38),.13,STEEL,(.34,.28,.25))
        c.block(b-(0,0,.122),(.73,.32),.069,GLOW,(3.8,2.9,2.12))
        c.point(b-.14*UNIT,WHITE,4.61,.86)
    # A mixture of date palms, narrow fan palms and broad low trees.
    for dd,gap in [(0.,14.1),(-27.,12.24),(27.,10.92),(-31.,17.3),(30.,15.7)]:
        y=np.arange(-4130,-2800,gap)+rng.uniform(0,gap)
        y=y[(np.abs(y+3344)>42)&(np.abs(y+3717)>16)&(np.abs(y+4069)>21)]
        q=contour(y,dd,.27)
        h=rng.uniform(9.3,18.2,len(q))
        if abs(dd)==27:h*=1.19
        if abs(dd)>29:h*=.65
        c.tree(q,np.tile(h[:,None],(1,3)),rng.integers(0,3 if abs(dd)<29 else 5,len(q)),rng.uniform(-np.pi,np.pi,len(q)))
        for yy0 in (.067,.108,.15,.192,.235,.278,.32,.36):
            c.point(q+xmul(h*yy0,UNIT)+np.array([0.,-.20,.0]),GOLD,.066,.535)
        c.point(q+UNIT*.61,(1.,.74,.31),.38,.73)
    for z in (-3290.,-3077.,-2885.):
        for side in (-1,1):
            t=np.arange(z,z+106.,4.5)
            p=contour(t,side*34.,.14)
            c.pipes(p,p+UNIT*9.,.6,MARBLE,(.88,.76,.57),8)
            c.path(p+UNIT*9.,.69,MARBLE,(.83,.69,.46))
            c.path(p+UNIT*9.7,.09,GLOW,(2.34,1.23,.53))
    # The first crossing follows the flared deck from the existing survey.
    B=dict(np.load(town.DATA+'blocks.npz'))
    v=B['v']/20.
    for j in np.flatnonzero((B['bid']<0)&(B['h']>6.)):
        r=B['pr'][j]
        p=v[B['ro'][r]:B['ro'][r+1]]
        if p[:,0].min()>5960 or p[:,0].max()<5900:continue
        if p[:,1].max()<-4070 or p[:,1].min()>-3890:continue
        mean=p[0].astype(float)
        z=(B['g'][j] if np.isfinite(B['g'][j]) else town.ground(*mean))-town.drop(*mean)+B['h'][j]
        z=float(z)
        rim(c,p,z+.08,.115,(1.2,.65,.24),close=True)
        rim(c,p,z+1.59,.074,(.26,.54,.73),close=True)
        strip(c,p,z+.12,z+1.56,GLASS,(.118,.234,.31),close=True)
        a=roll(p)
        dur=np.linalg.norm(p-a,axis=1)
        g=np.vstack([np.linspace(l,u,int(vv/2)+1,endpoint=False)for l,u,vv in zip(a,p,dur)])
        c.pipes(xyz(g,z+.04),xyz(g,z+1.61),.055,STEEL,(.45,.43,.36),5)
        c.point(xyz(g[::2],z+.09),WHITE,.27,.43)
    for y in (-3744.,):
        # Pedestrian overpass with light beneath its facing strip.
        x0=float(x(y));base=contour(np.array([y]),0.,8.)[0]
        base[2]=max(base[2],-74.)
        c.block(base,[65.,6.5],1.18,STONE,(.53,.43,.35),.0)
        c.block(base-.18*UNIT,[66.,6.7],.3,STEEL,(.47,.42,.37))
        for s in (-1,1):
            p=base+[0,s*3.14,0]
            c.block(p+UNIT*1.22,[65.,.18],1.65,GLASS,(.137,.233,.31))
            c.block(p+UNIT*2.9,[65.,.24],.119,GLOW,(.198,.479,.739))
            c.block(p+[s*25.,0,-10.],[2.85,3.55],10.,MARBLE,(.41,.36,.33))
            h=p+np.c_[np.arange(-32.,32.,2.),np.zeros(32),np.full(32,1.21)]
            c.pipes(h,h+UNIT*1.71,.091,STEEL,(.28,.32,.36),5)
            c.point(h[::2]+UNIT*1.33,WARM,.37,.55)
        c.block(base+[0.,-3.45,.39],[65.,.15],.188,GLOW,(1.12,.65,.28))

def promenade(c):
    # Low shopping terraces, scalloped glass corners and a music-hall entrance.
    for i,(x,y,length,h,r,kind) in enumerate([
        (5980.,-3960.,48.,21.,14.,0),
        (5985.,-3889.,74.,27.,20.,1),
        (5983.,-3825.,48.,17.,19.,2),
        (5982.,-3773.,47.,22.,17.,2),
        (5986.,-3661.,56.,22.,20.,1),
        (5987.,-3530.,88.,32.,20.,2),
        (5884.,-3904.,80.,22.,17.,0),
        (5888.,-3804.,77.,26.,12.,0),
        (5890.,-3277.,64.,26.,17.,1),
        (5900.,-3051.,56.,30.,17.,1)]):
        b=1 if x<5935 else -1
        rr=np.linspace(-np.pi/2,np.pi/2,18)
        e1=np.c_[x+r*b*np.cos(rr[9:]),y+.5*length+np.sin(rr[9:])*r]
        e0=np.c_[x+r*b*np.cos(rr[:9]),y-.5*length+np.sin(rr[:9])*r]
        p=np.r_[e0,np.c_[np.full(7,x+b*r),np.linspace(y-length*.42,y+length*.42,7)],e1]
        z=float(ground(np.array([[x,y]]))[0])
        strip(c,p,z-.8,z+h,CROWN,(.40,.339,.275))
        strip(c,p+[b*.051,0],z+1.,z+7.,DECO,(.29,.27,.25),opt=(kind,0,0,i))
        strip(c,p+[b*.051,0],z+10.,z+h-1.3,DECO,(.164,.198,.212),opt=(kind,1,0,i))
        cap(c,p,z+h)
        for k in (7.7,8.4,h-1.,h):
            rim(c,p,z+k,.19 if k!=h else .28,PALETTE[(i*3+kind)%7]*2.3)
        for k in (7.,9.,h-1.7):
            rim(c,p,z+k,.33,(.78,.72,.60),kind=MARBLE)
        col=xyz(p,z)
        c.pipes(col,col+UNIT*7.96,.32,MARBLE,(.85,.78,.65),7)
        c.point(col+UNIT*7.18,WARM,.356,.54)
        # Deep overhang, separate balcony rails, pilasters and lamp cans.
        c.pipes(col+UNIT*9.,col+UNIT*(h-.4),.127,STEEL,(.52,.56,.63),6)
        if i in (1,2,3,6,7):
            for z1 in np.arange(z+13.,z+h-2.,4.17):
                out=p+[b*.63,0.]
                rim(c,out,z1,.19,(.55,.48,.39),kind=MARBLE)
                rim(c,out,z1+.86,.051,(.44,.39,.33),kind=STEEL)
                c.pipes(xyz(out,z1),xyz(out,z1+.91),.071,STEEL,(.51,.52,.55),6)
                c.point(xyz(out[::2],z1-.11),WHITE,.09,.61)
        if i in (0,2,4,7):
            t=np.linspace(-.39,.39,25)
            upper=np.c_[np.full(25,x+b*(r+.104)),y+length*t]
            c.pipes(xyz(upper,z+10.3),xyz(upper,z+h-1.),.065,STEEL,(.54,.58,.66),4)
            for s in (-1,1):
                light=upper[0 if s<0 else -1]
                c.pipes([*light,z+9.3],[*light,z+h-.64],.108,GLOW,WHITE,6)
        if i in (0,3,6):
            q=np.c_[np.full(27,x+b*(r+.48)),np.linspace(y-.46*length,y+.46*length,27)]
            for j in (0,1,2,3):
                c.point(xyz(q,z+8.88+j*.32),GOLD,.32,.44)

def shore(c):
    # Low shrubs, cypress beds, stone arcades and end piers along the water.
    s=np.random.default_rng(402)
    beds=[((5788.,-3680.),(5779.,-3640.),(5748.,-3610.)),
          ((5716.,-3697.),(5705.,-3650.),(5717.,-3602.)),
          ((5717.,-3588.),(5738.,-3543.),(5748.,-3487.)),
          ((5761.,-3467.),(5792.,-3458.),(5830.,-3441.)),
          ((5719.,-3408.),(5759.,-3412.),(5843.,-3426.))]
    for a in beds:
        u=np.linspace(.025,.975,29)
        xy=np.c_[(1-u)**2,2*u*(1-u),u*u]@np.array(a)
        zz=ground(xy)+.2
        size=s.uniform(2.4,5.8,(len(u),3));size[:,2]*=s.uniform(1.18,1.67,len(u))
        c.tree(xyz(xy,zz),size,s.integers(3,7,len(u)),s.uniform(-3,3,len(u)))
        c.point(xyz(xy+[1.8,-.64],zz+.83),WARM,.52,.74)
        idx=np.arange(4,len(u)-2,6)
        hh=s.uniform(9.,13.8,len(idx))
        c.tree(xyz(xy[idx],zz[idx]-.25),np.tile(hh[:,None],(1,3)),
              s.integers(0,3,len(idx)),s.uniform(-3,3,len(idx)))
    # Wide curving walk at the south end of the lake.
    ss=np.linspace(0,1,61)
    out=np.c_[5702.+68.*ss, -3709.+99.*ss**2.36]
    for j in range(2):
        q=out+np.array([-6.,4.])*j
        z=ground(q)
        c.pipes(xyz(q,z-.34),xyz(q,z+2.75),.204,MARBLE,(.81,.71,.59),6)
        rim(c,q,z+2.62,.218,(.87,.72,.66),kind=MARBLE)
        c.point(xyz(q,z+2.65),GOLD,.22,.65)
    for j,(x,y,r) in enumerate([(5736,-3657,12),(5720,-3652,9),(5702,-3661,10)]):
        lantern(c,np.array([x,y]),r,-79.,-65.+2.*j,16)
    # Southern spa blocks and the north group keep distinct bay spacing.
    for x,y,L,h in [(5715.,-3316.,126.,103.),(5574.,-3311.,109.,91.)]:
        xx=np.linspace(-L*.5,L*.5,31)
        q=np.c_[x+xx,y+2.3*abs(xx/L)]
        z=-81.
        c.pipes(xyz(q,z+14),xyz(q,z+h-5.8),.473,MARBLE,(.55,.51,.41),7)
        for dx in (-1,1):
            s=q[0 if dx<0 else -1]+[1.2*dx,.0]
            c.block([*s,z+6.],(6.,8.),h-8.,MARBLE,(.47,.41,.32))
            for zz in range(15,round(h)-5,6):
                c.block([*s,z+zz],(6.43,8.48),.38,MARBLE,(.68,.58,.41))
            c.block([*s,z+h-4.],(7.4,9.4),2.42,MARBLE,(.85,.82,.72))
            c.block([*s,z+h-1.54],(7.5,9.6),.18,GLOW,(1.26,1.03,.69))
        for dh,v,k in [(9.9,.48,MARBLE),(7.8,.17,GLOW),(5.8,.52,MARBLE),(.85,.31,COPPER)]:
            rim(c,q,z+h-dh,v,(.86,.74,.56) if k!=GLOW else (1.855,1.38,1.01),kind=k)
        c.point(xyz(q,z+h-6.43),WHITE,.45,.57)

def decorate(c,signs):
    resort(c)
    street(c)
    promenade(c)
    shore(c)
    marquees(c,signs)
