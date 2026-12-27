"""Build the remaining lots from city outlines, roof heights and building age."""
import json
import numpy as np
import shapely as sh
from shapely import affinity

from data import coords
from mesh import (GRADE, GLASS, BRICK, MASONRY, ROOF, BEACON, STEEL, ACCENT,
                  normal, color, facade, walls, level, triangulate)

KEYS={1:1000,2:5500,3:7500,8:8600,9:9000}
PALETTE={
    BRICK:np.array([[161,101,79],[159,109,82],[128,81,68],[149,88,73],
                    [126,92,81],[150,122,104],[99,86,83],[123,93,79]]),
    MASONRY:np.array([[165,154,142],[153,140,117],[175,160,138],[194,170,141],
                      [157,143,132],[124,115,112],[134,118,106],[191,180,157]]),
    GLASS:np.array([[64,98,121],[56,76,104],[84,113,130],[73,91,105],
                    [72,93,99],[83,100,117],[100,131,148],[61,77,89]])
}


def footprints(data):
    # The filters overlap at the survey boundaries. Deduplicate against
    # earlier districts, keeping the detailed central district first.
    seen=set()
    for district in (1,2,3,8,9):
        rows=data[district]
        geom=sh.from_geojson([json.dumps(r['the_geom'])for r in rows])
        geom=sh.transform(geom,coords)
        p,back=sh.get_parts(geom,return_index=True)
        areas=sh.area(p)
        centers=sh.get_coordinates(sh.centroid(p))
        floors=np.array([float(r.get('height_roof')or 0.)*.3048 for r in rows])[back]
        years=np.array([int(r.get('construction_year')or 0) for r in rows])[back]
        codes=np.array([int(r.get('feature_code')or 0) for r in rows])[back]
        x,y=centers.T
        good=(areas>10.)&(x*x+y*y>510.**2)&(floors>2.5)
        if district==9:
            # Distant Brooklyn row houses merge into their blocks. Retain
            # the actual shore warehouses and taller background roofline.
            good&=(areas>390.)|(floors>17.)|((x<3680.)&(areas>72.))
        if district==2:
            good&=(floors>82.)|(y<6480.)|(areas>1200.)
        good&=~np.isin(codes,[1000,1003,1004,1006])
        detail={1:.59,2:2.7,3:2.6,8:1.2,9:1.75}[district]
        simple=sh.orient_polygons(sh.simplify(p[good],detail))
        for q,idx in zip(simple,np.where(good)[0]):
            key=(round(x[idx]),round(y[idx]),round(floors[idx]))
            if key in seen or q.is_empty:
                continue
            seen.add(key)
            if not q.is_valid:
                q=sh.make_valid(q)
                q=max(sh.get_parts(q),key=lambda a:a.area)
            if not isinstance(q,sh.Polygon) or q.area<15.:
                continue
            fac=KEYS[district]+int(back[idx])
            yield fac,district,q,x[idx],y[idx],floors[idx],int(years[idx])


def overlapped(p,nearby,index):
    for i in index.query(p):
        a=nearby[i]
        if p.intersection(a).area>.24*min(p.area,3.*a.area):
            return True
    return False


def style(rng,year,h):
    p=rng.random()
    modern=year>1960 or (year==0 and h>121)
    if modern and p<(.83 if h>100 else .39):
        mat=GLASS
    elif p<.69 and year<1946 and h<60:
        mat=BRICK
    else:
        mat=MASONRY
    palette=PALETTE[mat]
    rgb=palette[rng.integers(0,len(palette))]*rng.uniform(.86,1.10)
    fill=int(rng.uniform(80,157))if mat==GLASS else int(rng.uniform(63,152))
    scale=(rng.uniform(1.68,2.51) if mat==GLASS else rng.uniform(2.2,3.43),
           h/max(1,round(h/rng.uniform(3.19,4.07))))
    return mat,rgb,fill,scale


def lowrise(out,p,k,h,settings,roof):
    # The irregular footprints supply the street wall. Keep large courtyards.
    m,rgb,fill,scale=settings
    q=walls(np.asarray(p.exterior.coords),GRADE-.14,GRADE+h)
    if len(p.interiors):
        q=np.concatenate([q]+[walls(np.asarray(r.coords),GRADE-.14,GRADE+h)
                              for r in p.interiors if sh.Polygon(r).area>26.])
    uv=facade(q,p.centroid.coords[0],*scale)
    out.add(q,m,rgb,k,fill,uv)
    out.cap(p,GRADE+h,ROOF,roof,k)


