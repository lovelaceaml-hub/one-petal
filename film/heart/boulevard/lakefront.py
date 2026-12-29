"""The lake elevation in survey metres. Only original geometric primitives.

The upper arcade has five double bays on each side of the drum. The lower
windows span two storeys. Their dark grids are a very different scale from
the slender individual rooms of the surrounding towers. The public balconies
and waterfront pavilions have their own warmer, more local pools of light.
"""
import numpy as np
from vegas.strip import town
from heart.boulevard.geometry import (
    UNIT, MARBLE, STONE, COPPER, GLOW, STEEL, WALL, GLASS, ROOF,
    WHITE, WARM, xyz, norm, xmul, intens)
from heart.boulevard.dressing import strip, cap, rim, roll

CENTRE = np.array([5628.25, -3535.6])
BONE = (.824, .757, .675)
CREAM = (1.24, 1.065, .87)
TRIM = (.51, .37, .29)
BRONZE = (.21, .126, .096)
GLINT = (1.45, .84, .405)
FIRE = (2.22, 1.31, .53)
REVEAL = (.26, .22, .23)
GLAZED = (.017, .028, .062)
TILE = (.74, .35, .214)
TEAL = (.18, .39, .43)

def circle(xy, radius, n=36):
    a=np.arange(n)*2*np.pi/n
    return xy+np.c_[np.cos(a), np.sin(a)]*radius

def ring(c,p,z0,z1,kind,col):
    c.add(np.stack([xyz(p,z0),xyz(roll(p),z0),xyz(roll(p),z1),xyz(p,z1)],1),kind,col)

def frustum(c,p,q,z0,z1,kind,col):
    c.add(np.stack([xyz(p,z0),xyz(roll(p),z0),xyz(roll(q),z1),xyz(q,z1)],1),kind,col)

def cupola(c,centre,r,z,rise,tone=TEAL,major=False):
    # A low ribbed metal roof with a small rounded skylight.
    m=48 if major else 24
    d=circle(centre,1.,m)-centre
    before=centre+d*r
    last=z
    for a in np.linspace(0,1.49,9)[1:]:
        nxt=centre+r*np.cos(a)*d
        top=z+rise*np.sin(a)
        frustum(c,before,nxt,last,top,COPPER,tone)
        c.pipes(xyz(before[::3],last),xyz(nxt[::3],top),.072 if major else .047,
                MARBLE,TRIM,4)
        last=top
        before=nxt
    cap(c,before,last,TRIM)
    if major:
        well=circle(centre,1.37,16)
        ring(c,well,last,last+1.21,MARBLE,BONE)
        ring(c,centre+(well-centre)*1.01,last+.3,last+.81,GLOW,GLINT)
        cupola(c,centre,1.55,last+1.22,.86)

def frame(p,q,depth):
    t=norm(q-p)
    n=np.stack((t[...,1],-t[...,0]),axis=-1)
    return (p+q)*.5+n*depth,t,n

def slab(c,m,t,n,u,v,s,z0,z1,kind,col):
    p=m+xmul(u,t)+xmul(s,n)
    q=m+xmul(v,t)+xmul(s,n)
    c.add(np.stack([xyz(p,z0),xyz(q,z0),xyz(q,z1),xyz(p,z1)],-2),kind,col)

def arc(c,m,t,n,depth,r,h,z,width,kind,col,steps=12):
    a=np.linspace(np.pi,0.,steps+1)
    p=m[:,None,:]+(n*depth)[:,None,:]
    def curve(dr):
        q=p+t[:,None,:]*((r+dr)*np.cos(a))[None,:,None]
        return xyz(q,z+(h+dr)*np.sin(a))
    inner,outer=curve(0),curve(width)
    c.add(np.stack([inner[:,:-1],inner[:,1:],outer[:,1:],outer[:,:-1]],2),kind,col)

def vault(c,m,t,n,d,r,z0,z1,h,col,lit=True):
    # Glazed arch soffit, moulding, voussoir line and keystone.
    slab(c,m,t,n,-r,r,d,z0,z1,GLASS,col)
    a=np.linspace(np.pi,0.,11)
    edge=m[:,None,:]+d*n[:,None,:]+(r*np.cos(a))[None,:,None]*t[:,None,:]
    q=xyz(edge,z1+h*np.sin(a))
    c.add(np.stack([q[:,:-1],q[:,1:],np.broadcast_to(xyz(m+d*n,z1)[:,None,:],q[:,:-1].shape)],2),
          GLASS,np.repeat(np.broadcast_to(col,(len(m),3)),10,axis=0))
    arc(c,m,t,n,d+.03,r,h,z1,.22,MARBLE,CREAM)
    arc(c,m,t,n,d+.05,r+.22,h+.22,z1,.092,STONE,TRIM)
    if lit:arc(c,m,t,n,d+.08,r+.054,h+.054,z1,.096,GLOW,GLINT)
    for side in (-1,1):
        u=side*(r+.096)
        slab(c,m,t,n,u-.095,u+.095,d+.03,z0,z1,MARBLE,CREAM)
        slab(c,m,t,n,u-.18,u+.18,d+.06,z1-.26,z1+.02,MARBLE,BONE)
    slab(c,m,t,n,-.115,.115,d+.085,z1+h-.11,z1+h+.39,MARBLE,CREAM)

