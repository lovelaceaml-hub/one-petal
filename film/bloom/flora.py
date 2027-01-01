"""Somei-yoshino: petals, flowers, buds, umbels. Built in millimetres, handed to Blender in metres.
Flower space: the axis is +z, petal 0 points along +y, the mouth of the calyx cup is at z=0."""
import math, functools, numpy as np
import ptex as T
MM=1e-3
# ------------------------------------------------------------ small tools
def norm(a): a=np.asarray(a,float); return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def frame_from(z,hint=(0.13,0.31,0.94)):
    z=norm(z); x=np.cross(np.asarray(hint,float),z)
    if np.linalg.norm(x)<1e-6: x=np.cross((1,0,0),z)
    x=norm(x); return np.stack([x,np.cross(z,x),z],1)
def rotz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def rotx(a): c,s=math.cos(a),math.sin(a); return np.array([[1.,0,0],[0,c,-s],[0,s,c]])
def roty(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1.,0],[-s,0,c]])
def sstep(x,a,b): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
@functools.lru_cache(None)
def _g(seed): return np.random.default_rng(seed).random((512,512)).astype(np.float32)*2-1
def noise2(x,y,seed):
    G=_g(seed); x=np.asarray(x,float); y=np.asarray(y,float); xi=np.floor(x).astype(np.int64); yi=np.floor(y).astype(np.int64); fx=x-xi; fy=y-yi; fx=fx*fx*fx*(fx*(fx*6-15)+10); fy=fy*fy*fy*(fy*(fy*6-15)+10)
    g=lambda i,j:G[(xi+i)&511,(yi+j)&511]; return (g(0,0)*(1-fx)+g(1,0)*fx)*(1-fy)+(g(0,1)*(1-fx)+g(1,1)*fx)*fy
def noise1(x,seed): return noise2(x,np.full_like(np.asarray(x,float),.37+seed%7),1000+seed)
def quads(nr,nc,wrap=False):
    j=np.arange(nc if wrap else nc-1); i=np.arange(nr-1)[:,None]*nc; k=(j+1)%nc; return np.stack([i+j,i+k,i+nc+k,i+nc+j],-1).reshape(-1,4)
class Mesh:
    """Collects vertices, quads (triangles repeat the last corner), two uv sets, a four value attribute and material numbers."""
    def __init__(s): s.V=[];s.F=[];s.U=[];s.W=[];s.A=[];s.M=[];s.N=[];s.n=0
    def add(s,V,F,mat=0,uv=None,uv2=None,at=None,nor=None):
        V=np.asarray(V,np.float64).reshape(-1,3); F=np.asarray(F,np.int64); n=len(V)
        if F.shape[1]==3: F=np.concatenate([F,F[:,2:3]],1)
        s.V.append(V.astype(np.float32)); s.F.append((F+s.n).astype(np.int32)); s.n+=n; z=np.zeros((n,2),np.float32)
        s.U.append(z if uv is None else np.asarray(uv,np.float32).reshape(-1,2)); s.W.append(z if uv2 is None else np.asarray(uv2,np.float32).reshape(-1,2))
        s.N.append(z.repeat(2,1)[:,:3] if nor is None else np.asarray(nor,np.float32).reshape(-1,3))        # zero: the shape itself gives the normal
        s.A.append(np.broadcast_to(np.asarray((0,0,0,1) if at is None else at,np.float32),(n,4)).copy()); s.M.append(np.full(len(F),mat,np.int32) if np.isscalar(mat) else np.asarray(mat,np.int32))
    def pack(s):
        c=lambda q:np.concatenate(q); return dict(V=c(s.V),F=c(s.F),U=c(s.U),W=c(s.W),A=c(s.A),M=c(s.M),N=c(s.N))
    def put(s,P,R=None,O=None,sc=1.,matmap=None):
        """Add a packed part, turned by R, scaled and moved to O."""
        V=P['V']*sc; V=V if R is None else V@np.asarray(R,float).T; V=V if O is None else V+np.asarray(O,float); s.V.append(V.astype(np.float32)); s.F.append(P['F']+s.n); s.n+=len(V)
        s.N.append(P['N'] if R is None else (P['N']@np.asarray(R,float).T).astype(np.float32))
        for a,b in ((s.U,'U'),(s.W,'W'),(s.A,'A')): a.append(P[b])
        s.M.append(P['M'] if matmap is None else np.asarray(matmap)[P['M']])
PLAIN=[False]                                                # leave out hairs and grains of pollen, where they are far smaller than a picture point
def to_blender(P,name,mats,scale=MM,shift=(0,0,0),fan=True):
    import bpy
    if isinstance(P,Mesh): P=P.pack()
    if PLAIN[0]: k=(P['M']!=HAI)&(P['M']!=POL); P=dict(P,F=P['F'][k],M=P['M'][k]); u=np.unique(P['F']); r=np.zeros(len(P['V']),np.int32); r[u]=np.arange(len(u),dtype=np.int32); P=dict({q:P[q][u] for q in 'VUWAN' if q in P},F=r[P['F']],M=P['M'])
    V,F=P['V'],P['F']; tri=F[:,2]==F[:,3]; cnt=np.where(tri,3,4); st=np.concatenate([[0],np.cumsum(cnt)[:-1]]).astype(np.int32); keep=np.ones(F.shape,bool); keep[tri,3]=False; L=F[keep]
    me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',((V-np.asarray(shift))*scale).astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index',L); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',st)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index',P['M']); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    for n_,u in ((('flat',P['U']),('fan',P['W'])) if fan else (('flat',P['U']),)): l=me.uv_layers.new(name=n_); l.uv.foreach_set('vector',u[L].ravel())
    a=me.attributes.new('tis','FLOAT_COLOR','POINT'); a.data.foreach_set('color',P['A'].ravel()); me.update(calc_edges=True); 'N' in P and np.any(P['N']) and me.normals_split_custom_set_from_vertices(P['N']); return me
def tube(P,R,k=8,hint=(.2,.31,.93),cap=True):
    P=np.asarray(P,float); R=np.broadcast_to(np.asarray(R,float),(len(P),)); n=len(P); Tn=norm(np.gradient(P,axis=0)); A=np.empty_like(P); h=np.asarray(hint,float); a=h-Tn[0]*(h@Tn[0]); A[0]=norm(a) if np.linalg.norm(a)>1e-3 else norm(np.cross(Tn[0],(1,0,0)))
    for i in range(1,n): a=A[i-1]-Tn[i]*(A[i-1]@Tn[i]); A[i]=norm(a)
    B=np.cross(Tn,A); t=np.arange(k)*2*math.pi/k; N=A[:,None]*np.cos(t)[None,:,None]+B[:,None]*np.sin(t)[None,:,None]; V=(P[:,None]+R[:,None,None]*N).reshape(-1,3); F=quads(n,k,True); uv=np.stack([np.tile(t/(2*math.pi),n),np.repeat(np.linspace(0,1,n),k)],1)
    if cap: V=np.concatenate([V,P[-1:]+Tn[-1:]*R[-1]*.6]); q=(n-1)*k; j=np.arange(k); F=np.concatenate([F,np.stack([q+j,q+(j+1)%k,np.full(k,n*k),np.full(k,n*k)],1)]); uv=np.concatenate([uv,[[.5,1]]])
    return V,F,uv,N.reshape(-1,3)
