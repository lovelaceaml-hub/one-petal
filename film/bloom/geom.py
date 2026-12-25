"""Geometry for the bloom and ending sections: blossom, sprays, cherry tree, temple, land. Units are metres.
World axes: +y points into the building (compass 208), +x is the viewer's right (compass 298), z is up.
The centre of the hero petal is the world origin, so float precision is best where the lens is closest."""
import bpy, math, functools, numpy as np
from scipy.interpolate import PchipInterpolator as Pc

# ---------------------------------------------------------------- mesh helpers
class Acc:
    """Collects vertices, faces (tris or quads), per corner uv and a material index per face."""
    def __init__(s): s.V=[];s.F=[];s.UV=[];s.M=[];s.C=[];s.n=0;s.smooth=[]
    def add(s,V,F,uv=None,mat=0,col=None,smooth=True):
        V=np.asarray(V,np.float64).reshape(-1,3); F=np.asarray(F,np.int64)
        if F.ndim==1: F=F.reshape(-1,4)
        if F.shape[1]==3: F=np.concatenate([F,F[:,2:3]],1); tri=True
        s.V.append(V); s.F.append(F+s.n); s.n+=len(V)
        s.UV.append(np.zeros((len(V),2)) if uv is None else np.asarray(uv,float).reshape(-1,2))
        s.C.append(np.ones((len(V),3)) if col is None else np.broadcast_to(np.asarray(col,float),(len(V),3)))
        s.M.append(np.full(len(F),mat,np.int32)); s.smooth.append(np.full(len(F),smooth,bool))
    def mesh(s,name,mats):
        V=np.concatenate(s.V);F=np.concatenate(s.F);UV=np.concatenate(s.UV);C=np.concatenate(s.C);M=np.concatenate(s.M);S=np.concatenate(s.smooth)
        istri=F[:,2]==F[:,3]; cnt=np.where(istri,3,4); st=np.concatenate([[0],np.cumsum(cnt)[:-1]])
        keep=np.ones(F.shape,bool); keep[istri,3]=False; L=F[keep]
        me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel())
        me.loops.add(len(L)); me.loops.foreach_set('vertex_index',L.astype(np.int32))
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',st.astype(np.int32))
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index',M); me.polygons.foreach_set('use_smooth',S)
        uvl=me.uv_layers.new(name='UVMap'); uvl.uv.foreach_set('vector',UV[L].astype(np.float32).ravel())
        ca=me.attributes.new('Col','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.concatenate([C,np.ones((len(C),1))],1).astype(np.float32).ravel())
        me.update(calc_edges=True); return me
def obj(me,col,M=None,name=None):
    o=bpy.data.objects.new(name or me.name,me); col.objects.link(o)
    if M is not None: o.matrix_world=M
    return o
def norm(a): a=np.asarray(a,float); return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def frame_from(z,hint=(0.13,0.31,0.94)):
    """3x3 matrix whose columns are x,y,z axes with z along the given direction."""
    z=norm(z); x=np.cross(np.asarray(hint,float),z)
    if np.linalg.norm(x)<1e-6: x=np.cross((1,0,0),z)
    x=norm(x); return np.stack([x,np.cross(z,x),z],1)
def rotz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def rotx(a): c,s=math.cos(a),math.sin(a); return np.array([[1.,0,0],[0,c,-s],[0,s,c]])
def roty(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1.,0],[-s,0,c]])
def grid_faces(nr,nc): # quads of a grid with nr x nc vertices
    i=np.arange(nr-1)[:,None]*nc+np.arange(nc-1)[None]; i=i.ravel(); return np.stack([i,i+1,i+nc+1,i+nc],1)
def tube(P,R,k=6):
    """Tube along polyline P with radii R."""
    P=np.asarray(P,float); R=np.asarray(R,float); n=len(P); T=norm(np.gradient(P,axis=0)); h=np.array([.2,.31,.93])
    if abs(T.mean(0)@h)>.9: h=np.array([.95,.1,.3])
    A=norm(np.cross(T,h)); B=np.cross(T,A); a=np.arange(k)*2*math.pi/k
    V=P[:,None]+R[:,None,None]*(A[:,None]*np.cos(a)[None,:,None]+B[:,None]*np.sin(a)[None,:,None])
    i=np.arange(n-1)[:,None]*k; j=np.arange(k)[None]; q=(j+1)%k
    F=np.stack([i+j,i+q,i+k+q,i+k+j],-1).reshape(-1,4); return V.reshape(-1,3),F