def windows(c,m,t,n,z,rows,w,step,rng,depth=.162,rails=False):
    # A few lit interiors among the cool panes. Every unit has two floors,
    # translucent curtains and a dark transom. Vary the actual recessed bays.
    count=len(m)
    m,t,n=(np.tile(q,(rows,1)) for q in (m,t,n))
    z=z+np.repeat(np.arange(rows),count)*step
    h=step-.65
    slab(c,m,t,n,-w-.157,w+.157,depth-.061,z-.18,z+h+.18,STONE,REVEAL)
    slab(c,m,t,n,-w-.22,w+.22,depth+.047,z-.2,z-.056,MARBLE,CREAM)
    shade=rng.uniform(.76,1.2,len(m))
    for j in range(2):
        lit=rng.random(len(m))
        col=intens((.016,.032,.084),shade*rng.uniform(.64,1.24,len(m)))
        power=np.clip((lit-.56)/.44,0.,1.)**3.8
        col+=intens((.90,.45,.158),power)
        bottom=z+j*h/2
        slab(c,m,t,n,-w,w,depth,bottom,bottom+h*.5,GLASS,col)
        slab(c,m,t,n,-w,w,depth+.018,bottom+.118,bottom+.25,GLASS,col*.47)
        bracket=rng.uniform(.03,.64,len(m))
        side=rng.choice((-1.,1.),len(m))
        slab(c,m,t,n,side*w,side*w*bracket,depth+.013,bottom,bottom+.5*h,GLASS,col*.58)
        slab(c,m,t,n,-w*.90,w*.90,depth+.022,bottom+.5*h-.46,bottom+.5*h-.3,GLOW,
             intens((.88,.41,.184),power)+(.007,.009,.017))
    for u in (-.51,0.,.51):
        slab(c,m,t,n,w*u-.049,w*u+.049,depth+.053,z,z+h,STEEL,(.19,.23,.31))
    for k in (.22,.5,.72):
        y=z+k*h
        slab(c,m,t,n,-w,w,depth+.041,y-.056,y+.056,STEEL,(.16,.19,.24))
    if rails:
        for elev in (.12,.79):
            slab(c,m,t,n,-w,w,depth+.14,z+elev,z+elev+.12,MARBLE,CREAM)
        for u in np.linspace(-w,w,13):
            slab(c,m,t,n,u-.041,u+.041,depth+.153,z,z+.8,MARBLE,BONE)

def ledge(c,p,n,z,major=True):
    # Underside shadow, built-up string course, projecting lip, warm uplight.
    fac=1. if major else .72
    for b,h,project,kind,col in [
        (-1.64,.41,.37,STONE,TRIM),(-1.23,.32,.53,MARBLE,BONE),
        (-.91,.37,.64,STONE,(.50,.39,.25)),(-.54,1.05,.74,MARBLE,CREAM),
        (.51,.26,.88,COPPER,BONE),(.77,.43,.98,MARBLE,CREAM),
        (1.2,.124,1.04,GLOW,(1.32,.86,.48)),(1.32,.17,1.07,MARBLE,BONE)]:
        strip(c,p+n*(fac*project),z+fac*b,z+fac*(b+h),kind,col)
    for b,fd in [(.51,.76),(1.48,1.07),(-1.62,.39)]:
        a=xyz(p,z+b*fac)
        q=xyz(p+n*(fac*fd),z+b*fac)
        c.add(np.stack([a[:-1],a[1:],q[1:],q[:-1]],1),MARBLE,BONE)

def roof(c,p,n,z):
    for delta,width,offset,kind,col in [
        (-3.58,.24,.17,GLOW,GLINT),(-3.34,.69,.12,MARBLE,CREAM),
        (-2.65,.20,.38,COPPER,TRIM),(-2.45,.43,.46,MARBLE,CREAM),
        (-2.02,.81,.69,MARBLE,(1.76,1.43,1.055)),(-1.21,.37,.83,MARBLE,CREAM),
        (-.84,.16,.89,GLOW,GLINT),(-.68,.48,.96,MARBLE,CREAM),
        (-.20,.39,.8,COPPER,TEAL)]:
        strip(c,p+n*offset,z+delta,z+delta+width,kind,col)
    xy=np.concatenate([np.linspace(a,b,6,endpoint=False) for a,b in zip(p,p[1:])])
    normals=np.repeat(n[:-1],6,axis=0)
    theta=np.arctan2(normals[:,1],normals[:,0])
    c.block(xyz(xy+normals*.27,z-3.36),(.36,.42),.61,MARBLE,CREAM,theta)
    c.point(xyz(xy+normals*.51,z-3.41),WHITE,.19,.64)