def steps(out,p,k,h,settings,roof,rng):
    # Step the upper mass in on older stone towers while retaining its
    # recorded street perimeter. Small setbacks follow the original roof.
    m,rgb,fill,scale=settings
    floor=scale[1]
    z=GRADE-.14
    levels=([.43,.82,.95] if m!=GLASS else [.26,.92]) if h>98. else [.67]
    factors=[min(h,round(h*f/floor)*floor)for f in levels]+[h]
    for i,H in enumerate(factors):
        if H+GRADE-z<.02:
            continue
        out.block(p,z,GRADE+H,m,rgb,k,fill,scale,top=roof)
        z=GRADE+H
        # Coarse masonry cap and slight projecting granite ledge.
        if m!=GLASS or i==len(factors)-1:
            a=np.asarray(p.exterior.coords)
            center=np.array(p.centroid.coords[0])
            outline=center+(a-center)*1.014
            out.add(walls(outline,z-.59,z+.19),STEEL if m==GLASS else ROOF,
                    rgb*(.87 if i==0 else 1.08),k)
        fac=rng.uniform(.81,.94) if m!=GLASS else rng.uniform(.88,.967)
        p=affinity.scale(p,fac,fac,origin='centroid')
    return p


def plant(out,buildings):
    if not buildings:
        return
    a=np.array(buildings)
    x,y,z,w,d,angles,heights,cols,k=a.T
    colors=[cols,cols*.99,cols*1.02]
    out.boxes(np.c_[x,y],z-.22,z+heights,w,d,angles,ROOF,
              np.stack(colors,axis=1),k.astype('u2'))
    # A dark fan well, a steel edge and occasional rooftop screen.
    large=(w>4.)&(d>3.)
    if np.any(large):
        top=z+heights
        out.boxes(np.c_[x,y][large],top[large]-.1,top[large]+.16,
                  w[large]*.76,d[large]*.78,angles[large],STEEL,[67,71,76],
                  k[large].astype('u2'))


def infill(out,data,areas):
    index=sh.STRtree(areas)
    plant_rows=[]
    lamps=[]
    occupied=[]
    labels=[]
    for k,district,p,x,y,h,year in footprints(data):
        if 2200<x<3550 and 1200<y<3060 and overlapped(p,areas,index):
            continue
        # This survey polygon includes a glazed, barrel-vaulted atrium.
        # Its roof field is shared with a high-rise next door.
        if 2420<x<2520 and 2610<y<2670 and h>180:
            continue
        if 2300<x<2415 and 2505<y<2700 and h>90:
            continue
        if district==1 and 2550<x<2730 and 2340<y<2600 and h>300:
            continue
        rng=np.random.default_rng(92001+k)
        style0=style(rng,year,h)
        roof=np.array([113.,114.,116.])*rng.uniform(.55,1.17)
        if district in (1,8):
            occupied.append(p)
        if h>45 or district==8:
            labels.append((k,x,y,h+GRADE))
        detailed=(district==1 and x<3400 and y<3150 and h>34.) or h>193.
        if detailed:
            final=steps(out,p,k,h,style0,roof,rng)
        else:
            lowrise(out,p,k,h,style0,roof)
            final=p
        if h>118.:
            pt=final.representative_point()
            lamps.append([pt.x,pt.y,GRADE+h,k])
        if district==1 and h>12 and x<3640 and y<3210 and p.area>104:
            center=final.representative_point()
            free=min(float(final.exterior.distance(center)),9.)
            if free>1.6:
                roofline=np.diff(np.array(final.exterior.coords),axis=0)
                q=roofline[np.argmax(np.sum(roofline**2,axis=1))]
                a=np.arctan2(q[1],q[0])
                plant_rows.append([center.x,center.y,h+GRADE,free*1.32,free*.84,a,
                                   rng.uniform(.85,2.37),rng.uniform(85,149),k])
    plant(out,plant_rows)
    if lamps:
        b=np.array(lamps)
        out.boxes(b[:,:2],b[:,2],b[:,2]+.62,.60,.60,0.,BEACON,
                  [254,65,39],b[:,3].astype('u2'),183)
    return occupied,labels