def sphere(nu,nv):
    u=np.linspace(0,math.pi,nu); v=np.arange(nv)*2*math.pi/nv; U,Vv=np.meshgrid(u,v,indexing='ij'); P=np.stack([np.sin(U)*np.cos(Vv),np.sin(U)*np.sin(Vv),-np.cos(U)],-1).reshape(-1,3); return P,quads(nu,nv,True)
OCT=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float); OCF=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
def _sub(V,F):
    V=list(map(np.array,V)); c={}; G=[]
    def m(a,b):
        k=(min(a,b),max(a,b))
        if k not in c: V.append(norm(V[a]+V[b])); c[k]=len(V)-1
        return c[k]
    for a,b,d in F: x,y,z=m(a,b),m(b,d),m(d,a); G+=[(a,x,z),(b,y,x),(d,z,y),(x,y,z)]
    return np.array(V),np.array(G)
OC1=_sub(OCT,OCF)
POLLEN=[1.,True]                                            # amount on the plainer flowers, round grains on the hero
def grains(C,r,rng,sub=True):
    """Pollen: tiny balls at C."""
    IV,IF=OC1 if sub else (OCT,OCF); C=np.asarray(C,float); n=len(C); R=r*rng.uniform(.82,1.15,n)[:,None,None]*np.stack([np.ones(n),rng.uniform(.8,1.,n),rng.uniform(.8,1.1,n)],1)[:,None]; V=(IV[None]*R+C[:,None]).reshape(-1,3); F=(IF[None]+np.arange(n)[:,None,None]*len(IV)).reshape(-1,3); return V,F
def hairs(P,N,rng,length,rad,lean=(0,0,0),seg=3,curl=.5):
    """Fine bent hairs that taper to a point."""
    n=len(P); N=norm(N+rng.normal(0,.35,(n,3))+np.asarray(lean)); L=length*rng.uniform(.45,1.25,n); side=norm(np.cross(N,rng.normal(0,1,(n,3)))); b=np.cross(N,side); t=np.linspace(0,1,seg+1); bend=rng.uniform(0,curl,n)
    C=P[:,None]+(N[:,None]*t[None,:,None]+side[:,None]*(bend[:,None]*t[None]**2)[...,None])*L[:,None,None]; r=rad*(1-t*.9); a=np.arange(3)*2*math.pi/3; O=side[:,None]*np.cos(a)[None,:,None]+b[:,None]*np.sin(a)[None,:,None]
    V=(C[:,:,None]+O[:,None]*r[None,:,None,None]).reshape(-1,3); F=(quads(seg+1,3,True)[None]+np.arange(n)[:,None,None]*(seg+1)*3).reshape(-1,4); return V,F
def scatter(V,F,n,rng):
    """Random points on a quad surface with normals."""
    a,b,c,d=V[F[:,0]],V[F[:,1]],V[F[:,2]],V[F[:,3]]; N=np.cross(c-a,d-b); ar=np.linalg.norm(N,axis=1); i=rng.choice(len(F),n,p=ar/ar.sum()); u,v=rng.random(n)[:,None],rng.random(n)[:,None]; return (a[i]*(1-u)+b[i]*u)*(1-v)+(d[i]*(1-u)+c[i]*u)*v,norm(N[i])
# ------------------------------------------------------------ petal
@functools.lru_cache(None)
def shape(k): return T.Shape(k)
class Form:
    """How a flat petal is bent: a shallow bowl, two or three broad folds, low irregular swellings between the veins, a quiet margin. No two alike."""
    def __init__(s,seed,open_=1.,hero=False):
        s.continuous_rim=hero
        r=np.random.default_rng(7000+seed); s.sd=seed%97; s.kx=r.uniform(.000,.066)*open_+(1-open_)*.20; s.b0=r.uniform(.02,.16)*open_; s.b1=r.uniform(-.70,.34)*open_+(1-open_)*1.55; s.b2=r.uniform(-.45,.50)*open_; s.fold=r.uniform(.9,2.1)
        s.ruf=r.uniform(.5,1.4); s.cru=r.uniform(.7,1.3); s.curl=r.uniform(-.9,1.7); s.ca=r.uniform(-2.4,2.4); s.gro=r.uniform(.04,.22); s.flip=0.
        if r.random()<.18 and not hero and open_>.8: s.flip=r.uniform(.4,1.0)*r.choice([-1,1])        # one side rolls over
        if hero: s.kx,s.b0,s.b1,s.b2,s.fold,s.ruf,s.cru,s.curl,s.ca,s.gro=.026,.10,-.12,-.10,1.15,.8,1.05,.75,1.1,.14
    def small(s,x,y,sh):
        U,V=T.fan(x,y); e=np.maximum(sh.edge(x,y),0); k=s.sd; q=sstep(y,-.5,4.5); th=np.arctan2(x,y-sh.cy)
        z=s.fold*(.30*noise2(V/4.4+k,U/9.+3,k)+.13*noise2(V/2.1+5,U/4.6+k,k+100))*q*(.55+.45*sstep(y,3,11))-s.gro*np.exp(-(V/.70)**2)*sstep(y,0,2)*(1-.75*sstep(y,6,11))            # broad folds, the line down the middle
        def edge(angle,depth):
            ripple=.150*noise2(angle*2.3+9,depth*.12+k,k+200)+.035*noise2(angle*6.1+2,depth*.30+k,k+300)
            return s.ruf*np.exp(-depth/1.7)*ripple, s.curl*.32*np.exp(-depth/1.6)*np.exp(-((angle-s.ca)/.8)**2)
        ripple,curl=edge(th,e)
        if s.continuous_rim:
            # The two ends of an angular noise field meet along the claw.
            # Cross them with matching slopes, preserving the central vein.
            a=np.abs(th)
            w=.5*sstep(a,math.pi-.15,math.pi)
            other,turn=edge(th-np.copysign(2*math.pi,th),e)
            relief=ripple+curl+w*(other+turn-ripple-curl)
            # At the origin the polar angle has no meaning. Approach the
            # reference height at the point where the macro lens focuses.
            center=sum(edge(0.,sh.at(0.)-abs(T.YC-sh.cy)))
            fade=sstep(np.hypot(x,y-sh.cy),.24,.96)
            z=z+center+(relief-center)*fade
        else:
            z=z+ripple+curl
        z=z+s.cru*(.085*noise2(x/1.45+k,y/1.9+3,k+400)+.024*noise2(x/.56+7,y/.74+k,k+500)+.0040*noise2(x/.20,y/.27,k+600))
        if x.size>6000: z=z+s.cru*(.030*(T.relief_at(sh.k,x,y)-.5))*np.clip(e/.5,0,1)*(.45 if s.sd==0 else 1.)                                  # tissue swells between the veins
        return z
    def __call__(s,x,y,sh,small=True):
        x=np.asarray(x,float); y=np.asarray(y,float); w=s.small(x,y,sh) if small else np.zeros_like(x); f=np.clip(y/sh.L,-.05,1.1)
        kx=s.kx*(1+.8*(1-f)**2)+.060*np.exp(-np.maximum(y,0)/1.8); kx=np.where(np.abs(kx)<1e-5,1e-5,kx); a=kx*x; X=np.sin(a)/kx-w*np.sin(a); Zc=(1-np.cos(a))/kx+w*np.cos(a)
        if s.flip: q=np.clip(x*np.sign(s.flip)/6.5-.45,0,1); Zc=Zc+abs(s.flip)*4.*q**2; X=X-np.sign(s.flip)*abs(s.flip)*2.4*q**2
        t=np.linspace(-.12,1.15,300); b=s.b0+s.b1*t+s.b2*t*t*np.abs(t); dt=(t[1]-t[0])*sh.L; Yc=np.cumsum(np.cos(b))*dt; Z=np.cumsum(np.sin(b))*dt; i0=np.interp(0,t,Yc); z0=np.interp(0,t,Z); bb=np.interp(y/sh.L,t,b)
        return np.stack([X,np.interp(y/sh.L,t,Yc)-i0-Zc*np.sin(bb),np.interp(y/sh.L,t,Z)-z0+Zc*np.cos(bb)],-1)