def wings(c,rng):
    # Survey footprints 7538, 7756 and the two 109 m end caps. Each half of
    # the facade has eleven large vertical stacks between the central tower
    # and a stepped return. Flat rear roofs remain visible during the rise.
    for s in (-1,1):
        u=np.arange(12)
        x=np.where(u<=8,5630.9+1.83*u+.075*u*u,5650.34+4.19*(u-8))
        p=np.c_[x,CENTRE[1]+s*(8.4+9.17*u)]
        n=norm(np.gradient(p,axis=0))[:,::-1]*[s,-s]
        back=p-n*27.6
        m,t,N=frame(p[:-1],p[1:],0.)
        N*=s
        for j0,j1,z in [(0,8,46.2),(8,11,32.6)]:
            a=p[j0:j1+1]
            b=back[j0:j1+1]
            wash(c,a,z)
            strip(c,b,-63,z,WALL,TRIM,opt=(1.,z+78,3472,0))
            end_wall(c,a[-1],b[-1],z,s,rng)
            q=np.stack([a[:-1],a[1:],b[1:],b[:-1]],1)
            c.add(xyz(q,z),ROOF,(.39,.38,.34))
            lip=n[j0:j1+1]
            roof(c,a,lip,z)
            strip(c,b,z-.44,z+.17,MARBLE,TRIM)
            long=np.array([a[-1],b[-1]])
            strip(c,long,z-2.9,z-.4,MARBLE,BONE)
            strip(c,long,z-2.9,z-2.76,GLOW,GLINT)
            # Pitched edge on the copper roof.
            f=xyz(a+lip*.76,z+.02)
            e=xyz(a-lip*4.20,z+1.77)
            d=xyz(a-lip*7.56,z)
            for v,w in [(f,e),(e,d)]:
                c.add(np.stack([v[:-1],v[1:],w[1:],w[:-1]],1),COPPER,TEAL)
            c.path(e,.111,MARBLE,BONE,5)
            # Mechanical plant on the flat deck, set behind the parapet.
            hvac=(a[:-1]+a[1:]+b[:-1]+b[1:])*.25
            theta=np.arctan2(N[j0:j1,1],N[j0:j1,0])
            c.block(xyz(hvac,z),[4.5,4.7],.78,STEEL,(.44,.46,.49),theta)
            c.block(xyz(hvac,z+.8),[4.2,3.3],.11,STEEL,(.22,.19,.21),theta)
        # Vertical suites, a narrower upper tier, five large double arches.
        windows(c,m,t,N,-56.7,4,2.37,5.44,rng,rails=True)
        windows(c,m,t,N,-31.84,8,2.31,5.43,rng)
        for sign in (-1,1):
            aisle=m+sign*2.04*t
            windows(c,aisle,t,N,16.02,2,1.51,5.34,rng)
            arch=aisle[:5]
            vault(c,arch,t[:5],N[:5],.242,1.73,27.43,37.63,1.95,GLAZED,False)
            vault(c,aisle[5:7],t[5:7],N[5:7],.242,1.41,32.49,36.27,1.78,GLAZED,False)
            windows(c,aisle[5:7],t[5:7],N[5:7],27.48,1,1.44,5.15,rng,rails=True)
            for y in (29.7,32.1,34.59,37.12):
                slab(c,arch,t[:5],N[:5],-1.75,1.75,.30,y,y+.116,STEEL,(.352,.283,.248))
            slab(c,arch,t[:5],N[:5],-.067,.067,.307,27.51,39.18,STEEL,(.36,.34,.31))
        vault(c,m[7:8],t[7:8],N[7:8],.24,2.01,27.53,36.24,2.,GLAZED,False)
        ledge(c,p,n,-33.62)
        ledge(c,p,n,14.03)
        ledge(c,p[:9],n[:9],26.87,False)
        # Scalloped loggia capitals and illuminated archivolts.
        for h,r,w,d,kind,col in [
                (4.20,4.04,.40,.48,STONE,TRIM),
                (4.18,4.01,.18,.56,GLOW,(2.53,1.68,.94)),
                (4.36,4.19,.16,.54,MARBLE,CREAM)]:
            arc(c,m[:5],t[:5],N[:5],d,r,h,37.37,w,kind,col,18)
        for x0,count,r in [(p,6,.474),(m,5,.242)]:
            Q=(x0[:count]+(n if count==6 else N)[:count]*.58)
            for z0,z1,r0,r1,kind,col in [
                (27.31,27.9,r*1.46,r*1.34,MARBLE,CREAM),
                (27.9,36.89,r*1.05,r,MARBLE,(2.39,1.98,1.58)),
                (36.89,37.57,r*1.26,r*1.63,MARBLE,CREAM),
                (37.57,37.77,r*1.8,r*1.8,GLOW,GLINT)]:
                c.pipes(xyz(Q,z0),xyz(Q,z1),r0,kind,col,10,top=r1)
            c.point(xyz(Q+np.array([.27,0]),28.37),WARM,2.36,1.14)
            c.point(xyz(Q+np.array([.27,0]),37.56),WHITE,1.49,1.02)
        for z,power in [(15.4,2.07),(-32.28,2.63)]:
            c.point(xyz(p+n*.56,z),WHITE,power,1.44)
        for k,col in [(40.78,FIRE),(40.79,BRONZE)]:
            v=xyz(p[5:8]+n[5:8]*(.31 if k<40.79 else .37),k)
            c.pipes(v,v+np.array([.15,0,0]),.49 if k<40.79 else .348,GLOW,col,12)
        # The western wing of the Y.
        west=np.c_[np.linspace(5623,5500,14),np.full(14,CENTRE[1]+14*s)]
        strip(c,west,-63,45.35,WALL,TRIM,opt=(1,124,991,0))
        roof(c,west,np.tile([0.,s],(14,1)),45.35)
        if s==1:
            c.block([5561,CENTRE[1],-63],[122.,27.96],108.25,ROOF,TRIM)

