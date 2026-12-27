"""The gardens, sea wall and ferry stop around the star fort."""
import os
from pathlib import Path
import numpy as np
import shapely as sh
from mesh import Mesh, GRADE, LAND, ASPHALT, QUAY, STONE, STEEL, GLASS, ROOF, TREE, LAMP, ACCENT, tris, walls, level
from coast import columns, canopies, linear, ribbon
from waterfront import tubes
from nautical import PANEL, BILL
D=Path(os.environ['ONE_PETAL_WORK'])/'ny'
def stepped(out,ring,z0,z1,rgb,m=QUAY):
    for p in sh.get_parts(ring):
        out.add(walls(np.asarray(sh.orient_polygons(p).exterior.coords),z0,z1),m,rgb)
        out.cap(p,z1,m,rgb)
def island(out):
    # The survey supplies the outer shore including the projecting docks.
    rng=np.random.default_rng(7537)
    shore=sh.orient_polygons(sh.Polygon(np.load(D/'island.npy')))
    ground=shore.buffer(-5,join_style='mitre').buffer(5,join_style='mitre')
    if ground.geom_type=='MultiPolygon':ground=max(ground.geoms,key=lambda p:p.area)
    ground=sh.orient_polygons(ground)
    stepped(out,ground.buffer(1.4),-3.,.64,[52,55,47])
    stepped(out,ground,.64,2.74,[133,121,101])
    stepped(out,ground.buffer(.23),2.69,3.,[185,177,157])
    stepped(out,ground.buffer(-1.1),2.91,3.04,[150,141,131],STONE)
    # Open lawn, broad paved walks, tree-shaded forecourt and retaining wall.
    grass=ground.buffer(-9.,join_style='mitre')
    circle=sh.Point(0,0).buffer(51.8,quad_segs=70)
    out.cap(ground.intersection(circle),3.074,LAND,[173,160,141])
    roads=[
        ((0,0),(52,-52)),((-18,20),(-102,122),(-133,155)),
        ((-43,-11),(-129,20),(-187,87),(-206,113)),
        ((-129,20),(-84,58),(-12,97),(18,109)),
        ((-107,113),(-67,144)),((-151,49),(-105,99)),
        ((-51,57),(30,90)),((12,21),(78,-15)),
        ((-194,151),(-119,167),(-55,149))]
    paved=sh.union_all([sh.LineString(r).buffer((5.1,8.,3.1,2.5,3.,4.,2.,3.,3.)[j])
                            for j,r in enumerate(roads)]+[circle])
    for area in sh.get_parts(grass.difference(paved)):
        out.cap(area,3.093,TREE,[88,119,70])
    # Physical joints in the wall, rail and cap, recessed waterline.
    path=sh.orient_polygons(ground.buffer(-.34)).exterior.coords
    xy,side,direction=linear(path,3.6)
    out.boxes(xy-side*.335,.4,2.69,.08,.31,direction,QUAY,[70,74,71])
    out.boxes(xy,2.97,4.1,.08,.08,direction,STEEL,[55,61,65])
    for z in [3.44,3.77,4.08]:
        p=level(np.asarray(path),z)
        tubes(out,np.stack([p[:-1],p[1:]],axis=1),.028,STEEL,[41,58,62])
    loc,side,theta=linear(max(sh.get_parts(ground.buffer(-7)),key=lambda a:a.area).exterior.coords,19.6)
    columns(out,loc,np.full(len(loc),6.7),night=220,size=.48)
    # The low ferry landing is visibly distinct from the island.
    for c,e in [((-195.,74.),(-247.,39.)),((86.,42.),(158.,86.))]:
        a=np.asarray(c);b=np.asarray(e);v=b-a
        p=sh.LineString([a,b]).buffer(3.2,cap_style='flat')
        stepped(out,p,.89,1.74,[167,153,129])
        u=np.array([-v[1],v[0]])/np.linalg.norm(v)
        for side in (-1,1):
            pp=np.array([a,b])+side*u*3.
            line=level(pp,2.72)
            tubes(out,[line],.065,STEEL,[140,149,147])
            xy,q,rot=linear(pp,6)
            out.boxes(xy,-1.7,2.89,.38,.4,rot,STONE,[93,81,71])
        for k in (0,1):
            loc=b+u*(k*2-1)*7.
            out.boxes(loc,-1.,2.66,1.2,1.3,0,QUAY,[54,55,57])
            out.boxes(loc,2.67,2.9,1.0,1.0,0,LAMP,[255,153,89],0,140)
    # Visitor amenities to the northwest. Each canopy gets a skylight.
    for j,(x,y,w,d,angle,h) in enumerate([
        (-148,146,72,27,-.64,10.4),(-152,89,73,18,.7,9.2),
        (-104,137,23,11,-.61,6.4),(-201,139,29,17,.15,7.2),
        (-142,32,21,20,.7,7.3)]):
        out.boxes([x,y],2.98,h,w,d,angle,STONE,[144,129,105])
        out.boxes([x,y],h-.8,h-.26,w+.44,d+.44,angle,ACCENT,[251,192,104],0,94)
        out.boxes([x,y],h,h+.34,w+1,d+1,angle,STEEL,[65,82,83])
        out.boxes([x,y],h+.35,h+.7,w*.77,d*.37,angle,ROOF,[93,121,108])
    areas=grass.difference(paved.buffer(1.9))
    points=rng.uniform([-230,-73],[95,211],(1750,2))
    points=points[sh.contains_xy(areas,*points.T)]
    pts=[]
    for a in points:
        if a[1]<-13 or np.hypot(*a)<55 or a[0]>51 and a[1]<30:continue
        if any(np.linalg.norm(b-a)<5.0 for b in pts):continue
        pts.append(a)
    a=np.asarray(pts)
    heights=rng.uniform(6.,13.8,len(a))*np.clip(.7+(a[:,1]+12)*.004,.65,1.)
    canopies(out,a,heights,rng)
    for r in (54,):
        # Indirect lighting on the walk.
        t=np.arange(24)*np.pi/12
        lights=np.c_[np.cos(t)*r,np.sin(t)*r]
        out.boxes(lights,3.,3.9,.13,.13,t,STEEL,[115,114,105])
        out.boxes(lights,3.87,4.08,.25,.29,t,LAMP,[254,186,121],0,192)
