"""A steel and glass atrium, the marina, lit promenades and harbor ferries.

The quays follow the municipal shoreline. The boats are original designs.
"""
import numpy as np
import shapely as sh

from coast import columns,linear,ribbon
from mesh import (GRADE, QUAY, STONE, STEEL, GLASS, PANE, ROOF, LAMP, BEACON, ACCENT,
                  TREE, TAU, normal, tris, facade, level)


def tubes(out,lines,radius,m,rgb,k=0,glow=0,sides=5):
    line=np.asarray(lines).reshape(-1,2,3)
    if not len(line):
        return
    t=normal(line[:,1]-line[:,0])
    q=np.eye(3)[np.argmin(abs(t),axis=1)]
    u=normal(np.cross(q,t));v=np.cross(t,u)
    theta=TAU*np.arange(sides)/sides
    shell=(u[:,None,:]*np.cos(theta)[None,:,None]+v[:,None,:]*np.sin(theta)[None,:,None])
    shell*=np.broadcast_to(radius,len(line))[:,None,None]
    a,b=line[:,0,None]+shell,line[:,1,None]+shell
    p=np.stack([a,np.roll(a,-1,axis=1),np.roll(b,-1,axis=1),b],axis=2)
    out.add(tris(p),m,rgb,k,glow)


def basis(angle):
    return np.array([np.cos(angle),np.sin(angle)]),np.array([-np.sin(angle),np.cos(angle)])


def atrium(out):
    # Front entrance faces the cove. Columns and curved ribs have physical
    # thickness so they cut the view of the glowing glass as the lens passes.
    origin=np.array([2438.2,2653.8])
    angle=-.389
    u,v=basis(angle)
    def along(x,y,z):
        return np.r_[origin+u*x+v*y,z]
    dark=[81,95,101]
    cool=[101,147,164]
    base=[124,116,107]
    out.boxes(origin+u*39.,GRADE-.3,13.,83.,61.,angle,STONE,base)
    out.boxes(origin+u*54.,13.,31.,49.,57.,angle,STONE,[138,131,119])
    out.boxes(origin+u*55.,31.,32.7,50.,58.,angle,STEEL,dark)
    for sign in (-1,1):
        out.boxes(origin+u*22.+v*sign*23.,13.,22.,47.,14.7,angle,STONE,[126,108,99])
        out.boxes(origin+u*21.+v*sign*23.,22.,22.6,48.,15.3,angle,STEEL,[88,128,131])
    # The barrel runs inland, with a stepped glass end facing the river.
    def frame(x):
        theta=np.linspace(0,np.pi,33)
        return np.array([along(x,16.3*np.cos(t),21.95+16.3*np.sin(t))for t in theta])
    for a,b in zip(np.arange(-2.,48.,4.),np.arange(2.,52.,4.)):
        row,nxt=frame(a),frame(b)
        glass=tris(np.stack([row[:-1],row[1:],nxt[1:],nxt[:-1]],axis=1))
        out.add(glass,ACCENT,[145,188,197],295,47)
        tubes(out,np.stack([row[:-1],row[1:]],axis=1),.216,STEEL,dark,295,0)
        if a==-2.:
            center=along(a,0.,21.94)
            triangles=np.stack([np.repeat(center[None],len(row)-1,axis=0),
                                row[1:],row[:-1]],axis=1)
            out.add(triangles,ACCENT,[246,193,101],295,107)
            tubes(out,[[center,q]for q in row[::2]],.13,STEEL,[74,92,96])
    tubes(out,np.stack([frame(-2.),frame(50.)],axis=1),.102,STEEL,dark)
    arc=np.linspace(np.pi*.5,1.5*np.pi,19)
    line=np.array([origin-u*1.88+u*(8.*np.cos(t))+v*(16.2*np.sin(t))for t in arc])
    out.cap(sh.Polygon(line),22.05,STEEL,dark)
    out.boxes(origin+u*1.,3.,22.,6.,32.6,angle,GLASS,cool,295,0)
    for a,b in zip(line,line[1:]):
        middle=(a+b)*.5
        length=np.linalg.norm(b-a)
        t=np.arctan2((b-a)[1],(b-a)[0])
        out.boxes(middle,3.2,21.8,length,.22,t,ACCENT,[229,185,126],295,104)
        out.boxes(a,3.1,22.34,.33,.33,t,STEEL,dark)
        for z in (6.,10.2,14.4,18.6,21.8):
            out.boxes(middle,z,z+.29,length+.1,.46,t,STEEL,dark)
        if np.dot(middle-origin,u)<-8.:
            out.boxes(middle-u*.39,6.34,6.46,length,.67,t,ACCENT,[251,198,137],295,166)
    # Paving radiates outward from the entrance.
    for j in range(5):
        r=14.3+j*4.1
        curve=np.array([origin-u*1.88+u*(r*np.cos(t))+v*((r+7.)*np.sin(t))for t in arc])
        ribbon(out,curve,3.062,.47,STONE,[188,175,152])
    columns(out,origin+u*(-21.)+np.arange(-25.,26.,8.)[:,None]*v,
            7.31,night=199,size=.52)


