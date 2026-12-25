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
    """Outline of one petal, seen from its middle: R(theta), theta measured from the tip, positive to the right."""
    def __init__(s,k):
        r=np.random.default_rng(900+k); s.k=k; s.hero=k==0
        n=7200; th=np.linspace(-math.pi,math.pi,n,endpoint=False); s.th=th
        s.L=LP if k==0 else LP*r.uniform(.94,1.08); s.wl=6.45*(1 if k==0 else r.uniform(.90,1.07)); s.wr=6.55*(1 if k==0 else r.uniform(.90,1.07)); s.cy=.545*s.L
        ct,st=np.cos(th),np.sin(th); w=np.where(st>0,s.wr,s.wl); up=s.L-s.cy; dn=s.cy; h=np.where(ct>0,up,dn)
        p=np.where(ct>0,2.35,1.62+.12*r.normal()*(k>0)); R=(np.abs(st/w)**p+np.abs(ct/h)**p)**(-1/p)             # full and round above, narrowing to a claw below
        cl=np.exp(-((np.abs(np.abs(th)-math.pi))/.16)**2); R=R*(1+.02*cl)
        s.Rs=R.copy()
        # notch: two lobes of unequal height, a rounded V between them
        a0=(.02 if k==0 else r.normal(0,.05)); dep=(1.22 if k==0 else r.uniform(.7,2.5)); wd=(.10 if k==0 else r.uniform(.07,.15)); u=(th-a0)
        R=R-dep*np.exp(-np.abs(u/wd)**(1.55 if k==0 else 1.4))+.30*np.exp(-((u-.30)/.20)**2)*r.uniform(.2,1.2)+.30*np.exp(-((u+.30)/.20)**2)*r.uniform(.2,1.2)
        side=np.clip(1-np.abs(np.abs(th)-math.pi)/.0001*0,0,1); top=np.clip((np.cos(th)+.45)/1.2,0,1)
        R=R+_wave(th,r,3,9,4,.13)*(1-cl)+_wave(th,r,14,34,6,.085)*top+_wave(th,r,40,110,10,.055)*top**1.5+_wave(th,r,160,420,16,.022)*top
        s.nicks=[]
        for _ in range(3 if k==0 else int(r.integers(2,6))):  # small tears and bites in the thin rim
            a=r.uniform(.25,1.75)*r.choice([-1,1]); d=r.uniform(.10,.34)*(1 if r.random()<.75 else 1.9); w_=r.uniform(.008,.026); q=th-a; R=R-d*np.exp(-np.abs(q/w_)**1.6)*(1+.35*np.sin(q/w_*1.9+r.uniform(0,6))); s.nicks.append((a,d,w_))
        s.R=R; s.brown=[(a,w_*r.uniform(1.5,3.2),r.uniform(.3,1.)) for a,d,w_ in s.nicks if r.random()<.55]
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
        os.makedirs(CACHE,exist_ok=True); t=so+'.%d'%os.getpid(); subprocess.check_call(['g++','-O3','-march=native','-ffast-math','-fopenmp','-shared','-fPIC','-o',t,src]); os.replace(t,so)
    return ctypes.CDLL(so)
def _micro(s,j,U):
    L=_lib(); u=(np.asarray(U,float)*1000+1.6).astype(np.float32); o=[np.empty(len(u),np.float32) for _ in range(3)]; P=lambda a:a.ctypes.data_as(ctypes.c_void_p); L.vein_line(s,j,P(u),len(u),*map(P,o)); return o[0]/1000-.0008,o[1],o[2]/1000