RB=2.05                                                      # radius where petals sit on the rim
def place(P,az,el,tw,rb=RB,z=0.):
    """Petal space to flower space."""
    return (P@roty(tw).T@rotx(el).T+np.array([0,rb,z]))@rotz(az).T
def normals(V):
    """Surface normals of a grid of points (rows, columns, 3)."""
    a=np.gradient(V,axis=0); b=np.gradient(V,axis=1); return norm(np.cross(b,a))
def rim_of(m,V,N,mat,rad,depth,attrs,sides='lrtb',nb=8):
    """Gives a thin sheet its real thickness toward the margin: a skin that leaves the sheet some way in, swells and closes round the edge. attrs: uv, uv2, at as grids.
    It is lit as the sheet beside it is: in so thin a body light spreads through the whole margin, so an edge never turns into a dark or a bright line."""
    nr,nc=V.shape[:2]; i=np.arange(nr); j=np.arange(nc); P=[]
    if 'b' in sides: P+=[(0,q) for q in j]
    if 'r' in sides: P+=[(q,nc-1) for q in (i[1:] if 'b' in sides else i)]
    if 't' in sides: P+=[(nr-1,q) for q in j[::-1][1:]]
    if 'l' in sides: P+=[(q,0) for q in (i[::-1][1:-1] if 'b' in sides else i[::-1][1:])]
    P=np.array(P); loop='b' in sides; n=len(P); D=depth; lo=np.array([0 if 'b' in sides else 0,0]); at_=lambda A,d: A[np.clip(P[:,0],d if 'b' in sides else 0,nr-1-d),np.clip(P[:,1],d,nc-1-d)]
    d=np.arange(D,0,-1); h=np.sqrt(np.clip(1-(d/(D+.35))**2,0,1))*.92+.02; rad=np.broadcast_to(np.asarray(rad,float),(n,)); R=[]; idx=[]; Q=[]
    E=at_(V,0); Ne=at_(N,0); tg=np.roll(E,-1,0)-np.roll(E,1,0) if loop else np.gradient(E,axis=0); o=norm(np.cross(tg,Ne)); s_=(o*(E-at_(V,D))).sum(1,keepdims=True); o=o*np.where(s_<0,-1.,1.)          # straight out of the margin, whatever way the grid runs
    for q,k in zip(d,h): R.append(at_(V,q)+at_(N,q)*(rad*k)[:,None]); idx.append(q); Q.append(at_(N,q))
    for a in np.linspace(math.pi/2,-math.pi/2,nb+1): R.append(E+(Ne*math.sin(a)+o*math.cos(a)*.85)*rad[:,None]); idx.append(0); Q.append(norm(Ne*math.tanh(4*math.sin(a))+o*math.cos(a)*.35))
    for q,k in zip(d[::-1],h[::-1]): R.append(at_(V,q)-at_(N,q)*(rad*k)[:,None]); idx.append(q); Q.append(-at_(N,q))
    R=np.stack(R,1); K=R.shape[1]; a=np.arange(n if loop else n-1)[:,None]*K; b=((np.arange(n if loop else n-1)+1)%n)[:,None]*K; q=np.arange(K-1)[None]; F=np.stack([a+q+1,b+q+1,b+q,a+q],-1).reshape(-1,4); rp=lambda A: np.stack([at_(A,z) for z in idx],1).reshape(-1,A.shape[-1]); m.add(R.reshape(-1,3),F,mat,*[rp(A) for A in attrs],nor=np.stack(Q,1).reshape(-1,3)); return P
def petal(m,k,form,n,az,el,tw,z=0.,rim=True,bead=.034,rnd=0.,brown=1.,push=None):
    """Adds one petal of outline k with n by n squares and a rounded rim of real thickness. push: how far a neighbour has moved it, see settle()."""
    sh=shape(k); x,y=sh.grid(n); G=place(form(x,y,sh).reshape(-1,3),az,el,tw,z=z).reshape(n,n,3); e=np.maximum(sh.edge(x,y),0)
    if push is not None: G=G+upsample(push,n)
    uv=np.stack([(x-T.FX0)/T.FS,(y-T.FY0)/T.FS],-1); U_,V_=T.fan(x,y); w=np.stack([U_/T.TILE+.5,V_/T.TILE+.5],-1); th=np.arctan2(x,y-sh.cy)
    def tint(angle):
        shade=np.zeros_like(angle)
        for a,wd,q in sh.brown:
            shade=np.maximum(shade,q*np.exp(-((angle-a)/(wd*1.3))**2)*np.exp(-e/(.16+wd*5)))
        if (k*7+form.sd)%5==0:
            shade=np.maximum(shade,.5*np.exp(-e/.10)*sstep(noise2(angle*7,e*0+k,77),.15,.6))
        return shade
    br=tint(th)
    if form.continuous_rim:
        br+=.5*sstep(np.abs(th),math.pi-.15,math.pi)*(tint(th-np.copysign(2*math.pi,th))-br)
    at=np.stack([np.clip(e/3,0,1),np.clip(y/sh.L,0,1),br*brown,np.full_like(x,rnd)],-1); D=max(2,int(round(.30/(13./n)))) if rim else 0; Q=quads(n,n); a_,b_=np.divmod(np.arange(len(Q)),n-1); Q=Q[(a_>=D)&(b_>=D)&(a_<n-1-D)&(b_<n-1-D)] if rim else Q; m.add(G.reshape(-1,3),Q,k,uv.reshape(-1,2),w.reshape(-1,2),at.reshape(-1,4))
    if rim:
        N=normals(G); L=4*(n-1); th_=np.concatenate([th[0],th[1:,-1],th[-1,::-1][1:],th[::-1,0][1:-1]]); r_=bead*(1+.22*noise1(np.arange(L)*.13,k+5)); rim_of(m,G,N,RIM0+k,r_,D,(uv,w,at),nb=8 if n>150 else 4)
def upsample(P,n):
    """A field on a coarse grid laid over the petal, read at n by n."""
    from scipy.ndimage import map_coordinates as M; c=np.linspace(0,len(P)-1,n); a,b=np.meshgrid(c,c,indexing='ij'); return np.stack([M(P[...,q],[a,b],order=3,mode='nearest') for q in range(3)],-1)
