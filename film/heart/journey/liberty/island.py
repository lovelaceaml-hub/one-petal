"""A revised Liberty Island landscape in ENU metres, on the West shoreline.

The National Park Service site plan informs the axes, building arrangement,
promenade and planted groves. No map imagery or photo texture is sampled.
"""
import numpy as np
import shapely as sh
from heart.harbor.mesh import (Mesh,LAND,ASPHALT,QUAY,STONE,STEEL,ROOF,TREE,
                               LAMP,ACCENT,normal,tris,level,TAU)

IRON=(56,62,65)
PAVER=(171,112,91)
EDGE=(192,178,157)
LANTERN=(255,199,134)


def beams(out, start, end, radii, material, colors, sides=5):
    start=np.asarray(start).reshape(-1,3)
    end=np.asarray(end).reshape(-1,3)
    d=normal(end-start)
    tangent=normal(np.cross(np.eye(3)[np.argmin(abs(d),axis=1)],d))
    side=np.cross(d,tangent)
    az=TAU*np.arange(sides)/sides
    shape=tangent[:,None,:]*np.cos(az)[None,:,None]+side[:,None,:]*np.sin(az)[None,:,None]
    shape=shape*np.broadcast_to(radii,len(start))[:,None,None]
    p=start[:,None,:]+shape
    q=end[:,None,:]+shape
    mesh=tris(np.stack([p,np.roll(p,-1,axis=1),np.roll(q,-1,axis=1),q],axis=2))
    out.add(mesh,material,colors)


def distribute(path,spacing):
    vectors=np.diff(path,axis=0)
    lengths=np.linalg.norm(vectors,axis=1)
    distance=np.r_[0,np.cumsum(lengths)]
    n=round(distance[-1]/spacing)
    chain=(np.arange(n)+.5)*distance[-1]/n
    index=np.searchsorted(distance,chain)-1
    tangent=vectors[index]/lengths[index,None]
    xy=path[index]+tangent*(chain-distance[index])[:,None]
    return xy,tangent[:,[1,0]]*[-1,1],np.arctan2(tangent[:,1],tangent[:,0])


def ring(area,offset):
    inner=area.buffer(offset,join_style='mitre')
    if inner.geom_type!='Polygon':
        inner=max(sh.get_parts(inner),key=lambda p:p.area)
    return np.asarray(sh.orient_polygons(inner).exterior.coords)


def planter(out,area,z,kind,color):
    for each in sh.get_parts(area):
        if each.geom_type=='Polygon' and each.area>.008:
            out.cap(each,z,kind,color)


def sea_edge(out,rng,ground):
    """Stepped sea wall, angular riprap, three slim pipes and lamps."""
    for offset,z0,z1,m,c in [(.22,-3.,.62,QUAY,[47,53,51]),
                               (0.,.41,2.78,QUAY,[121,119,103]),
                               (.09,2.73,2.94,QUAY,[165,157,146]),
                               (.13,2.90,3.05,STONE,EDGE)]:
        out.block(ground.buffer(offset,join_style='mitre'),z0,z1,m,c,top=c)
    top=ring(ground,-.21)
    loc,side,angle=distribute(top,3.18)
    for h in (3.3,3.64,4.05):
        beams(out,level(top[:-1],h),level(top[1:],h),.032,STEEL,IRON)
    out.boxes(loc,2.99,4.09,.061,.069,angle,STEEL,IRON)
    out.boxes(loc,3.02,3.10,.165,.148,angle,STEEL,[76,82,83])
    # Small rubble at the waterline, with varied wet edges and upper faces.
    loc,side,angle=distribute(top,1.49)
    n=len(loc)
    for k in range(2):
        xy=loc-side*(.54+1.27*k+rng.uniform(.08,.70,(n,1)))
        z=rng.uniform(.06,.65,(n,1))-.23*k
        unit=np.array([[1,0,0],[.309,.951,0],[-.809,.588,0],[-.809,-.588,0],[.309,-.951,0],
                       [.22,.16,.87],[-.31,-.17,-1.2]])
        faces=np.array([[i,(i+1)%5,5] for i in range(5)]+[[(i+1)%5,i,6] for i in range(5)])
        vertices=unit[None]*rng.uniform(.71,1.36,(n,7,3))*[1.05,.92,.69]
        vertices+=np.c_[xy,z][:,None,:]+rng.uniform(-.18,.18,vertices.shape)
        tone=rng.uniform(.71,1.2,(n,1))*[79.,78.,71.]
        out.add(vertices[:,faces],STONE,np.repeat(tone,len(faces),axis=0),k=43)
    # Recessed lamps on the landward side of the promenade.
    loc,side,angle=distribute(ring(ground,-6.8),22.7)
    ok=(loc[:,1]<162)&(np.abs(loc[:,0]+191.)>7.)
    loc,side,angle=loc[ok],side[ok],angle[ok]
    out.boxes(loc,3.,3.45,.245,.245,angle,STEEL,IRON)
    out.boxes(loc,3.2,6.32,.108,.108,angle,STEEL,IRON)
    out.boxes(loc,6.19,6.67,.386,.386,angle,LAMP,LANTERN,0,191)
    out.boxes(loc,6.63,6.74,.51,.51,angle,STEEL,IRON)
    out.boxes(loc,6.70,6.87,.23,.23,angle,STEEL,IRON)
    for point,theta in zip(loc,angle):
        # UVs record the physical distance to the bulb. Keep these small discs
        # inside the promenade so no light can float past the perimeter.
        center=point+2.34*np.array([np.sin(theta),-np.cos(theta)])
        t=np.arange(15)*TAU/15
        delta=np.c_[3.17*np.cos(t),3.17*np.sin(t)]
        rim=level(center+delta,3.123)
        tri=np.stack([rim,np.roll(rim,-1,axis=0),np.tile([*center,3.123],(len(t),1))],axis=1)
        out.add(tri,ASPHALT,PAVER,18,uv=tri[:,:,:2]-center)


