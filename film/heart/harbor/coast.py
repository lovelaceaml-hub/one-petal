"""Borough contours, stacked quay coping and park paths at harbor scale."""
import json
import numpy as np
import shapely as sh

from data import read_shape, coords
from mesh import (GRADE, LAND, ASPHALT, QUAY, STONE, STEEL, MASONRY, ROOF,
                  TREE, LAMP, BEACON, ACCENT, TAU, tris, walls, level, normal)


def ribbon(out,xy,z,width,m,rgb,k=0,glow=0):
    xy=np.asarray(xy)
    direction=normal(np.diff(xy,axis=0))
    n=np.stack([-direction[:,1],direction[:,0]],axis=1)
    t=normal(np.vstack([n[:1],n[:-1]+n[1:],n[-1:]]))
    t*=.5*width/np.maximum(.76,np.sum(t*np.vstack([n[:1],n]),axis=1))[:,None]
    left,right=level(xy+t,z),level(xy-t,z)
    quad=np.stack([right[:-1],right[1:],left[1:],left[:-1]],axis=1)
    out.add(tris(quad),m,rgb,k,glow)


def linear(path,step,offset=0.):
    points=np.asarray(path)
    run=np.diff(points,axis=0)
    length=np.linalg.norm(run,axis=1)
    chain=np.r_[0.,np.cumsum(length)]
    d=np.arange(step*.44+offset,chain[-1]-.4,step)
    i=np.maximum(0,np.searchsorted(chain,d)-1)
    t=normal(run[i])
    loc=points[i]+(d-chain[i])[:,None]*t
    side=np.stack([-t[:,1],t[:,0]],axis=1)
    return loc,side,np.arctan2(t[:,1],t[:,0])


def columns(out,xy,heights,base=GRADE,night=203,size=.52):
    if len(xy)==0:
        return
    out.boxes(xy,base-.18,heights,.13,.13,.21,STEEL,[48,55,57])
    out.boxes(xy,heights-.05,heights+.41,size,size,.12,LAMP,[255,185,106],0,night)
    out.boxes(xy,heights+.40,heights+.54,size*1.13,size*1.13,.12,STEEL,[56,58,53])


def quays(out,p):
    # Counterclockwise coastlines put the water to the right of the path.
    a=np.array(p.exterior.coords)
    mid=(a[1:]+a[:-1])*.5
    x,y=mid.T
    zone=(x<3680)&(y<3570)&(y>1110)
    if not np.any(zone):
        return
    out.add(walls(a,.22,1.49).reshape(-1,2,3,3)[zone],QUAY,[84,93,86])
    # Slightly projecting cap stones and a dark wet tideline.
    dirs=normal(np.diff(a,axis=0))
    exterior=np.stack([dirs[:,1],-dirs[:,0]],axis=1)
    rim=normal(np.vstack([exterior+np.roll(exterior,1,axis=0),exterior[:1]+exterior[-1:]]))
    for lo,hi,dx,c in ((.08,.79,.13,[50,69,63]),(2.63,2.94,.17,[174,165,151]),
                       (2.96,3.06,.22,[158,160,154])):
        out.add(walls(a+rim*dx,lo,hi).reshape(-1,2,3,3)[zone],QUAY,c)
    loc,n,angle=linear(a,5.9)
    x,y=loc.T
    keep=(x<3490)&(y<3260)&(y>1110)&(x>1800)
    if not keep.any():
        return
    loc,n,angle=[q[keep]for q in (loc,n,angle)]
    out.boxes(loc-n*.27,-.32,2.82,.47,.48,angle,STEEL,[57,56,51])
    # A scattering of bollards and edge markers gives the quay actual scale.
    q=loc[::3]+n[::3]*.56
    out.boxes(q,3.01,3.57,.42,.42,angle[::3],STEEL,[74,74,73])
    light=loc[1::6]+n[1::6]*1.83
    columns(out,light,6.48,night=213,size=.68)