LEVEL=(2,0,2,0,1)                                            # which petal lies over which: two outside, two inside, one between, as in the bud
GAP=.36                                                      # clear air between petals that overlap, mm
def heights(V,Q):
    """Height (along the flower axis) of the surface V (grid) above the places Q (n,2). nan where it does not reach."""
    from scipy.spatial import cKDTree; nr,nc=V.shape[:2]; A=np.stack([V[:-1,:-1],V[1:,:-1],V[1:,1:],V[:-1,1:]],2).reshape(-1,4,3); c=A.mean(1); r=np.linalg.norm(A[:,:,:2]-c[:,None,:2],axis=2).max(1); kd=cKDTree(c[:,:2]); o=np.full(len(Q),np.nan); d,i=kd.query(Q,k=6,distance_upper_bound=float(np.percentile(r,99.5))*1.3)
    for q in range(6):
        ok=np.isfinite(d[:,q]); j=i[ok,q]
        for tri in ((0,1,2),(0,2,3)):
            a,b,e=(A[j,t] for t in tri); v0=b[:,:2]-a[:,:2]; v1=e[:,:2]-a[:,:2]; v2=Q[ok]-a[:,:2]; D=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1]; D=np.where(np.abs(D)<1e-12,1e-12,D); u=(v2[:,0]*v1[:,1]-v1[:,0]*v2[:,1])/D; w=(v0[:,0]*v2[:,1]-v2[:,0]*v0[:,1])/D; h=(u>-.02)&(w>-.02)&(u+w<1.02); z=a[:,2]+u*(b[:,2]-a[:,2])+w*(e[:,2]-a[:,2]); k=np.where(ok)[0][h]; o[k]=np.where(np.isnan(o[k]),z[h],o[k])
    return o
def settle(lay,n=72,fixed=(),passes=9):
    """Petals of one flower laid over each other the way they grow, with air between them. Returns how far each one moves (coarse grids, mm) and the worst gap that is left."""
    from scipy.ndimage import gaussian_filter as Gf; g=[]
    for k,f,az,el,tw,z in lay: sh=shape(k); x,y=sh.grid(n); g.append(place(f(x,y,sh).reshape(-1,3),az,el,tw,z=z).reshape(n,n,3))
    mv=[np.zeros((n,n)) for _ in g]; f_=[(q[...,1:2]*0+1) for q in g]; worst=9.
    for it in range(passes):
        worst=9.
        for a in range(5):
            b=(a+1)%5
            if LEVEL[a]<LEVEL[b]: a,b=b,a
            A=g[a].copy(); A[...,2]+=mv[a]; B=g[b].copy(); B[...,2]+=mv[b]; hb=heights(B,A[...,:2].reshape(-1,2)).reshape(n,n); ha=heights(A,B[...,:2].reshape(-1,2)).reshape(n,n); r1=np.hypot(A[...,0],A[...,1]); r2=np.hypot(B[...,0],B[...,1]); w1=np.clip((r1-2.2)/2.2,0,1); w2=np.clip((r2-2.2)/2.2,0,1); ga=np.where(np.isnan(hb),9.,A[...,2]-hb); gb=np.where(np.isnan(ha),9.,ha-B[...,2]); worst=min(worst,ga[r1>3.6].min(initial=9.),gb[r2>3.6].min(initial=9.)); fa,fb=(a in fixed),(b in fixed); sa=0. if fa else 1. if fb else .5; sb=0. if fb else 1. if fa else .5
            for q,need,s_,w_ in ((a,(GAP-ga)*sa,1,w1),(b,(GAP-gb)*sb,-1,w2)):
                need=np.clip(need,0,3.)*w_
                if need.max()<=0: continue
                c=need.copy()
                for sg in (n*.085,n*.05,n*.03): u=Gf(c,sg,mode='nearest'); u=u*min(4.,1./max((u/np.maximum(need,1e-9))[need>.02*GAP].min(initial=1.),.25)); c=np.maximum(u,0)
                mv[q]+=s_*c*np.clip(w_*1.5,0,1)
        if worst>=GAP*.88: break
    return [np.stack([0*q,0*q,q],-1) for q in mv],worst
# ------------------------------------------------------------ middle of the flower. Material numbers above the petal pictures
NP=10; FIL,ANT,POL,STY,STG,CAL,SEP,HAI,PED,SCA,INN,RIM,SRIM,LEAF=range(NP,NP+14); NM=NP+14; RIM0=NM; NMAT=NM+NP                     # the margins of the petals have their own numbers after all others
def anther(rng,ripe,hi=True):
    """Two sacs side by side with a furrow between them, held at the back. When ripe each sac splits along its side and shows pollen; an empty one shrinks. 0.72 mm long along z, front +y, back -y."""
    m=Mesh(); nu,nv=(44,72) if hi>1 else (14,22) if hi else (6,8); P,F=sphere(nu,nv); z=P[:,2]; ph=np.arctan2(P[:,1],P[:,0]); c,s_=np.cos(ph),np.sin(ph); em=max(0.,ripe-1.); rp=min(ripe,1.); k=int(rng.integers(0,400))
    # cross section: two round lobes at x = +-.115, the furrow deeper in front than at the back
    sh=np.sqrt(np.clip(1-np.abs(z)**2.6,0,1)); lob=np.maximum(.118*np.abs(c)+np.sqrt(np.maximum(.142**2-(.118*s_)**2,0)),.10); fur=1-(.36+.10*(s_>0))*np.exp(-(c/.30)**2); r=lob*fur; split=np.exp(-((s_-.18)/.20)**2)*(1-z**4)*(np.abs(c)>.45); r=r*(1-.26*rp*split)*(1-.22*em*(1-.5*np.abs(c))); r=r*(1+(.035+.05*rp)*noise2(c*3.1+k,s_*3.1+z*3.5,31)+(.022+.05*em)*noise2(c*9+k,s_*9+z*11,32)*(1 if hi else 0))
    q=np.stack([c*r*sh,s_*r*sh*.92,z*.325*(1+.09*(np.abs(c)-.5)*np.sign(z))],1); q[:,1]+=.030*np.cos(z*2.4)-.02; m.add(q,F,ANT,at=np.stack([np.full(len(q),rp),np.clip(split,0,1)*rp,np.full(len(q),em),np.full(len(q),rng.random())],1))
    if hi: # pollen sits in the open seams and is dusted over the rest
        n=int((60+640*rp)*(1-.75*em)*(1 if hi>1 else .10*POLLEN[0])); w=.05+2.6*split*rp+.25*rp*(np.abs(c)>.5); w=w*(sh+.02); i=rng.choice(len(q),n,p=w/w.sum()); d=norm(q*[1/.07,1/.05,1/.2]); C=q[i]+d[i]*rng.uniform(.0,.016,n)[:,None]+rng.normal(0,.010,(n,3)); V,Fg=grains(C,(.0205 if hi>1 else .032),rng,hi>1 and POLLEN[1]); m.add(V,Fg,POL,at=(0,0,0,rng.random()))
    return m.pack()
