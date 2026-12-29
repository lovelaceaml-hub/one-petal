"""Detail the opening between the surveyed office towers.

Read the original municipal footprints. Add the low translucent structure
and a muted suggestion of the memorial site. The camera passes far above
the level of individual inscriptions. No typography is generated here.
"""
from pathlib import Path
import os
import sys
import numpy as np
import shapely as sh
from shapely import affinity

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'harbor'))
from mesh import Mesh, LAND, STEEL, STONE, ROOF, LAMP, ACCENT, BEACON, level, tris
from waterfront import tubes
from coast import canopies
from data import maps, read_shape

WORK=Path(os.environ['ONE_PETAL_WORK'])/'ny'


def pavilion(out):
    # West entrance and the ribs rising in two fans above the rail hall.
    # Follow the long axis of the measured roof in the retained survey.
    origin=np.array([2800.6,2473.1])
    angle=-.51
    u=np.array([np.cos(angle),np.sin(angle)])
    v=np.array([-u[1],u[0]])
    def loc(x,y,z):
        x,y,z=np.broadcast_arrays(x,y,z)
        return np.c_[origin+x[:,None]*u+y[:,None]*v,z]
    white=[240,235,219]
    n=94
    a=np.linspace(-1.,1.,n)
    for side in [-1,1]:
        # The low roof proxy is 36 m at the crown. Its top provides the
        # shadowed space behind the oblique ribs, below the spine.
        base=loc(53*a,side*17.*(1.-a*a)**.57,4.+0*a)
        brow=loc(48*a,side*(11.*(1.-a*a)**.61+1.1),18.+13.*(1.-a*a))
        p=loc(49*a,side*2.9,29.+9.*(1.-a*a))
        outer=loc(70*a,side*(23.+13.*(1.-a*a)),36.1+12.2*(1.-a*a))
        for l,r in [(base,brow),(brow,p)]:
            skin=tris(np.stack([l[:-1],l[1:],r[1:],r[:-1]],1))
            out.add(skin,ACCENT,[161,211,226],414,86)
            tubes(out,np.stack([l,r],1),.28,ACCENT,white,414,137)
        tubes(out,np.stack([p,outer],1),.32,ACCENT,white,414,83)
        tubes(out,np.stack([p[:-1],p[1:]],1),.43,LAMP,white,414,93)


def plaza(out,shapes):
    angle=-.48
    rows=[np.array([2653.9,2534.4]),np.array([2661.1,2408.0])]
    bounds=sh.Polygon([(2568,2421),(2599,2569),(2701,2581),
                       (2741,2559),(2694,2350)])
    forbidden=sh.union_all(shapes).buffer(1.6)
    holes=[]
    for center in rows:
        x,y=center
        pool=affinity.rotate(sh.box(x-26.7,y-26.7,x+26.7,y+26.7),angle,
                             origin=tuple(center),use_radians=True)
        holes.append(pool.buffer(6.2))
        # Several narrow rings, with a lit lip over the darker centre.
        for w,z,c,mat,lit in [
            (1.02,3.31,[58,54,49],STONE,0),(.998,3.385,[165,139,102],ACCENT,53),
            (.971,3.41,[243,206,150],LAMP,111),(.941,3.432,[41,50,60],STEEL,0),
            (.39,3.447,[35,37,42],ACCENT,49),(.37,3.455,[10,11,14],STEEL,0)]:
            out.boxes(center,z-.18,z,53.4*w,53.4*w,angle,mat,c,412,lit)
    area=bounds.difference(forbidden).difference(sh.union_all(holes))
    cx,cy=np.meshgrid(np.arange(-92,101,8.55),np.arange(-141,138,8.55))
    c,s=np.cos(angle),np.sin(angle)
    pts=np.column_stack([cx.ravel(),cy.ravel()])@np.array([[c,s],[-s,c]])+[2656,2478]
    sites=pts[sh.contains_xy(area,*pts.T)]
    rng=np.random.default_rng(4408)
    sites=sites[rng.random(len(sites))>.15]
    canopies(out,sites,rng.uniform(6.8,10.3,len(sites)),rng)
    a=sites[::3]+[-1.3,1.1]
    out.boxes(a,3.15,3.26,.42,.58,angle,LAMP,[255,195,114],412,111)
    # Raised public walk. Keep the existing road surface at its boundary.
    for g in sh.get_parts(bounds.difference(forbidden)):
        out.cap(g,3.14,LAND,[124,120,112],412)
    print('Crown locations in the plaza',len(sites))