def ground(out,data,work):
    islands=[]
    bounds=sh.box(-900,-4400,9400,11000)
    for key in (4,5):
        geometry=read_shape(data[key][0])
        for island in sh.get_parts(geometry):
            if not island.intersects(bounds):
                continue
            if island.contains(sh.Point(0.,0.)):
                p=np.array(sh.orient_polygons(island).exterior.coords,dtype='f4')
                np.save(work/'island.npy',p)
                continue
            for poly in sh.get_parts(island.intersection(bounds)):
                if not isinstance(poly,sh.Polygon) or poly.area<85:
                    continue
                # Clip at the far side of the shot only. Keep the jagged
                # promenade and boat basins in the foreground.
                p=sh.orient_polygons(poly.simplify(.35 if key==4 else .85))
                out.cap(p,GRADE,LAND,[96,100,100] if p.area>1.5e6 else [72,94,66])
                out.add(walls(p.exterior.coords,-2.5,GRADE),QUAY,[108,103,95])
                if key==4 and p.area>1.e6:
                    quays(out,p)
                islands.append(p)
    coast=sh.union_all(islands)
    sh.prepare(coast)
    return coast


# Shape the park lawns in the wedge between the ferry depot and the towers.
LAWNS=[
    [(2297,1605),(2309,1540),(2352,1470),(2446,1359),(2498,1324),
     (2556,1342),(2573,1432),(2551,1483),(2527,1596),
     (2535,1649),(2484,1696),(2406,1704),(2354,1689)],
    [(2142,1873),(2168,1901),(2199,1857),(2209,1790),(2255,1736),
     (2180,1726),(2162,1775)],
    [(2215,2116),(2227,2128),(2217,2196),(2203,2203),(2192,2138)],
    [(2289,2727),(2322,2734),(2332,2782),(2297,2791)],
    [(2340,2921),(2378,2930),(2380,2965),(2350,2964)],
    [(1956,-683),(2166,-608),(2319,-495),(2474,-248),(2356,-102),
     (2111,-160),(1801,-307),(1679,-517)],
]


def lawns(out,coast):
    green=[]
    for outline in LAWNS:
        q=sh.Polygon(outline).intersection(coast)
        out.cap(q,GRADE+.014,TREE,[71,104,60])
        green.extend(sh.get_parts(q))
    return green


def roads(out,data,coast):
    rng=np.random.default_rng(87390)
    rows=data[6]
    linework=sh.transform(sh.from_geojson([json.dumps(r['the_geom'])for r in rows]),coords)
    lamps=[]
    vehicles=[]
    for q,r in zip(linework,rows):
        kind=int(r['rw_type'])
        width={1:9.4,2:12.7,5:4.0,6:3.15,7:3.3,8:4.65,9:6.4,10:4.66,13:6.1}.get(kind)
        if width is None or q.length<2.:
            continue
        x,y=q.centroid.coords[0]
        if x>3910 or y>3820:
            continue
        path=kind in (5,6,7)
        pavement=[152,142,122] if path else [58,59,64]
        group=q if coast.covers(q) else coast.intersection(q)
        for road in sh.get_parts(group):
            if not isinstance(road,sh.LineString) or road.length<2.0:
                continue
            a=np.array(road.simplify(.29).coords)
            if len(a)<2:
                continue
            z=GRADE+.044+(kind%7)*.007
            ribbon(out,a,z,width,LAND if path else ASPHALT,pavement)
            close=x<3160 and y<3090
            if close:
                p,n,az=linear(a,rng.uniform(22.,34.))
                if len(p):
                    loc=p+n*(width*.5+.29)
                    lamps.extend(loc)
            if path or kind in (8,10):
                continue
            if close:
                uv=normal(np.gradient(a,axis=0))
                offset=np.stack([-uv[:,1],uv[:,0]],axis=1)*(width*.5-.4)
                for sign in (-1,1):
                    ribbon(out,a+offset*sign,z+.034,.16,STONE,[194,183,160])
            if road.length>24 and x<3410 and y<3310:
                p,n,az=linear(a,rng.uniform(23.,64.))
                if len(p):
                    sign=rng.choice([-1.,1.],len(p))
                    seats=p+n*(sign*width*.213)[:,None]
                    vehicles.extend(np.column_stack([seats,az+(sign>0)*np.pi]))
    a=np.asarray(lamps)
    if len(a):
        columns(out,a,9.18,night=177,size=.58)
    if len(vehicles):
        v=np.asarray(vehicles)
        p,t=v[:,:2],v[:,2]
        u=np.stack([np.cos(t),np.sin(t)],axis=1)
        n=np.stack([-u[:,1],u[:,0]],axis=1)
        palette=np.array([[167,164,151],[109,115,123],[53,56,61],[61,73,84],[119,99,87]])
        out.boxes(p,3.20,4.11,4.73,1.92,t,STEEL,palette[rng.integers(0,len(palette),len(p))])
        out.boxes(p-.27*u,4.,4.55,2.65,1.73,t,STEEL,[58,65,71])
        for sign in (-1.,1.):
            for side in (-1.,1.):
                q=p+u*(sign*2.35)+n*(.65*side)
                out.boxes(q,3.58,3.83,.20,.39,t,LAMP if sign>0 else BEACON,
                          [255,229,186] if sign>0 else [245,51,32],0,176 if sign>0 else 125)


