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
    def __init__(s): s.V=[];s.F=[];s.U=[];s.W=[];s.A=[];s.M=[];s.n=0
    def add(s,V,F,mat=0,uv=None,uv2=None,at=None):
        V=np.asarray(V,np.float64).reshape(-1,3); F=np.asarray(F,np.int64); n=len(V)
        if F.shape[1]==3: F=np.concatenate([F,F[:,2:3]],1)
        s.V.append(V.astype(np.float32)); s.F.append((F+s.n).astype(np.int32)); s.n+=n; z=np.zeros((n,2),np.float32)
        s.U.append(z if uv is None else np.asarray(uv,np.float32).reshape(-1,2)); s.W.append(z if uv2 is None else np.asarray(uv2,np.float32).reshape(-1,2))
        s.A.append(np.broadcast_to(np.asarray((0,0,0,1) if at is None else at,np.float32),(n,4)).copy()); s.M.append(np.full(len(F),mat,np.int32) if np.isscalar(mat) else np.asarray(mat,np.int32))
    def pack(s):
        c=lambda q:np.concatenate(q); return dict(V=c(s.V),F=c(s.F),U=c(s.U),W=c(s.W),A=c(s.A),M=c(s.M))
    def put(s,P,R=None,O=None,sc=1.,matmap=None):
        """Add a packed part, turned by R, scaled and moved to O."""
        V=P['V']*sc; V=V if R is None else V@np.asarray(R,float).T; V=V if O is None else V+np.asarray(O,float); s.V.append(V.astype(np.float32)); s.F.append(P['F']+s.n); s.n+=len(V)
        for a,b in ((s.U,'U'),(s.W,'W'),(s.A,'A')): a.append(P[b])
        s.M.append(P['M'] if matmap is None else np.asarray(matmap)[P['M']])
def to_blender(P,name,mats,scale=MM,shift=(0,0,0),fan=True):
    import bpy
    if isinstance(P,Mesh): P=P.pack()
    V,F=P['V'],P['F']; tri=F[:,2]==F[:,3]; cnt=np.where(tri,3,4); st=np.concatenate([[0],np.cumsum(cnt)[:-1]]).astype(np.int32); keep=np.ones(F.shape,bool); keep[tri,3]=False; L=F[keep]
    me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',((V-np.asarray(shift))*scale).astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index',L); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',st)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index',P['M']); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    for n_,u in ((('flat',P['U']),('fan',P['W'])) if fan else (('flat',P['U']),)): l=me.uv_layers.new(name=n_); l.uv.foreach_set('vector',u[L].ravel())
    a=me.attributes.new('tis','FLOAT_COLOR','POINT'); a.data.foreach_set('color',P['A'].ravel()); me.update(calc_edges=True); return me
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
    """How a flat petal is bent: bowl, folds, crumples and a ruffled rim. No two alike."""
    def __init__(s,seed,open_=1.,hero=False):
        r=np.random.default_rng(7000+seed); s.sd=seed%97; s.kx=r.uniform(-.012,.050)*open_+(1-open_)*.20; s.b0=r.uniform(.02,.16)*open_; s.b1=r.uniform(-.55,.18)*open_+(1-open_)*1.55; s.b2=r.uniform(-.30,.40)*open_; s.fold=r.uniform(.6,1.5)
        s.ruf=r.uniform(.6,1.7); s.cru=r.uniform(.7,1.6); s.curl=r.uniform(-.5,1.0); s.ca=r.uniform(-2.4,2.4); s.gro=r.uniform(.05,.35); s.flip=0.
        if r.random()<.22 and not hero and open_>.8: s.flip=r.uniform(.4,1.1)*r.choice([-1,1])        # one side rolls over
        if hero: s.kx,s.b0,s.b1,s.b2,s.fold,s.ruf,s.cru,s.curl,s.ca,s.gro=.020,.10,-.10,-.12,.85,1.0,1.0,.55,1.1,.16
    def small(s,x,y,sh):
        U,V=T.fan(x,y); e=np.maximum(sh.edge(x,y),0); k=s.sd; q=sstep(y,-.5,3.5)
        z=s.fold*(.26*noise2(V/3.1+k,U/13.+3,k)+.12*noise2(V/1.35+5,U/8.+k,k+100))*q*(.55+.45*sstep(y,3,11))-s.gro*np.exp(-(V/.55)**2)*sstep(y,0,2)*(1-.75*sstep(y,7,12))
        th=np.arctan2(x,y-sh.cy); rim=np.exp(-e/1.15); z=z+s.ruf*rim*(.30*noise2(th*4.6+9,e*.12+k,k+200)+.11*noise2(th*13+2,e*.35+k,k+300))+s.curl*.45*np.exp(-e/1.5)*np.exp(-((th-s.ca)/.8)**2)
        return z+s.cru*(.062*noise2(V/.95,U/1.9+k,k+400)+.021*noise2(V/.42,U/.85+k,k+500)+.0062*noise2(V/.17,U/.33,k+600))*(.55+.9*rim)
    def __call__(s,x,y,sh,small=True):
        x=np.asarray(x,float); y=np.asarray(y,float); w=s.small(x,y,sh) if small else np.zeros_like(x); f=np.clip(y/sh.L,-.05,1.1)
        kx=s.kx*(1+.8*(1-f)**2)+.030*np.exp(-np.maximum(y,0)/1.8); kx=np.where(np.abs(kx)<1e-5,1e-5,kx); a=kx*x; X=np.sin(a)/kx-w*np.sin(a); Zc=(1-np.cos(a))/kx+w*np.cos(a)
        if s.flip: q=np.clip(x*np.sign(s.flip)/6.5-.45,0,1); Zc=Zc+abs(s.flip)*4.*q**2; X=X-np.sign(s.flip)*abs(s.flip)*2.4*q**2
        t=np.linspace(-.12,1.15,300); b=s.b0+s.b1*t+s.b2*t*t*np.abs(t); dt=(t[1]-t[0])*sh.L; Yc=np.cumsum(np.cos(b))*dt; Z=np.cumsum(np.sin(b))*dt; i0=np.interp(0,t,Yc); z0=np.interp(0,t,Z); bb=np.interp(y/sh.L,t,b)
        return np.stack([X,np.interp(y/sh.L,t,Yc)-i0-Zc*np.sin(bb),np.interp(y/sh.L,t,Z)-z0+Zc*np.cos(bb)],-1)
