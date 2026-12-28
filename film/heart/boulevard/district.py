"""Use the original Overture outlines, USGS lidar and plan coordinates.
The additional architecture uses the same metric survey grid.
"""
import numpy as np
import cv2
from pathlib import Path
from vegas.strip import town as town
from vegas.strip import plants
from heart.boulevard.geometry import *
from heart.boulevard import dressing

RG=np.random.default_rng(235110)
def grid(c,x,y,kind):
    X,Y=np.meshgrid(x,y)
    Z=town.ground(X,Y)-town.drop(X,Y)
    P=np.stack((X,Y,Z),-1).astype('f4')
    for j in range(0,len(Y)-1,48):
        a=P[j:j+48]
        b=P[j+1:j+49]
        q=np.stack([a[:len(b),:-1],a[:len(b),1:],b[:,1:],b[:,:-1]],2).reshape(-1,4,3)
        c.add(q,kind,(.46,.46,.46))

def floor(c):
    # Two metre mesh on the near road. Distant ridges keep their measured profile.
    x=np.r_[np.arange(-52000,-6000,250),np.arange(-6000,3600,100),np.arange(3600,5400,24),
            np.arange(5400,5780,7),np.arange(5780,6100,2),np.arange(6100,6600,10),
            np.arange(6600,9600,40),np.arange(9600,34000,280)]
    y=np.r_[np.arange(-15000,-5000,100),np.arange(-5000,-4180,10),
            np.arange(-4180,-3320,2),np.arange(-3320,-2600,10),
            np.arange(-2600,1800,32),np.arange(1800,14000,90),np.arange(14000,62500,260)]
    grid(c,x,y,GROUND)
    a=dict(np.load(town.DATA+'lakes.npz'));v=a['v'].copy()
    v[:,2]-=town.drop(*v[:,:2].T)
    c.add(v[a['t']],WATER,(.012,.085,.105))
    # Lower grade and room detail use maps already licensed in the original set.
    raw=cv2.imread(town.DATA+'ground_strip.jpg',1)
    p=raw[7000:8400,2200:3200]
    def scanned(name):
        path=Path(town.DATA).parents[2]/'assets/polyhaven'/name/'Diffuse.jpg'
        q=cv2.imread(str(path),0)
        if q is None:raise FileNotFoundError(path)
        return q
    z=scanned('asphalt_04')
    for key,name in [('render','concrete_floor_worn_001'),('rough','asphalt_floor')]:
        a=cv2.resize(scanned(name),(1536,1536),interpolation=cv2.INTER_AREA)
        a.tofile(c.dir/(key+'.bin'))
    for n,a in [('stone',cv2.resize(z,(1536,1536),interpolation=cv2.INTER_AREA)),
                ('terrain',cv2.resize(raw,(2834,6166),interpolation=cv2.INTER_AREA)[:,:,::-1]),
                ('detail',p[:,:,::-1])]:
        a.tofile(c.dir/(n+'.bin'))
    del raw
    e=cv2.imread(town.DATA+'ground_wide.jpg',1)
    cv2.resize(e,(3810,3150),interpolation=cv2.INTER_AREA)[:,:,::-1].tofile(c.dir/'wide.bin')