def drum(c,rng):
    # No lettering. An amber frieze and glazed upper rotunda carry the shape.
    p=circle(CENTRE,10.6,32)
    ring(c,p,-64.,45.99,MARBLE,(.534,.437,.39))
    p=circle(CENTRE,10.77,8)+[.04,0]
    d=norm(p-CENTRE)
    t=d[:,::-1]*[-1,1]
    windows(c,p,t,d,-56.7,4,2.28,5.44,rng,rails=True)
    windows(c,p,t,d,-31.84,8,2.26,5.43,rng)
    for s in (-1,1):
        m=p+t*(s*1.79)
        windows(c,m,t,d,16.02,3,1.448,5.34,rng,rails=True)
        vault(c,m,t,d,.31,1.448,32.2,36.69,1.95,GLAZED,False)
    q=circle(CENTRE,10.79,48)
    n=norm(q-CENTRE)
    for z in (-33.62,14.03,26.87):ledge(c,np.r_[q,q[:1]],np.r_[n,n[:1]],z,z!=26.87)
    for z,h,r,kind,col in [(41.2,.7,10.94,MARBLE,BONE),(41.91,.33,11.29,GLOW,GLINT),
              (42.24,1.46,11.35,MARBLE,CREAM),(43.7,.6,11.41,COPPER,BONE),
              (44.3,1.3,11.56,MARBLE,CREAM),(45.6,.27,11.69,GLOW,FIRE),
              (45.87,5.49,10.87,MARBLE,(1.33,.84,.48)),(51.36,.74,11.01,MARBLE,CREAM),
              (52.10,.27,11.32,GLOW,GLINT),(52.36,5.86,10.82,MARBLE,BONE),
              (58.22,.71,11.22,MARBLE,CREAM),(58.93,.23,11.39,GLOW,FIRE),
              (59.16,.41,11.53,MARBLE,CREAM)]:
        ring(c,CENTRE+r*n,z,z+h,kind,col)
    # Pairs of shallow carved bands give the plain frieze some relief.
    for z,radius,colour in [(46.35,.135,TRIM),(46.61,.139,CREAM),
                            (50.58,.141,CREAM),(50.92,.124,TRIM)]:
        rim(c,CENTRE+n*11.,z,radius,colour,kind=MARBLE,close=True)
    p=circle(CENTRE,10.85,16)
    d=norm(p-CENTRE)
    t=d[:,::-1]*[-1,1]
    vault(c,p,t,d,.029,1.58,52.76,56.15,1.68,(5.91,3.49,1.45),True)
    c.point(xyz(p+.42*d,52.43),WHITE,.84,.91)
    c.point(xyz(p+.42*d,45.96),WARM,.96,.91)
    # The broad piers at the lantern corners retain their shadow lines.
    qq=circle(CENTRE,11.05,16)
    d=norm(qq-CENTRE)
    q=qq*np.cos(np.pi/16.)+(1-np.cos(np.pi/16.))*CENTRE
    q=q+d[:,::-1]*[-1,1]*11.05*np.sin(np.pi/16.)
    c.pipes(xyz(q,52.65),xyz(q,58.2),.39,MARBLE,BONE,9,top=.339)
    c.pipes(xyz(q,57.7),xyz(q,58.41),.42,MARBLE,CREAM,9,top=.56)
    cupola(c,CENTRE,11.35,59.51,2.125,TEAL,True)

def wash(c,p,z):
    # Bake the pools of uplight in the masonry, strongest on the shared
    # piers. The cool sky is still visible on the unlit part of each bay.
    r=np.linspace(0.,1.,15)
    seg=p[1:]-p[:-1]
    pts=p[:-1,None]+seg[:,None,:]*r[None,:,None]
    a,b=pts[:,:-1].reshape(-1,2),pts[:,1:].reshape(-1,2)
    u=np.tile(np.abs((r[:-1]+r[1:])-1.),len(seg))
    zz=np.sort(np.unique(np.r_[np.arange(-62.,z,1.32),z,[-32.4,15.35]]))
    for low,high in zip(zz,zz[1:]):
        y=.5*(low+high)
        color=np.broadcast_to(np.array([.45,.395,.48]),(len(a),3)).copy()
        color+=np.array([.19,.177,.20])*(y>12.)
        for band,power in [(-57.,.26),(-32.,.82),(15.,.56),(27.,.56),(42.,.60)]:
            h=y-band
            focused=np.exp(-((u-1.)/(.22+.015*abs(h)))**2)
            strength=np.exp(-abs(h)/6.6)*power*(.27+.86*focused)
            color+=intens((1.,.705,.293),strength)
        shadow=.99-.43*np.exp(-((y+36.)/1.57)**2)-.35*np.exp(-((y-11.32)/1.51)**2)
        c.add(np.stack([xyz(a,low),xyz(b,low),xyz(b,high),xyz(a,high)],1),
              MARBLE,color*shadow)

def end_wall(c,a,b,z,s,rng):
    # The flanks are visible in three-quarter view for several seconds.
    p=np.linspace(a,b,4)
    n=norm(a-b)
    n=np.array([-n[1],n[0]])*s
    normals=np.tile(n,(4,1))
    t=norm(b-a)
    m=.5*(p[1:]+p[:-1])
    side=np.tile(t,(3,1))
    front=normals[:-1]
    strip(c,p,-62.,z,MARBLE,(.491,.43,.47))
    for z0,count,rise in [(-56.7,4,5.44),(-31.84,8,5.43),(16.02,2,5.34)]:
        if z0<0:
            windows(c,m,side,front,z0,count,2.42,rise,rng,rails=z0<-50)
        else:
            for d in (-1.,1.):
                windows(c,m+d*t*1.98,side,front,z0,count,1.38,rise,rng)
                if z>40:
                    vault(c,m+d*t*1.98,side,front,.16,1.38,27.35,37.7,1.59,GLAZED,False)
    for y in [-33.62,14.03]:ledge(c,p,normals,y)
    for v in (a,b):
        c.pipes(xyz(v,-63.),xyz(v,z),.54,MARBLE,BONE,8)
    c.point(xyz(p+normals*.5,-32.2),WHITE,1.43,1.24)
    c.point(xyz(p+normals*.5,15.4),WHITE,1.43,1.24)
    roof(c,p,normals,z)