def roof_details(out,shapes):
    # Small units and service rails aligned to measured flat roof polygons.
    rng=np.random.default_rng(104413)
    seen=0
    for shape,z in shapes:
        if z>110 or z<12. or shape.area<245:continue
        ring=sh.minimum_rotated_rectangle(shape)
        p=np.asarray(ring.exterior.coords)
        d=np.diff(p,axis=0)
        u=d[np.argmax(np.linalg.norm(d,axis=1))]
        u/=np.linalg.norm(u)
        az=np.arctan2(u[1],u[0])
        v=np.array([-u[1],u[0]])
        lines=shape.buffer(-.87)
        for piece in sh.get_parts(lines):
            if piece.area<120:continue
            outline=level(np.array(piece.simplify(.55).exterior.coords),z+.65)
            tubes(out,np.stack([outline[:-1],outline[1:]],axis=1),.09,STEEL,[139,149,146],413)
            xy=np.asarray(piece.representative_point().coords[0])
            for x in np.arange(-17.,19.,5.33):
                for y in [-5.2,.0,5.2]:
                    pt=xy+u*x+v*y
                    if not piece.contains(sh.Point(pt).buffer(2.4)) or rng.random()<.38:continue
                    h=rng.uniform(1.07,2.34)
                    col=[135,142,146]
                    out.boxes(pt,z-.12,z+h,4.62,3.35,az,ROOF,col,413)
                    out.boxes(pt,z+h-.05,z+h+.17,4.88,3.56,az,STEEL,[172,181,188],413)
                    for sign in [-1,1]:
                        out.boxes(pt+sign*1.09*u,z+h+.15,z+h+.26,1.76,1.69,az,STEEL,[50,53,56],413)
                    if rng.random()<.11:
                        out.boxes(pt+u*2.13,z+h+.24,z+h+.42,.11,.14,az,BEACON,[219,75,54],413,69)
                    seen+=1
    print('Roof units',seen)


def build():
    scene=Mesh()
    data=maps(WORK)
    rows=[]
    for row in data[1]:
        shape=read_shape(row)
        x,y=shape.centroid.coords[0]
        if 2240<x<2970 and 2050<y<3060:
            z=3+float(row.get('height_roof') or 0)*.3048
            for part in sh.get_parts(sh.make_valid(shape)):
                if isinstance(part,sh.Polygon) and part.area>20:rows.append((part,z))
    plaza(scene,[p for p,z in rows])
    pavilion(scene)
    # Only add utilities to footprint-based roofs without landmark
    # overrides. Reject overlaps and confirm an exact flat roof height.
    city=dict(np.load(WORK/'city.npz'))
    v,f=city['v'],city['f']
    valid=(city['m']==ROOF)&(city['id']>=1000)&(city['n'][:,2]>.999)
    faces=v[f[valid]]
    shapes=sh.polygons(faces[:,:,:2])
    heights=faces[:,:,2].mean(axis=1)
    tree=sh.STRtree(shapes)
    ok=[]
    for p,z in rows:
        if 2530<p.centroid.x<2840 and 2340<p.centroid.y<2590:continue
        hit=tree.query(p,predicate='intersects')
        sl=hit[np.abs(heights[hit]-z)<.07]
        if len(sl):
            for q in sh.get_parts(sh.union_all(shapes[sl]).intersection(p)):
                if isinstance(q,sh.Polygon) and q.area>254:ok.append((q,z))
    roof_details(scene,ok)
    scene.save(WORK/'plaza.npz')


if __name__ == '__main__':
    build()