def sculpture(out):
    # A temporary media facade in front of the marina. A strip of luminous
    # glass on each side separates its face from the working office windows.
    x,y,z=BILL
    w=PANEL;h=w*9/16
    for k in (-1,1):
        out.boxes([x+10.,y+k*.35*w],z-h*.43,z+h*.43,19.8,2.3,0,STEEL,[51,56,66])
        for offset in (.5,.53):
            out.boxes([x+.01,y+k*(w+.3)*offset],z-h*.5-.3,z+h*.5+.3,.48,.18,0,ACCENT,[224,144,86],0,182)
        out.boxes([x+.04,y],z+k*(h/2+.34)-.08,z+k*(h/2+.34)+.08,.45,w+.9,0,ACCENT,[244,161,103],0,211)
    out.boxes([x+1.45,y],z-h/2-.55,z+h/2+.55,2.86,w+1.,0,STEEL,[38,49,69])
    # The tension members reach the service deck behind the screen.
    for d in (-1,1):
        b=y+d*.38*w
        out.boxes([x+4.2,b],9.,111.,3.35,3.1,0,STEEL,[66,78,95])
        out.boxes([x+2.5,b+d*1.6],17.,110.,.40,.35,0,ACCENT,[150,146,208],0,124)
        beam=[]
        for k in range(6):
            level=29.5+13*k
            beam.extend([((x+4,b,level),(x+24,b,level+13)),((x+24,b,level),(x+4,b,level+13))])
        tubes(out,beam,.31,STEEL,[85,98,118])
    # A row of point lamps traces the LED silhouette.
    q=np.arange(-w*.5,w*.5,.89)
    for k in (-1,1):
        u=z+k*(h*.5+1.10)
        out.boxes(np.c_[np.full_like(q,x),q+y],u-.073,u+.073,.22,.21,0,LAMP,[255,205,143],0,219)
    out.boxes([x+1.,y],z-h*.50-1.32,z-h*.50-.56,1.98,w+1.96,0,STEEL,[27,33,47])
if __name__=='__main__':
    g=Mesh()
    island(g)
    print('Island',g.stats())
    g.save(D/'garden.npz')
    m=Mesh()
    sculpture(m)
    m.save(D/'sculpture.npz')