def villa(c,centre,w,depth,z,angle,walls,rng,awning=False,lantern=False,loggia=False):
    # Rows of stone arcades and hipped tile roofs around the water.
    # Positions describe the facade, with setbacks extending inland.
    centre=np.asarray(centre)
    n=np.array([np.cos(angle),np.sin(angle)])
    t=np.array([-n[1],n[0]])
    xy=centre-n*depth*.5
    corners=xy+.5*(np.outer([1.,1.,-1.,-1.],n)*depth+np.outer([-1.,1.,1.,-1.],t)*w)
    ring(c,corners,-83.97,z,MARBLE,walls)
    for a,thick,kind,col,outward in [
        (-84.,2.12,STONE,(.34,.23,.18),.39),(-81.88,.36,MARBLE,BONE,.48),
        (-81.55,.082,GLOW,(.37,.26,.135),.42),(-75.88,.50,MARBLE,CREAM,.34),
        (-75.38,.24,STONE,TRIM,.22),(-75.14,.16,GLOW,GLINT,.32),
        (z-1.32,.74,STONE,TRIM,.12),(z-.66,.54,MARBLE,CREAM,.52),
        (z-.12,.12,GLOW,(.58,.31,.157),.56)]:
        ring(c,corners+norm(corners-xy)*outward,a,a+thick,kind,col)
    # Radial tile courses follow the pitch of this roof, also seen from above.
    eaves=corners+norm(corners-xy)*.86
    ridge=xy+(corners-xy)*[.16,.16]+np.outer([-1.,1.,1.,-1.],t)*max(0.,w-depth)*.35
    rise=min(4.7,min(w,depth)*.19)
    for j in range(4):
        k=(j+1)%4
        lo=xyz(np.linspace(eaves[j],eaves[k],29),z)
        hi=xyz(np.linspace(ridge[j],ridge[k],29),z+rise)
        col=intens(TILE,rng.uniform(.73,1.20,len(lo)-1))
        c.add(np.stack([lo[:-1],lo[1:],hi[1:],hi[:-1]],1),COPPER,col)
        c.pipes(lo[::3],hi[::3],.069,MARBLE,(.51,.395,.32),4)
    cap(c,ridge,z+rise,TILE)
    c.path(xyz(np.r_[ridge,ridge[:1]],z+rise),.17,MARBLE,TRIM)
    if lantern:
        r=min(w,depth)*.115
        centre0=xy+[.62,.21]
        p=circle(centre0,r,12)
        ring(c,p,z+rise-.11,z+rise+1.35,MARBLE,CREAM)
        ring(c,p+norm(p-centre0)*.04,z+rise+.25,z+rise+.97,GLOW,GLINT)
        c.pipes(xyz(p,z+rise),xyz(p,z+rise+1.35),.123,MARBLE,CREAM,5)
        cupola(c,centre0,r*1.12,z+rise+1.35,r*.61)
    for j in [0,1,3]:
        a,b=corners[j],corners[(j+1)%4]
        dist=np.linalg.norm(b-a)
        cols=max(1,round(dist/6.5))
        bay=dist/cols
        q=np.linspace(a,b,cols+1)
        m,t,n=frame(q[:-1],q[1:],0.)
        r=.315*bay
        local=rng.random(cols)
        col=(.021,.034,.056)+intens((1.02,.436,.166),.072+.84*local**1.6)
        z0=max(-75.,z-7.95)
        vault(c,m,t,n,.07,r,z0,z-3.12,1.19,col,True)
        for k in range(-2,3):
            u=k*r*.387
            slab(c,m,t,n,u-.058,u+.058,.146,z0,z-2.6,STEEL,(.147,.127,.14))
        for y in (z-3.12,z-4.85):
            slab(c,m,t,n,-r,r,.173,y,y+.13,STEEL,BRONZE)
        slab(c,m,t,n,-r-.36,r+.36,.23,z0-.16,z0+.05,MARBLE,BONE)
        if awning and j==0:
            tin=(1.59,.122,.046)
            for k in range(6):
                u,v=k*np.pi/12.,(k+1)*np.pi/12.
                def edge0(theta,d):
                    return xyz(m+d*t*r*1.18+n*(1.38*np.sin(theta)+.18),z-3.71+np.cos(theta)*1.25)
                c.add(np.stack([edge0(u,-1),edge0(u,1),edge0(v,1),edge0(v,-1)],1),
                      GLOW,np.array(tin)*(.22+.084*k))
            slab(c,m,t,n,-r*1.18,r*1.18,1.56,z-4.08,z-3.71,MARBLE,(1.04,.089,.047))
        if loggia:
            col=intens((.118,.211,.234),.08+.66*local)
            slab(c,m,t,n,-r+.14,r-.14,.096,-81.26,-76.44,GLASS,col)
            for u in (-.52,.15,.82):
                slab(c,m,t,n,u-.06,u+.06,.134,-81.26,-76.44,STEEL,TRIM)
            for y in (-80.6,-79.4,-78.1):
                slab(c,m,t,n,-r+.14,r-.14,.13,y,y+.105,STEEL,TRIM)
        xy0=xyz(q+n[0]*.19,z0)
        xy1=xyz(q+n[0]*.19,z-1.31)
        c.pipes(xy0,xy1,.206,MARBLE,CREAM,6)
        c.pipes(xy1-UNIT*.57,xy1,.265,MARBLE,CREAM,6,top=.435)
        c.point(xy1+np.r_[n[0]*.31,0.]-UNIT*.52,WARM,.944,.99)
        c.point(xy0+np.r_[n[0]*.31,0.]+UNIT*.56,WARM,1.23,1.24)
        if loggia:
            c.point(xyz(m+n*.61,-76.42),WHITE,2.95,1.46)
            for u in [-.92,.4]:
                glazed=intens((.966,.631,.23),np.clip((local-.49)*.74,0.,1.))
                slab(c,m,t,n,u,u+.54,.159,-80.27,-78.51,GLOW,glazed+(.016,.025,.033))
            # A narrow stone terrace with railings just above the water.
            slab(c,m,t,n,-bay*.5,bay*.5,1.38,-81.78,-81.45,MARBLE,CREAM)
            slab(c,m,t,n,-bay*.5,bay*.5,1.40,-80.45,-80.28,MARBLE,BONE)
            for u in np.linspace(-.5,.5,12,endpoint=False)*bay:
                slab(c,m,t,n,u-.066,u+.066,1.39,-81.46,-80.45,MARBLE,BONE)
            outer=xyz(q+n[0]*1.38,-81.41)
            inner=xyz(q,-81.41)
            c.add(np.stack([inner[:-1],inner[1:],outer[1:],outer[:-1]],1),STONE,BONE)