def canopies(out,xy,size,rng):
    if not len(xy):
        return
    # Irregular, overlapping volumes with different crown heights. The
    # twisted facets catch broken highlights on the water side of the park.
    trunk=GRADE+size*.40
    out.boxes(xy,GRADE-.2,trunk+.8,.33,.33,.18,STONE,[77,66,56])
    palette=np.array([[44,79,43],[65,96,58],[63,92,51],[73,103,58],
                      [58,87,56],[81,105,55],[48,83,58]])
    centers=rng.uniform(0.,TAU,len(xy))
    for lobe in range(2):
        sides=6
        scale=size*(1.0 if lobe==0 else .81)
        direction=centers[:,None]+np.arange(sides)*TAU/sides
        spread=np.stack([np.cos(centers),np.sin(centers)],axis=-1)
        loc=xy+spread*size[:,None]*(-.064 if lobe==0 else .155)
        z=trunk if lobe==0 else trunk+.022*size
        domes=[]
        for height,radius in ((-.106,.11),(-.016,.275),(.31,.34),(.524,.21),(.601,.045)):
            angle=direction+height*2.37
            ri=radius*rng.uniform(.71,1.23,angle.shape)*scale[:,None]
            p=loc[:,None,:]+ri[:,:,None]*np.stack([np.cos(angle),np.sin(angle)],axis=-1)
            domes.append(level(p,z[:,None]+scale[:,None]*(height+rng.uniform(-.054,.054,angle.shape))))
        tops=palette[rng.integers(0,len(palette),len(xy))]
        for j,(a,b)in enumerate(zip(domes,domes[1:])):
            panels=np.stack([a,np.roll(a,-1,axis=1),np.roll(b,-1,axis=1),b],axis=2)
            c=np.repeat(tops,2*sides,axis=0)*(.65+j*.155)*rng.uniform(.84,1.16,(len(xy)*2*sides,1))
            out.add(tris(panels),TREE,c)


def trees(out,data,areas,lawn):
    rng=np.random.default_rng(918273)
    trees=np.asarray([[float(q['longitude']),float(q['latitude']),int(q['tree_dbh'])]
                      for q in data[7]])
    xy=coords(trees[:,:2])
    x,y=xy.T
    keep=(x<3600)&(y<3160)
    heights=np.clip(5.5+.43*trees[keep,2],6.0,18.)
    sites=xy[keep]
    # Keep the harbor and sidewalk in front of each park visibly open.
    patches=[]
    for area in lawn:
        if area.area<1.:
            continue
        b=area.bounds
        candidates=rng.uniform(b[:2],b[2:],(int(area.area/94),2))
        patches.extend(candidates[sh.contains_xy(area,*candidates.T)])
    extra=np.vstack([np.array(patches),rng.uniform([2430,2150],[2478,2220],(9,2))])
    sites=np.vstack([sites,extra])
    heights=np.r_[heights,rng.uniform(7.2,15.4,len(extra))]
    index=sh.STRtree(areas)
    hits=index.query(sh.points(sites),predicate='within')[0]
    mask=np.ones(len(sites),bool)
    mask[hits]=False
    for i in range(0,len(sites),300):
        part=np.arange(i,min(i+300,len(sites)))
        good=part[mask[part]]
        canopies(out,sites[good],heights[good],rng)