def box(x0,y0,z0,x1,y1,z1):
    V=np.array([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],float)
    return V,np.array([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def ico(sub=1):
    t=(1+5**.5)/2
    V=[(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    F=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    V=[np.array(v,float)/math.hypot(1,t) for v in V]
    for _ in range(sub):
        c={};G=[]
        def mid(a,b):
            k=(min(a,b),max(a,b))
            if k not in c: V.append(norm(V[a]+V[b])); c[k]=len(V)-1
            return c[k]
        for a,b,d in F:
            x,y,z=mid(a,b),mid(b,d),mid(d,a); G+=[(a,x,z),(b,y,x),(d,z,y),(x,y,z)]
        F=G
    return np.array(V),np.array(F)

# ---------------------------------------------------------------- blossom
L_P,W_P=.0134,.0133              # petal length and width
R0=.0016                         # radius of the receptacle where petals attach
S_C=.56                          # position along the petal that sits at the world origin
_hw=Pc([0,.06,.18,.34,.5,.64,.78,.9,1],[.13,.23,.54,.82,.96,1.0,.93,.74,.44])
def petal_xyz(s,v,ph=0.,cup=1.):
    """Petal surface. s runs base to tip 0..1, v across -1..1. Returns x across, y outward, z toward the viewer."""
    s=np.asarray(s,float); v=np.asarray(v,float)
    e=.105*np.exp(-(v/.17)**2)+.05*v**2
    x=.5*W_P*_hw(s)*v*(1+.02*np.sin(3*s*math.pi+ph)); y=L_P*(s-e*s**4)
    z=cup*L_P*(.50*s-.30*s*s+.02*s**3)+cup*13*x*x*(.6+.4*s)+.00022*s**3*np.sin(5.2*v+ph)*(.3+v*v)
    return np.stack([x,y,z],-1)
PET_TW=math.radians(9)
def petal_mesh_pts(k,ns,nv,seed=0,cup=1.):
    r=np.random.default_rng(100*seed+k); s=np.linspace(0,1,ns)**.92; v=np.sin(np.linspace(-1,1,nv)*1.35)/math.sin(1.35)
    S,Vv=np.meshgrid(s,v,indexing='ij'); ph=0. if k==0 else r.uniform(0,6.28)
    P=petal_xyz(S,Vv,ph,cup*(1 if k==0 else r.uniform(.85,1.2))).reshape(-1,3)
    return petal_place(P,k,0. if k==0 else r.normal(0,.05)),np.stack([Vv.ravel()*.5+.5,S.ravel()],1),grid_faces(ns,nv)
def petal_place(P,k,jit=0.):
    """Petal space to flower space (flower axis +z, petal 0 along +y)."""
    P=np.asarray(P,float)@roty(PET_TW).T; P=P+np.array([0,R0,.0006]); return P@rotz(k*2*math.pi/5+jit).T
def hero_frame():
    """Centre, normal and tip direction of petal 0 in flower space."""
    f=lambda s,v: petal_place(petal_xyz(np.array([s]),np.array([v])),0)[0]
    e=1e-4; c=f(S_C,0); ds=norm(f(S_C+e,0)-f(S_C-e,0)); dv=norm(f(S_C,e)-f(S_C,-e)); n=norm(np.cross(dv,ds)); return c,n,ds
def flower(acc,M,O,ns=5,nv=5,seed=0,stam=0,sepal=False,ped=None,scale=1.,skip=None,only=None,cup=1.,mats=(0,1,2,3),stacc=None):
    """Add a flower. M is 3x3 (columns are axes), O is the origin. mats: petal, filament, anther, green or red calyx."""
    T=lambda P:(np.asarray(P)*scale)@M.T+O
    for k in range(5):
        if (skip is not None and k==skip) or (only is not None and k!=only): continue
        P,uv,F=petal_mesh_pts(k,ns,nv,seed,cup); acc.add(T(P),F,uv,mats[0])
    if only is not None: return
    r=np.random.default_rng(seed+7)
    a=np.arange(16)*math.pi/8; ring=lambda q,z: np.stack([q*np.cos(a),q*np.sin(a),0*a+z],1); C=np.concatenate([[[0,0,.0006]],ring(.0008,.0007),ring(.0015,.0007),ring(.0021,.0008)]); uv=np.concatenate([np.tile([.5,.0],(17,1)),np.tile([.5,.02],(16,1)),np.tile([.5,.05],(16,1))])
    acc.add(T(C),np.array([(0,i+1,(i+1)%16+1) for i in range(16)]),uv[:len(C)],mats[0]); q_=np.arange(16); acc.F.append(np.concatenate([np.stack([q_+1+o,(q_+1)%16+1+o,(q_+1)%16+17+o,q_+17+o],1) for o in (0,16)])+acc.n-len(C)); acc.M.append(np.full(32,mats[0],np.int32)); acc.smooth.append(np.ones(32,bool))
    if stam: # sepals fill the gaps between the petal claws
        S,Vv=np.meshgrid(np.linspace(0,1,6),np.linspace(-1,1,5),indexing='ij'); y=.0010+S*.0082; x=Vv*.0021*np.sin(math.pi*np.minimum(.16+.84*S,1))**.8; z=-.0004+.40*y-14*y*y+8*x*x
        for k in range(5): acc.add(T(np.stack([x,y,z],-1).reshape(-1,3)@rotz((k+.5)*2*math.pi/5).T),grid_faces(6,5),np.stack([Vv.ravel()*.5+.5,S.ravel()],1),mats[3])
    keep=acc; acc=stacc or acc            # the hero flower keeps its stamens apart so that their shadows can be left out
    if stam:
        iv,jf=ico(1 if stam>14 else 0)
        for i in range(stam):
            az=2*math.pi*(i*.381966*1.0)+r.normal(0,.15); th=math.radians(r.uniform(12,50) if i%3 else r.uniform(6,28)); ln=r.uniform(.0052,.0085)
            d=np.array([math.sin(th)*math.cos(az),math.sin(th)*math.sin(az),math.cos(th)]); q=np.linspace(0,1,5 if stam>14 else 3)[:,None]
            P=np.array([d[0]*.0009,d[1]*.0009,.0008])+q*ln*d+np.array([0,0,.0010])*q*q
            V,F=tube(P,np.full(len(q),.00011),5 if stam>14 else 3); acc.add(T(V),F,None,mats[1])
            acc.add(T(iv*np.array([.00042,.00042,.00055])@frame_from(d+r.normal(0,.4,3)).T+P[-1]),jf,None,mats[2])
        V,F=tube(np.array([[0,0,.0008],[0,.0002,.004],[0,.0001,.0082]]),[.00022,.00016,.00013],5); acc.add(T(V),F,None,mats[1])
    acc=keep
    if ped is not None or sepal:
        V,F=tube(np.array([[0,0,.0004],[0,0,-.002],[0,0,-.0055],[0,0,-.007]]),[.0021,.0015,.0011,.0006],7); acc.add(T(V),F,None,mats[3])
    if ped is not None: # pedicel back to the cluster node, a gentle curve in world space
        a0=T(np.array([[0,0,-.0068]]))[0]; b0=np.asarray(ped,float); ax=M[:,2]; m=(a0+b0)/2-ax*np.linalg.norm(a0-b0)*.18; q=np.linspace(0,1,6)[:,None]
        V,F=tube((1-q)**2*a0+2*q*(1-q)*m+q*q*b0,np.full(6,.00055),5); acc.add(V,F,None,mats[3])
def cluster(acc,node,out,rng,nfl,ns,nv,stam,ped_len=.024,ped=True,avoid=None):
    """An umbel: flowers on short stalks fanning from one node."""
    B=frame_from(out)
    for i in range(nfl):
        az=2*math.pi*(i+rng.uniform(-.2,.2))/nfl; th=math.radians(rng.uniform(35,75)) if i else math.radians(rng.uniform(0,25))
        d=B@np.array([math.sin(th)*math.cos(az),math.sin(th)*math.sin(az),math.cos(th)]); L=ped_len*rng.uniform(.8,1.3); c=node+d*L
        ax=norm(d+rng.normal(0,.22,3)); 
        if avoid is not None and avoid(c): continue
        flower(acc,frame_from(ax,rng.normal(0,1,3))@rotz(rng.uniform(0,6.28)),c,ns,nv,int(rng.integers(1,40)),stam,ped=node if ped else None,scale=rng.uniform(.9,1.08))
def spray_mesh(seed,mats,length=1.05,ncl=70,ns=4,nv=3):
    """A flowering branch tip, about a metre long, growing along +z. All flowers, no leaves."""
    r=np.random.default_rng(seed); A=Acc(); tw=[]
    n=9; q=np.linspace(0,1,n); main=np.stack([.05*np.sin(q*3+seed),.05*np.cos(q*2.3+seed)-.05,q*length],1); tw.append((main,.010))
    for i in range(6):
        b=main[int(1+i*1.15)]; az=i*2.4+r.uniform(-.4,.4); el=math.radians(r.uniform(28,58)); L=length*r.uniform(.28,.5)*(1-.06*i)
        d=np.array([math.sin(el)*math.cos(az),math.sin(el)*math.sin(az),math.cos(el)]); p=np.linspace(0,1,6)[:,None]
        tw.append((b+p*L*d+p*p*L*np.array([0,0,.18])+np.cumsum(r.normal(0,.006,(6,3)),0),.006))
    lens=np.array([np.linalg.norm(np.diff(p,axis=0),axis=1).sum() for p,_ in tw]); w=lens/lens.sum()
    for P,rad in tw: V,F=tube(P,np.linspace(rad,rad*.35,len(P)),5); A.add(V,F,None,4)
    for i in range(ncl):
        P,_=tw[r.choice(len(tw),p=w)]; u=r.uniform(.12,1)*(len(P)-1); j=min(int(u),len(P)-2); c=P[j]+(P[j+1]-P[j])*(u-j); t=norm(P[j+1]-P[j])
        o=norm(np.cross(t,r.normal(0,1,3))+.35*t); cluster(A,c+o*.004,o,r,int(r.integers(4,7)),ns,nv,0,ped_len=.030,ped=False)
    # a small dark pink eye in each flower comes from the uv gradient, so stamens are not needed at this size
    return A.mesh('spray%d'%seed,mats)

# ---------------------------------------------------------------- tree
def tree(seed,height=11.):
    """Somei-yoshino habit: short trunk, a few wide limbs, broad crown. Returns branch tubes and spray places."""
    r=np.random.default_rng(seed); br=[];sp=[]; k=height/11.
    tr=np.array([[0,0,-.3],[.03,.02,.5],[-.04,.05,1.2],[.03,.0,1.9],[.05,.02,2.3]])*k; br.append((tr,np.array([.36,.27,.24,.23,.22])*k))
    def limb(p,az,el,L,rad,n,droop,lev):
        d=np.array([math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)]); P=[p]; st=L/n
        for i in range(n):
            d=norm(d+r.normal(0,.11,3)+np.array([0,0,droop])); P.append(P[-1]+d*st)
        P=np.array(P); R=np.linspace(rad,rad*.28,n+1); br.append((P,R)); T=norm(np.gradient(P,axis=0))
        if lev==0:
            for i in range(2,n+1):
                for sgn in ((1,-1) if i%2 else (0,)):
                    a=az+sgn*r.uniform(.6,1.25)+r.normal(0,.2); e=el*.5+r.uniform(-.15,.55)
                    limb(P[i],a,e,k*r.uniform(1.0,2.1)*(1.15-.45*i/n),rad*.34,5,-.035,1)
            for i in range(2,n+1): sp.append((P[i],norm(T[i]*.6+r.normal(0,.6,3)+np.array([0,0,.35]))))
        else:
            for i in range(1,n+1):
                sp.append((P[i],norm(T[i]+r.normal(0,.45,3)+np.array([0,0,.10]))))
    nl=6
    for i in range(nl): limb(tr[-1]-np.array([0,0,.1*(i%3)]),i*2*math.pi/nl+r.uniform(-.25,.25),math.radians(r.uniform(22,44)),k*r.uniform(5.2,6.4),.125*k,8,-.015,0)
    for i in range(3): limb(tr[-1],i*2.1+.5,math.radians(r.uniform(56,70)),k*r.uniform(5.2,6.2),.12*k,8,-.03,0)
    for i in range(5): limb(tr[-1],i*2*math.pi/5+.9,math.radians(r.uniform(42,58)),k*r.uniform(4.6,5.6),.10*k,7,-.03,0)
    return br,sp

# ---------------------------------------------------------------- temple, in building space: front centre on the ground is (0,0,0)
R_F,W_F,Z0,H_G=88.,53.,2.8,36.                # facade radius, chord width, glass foot, glass height (solved from the official photo)
Z1=Z0+H_G
LINES=[1.,.967,.933,.873,.828,.773,.728,.676,.627,.568,.524,.482,.448,.407,.361,.325,.275,.224]
CUT=(-14.,13.)                                # the open stretch under the roof canopy
def arc(x,off=0.):
    """Facade point: arc length like coordinate x (chord metres) and offset outward toward the viewer."""
    a=np.arcsin(np.asarray(x,float)/R_F); return np.stack([(R_F+off)*np.sin(a),R_F-(R_F+off)*np.cos(a)],-1)
def arc_band(A,x0,x1,z0,z1,o0,o1,mat,col=None,n=None):
    """A bar that follows the curve, from offset o0 (inner) to o1 (outer)."""
    n=n or max(2,int(abs(x1-x0)/1.5)+1); xs=np.linspace(x0,x1,n); a=arc(xs,o0); b=arc(xs,o1)
    z=lambda p,h:np.concatenate([p,np.full((n,1),h)],1)
    V=np.stack([z(a,z0),z(b,z0),z(b,z1),z(a,z1)],1).reshape(-1,3); i=np.arange(n-1)[:,None]*4; F=[]
    for j in range(4): q=(j+1)%4; F.append(np.concatenate([i+j,i+4+j,i+4+q,i+q],1))
    F=np.concatenate(F+[np.array([[0,1,2,3]]),np.array([[0,3,2,1]])+(n-1)*4]); A.add(V,F,None,mat,col,False)
def green_top(x):
    return Z0+H_G*np.interp(x,[-26.5,-10,4,26.5],[.176,.112,.128,.178])
def temple(col,M):
    """M: dict of materials. Returns nothing, links objects."""
    r=np.random.default_rng(3); mats=[M['glass'],M['white'],M['tan'],M['green'],M['grey'],M['dark'],M['roof'],M['sign'],M['soffit']]; GL,WH,TA,GR,GY,DK,RO,SI,SO=range(9)
    A=Acc(); pitch=1.52; nx=35; xe=np.linspace(-26.5,26.5,nx+1); zs=[Z0+H_G*f for f in LINES]
    for i in range(nx):
        xm=(xe[i]+xe[i+1])/2; rows=[z for z in zs if not(CUT[0]<xm<CUT[1] and z>Z0+H_G*.94)]+[None]
        for j in range(len(rows)-1):
            zt=rows[j]; zb=rows[j+1]
            t=r.normal(0,.0035,3); p=arc(np.array([xe[i],xe[i+1]]))
            lo=[zb,zb] if zb is not None else list(green_top(np.array([xe[i],xe[i+1]])))
            if zt<=max(lo): continue
            nrm=np.array([0,-1,0]); d=lambda sx,sz: sx*t[0]+sz*t[1]
            V=[(p[0,0],p[0,1]+d(-1,-1),lo[0]),(p[1,0],p[1,1]+d(1,-1),lo[1]),(p[1,0],p[1,1]+d(1,1),zt),(p[0,0],p[0,1]+d(-1,1),zt)]
            A.add(V,[(0,1,2,3)],None,GL,np.full(3,r.uniform(.82,1.12)),False)
        g=green_top(np.array([xe[i],xe[i+1]])); p=arc(np.array([xe[i],xe[i+1]])); cuts=[0,.36,.7,1]
        for j in range(3):
            q=lambda f: Z0+(g-Z0)*f
            a,b=q(cuts[j]),q(cuts[j+1]); t=r.normal(0,.003,2)
            A.add([(p[0,0],p[0,1]+t[0],a[0]),(p[1,0],p[1,1]+t[1],a[1]),(p[1,0],p[1,1]-t[0],b[1]),(p[0,0],p[0,1]-t[1],b[0])],[(0,1,2,3)],None,GR,np.full(3,r.uniform(.8,1.15)),False)
    # white horizontal lines
    for f in LINES[1:]:
        z=Z0+H_G*f
        if f>.94: arc_band(A,-26.5,CUT[0],z-.09,z+.09,-.05,.22,WH); arc_band(A,CUT[1],26.5,z-.09,z+.09,-.05,.22,WH)
        else: arc_band(A,-26.5,26.5,z-.09,z+.09,-.05,.22,WH)
    xs=np.linspace(-26.5,26.5,40)
    for a,b in zip(xs[:-1],xs[1:]): # slanting white line over the green glass
        p=arc(np.array([a,b]),-.05); q=arc(np.array([a,b]),.24); z=green_top(np.array([a,b]))
        V=[(p[0,0],p[0,1],z[0]-.1),(q[0,0],q[0,1],z[0]-.1),(q[0,0],q[0,1],z[0]+.1),(p[0,0],p[0,1],z[0]+.1),(p[1,0],p[1,1],z[1]-.1),(q[1,0],q[1,1],z[1]-.1),(q[1,0],q[1,1],z[1]+.1),(p[1,0],p[1,1],z[1]+.1)]
        A.add(V,[(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],None,WH,None,False)
    # inner body so nothing is hollow, and jambs of the open stretch
    n=36; xs=np.linspace(-26.4,26.4,n); f=arc(xs,-.6); zt=Z0+H_G*.93
    V=np.concatenate([np.c_[f,np.zeros(n)],np.c_[f,np.full(n,zt)],np.c_[xs,np.full(n,15.5),np.full(n,zt)],np.c_[xs,np.full(n,15.5),np.zeros(n)]]); i=np.arange(n-1)
    A.add(V,np.concatenate([np.stack([i,i+1,i+1+n,i+n],1),np.stack([i+n,i+1+n,i+1+2*n,i+2*n],1),np.stack([i+2*n,i+1+2*n,i+1+3*n,i+3*n],1)]),None,GY,None,False)
    A.add(*box(-26.3,4.2,zt,CUT[0]-.05,4.6,Z1),None,WH,None,False); A.add(*box(CUT[1]+.05,3.6,zt,26.3,4.0,Z1),None,WH,None,False)
    for x in CUT:
        y=arc(x)[1]; A.add(*box(x-.12,y-.05,zt,x+.12,y+3.5,Z1),None,WH,None,False)
    # roof canopy: curved front fascia, soffit strip and open slats back to a straight beam
    zc=Z1+.15; arc_band(A,-26.6,26.6,zc,zc+1.15,-.5,1.5,WH); arc_band(A,-26.6,26.6,zc-.02,zc,-3.2,1.45,SO)
    arc_band(A,-26.6,26.6,zc,zc+.5,-3.3,-.5,WH); A.add(*box(-26.6,12.2,zc,26.6,13.4,zc+1.0),None,WH,None,False)
    for x in np.arange(-25.6,26,2.33):
        y=arc(x,-3)[1]; A.add(*box(x-.38,y,zc+.08,x+.38,12.3,zc+.72),None,WH,None,False)
    for x in (-9.5,-1.,7.5):
        y=arc(x,-1.6)[1]; a=np.linspace(0,2*math.pi,13)[:-1]; V=np.concatenate([np.c_[x+.38*np.cos(a),y+.38*np.sin(a),np.full(12,h)] for h in (zt,zc)]); i=np.arange(12); A.add(V,np.stack([i,(i+1)%12,(i+1)%12+12,i+12],1),None,WH)
    # side walls: tall flat white blade at the right, white frame with openings at the left
    ye=float(arc(26.5)[1])
    A.add(*box(26.55,ye-1.6,0,27.55,16.5,Z0+H_G*1.062),None,WH,None,False)
    for z in np.arange(4,Z0+H_G*1.05,2.05): A.add(*box(27.55,ye-1.55,z-.03,27.57,16.4,z+.03),None,GY,None,False)
    A.add(*box(-26.95,ye-.4,0,-26.55,15.5,Z1+.3),None,WH,None,False)
    A.add(*box(-32.2,ye-.6,0,-30.5,ye+.6,Z0+H_G*1.075),None,WH,None,False)
    for i in range(9):
        z=3.6+4.15*i; A.add(*box(-30.55,ye-.55,z-.42,-26.9,ye+.55,z+.42),None,WH,None,False)
    A.add(*box(-30.55,ye-.55,Z0+H_G*.985,-24.4,ye+.55,Z0+H_G*1.075),None,WH,None,False)
    # short white fins at the right end and, smaller, at the left
    for f in (.889,.785,.688,.585,.426,.304):
        z=Z0+H_G*f
        for dz,L in ((.62,3.5),(0,5.1),(-.55,3.5)): arc_band(A,26.5-L,26.5,z+dz-.14,z+dz+.14,.25,.85,WH,None,5)
        for dz,L in ((.62,1.7),(0,2.6),(-.55,1.7)): arc_band(A,-26.5,-26.5+L,z+dz-.12,z+dz+.12,.25,.85,WH,None,3)
    # plinth
    arc_band(A,-26.5,26.5,-.5,Z0,-.5,.35,WH,(.86,.86,.86))
    for x in (9.,13.,18.,22.): y=float(arc(x)[1]); A.add(*box(x-1.4,y-.42,0,x+1.4,y+.2,2.35),None,DK,None,False)
    # stone portal with steps
    px0,px1,pf,pz=-10.,4.,-3.6,17.2
    for b in ((px0,pf,0,px0+2.7,2,pz),(px1-2.9,pf,0,px1,2,pz),(px0+2.7,pf+.002,12.9,px1-2.9,2,pz-.002),(px0+2.7,pf+.4,8.1,px1-2.9,2,8.7)): A.add(*box(*b),None,TA,None,False)
    A.add(*box(px0+2.7,-.9,8.7,px1-2.9,-.7,12.9),None,GL,np.full(3,1.25),False)
    A.add(*box(px0+2.7,1.4,2.3,px1-2.9,1.6,8.1),None,DK,None,False); A.add(*box(-5.6,1.2,2.3,-1.2,1.4,5.4),None,M_GOLD(mats,M),None,False)
    A.add(*box(px0+2.2,pf-1.5,8.0,px1-2.4,pf+.5,8.45),None,WH,None,False)
    for i in range(14): A.add(*box(px0+2.7,pf-3.6+i*.38,-.2,px1-2.9+max(0,(8-i)*.12),1.4,.17*(i+1)),None,WH,(.80,.77,.72),False)
    # rear hall and penthouse, seen when the camera goes over the roof
    A.add(*box(-13,15.5,0,18,27,30),None,GY,None,False); A.add(*box(-21,27,0,24,66,25),None,GY,None,False); A.add(*box(-20.2,27.8,25,23.2,65.2,25.3),None,RO,None,False); A.add(*box(-12.4,16,30,17.4,26.6,30.2),None,RO,None,False)
    A.add(*box(-26.2,6,zt,26.2,15.4,zt+.15),None,RO,None,False)
    for i in range(6):
        for s in (-1,1): xx=1.5+s*16.5; A.add(*box(xx-4.4,31+i*5.4,25.3,xx+4.4,34.6+i*5.4,26.1),None,WH,None,False)
    # slim mast: on the back right edge of the main roof, so no roof edge or beam ever lies behind it and it can never read as a cross
    A.add(*box(25.0,14.7,zt,25.3,15.5,48.2),None,WH,None,False); A.add(*box(25.3,14.8,zt,25.52,15.4,45.6),None,GY,None,False)
    obj(A.mesh('temple',mats+[M['gold']]),col)
def M_GOLD(mats,M): return len(mats)
def text_mesh(body,font,size,width,z,x0,depth,M,col,curved=True,y=None,off=.3,name='sign',weight=0.):
    """Real letter geometry, set along the facade curve (or flat at y)."""
    cu=bpy.data.curves.new(name,'FONT'); cu.body=body; cu.font=font; cu.size=size; cu.extrude=depth; cu.offset=weight; cu.resolution_u=3
    o=bpy.data.objects.new(name,cu); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    n=len(me.vertices); V=np.empty(n*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3).astype(float)
    x=V[:,0]-V[:,0].min(); k=width/x.max(); X=x0+x*k; Zv=V[:,1]+z; o=V[:,2]
    if curved: p=arc(X); a=np.arcsin(np.clip(X/R_F,-1,1)); N=np.stack([np.sin(a),-np.cos(a)],1); XY=p+N*(off+o)[:,None]
    else: XY=np.stack([X,y-off-o],1)
    me.vertices.foreach_set('co',np.c_[XY,Zv].astype(np.float32).ravel()); me.materials.clear(); me.materials.append(M); me.update(); return obj(me,col,name=name)

# ---------------------------------------------------------------- land around the temple, building space
WEST=np.array([.883,.469]); SOUTH=np.array([-.469,.883])
def hsm(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
@functools.lru_cache(None)
def _grid(seed): return np.random.default_rng(seed).random((256,256))
def _noise2(x,y,seed):
    """Smooth value noise, numpy."""
    G=_grid(seed); xi=np.floor(x).astype(int); yi=np.floor(y).astype(int); fx=x-xi; fy=y-yi; fx=fx*fx*fx*(fx*(fx*6-15)+10); fy=fy*fy*fy*(fy*(fy*6-15)+10)
    g=lambda i,j:G[(xi+i)&255,(yi+j)&255]; return (g(0,0)*(1-fx)+g(1,0)*fx)*(1-fy)+(g(0,1)*(1-fx)+g(1,1)*fx)*fy
def fbm(x,y,seed,o=5):
    s=0;a=.5
    for i in range(o): s=s+a*_noise2(x*2**i+17*i,y*2**i-9*i,seed+i); a*=.5
    return s
def land_h(x,y):
    w=x*WEST[0]+y*WEST[1]; s=x*SOUTH[0]+y*SOUTH[1]
    near=40*np.exp(-(((x+215)/125)**2+((y-150)/170)**2))+26*np.exp(-(((x+120)/90)**2+((y-250)/120)**2))+62*np.exp(-(((x+640)/330)**2+((y-620)/330)**2))
    rid=lambda k,sd,a,b: np.clip(1-np.abs(2*fbm(w/k+a,s/(k*1.25)+b,sd)-1)-.45,0,1)**1.2
    far=(112*rid(760,11,3.1,7.7)+50*rid(330,17,1.3,2.9))*hsm(w,150,620)*(1-hsm(w,1900,2700))*(1-.35*hsm(w,900,2200))*(1-.62*np.exp(-(s/480)**2))
    behind=190*rid(1300,29,31,5)*hsm(np.hypot(x,y),700,1800)*(1-hsm(w,100,700))
    flat=1-np.exp(-((np.maximum(np.abs(x-5)-70,0)/45)**2+(np.maximum(np.abs(y+12)-75,0)/45)**2))
    h=(near+far+behind)*flat; coast=2700+600*(fbm(s/2300+.3,w*0+.5,41)-.5)*2; h=h-70*hsm(w,coast-350,coast+350); return h,w,s,coast

def crown(seed,n=300):
    """A loose tree crown: a dark core and many small leaf patches. Unit radius. Returns V, quads, shade per vertex."""
    r=np.random.default_rng(seed); d=norm(r.normal(0,1,(n,3))); d[:,2]=np.abs(d[:,2])*1.0-.25; d=norm(d); lump=1+.22*np.sin(d[:,0]*5+seed)*np.cos(d[:,1]*4.3+seed*2); c=d*(lump*r.uniform(.72,1.02,n))[:,None]
    nn=norm(d+r.normal(0,.55,(n,3))); a=norm(np.cross(nn,r.normal(0,1,(n,3)))); b=np.cross(nn,a); s=r.uniform(.075,.15,n)[:,None]
    V=np.stack([c-a*s-b*s*.6,c+a*s*.7-b*s,c+a*s+b*s*.6,c-a*s*.6+b*s],1).reshape(-1,3); F=np.arange(4*n).reshape(-1,4); sh=np.repeat(np.clip(.62+.38*c[:,2]+r.uniform(-.16,.16,n),.3,1.25),4)
    I,J=ico(0); J=np.concatenate([J,J[:,2:3]],1); return np.concatenate([V,I*.80]),np.concatenate([F,J+4*n]),np.concatenate([sh,np.full(len(I),.38)])

def grove(seed,n=17,rad=25.):
    """A patch of wood: many crowns of mixed early April colour, brown, olive, a rare pale wild cherry."""
    r=np.random.default_rng(seed); A=Acc(); CR=[crown(seed*7+i) for i in range(5)]
    for i in range(n):
        q=rad*math.sqrt((i+.5)/n); a=i*2.39996+r.normal(0,.2); k=r.uniform(4.2,7.0); u=r.random(); c=np.array([.42,.335,.19]) if u<.45 else np.array([.30,.35,.145]) if u<.78 else np.array([.44,.44,.18]) if u<.982 else np.array([.62,.50,.52])
        V,F,sh=CR[i%5]; A.add((V@rotz(r.uniform(0,6.28)).T)*[k*r.uniform(.85,1.15),k,k*r.uniform(.8,1.05)]+[q*math.cos(a),q*math.sin(a),k*.62],F,None,0,c*r.uniform(.75,1.3)*sh[:,None],False)
    return A
