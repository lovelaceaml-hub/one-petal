# roads -> lanes for traffic, paint, street lamps, signals, parking rows
import numpy as np,pickle,shapely,time,cv2; from common import *
from shapely import STRtree
rng=np.random.default_rng(4); t0=time.time(); D=pickle.load(open(S+'road.pkl','rb')); g=D['g']; sel=np.nonzero(shapely.intersects(g,shapely.box(-14000,-9000,12500,15000))&(D['subtype']=='road'))[0]
G=np.load(S+'ground2.npy'); h1=np.load(S+'lid1m_h.npy',mmap_mode='r'); dm=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','data','dem_150m.npz')); dz=dm['z'].astype('f4'); import sys; print('dem',dz.shape,float(dm['base']))
def gz(p):
    p=np.atleast_2d(p); i=np.clip(((p[:,0]+3500)/2).astype(int),0,6349); j=np.clip(((3500-p[:,1])/2).astype(int),0,5249); z=G[j,i].copy(); o=(p[:,0]<-3490)|(p[:,0]>9190)|(p[:,1]>3490)|(p[:,1]<-6990); return z,o
def deck(p):
    i=np.clip((p[:,0]+3500).astype(int),1,12698); j=np.clip((3500-p[:,1]).astype(int),1,10498); q=np.stack([h1[j+a,i+b] for a in(-1,0,1) for b in(-1,0,1)]).astype('f4'); q=np.nanmedian(q,0); return np.where(np.isfinite(q)&(q>2.5)&(q<22),q,0)
def along(p,st,off): d=np.hypot(*np.diff(p,axis=0).T); s=np.r_[0,np.cumsum(d)]; t=np.arange(off,s[-1],st); i=np.clip(np.searchsorted(s,t,'right')-1,0,len(d)-1); u=np.diff(p,axis=0)[i]/np.maximum(d[i],1e-6)[:,None]; return p[i]+u*(t-s[i])[:,None],u
def simp(l): return np.asarray(l.simplify(.3).coords)
names=np.array([str(x) if x is not None else '' for x in D['name']],object); cls=D['class']; sub=np.array([str(x) for x in D['subclass']],object); big=[i for i in sel if cls[i] in('motorway','trunk','primary','secondary','tertiary') and sub[i]!='link' and shapely.length(g[i])>8]
T=STRtree(g[big]); lanes=[]; marks=[]; lamps=[]
def lamp(q,z,h,kind,pw): lamps.append(np.c_[q,z,np.full(len(q),h),np.full(len(q),kind),pw*rng.uniform(.8,1.2,len(q))])
W=dict(motorway=4,trunk=3,primary=3,secondary=2,tertiary=2,residential=1,unclassified=1,service=1,living_street=1); V=dict(motorway=27,trunk=20,primary=18,secondary=16,tertiary=14,residential=8,unclassified=9,service=4,living_street=5)
bset=set(big); led=lambda q: np.sin(np.floor(q[:,0]/800)*12.98+np.floor(q[:,1]/800)*78.2)*43758.5%1
for i in sel:
    c=cls[i]
    if c not in W or shapely.length(g[i])<6: continue
    l=g[i]; P=simp(l); mid=np.asarray(l.interpolate(.5,normalized=True).coords)[0]; a,b=[np.asarray(l.interpolate(x,normalized=True).coords)[0] for x in(.45,.55)]; u=(b-a)/max(np.hypot(*(b-a)),1e-6); nr=np.array([u[1],-u[0]]); L=l.length; near=-3400<mid[0]<9100 and -6900<mid[1]<3400; link=sub[i]=='link'; dual=0
    if i in bset:
        for s in (-1,1):                                 # is there a carriageway the other way beside this one
            r=shapely.LineString([mid+nr*s*4.5,mid+nr*s*46]); hit=[big[k] for k in T.query(r,'intersects') if big[k]!=i and (names[big[k]]==names[i] or c=='motorway') and cls[big[k]]==c]
            for k in hit:
                x=g[k].project(shapely.Point(mid)); e=np.asarray(g[k].interpolate(x).coords)[0]; f=np.asarray(g[k].interpolate(min(x+5,g[k].length)).coords)[0]-np.asarray(g[k].interpolate(max(x-5,0)).coords)[0]
                if abs(np.dot(f/max(np.hypot(*f),1e-6),u))>.94: dual=s
    n=W[c]; strip='Las Vegas Boul' in names[i] and mid[1]<700
    if dual==1: P=P[::-1]; u=-u                          # traffic keeps the other side on its left
    pz,o=gz(P); br=c=='motorway' or link or (D['road_flags'][i] is not None and 'is_bridge' in str(D['road_flags'][i]))
    def put(off,d,P=P):
        dd=np.gradient(P,axis=0) if len(P)>1 else None; dd=dd/np.maximum(np.hypot(*dd.T),1e-6)[:,None]; Q=P+np.c_[dd[:,1],-dd[:,0]]*off; Q=Q if d>0 else Q[::-1]
        if br and near: Q,_=along(Q,12.,0.) if L>24 else (Q,0)
        z,o=gz(Q); z=z+(deck(Q) if br and near else 0); lanes.append((np.c_[Q,np.where(o,np.nan,z)].astype('f4'),c,V[c],bool(strip),bool(near)))
    if c=='service' and sub[i]=='parking_aisle': continue
    if link: put(0,1); 
    elif dual: [put((k-(n-1)/2)*3.6,1) for k in range(n)]
    elif i in bset: [put(1.8+3.6*(k+.5),1) for k in range(2)]; [put(-1.8-3.6*(k+.5),-1) for k in range(2)]
    elif c=='service': 
        if L>60: put(0,1 if rng.random()<.5 else -1)
    else: put(2.2,1); put(-2.2,-1)
    # paint, only where the camera comes close
    dp=min(np.hypot(mid[0]-x,mid[1]-y) for x,y in((6900,-5200),(6400,-4600),(6000,-3700),(5800,-3000),(5100,-2000),(4200,-1230),(3000,-700),(1800,-480),(900,-390),(0,-300)))
    if dp<1500 and L>20 and c!='service' and not link:
        def dash(off,ln,st,w,k): q,uu=along(P,st,2.); q=q+np.c_[uu[:,1],-uu[:,0]]*off; marks.append(np.c_[q,gz(q)[0],np.full(len(q),ln),np.full(len(q),w),np.arctan2(uu[:,1],uu[:,0]),np.full(len(q),k)]) if len(q) else None
        if dual: [dash((k-(n-2)/2)*3.6,3.,12.,.13,0) for k in range(n-1)]; dash(-n*1.8-.1,3.9,4.,.13,1); dash(n*1.8+.1,3.9,4.,.13,0)
        elif i in bset: [dash(s*(1.8+3.6),3.,12.,.13,0) for s in(-1,1)]; [dash(s*1.8,3.9,4.,.13,1) for s in(-1,1)]; [dash(s*1.5,3.,12.,.12,1) for s in(-1,1)]
    # lamps
    if c=='motorway': q,uu=along(P,70,rng.uniform(5,60)); off=8.5; hh,pw=14.,2.2
    elif i in bset: q,uu=along(P,48 if not strip else 30,rng.uniform(3,40)); off=(n*1.8+2.6) if dual else 11.; hh,pw=10.,1.5
    elif c in('residential','unclassified','living_street'): q,uu=along(P,60,rng.uniform(5,55)); off=6.2; hh,pw=8.,.62
    elif c=='service': q,uu=along(P,75,rng.uniform(5,70)); off=4.; hh,pw=6.5,.45; keep=rng.random(len(q))<.55; q,uu=q[keep],uu[keep]
    if len(q):
        s=np.ones(len(q)) if dual or c in('motorway','service') else np.where(np.arange(len(q))%2,1,-1); q=q+np.c_[uu[:,1],-uu[:,0]]*(off*s)[:,None]; z,o=gz(q); z=np.where(o,np.nan,z+(deck(q) if near and br else 0)); r=led(q); k=np.where(rng.random(len(q))<np.where(r<.5,.12,.88),1,0); lamp(q,z,hh,k,pw)
