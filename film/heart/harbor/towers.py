"""Material conversion, facade relief and roof lighting for the harbor skyline."""
import numpy as np
import shapely as sh
from shapely import affinity

from mesh import (GRADE, STONE, STEEL, GLASS, PANE, BRICK, MASONRY, ROOF, ACCENT,
                  BEACON, color, tris, normal, facade)
from data import landmarks


# The four towers above the basin have warm granite exteriors, dark glazing
# and different crowns. Their original low-detail meshes use one glass color.
BASIN={27,106,109,112}
FOCUS=BASIN|{28,34,86,92,146,158,161}
IGNORE={0,1,2,3,4,5,6,52,84}
COPPER_LINE={27:198.4,106:181.8,109:161.8,112:148.95}


def features(p):
    axis=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    area=.5*np.linalg.norm(axis,axis=1)
    n=normal(axis)
    height=np.ptp(p[:,:,2],axis=1)
    return area,height,n


def with_panes(parts):
    # If the mesh already includes dozens of real window cutouts, applying
    # another procedural grid on the stone between them would double the bays.
    return sum(len(p)for p,name,_ in parts if 'glass' in name)>170


def classify(k,name,rgb,p,exists,h,fill):
    area,height,n=features(p)
    w=area*2./np.maximum(.05,height)
    vertical=np.abs(n[:,2])<.28
    wall=vertical&(w>.78)&(height>3.65)
    roof=p[:,:,2].mean(1)>h-.65
    explicit=np.zeros(len(p),bool)
    mat=np.full(len(p),STONE,'u1')
    c=rgb.copy()
    steel=any(key in name for key in ('metal','iron','steel','aluminium','bronze'))
    tile=any(key in name for key in ('brownstone','brick','lm_red','lm_ochre'))
    if '.reveal' in name:
        c*=.67
    elif 'glass' in name:
        c=c*np.array([.59,.66,.74])+[3.,6.,12.]
        if k in BASIN:
            c=np.array([139.,122.,110.]) if k in (27,106) else np.array([137.,133.,125.])
            mat[vertical]=MASONRY
        elif k==28:
            c=np.array([69.,103.,142.]) if 'sky' in name else np.array([77.,114.,148.])
            mat[vertical]=GLASS
        else:
            mat[vertical]=GLASS
        explicit=vertical&(height<4.51)&(w<5.4)
        mat[explicit]=PANE
        mat[~vertical]=ROOF
    elif 'roof' in name:
        mat[:]=ROOF
        c*=.65
    elif steel or name=='rim':
        mat[:]=STEEL
        c*=.84
    else:
        c*=.91
        if not exists:
            mat[wall]=BRICK if tile else MASONRY
        mat[(n[:,2]>.8)&roof]=ROOF
    base=np.broadcast_to(c,(len(p),3)).copy()
    base[explicit]=rgb*[.55,.61,.65]
    if k in BASIN:
        hot=p[:,:,2].mean(1)>COPPER_LINE[k]
        base[hot]=[91,142,132] if k!=112 else [91,121,118]
        mat[hot]=STEEL
    if k==28:
        # The top of the glazed lantern and the upper spire are gently washed
        # in white. The windows below keep their individual color temperatures.
        top=p[:,:,2].mean(1)
        crown=(top>397.)&(top<415.)&(mat==GLASS)
        mat[crown]=ACCENT
        base[crown]=[132,177,216]
        mast=(top>436.)&(mat==STEEL)&(w>1.0)
        mat[mast]=ACCENT
        base[mast]=[209,228,252]
    lighting=np.zeros(len(p),'u1')
    lighting[(mat>=GLASS)&(mat<=MASONRY)]=fill
    lighting[mat==ACCENT]=116
    if k==28:
        # The ribbed base is backlit. Keep a subtle blue gradient down the
        # raised fins and preserve the deeper steel channels between them.
        fins=(name=='lm_cast_iron')&(height>12.)&(w>1.7)&(p[:,:,2].max(1)<57.)
        mat[fins]=ACCENT
        base[fins]=[68,119,169]
        lighting[fins]=np.clip(43.+.79*p[fins,:,2].mean(1),0,90)
    if k in BASIN:
        # A low architectural wash picks out the different copper roof shapes.
        copper=(name=='lm_patina')&(np.abs(n[:,2])<.99)
        mat[copper]=ACCENT
        base[copper]=[91,153,138]
        gradient=.58+.26*n[copper,2]-.29*n[copper,0]+.05*n[copper,1]
        lighting[copper]=np.clip(gradient*51.,11.,61.)
    return mat,color(base),lighting