def docks(out):
    """Separate landing piles show water under the two T-shaped piers."""
    for k,(a,b,width,wing) in enumerate([((-191.7,83.1),(-248.,46.),6.46,34.5),
                                          ((85.,42.),(159.,86.1),5.82,22.)]):
        a,b=np.array(a),np.array(b)
        t=(b-a)/np.linalg.norm(b-a)
        side=np.array([-t[1],t[0]])
        shift=-8.3 if k==0 else 0.
        center=b+side*shift
        pairs=[(a,b,width),(center-.5*wing*side,center+.5*wing*side,9.1 if k==0 else 6.4)]
        for j,(u,v,w) in enumerate(pairs):
            mid=(u+v)*.5
            angle=np.arctan2(*(v-u)[::-1])
            length=np.linalg.norm(v-u)
            lat=np.array([-np.sin(angle),np.cos(angle)])
            out.boxes(mid,1.87,2.29,length,w,angle,STEEL,[86,89,86])
            out.boxes(mid,2.29,2.49,length,w+.17,angle,STONE,[167,156,149])
            for sign in (-1,1):
                path=np.stack([u,v])+sign*lat*(w*.5-.12)
                posts,n,rot=distribute(path,5.7)
                out.boxes(posts,-.4,3.42,.25,.31,angle,STEEL,IRON)
                for ht in (2.88,3.42):
                    beams(out,level(path[:1],ht),level(path[1:],ht),.048,STEEL,[131,148,151])
                piles=posts+sign*lat*.149
                out.boxes(piles,-1.,2.74,.483,.55,angle,STONE,[90,85,78])
                if j==1:
                    out.boxes(piles[0],2.72,3.11,.36,.34,angle,LAMP,LANTERN,0,203)
        if k==0:
            # The west arrival dock has a slender pale canopy.
            l=np.linspace(a+3*t,b-6*t,8)
            for sign in (-1,1):
                out.boxes(l+sign*side*2.43,2.36,6.72,.16,.17,0,STEEL,[137,143,130])
            out.boxes(l.mean(0),6.47,6.98,np.linalg.norm(l[-1]-l[0])+1.,5.83,
                      np.arctan2(t[1],t[0]),ROOF,[128,172,158])
        # A short apron connects the lower deck to the promenade.
        out.boxes(a,2.31,3.11,9.2,width+.5,np.arctan2(t[1],t[0]),STONE,EDGE)