RB=2.05                                                      # radius where petals sit on the rim
def place(P,az,el,tw,rb=RB,z=0.):
    """Petal space to flower space."""
    return (P@roty(tw).T@rotx(el).T+np.array([0,rb,z]))@rotz(az).T
def petal(m,k,form,n,az,el,tw,z=0.,rim=True,bead=.042,rnd=0.,brown=1.):
    """Adds one petal of outline k with n by n squares and a rounded rim of real thickness."""
    sh=shape(k); x,y=sh.grid(n); P=form(x,y,sh); V=place(P.reshape(-1,3),az,el,tw,z=z); e=np.maximum(sh.edge(x,y),0)
    uv=np.stack([(x-T.FX0)/T.FS,(y-T.FY0)/T.FS],-1); U_,V_=T.fan(x,y); w=np.stack([U_/T.TILE+.5,V_/T.TILE+.5],-1); th=np.arctan2(x,y-sh.cy); br=np.zeros_like(x)
    for a,wd,q in sh.brown: br=np.maximum(br,q*np.exp(-((th-a)/(wd*1.3))**2)*np.exp(-e/(.16+wd*5)))
    if (k*7+form.sd)%5==0: br=np.maximum(br,.55*np.exp(-e/.10)*sstep(noise2(th*7,e*0+k,77),.15,.6))
    at=np.stack([np.clip(e/3,0,1),np.clip(y/sh.L,0,1),br*brown,np.full_like(x,rnd)],-1); m.add(V,quads(n,n),k,uv.reshape(-1,2),w.reshape(-1,2),at.reshape(-1,4))
    if rim:
        i=np.arange(n); L=np.concatenate([i,(i[1:])*n+n-1,(n-1)*n+i[::-1][1:],(i[::-1][1:-1])*n]); C=V[L]; c2=V[np.concatenate([i+n,i[1:]*n+n-2,(n-2)*n+i[::-1][1:],(i[::-1][1:-1])*n+1])]; o=norm(C-c2); t=norm(np.roll(C,-1,0)-np.roll(C,1,0)); nn=norm(np.cross(t,o)); o=np.cross(nn,t); nb=6 if n>150 else 3; a=np.linspace(-math.pi/2,math.pi/2,nb+1)
        rb=(bead*(1+.25*noise1(np.arange(len(L))*.21,k+5))*(1-.68*np.exp(-(th.ravel()[L]/.17)**2)))[:,None,None]; B=(C[:,None]+rb*(o[:,None]*(np.cos(a)*.62)[None,:,None]+nn[:,None]*np.sin(a)[None,:,None])).reshape(-1,3); nL=len(L); j=np.arange(nL)[:,None]*(nb+1); jj=((np.arange(nL)+1)%nL)[:,None]*(nb+1); q=np.arange(nb)[None]; F=np.stack([j+q,jj+q,jj+q+1,j+q+1],-1).reshape(-1,4); rp=lambda A:np.repeat(A.reshape(-1,A.shape[-1])[L],nb+1,0); m.add(B,F,k,rp(uv),rp(w),rp(at))