def villas(c,rng):
    salmon=(.957,.48,.244)
    coral=(.806,.343,.203)
    husk=(.792,.589,.462)
    ivory=(.92,.773,.61)
    # Front pavilions stand in front of the original surveyed podium.
    for x,y,w,d,h,a,col,red,cup in [
        (5774.,-3587.,19.4,28.,-66.7,-.002,salmon,0,1),
        (5755.,-3568.,19.9,23.,-68.9,.43,husk,0,0),
        (5754.,-3549.,22.4,24.,-66.4,-.23,coral,1,1),
        (5757.,-3536.,13.,20.,-68.9,-.78,salmon,1,0),
        (5768.,-3521.,22.,28.,-66.84,-.04,ivory,0,1),
        (5763.,-3503.,19.,22.,-65.8,.014,salmon,0,0),
        (5773.,-3486.,23.2,23.,-67.23,-.52,husk,1,0),
        (5792.,-3471.,30.8,24.,-65.21,-1.01,ivory,0,1),
        (5814.,-3458.,19.,15.,-66.94,-1.34,salmon,1,0),
        (5847.,-3447.,25.,19.,-68.,-1.23,husk,1,1)]:
        villa(c,[x,y],w,d,h,a,col,rng,red,cup,True)
    # Rear, upper terraces. Light domes break the long roof line.
    for x,y,w,d,h,a,col in [
        (5730,-3548,29.,17.,-61.21,.28,coral),(5725,-3596,23.,26.,-63.1,-.32,husk),
        (5715,-3513,36.,32.,-61.7,-.23,salmon),(5735,-3470,26.,27.,-60.5,-.47,ivory),
        (5692,-3531,62.,22.,-62.,0.,husk),(5701,-3592,31.,32.,-61.1,.42,ivory),
        (5683,-3635,39.,22.,-62.,-.56,salmon)]:
        villa(c,[x,y],w,d,h,a,col,rng,False,False,False)
    for x,y,r,z in [(5712,-3547,9.44,-59.29),(5721,-3585,6.4,-61.2),
                    (5754,-3451,7.24,-60.68),(5791,-3432,8.47,-64.21),
                    (5827,-3432,7.82,-63.21),(5740,-3595,5.84,-65.64)]:
        xy=np.array([x,y])
        p=circle(xy,r,28)
        ring(c,p,z-9.,z,MARBLE,CREAM)
        for base in (-2.63,-.61):ring(c,p+norm(p-xy)*.19,z+base,z+base+.15,GLOW,GLINT)
        cupola(c,xy,r*1.06,z,r*.47,(.62,.55,.43))
        c.point(xyz(p[::3]+norm(p[::3]-xy)*.18,z-.51),WHITE,.92,.85)
    # Italianate square corner towers.
    for x,y,r,z in [(5765,-3490,3.81,-57.),(5726,-3569,3.68,-56.3),(5745,-3584,3.4,-59.6)]:
        xy=np.array([x,y])
        c.block([x,y,-80.],[r*2]*2,80.+z,MARBLE,coral)
        for k in range(8):c.block([x,y,z-1-k*1.94],[r*2+.17]*2,.23,MARBLE,CREAM)
        c.block([x,y,z-.18],[r*2+.68]*2,.61,MARBLE,CREAM)
        q=circle(xy,r,24)
        ring(c,q,z+.43,z+4.9,MARBLE,CREAM)
        centers=circle(xy,r+.05,8)
        n=norm(centers-xy)
        vault(c,centers,n[:,::-1]*[-1,1],n,.04,.92,z+.97,z+3.45,1.,GLAZED)
        cupola(c,xy,r*1.08,z+4.9,2.44)
    for x,y in [(5749,-3578),(5751,-3532),(5754,-3500),(5757,-3474),
                (5811,-3448),(5724,-3594),(5710,-3607),(5708,-3480),
                (5683,-3553),(5662,-3488),(5678,-3589),(5770,-3440)]:
        count=rng.integers(6,14)
        p=np.array([x,y])+rng.normal(0,5.,(count,2))
        h=rng.uniform(7.2,17.,count)
        d=rng.uniform(3.5,10.,count)
        d[::4]*=.31
        z=rng.uniform(-77.8,-72.71,count)
        c.tree(xyz(p,z),np.c_[d,d,h],rng.integers(3,7,count),rng.uniform(0.,6.28,count))
        c.point(xyz(p+[2.11,-2.2],z+h*.56),WARM,.32,.81)

