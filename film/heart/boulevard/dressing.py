"""Elevations along the actual boulevard, in local survey metres."""
import numpy as np
from vegas.strip import town
from heart.boulevard.geometry import *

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

def decorate(c):
    from heart.boulevard import lakefront, lattice, landmarks
    street(c)
    shore(c)
    lakefront.resort(c)
    lattice.tower(c)
    landmarks.plaza(c)