# ------------------------------------------------------------ middle of the flower. Material numbers above the petal pictures
NP=10; FIL,ANT,POL,STY,STG,CAL,SEP,HAI,PED,SCA,INN=range(NP,NP+11); NM=NP+11
def anther(rng,ripe,hi=True):
    """Two sacs with a furrow between them. When ripe they gape along the side and carry pollen. About 0.9 mm long, along z."""
    m=Mesh(); nu,nv=(26,30) if hi>1 else (12,16) if hi else (6,8); P,F=sphere(nu,nv); z=P[:,2]; ph=np.arctan2(P[:,1],P[:,0]); r=np.hypot(P[:,0],P[:,1]); lobe=np.abs(np.cos(ph)); rad=(.60+.42*lobe**.8)*(1-.30*np.exp(-((np.abs(np.sin(ph))-1)/.10)**2)); gape=ripe*.34*np.exp(-((np.sin(ph))/.22)**2)*(1-z**4); rad=rad*(1-gape); 
    k=int(rng.integers(0,400)); rad=rad*(1+(.05+.10*ripe)*noise2(ph*2.2+k,z*3+k,31)); sh=np.sqrt(np.clip(1-np.abs(z)**3.,0,1)); q=np.stack([np.cos(ph)*rad*.36*sh,np.sin(ph)*rad*.30*sh,z*(.46-.09*ripe)*(1+.10*lobe*np.sign(z))+.05*(1-r)*np.sign(z)],1); q[:,1]+=.05*np.cos(q[:,2]*4)
    m.add(q,F,ANT,at=(ripe,0,0,rng.random()))
    if hi: # pollen sits in the open seams and is dusted over the rest
        n=int((150+230*ripe)*(1 if hi>1 else .13*POLLEN[0])); i=rng.choice(len(q),n,p=(lambda w:w/w.sum())((.12+2.2*np.exp(-((np.sin(ph))/.30)**2))*(1-z**6+.02))); d=norm(q*[1/.13,1/.09,1/.21]); C=q[i]+d[i]*rng.uniform(.002,.022,n)[:,None]+rng.normal(0,.016,(n,3)); V,Fg=grains(C,(.0185 if hi>1 else .032),rng,hi>1 and POLLEN[1]); m.add(V,Fg,POL,at=(0,0,0,.5))
    return m.pack()
@functools.lru_cache(None)
def anthers(hi):
    r=np.random.default_rng(55); return [anther(r,x,hi) for x in ((.0,.35,.6,.75,.9,1.,1.,.8) if hi else (.2,.7,1.))]
def stamens(m,rng,n=33,hi=True,open_=1.,age=.5,drop=0.):
    """Outer and inner ring. Filaments rise from the cup rim, bow outward and nod back in."""
    A=anthers(hi); tips=[]
    for i in range(n):
        outer=i%2==0; az=2*math.pi*(i+rng.uniform(-.32,.32))/n; r0=1.78 if outer else 1.45; z0=-.25 if outer else -.75; ln=rng.uniform(6.2,8.2) if outer else rng.uniform(3.6,6.0); lean=math.radians((rng.uniform(24,52) if outer else rng.uniform(4,28))*open_**.7); 
        if rng.random()<.12: lean*=rng.uniform(.1,.5)
        ns=(16 if hi>1 else 10) if hi else 4; t=np.linspace(0,1,ns); bow=rng.uniform(.10,.55)*open_; a=lean*1.25-bow*1.6*(t-.25)-.12*(1-t)**3; ds=ln/(ns-1); rr=r0+np.concatenate([[0],np.cumsum(np.sin(a[:-1]))*ds]); zz=z0+np.concatenate([[0],np.cumsum(np.cos(a[:-1]))*ds]); saz=az+rng.normal(0,.10)*t**1.5+.02*np.sin(t*5+i)
        C=np.stack([rr*np.cos(saz),rr*np.sin(saz),zz],1); C[:,:2]+=rng.normal(0,.03,(1,2))*t[:,None]; R=.088*(1-.52*t**.8)*rng.uniform(.88,1.1)+.03*np.exp(-t/.05); V,F,uv,_=tube(C,R,(10 if hi>1 else 6) if hi else 3); m.add(V,F,FIL,uv,at=np.stack([uv[:,1],np.full(len(V),age),0*uv[:,1],np.full(len(V),rng.random())],1))
        if rng.random()<drop: continue
        d=norm(C[-1]-C[-2]); ax=norm(np.cross(d,rng.normal(0,1,3))+d*rng.normal(0,.35)); M=frame_from(ax,d)@rotz(rng.uniform(-.5,.5)); m.put(A[int(rng.integers(len(A)))],M,C[-1]+d*.17,rng.uniform(.86,1.10)); tips.append(C[-1])
    return tips