@functools.lru_cache(None)
def anthers(hi):
    r=np.random.default_rng(55); return [anther(r,x,hi) for x in ((.0,.0,.25,.45,.6,.8,.9,1.,1.,1.,1.3,1.7) if hi else (.2,.7,1.))]
WALL=(np.array([-5.4,-4.2,-2.6,-1.3,-.35,-.02,.10]),np.array([.95,1.30,1.42,1.62,1.86,1.96,2.16]))          # inside of the cup: height, radius
def filaments(rng,n,open_):
    """The paths of the stamens: two rings on the inner edge of the cup, upright and close, the tips bent a little inward. Lengths and lean measured on photographs: the tuft fills about a third to two fifths of the petal."""
    o=[]
    for i in range(n):
        outer=i%2==0; az=2*math.pi*(i+rng.uniform(-.30,.30))/n; z0=-.10+rng.uniform(-.06,.04) if outer else -.50+rng.uniform(-.16,.12); r0=float(np.interp(z0,*WALL))-.03; ln=rng.uniform(4.9,6.2) if outer else rng.uniform(3.0,4.7); lean=math.radians((rng.uniform(6,21) if outer else rng.uniform(-15,9))*open_**.7)
        if rng.random()<.10: lean*=rng.uniform(.1,.5)
        t=np.linspace(0,1,25); bow=rng.uniform(.18,.62)*(1 if outer else .5); a=lean*1.35+(.16 if outer else .10)*np.exp(-t/.10)-(max(lean,0)*.9+bow*.55)*sstep(t,.25,1.05)*t+.10*math.sin(i*2.1)*np.sin(t*4.4); ds=ln/24; rr=r0+np.concatenate([[0],np.cumsum(np.sin(a[:-1]))*ds]); zz=z0+np.concatenate([[0],np.cumsum(np.cos(a[:-1]))*ds]); saz=az+rng.normal(0,.10)*t**1.5+.02*np.sin(t*5+i); C=np.stack([rr*np.cos(saz),rr*np.sin(saz),zz],1); o.append(C)
    # neighbours that would share the same place at the top make room
    T_=np.array([c[-1] for c in o]); D0=T_.copy()
    for _ in range(40):
        d=T_[:,None]-T_[None]; L=np.linalg.norm(d,axis=2)+np.eye(n)*9; f=np.clip(.74-L,0,None)/L; T_=T_+(d*f[...,None]).sum(1)*.35; T_[:,2]=np.clip(T_[:,2],D0[:,2]-.5,D0[:,2]+.5)
    t=np.linspace(0,1,25)[:,None]; return [c+(T_[i]-D0[i])*t**1.7 for i,c in enumerate(o)]
def stamens(m,rng,n=33,hi=True,open_=1.,age=.5,drop=0.,floor=None):
    """Outer and inner ring. Filaments grow out of the edge of the cup with a broad foot, taper, and carry the anther by its back. floor(P): height of the petals under the places P, so that nothing passes through a petal."""
    A=anthers(hi); tips=[]; ns=(30 if hi>1 else 14) if hi else 4; u=np.linspace(0,1,ns)**(1.25 if hi else 1.)
    for i,C in enumerate(filaments(rng,n,open_)):
        if floor is not None:
            for _ in range(12):
                h=floor(C[6:]); bad=np.nanmin(np.r_[C[6:,2]-h,9.])
                if bad>.45: break
                t=np.linspace(0,1,len(C))[:,None]; C=C*np.array([1,1,1.])-np.concatenate([C[:,:2]*(1-(1.9/np.maximum(np.hypot(C[:,0],C[:,1]),1.9)))[:,None]*.16,0*C[:,:1]],1)*t; C[:,2]+=.10*t[:,0]
        C=np.stack([np.interp(u*(len(C)-1),np.arange(len(C)),C[:,q]) for q in range(3)],1); s=np.linalg.norm(C-C[0],axis=1); R=(.076+.062*np.exp(-s/1.6))*rng.uniform(.90,1.10)*(1-.22*u**4)
        if hi: # the foot runs down the wall of the cup as a low ridge that sinks into it
            out=norm(C[0]*[1,1,0]); zf=C[0,2]-np.array([1.25,.95,.68,.44,.24,.10]); rf=np.interp(zf,*WALL)+np.array([.150,.105,.060,.025,.000,-.014]); C=np.concatenate([out*rf[:,None]*[1,1,0]+np.stack([0*zf,0*zf,zf],1),C]); R=np.concatenate([np.array([.085,.108,.122,.130,.136,.138])*rng.uniform(.92,1.08),R])
        V,F,uv,_=tube(C,R,(14 if hi>1 else 7) if hi else 3); m.add(V,F,FIL,uv,at=np.stack([np.clip((uv[:,1]*(len(C)-1)-(6 if hi else 0))/ns*.94+.06*(1 if not hi else np.clip(uv[:,1]*(len(C)-1)/6,0,1)),0,1),np.full(len(V),age),0*uv[:,1],np.full(len(V),rng.random())],1))
        if rng.random()<drop: continue
        d=norm(C[-1]-C[-2]); ax=norm(np.cross(d,rng.normal(0,1,3))+d*rng.normal(0,.35)); y_=norm(d-ax*(d@ax)); M=np.stack([np.cross(y_,ax),y_,ax],1); sc=rng.uniform(.76,1.0); m.put(A[int(rng.integers(len(A)))],M,C[-1]+y_*.085*sc,sc); tips.append(C[-1])
    return tips
def pistil(m,rng,hi=True,ln=5.9):
    """Ovary deep in the cup, a slender style with hairs at its foot, a broad damp stigma just above the anthers."""
    n=60 if hi else 6; t=np.linspace(0,1,n); b=rng.uniform(-.5,.5,2); zb=-5.3; H=ln-zb; z=zb+t*H; C=np.stack([b[0]*np.sin(t*2.6)*t,b[1]*np.sin(t*2.2)*t,z],1); ov=.80*np.sqrt(np.clip(1-((z-(zb+1.15))/1.35)**2,0,1)); sty=.215-.075*sstep(z,-2.6,ln)+.07*sstep(t,.955,1); R=np.maximum(np.maximum(ov,sty),(ov**6+sty**6)**(1/6)); V,F,uv,N=tube(C,R,28 if hi else 4,cap=False); g=np.clip((V[:,2]-(zb+1.6))/2.2,0,1); m.add(V,F,STY,uv,at=np.stack([g,uv[:,0],0*g,0*g+.5],1))
    if hi: P,Nn=scatter(V,F,900 if hi>1 else 260,rng); k=(P[:,2]>zb+1.1)&(P[:,2]<1.2)&(rng.random(len(P))<np.clip((1.3-P[:,2])/3.,0,1)); Hv,Hf=hairs(P[k],Nn[k],rng,.62,.0075,lean=(0,0,.5)); m.add(Hv,Hf,HAI)
    P,F=sphere(26 if hi else 5,44 if hi else 6); ph=np.arctan2(P[:,1],P[:,0]); z=P[:,2]; r=np.hypot(P[:,0],P[:,1]); w=.440*(1+.12*np.cos(2*ph+.6)+.05*np.cos(3*ph)); q=np.stack([np.cos(ph)*r*w,np.sin(ph)*r*w,.135*z-.05*np.exp(-((r)/.42)**2)*(z>0)-.075*np.exp(-(np.sin(ph)*r/.13)**2)*(z>0)*(1-r**4)],1); q*=1+(.05*noise2(P[:,0]*7+3,P[:,1]*7+z*3,41))[:,None]
    M=frame_from(norm(C[-1]-C[-3])+rng.normal(0,.10,3)); m.add(q@M.T+C[-1]+M[:,2]*.08,F,STG,at=(0,0,0,.5))
    if hi: # wet papillae on the stigma and a few caught grains
        S,Nn=scatter(q,F,1100 if hi>1 else 200,rng); k=S[:,2]>-.02; V,Fg=grains(S[k],.0145,rng); m.add(V@M.T+C[-1]+M[:,2]*.08,Fg,STG,at=(0,0,0,.8)); S,Nn=scatter(q,F,22,rng); S=S[S[:,2]>.02]; V,Fg=grains(S+[0,0,.018],.0175,rng); m.add(V@M.T+C[-1]+M[:,2]*.08,Fg,POL,at=(0,0,0,.5))
