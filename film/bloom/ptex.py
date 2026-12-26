"""Petal pictures: the vein network, the cell relief and the outline of every petal. Everything is computed here, nothing is painted or photographed.
Flat petal space, millimetres: x across, y from the claw (0) to the tip. Fan space, millimetres: U away from the claw, V to the left, both zero at the centre of the hero petal."""
import os,sys,math,ctypes,subprocess,numpy as np
from numba import njit,prange
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(HERE,'cache')
LP=13.4; YC=.56*LP; DEL=2.6; RC=YC+DEL                    # length, height of the hero point, fan origin below the claw, fan radius there
FX0,FY0,FS=-8.,-1.2,16.                                    # flat picture: corner and size
TILE=4.7                                                   # cell tile, mm (4.7 by 4.698)
PATCH=1.2                                                  # half size of the close patch, mm
def fan(x,y):
    r=np.hypot(x,y+DEL); return r-RC,-np.arctan2(x,y+DEL)*RC
def unfan(U,V):
    r=U+RC; a=-V/RC; return r*np.sin(a),r*np.cos(a)-DEL
# ------------------------------------------------------------ outline
def _wave(th,r,lo,hi,n,amp):
    o=np.zeros_like(th)
    for _ in range(n): f=int(r.integers(lo,hi)); o=o+r.normal()*np.cos(f*th+r.uniform(0,6.28))/f**.55
    return o*amp
class Shape:
    """Outline of one petal, seen from its middle: R(theta), theta measured from the tip, positive to the right.
    Measured on photographs of Somei-yoshino: a narrow claw, widest a little above the middle, a smooth margin with a few gentle waves and one narrow rounded notch."""
    def __init__(s,k):
        r=np.random.default_rng(900+k); s.k=k; s.hero=k==0; from scipy.interpolate import PchipInterpolator as Pc
        n=7200; th=np.linspace(-math.pi,math.pi,n,endpoint=False); s.th=th; j=lambda a,b: 1. if k==0 else r.uniform(a,b)
        s.L=LP*j(.94,1.07); s.wl=6.45*j(.90,1.06); s.wr=6.55*j(.90,1.06); s.cy=.545*s.L
        # half width from the claw to the middle, then a full round top
        q=np.array([0,.03,.08,.15,.25,.35,.45,.545]); hw=np.array([.110,.140,.262,.485,.735,.890,.975,1.])*np.r_[1,1,1,[1+.05*r.normal()*(k>0) for _ in range(3)],1,1]; f=Pc(q,hw)
        ct,st=np.cos(th),np.sin(th); w=np.where(st>0,s.wr,s.wl); up=s.L-s.cy; p=2.28 if k==0 else r.uniform(2.12,2.42); R=(np.abs(st/w)**p+np.abs(ct/up)**p)**(-1/p)
        for m,i in ((s.wl,(st<=0)&(ct<0)),(s.wr,(st>0)&(ct<0))):     # below the middle: turn the width curve into a radius
            u=np.linspace(0,.545,1500); a_=np.arctan2(m*f(u),(.545-u)*s.L); ra=np.hypot(m*f(u),(.545-u)*s.L); foot=np.abs(np.abs(th[i])-math.pi); R[i]=np.where(foot<a_[0],s.cy/np.cos(np.minimum(foot,a_[0])),np.interp(foot,a_,ra))
        g=lambda x: x if n<9 else np.convolve(np.r_[x[-24:],x,x[:24]],np.hanning(49)/np.hanning(49).sum(),'valid'); R=g(R); s.Rs=R.copy(); cl=np.exp(-((np.abs(np.abs(th)-math.pi))/.30)**2); top=np.clip((np.cos(th)+.55)/1.2,0,1)
        # one notch at the tip: a rounded cleft between two shoulders of unequal height
        a0=.02 if k==0 else r.normal(0,.05); dep=1.00 if k==0 else r.uniform(.45,1.45); wd=.036 if k==0 else r.uniform(.026,.050); u=(th-a0)/wd; R=R-dep/(1+(u*(1+.18*np.tanh(u*r.normal())))**2)**.82+.16*np.exp(-((u*wd-.26)/.16)**2)*r.uniform(.2,1.2)+.16*np.exp(-((u*wd+.26)/.16)**2)*r.uniform(.2,1.2)
        R=R+(_wave(th,r,3,8,4,.075)+_wave(th,r,11,24,5,.030)*top+_wave(th,r,40,90,8,.012)*top+_wave(th,r,150,420,14,.0060)*top)*(1-cl)
        s.nicks=[]
        for _ in range(1 if k==0 else int(r.integers(0,3))):  # a petal that has met the wind: one or two shallow nicks, rounded at the bottom
            a=r.uniform(.35,1.6)*r.choice([-1,1]); d=r.uniform(.05,.22); w_=r.uniform(.010,.030); q=(th-a)/w_; R=R-d/(1+q*q*(1+.3*np.tanh(q)))**1.6; s.nicks.append((a,d,w_))
        s.R=R; s.brown=[(a,w_*r.uniform(1.5,3.2),r.uniform(.25,.8)) for a,d,w_ in s.nicks if r.random()<.6]
    def at(s,th,smooth=False):
        x=(np.asarray(th)+math.pi)/(2*math.pi)*len(s.th); i=np.floor(x).astype(int); f=x-i; A=s.Rs if smooth else s.R; n=len(A); return A[i%n]*(1-f)+A[(i+1)%n]*f
    def grid(s,n):
        """n by n square laid over the petal. Returns flat x, y."""
        a=np.linspace(-1,1,n); A,B=np.meshgrid(a,a); X=A*np.sqrt(1-B*B/2); Y=B*np.sqrt(1-A*A/2); r=np.hypot(X,Y); th=np.arctan2(X,Y); q=r*s.at(th,True)+(s.at(th)-s.at(th,True))*np.clip(r,0,1)**7
        k=.93*r+.07*r**3; q=q*np.where(r>0,k/np.maximum(r,1e-9),1); return q*np.sin(th),s.cy+q*np.cos(th)
    def edge(s,x,y):
        """Distance to the rim along the ray from the middle, millimetres, positive inside."""
        th=np.arctan2(x,y-s.cy); return s.at(th)-np.hypot(x,y-s.cy)
