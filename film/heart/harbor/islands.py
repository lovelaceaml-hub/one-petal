"""Neighboring island silhouettes, including the four-cornered arrivals hall."""
import numpy as np
import shapely as sh
from coast import canopies,columns,ribbon
from mesh import (GRADE, TAU, STONE, STEEL, BRICK, ROOF, ACCENT, TREE,
                  tris, level)
from waterfront import basis,tubes


def hall(out):
    angle=-.801
    u,v=basis(angle)
    def site(x,y):
        return np.array([361.,1090.])+x*u+y*v

    def rectangle(x,y,w,d,z,mat,top,k):
        p=sh.Polygon([site(x+a*w*.5,y+b*d*.5) for a,b in
                      [(-1,-1),(1,-1),(1,1),(-1,1)]])
        out.block(p,GRADE-.2,z,mat,[157,91,72],k,112,(2.83,3.97),top=top)
        out.boxes(site(x,y),z-1.52,z-.85,w+.64,d+.64,angle,STONE,[190,163,134])
        out.boxes(site(x,y),z-.82,z,w+1.15,d+1.15,angle,STONE,[211,199,171])
        height=min(4.6,d*.14)
        a=level(np.asarray(p.exterior.coords),z)
        b=level(np.array([site(x-w*.43,y),site(x+w*.43,y),site(x+w*.43,y),
                          site(x-w*.43,y),site(x-w*.43,y)]),z+height)
        q=tris(np.stack([a[:-1],a[1:],b[1:],b[:-1]],axis=1))
        out.add(q,ROOF,top,k)
        return p

    roof=[71,103,96]
    occupied=[rectangle(12,48,111,48,23.,BRICK,roof,201)]
    # Sloped roofs and stone cornices carry the four corner towers.
    for a in (-1,1):
        for b in (-1,1):
            x=12+a*46.5
            y=48+b*17.5
            q=site(x,y)
            rectangle(x,y,14.,14.,27.8,BRICK,roof,201)
            out.boxes(q,27.35,30.2,11.1,11.1,angle,STONE,[166,151,128])
            out.boxes(q,30.,30.74,12.6,12.6,angle,STONE,[201,190,161])
            rings=[]
            theta=np.arange(17)*TAU/16
            for z,r in [(30.62,5.7),(32.,5.98),(34.5,5.6),(36.,4.35),
                        (37.2,2.71),(37.6,.34)]:
                rings.append(level(q+r*np.stack([np.cos(theta),np.sin(theta)],axis=1),z))
            for lo,hi in zip(rings,rings[1:]):
                out.add(tris(np.stack([lo[:-1],lo[1:],hi[1:],hi[:-1]],axis=1)),ROOF,roof,201)
    for x in (-7.,12.,31.):
        base=site(x,23.85)
        a=np.linspace(0.,np.pi,15)
        z=15.82+5.32*np.sin(a)
        arc=level(base+5.32*np.cos(a)[:,None]*u,z)
        center=np.r_[base,15.82]
        out.add(np.stack([np.broadcast_to(center,(len(arc)-1,3)),arc[:-1],arc[1:]],axis=1),
                ACCENT,[233,185,131],201,126)
        out.boxes(base,9.24,15.9,10.63,.42,angle,ACCENT,[212,164,101],201,103)
        tubes(out,np.stack([arc[:-1],arc[1:]],axis=1),.35,STONE,[199,175,146])
    for i,(x,y,w,d,z)in enumerate([
        (-75,43,33,80,16),(-84,119,42,44,12),(-20,111,66,41,15),
        (65,122,41,55,14),(105,84,28,56,12),(-42,-130,115,11,9),
        (30,-153,64,28,14),(22,-229,147,11,11),
        (-74,-210,39,43,14),(-127,-86,20,81,11)]):
        occupied.append(rectangle(x,y,w,d,z,BRICK,[110,85,69],202+i))
    for j,x in enumerate((-86.,-49.,-11.,25.,61.,94.)):
        occupied.append(rectangle(x,-230,21,62,12.,BRICK,[119,74,57],218+j))
    xy=np.array([site(t,-13) for t in np.arange(-81,121,18)])
    columns(out,xy,7.21,night=187,size=.72)
    ribbon(out,np.array([site(-98,-8),site(119,-7)]),3.102,4.2,STONE,[171,161,145])
    return occupied


def treelines(out,data,areas,coast):
    rng=np.random.default_rng(719)
    occupied=areas+hall(out)
    tree=sh.STRtree(occupied)
    for lo,hi,density in [([75.,800.],[575.,1290.],1140),([1635.,-610.],[2772.,426.],2260)]:
        q=rng.uniform(lo,hi,(density,2))
        p=q[sh.contains_xy(coast,*q.T)]
        in_lots=tree.query(sh.points(p),predicate='dwithin',distance=5.)[0]
        mask=np.ones(len(p),bool)
        mask[in_lots]=False
        p=p[mask]
        for j in range(0,len(p),240):
            xy=p[j:j+240]
            canopies(out,xy,rng.uniform(7.2,16.8,len(xy)),rng)