def groves(out,rng,spots,heights):
    """Branch forks and overlapping lobed clumps, sized for a long aerial."""
    n=len(spots)
    # Keep hardwood silhouettes uneven and short at the outside of each grove.
    distance=np.linalg.norm(spots,axis=1)
    heights=heights*(.883+.122*np.sin(.217*spots[:,0]+.244*spots[:,1])+
                     .09*np.clip((distance-65.)/60.,0.,1.))
    ground=level(spots,3.02)
    crotch=ground+heights[:,None]*rng.uniform([-.049,-.04,.27],[.06,.04,.42],(n,3))
    bark=[83,68,55]
    beams(out,ground,crotch,heights*.023,STONE,bark)
    primaries=rng.integers(4,7,n)
    phase=rng.uniform(0,TAU,(n,1))
    tiers=6
    az=phase+TAU*np.arange(tiers)[None,:]/primaries[:,None]
    active=np.arange(tiers)[None,:]<primaries[:,None]
    vectors=np.stack([np.cos(az),np.sin(az),rng.uniform(.74,1.85,(n,tiers))],axis=-1)
    ends=crotch[:,None]+heights[:,None,None]*rng.uniform(.14,.27,(n,tiers,1))*vectors
    starts=np.repeat(crotch[:,None],tiers,axis=1)
    beams(out,starts[active],ends[active],.090,STONE,bark,4)
    twigs=np.random.default_rng(9326)
    secondary=ends[active]
    for i in (-1,1):
        extension=twigs.uniform([-.85,-.82,.44],[1.21,1.12,2.73],secondary.shape)
        extension[:,0]+=i*.39
        beams(out,secondary,secondary+extension,.023,STONE,bark,4)
    palette=np.array([[84,108,62],[85,106,73],[77,100,66],[84,109,67],
                      [73,96,57],[54,91,65],[60,94,55],[94,113,69]])
    tone=palette[rng.integers(len(palette),size=n)]
    # Irregular polar rings on each cluster. Inner foliage stays darker.
    count=15
    az=np.arange(count)[None,:]*(TAU/count)+phase
    az+=rng.uniform(-.19,.19,(n,count))
    reach=rng.uniform(.139,.312,(n,count))
    reach[:,0]=.026
    reach[:,1]=.103
    elev=rng.uniform(.56,.811,(n,count))-.11*reach
    elev[:,0]=.865
    elev[:,1]=.823
    centers=ground[:,None]+np.stack([np.cos(az)*reach,np.sin(az)*reach,elev],axis=2)*heights[:,None,None]
    radius=rng.uniform(.139,.236,(n,count,1))*heights[:,None,None]
    r0=radius.reshape(-1,1,1)
    number=len(r0)
    theta=np.arange(7)[None,:]*(TAU/7)+rng.uniform(0,TAU,(number,1))
    rings=[]
    for r,z in ((.199,-.89),(.879,-.39),(.953,.364),(.331,.875)):
        az=theta+.45*z+rng.uniform(-.174,.174,theta.shape)
        unit=np.stack([np.cos(az)*r,np.sin(az)*r,az*0+z],axis=-1)
        rings.append(centers.reshape(-1,1,3)+r0*unit*rng.uniform(.83,1.19,unit.shape))
    layers=np.repeat(tone,count,axis=0)*rng.uniform(.84,1.13,(number,1))
    for k,(a,b) in enumerate(zip(rings,rings[1:])):
        shell=tris(np.stack([a,np.roll(a,-1,axis=1),np.roll(b,-1,axis=1),b],axis=2))
        shade=np.repeat(layers*(.53+.214*k),14,axis=0)*rng.uniform(.84,1.15,(number*14,1))
        out.add(shell,TREE,shade)
    # Smaller leaf clusters soften silhouettes without alpha-masked billboards.
    for edge in (rings[1],rings[2],rings[3]):
        q=edge
        tangent=normal(q-centers.reshape(-1,1,3))
        a=q+r0*tangent*rng.uniform(.10,.27,(*q.shape[:2],1))
        b=q+r0*rng.uniform(-.23,.23,q.shape)
        c=q+r0*rng.uniform(-.27,.27,q.shape)
        points=np.stack([a,b,c],axis=2)
        out.add(points,TREE,np.repeat(layers*1.12,7,axis=0),k=59)
        # Irregular exterior clusters. Wrapping the three sides around a tip
        # avoids the flat facets of the old six-sided crown at the waterline.
        d=q+r0*rng.uniform(-.22,.24,q.shape)
        e=q+r0*tangent*rng.uniform(.18,.32,(*q.shape[:2],1))
        leaves=np.stack([np.stack([b,c,e],axis=2),np.stack([d,b,e],axis=2),
                         np.stack([c,d,e],axis=2)],axis=2)
        out.add(leaves,TREE,np.repeat(layers*1.045,21,axis=0),k=60)