# ------------------------------------------------------------ veins
def _lib():
    so,src=os.path.join(CACHE,'libskin.so'),os.path.join(HERE,'skin.cpp')
    if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src):
        os.makedirs(CACHE,exist_ok=True); t=so+'.%d'%os.getpid(); subprocess.check_call(['g++','-O3','-march=x86-64-v3','-ffast-math','-fopenmp','-shared','-fPIC','-o',t,src]); os.replace(t,so)
    return ctypes.CDLL(so)
def _micro(s,j,U):
    L=_lib(); u=(np.asarray(U,float)*1000+1.6).astype(np.float32); o=[np.empty(len(u),np.float32) for _ in range(3)]; P=lambda a:a.ctypes.data_as(ctypes.c_void_p); L.vein_line(s,j,P(u),len(u),*map(P,o)); return o[0]/1000-.0008,o[1],o[2]/1000
def radial(x,y): r=np.hypot(x,y+DEL); return np.stack([x/r,(y+DEL)/r],-1)
def grow_veins(k,step=.05,kill=.23,nat=1500):
    """The supply lines of a petal, grown the way a leaf grows them: every spot of tissue calls for a line, the nearest line answers and forks. Flat space, mm.
    The hero petal keeps the threads of the join frames in its middle. Returns places, parents, half widths and strengths."""
    r=np.random.default_rng(4100+k); sh=Shape(k); hero=k==0; A=[]
    while sum(map(len,A))<nat: p=r.uniform([-8,.9],[8,15],(6000,2)); e=sh.edge(p[:,0],p[:,1]); u,v=fan(p[:,0],p[:,1]); ok=(e>.34)&(r.random(6000)<np.clip(.35+.65*p[:,1]/8,0,1)); ok&=~((np.abs(u)<1.45)&(np.abs(v)<1.22)) if hero else True; A.append(p[ok])
    A=np.concatenate(A)[:nat]; tag=np.full(len(A),-1); lines=[]
    if hero:
        for j in range(-4,5):
            u=np.arange(-1.30,1.3001,.05); v,st,wd=_micro(0,j,u)
            if abs(v[len(u)//2])<1.12: lines.append((u,v,wd,st))
        A=np.concatenate([A,[np.stack(unfan(l[0][:1],l[1][:1]),-1)[0] for l in lines]]); tag=np.r_[tag,np.arange(len(lines))]
    nr=8 if k%3 else 9; P=[]; par=[]; D=[]; fix=[]
    for x in np.linspace(-.52,.52,nr): P.append((x,.02)); par.append(-1); D.append(radial(x,.3)); fix.append(None)
    P=[np.array(p) for p in P]; alive=np.ones(len(A),bool); wait={}; best=np.full(len(A),1e9); own=np.zeros(len(A),int); lock=set(); new=list(range(len(P)))
    def look(ids):
        for i in ids:
            w=A-P[i]; a=w@D[i]; b=w[:,0]*D[i][1]-w[:,1]*D[i][0]; d=np.where(a>0,np.hypot(a,2.1*b),np.hypot(3.*a,2.4*b)+.5); m=d<best; best[m]=d[m]; own[m]=i
    look(new)
    for it in range(900):
        ia=np.where(alive)[0]
        if not len(ia) and not wait: break
        g={}; [g.setdefault(own[i],[]).append(i) for i in ia]; new=[]
        for n_,ids in g.items():
            w=A[ids]-P[n_]; w=w/np.maximum(np.linalg.norm(w,axis=1),1e-9)[:,None]; q=w.mean(0); d=q/max(np.hypot(*q),1e-9)+.95*D[n_]+.42*radial(*P[n_])+r.normal(0,.13,2); d/=np.hypot(*d); p=P[n_]+d*step; P.append(p); par.append(int(n_)); D.append(d); fix.append(None); new.append(len(P)-1)
        N=np.array([P[i] for i in new]); hit=np.zeros(len(A),bool)
        for i,p in zip(new,N):
            dd=np.hypot(*(A-p).T); h=alive&(dd<np.where(tag>=0,.12,kill)); 
            for q in np.where(h&(tag>=0))[0]: # reached one of the threads of the middle: it becomes part of the tree
                u,v,wd,st=lines[tag[q]]; X=np.stack(unfan(u,v),-1); pr=i
                for m in range(len(u)): P.append(X[m]); par.append(pr); D.append(radial(*X[m])); fix.append((wd[m],st[m],float(np.hypot(u[m],v[m]))) if abs(u[m])<1. else None); pr=len(P)-1
                wait.setdefault(it+46,[]).append(pr); h[q]=True
            hit|=h
        alive&=~hit; stuck=np.zeros(len(A),int) if it==0 else stuck; new=new+wait.pop(it,[]); look(new); stuck=np.where(alive,stuck+1,0); alive&=stuck<420
    P=np.array(P); par=np.array(par); n=len(P); kids=[[] for _ in range(n)]
    for i in range(n):
        if par[i]>=0: kids[par[i]].append(i)
    far=np.zeros(n,int)                                      # length of the longest line beyond each place: stubs shorter than a third of a millimetre are dropped
    for i in range(n-1,0,-1):
        if par[i]>=0: far[par[i]]=max(far[par[i]],far[i]+1)
    keep=np.ones(n,bool)
    for i in range(n):
        if par[i]>=0: keep[i]=keep[par[i]] and (len(kids[par[i]])<2 or far[i]>=8 or fix[i] is not None or far[i]==max(far[j] for j in kids[par[i]]))
    ix=np.cumsum(keep)-1; P=P[keep]; par=np.array([-1 if q<0 else ix[q] for q in par[keep]]); fix=[f for f,q in zip(fix,keep) if q]; n=len(P); kids=[[] for _ in range(n)]
    for i in range(n):
        if par[i]>=0: kids[par[i]].append(i)
    w=np.zeros(n); order=range(n-1,-1,-1)
    for i in order: w[i]=sum(w[j] for j in kids[i]) or 1.
    s=.0046*w**.40; s=np.minimum(s,.0250); t=np.clip(.36+.56*(s-.0046)/.0145,0,1); free=np.array([f is None for f in fix]); m=[max(c,key=lambda j:w[j]) if c else i for i,c in enumerate(kids)]; m=np.array(m); pa=np.where(par>=0,par,np.arange(n))
    for i in np.where(~free)[0]: f=min(max((fix[i][2]-.38)/.60,0),1); f=f*f*(3-2*f); s[i],t[i]=fix[i][0]*(1-f)+s[i]*f,fix[i][1]*(1-f)+t[i]*f       # full strength where the join frames look, then the strength the tree gives them
    for q in range(24): S=.5*s+.25*(s[m]+s[pa]); T_=.5*t+.25*(t[m]+t[pa]); s=np.where(free,S,s); t=np.where(free,T_,t)
    for q in range(12): X=.5*P+.25*(P[m]+P[pa]); P=np.where((free&(par>=0)&(m!=np.arange(n)))[:,None],X,P)
    return P,par,kids,w,s,t,sh,r
def network(k):
    """Vein lines of petal k as polylines (U, V, half width mm, strength) in fan space: the grown tree, and the loops that close it near the rim."""
    P,par,kids,w,s,t,sh,r=grow_veins(k); out=[]; from scipy.spatial import cKDTree; from scipy.interpolate import CubicSpline
    st=[(i,-1) for i in range(len(P)) if par[i]<0]; run=np.zeros(len(P),int); rid=0; ends=[]
    while st:
        i,p=st.pop(); c=[p,i] if p>=0 else [i]; rid+=1; run[i]=rid
        while kids[i]: q=sorted(kids[i],key=lambda j:-w[j]); st+=[(j,i) for j in q[1:]]; i=q[0]; c.append(i); run[i]=rid
        ends.append(i); c=np.array(c)
        if len(c)<3: continue
        a=s[c].copy(); b=t[c].copy()
        if p>=0: a[0]=min(a[0],a[1]*1.7); b[0]=max(b[1],b[0]*.8)          # a side line leaves with a short funnel, no square joint
        u=np.arange(len(c)); f=np.linspace(0,len(c)-1,len(c)*3); X=CubicSpline(u,P[c])(f); U,V=fan(X[:,0],X[:,1]); out.append(np.stack([U,V,np.interp(f,u,a),np.interp(f,u,b)],1))
    kd=cKDTree(P)
    for i in ends: # a loose end bends over to the next line
        d=P[i]-P[par[i]] if par[i]>=0 else np.array([0,1.]); d=d/max(np.hypot(*d),1e-9); q=np.array(kd.query_ball_point(P[i],1.15)); v=P[q]-P[i]; L=np.hypot(*v.T); ok=(run[q]!=run[i])&(L>.15)&((v@d)>-.25*L)
        if not ok.any() or r.random()<.10: continue
        q,v,L=q[ok],v[ok],L[ok]; j=int((L*(1.35-(v@d)/L)).argmin()); e=q[j]; f=np.linspace(0,1,30)[:,None]; h=L[j]; g=P[e]-P[i]; b=(1-f)**2*P[i]+2*f*(1-f)*(P[i]+d*h*.55+g*.12)+f*f*P[e]; b=b+np.sin(f*math.pi)*CubicSpline(np.linspace(0,1,6),r.normal(0,.035*h,(6,2)))(f[:,0]); U,V=fan(b[:,0],b[:,1]); out.append(np.stack([U,V,np.linspace(s[i],min(s[e],.0052),30),np.linspace(t[i],min(t[e],.45),30)],1))
    if k==0:                                                 # the second, slanting family of the join
        u=np.linspace(-1.9,1.9,96)
        for j in range(-3,4):
            v,st_,wd=_micro(1,j,u); f=1-np.clip((np.hypot(u,v)-.40)/.55,0,1); f=f*f*(3-2*f)
            if (st_*f).max()>.02: out.append(np.stack([u,v,wd,st_*f],1))
    return out
NLU,NLV=.44,.27                                             # size of the meshes of the fine net, mm along and across the petal
def regions(net,k,n=2048):
    """Which patch of tissue between the grown lines each spot belongs to."""
    from scipy import ndimage as N; img=np.zeros((n,n),np.float32); q=[np.column_stack([p[:,:2],np.full(len(p),.0068),np.ones(len(p))]) for p in net]; _raster(img,segs(q,True,None),0,FS/n,FX0,FY0,16); lab,c=N.label(img<.42); i=N.distance_transform_edt(lab==0,return_distances=False,return_indices=True); return lab[i[0],i[1]].astype(np.int32)
@njit(parallel=True,fastmath=True,cache=True)
def _net(img,lab,rnd,x0,y0,px,flat,hero,fx,fy,lpx,rc,dl,lu,lv):
    """Third order veins: a mesh that fills each patch by itself and therefore always meets the larger lines in a T."""
    H,W=img.shape; nl=lab.shape[0]; M=rnd.shape[0]
    for j in prange(H):
        y=y0+(j+.5)*px
        for i in range(W):
            x=x0+(i+.5)*px
            if flat: R=math.sqrt(x*x+(y+dl)*(y+dl)); U=R-rc; V=-math.atan2(x,y+dl)*rc; fxx=x; fyy=y
            else: U=x; V=y; R=U+rc; an=-V/rc; fxx=R*math.sin(an); fyy=R*math.cos(an)-dl
            li=int((fxx-fx)/lpx); lj=int((fyy-fy)/lpx)
            if li<0 or lj<0 or li>=nl or lj>=nl or fyy<.25: continue
            me=lab[lj,li]; kr=R/rc; w1=math.sin(U*5.1+1.3*math.sin(V*3.3+k0(me)))*.045+math.sin(U*13.+V*9.)*.012; w2=math.sin(V*6.7+1.1*math.sin(U*4.1))*.05
            a=(U+w2)/lu+40.; b=(V+w1)/lv+60.; jb=int(math.floor(b)); d1=1e9; d2=1e9; ax=0.;ay=0.;bx=0.;by=0.; h1=0; h2=0
            for q in range(jb-2,jb+3):
                ia=int(math.floor(a-.5*(q&1)))
                for p in range(ia-2,ia+3):
                    rr=rnd[p%M,q%M]; sa=p+.5*(q&1)+.5+.62*(rr[0]-.5); sb=q+.5+.58*(rr[1]-.5); su=(sa-40.)*lu; sv=(sb-60.)*lv; sr=su+rc; an=-sv/rc; sx=sr*math.sin(an); sy=sr*math.cos(an)-dl; qi=int((sx-fx)/lpx); qj=int((sy-fy)/lpx)
                    if qi<0 or qj<0 or qi>=nl or qj>=nl or lab[qj,qi]!=me: continue
                    du=(sa-a)*lu; dv=(sb-b)*lv*kr; d=du*du+dv*dv; hh=(p%M)*7919+(q%M)*104729
                    if d<d1: d2=d1; bx=ax; by=ay; h2=h1; d1=d; ax=du; ay=dv; h1=hh
                    elif d<d2: d2=d; bx=du; by=dv; h2=hh
            if d2>1e8: continue
            gx=bx-ax; gy=by-ay; g=math.sqrt(gx*gx+gy*gy)+1e-9; e=(d2-d1)/(2*g); z=((h1^h2)*2654435761)&0xffffff; z=z/16777216.; s=.0036+.0016*z; v=(.13+.21*((z*7.31)%1.))*math.exp(-.5*(e/s)**2) if z>.07 else 0.
            if hero: f=(math.sqrt(U*U+V*V)-.60)/.6; f=min(max(f,0.),1.); v*=f*f*(3-2*f)
            if v>img[j,i]: img[j,i]=v
@njit
def k0(m): return (m*2.399)%6.283
def net_table(k): return np.random.default_rng(5200+k).random((97,97,2)).astype(np.float32)
@njit(parallel=True,fastmath=True,cache=True)
def _raster(img,seg,start,px,x0,y0,bands):
    H,W=img.shape; nb=bands
    for b in prange(nb):
        j0=b*H//nb; j1=(b+1)*H//nb
        for i in range(len(seg)):
            ax,ay,sa,ta,bx,by,sb,tb=seg[i]; m=3.3*max(sa,sb); lo=min(ay,by)-m; hi=max(ay,by)+m; a0=max(j0,int((lo-y0)/px)); a1=min(j1,int((hi-y0)/px)+2)
            if a0>=a1: continue
            i0=max(0,int((min(ax,bx)-m-x0)/px)); i1=min(W,int((max(ax,bx)+m-x0)/px)+2)
            if i0>=i1: continue
            dx=bx-ax; dy=by-ay; L=dx*dx+dy*dy+1e-12
            for j in range(a0,a1):
                y=y0+(j+.5)*px
                for q in range(i0,i1):
                    x=x0+(q+.5)*px; t=((x-ax)*dx+(y-ay)*dy)/L; t=0. if t<0 else (1. if t>1 else t); ex=x-ax-t*dx; ey=y-ay-t*dy; s=sa+(sb-sa)*t; d=(ex*ex+ey*ey)/(s*s)
                    if d<11:
                        v=(ta+(tb-ta)*t)*(math.exp(-.5*d)-.004)
                        if v>img[j,q]: img[j,q]=v
def segs(L,flat,shape=None):
    S=[]
    for p in L:
        U,V,s,t=p.T; sc=1.
        if flat:
            x,y=unfan(U,V); 
            if shape is not None: e=shape.edge(x,y); t=t*np.clip((e-.02)/.55,0,1)**.7; s=s*np.clip(.55+.45*e/1.6,.5,1.); 
            keep=(y>-DEL)
        else: x,y=U,V
        q=np.stack([x,y,s,t],1); S.append(np.concatenate([q[:-1],q[1:]],1))
    S=np.concatenate(S); return S[(S[:,3]>.005)|(S[:,7]>.005)].astype(np.float64)
def relief(k):
    """The soft relief of petal k as an array, rows from the claw upward, 0 (over a large line) to 1 (between lines)."""
    if k not in _RL: _RL[k]=np.asarray(Image.open(os.path.join(CACHE,'relief_%02d.png'%k))).astype(np.float32)[::-1]/65535
    return _RL[k]
_RL={}
def relief_at(k,x,y):
    from scipy.ndimage import map_coordinates as M; Z=relief(k); n=len(Z); return M(Z,[(np.asarray(y)-FY0)/FS*n-.5,(np.asarray(x)-FX0)/FS*n-.5],order=1,mode='nearest')
def save8(a,fn): t=fn+'.%d.tmp'%os.getpid(); Image.fromarray(a).save(t,'PNG',compress_level=2); os.replace(t,fn)
def ensure(nvar=10,threads=2):
    """Bakes what is missing. Returns a dict of file names."""
    os.makedirs(CACHE,exist_ok=True); F={}; L=_lib(); P=lambda a:a.ctypes.data_as(ctypes.c_void_p)
    for name,u0,v0,du,n in (('cell_tile',-TILE*500,-TILE*500,TILE*1000/4096,4096),('cell_patch',-PATCH*1000,-PATCH*1000,PATCH*2000/8192,8192)):
        a,b=[os.path.join(CACHE,name+s+'.png') for s in ('_nor','_aux')]; F[name]=a; F[name+'_aux']=b
        if not(os.path.exists(a) and os.path.exists(b)):
            N=np.empty((n,n,3),np.uint8); X=np.empty((n,n),np.uint8); L.bake(ctypes.c_float(u0+1.6),ctypes.c_float(v0+.8),ctypes.c_float(du),n,ctypes.c_float(1.),P(N),P(X),threads); save8(N[::-1],a); save8(X[::-1],b)   # picture rows run downward, v runs up
    for name in ('cell_tile','cell_patch'):
        b=F[name+'_aux']; q=b.replace('.png','_s.png'); F[name+'_aux']=q
        if not os.path.exists(q): save8(np.asarray(Image.open(b).resize((2048,2048),Image.BOX)),q)
    import numba; numba.set_num_threads(min(threads,numba.config.NUMBA_NUM_THREADS))
    for k in range(nvar):
        fn,sm,re_=[os.path.join(CACHE,'%s_%02d%s.png'%(a,k,b)) for a,b in (('vein2',''),('vein2','_s'),('relief',''))]; F['vein%d'%k]=fn; F['veins%d'%k]=sm; F['relief%d'%k]=re_; pn=os.path.join(CACHE,'vein2_patch.png')
        if k==0: F['vein_patch']=pn
        if not all(map(os.path.exists,(fn,sm,re_))) or (k==0 and not os.path.exists(pn)):
            from scipy import ndimage as N; net=network(k); lab=regions(net,k); rnd=net_table(k); n=4096; sh=Shape(k); img=np.zeros((n,n),np.float32); _net(img,lab,rnd,FX0,FY0,FS/n,True,k==0,FX0,FY0,FS/lab.shape[0],RC,DEL,NLU,NLV); _raster(img,segs(net,True,sh),0,FS/n,FX0,FY0,16); save8((np.clip(img,0,1)**.8*255+.5).astype(np.uint8)[::-1],fn)
            save8(np.asarray(Image.open(fn).resize((1024,1024),Image.BOX)),sm)
            # soft relief: the tissue sinks along the larger lines and swells a little between them. 16 bit, 0 to 1
            q=np.zeros((1024,1024),np.float32); _raster(q,segs(net,True,sh),0,FS/1024,FX0,FY0,16); px=FS/1024; v=N.gaussian_filter(q,.055/px); d=N.distance_transform_edt(q<.30)*px; swell=N.gaussian_filter(np.minimum(d/.34,1)**.8,.07/px); z=np.clip(.62*swell+.38*(1-np.clip(v*2.2,0,1)),0,1); save8((z[::-1]*65535+.5).astype(np.uint16),re_)
            if k==0: img=np.zeros((n,n),np.float32); _net(img,lab,rnd,-PATCH,-PATCH,2*PATCH/n,False,True,FX0,FY0,FS/lab.shape[0],RC,DEL,NLU,NLV); _raster(img,segs(net,False),0,2*PATCH/n,-PATCH,-PATCH,16); save8((np.clip(img,0,1)**.8*255+.5).astype(np.uint8)[::-1],pn)
    F['vein_pack']=pk=os.path.join(CACHE,'vein2_pack.png')                                  # petals 1, 2, 3 share one picture, one per colour, to save memory
    if nvar>3 and (not os.path.exists(pk) or os.path.getmtime(pk)<os.path.getmtime(F['vein3'])): save8(np.stack([np.asarray(Image.open(F['vein%d'%k])) for k in (1,2,3)],-1),pk)
    return F
if __name__=='__main__':
    import time; t=time.time(); print(ensure(int(sys.argv[1]) if len(sys.argv)>1 else 10)); print('%.1f s'%(time.time()-t))