def edge(c,rng):
    # A continuous coping follows all survey inlets and curved overlooks.
    lake=np.load(town.DATA+'lakes.npz')
    t=lake['t'].astype('i4')
    v=lake['v']
    e=np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]
    edges,N=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    X,Y=v[edges[:,0],:2].T
    edges=edges[(N==1)&(X>5700)&(X<5932)&(Y<-3380)&(Y>-3760)]
    a,b=v[edges,:2].transpose(1,0,2)
    center=(a+b)*.5
    X,Y=center.T
    walk=(X>5894)&(Y<-3435)&(Y>-3705)
    for pick in (walk,~walk):
        A,B=a[pick],b[pick]
        z=-80.54 if pick is walk else -81.26
        c.add(np.stack([xyz(A,-84.25),xyz(B,-84.25),xyz(B,z),xyz(A,z)],1),MARBLE,(.571,.47,.368))
        c.pipes(xyz(A,z),xyz(B,z),.24,MARBLE,CREAM,6)
        c.pipes(xyz(A,z-.22),xyz(B,z-.22),.082,GLOW,GLINT,5)
    # Continuous pale rail, balusters between the pier caps and lamp urns.
    A,B=a[walk],b[walk]
    for z,w in [(-80.32,.18),(-79.38,.142),(-79.24,.135)]:
        c.pipes(xyz(A,z),xyz(B,z),w,MARBLE,CREAM,6)
    def posts(step):
        return np.vstack([np.linspace(x,y,max(1,round(np.linalg.norm(y-x)/step)),endpoint=False)
                          for x,y in zip(A,B)])
    p=posts(.43)
    c.pipes(xyz(p,-80.4),xyz(p,-79.31),.097,MARBLE,BONE,5)
    c.pipes(xyz(p,-80.17),xyz(p,-79.82),.138,MARBLE,CREAM,5,top=.097)
    q=posts(6.44)
    c.block(xyz(q,-80.45),[.54,.53],1.37,MARBLE,BONE)
    c.block(xyz(q,-79.07),[.734,.721],.153,MARBLE,CREAM)
    r=q[::4]
    c.pipes(xyz(r,-78.92),xyz(r,-77.37),.081,STEEL,BRONZE,6)
    c.pipes(xyz(r,-77.37),xyz(r,-76.90),.141,GLOW,FIRE,8,top=.193)
    c.pipes(xyz(r,-76.9),xyz(r,-76.74),.238,STEEL,BRONZE,8,top=.045)
    c.point(xyz(r,-77.08),WHITE,1.044,.82)
    # Southern retaining wall with a continuous row of blue recesses.
    y=np.linspace(-3719.,-3616.,27)
    x=np.interp(y,[-3720,-3700,-3680,-3660,-3640,-3625,-3616],
                [5848.,5822.,5805.,5794.,5787.,5781.,5769.])
    p=np.c_[x+1.13,y]
    strip(c,p,-84.1,-78.95,MARBLE,(.81,.66,.598))
    rim(c,p,-78.94,.22,CREAM,kind=MARBLE)
    rim(c,p,-79.49,.106,GLINT,kind=GLOW)
    m,t,n=frame(p[:-1],p[1:],.08)
    col=intens((.017,.092,.338),rng.uniform(.32,1.03,len(m)))
    vault(c,m,t,n,.04,1.73,-84.,-82.5,1.74,col,False)
    arc(c,m,t,n,.123,1.54,1.58,-82.5,.22,STONE,TRIM)
    c.point(xyz(m+n*.21,-83.16),(.08,.354,1.),3.31,1.45)
    for offset,width,col in [(0.,.32,BONE),(.62,.131,CREAM),(.78,.116,CREAM)]:
        rim(c,p,-78.79+offset,width,col,kind=MARBLE)
    for u in np.linspace(.0,1.,9,endpoint=False):
        q=p[:-1]*(1-u)+p[1:]*u
        c.pipes(xyz(q,-78.81),xyz(q,-77.98),.091,MARBLE,BONE,5)
    # A low planting bed, varying trees and discreet lamps along the curve.
    for j in (1,2):
        q=m-n*(1.86*j+rng.uniform(0,1.2,(len(m),1)))
        h=rng.uniform(2.,4.,len(m))+(j-1)*rng.uniform(2.,8.,len(m))
        c.tree(xyz(q,-79.63),np.c_[h*1.2,h*.85,h],rng.integers(3,7,len(m)),rng.uniform(-3.,3.,len(m)))
    q=m[::2]-.53*n[::2]
    c.pipes(xyz(q,-78.5),xyz(q,-75.74),.076,STEEL,BRONZE,6)
    c.pipes(xyz(q,-75.74),xyz(q,-75.32),.17,GLOW,GLINT,6,top=.192)
    c.point(xyz(q,-75.46),WARM,1.88,1.)
    # The southern entrance turns inland behind the walk.
    pts=np.linspace(0,1,32)
    center=np.array([5740.,-3658.])
    n=np.c_[np.cos(-np.pi*.42+pts*1.4),np.sin(-np.pi*.42+pts*1.4)]
    walk=center+n*[39.,35.]
    strip(c,walk,-83.,-78.2,STONE,TRIM)
    rim(c,walk,-78.16,.25,CREAM,kind=MARBLE)
    rim(c,walk,-78.56,.102,GLINT,kind=GLOW)
    q=xyz(walk[::2],-78.12)
    c.point(q,WARM,.48,.56)
    # Soft landscaping around the drop-off drive. The survey podium
    # behind it is lower than the west wing and catches light from the walk.
    inner=center+n*[35.,30.]
    c.add(np.stack([xyz(walk[:-1],-78.28),xyz(walk[1:],-78.28),
                    xyz(inner[1:],-78.28),xyz(inner[:-1],-78.28)],1),
          STONE,(.34,.281,.24))
    c.pipes(xyz(inner[:-1],-78.16),xyz(inner[1:],-78.16),.19,MARBLE,BONE,5)
    for j in (1,2,3):
        pts=inner-n*(3.54*j+rng.uniform(1.11,3.1,(len(n),1)))
        h=rng.uniform(4.2,12.8,len(n))
        c.tree(xyz(pts,-79.),np.c_[h*.72,h*.76,h],
               rng.integers(3,7,len(n)),rng.uniform(-2.,2.,len(n)))
    # Warm floodlights on the inside of the southern entry arcade.
    for x,y,r,z in [(5736,-3657,12,-65.),(5720,-3652,9,-63.),(5702,-3661,10,-61.)]:
        d=circle(np.array([x,y]),1,16)-[x,y]
        m=np.array([x,y])+d*(r+.14)
        t=d[:,::-1]*[-1,1]
        vault(c,m,t,d,.1,r*.140,z-9.93,z-2.92,r*.111,GLAZED,False)
        c.point(xyz(m+d*.28,z-2.29),WARM,.765,1.13)
        c.point(xyz(m+d*.28,z-8.81),WHITE,.44,1.11)