def massing(c, detail=None):
    B=dict(np.load(town.DATA+'blocks.npz'))
    v=B['v']/20.; ro=B['ro']; pr=B['pr']; to=B['to']; tt=B['t']
    H,BA,gid=B['h'],B['base'],B['bid']
    cen=v[ro[pr[:-1]]]
    g0=np.where(np.isfinite(B['g']),B['g'],town.ground(*cen.T))-town.drop(*cen.T)
    x,y=cen.T; d=np.hypot(x-5900,y+3650)
    keep=(d<3650)&(y>-4450)&((d<2300)|(H>12))
    keep&=~((gid==182844)&(H>67))
    # Replace the solid proxy for the triumphal arch with its open spans.
    # Exclude a tall blank display pylon at the southern entrance.
    keep&=~((gid==182922)|((gid==182914)&(H>55)&(H<58)&(y< -3880)&(x<5990)))
    if detail:
        keep &= detail.include(gid, H, x, y)
    rng=np.random.default_rng(4021)
    lookup=np.array([[r[0],r[1]]for r in town.LOOK])
    roofunits=[]
    for i in np.flatnonzero(keep):
        if BA[i]>100 and (x[i]-6275)**2+(y[i]+4165)**2<3600:continue
        if H[i]<2:continue
        rings=[v[ro[k]:ro[k+1]]for k in range(pr[i],pr[i+1])]
        A=rings[0];tx,ty=A.mean(0)
        dv=lookup-[tx,ty]
        near=np.einsum('ij,ij->i',dv,dv)
        lk=town.LOOK[np.argmin(near)]
        h=float(H[i]); g=float(g0[i]); zt=g+h
        if np.min(near)>112**2:
            typ=1 if h>70 and gid[i]%3 else 0
            tone=(.41,.34,.28) if h<40 or not typ else (.20,.24,.28)
        else:
            typ=int(lk[3]);tone=lk[2]
        k=int(gid[i]);sd=(k*71239%65536)
        if detail:sd=k
        bridge=k<0 and h<22
        tile=0 if h<25 else min(3,1+typ)
        if h<24:tile=0; tone=(.47,.36,.28)
        if h>60 and 5750<tx<6080 and -4020<ty<-3800: tile=2
        zb=g+(float(BA[i]) if BA[i]>0 else -1.7)
        if bridge:zb=zt-1.55;tile=-1
        if h-BA[i]<6 and BA[i]>0:tile=-1
        if h>60 and k==182844:tile=1
        if h>30 and 5960<tx<6250 and -3522<ty<-3360: tile=4
        if detail:
            detail.elevation(c,k,A,g,zb,zt)
        # Continuous dimensions in metres across every turn of the façade.
        for p in rings:
            a,b=p,np.roll(p,-1,axis=0)
            L=np.hypot(*(b-a).T)
            dims=np.cumsum(np.r_[0,L])
            u=dims[:-1];w=dims[1:]
            z=zb-g;za=np.full(len(a),z);ztop=np.full(len(a),h)
            v0,v1=xyz(a,zb),xyz(b,zb)
            v2,v3=xyz(b,zt),xyz(a,zt)
            uv=np.stack([np.c_[u,za],np.c_[w,za],np.c_[w,ztop],np.c_[u,ztop]],1)
            c.add(np.stack([v0,v1,v2,v3],1),WALL,tone,uv,(tile,h,sd,z))
            if d[i]<885 and not bridge and h>30 and h-BA[i]>10:
                # Roof cornice and flashing.
                c.pipes(v3,v2,.29,STONE,(.69,.58,.46),5)
                if tile>0 and h>48:
                    tint=[GOLD,WHITE,ICE,MINT,PINK,SKY][sd%6]
                    c.pipes(v3-UNIT*.5,v2-UNIT*.5,.112,GLOW,intens(tint,1.95),4)
                if h>100 and k%5!=1:
                    q=(v2+v3)*.5
                    ix=int(np.argmax(q[:,2]+np.sin(q[:,0])))
                    c.point(q[ix]+UNIT*.45,(1.,.02,.015),.28,.9)
            if h<26 and h>8 and d[i]<620 and z<1 and not bridge:
                mask=L>14
                if mask.any():
                    Q=np.where(mask)[0]
                    if len(Q)>4:Q=Q[:4]
                    c.pipes(v3[Q],v2[Q],.13,STONE,(.71,.61,.47),4)
                    if k%7>3:
                        c.pipes(v3[Q]-.26*UNIT,v2[Q]-.26*UNIT,.072,GLOW,intens(PALETTE[sd%7],1.),4)
        verts=np.concatenate(rings)
        T=tt[to[i]:to[i+1]].astype('i4')
        if len(T):c.add(xyz(verts,zt)[T],ROOF,tone,opt=(tile,h,sd,0.))
        if len(T) and d[i]<1190 and not bridge:
            vv=verts[T]
            N=vv[:,1]-vv[:,0];M=vv[:,2]-vv[:,0];areas=np.abs(N[:,0]*M[:,1]-M[:,0]*N[:,1])*.5
            m=np.flatnonzero(areas>100)
            if len(m):
                q=vv[m].mean(1)
                roofunits.append(np.c_[q,np.full(len(m),zt-.11),np.arctan2(N[m,1],N[m,0])])
    q=np.concatenate(roofunits)
    c.block(q[:,:3],rng.uniform(1.,3.,(len(q),2)),rng.uniform(.62,1.64,len(q)),STEEL,(.29,.30,.34),q[:,3])