def strips(out,p,uv,k,mode):
    """Cut a sequence of vertical mullions or horizontal floor reveals.

    Clip to the triangle in bay space first. The resulting 3D segments
    follow the actual tapered facets, including the WTC corner panels.
    """
    if not len(p):
        return
    p,uv=p.astype('f8'),uv.astype('f8')
    a,b,c=p.transpose(1,0,2)
    n=normal(np.cross(b-a,c-a))
    is_wtc=k==28
    vertical=mode==0
    if vertical:
        width=.047 if is_wtc else .164 if k in BASIN else .088
        rgb=[151,169,177] if is_wtc else [98,91,87] if k in BASIN else [107,126,140]
    else:
        width=.11 if is_wtc else .45 if k in BASIN else .16
        rgb=[96,125,144] if is_wtc else [127,111,100] if k in BASIN else [80,99,113]
    # Find intersections of each grid line with triangle edges. Endpoints
    # on a shared edge interpolate identically in either triangle.
    t=uv[:,:,mode]
    base=np.floor(t.min(1)+.0001)
    count=np.maximum(0,np.ceil(t.max(1)-.0001)-base-1).astype('i4')
    if not count.sum():
        return
    idx=np.repeat(np.arange(len(t)),count)
    grid=(base[idx]+1+np.arange(len(idx))-np.repeat(count.cumsum()-count,count))[:,None]
    x=t[idx]
    y=np.roll(x,-1,axis=1)
    hits=(x<grid)!=(y<grid)
    offset,r=np.nonzero(hits)
    u,v=idx[offset],(r+1)%3
    w=((grid[offset,0]-t[u,r])/(t[u,v]-t[u,r]))[:,None]
    pair=(p[u,r]+w*(p[u,v]-p[u,r])).reshape(-1,2,3)
    use=np.linalg.norm(pair[:,0]-pair[:,1],axis=1)>.17
    pair=pair[use]
    n=n[idx][use]
    direction=normal(pair[:,1]-pair[:,0])
    tangent=normal(np.cross(direction,n))*(width*.5)
    offset=n*(.084 if is_wtc else .12)
    a,b=pair[:,0]+offset,pair[:,1]+offset
    # (along, -tangent) gives the outward winding.
    q=np.stack([a+tangent,b+tangent,b-tangent,a-tangent],axis=1)
    out.add(tris(q),STEEL if vertical or is_wtc else STONE,rgb,k)
    if k in BASIN or is_wtc:
        lip=np.stack([q[:,0]-offset,q[:,1]-offset,q[:,1],q[:,0]],axis=1)
        back=np.stack([q[:,3],q[:,2],q[:,2]-offset,q[:,3]-offset],axis=1)
        out.add(tris(np.vstack([lip,back])),STEEL,np.array(rgb)*.57,k)


def envelope(k,x,y,z,p):
    # Retain broad lower massing for overlap checks. A thin handle, pipe
    # or spire should have no bearing on the surrounding lot clearances.
    flat=p.reshape(-1,3)
    lo=flat[(flat[:,2]>-.5)&(flat[:,2]<min(55.,z*.55)),:2]
    if len(lo)<6:
        lo=flat[:,:2]
    q=sh.convex_hull(sh.multipoints(lo)).simplify(.35)
    if q.area<3.:
        q=sh.convex_hull(sh.multipoints(flat[:,:2]))
    return affinity.translate(q,x,y)


def towers(out,work):
    areas=[]
    labels=[]
    for k,x,y,parts in landmarks(work):
        assert k not in IGNORE
        explicit=with_panes(parts)
        rng=np.random.default_rng(4031+k)
        pieces=np.vstack([p for p,name,c in parts])
        h=pieces[:,:,2].max()
        areas.append(envelope(k,x,y,h,pieces))
        labels.append((k,x,y,h+GRADE))
        pitch=rng.uniform(1.87,2.34)
        floor=h/max(1,round(h/rng.uniform(3.41,3.96)))
        occupancy=int(rng.uniform(89,158)) if h>55 else int(rng.uniform(64,131))
        if k==28:
            # 5 ft by 13 ft 4 in glass wall modules. Start the office grid
            # just above the fortified podium with one scale on all facets.
            pitch,floor,occupancy=1.524,4.064,145
        if k in BASIN:
            pitch,floor,occupancy=2.27,3.80,126
        origin=np.array([x,y,GRADE])
        for p,name,c in parts:
            m,rgb,lum=classify(k,name,c,p,explicit,h,occupancy)
            area,height,_=features(p)
            q=p+origin
            uv=np.zeros((len(p),3,2),'f4')
            glass=(m>=GLASS)&(m<=MASONRY)
            if np.any(glass):
                uv[glass]=facade(p[glass],[0.,0.],pitch,floor,57.86 if k==28 else 0.)
            out.add(q,m,rgb,k,lum,uv)
            if k in FOCUS or k in {22,23,25,26,33,101}:
                keep=glass&(height>7)&(area>29.)
                if np.any(keep):
                    strips(out,q[keep],uv[keep],k,1)
                    if k in FOCUS:
                        strips(out,q[keep],uv[keep],k,0)
        if h>139:
            # Maintenance lights, placed on the topmost vertices.
            top=pieces.reshape(-1,3)
            above=top[top[:,2]>h-.42,:2]
            if k==28:
                center=above.mean(axis=0)
                lamps=np.asarray([center])
            else:
                idx=np.unique(np.r_[np.argmin(above,axis=0),np.argmax(above,axis=0)])
                lamps=above[idx[:2]]
            width=.73 if k==28 else .49
            out.boxes(lamps+[x,y],GRADE+h-.16,GRADE+h+.58,width,width,.17,
                      BEACON,[255,51,28],k,241 if k==28 else 177)
    return areas,labels