def calyx(m,rng,hi=True,refl=.25,hair=True,open_=1.,fine=True,under=None):
    """Cup and tube, five toothed sepals, the join with the stalk. Downy all over."""
    k=48 if hi else 8; zz=np.array([.10,.02,-.35,-1.2,-2.6,-4.0,-5.2,-6.2,-6.9,-7.5]); rr=np.array([2.16,2.24,2.18,1.92,1.72,1.66,1.60,1.36,.98,.60]); 
    if hi: q=np.linspace(0,1,34); u=np.linspace(0,1,len(zz)); zz,rr=[np.interp(q,u,a) for a in (zz,rr)]
    a=np.arange(k)*2*math.pi/k; rib=1+.022*np.cos(5*a+math.pi)+.012*np.cos(10*a); f=np.linspace(0,1,len(zz)); V=np.stack([rr[:,None]*np.cos(a)*(1+(rib-1)*(1-f[:,None]**2)),rr[:,None]*np.sin(a)*(1+(rib-1)*(1-f[:,None]**2)),np.broadcast_to(zz[:,None],(len(zz),k))],-1).reshape(-1,3); V=V+(.02*noise2(np.tile(a*3,len(zz)),V[:,2]*1.3,51))[:,None]*norm(V*[1,1,0]); F=quads(len(zz),k,True)[:,::-1]; at=np.stack([np.repeat(f,k),np.tile(a/(2*math.pi),len(zz)),np.zeros(len(V)),np.full(len(V),rng.random())],1); m.add(V,F,CAL,at=at)
    # inside of the cup: a glossy nectar wall with faint ribs that runs over the edge
    zi=np.array([.10,.09,-.02,-.35,-1.3,-2.6,-4.2,-5.4,-5.75]); ri=np.array([2.16,2.05,1.96,1.86,1.62,1.42,1.30,.95,.02])
    if hi: q=np.linspace(0,1,60 if hi>1 else 30); u=np.linspace(0,1,len(zi)); zi,ri=[np.interp(q,u,b) for b in (zi,ri)]
    ki=120 if hi>1 else k; ai=np.arange(ki)*2*math.pi/ki; rw=ri[:,None]*(1+(.012*np.cos(10*ai+1)+.010*noise2(ai*6,ai*0+3,52)+.008*noise2(ai*17,ai*0+5,53))[None]*np.clip(-zi/1.,0,1)[:,None]); Vi=np.stack([rw*np.cos(ai),rw*np.sin(ai),np.broadcast_to(zi[:,None],(len(zi),ki))],-1).reshape(-1,3); Fi=quads(len(zi),ki,True); m.add(Vi,Fi,INN,at=np.stack([np.repeat(np.linspace(0,1,len(zi)),ki),np.tile(ai/(2*math.pi),len(zi)),np.zeros(len(Vi)),np.full(len(Vi),.5)],1))
    if hi and hair: P,N=scatter(V,F,2800 if hi>1 else 1300,rng); Hv,Hf=hairs(P,N,rng,.46,.0085,lean=(0,0,.35)); m.add(Hv,Hf,HAI)
    for i in range(5): sepal(m,rng,i,hi,open_,hair,fine,refl,under)
def sepal(m,rng,i,hi,open_,hair,fine,refl,under=None):
    """One sepal: a pointed oval 5 to 6 mm long with fine shallow teeth, seated on the edge of the cup between two petals, a little lower than they are."""
    az=(i+.5)*2*math.pi/5+rng.normal(0,.05); ns,nv=((170,37) if hi>1 else (70,17) if fine else (30,7)) if hi else (5,3); s=np.linspace(0,1,ns); v=np.linspace(-1,1,nv); L=rng.uniform(4.9,6.0); W=rng.uniform(1.20,1.45); hw=W*np.interp(s,[0,.08,.2,.36,.5,.65,.8,.9,.96,1.],[.80,.84,.94,1.,.965,.82,.55,.32,.15,.02]); from scipy.ndimage import gaussian_filter1d as G1
    hw=G1(hw,max(ns*.02,.6),mode='nearest') if hi else hw; tq=s*8.4+.35*np.sin(s*7+i*2)+.2; f=tq%1.; tooth=(np.clip(f/.80,0,1)**1.3*np.clip((1-f)/.20,0,1)**.8*(.060+.045*noise1(np.floor(tq)*1.7,60+i))*sstep(s,.16,.30)*(1-sstep(s,.90,.97)))[:,None] if hi else 0*s[:,None]; S,Vv=np.meshgrid(s,v,indexing='ij'); X=Vv*(hw[:,None]+np.abs(Vv)**7*tooth); c=refl*(.5+rng.uniform(-.3,.5)); b=-.13*open_+(1-open_)*1.35; ang=b-c*1.8*S-.2*(1-open_)*S; Y=np.cumsum(np.cos(ang),0)*L/(ns-1); Z=np.cumsum(np.sin(ang),0)*L/(ns-1); Zc=.085*X*X-.055*np.exp(-(Vv/.14)**2)*(1-.7*S)+(.05*noise2(X*1.1+i,S*3.+i,67)+.018*noise2(X*2.7+i,S*8.+i,68))*(1 if hi else 0)*sstep(S,.0,.15)
    G=np.stack([X,2.10+Y-Y[0]-Zc*np.sin(ang),-.10+Z-Z[0]+Zc*np.cos(ang)],-1); Rz=rotz(az-math.pi/2).T; G=(G.reshape(-1,3)@Rz).reshape(ns,nv,3)
    if under is not None: # stay under the petals
        h=under(G.reshape(-1,3)).reshape(ns,nv); need=np.nan_to_num(np.clip(G[...,2]-(h-.42),0,None)).max(1); need=np.maximum.accumulate(need); need=G1(np.r_[need,np.full(ns,need[-1])],ns*.09)[:ns]*sstep(s,0,.25)*1.1; G[...,2]-=need[:,None]
    e=np.clip((1-np.abs(Vv))*hw[:,None]/1.2,0,1); at=np.stack([S,np.abs(Vv),e,np.full_like(S,rng.random())],-1); z2=np.zeros((ns,nv,2)); z2[...,0]=X/8+.5; z2[...,1]=S; D=(5 if hi>1 else 3) if hi and ns>40 else 0; Q=quads(ns,nv); a_,b_=np.divmod(np.arange(len(Q)),nv-1); Q=Q[(b_>=D)&(b_<nv-1-D)&(a_<ns-1-D)] if D else Q; m.add(G.reshape(-1,3),Q,SEP,z2.reshape(-1,2),z2.reshape(-1,2),at.reshape(-1,4))
    if hi and ns>40: rim_of(m,G,normals(G),SRIM,.055,D,(z2,z2,at),sides='lrt',nb=6)
    if hi and hair:
        N=normals(G).reshape(-1,3); q=quads(ns,nv); P,Nf=scatter(G.reshape(-1,3),q,(760 if hi>1 else 260),rng); up=np.sign(Nf[:,2]+1e-9)[:,None]; sd=np.where(rng.random(len(P))<.72,-1,1)[:,None]; Hv,Hf=hairs(P,Nf*up*sd,rng,.30,.0070); m.add(Hv,Hf,HAI)