def pistil(m,rng,hi=True,ln=7.6):
    n=30 if hi else 5; t=np.linspace(0,1,n); b=rng.uniform(-.7,.7,2); C=np.stack([b[0]*np.sin(t*2.6),b[1]*np.sin(t*2.2),-5.2+t*(ln+5.2)],1); R=.20-.075*t+.10*np.exp(-t/.05)+.06*sstep(t,.94,1); V,F,uv,_=tube(C,R,16 if hi else 4,cap=False); m.add(V,F,STY,uv,at=np.stack([uv[:,1],uv[:,0],0*uv[:,1],0*uv[:,1]+.5],1))
    P,F=sphere(22 if hi else 5,36 if hi else 6); ph=np.arctan2(P[:,1],P[:,0]); z=P[:,2]; r=np.hypot(P[:,0],P[:,1]); w=.50*(1+.13*np.cos(2*ph+.6)+.06*np.cos(3*ph)); q=np.stack([np.cos(ph)*r*w,np.sin(ph)*r*w,.25*z-.05*np.exp(-((r)/.42)**2)*(z>0)-.085*np.exp(-(np.sin(ph)*r/.13)**2)*(z>0)*(1-r**4)],1); q*=1+(.05*noise2(P[:,0]*7+3,P[:,1]*7+z*3,41))[:,None]
    M=frame_from(norm(C[-1]-C[-3])+rng.normal(0,.10,3)); m.add(q@M.T+C[-1]+M[:,2]*.10,F,STG,at=(0,0,0,.5))
    if hi: # wet papillae on the stigma and a few caught grains
        S,Nn=scatter(q,F,900 if hi>1 else 200,rng); k=S[:,2]>-.02; V,Fg=grains(S[k],.017,rng); m.add(V@M.T+C[-1]+M[:,2]*.10,Fg,STG,at=(0,0,0,.8)); S,Nn=scatter(q,F,26,rng); S=S[S[:,2]>.02]; V,Fg=grains(S+Nn[:len(S)]*.02*0+[0,0,.02],.019,rng); m.add(V@M.T+C[-1]+M[:,2]*.10,Fg,POL,at=(0,0,0,.5))