def woodland(c):
    q=np.load(town.DATA+'trees.npz')['t']
    mask=(np.abs(q[:,0]-5900)<1550)&(np.abs(q[:,1]+3600)<1560)&(q[:,2]<24)
    q=q[mask]
    x,y,h,r,_,pal=q.T
    near=((x>5901.)&(x<5965.)&(y<-3315.))|((x>5747.)&(x<5915.)&(y>-3720.)&(y<-3410.))
    q=q[~near]
    x,y,h,r,_,pal=q.T
    z=town.ground(x,y)-town.drop(x,y)
    k=np.where(pal>.5,RG.integers(0,3,len(q)),RG.integers(3,7,len(q)))
    s=np.c_[r*2.13,r*2.23,np.maximum(h,2.)]; s[k<3]=h[k<3,None]
    c.tree(np.c_[x,y,z-.38],s,k,RG.uniform(-np.pi,np.pi,len(x)))
    for i in range(7):
        if i<3:
            v,t=plants.palm(7+i,i==0)
        else:
            v,t=plants.broad(i,n=832,squash=.65+i*.06)
        G=np.stack([v[:,[0,1,2]],v[:,[0,2,3]]],1).reshape(-1,9)
        m=np.repeat(t,2)
        np.c_[G,m].astype('f4').tofile(c.dir/('tree%d.bin'%i))

def lights(c):
    R=dict(np.load(town.DATA+'roads.npz'))
    s=R['lamps']
    x,y,z,h,t,p=s.T
    z=np.where(np.isfinite(z),z,town.ground(x,y))-town.drop(x,y)
    dv=np.hypot(x-5900,y+3700)
    color=np.where((t>.5)[:,None],np.array(WHITE),np.array([1.,.411,.119]))
    color[(t>.5)&(RG.random(len(x))<.31)]=[.72,.84,1.]
    bright=.62*RG.lognormal(-.12,.83,len(s)).clip(.19,5.0)*p
    # Ground spill. Scatter flux into a city-wide grid before shading streets.
    X0=-3500;Y1=3500;S=3.; H,W=3500,4234
    yy,xx=(Y1-y)/S,(x-X0)/S
    k=(yy>=0)&(yy<H)&(xx>=0)&(xx<W)
    fld=np.zeros((H,W,3),'f4')
    np.add.at(fld,(yy[k].astype(int),xx[k].astype(int)),color[k]*bright[k,None])
    fld=cv2.GaussianBlur(fld,(0,0),1.65)*7.4+cv2.GaussianBlur(fld,(0,0),4.6)*6.6
    np.uint8(np.clip(fld*64,0,255)).tofile(c.dir/'lightmap.bin')
    del fld
    keep=(dv<14150)&(y>-4700)
    c.point(np.c_[x,y,z+h][keep],color[keep],bright[keep]*.47,1.)
    near=(dv<730)&(y>-4130)&((np.abs(x-5933)>36)|(y>-3260))
    c.pipes(np.c_[x,y,z-.3][near],np.c_[x,y,z+h][near],.115,STEEL,(.21,.19,.24),5,top=.064)
    # Save off-boulevard traffic lanes for the moving streams.
    slots=R['lo'][:-1]; p=R['lv'][slots,:2]
    near=(np.hypot(p[:,0]-5900,p[:,1]+3600)<3600)&(p[:,1]>-4390)&(R['lc']<=4)&(~R['lstrip'])
    l=R['lv'][:,:2].astype('f8');d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(l,axis=0),axis=1))]
    off=[]
    for i in np.flatnonzero(near):
        a,b=R['lo'][i:i+2]
        length=d[b-1]-d[a]
        if length<42:continue
        n=RG.poisson(length/(68. if R['lc'][i]<3 else 136.))
        if not n:continue
        speed=min(R['lvel'][i]*RG.uniform(.52,1.12),length/21.3)
        t0=np.sort(RG.uniform(d[a]+2.,d[b-1]-speed*13.2-2.,n))
        t0=t0[np.r_[True,np.diff(t0)>7.8]]
        off.append(np.c_[t0,np.full(len(t0),speed),RG.random(len(t0))])
    cars=np.concatenate(off)
    road=R['lv'].astype('f8')
    z=np.where(np.isfinite(road[:,2]),road[:,2],town.ground(*road[:,:2].T))-town.drop(*road[:,:2].T)
    np.savez(c.dir/'traffic.npz',cars=cars,p=np.c_[road[:,:2],z],d=d)

def build(out, detail=None):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    cv2.setNumThreads(1)
    c=City(out)
    print('Relief and light',flush=True)
    floor(c)
    lights(c)
    print('Mapped structures',c.count,flush=True)
    massing(c, detail)
    woodland(c)
    print('Street elevation',c.count,flush=True)
    dressing.decorate(c)
    if detail:detail.finish(c)
    c.end()

if __name__=='__main__':
    import os
    build(Path(os.environ['ONE_PETAL_WORK'])/'boulevard/build')