def stalk(m,a,b,rng,hi=True,r0=.42,r1=.50,sag=.18,axis=None,hair=True,path=None):
    """Pedicel from the umbel point b up to the calyx foot a (its end leaves along axis)."""
    a=np.asarray(a,float); b=np.asarray(b,float); L=np.linalg.norm(a-b); ax=norm(a-b) if axis is None else norm(axis); mid=(a+b)/2-ax*L*sag+rng.normal(0,.05,3)*L; n=26 if hi else 5; t=np.linspace(0,1,n)[:,None]; C=(1-t)**2*b+2*t*(1-t)*mid+t*t*a if path is None else np.stack([np.interp(t[:,0],np.linspace(0,1,len(path)),path[:,q]) for q in range(3)],1); R=(r0+(r1-r0)*t[:,0])*(1+.05*np.sin(t[:,0]*17)*hi)+.14*np.exp(-t[:,0]/.05); V,F,uv,N=tube(C,R,14 if hi else 4,cap=False); m.add(V,F,PED,uv,at=np.stack([uv[:,1],uv[:,0],0*uv[:,1],np.full(len(V),rng.random())],1))
    if hi and hair: P,Nn=scatter(V,F,int((95 if hi>1 else 55)*L),rng); Hv,Hf=hairs(P,Nn,rng,.52,.0085); m.add(Hv,Hf,HAI)
def layout(seed,open_=1.,hero=False):
    """Where each petal of a flower goes: outline, form, azimuth, elevation, twist, height."""
    r=np.random.default_rng(300+seed); o=[]; base=r.uniform(.05,.24)*open_+(1-open_)*1.05
    for i in range(5):
        k=i if hero else int(r.integers(0,NP)); f=Form(0 if hero and i==0 else seed*5+i+1,open_,hero and i==0); az=i*2*math.pi/5+(0 if i==0 and hero else r.normal(0,.055)); el=(base+r.normal(0,.045)+.05*(LEVEL[i]-1)*open_); tw=math.radians(r.uniform(2,7)); 
        if hero: el=[.13,.05,.18,.04,.10][i]; tw=math.radians([4,5,4,6,4][i])
        o.append((k,f,az,el,tw,.05*(i%2)))
    return o
def flower(m,seed,n=60,hi=True,open_=1.,hero=False,skip=(),only=None,center=True,nst=33,age=.5,hair=True,drop=.0,lay=None,ns=None,report=None):
    r=np.random.default_rng(900+seed); lay=lay or layout(seed,open_,hero); push=[None]*5; near_=n>=22 or ns is not None
    if near_ and only is None or hero: push,g=_settled(seed,open_,hero) if not isinstance(lay,Lay) else settle(lay,fixed=lay.fixed); report is not None and report.append(g)
    for i,(k,f,az,el,tw,z) in enumerate(lay):
        if i in skip or (only is not None and i!=only): continue
        petal(m,k,f,ns[i] if ns else n,az,el,tw,z,rim=n>=30,rnd=r.random(),push=push[i])
    if center:
        G=[]
        if near_:
            for (k,f,az,el,tw,z),q in zip(lay,push): sh=shape(k); x,y=sh.grid(72); G.append(place(f(x,y,sh).reshape(-1,3),az,el,tw,z=z).reshape(72,72,3)+(q if q is not None else 0))
        fl=(lambda P: np.fmax.reduce([heights(g,P[:,:2]) for g in G])) if G else None; un=(lambda P: np.fmin.reduce([heights(g,P[:,:2]) for g in G])) if G and open_>.8 else None
        calyx(m,r,hi,hair=hair,open_=open_,fine=n>=44,under=un)
        if open_>.45: stamens(m,r,nst,hi,open_,age,drop,fl if open_>.8 else None); pistil(m,r,hi)
class Lay(list):
    """A layout made by hand. fixed: petals that the others make room for."""
    fixed=()
@functools.lru_cache(400)
def _settled(seed,open_,hero): return settle(layout(seed,open_,hero),fixed=(0,) if hero else ())
def hero_frame():
    """Centre, normal and tip direction of petal 0 of the hero flower, flower space, mm."""
    k,f,az,el,tw,z=layout(0,1.,True)[0]
    f.continuous_rim=False   # camera coordinates refer to the original five survey points
    g=lambda x,y: place(f(np.array([x]),np.array([y]),shape(k)),az,el,tw,z=z)[0]; c=g(0.,T.YC); a=g(0.,T.YC+.6)-g(0.,T.YC-.6); b=g(.6,T.YC)-g(-.6,T.YC); n=norm(np.cross(b,a)); d=norm(a-n*(a@n)); return c,n,d
def bud(m,seed,size=1.,hi=True,n=26,hair=True):
    """Closed bud: petals wrapped round each other inside the calyx. Pink."""
    r=np.random.default_rng(1300+seed); L=r.uniform(8.,11.5)*size; W=r.uniform(3.0,3.9)*size; ph=r.uniform(0,6.28)
    for i in range(5):
        k=int(r.integers(0,NP)); s=np.linspace(0,1,n); v=np.linspace(-1,1,n); S,Vv=np.meshgrid(s,v,indexing='ij'); half=1.15*(1-.10*S); a=ph+i*2*math.pi/5+Vv*half+.55*S*S; w=W*np.sin(np.clip(.20+.80*S,0,1)*math.pi*.985)**.62*(1+.055*(Vv+1)/2+.012*(i%2))+.05*noise2(S*5+i,Vv*3,seed%50+60)*size; z=.2+L*(S-.05*(1-np.cos(Vv*1.2))*S**3)-.5*Vv*S*.3; V=np.stack([w*np.cos(a),w*np.sin(a),z],-1).reshape(-1,3); F=quads(n,n); uv=np.stack([.5+Vv*.36*np.sin(np.clip(.18+S*.8,0,1)*math.pi*.9),.09+S*.80],-1).reshape(-1,2); m.add(V,F,k,uv,uv*3.4,at=np.stack([np.clip(1.2*(1-np.abs(Vv)),0,1),S*.9,0*S,np.full_like(S,r.random())],-1).reshape(-1,4))
    calyx(m,r,hi,hair=hair,open_=0.12,fine=n>=34)