def motorboats(out,positions,angles,lengths,seed):
    # The local X axis points toward the bow. Straight transoms and a fine
    # entry at the waterline distinguish the hull from the tapered deck.
    rng=np.random.default_rng(seed)
    centers=np.asarray(positions)
    lengths=np.asarray(lengths)
    angles=np.asarray(angles)
    widths=lengths*rng.uniform(.258,.347,len(lengths))
    height=lengths**.72*.205
    run=np.stack([np.cos(angles),np.sin(angles)],axis=1)
    side=np.stack([-np.sin(angles),np.cos(angles)],axis=1)
    profile=np.array([[-.48,-.38],[-.35,-.49],[.09,-.47],[.28,-.37],
                      [.43,-.19],[.525,0],[.43,.19],[.28,.37],
                      [.09,.47],[-.35,.49],[-.48,.38],[-.48,-.38]])
    palette=np.array([[207,212,214],[231,229,222],[144,156,165],[38,56,78],[54,86,106]])
    hull=palette[rng.choice(len(palette),len(lengths),p=[.26,.39,.09,.14,.12])]
    def ring(s,z):
        x,y=profile.T
        xyz=centers[:,None,:]+x[None,:,None]*(lengths[:,None]*run)[:,None]*s
        xyz+=y[None,:,None]*(widths[:,None]*side)[:,None]*s
        return level(xyz,z*height[:,None]+np.maximum(0.,x[None,:]-.15)*.33)
    levels=[ring(.84,-.29),ring(.89,.15),ring(1.,.91),ring(.993,1.04)]
    for j,(a,b) in enumerate(zip(levels,levels[1:])):
        panel=tris(np.stack([a[:,:-1],a[:,1:],b[:,1:],b[:,:-1]],axis=2))
        c=[np.array([50,64,71]),np.repeat(hull,2*(len(profile)-1),axis=0),[213,211,201]][j]
        out.add(panel,STEEL,c)
    a=levels[-1]
    q=np.stack([a[:,:-1],a[:,1:],np.repeat(level(centers,height*1.04)[:,None],
                                          len(profile)-1,axis=1)],axis=2)
    out.add(q,ROOF,[198,190,172])
    for z0,z1,x,beam,c,m in [
        (1.02,1.41,-.058,.75,[218,218,212],STEEL),
        (1.4,1.91,-.061,.72,[52,79,89],STEEL),
        (1.9,2.08,-.080,.78,[235,236,226],ROOF)]:
        center=centers+run*(x*lengths[:,None])
        out.boxes(center,height*z0,height*z1,lengths*.455,widths*beam,angles,m,c)
    for sign in (-1.,1.):
        glow=centers+side*widths[:,None]*(.358*sign)
        out.boxes(glow,height*1.50,height*1.74,lengths*.14,widths*.024,
                  angles,ACCENT,[240,189,114],0,155)
    tall=lengths>15.
    if np.any(tall):
        x=centers[tall]-.13*run[tall]*lengths[tall,None]
        out.boxes(x,height[tall]*2.08,height[tall]*2.83,
                  lengths[tall]*.243,widths[tall]*.55,angles[tall],ROOF,[194,206,213])
        out.boxes(x,height[tall]*2.82,height[tall]*3.03,
                  lengths[tall]*.243,widths[tall]*.55,angles[tall],STEEL,[65,92,105])
    out.boxes(centers,height*2.1,height*2.38,.19,.19,angles,LAMP,[255,208,161],0,194)