def waterfront(c,rng):
    # Clusters of weathered limestone at the foot of the stepped terraces.
    for x,y,extent in [(5763,-3600,12.),(5773,-3598,7.),(5759,-3571,13.),
                       (5758,-3533,8.),(5771,-3514,5.),(5766,-3495,12.),
                       (5784,-3479,9.),(5794,-3465,14.),(5830,-3452,11.)]:
        xy=np.array([x,y])
        A=rng.uniform(-1.,1.,32)
        x0=xy+[1.8,0.]+np.c_[rng.normal(0.,1.73,len(A)),A*extent*.7]
        radius=rng.uniform(.42,2.23,len(A))
        z=-83.9+radius*.42+rng.uniform(-.68,.3,len(A))
        steps=7
        sides=np.arange(steps)*2*np.pi/steps
        ringdir=np.c_[np.cos(sides),np.sin(sides)]
        tones=intens((.593,.47,.368),rng.uniform(.67,1.23,len(A)))
        old=None
        for frac,scale in [(-1.,.71),(-.31,1.),(.49,.84),(.86,.36),(1.,.0)]:
            d=ringdir[None,:,:]*radius[:,None,None]*rng.uniform(.76,1.24,(len(A),steps,1))*scale
            pts=xyz(x0[:,None,:]+d,(z+frac*radius)[:,None]+rng.normal(0.,.086,(len(A),steps))*scale)
            if old is not None:
                face=[old,np.roll(old,-1,axis=1),np.roll(pts,-1,axis=1)]
                if scale>0:face.append(pts)
                c.add(np.stack(face,axis=2),MARBLE,np.repeat(tones,steps,axis=0))
            old=pts
        q=xy+np.array([-.43,-.18])
        c.tree(xyz(q,-83.1),(6.1,6.8,rng.uniform(9.4,14.5)),5,rng.uniform(0,6.28))
        c.point(xyz(q+[1.51,-1.91],-79.38),WARM,.53,.61)
    # Slender cypresses at the joins between the arcades.
    for x,y in [(5751,-3574),(5765,-3533),(5772,-3494),(5773,-3471),(5745,-3504),
                (5766,-3598),(5796,-3464),(5843,-3448),(5748,-3520)]:
        p=np.array([x,y])+rng.normal(0,1.,(3,2))
        h=rng.uniform(8.2,16.7,len(p))
        c.tree(xyz(p,-79.6),np.c_[h*.122,h*.124,h],rng.integers(3,7,len(p)),rng.uniform(0.,6.28,len(p)))


def resort(c):
    """Complete shoreline and tower. The adjacent landscaping is in shore()."""
    rng=np.random.default_rng(4234)
    wings(c,rng)
    drum(c,rng)
    villas(c,rng)
    edge(c,rng)
    waterfront(c,rng)
