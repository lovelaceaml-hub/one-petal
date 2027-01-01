"""Build the waterfront insert and export its evaluated Blender triangles.

Blender is the editable geometry stage. Render the resulting surfaces, the
approved city and Liberty at one shutter time through the same Embree BVH.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys
import zipfile

import bpy
from mathutils import Matrix
import numpy as np
import shapely as sh

HEART = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HEART/'harbor'))
from mesh import (Mesh, GRADE, LAND, QUAY, STONE, STEEL, GLASS, BRICK, MASONRY,
                  ROOF, TREE, LAMP, BEACON, ACCENT, level, tris, walls, normal)
from waterfront import tubes, basis
from coast import canopies, linear, ribbon
from heart.west.harbor import lens
from heart.measures import axes

W = Path(os.environ['ONE_PETAL_WORK'])
OUT = W / 'nyc'
SOURCE_HASH = '36f61e268edaaef54284af4b7504909ae9203d1e62dec7e498fd5405e879369e'
Z = np.array([0., 0., 1.])
WN = np.array([-.9594715, .2818057, 0.])
WR = np.array([-.2818057, -.9594715, 0.])
WC = np.array([2432.10, 2589.05, 130.24]) + WR*.276
WARM, COOL, DARK = [255,199,135], [198,226,249], [49,57,68]
FERRY, DOCK, ROOFS, STERN, ATRIUM, GLASSHOUSE, PARK = range(601,608)
METAL, TUBE, EDGE, LANTERN, SIDING, TRIM, GLASS_LIP = range(14,21)


def get_data():
    with zipfile.ZipFile(OUT/'survey.zip') as z:
        raw = z.read('shapes.json')
    if hashlib.sha256(raw).hexdigest() != SOURCE_HASH:
        raise ValueError('Restore the approved shore extract or inspect changed tile data first')
    return [(x,y,kind,lo,hi,sh.from_wkb(wkb)) for x,y,records in json.loads(raw)
            for kind,lo,hi,wkb in records]


def rods(out, lines, radius, kind=STEEL, color=DARK, code=0, glow=0, sides=5):
    tubes(out, np.asarray(lines), radius, kind, color, code, glow, sides)


def spans(q):
    return np.stack((q[:-1],q[1:]),axis=1)


def slopes(out, path, z, radius, kind, color, k, glow=0):
    rods(out,spans(level(path,z)),radius,kind,color,k,glow)


def survey_shore(geo):
    """Rejoin clipped OpenMapTiles shapes in the original camera coordinates."""
    shore, city, structures = Mesh(), Mesh(), Mesh()
    rng = np.random.default_rng(943815)
    west = [(kind,low,high,q) for x,y,kind,low,high,q in geo if x<4823]
    water = sh.union_all([q for kind,_,_,q in west if kind=='water'],grid_size=.02)
    sea = sh.box(-5200,-820,1430,6140)
    # The two smaller eastern islands already have dedicated models in West.
    # Do not draw either again. A few very small tile-edge remnants are ignored.
    land = [p.simplify(.92) for p in sh.get_parts(sea.difference(water))
            if p.area>3500 and p.bounds[0]<-620]
    for polygon in land:
        shore.block(polygon,-1.1,3.,QUAY,[83,79,73],801,top=[68,81,62])
        boundary = sh.get_coordinates(polygon.exterior)
        loc,n,az = linear(boundary,21.7)
        x,y = loc.T
        keep = (x>-2050)&(x<1200)&(y>-330)&(y<4800)
        loc,az = loc[keep],az[keep]
        use = rng.random(len(loc))<.72
        loc,az = loc[use],az[use]
        if len(loc):
            height = rng.uniform(5.4,8.5,len(loc))
            shore.boxes(loc,2.92,height,.165,.165,az,STEEL,DARK,801)
            shore.boxes(loc,height,height+.47,.54,.55,az,LAMP,WARM,801,
                        rng.integers(120,232,len(loc)))
    # Group by elevation before union so the source tile buffers do not
    # cause coincident surfaces in the center of a tower.
    landmask=sh.union_all(land)
    sh.prepare(landmask)
    blocks = {}
    for kind,lo,hi,q in west:
        if kind=='building' and hi>lo:
            blocks.setdefault((lo,hi),[]).append(q)
    batches = []
    for (lo,hi),polys in sorted(blocks.items()):
        joined = sh.union_all(polys,grid_size=.05)
        for part in sh.get_parts(joined):
            if part.area<75 or not isinstance(part,sh.Polygon):
                continue
            x,y = part.centroid.coords[0]
            if x<-4880 or x>1280 or y>6080 or y<-600 or x*x+y*y<420**2:
                continue
            if (x-330)**2+(y-1040)**2 < 348**2:
                continue
            # The source also classifies floating roofs and moored buildings
            # as occupied blocks. Do not extrude anything over open water.
            if not landmask.intersects(part) or (part.area<170 and hi<20 and x<-2350):
                continue
            batches.append((part.simplify(.35 if hi>70 else 1.13),lo,hi))
    for j,(shape,lo,hi) in enumerate(batches,10000):
        if shape.area>8e4 and hi<15:
            shape=shape.simplify(3.2)
        x,y = shape.centroid.coords[0]
        base,top = 3.+lo,3.+hi
        mat = GLASS if hi>90 else MASONRY if hi>26 else BRICK
        rgb = np.array([95,119,143] if mat==GLASS else [143,115,97])*rng.uniform(.76,1.15)
        grid = rng.uniform(1.75,2.50),hi/max(1.,round(hi/rng.uniform(3.21,3.94)))
        city.block(shape,base-.11,top,mat,rgb,j,rng.integers(84,173),grid)
        if hi<28 or shape.length>890:
            continue
        outline = sh.get_coordinates(shape.exterior)
        if hi>85:
            slopes(city,outline,top+.49,.42,STEEL,[115,120,132],j)
            ledge = shape.buffer(-rng.uniform(2.1,4.6),join_style='mitre')
            for r in sh.get_parts(ledge):
                if r.area>85:
                    city.block(r,top-.05,top+.82,ROOF,[87,102,120],j)
                    # Recessed service decks, stacked rooftop screens, roof rails.
                    inner = r.buffer(-3.6,join_style='mitre')
                    for box in sh.get_parts(inner):
                        if box.area<94 or not isinstance(box,sh.Polygon):
                            continue
                        roof = top + rng.uniform(2.6,5.6)
                        city.block(box,top+.61,roof,STEEL,[77,96,118],j)
                        line = sh.get_coordinates(box.exterior)
                        slopes(city,line,roof-.28,.24,EDGE,[216,175,133],j,91)
                        xy = sh.get_coordinates(box.representative_point())[0]
                        city.boxes(xy,roof-.05,roof+1.32,4.8,3.6,rng.uniform(0.,1.2),
                                   STEEL,[125,132,137],j)
                        if hi>161:
                            rods(city,[[np.r_[xy,roof+1.],np.r_[xy,roof+6.6]]],.18,STEEL,DARK,j)
                            city.boxes(xy,roof+6.3,roof+7.1,.74,.74,0.,BEACON,[225,68,41],j,157)
            # Pace the illuminated vertical profiles to the long edges of the
            # footprint rather than adding equal-size cubes to every roof.
            step = outline[1:]-outline[:-1]
            for i in np.flatnonzero(np.linalg.norm(step,axis=1)>22):
                run = np.linalg.norm(step[i])
                vec = step[i]/run
                normal2 = np.array([vec[1],-vec[0]])*(1 if shape.exterior.is_ccw else -1)
                face = outline[i]+.22*normal2
                sectors = np.linspace(.49,run-.49,1+max(2,round(run/rng.uniform(4.4,7.3))))
                roots = face+sectors[:,None]*vec
                bottom = max(base+2.,.11*hi)
                rods(city,np.stack([level(roots,bottom),level(roots,top-.2)],1),.223,
                     STEEL,[135,146,163],j)
                if hi>154 and i%2==0:
                    rods(city,[[np.r_[roots[0],bottom],np.r_[roots[0],top-.21]]],.129,
                         EDGE,[173,213,224],j,88)
            for h in np.arange(top-10.,max(base,top-27.),-6.1):
                slopes(city,outline,h,.24,STEEL,[139,142,144],j)
            if hi>118:
                for k in np.unique((np.argmin(outline[:,0]),np.argmax(outline[:,0]))):
                    city.boxes(outline[k],top+.4,top+1.1,.66,.68,.2,BEACON,[247,61,39],j,174)
        # Setback lights along the mapped face of the waterfront's high towers.
        if hi>210 or (hi>120 and rng.random()<.34):
            slopes(city,outline,top-.24,.20,EDGE,[212,219,237],j,139)
    # Narrow elevated structures follow the recorded paths. Height and
    # lighting are design estimates for distant silhouettes.
    for kind,lo,hi,q in west:
        if kind not in ('pier','bridge','wood'):
            continue
        for p in sh.get_parts(q):
            if p.length < 12:
                continue
            x,y = p.centroid.coords[0]
            if x<-4690 or y<-595 or y>5990 or x>1260:
                continue
            if (x-330)**2+(y-1040)**2 < 348**2 or x*x+y*y<446**2:
                continue
            if kind=='wood' and p.area>670 and x>-2800:
                pts,_,_ = linear(sh.get_coordinates(p.exterior),12.4)
                if len(pts):
                    canopies(shore, pts, rng.uniform(6.,17.,len(pts)),rng)
            elif kind=='bridge' and isinstance(p,sh.LineString) and p.length>70:
                path = sh.get_coordinates(p.simplify(.8))
                z = 13.8
                rods(structures,spans(level(path,z)),1.47,STEEL,[81,91,98],803,0,5)
                loc,s,az = linear(path,37.7)
                structures.boxes(loc,.1,z,2.4,4.4,az,STONE,[143,134,122],803)
                structures.boxes(loc,z,z+3.8,.25,.25,az,STEEL,DARK,803)
                structures.boxes(loc,z+3.8,z+4.42,.73,.73,az,LAMP,WARM,803,173)
            elif kind=='pier' and x>-2580:
                if isinstance(p,sh.LineString):
                    p = p.buffer(1.56,cap_style='flat')
                if isinstance(p,sh.Polygon) and p.area>15:
                    deck = p.simplify(.34)
                    structures.block(deck,.48,2.33,QUAY,[105,99,78],802)
                    pts,d,az = linear(sh.get_coordinates(deck.exterior),10.8)
                    structures.boxes(pts,-.47,2.68,.59,.53,az,STEEL,[73,71,64],802)
                    if len(pts)>2:
                        structures.boxes(pts[::4],2.67,3.21,.45,.51,az[::4],LAMP,WARM,802,151)
    service_bridge(structures)
    park_paths(shore,west,landmask,batches)
    return shore,city,structures


def service_bridge(out):
    # Registered endpoints of the service crossing. It is one low deck on
    # light pile bents, distinct from the distant industrial overpasses.
    p = np.array([[-53.0,1478.],[281.,1233.]])
    d = normal(p[1]-p[0])
    side = np.array([-d[1],d[0]])
    path = np.linspace(p[0],p[1],18)
    z = 3.06+1.94*np.sin(np.linspace(0,np.pi,len(path)))
    for sign in (-1.,1.):
        line = path+side*sign*3.69
        a,b = level(line,z-.74), level(line,z)
        out.add(tris(np.stack([a[:-1],a[1:],b[1:],b[:-1]],1)),STEEL,[105,102,89],804)
        rods(out,spans(b+Z),.09,METAL,[151,145,136],804)
        posts = b[1:-1]
        rods(out,np.stack([posts,posts+Z],1),.095,METAL,[151,145,136],804)
        pile = path[1:-1]+side*sign*2.86
        rods(out,np.stack([level(pile,-.52),level(pile,z[1:-1]-.32)],1),.42,STEEL,DARK,804)
        for x in posts[2::4]:
            rods(out,[[x+Z,x+Z*1.49]],.184,LAMP,WARM,804,122)
    a,b = level(path-side*3.69,z),level(path+side*3.69,z)
    out.add(tris(np.stack([a[:-1],a[1:],b[1:],b[:-1]],1)),QUAY,[137,133,124],804)


def park_paths(out,west,land,batches):
    # The paths and lawns follow the open survey. Canopy density is an
    # estimate from the aerial views. Keep the wide river lawns open.
    rng = np.random.default_rng(7763712)
    park = land.intersection(sh.box(-1930.,214.,926.,2220.))
    lawns = sh.union_all([p for kind,_,_,p in west if kind=='grass']).intersection(park)
    for p in sh.get_parts(lawns):
        if p.area>180 and isinstance(p,sh.Polygon):
            out.cap(p.simplify(.9),3.033,LAND,[66,100,57],805)
    avoid = sh.union_all([p for p,_,_ in batches if park.intersects(p)]).buffer(4.7)
    trees = park.buffer(-11.).difference(avoid)
    sh.prepare(trees)
    for kind,_,_,q in west:
        if kind not in ('park_path','park_road') or not q.intersects(park):
            continue
        for line in sh.get_parts(q.intersection(park)):
            if not isinstance(line,sh.LineString) or line.length<22.:
                continue
            pts = sh.get_coordinates(line.simplify(.6))
            road = kind=='park_road'
            ribbon(out,pts,3.077 if road else 3.06,5.82 if road else 2.42,
                   QUAY,[111,106,101] if road else [157,146,133],805)
            loc,n,_ = linear(pts,19.36 if road else 25.73)
            if not len(loc):
                continue
            edges = loc+n*rng.choice([-7.8,7.8],(len(loc),1))+rng.uniform(-2.7,2.7,loc.shape)
            keep = sh.contains_xy(trees,*edges.T)&(rng.random(len(edges))<(.76 if road else .44))
            if keep.any():
                canopies(out,edges[keep],rng.uniform(8.6,16.9,keep.sum()),rng)
    # Dense stand along the western inland edge, irregular silhouette.
    boundary = sh.get_coordinates(sh.get_parts(park)[np.argmax(sh.area(sh.get_parts(park)))].exterior)
    pts,n,_ = linear(boundary,12.1)
    for side in [24.,38.,64.]:
        q = pts+n*side*np.where(sh.contains_xy(park,*(pts+n*side).T)[:,None],1.,-1.)
        q += rng.uniform(-6.,6.,q.shape)
        keep = sh.contains_xy(trees,*q.T)&(q[:,0]<-170)&(rng.random(len(q))<.64)
        if keep.any():
            canopies(out,q[keep],rng.uniform(9.4,19.5,keep.sum()),rng)


def terminal(data):
    """Peaked four-sided fabric sails over the recorded landing outline."""
    out = Mesh()
    # Select the mapped pier footprint by location instead of tile line order.
    hit = sh.Point(2258,2855)
    deck = next(p for i,j,k,a,b,g in data if k=='pier' for p in sh.get_parts(g)
                if isinstance(p,sh.Polygon) and p.contains(hit))
    out.block(deck,-.63,1.88,QUAY,[117,126,131],FERRY)
    out.block(deck.buffer(.13,join_style='mitre'),1.8,2.22,STONE,[209,207,193],FERRY)
    origin = np.array([2258.,2859.])
    U,V = basis(-.154)
    def pos(u,v,z):
        u,v,z = np.broadcast_arrays(u,v,z)
        return level(origin+u[...,None]*U+v[...,None]*V,z)
    # The outer corners turn upward. Interpolating each diagonal saddle
    # in three dimensions produces the tensioned fabric silhouette.
    for i,u0 in enumerate([-23.,-.5]):
        for j,v0 in enumerate([-24.,-7.9,8.2]):
            corners = [pos(u0+du,v0+dv,8.6+2.7*((i+j+a)%2))
                       for a,(du,dv) in enumerate([(0,0),(22.5,0),(22.5,16.1),(0,16.1)])]
            def fabric(u,v):
                return ((1-u)*(1-v)*corners[0]+u*(1-v)*corners[1]+
                        u*v*corners[2]+(1-u)*v*corners[3]-
                        Z*(1.15*(u-u*u)+.68*(v-v*v)))
            q = np.array([[fabric(u,v)for v in np.linspace(0,1,9)]for u in np.linspace(0,1,10)])
            out.add(tris(np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]],2)),
                    SIDING,[211,228,237],FERRY,133)
            for edge in [q[0],q[-1],q[:,0],q[:,-1]]:
                rods(out,spans(edge),.135,METAL,[165,177,181],FERRY)
            rods(out,[[fabric(0,.47)-.19*Z,fabric(1,.47)-.19*Z]],.087,TUBE,COOL,FERRY,202)
            for lane in [.15,.85]:
                p = pos(u0+22.5*lane,v0+8.05,2.2)
                crown = fabric(lane,.5)
                rods(out,[[p,crown],[p+Z*3.4,fabric(lane,.08)],
                          [p+Z*3.4,fabric(lane,.91)]],.17,METAL,[183,181,171],FERRY)
    # Glazed boarding enclosure with transoms, fenders and paired ramps.
    for u in [-15.5,13.4]:
        out.boxes(pos(u,0,0)[:2],2.22,5.43,.145,43.,-.154,GLASS_LIP,COOL,FERRY,136)
        for k in [2.48,4.95,5.58]:
            rods(out,[(pos(u,-21.5,k),pos(u,21.5,k))],.09,METAL,DARK,FERRY)
        for v in np.arange(-21.,21.,2.62):
            rods(out,[(pos(u,v,2.2),pos(u,v,5.6))],.068,METAL,DARK,FERRY)
    for v in [-19.5,19.5]:
        for u in [-24,-22.2,-20.4,-18.6,-16.8]:
            p = pos(u,v,3.95)
            rods(out,[(p-4.52*Z,p)],.49,STEEL,[39,42,48],FERRY,0,8)
            rods(out,[(p,p+Z*.32)],.51,STONE,[229,218,192],FERRY)
        rods(out,[(pos(-21,v,3.8),pos(-21,v,4.3))],.27,LAMP,WARM,FERRY,177)
    for sign in [-1.,1.]:
        y = sign*13.7
        path = np.stack([pos(17,y,2.30),pos(42,y,3.33)])
        for side in [-1.,1.]:
            off = pos(0,2.64*side,0)-pos(0,0,0)
            for height in [0.,1.14,3.5]:
                rods(out,[path+off+Z*height],.145,METAL,[170,181,178],FERRY)
            pts = np.linspace(path[0]+off,path[1]+off,10)
            rods(out,np.stack((pts,pts+Z*3.52),axis=1),.12,METAL,DARK,FERRY)
            rods(out,np.stack((pts[:-1],pts[1:]+Z*3.44),axis=1),.085,METAL,COOL,FERRY)
        for h,mat in [[.02,STONE],[3.5,GLASS_LIP]]:
            q = np.array([path[0]-off,path[1]-off,path[1]+off,path[0]+off])+Z*h
            out.add(tris(q),mat,COOL,FERRY,128)
    return out


def north_cove():
    out = Mesh()
    # Preserve the previous boat length and position draw order. Only some
    # vessels carry rigging. The remainder retain their motor-yacht profile.
    rng = np.random.default_rng(5084)
    boats = []
    for bank in (-1,1):
        u,v = basis(-.198)
        origin = np.array([2278.,2561.]) if bank<0 else np.array([2287.,2697.])
        d = -v*bank
        for k in range(3):
            root = origin+u*(4.+k*27.)+d*3.
            for j in range(4):
                pos = root+d*(8.+j*9.4)
                if rng.random()<.89:
                    length = rng.uniform(10.2,17.8)
                    site = pos+u*(2.3+.5*length)+d*2.57
                    boats.append([*site,-.198+np.pi*(j%2)+rng.uniform(-.03,.03),length])
    boats.extend([[2254.1,2603.,1.414,25.4],[2249.,2570.,1.46,21.2],
                  [2260.,2664.,1.43,28.7],[2339.,2609.,1.27,16.4],[2360.,2658.,1.33,23.4]])
    for i,(x,y,a,length) in enumerate(boats):
        if i%3==1:
            continue
        u,v = basis(a)
        h = length*rng.uniform(1.05,1.35)
        def point(r,s,z):
            return np.r_[np.array([x,y])+u*r*length+v*s*length,z]
        foot,tip = point(.085,0,1.41),point(.085,0,h)
        rods(out,[[foot,tip]],.090,METAL,[219,215,201],DOCK,0,8)
        lines = [[point(r,s,1.6),tip] for r,s in [(-.43,0),(.47,0),(0,-.13),(0,.13)]]
        rods(out,lines,.024,METAL,[168,179,181],DOCK)
        for f in [.55,.81]:
            rods(out,[[point(.085,-.083,h*f),point(.085,.083,h*f)]],
                 .037,METAL,[170,178,186],DOCK)
        rods(out,[[point(-.33,0,3.24),point(.085,0,3.38)]],.145,STEEL,[179,185,188],DOCK)
        if i%4==0:
            rods(out,[[tip,tip+.25*Z]],.115,LAMP,[242,227,203],DOCK,220)
    # Recessed radiating ribs of the winter garden above the curved bay.
    u,v = basis(-.389)
    def ring(r,x):
        theta = np.linspace(0,np.pi,41)
        return level([2438.2,2653.8]+u*x+v*(r*np.cos(theta))[:,None],
                     21.95+r*np.sin(theta))
    for r in [3.5,6.8,10.3,13.7,16.18]:
        rods(out,spans(ring(r,-2.22)),.111,METAL,[126,135,139],ATRIUM)
    for j in range(1,41,2):
        rods(out,[[ring(3.5,-2.26)[j],ring(16.3,-2.26)[j]]],
             .073,METAL,[122,133,147],ATRIUM)
    for d in [-2.4,1.9,10.,18.,26.,34.,42.]:
        rods(out,spans(ring(16.38,d)),.064,EDGE,[191,221,238],ATRIUM,82)
    for sign in [-1.,1.]:
        start = np.array([2438.2,2653.8])+v*(sign*22.5)-u*2.48
        for z in [5.18,9.24,19.6]:
            slopes(out,np.stack([start-v*7.,start+v*7.]),z,.154,EDGE,WARM,ATRIUM,162)
    return out


def slice_outline(model,code,z):
    """Take a horizontal section through real tower triangles at the given level."""
    take = (model['id']==code)&(model['m']!=BEACON)
    a,b,c = model['v'][model['f'][take]].transpose(1,0,2)
    u,v = np.vstack([a,b,c]),np.vstack([b,c,a])
    keep = (u[:,2]>=z)!=(v[:,2]>=z)
    u,v = u[keep],v[keep]
    pts = u+(v-u)*((z-u[:,2])/(v[:,2]-u[:,2]))[:,None]
    return sh.convex_hull(sh.multipoints(pts[:,:2])).simplify(.25)


def crowns(model):
    out = Mesh()
    # Follow the convex envelope at the fascias. Do not bridge setbacks
    # between sections. The curved wall has a thin, continuous crown.
    for code,z in [(101,229.3),(27,197.8),(106,181.2),(109,161.0),(112,148.4)]:
        ring = slice_outline(model,code,z)
        rim = sh.get_coordinates(ring.buffer(.36,join_style='mitre').exterior)
        slopes(out,rim,z+.65,.22,EDGE,[248,222,186] if code==101 else COOL,code,
               237 if code==101 else 136)
        for lift,rad in [(-.34,.35),(1.02,.21)]:
            slopes(out,rim,z+lift,rad,METAL,[176,171,157],code)
        if code==101:
            rim = sh.get_coordinates(slice_outline(model,101,150.).buffer(.5).simplify(.18).exterior)
            for h in np.arange(48.,209.,3.80):
                slopes(out,rim,h,.14,METAL,[148,150,147],code)
    # One World Trade Center has triangular facets, each leg tapering
    # independently. Connect the aligned 8-vertex cross sections by bearing.
    def corners(z):
        ring = slice_outline(model,28,z).simplify(.8)
        v = sh.get_coordinates(ring)[:-1]
        a = np.arctan2(*(v-v.mean(0)).T[::-1])
        if len(v)!=8:
            raise RuntimeError('Unexpected WTC profile')
        return level(v[np.argsort(a)],z)
    a,b = corners(83.),corners(412.)
    # Matching the middle section disambiguates paired corners.
    mid = corners(255.)
    score = lambda k: np.linalg.norm((a*(157./329.)+np.roll(b,k,0)*(172./329.))[:,:2]-mid[:,:2])
    b = np.roll(b,min(range(-1,2),key=score),axis=0)
    along = np.stack((a,b),axis=1)
    rods(out,along,.253,METAL,[174,187,192],28)
    for z in [386.5,399.,414.2,421.4,431.6]:
        shape = slice_outline(model,28,z)
        rim = sh.get_coordinates(shape.buffer(.27,join_style='mitre').exterior)
        slopes(out,rim,z,.24,EDGE,COOL,28,177 if z<417 else 82)
    # Luminous terraces on the two glass towers. Keep the radio decks dark.
    for code,levels in [(25,[218.98,223.1,299.56]),(26,[222.9,280.9,292.2])]:
        for z in levels:
            ring = slice_outline(model,code,z)
            rim = sh.get_coordinates(ring.buffer(.17,join_style='mitre').exterior)
            slopes(out,rim,z,.19,EDGE,[226,211,185],code,132)
    return out


def mullions():
    """Profiles and sill returns on the real target wall of tower 106."""
    out = Mesh()
    def at(u,n,z):
        return WC+WR*u+WN*n+Z*z
    # The pane center is fixed by West. Never carry a web through the center.
    for j in range(-13,13):
        x = (j+.5)*2.27
        for n,radius,mat,rgb in [(.135,.077,METAL,[111,112,106]),
                                  (.209,.027,TRIM,[185,166,144])]:
            rods(out,[[at(x,n,-28.2),at(x,n,30.67)]],radius,mat,rgb,GLASSHOUSE,0,8)
        for i in range(-7,8):
            z = (i+.5)*3.8+.06
            for dz in [-.14,.14]:
                rods(out,[[at(x,.188,z+dz),at(x,.225,z+dz)]],
                     .041,METAL,[167,157,135],GLASSHOUSE,0,8)
    for i in range(-7,8):
        z = (i+.5)*3.8+.06
        for dz in [-.204,.204]:
            rods(out,[[at(-30.25,.138,z+dz),at(29.78,.138,z+dz)]],
                 .035,TRIM,[165,161,156],GLASSHOUSE,0,8)
    return out


def mesh_fields(batch):
    batch.flush()
    fields = {k:np.ascontiguousarray(np.concatenate(v))for k,v in
              zip('v f n m rgb id uv glow'.split(),zip(*batch.parts))}
    batch.parts.clear()
    return fields


def attribute(mesh,name,values,domain='FACE',kind='INT'):
    dtype = np.float32 if kind.startswith('FLOAT') else np.int32
    values = np.ascontiguousarray(values,dtype)
    field = mesh.attributes.new(name,kind,domain)
    field.data.foreach_set('vector' if kind=='FLOAT_VECTOR' else 'value',values.ravel())


def read(mesh,name,width=1,dtype=np.int32):
    field = mesh.attributes[name]
    buf = np.empty((len(field.data),width),dtype)
    field.data.foreach_get('vector' if width==3 else 'value',buf.ravel())
    return buf if width>1 else buf.ravel()


def create(name,data,group):
    """Create editable, labelled survey layers with color and shading metadata."""
    mesh = bpy.data.meshes.new(name)
    v,f = data['v'],data['f']
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set('co',v.reshape(-1))
    mesh.loops.add(len(f)*3)
    mesh.loops.foreach_set('vertex_index',f.reshape(-1))
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set('loop_start',np.arange(0,3*len(f),3,dtype='i4'))
    mesh.update(calc_edges=True)
    for key in ('m','id','glow'):
        attribute(mesh,'harbor_'+key,data[key])
    for i,c in enumerate(('r','g','b')):
        attribute(mesh,'harbor_'+c,data['rgb'][:,i])
    attribute(mesh,'bay',data['uv'][:,0],'POINT','FLOAT')
    attribute(mesh,'floor',data['uv'][:,1],'POINT','FLOAT')
    brush = mesh.color_attributes.new(name='Material color',type='BYTE_COLOR',domain='CORNER')
    colors = np.repeat(data['rgb'],3,axis=0).astype('f4')/255.
    brush.data.foreach_set('color_srgb',np.column_stack((colors,np.ones(len(colors),'f4'))).ravel())
    mesh.color_attributes.active_color = brush
    mesh.materials.append(bpy.data.materials['Harbor palette'])
    mesh.update()
    ob = bpy.data.objects.new(name,mesh)
    group.objects.link(ob)
    return ob


def export(path):
    """Use evaluated world coordinates and per-face paint values from Blender."""
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    layers = []
    offset = 0
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render:
            continue
        ev = ob.evaluated_get(graph)
        mesh = ev.to_mesh(preserve_all_data_layers=True,depsgraph=graph)
        mesh.calc_loop_triangles()
        v = np.empty((len(mesh.vertices),3),'f4')
        mesh.vertices.foreach_get('co',v.ravel())
        transform = np.asarray(ev.matrix_world,dtype='f4')
        v = v@transform[:3,:3].T+transform[:3,3]
        f = np.empty((len(mesh.loop_triangles),3),'i4')
        t = np.empty(len(f),'i4')
        mesh.loop_triangles.foreach_get('vertices',f.ravel())
        mesh.loop_triangles.foreach_get('polygon_index',t)
        p = v[f]
        normals = np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        valid = np.linalg.norm(normals,axis=1)>1.e-7
        f,t,normals = f[valid],t[valid],normal(normals[valid])
        m,ids,glow = [read(mesh,'harbor_'+key)[t].astype(dtype)
                      for key,dtype in [('m','u1'),('id','u2'),('glow','u1')]]
        rgb = np.column_stack([read(mesh,'harbor_'+c)[t]for c in 'rgb']).astype('u1')
        uv = np.column_stack([read(mesh,key,dtype=np.float32)for key in ('bay','floor')])
        layers.append((v,f+offset,normals,m,rgb,ids,uv,glow))
        offset += len(v)
        ev.to_mesh_clear()
        print(ob.name,len(v),len(f),flush=True)
    fields = {k:np.ascontiguousarray(np.concatenate(v))for k,v in
              zip('v f n m rgb id uv glow'.split(),zip(*layers))}
    assert fields['f'].min()>=0 and fields['f'].max()<len(fields['v'])
    assert np.isfinite(fields['v']).all() and np.isfinite(fields['uv']).all()
    assert np.allclose(np.linalg.norm(fields['n'],axis=1),1.,atol=.0002)
    print('Evaluated vertices and faces',len(fields['v']),len(fields['f']),flush=True)
    partial = path.with_suffix('.partial.npz')
    np.savez_compressed(partial,**fields)
    partial.replace(path)


def edit_camera(scene):
    data = bpy.data.cameras.new('West lens')
    data.sensor_width = 36.
    data.sensor_fit = 'HORIZONTAL'
    data.clip_start,data.clip_end = .09,20000.
    obj = bpy.data.objects.new('West flight',data)
    scene.collection.objects.link(obj)
    scene.camera = obj
    obj.rotation_mode = 'QUATERNION'
    last = None
    for i in range(scene.frame_start,scene.frame_end+1):
        x,y,z,a,b,c,f = lens(i/24.)
        quat = Matrix(axes(a,b,c).T.tolist()).to_quaternion()
        if last is not None and last.dot(quat)<0:
            quat.negate()
        last = quat
        obj.location = x,y,z
        obj.rotation_quaternion = quat
        data.lens = 18./np.tan(np.radians(f*.5))
        obj.keyframe_insert(data_path='location',frame=i)
        obj.keyframe_insert(data_path='rotation_quaternion',frame=i)
        data.keyframe_insert(data_path='lens',frame=i)
    scene.frame_set(1650)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Lower Hudson geometry insert'
    scene.unit_settings.system = 'METRIC'
    scene.frame_start, scene.frame_end = 1296,1723
    scene.render.fps = 24
    scene.render.resolution_x,scene.render.resolution_y = 1920,1080
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    bpy.context.preferences.filepaths.save_version = 0
    edit_camera(scene)
    preview = bpy.data.materials.new('Harbor palette')
    preview.use_nodes = True
    tree = preview.node_tree
    brush = tree.nodes.new('ShaderNodeVertexColor')
    brush.layer_name = 'Material color'
    tree.links.new(brush.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
    scene['Render note'] = 'Editable details only. The final pass integrates West and Liberty through render.py.'
    scene['Data note'] = 'OpenFreeMap · © OpenMapTiles · © OpenStreetMap contributors, ODbL. See HANDOFF.md.'
    with np.load(W/'ny/city.npz') as data:
        city = {k:data[k]for k in ('v','f','m','id')}
    geo = get_data()
    for group,batches in [
        ('East bank', [('Ferry terminal',terminal(geo)),('North Cove and Winter Garden',north_cove()),
                       ('Crown sections',crowns(city)),('Office returns',mullions())]),
        ('West bank', list(zip(['Liberty State Park and banks','Jersey skyline','Piers and overpasses'],
                               survey_shore(geo))))]:
        collection = bpy.data.collections.new(group)
        scene.collection.children.link(collection)
        for name,batch in batches:
            print('Building',name,flush=True)
            create(name,mesh_fields(batch),collection)
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.clip_end = 20000
            area.spaces.active.shading.color_type = 'VERTEX'
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cove.blend'),compress=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--export',type=Path,help='Re-export a saved insert after editing in Blender')
    args = cli.parse_args()
    if args.export:
        bpy.ops.wm.open_mainfile(filepath=str(args.export))
    else:
        build()
    export(OUT/'cove.npz')