def marina(out):
    rng=np.random.default_rng(5084)
    # Three finger piers on each bank, leaving a free channel to the Hudson.
    boats=[]
    for bank in (-1,1):
        angle=-.198
        u,v=basis(angle)
        origin=np.array([2278.,2561.]) if bank<0 else np.array([2287.,2697.])
        D=-v*bank
        out.boxes(origin+u*34+D*3.,.24,1.1,77.,2.23,angle,QUAY,[130,116,91])
        for k in range(3):
            root=origin+u*(4.+k*27.)+D*3.
            length=44.-3*k
            out.boxes(root+length*.5*D,.36,1.,2.21,length,angle,QUAY,[135,119,102])
            for j in range(4):
                pos=root+D*(8.+j*9.4)
                out.boxes(pos,.74,1.94,.33,.33,angle,STEEL,[57,72,74])
                out.boxes(pos,1.92,2.13,.38,.38,angle,LAMP,[249,186,105],0,193)
                if j%2==0:
                    out.boxes(pos+u*5.,.67,.94,10.,.62,angle,STEEL,[119,126,126])
                if rng.random()<.89:
                    hull=rng.uniform(10.2,17.8)
                    site=pos+u*(2.3+.5*hull)+D*2.57
                    boats.append([*site,angle+np.pi*(j%2)+rng.uniform(-.03,.03),hull])
    # Larger yachts along the outer edge.
    boats.extend([[2254.1,2603.,1.414,25.4],[2249.,2570.,1.46,21.2],
                  [2260.,2664.,1.43,28.7],[2339.,2609.,1.27,16.4],
                  [2360.,2658.,1.33,23.4]])
    a=np.array(boats)
    motorboats(out,a[:,:2],a[:,2],a[:,3],440)
    out.boxes([[2265.1,2618.1],[2268.1,2644.9]],GRADE,7.32,1.5,1.4,.17,
              STEEL,[94,101,99])
    for pos,rgb in [([2265.1,2618.1],[242,62,35]),([2268.1,2644.9],[47,254,143])]:
        out.boxes(pos,7.31,8.15,.92,.92,.16,BEACON,rgb,0,243)


def ferry(out,site,theta,scale):
    # Two rounded ends, bumper rails and an open glazed passenger deck.
    u,v=basis(theta)
    origin=np.asarray(site)
    def point(x,y):
        return origin+u*x*scale+v*y*scale
    def box(x,y,w,d,z,h,m,rgb,l=0):
        out.boxes(point(x,y),z*scale,(z+h)*scale,w*scale,d*scale,theta,m,rgb,0,l)
    ends=[]
    for x,angle in ((29.,0.),(-29.,np.pi)):
        ends.extend(point(x+7*np.cos(a),9*np.sin(a))
                    for a in np.linspace(angle-np.pi*.5,angle+np.pi*.5,10))
    h=sh.Polygon(ends)
    out.block(h,-.68,2.50*scale,STEEL,[48,63,68],top=[118,114,106])
    out.block(h.buffer(.2),1.36*scale,1.91*scale,STEEL,[29,35,38],top=[53,61,66])
    for z in (2.56,6.28):
        box(0,0,62,17.6,z,3.68,STEEL,[70,87,94])
        box(0,0,65,18.7,z,1.12,STEEL,[226,126,62])
        box(0,0,65,18.8,z+3.15,.55,STEEL,[226,154,72])
        for sign in (-1.,1.):
            for x in np.arange(-29.,29.,2.45):
                box(x,sign*8.83,1.89,.18,z+1.45,1.54,ACCENT,[255,211,149],133)
            box(0,sign*9.3,63,.16,z+3.13,.09,LAMP,[255,208,131],134)
    box(0,0,63,18.7,9.92,.46,ROOF,[159,159,147])
    for edge in (-1.,1.):
        box(edge*23.,0.,8.5,10.,10.2,2.3,STEEL,[220,134,70])
        box(edge*23.,0.,8.15,9.8,12.44,1.56,STEEL,[72,105,117])
        box(edge*23.,0.,8.72,10.65,14.,.49,ROOF,[235,197,148])
        box(edge*23.,0.,.34,.36,14.42,1.68,STEEL,[136,138,134])
        box(edge*23.,0.,.46,.49,16.04,.51,LAMP,[255,226,164],202)
        for side in (-1.,1.):
            box(edge*6.,side*4.6,3.57,3.1,10.37,4.24,STEEL,[176,97,55])
            box(edge*6.,side*4.6,3.66,3.2,14.56,1.81,STEEL,[56,63,60])


def promenade(out):
    # Parallel paths and lights are offset onto the land side of the sea wall.
    route=np.array([[2166,1751],[2145,1869],[2157,1940],[2165,1968],
                    [2185,1990],[2230,1992],[2219,2051],[2186,2114],
                    [2192,2149],[2226,2322],[2252,2497],[2261,2543]])
    ribbon(out,route,3.123,5.38,QUAY,[147,132,115])
    edge=route.copy()+[5,-1]
    ribbon(out,edge,3.122,2.68,TREE,[71,90,66])
    xy,n,az=linear(route,11.4)
    columns(out,xy+n*.91,7.5,night=174,size=.44)
    # Extra canopy row on the seaward verge.
    from coast import canopies
    rng=np.random.default_rng(6500)
    canopies(out,xy-n*4.,rng.uniform(7.,11.,len(xy)),rng)
    # The two piers descend from the main waterfront to the harbor ferries.
    ferry(out,[2677.8,1206.],1.948,.88)
    ferry(out,[2590.,1229.],1.33,.82)


def decorate(out):
    atrium(out)
    marina(out)
    promenade(out)