def plaza(out,ground,rng):
    axis=np.array([-.54537,.83819])
    side=np.array([.83819,.54537])
    flag=axis*178.
    lawn=sh.Polygon(ring(ground,-7.8))
    planter(out,ground.buffer(-1.04),3.084,ASPHALT,PAVER)
    planter(out,ground.buffer(-7.12),3.095,STONE,EDGE)
    planter(out,lawn,3.106,TREE,[87,113,71])
    # The axis ends at a circular flag plaza. Return the axial lawn strip
    # between the two broad paths. Both docks remain visible in the approach.
    walks=sh.union_all([
        sh.LineString([axis*49,flag]).buffer(20.7,cap_style='flat'),
        sh.Point(flag).buffer(29.3),
        sh.LineString([np.array([-191.,82.]),flag]).buffer(6.8),
        sh.LineString([[-81.,-34.],[-66.,29.],[-2.,73.],[87.,45.]]).buffer(3.13),
        sh.LineString([axis*-50.,axis*-91.5]).buffer(1.64,cap_style='flat'),
        sh.Point(0.,0.).buffer(41.2)]).intersection(ground.buffer(-4.36))
    planter(out,walks,3.114,ASPHALT,PAVER)
    # A narrow apron traces the actual points of the eleven-sided foundation.
    tips=np.array([[-.5,-50.6],[17.1,-32.5],[32.3,-35.8],[32.,-16.8],
                   [45.2,-9.7],[33.6,1.0],[43.9,12.1],[31.5,17.5],[31.8,33.3],
                   [15.6,33.6],[9.,46.6],[1.4,38.2],[-4.3,38.1],[-12.3,46.0],
                   [-17.9,33.2],[-34.2,34.1],[-34.3,18.3],[-47.8,12.4],[-36.6,.6],
                   [-47.6,-9.8],[-34.4,-16.4],[-34.4,-35.1],[-18.5,-32.3]])
    fort=sh.Polygon(tips@np.array([[.838195,.545371],[-.545371,.838195]]))
    planter(out,fort.buffer(4.43,join_style='mitre'),3.115,STONE,[156,142,127])
    planter(out,fort.buffer(3.71,join_style='mitre'),3.116,STONE,[109,98,82])
    planter(out,fort.buffer(2.97,join_style='mitre'),3.117,STONE,[72,67,62])
    core=sh.LineString([axis*72.,axis*147.]).buffer(4.71,cap_style='flat')
    planter(out,core,3.128,TREE,[91,118,68])
    for sign in (-1,1):
        line=np.array([axis*79,axis*148])+side*sign*16.8
        loc,_,angle=distribute(line,7.48)
        out.boxes(loc,3.13,3.67,.55,1.77,angle,STEEL,[88,93,78])
    out.boxes(flag,3.11,3.61,3.1,3.1,0,STONE,EDGE)
    beams(out,[[*flag,3.61]],[[*flag,24.2]],.136,STEEL,[181,183,181],7)
    # NPS site-plan positions are rounded for this aerial. The museum's folded
    # roof, low administrative buildings and the light stair canopy are distinct.
    building=[]
    for x,y,w,d,angle,h in [(-142.,172.,67.,32.,.47,11.8),
                              (-153.,119.,15.,18.,.56,8.7),(-130.,78.,31.,31.,.56,8.95),
                              (-143.,39.,24.,20.,.56,8.76),(18.,57.,27.,12.,-.37,7.8)]:
        a=np.array([x,y])
        u=np.array([np.cos(angle),np.sin(angle)])
        v=np.array([-u[1],u[0]])
        if h>10:
            uv=np.array([[-.56,-.42],[-.12,-.56],[.13,-.31],[.55,-.58],
                         [.39,.45],[-.17,.39],[-.41,.61]])
            poly=sh.Polygon(a+uv[:,0:1]*u*w+uv[:,1:]*v*d)
        else:
            poly=sh.Polygon([a+u*i*w+v*j*d for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]])
        building.append(poly)
        out.block(poly,3.,h,STONE,[153,137,117])
        out.block(poly.buffer(.67,join_style='mitre'),h-.15,h+.25,STEEL,[80,89,91],
                  top=[144,165,134] if h>10 else [169,161,143])
        out.block(poly.buffer(-1.4,join_style='mitre'),h+.22,h+.43,ROOF,[94,107,101],
                  top=[112,126,95] if h>10 else [116,132,127])
        if h>10:
            # The copper fascia follows the plan changes. Set dark mullions
            # slightly proud of the glass. Keep the public view sign-free.
            for start,end in zip(poly.exterior.coords[:-1],poly.exterior.coords[1:]):
                e=np.array(end)-np.array(start)
                if e[0]<1.5:
                    continue
                dist=np.linalg.norm(e)
                normal=np.array([e[1],-e[0]])/dist
                midpoint=.5*(np.array(start)+end)
                rot=np.arctan2(e[1],e[0])
                out.boxes(midpoint+.33*normal,3.22,h-.61,dist,.34,rot,STEEL,[62,86,91])
                out.boxes(midpoint+.42*normal,h-.72,h+.31,dist+.31,.66,rot,STONE,[168,116,83])
                posts,_,_=distribute(np.array([start,end]),1.83)
                out.boxes(posts+.57*normal,3.22,h-.57,.113,.15,rot,STEEL,IRON)
                out.boxes(posts, h+.12,h+1.34,.087,.07,rot,STEEL,[161,167,157])
                out.boxes(midpoint,h+1.27,h+1.34,dist,.12,rot,STEEL,[163,176,168])
            for j in range(23):
                loc=a+u*(8.45-.86*j)-v*14.2
                out.boxes(loc,3.03,3.23+.361*j,.9,8.35,angle,STONE,[156,148,133])
            continue
        along=np.arange(-.5*w+1.8,.5*w-.91,2.77)
        pts=a+along[:,None]*u-v*(d*.5+.105)
        out.boxes(pts,h-3.5,h-.55,1.96,.22,angle,STEEL,[55,72,76])
        if h<10:
            out.boxes(pts[::3],h-3.24,h-.78,1.75,.24,angle,ACCENT,[247,173,102],0,154)
    areas=lawn.difference(walks.buffer(2.5)).difference(sh.union_all(building).buffer(3.64))
    candidates=rng.uniform([-200.,-65.],[88.,185.],(2450,2))
    candidates=candidates[sh.contains_xy(areas,*candidates.T)]
    planted=[]
    for a in candidates:
        if a@axis<37. or np.linalg.norm(a)<57. or a@axis>148.:
            continue
        if planted and np.min(np.linalg.norm(np.array(planted)-a,axis=1))<7.85:
            continue
        planted.append(a)
    xy=np.array(planted)
    heights=rng.uniform(8.3,16.6,len(xy))
    for sign in (-1,1):
        line=np.array([axis*84.,axis*148.])+sign*side*12.25
        loc,_,_=distribute(line,7.72)
        xy=np.concatenate((xy,loc))
        heights=np.r_[heights,rng.uniform(5.3,7.66,len(loc))]
    # A small leaf-shadow footprint is carried on a shallow plane in the
    # grass. It lives below the brick walks and never crosses the sea wall.
    for j,(a,h) in enumerate(zip(xy,heights)):
        if h<7.66:
            continue
        disk=sh.Point(a).buffer(h*.43,quad_segs=4).intersection(areas)
        if disk.area>.5:
            planter(out,disk,3.107+.000026*(j%143),TREE,[49,76,58])
    groves(out,rng,xy,heights)


def build(shoreline):
    shore=np.load(shoreline)
    if shore.shape!=(48,2):
        raise ValueError('Check revised shore vertices against the two ferry landing cutouts.')
    land=sh.orient_polygons(sh.Polygon(np.delete(shore,[28,29,30,31,40,41,42,43,44,45],axis=0)))
    if not land.is_valid or not land.contains(sh.Point(0.,0.)):
        raise ValueError('Invalid Liberty Island land mask')
    rng=np.random.default_rng(475168)
    parts={}
    for label,func,args in [
        ('Shore, riprap, lamp posts and railing',sea_edge,(rng,land)),
        ('Visitor landing and service pier',docks,()),
        ('Main Mall, museum, walks and groves',plaza,(land,rng))]:
        out=Mesh()
        func(out,*args)
        out.flush()
        parts[label]={key:np.concatenate(rows)
                      for key,rows in zip('v f n m rgb id uv glow'.split(),zip(*out.parts))}
    return parts


def join(parts):
    offset=np.cumsum([0]+[len(p['v']) for p in parts[:-1]]).astype('i4')
    return {k:np.concatenate([p[k]+j if k=='f' else p[k] for p,j in zip(parts,offset)])
            for k in 'v f n m rgb id uv glow'.split()}