print(len(lanes),'lanes',sum(len(m) for m in marks),'dashes',time.time()-t0,flush=True)
# parking: rows of stalls on both sides of each aisle, with their lamps
stalls=[]
for i in sel:
    if sub[i]!='parking_aisle' or g[i].length<14: continue
    P=simp(g[i]); q,u=along(P,2.75,3.5); q,u=q[:-1],u[:-1]
    for s in(-1,1): p=q+np.c_[u[:,1],-u[:,0]]*s*6.; stalls.append(np.c_[p,np.arctan2(u[:,1],u[:,0])+np.pi/2*s])
    q,u=along(P,34,rng.uniform(4,20)); q=q+np.c_[u[:,1],-u[:,0]]*8.7*rng.choice([-1,1]); z,o=gz(q); lamp(q,np.where(o,np.nan,z),8.5,(rng.random(len(q))<.75).astype(int),1.)
st=np.concatenate(stalls); z,o=gz(st[:,:2]); hh=deck(st[:,:2]); f1=cv2.dilate
i1=np.clip((st[:,0]+3500).astype(int),0,12699); j1=np.clip((3500-st[:,1]).astype(int),0,10499); top=np.nan_to_num(np.asarray(h1)[j1,i1].astype('f4')); tr=np.load(S+'m_veg.npy',mmap_mode='r')
road=np.load(S+'m_rd.npy',mmap_mode='r')[np.clip((j1/.6).astype(int),0,17499),np.clip((i1/.6).astype(int),0,21165)]>0; ok=~o&(top<2.4)&~road; st=np.c_[st[:,:2],z,st[:,2]][ok]
# stalls that overlap: keep the first
from scipy.spatial import cKDTree; kd=cKDTree(st[:,:2]); pr=kd.query_pairs(2.3,output_type='ndarray'); bad=np.zeros(len(st),bool); bad[pr.max(1)]=1; st=st[~bad]; print(len(st),'stalls')
I=pickle.load(open(S+'infra.pkl','rb')); k=I['class']=='street_lamp'; q=np.array([[p.x,p.y] for p in shapely.centroid(I['g'][k])]); z,o=gz(q); lamp(q,np.where(o,np.nan,z),7.,(rng.random(len(q))<.5).astype(int),.7)
sg=I['class']=='traffic_signals'; q=np.array([[p.x,p.y] for p in shapely.centroid(I['g'][sg])]); z,o=gz(q); sig=np.c_[q,np.where(o,np.nan,z)][(q[:,0]>-6000)&(q[:,0]<11000)&(q[:,1]>-8000)&(q[:,1]<6000)]
la=np.concatenate(lamps); print(len(la),'lamps',len(sig),'signals',time.time()-t0); 
off=np.r_[0,np.cumsum([len(l[0]) for l in lanes])]; cn=list(W); np.savez_compressed(S+'roads_out.npz',lv=np.concatenate([l[0] for l in lanes]),lo=off,lc=np.array([cn.index(l[1]) for l in lanes],'u1'),lvel=np.array([l[2] for l in lanes],'f4'),lstrip=np.array([l[3] for l in lanes]),marks=np.concatenate(marks).astype('f4'),lamps=la.astype('f4'),stalls=st.astype('f4'),signals=sig.astype('f4'))