def network(k):
    """Vein lines in fan space. Dichotomous: threads join toward the claw and part toward the rim, with slanting cross links and loops near the rim.
    Returns a list of (U, V, sigma mm, strength) polylines."""
    r=np.random.default_rng(4100+k); hero=k==0; du=.04; out=[]
    V=[];frc=[]
    if hero:
        js=list(range(-3,4)); c=[(float(_micro(0,j,[0.])[0][0]),j) for j in js]; c=[q for q in c if abs(q[0])<1.02]; c.sort(); V=[q[0] for q in c]; frc=[q[1] for q in c]
    lo=V[0]-r.uniform(.3,.45) if V else -.2; hi=V[-1]+r.uniform(.3,.45) if V else .2
    A=[];x=lo
    while x>-13.6: A.append(x); x-=r.uniform(.30,.62)
    B=[];x=hi
    while x<13.6: B.append(x); x+=r.uniform(.30,.62)
    V0=np.array(A[::-1]+list(V)+B); F0=[None]*len(A)+frc+[None]*len(B); main=int(np.argmin(np.abs(V0+.0)))
    def wander(n): # slow drift of a line, mm at radius RC
        a=r.normal(0,1,n//18+4); b=r.normal(0,1,n//7+6); i=np.arange(n); from scipy.interpolate import CubicSpline as Cs; return Cs(np.arange(len(a))*18.,a)(i)*.040+Cs(np.arange(len(b))*7.,b)(i)*.0055
    for sg,end in ((-1,-RC+1.6),(1,6.6)):                    # toward the claw, then toward the tip
        n=int(abs(end)/du)+1; act=[]
        for i,(v,j) in enumerate(zip(V0,F0)):
            sig=.0070+.0036*r.random()+(.010 if abs(i-main)<1 else 0)
            act.append(dict(v=v,f=j,s=_micro(0,j,[0.])[2][0] if j is not None else sig,st=_micro(0,j,[0.])[1][0] if j is not None else r.uniform(.55,.95),P=[],w=wander(n+2),to=None,lim=r.uniform(.17,.30),sp=r.uniform(.62,1.02),age=0))
            act[-1]['w']=(act[-1]['w']-act[-1]['w'][0])*(1-np.exp(-(np.arange(n+2)/9.)**2)); act[-1]['s0']=act[-1]['s']
        for q in range(n+1):
            U=sg*q*du; kr=(U+RC)/RC; act.sort(key=lambda a:a['v'])
            for a in act:
                v=a['v']+(a['w'][q]/max(kr,.35)**.5 if a['f'] is None else 0)
                if a['f'] is not None:
                    m,st,_=_micro(0,a['f'],[U]); b=min(max((abs(U)-.95)/.45,0),1); b=b*b*(3-2*b); v=float(m[0])*(1-b)+(a.setdefault('v1',float(_micro(0,a['f'],[sg*1.2])[0][0]))+a['w'][q]-a['w'][min(30,q)])*b
                    a['s']=a['s0']*(1-b)+min(a['s0'],.0092)*b
                    if b>=1: a['f']=None; a['v']=v-a['w'][q]/max(kr,.35)**.5
                a['P'].append((U,v,a['s'],a['st']))
            if sg<0:
                for a,b in zip(act[:-1],act[1:]):
                    if a['f'] is None and b['f'] is None and a['to'] is None and b['to'] is None and (b['v']-a['v'])*kr<min(a['lim'],b['lim']): a['to']=b; b['to']=a
                dead=[]
                for a in act:
                    b=a['to']
                    if b is None or b in dead or a in dead: continue
                    m=(a['v']*a['s']**2+b['v']*b['s']**2)/(a['s']**2+b['s']**2); a['v']+=(m-a['v'])*.075; b['v']+=(m-b['v'])*.075; a['w']=a['w'].copy(); 
                    a['age']+=1
                    if abs(a['v']+a['w'][q]/max(kr,.35)**.5-b['v']-b['w'][q]/max(kr,.35)**.5)*kr<.010 or a['age']>46:
                        vb=b['P'][-1]; a['P'].append((U-du,vb[1],a['s'],a['st'])); a['s']=(a['s']**2.6+b['s']**2.6)**(1/2.6); a['st']=min(1.,max(a['st'],b['st'])*1.04); out.append(b['P']+[(U-du,a['P'][-2][1],b['s'],b['st'])]); dead.append(b); a['to']=None; a['age']=0; a['lim']=r.uniform(.17,.30)
                        a['P'].pop()
                act=[a for a in act if a not in dead]
                for a in act: a['s']*=1.0012
            else:
                new=[]
                for i,a in enumerate(act):
                    if a['f'] is not None: continue
                    gl=(a['v']-act[i-1]['v'])*kr if i else 9; gr=(act[i+1]['v']-a['v'])*kr if i+1<len(act) else 9
                    if min(max(gl,.0),max(gr,.0))>0 and (gl+gr)/2>a['sp'] and a['age']<=0 and q>3:   # part in two
                        d=min(gl,gr)*.30/kr; b=dict(a); b['P']=[a['P'][-1]]; b['w']=wander(n+2); b['w']-=b['w'][q]-a['w'][q]; e=r.uniform(.72,.86); f=r.uniform(.66,.84); b['s']=a['s']*f; a['s']*=e; a['sp']=r.uniform(.60,1.0); b['sp']=r.uniform(.60,1.0); g=r.choice([-1,1]); a['dr']=-g*d; b['dr']=g*d; a['age']=b['age']=22; new.append(b)
                    if a['age']>0: a['v']+=a.get('dr',0)*.055; a['age']-=1
                    a['s']*=.9975
                act+=new
        for a in act: out.append(a['P'])
    L=[np.array(p) for p in out if len(p)>3]
    # slanting links between neighbours
    idx=[p for p in L if len(p)>30]
    from scipy.interpolate import interp1d
    fs=[(p[:,0].min(),p[:,0].max(),interp1d(p[np.argsort(p[:,0]),0],p[np.argsort(p[:,0]),1],assume_sorted=True)) for p in idx]
    for _ in range(420):
        U=r.uniform(-7.8,5.6); kr=(U+RC)/RC; vs=sorted([(float(f(U)),i) for i,(a,b,f) in enumerate(fs) if a<U<b])
        if len(vs)<3: continue
        i=int(r.integers(0,len(vs)-1)); (v0,a),(v1,b)=vs[i],vs[i+1]; g=(v1-v0)*kr
        if hero and abs(U)<1.35 and min(abs(v0),abs(v1))<1.1: continue
        if not .16<g<1.1: continue
        dU=g*r.uniform(.8,2.4)*r.choice([-1,1]); U1=U+dU
        if not fs[b][0]<U1<fs[b][1]: continue
        nt=34; t=np.linspace(0,1,nt); e=t*t*(3-2*t); w0=float(fs[b][2](U1)); from scipy.interpolate import CubicSpline as Cs; wob=Cs(np.linspace(0,1,7),r.normal(0,1,7))(t)*np.sin(t*math.pi)**.7*.055*g; bow=r.normal(0,.16)*g*np.sin(t*math.pi); u=U+dU*t+wob*.8; vv=v0+(w0-v0)*(.35*t+.65*e)+(wob+bow)/kr; sg_=r.uniform(.0040,.0066); st=r.uniform(.16,.46); end=1. if r.random()<.72 else r.uniform(.35,.7); fade=np.where(t>end,0,1)*np.clip((end-t)/.12,0,1) if end<1 else 1.; L.append(np.stack([u,vv,np.full(nt,sg_)*(.85+.3*np.abs(t-.5)),np.broadcast_to(st*fade,(nt,)).copy()],1))
    if hero:                                                 # the second, slanting family of the join
        u=np.linspace(-1.9,1.9,96)
        for j in range(-3,4):
            v,st,w=_micro(1,j,u); f=1-np.clip((np.hypot(u,v)-.9)/.6,0,1); f=f*f*(3-2*f)
            if (st*f).max()>.02: L.append(np.stack([u,v,w,st*f],1))
    return L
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
        fn=os.path.join(CACHE,'vein_%02d.png'%k); sm=os.path.join(CACHE,'vein_%02d_s.png'%k); F['vein%d'%k]=fn; F['veins%d'%k]=sm; pn=os.path.join(CACHE,'vein_patch.png'); 
        if k==0: F['vein_patch']=pn
        if not os.path.exists(fn) or (k==0 and not os.path.exists(pn)):
            net=network(k); n=4096; img=np.zeros((n,n),np.float32); _raster(img,segs(net,True,Shape(k)),0,FS/n,FX0,FY0,16); save8((np.clip(img,0,1)**.8*255+.5).astype(np.uint8)[::-1],fn)
            if k==0: img=np.zeros((n,n),np.float32); _raster(img,segs(net,False),0,2*PATCH/n,-PATCH,-PATCH,16); save8((np.clip(img,0,1)**.8*255+.5).astype(np.uint8)[::-1],pn)
        if not os.path.exists(sm) or os.path.getmtime(sm)<os.path.getmtime(fn): save8(np.asarray(Image.open(fn).resize((1024,1024),Image.BOX)),sm)
    F['vein_pack']=pk=os.path.join(CACHE,'vein_pack.png')                                  # petals 1, 2, 3 share one picture, one per colour, to save memory
    if nvar>3 and (not os.path.exists(pk) or os.path.getmtime(pk)<os.path.getmtime(F['vein3'])): save8(np.stack([np.asarray(Image.open(F['vein%d'%k])) for k in (1,2,3)],-1),pk)
    return F
if __name__=='__main__':
    import time; t=time.time(); print(ensure(int(sys.argv[1]) if len(sys.argv)>1 else 10)); print('%.1f s'%(time.time()-t))