# ------------------------------------------------------------ umbel
def scales(m,rng,hi=True,n=None):
    """Bud scales and small bracts that wrap the foot of the umbel, and the ringed spur under them."""
    n=n or (10 if hi else 5); nn=9 if hi else 3
    for i in range(n):
        f=i/n; L=rng.uniform(2.6,5.4)*(.65+.7*f); W=rng.uniform(1.1,1.8)*(.8+.4*f); s=np.linspace(0,1,nn); v=np.linspace(-1,1,nn); S,Vv=np.meshgrid(s,v,indexing='ij'); hw=W*np.sin(np.clip(.30+.72*S,0,1)*math.pi)**.7*(1+.05*rng.normal()); X=Vv*hw; op=rng.uniform(.25,.95)*(.4+.8*f); y=1.15+.35*f+S*L*np.sin(op*(.5+.7*S))+.05*X*X*0-.22*X*X/(1+f); z=-1.6+2.0*f+S*L*np.cos(op*(.5+.7*S)); G=np.stack([X,y,z],-1).reshape(-1,3)+.05*noise2(X*1.3+i,S*3+i,61).reshape(-1,1); az=i*2.39996+rng.normal(0,.2); R=rotz(az)
        for sd in ((1,-1) if hi else (1,)): F=quads(nn,nn); m.add((G+(np.array([0,.0,.0]) if sd>0 else np.array([0,.14,-.06])*(1-.6*S.reshape(-1,1))))@R.T,F if sd>0 else F[:,::-1],SCA,at=np.stack([.25+.75*f*S.ravel()+.15*f,Vv.ravel(),0*S.ravel(),0*S.ravel()+rng.random()],1))
    k=20 if hi else 6; nz=40 if hi else 4; z=np.linspace(-9,0.3,nz); r=1.55+.22*np.abs(np.sin(z*3.4+.6*np.sin(z)))*hi+.35*np.exp(-(z+9)/1.2)-.25*np.exp(z/.6); a=np.arange(k)*2*math.pi/k; V=np.stack([r[:,None]*np.cos(a),r[:,None]*np.sin(a),np.broadcast_to(z[:,None],(nz,k))],-1).reshape(-1,3); V[:,:2]*=1+(.07*noise2(np.tile(a*2,nz),np.repeat(z,k)*1.6,63))[:,None]; m.add(V,quads(nz,k,True),SCA,at=np.stack([np.full(len(V),.10),0*V[:,0],0*V[:,0],0*V[:,0]+.3],1))
TILT=(-.75,.0,.70)                                          # how far the spur points down (cosine): up, sideways, hanging
def leafbud(m,rng,O,d,L,hi=True):
    """A leaf that has just left its bud: bronze, still folded along the middle, toothed. O foot, d direction, L length in mm."""
    ns,nv=(46,17) if hi else (7,5); s=np.linspace(0,1,ns); v=np.linspace(-1,1,nv); S,V=np.meshgrid(s,v,indexing='ij'); hw=L*.24*np.sin(np.clip(s,0,1)**.80*math.pi)**.9*(1-.25*s)+.02*L*(1-s); q=s*13; hw=hw*(1+.10*((q%1)-.4)*(s>.12)*hi); fo=rng.uniform(.35,1.05); X=V*hw[:,None]*math.cos(fo); Z=np.abs(V)*hw[:,None]*math.sin(fo)+(.03*L*np.sin(S*2.6))-.10*L*S*S*rng.uniform(.2,1.8)+.010*L*np.cos((S*9-np.abs(V)*1.6)*2*math.pi)*(1-np.abs(V)*.4); Y=S*L
    vein=np.exp(-((np.abs(V))/.10)**2)+.8*np.exp(-((((S*9-np.abs(V)*1.9)%1)-.5)/.13)**2)*(np.abs(V)>.05); y=norm(d); x=norm(np.cross(y,rng.normal(0,1,3))); G=X[...,None]*x+Y[...,None]*y+Z[...,None]*np.cross(x,y)+np.asarray(O,float); m.add(G.reshape(-1,3),quads(ns,nv),LEAF,at=np.stack([S,np.abs(V),np.clip(vein,0,1),np.full_like(S,rng.random())],-1).reshape(-1,4))
def umbel(seed,hi=False,n=26,parts=None,hair=False,nfl=None,nst=30,tilt=0.,leaf=None):
    """Four to six flowers from one bud on downy stalks that bend with their weight, now and then a bud that is still closed. z points away from the twig; tilt says how far that is downward, the pull of the earth lies in the x z plane."""
    r=np.random.default_rng(2200+seed); m=Mesh(); k=nfl or int(r.choice([4,5,5,5,6])); scales(m,r,hi); a0=r.uniform(0,6.28); down=np.array([math.sqrt(1-tilt*tilt),0,tilt]); D=[];L=[];g=[]
    for i in range(k): az=a0+2*math.pi*(i+r.uniform(-.22,.22))/k; th=math.radians(r.uniform(38,74)) if i else math.radians(r.uniform(2,24)); D.append((math.sin(th)*math.cos(az),math.sin(th)*math.sin(az),math.cos(th))); L.append(r.uniform(17.,27.)); g.append(r.uniform(.45,1.15))
    D=np.array(D); u=np.linspace(0,1,24)
    def path(i): d=norm(D[i]+down*g[i]*u[:,None]**1.2); C=np.concatenate([np.zeros((1,3)),np.cumsum((d[1:]+d[:-1])/2,0)])*L[i]/23; return C+D[i]*1.2+np.array([0,0,.4]),d[-1]
    for _ in range(14): # flowers of one umbel share the room around it
        E=np.array([(lambda p:p[0][-1]+p[1]*9.)(path(i)) for i in range(k)]); v=E[:,None]-E[None]; q=np.linalg.norm(v,axis=2)+np.eye(k)*99; D=norm(D+(v/q[...,None]*np.clip(27.-q,0,None)[...,None]).sum(1)*.022+np.array([0,0,.012]))
    for i in range(k):
        P,d1=path(i); foot=P[-1]; ax=norm(d1+r.normal(0,.24,3)); M=frame_from(ax,r.normal(0,1,3))@rotz(r.uniform(0,6.28)); u_=r.random(); sc=r.uniform(.92,1.07)
        if u_<.11: q=Mesh(); bud(q,int(r.integers(0,999)),r.uniform(.72,1.),hi,n=max(7,n//2),hair=hair); q=q.pack(); sc*=.95
        else: op=1. if u_>.21 else r.uniform(.42,.75); q=parts(int(r.integers(0,24)),op) if parts else None
        if q is None: q=Mesh(); flower(q,seed*7+i+40,n,hi,op,nst=nst,hair=hair,age=r.random()*.8,drop=0.); q=q.pack()
        m.put(q,M,foot+ax*7.4*sc,sc); stalk(m,foot,P[0],r,hi,axis=ax,hair=hair,path=P)
    for _ in range((int(r.integers(1,3)) if r.random()<.30 else 0) if leaf is None else leaf): a=r.uniform(0,6.28); d=norm([math.cos(a)*.8,math.sin(a)*.8,.9]); leafbud(m,r,d*np.array([1.6,1.6,1.]),d,r.uniform(6.,12.),bool(hi))
    return m.pack()