def calyx(m,rng,hi=True,refl=.25,hair=True,open_=1.,fine=True):
    """Cup and tube, five toothed sepals, the join with the stalk. Downy all over."""
    k=48 if hi else 8; zz=np.array([.10,.02,-.35,-1.2,-2.6,-4.0,-5.2,-6.2,-6.9,-7.5]); rr=np.array([2.16,2.24,2.18,1.92,1.72,1.66,1.60,1.36,.98,.60]); 
    if hi: q=np.linspace(0,1,34); u=np.linspace(0,1,len(zz)); zz,rr=[np.interp(q,u,a) for a in (zz,rr)]
    a=np.arange(k)*2*math.pi/k; rib=1+.022*np.cos(5*a+math.pi)+.012*np.cos(10*a); f=np.linspace(0,1,len(zz)); V=np.stack([rr[:,None]*np.cos(a)*(1+(rib-1)*(1-f[:,None]**2)),rr[:,None]*np.sin(a)*(1+(rib-1)*(1-f[:,None]**2)),np.broadcast_to(zz[:,None],(len(zz),k))],-1).reshape(-1,3); V=V+(.02*noise2(np.tile(a*3,len(zz)),V[:,2]*1.3,51))[:,None]*norm(V*[1,1,0]); F=quads(len(zz),k,True)[:,::-1]; at=np.stack([np.repeat(f,k),np.tile(a/(2*math.pi),len(zz)),np.zeros(len(V)),np.full(len(V),rng.random())],1); m.add(V,F,CAL,at=at)
    zi=np.array([.10,-.05,-.4,-1.3,-2.6,-4.2,-5.4,-5.6]); ri=np.array([2.16,1.98,1.86,1.62,1.40,1.30,.85,.02]); 
    if hi: q=np.linspace(0,1,26); u=np.linspace(0,1,len(zi)); zi,ri=[np.interp(q,u,b) for b in (zi,ri)]
    Vi=np.stack([ri[:,None]*np.cos(a),ri[:,None]*np.sin(a),np.broadcast_to(zi[:,None],(len(zi),k))],-1).reshape(-1,3); m.add(Vi,quads(len(zi),k,True),INN,at=np.stack([np.repeat(np.linspace(0,1,len(zi)),k),np.tile(a/(2*math.pi),len(zi)),np.zeros(len(Vi)),np.full(len(Vi),.5)],1))
    if hi and hair: P,N=scatter(V,F,2600 if hi>1 else 1300,rng); Hv,Hf=hairs(P,N,rng,.46,.0085,lean=(0,0,.35)); m.add(Hv,Hf,HAI)
    for i in range(5):
        az=(i+.5)*2*math.pi/5+rng.normal(0,.05); ns,nv=((190,25) if hi>1 else (80,13) if fine else (34,7)) if hi else (5,3); s=np.linspace(0,1,ns); v=np.linspace(-1,1,nv); L=rng.uniform(4.8,5.9); W=rng.uniform(1.25,1.5); hw=W*np.clip((.72+.55*s)*(1-s**2.4)**.85,0,None)+.02; tq=s*9.3+.35*np.sin(s*7+i*2)+.2; tooth=np.clip(((tq%1.)-.12)/.62,0,1)**1.5*np.clip((1-(tq%1.))/.16,0,1)**.8*(.13+.10*noise1(np.floor(tq)*1.7,60+i))*(s>.14)*(s<.98) if hi else 0*s; S,Vv=np.meshgrid(s,v,indexing='ij'); X=Vv*(hw[:,None]+(np.abs(Vv)**5)*tooth[:,None]); y=S*L; c=refl*(.5+rng.uniform(-.3,.5)); b=.02*open_+(1-open_)*1.35; ang=b-c*2.2*S-.2*(1-open_)*S; Y=np.cumsum(np.cos(ang),0)*L/(ns-1); Z=np.cumsum(np.sin(ang),0)*L/(ns-1); Zc=.10*X*X-.10*np.exp(-(Vv/.16)**2)*(1-S)*(1-0*S)
        for side,th in ((1,.0),(-1,-.20)):                   # front and back, so the sepal is as thick as a real one
            tk=th*(1-.85*S)*(1-Vv**4*.9); G=np.stack([X,2.12+Y-Y[0]-(Zc+tk)*np.sin(ang),.0+Z-Z[0]+(Zc+tk)*np.cos(ang)],-1).reshape(-1,3)@rotz(az-math.pi/2+math.pi/2).T; Fs=quads(ns,nv) if side>0 else quads(ns,nv)[:,::-1]; m.add(G,Fs,SEP,at=np.stack([S.ravel(),np.abs(Vv).ravel(),np.full(S.size,float(side<0)),np.full(S.size,rng.random())],1))
            if hi and hair: P,N=scatter(G,Fs,(520 if side<0 else 160)//(1 if hi>1 else 2),rng); Hv,Hf=hairs(P,N,rng,.36,.0078); m.add(Hv,Hf,HAI)
def stalk(m,a,b,rng,hi=True,r0=.42,r1=.50,sag=.18,axis=None,hair=True):
    """Pedicel from the umbel point b up to the calyx foot a (its end leaves along axis)."""
    a=np.asarray(a,float); b=np.asarray(b,float); L=np.linalg.norm(a-b); ax=norm(a-b) if axis is None else norm(axis); mid=(a+b)/2-ax*L*sag+rng.normal(0,.05,3)*L; n=26 if hi else 5; t=np.linspace(0,1,n)[:,None]; C=(1-t)**2*b+2*t*(1-t)*mid+t*t*a; R=(r0+(r1-r0)*t[:,0])*(1+.05*np.sin(t[:,0]*17)*hi)+.14*np.exp(-t[:,0]/.05); V,F,uv,N=tube(C,R,14 if hi else 4,cap=False); m.add(V,F,PED,uv,at=np.stack([uv[:,1],uv[:,0],0*uv[:,1],np.full(len(V),rng.random())],1))
    if hi and hair: P,Nn=scatter(V,F,int((95 if hi>1 else 55)*L),rng); Hv,Hf=hairs(P,Nn,rng,.52,.0085); m.add(Hv,Hf,HAI)
def layout(seed,open_=1.,hero=False):
    """Where each petal of a flower goes: outline, form, azimuth, elevation, twist, height."""
    r=np.random.default_rng(300+seed); o=[]; base=r.uniform(.05,.24)*open_+(1-open_)*1.05
    for i in range(5):
        k=i if hero else int(r.integers(0,NP)); f=Form(0 if hero and i==0 else seed*5+i+1,open_,hero and i==0); az=i*2*math.pi/5+(0 if i==0 and hero else r.normal(0,.055)); el=(base+r.normal(0,.07)); tw=math.radians(r.uniform(6,13)); 
        if hero: el=[.13,.09,.17,.12,.20][i]; tw=math.radians([9,10,8,11,8][i])
        o.append((k,f,az,el,tw,.05*(i%2)))
    return o
def flower(m,seed,n=60,hi=True,open_=1.,hero=False,skip=(),only=None,center=True,nst=33,age=.5,hair=True,drop=.0,lay=None,ns=None):
    r=np.random.default_rng(900+seed)
    for i,(k,f,az,el,tw,z) in enumerate(lay or layout(seed,open_,hero)):
        if i in skip or (only is not None and i!=only): continue
        petal(m,k,f,ns[i] if ns else n,az,el,tw,z,rim=n>14,rnd=r.random())
    if center:
        calyx(m,r,hi,hair=hair,open_=open_,fine=n>=44); 
        if open_>.45: stamens(m,r,nst,hi,open_,age,drop); pistil(m,r,hi)
def hero_frame():
    """Centre, normal and tip direction of petal 0 of the hero flower, flower space, mm."""
    k,f,az,el,tw,z=layout(0,1.,True)[0]; g=lambda x,y: place(f(np.array([x]),np.array([y]),shape(k)),az,el,tw,z=z)[0]; c=g(0.,T.YC); a=g(0.,T.YC+.6)-g(0.,T.YC-.6); b=g(.6,T.YC)-g(-.6,T.YC); n=norm(np.cross(b,a)); d=norm(a-n*(a@n)); return c,n,d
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
def umbel(seed,hi=False,n=26,parts=None,hair=False,nfl=None,nst=30):
    """Four to six flowers on downy stalks from one bud, now and then a bud that is still closed. z points away from the twig."""
    r=np.random.default_rng(2200+seed); m=Mesh(); k=nfl or int(r.choice([4,5,5,5,6])); scales(m,r,hi); a0=r.uniform(0,6.28)
    for i in range(k):
        az=a0+2*math.pi*(i+r.uniform(-.22,.22))/k; th=math.radians(r.uniform(38,80)) if i else math.radians(r.uniform(2,24)); d=np.array([math.sin(th)*math.cos(az),math.sin(th)*math.sin(az),math.cos(th)]); L=r.uniform(15.,25.); foot=d*L+np.array([0,0,1.0]); ax=norm(d+r.normal(0,.28,3)); M=frame_from(ax,r.normal(0,1,3))@rotz(r.uniform(0,6.28)); u=r.random(); sc=r.uniform(.92,1.07)
        if u<.11: q=Mesh(); bud(q,int(r.integers(0,999)),r.uniform(.72,1.),hi,n=max(7,n//2),hair=hair); q=q.pack(); sc*=.95
        else: op=1. if u>.21 else r.uniform(.42,.75); q=parts(int(r.integers(0,24)),op) if parts else None
        if q is None: q=Mesh(); flower(q,seed*7+i+40,n,hi,op,nst=nst,hair=hair,age=r.random()*.8,drop=0.); q=q.pack()
        m.put(q,M,foot+ax*7.4*sc,sc); stalk(m,foot,d*1.2+np.array([0,0,.4]),r,hi,axis=ax,hair=hair)
    return m.pack()
