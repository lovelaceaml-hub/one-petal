"""The streets round the church at night, seen from straight above: levels 0 to 2 of the map stack (.25, .5 and 1 m a pixel).
Shape comes from the 2022 USGS survey (lidar.py): roofs with their true pitch, every tree crown, walls, kerbs. Colour comes from USDA NAIP 2024. Parked cars stand where the photograph has them, each with a real car shape in the colour it has there.
Light comes only from the lamps in data/lamps.npy, each stopped by whatever stands in its way, one bounce between ground and walls, and the dim sky over a city. python near_city.py cars 0 1 2"""
import sys,os,time,numpy as np,numba as nb,cv2; from geo import *; from scipy.ndimage import distance_transform_edt,label,find_objects
nb.set_num_threads(int(os.environ.get('NT','2'))); cv2.setNumThreads(int(os.environ.get('NT','2'))); say=lambda *a:print(*a,'%.0f s'%(time.time()-T0),flush=True); T0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__))
G5=lambda a,s:cv2.GaussianBlur(a,(0,0),float(s)); disk=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); op=lambda m,r:cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,disk(r))>0; di=lambda m,r:cv2.dilate(m.astype(np.uint8),disk(r))>0
TAB=np.where(np.arange(256)/255.<=.04045,np.arange(256)/255./12.92,((np.arange(256)/255.+.055)/1.055)**2.4).astype(np.float32)
@nb.njit(parallel=True)
def fill(a,n,R,C):
    """empty cells take the nearest measured neighbour, four cells at most"""
    o=np.empty((R,C),np.float32)
    for r in nb.prange(R):
        for c in range(C):
            if n[r,c]: o[r,c]=a[r,c]; continue
            b=99.; v=np.nan
            for i in range(max(0,r-4),min(R,r+5)):
                for j in range(max(0,c-4),min(C,c+5)):
                    if n[i,j]:
                        d=(i-r)**2+(j-c)**2
                        if d<b: b=d; v=a[i,j]
            o[r,c]=v
    return o
def surface(k):
    """height above the ground, and what stands there: 1 building 2 tree 3 other low things"""
    p=px(k); d=np.load(f'{TMP}lid_L{k}.npz'); n=d['n']; g=d['gnd']; q=4 if k<2 else 2; gb=np.where(g<900000,g,0).astype(np.float32).reshape(LH//q,q,LW//q,q); w=(g<900000).astype(np.float32).reshape(LH//q,q,LW//q,q); a,b_=gb.sum((1,3)),w.sum((1,3)); del gb,w,g
    s1,s2=3/(p*q),18/(p*q); w1,w2=G5(b_,s1),G5(b_,s2); G1,G2=G5(a,s1)/np.maximum(w1,1e-6),G5(a,s2)/np.maximum(w2,1e-6); m=np.clip(w1/.25,0,1); G=cv2.resize(G1*m+G2*(1-m),(LW,LH),interpolation=cv2.INTER_LINEAR); del w1,w2,G1,G2,m
    t=fill(d['top'].astype(np.float32),n,LH,LW); h=(t-G)/100; h[~np.isfinite(h)]=0; h=np.clip(h,0,60).astype(np.float32); del t,G; v=fill(d['veg'].astype(np.float32),n,LH,LW); v=G5(np.nan_to_num(v),.8/p)/255; ref=fill(d['ref'].astype(np.float32),n,LH,LW); ref=np.nan_to_num(ref,nan=float(np.nanmedian(ref[::9,::9])))
    # wires and poles are thinner than anything a lamp would notice
    tall=h>2.2; big=op(tall,max(1,int(round(.8/p)))); thin=tall&~di(big,max(1,int(round(.8/p)))); h[thin]=0; del tall,big,thin
    A=np.load(f'{TMP}alb_L{k}.npy'); R_,N_=A[...,0].astype(np.float32),A[...,3].astype(np.float32); nd=G5((N_-R_)/(N_+R_+1),.5/p); del R_,N_
    tree=(h>1.2)&((nd>.10)|((v>.34)&(nd>-.02))); hm=cv2.medianBlur(h,5 if k<2 else 3); b_=op((hm>2.0)&~tree,max(1,int(round(1./p)))); lb,m=label(b_); ar=np.bincount(lb.ravel())*p*p; ok=ar>9; ok[0]=False; b_=ok[lb]; del lb; tree&=~op(b_,max(1,int(round(1./p)))); b_&=~tree
    kind=np.zeros((LH,LW),np.uint8); low=(h>.35)&~b_&~tree; kind[low]=3; kind[tree]=2; kind[b_]=1; h=np.where(b_,hm,h); h[(h<.35)]=0; say('  surface',k,'building %.3f tree %.3f low %.3f'%(b_.mean(),tree.mean(),low.mean())); return h,kind,ref,A
def mainroads(p):
    """where the wide through roads run: their cars come from the traffic of the lamp list, not from the photograph"""
    import duckdb,shapely; con=duckdb.connect(); con.execute("INSTALL spatial; LOAD spatial"); R=con.execute(f"select g,class from '{DL}lv_road.parquet' where subtype='road' and class in ('motorway','trunk','primary','secondary','tertiary')").fetchnumpy(); G=shapely.from_wkb(np.array([bytes(q) for q in R['g']],object)); m=np.zeros((LH,LW),np.uint8); W=dict(motorway=12,trunk=11,primary=12,secondary=10,tertiary=6.5)
    for g,c in zip(G,np.asarray(R['class']).astype(str)):
        a=shapely.get_coordinates(g); x,y=ll2xy(a[:,0],a[:,1])
        if x.max()<-LW*p/2 or x.min()>LW*p/2 or y.max()<-LH*p/2 or y.min()>LH*p/2: continue
        cv2.polylines(m,[np.round(np.c_[x/p+LW/2,LH/2-y/p]).astype(np.int32)],False,1,int(2*W[c]/p))
    return m>0
@nb.njit
def place(X,th,sc,L,B,p,R,C,occ,keep):
    """best first; a car may not stand on another"""
    for i in range(len(X)):
        c,s=np.cos(th[i]),np.sin(th[i]); hl,hw=L*.5,B*.5; ok=True; r=int((hl+hw)/p)+1
        for t in range(2):
            for a in range(-r,r+1):
                for b in range(-r,r+1):
                    u=(b*c+a*s)*p; v=(-b*s+a*c)*p
                    if abs(u)>hl or abs(v)>hw: continue
                    y,x=int(X[i,0])+a,int(X[i,1])+b
                    if y<0 or x<0 or y>=R or x>=C: ok=False; continue
                    if t==0:
                        if occ[y,x]: ok=False
                    elif ok: occ[y,x]=1
            if not ok: break
        keep[i]=ok
def cars():
    """finds the parked cars of the photograph at half a metre; the survey gives the direction of the rows"""
    k=1; p=px(k); h,kind,ref,A=surface(k); a=A[...,:3].astype(np.float32); lum=a.mean(-1); free=(kind!=1)&(kind!=2); q=cv2.erode(((kind==3)&(h>.7)&(h<2.6)).astype(np.uint8),disk(1)); lb,n=label(q); ob=find_objects(lb); Q=[]
    for i,s in enumerate(ob):
        hh,ww=s[0].stop-s[0].start,s[1].stop-s[1].start
        if hh>14 or ww>14 or max(hh,ww)<5: continue
        y,x=np.nonzero(lb[s]==i+1)
        if not 10<=len(y)<=56: continue
        (cx,cy),(w_,h_),an=cv2.minAreaRect(np.stack([x,y],1).astype(np.float32)); L_,B_=max(w_,h_)+1,min(w_,h_)+1; an=an if w_>h_ else an+90
        if 6<L_<13 and 2<B_<6 and L_/B_>1.55: Q.append((s[0].start+cy,s[1].start+cx,np.radians(an)%np.pi))
    Q=np.array(Q); say('cars in the survey',len(Q)); bins=18; vote=np.zeros((bins,LH//8,LW//8),np.float32)
    for y,x,t in Q: vote[int(t/np.pi*bins)%bins,int(y/8),int(x/8)]+=1.5
    md=np.stack([cv2_median(a[...,c],int(17/p)) for c in range(3)],-1); D=np.clip(np.abs(a-md).max(-1)/42,0,1.3); D[~free]=.6; del md; sat=a.max(-1)-a.min(-1); bad=np.clip(np.maximum((lum-132)/30,(sat-26)/14),0,1); bad[~free|(kind==3)&(h>.5)]=1; bad=bad.astype(np.float32); del sat; S=np.zeros((bins,LH,LW),np.uint8)
    f=lambda e,s:np.clip((e-s)/p+.5,0,1)
    for i in range(bins):
        t=(i+.5)*np.pi/bins; g=np.arange(-8,9)*p; X,Y=np.meshgrid(g,g); U,V=X*np.cos(t)+Y*np.sin(t),-X*np.sin(t)+Y*np.cos(t); u,v=np.abs(U),np.abs(V); F=lambda k,I:cv2.filter2D(I,-1,(k/k.sum()).astype(np.float32)); body=F(f(2.1,u)*f(.80,v),D); side=F(f(2.0,u)*(f(1.45,v)-f(1.10,v)).clip(0),D); e1,e2=f(.8,v)*f(.45,np.abs(U-3.05)),f(.8,v)*f(.45,np.abs(U+3.05)); q=np.minimum(F(e1,D)+F(e1,bad),F(e2,D)+F(e2,bad)); r=body-.55*side-.75*q; S[i]=np.clip(r*300,0,255).astype(np.uint8)
    tar=(lum<150)&(a.max(-1)-a.min(-1)<30)&free; pav=cv2.morphologyEx(cv2.morphologyEx(tar.astype(np.uint8),cv2.MORPH_OPEN,disk(1)),cv2.MORPH_CLOSE,disk(5)); pav=cv2.morphologyEx(pav,cv2.MORPH_OPEN,disk(6)); pav=(cv2.blur(pav.astype(np.float32),(5,5))>.8)&~mainroads(p); S[:,~(free&pav)]=0; del D,bad,tar,pav; say('shapes')
    for i in range(bins): m=S[i]*(S[i]==S.max(0) if 0 else 1); vote[i]+=cv2.resize((np.clip(m.astype(np.float32)-70,0,None)/100)**2,(LW//8,LH//8),interpolation=cv2.INTER_AREA)*3
    for i in range(bins): vote[i]=G5(vote[i],9/p/8)
    v2=vote+.7*(np.roll(vote,1,0)+np.roll(vote,-1,0)); w=cv2.resize(v2.argmax(0).astype(np.uint8),(LW,LH),interpolation=cv2.INTER_NEAREST); best=np.zeros((LH,LW),np.float32); bt=np.zeros((LH,LW),np.float32)
    for i in range(bins):
        for d,k_ in ((0,1.),(1,.92),(bins-1,.92)): m=w==(i+d)%bins; r=S[i]*k_/300; g=m&(r>best); best[g]=r[g]; bt[g]=(i+.5)*np.pi/bins
    del S,v2; low=((kind==3)&(h>.6)&(h<2.7)).astype(np.float32); best+=.05*G5(low,1.); pk=(best>.215)&(best>=cv2.dilate(best,np.ones((3,3)))); y,x=np.nonzero(pk); sc=best[y,x]; o=np.argsort(-sc); y,x,sc=y[o],x[o],sc[o]; t=bt[y,x]; occ=(~free).astype(np.uint8); keep=np.zeros(len(y),bool); place(np.stack([y,x],1).astype(np.int64),t.astype(np.float64),sc,4.5,2.1,p,LH,LW,occ,keep); y,x,t,sc=y[keep],x[keep],t[keep],sc[keep]; say('cars in the photograph',len(y))
    # neighbours in a row stand the same way
    from scipy.spatial import cKDTree; P=np.c_[x,y]*p; nn=cKDTree(P).query(P,k=min(9,len(P)),distance_upper_bound=14)[1]; z2=np.r_[np.exp(2j*t),0]; t=(np.angle(z2[nn].sum(1))/2)%np.pi
    c4=cv2.blur(a,(3,3))[y,x]; c5=a[y,x]; col=np.where(np.abs(c5-128).sum(1,keepdims=True)>np.abs(c4-128).sum(1,keepdims=True),c5,c4); rng=np.random.default_rng(3); np.save(TMP+'cars.npy',np.c_[(x+.5-LW/2)*p,(LH/2-y-.5)*p,-t+np.pi*(rng.random(len(t))<.5),col,rng.integers(0,6,len(t)),np.zeros(len(t))].astype(np.float32))
    v=A[1500:2700,2700:4900,:3].copy()
    for i in np.nonzero((y>1500)&(y<2700)&(x>2700)&(x<4900))[0]: P=cv2.boxPoints(((float(x[i]-2700),float(y[i]-1500)),(8.8,3.8),float(np.degrees(t[i])))); cv2.polylines(v,[np.round(P).astype(int)],True,(255,40,40),1)
    cv2.imwrite(TMP+'cars_check.png',v[...,::-1])
def cv2_median(a,n):
    s_=cv2.resize(a,(LW//4,LH//4),interpolation=cv2.INTER_AREA); s_=cv2.medianBlur(np.clip(s_,0,255).astype(np.uint8),max(3,(n//4)|1)); return cv2.resize(s_,(LW,LH),interpolation=cv2.INTER_LINEAR).astype(np.float32)
def traffic():
    """the moving cars of the lamp list: head lamps and tail lamps give place and direction"""
    from scipy.spatial import cKDTree; L=np.load(DATA+'lamps.npy'); L=L[(L[:,6]==4)&(abs(L[:,0])<2000)&(abs(L[:,1])<1150)]; a,b_=L[abs(L[:,2]-.7)<.02],L[abs(L[:,2]-.8)<.02]; d,j=cKDTree(b_[:,:2]).query(a[:,:2]); m=abs(d-4.8)<.12; a,b_=a[m],b_[j[m]]; rng=np.random.default_rng(6); pal=np.array([[205,205,205],[150,152,155],[60,62,66],[28,29,32],[120,30,26],[40,60,105],[110,100,88],[225,225,222]],float); c=(a[:,:2]+b_[:,:2])/2; return np.c_[c,np.arctan2(a[:,1]-b_[:,1],a[:,0]-b_[:,0]),pal[rng.integers(0,8,len(c))],rng.integers(0,6,len(c)),np.ones(len(c))].astype(np.float32)
@nb.njit(parallel=True)
def stamp(K,ZS,CS,SH,p,h,al,kind,mark):
    """puts every car on the ground: height, colour, glass. Four by four samples a pixel"""
    R,C=h.shape; T=8
    for t in nb.prange(T):
        a,b=R*t//T,R*(t+1)//T
        for i in range(len(K)):
            x,y,th=K[i,0],K[i,1],K[i,2]; s=int(K[i,6]); H_,W_=SH[s]; c,q=np.cos(th),np.sin(th); u0=x/p+C/2-.5; v0=R/2-y/p-.5; r=int(2.9/p)+2
            if v0+r<a or v0-r>=b or u0<-r or u0>C+r: continue
            for yy in range(max(a,int(v0)-r),min(b,int(v0)+r+1)):
                for xx in range(max(0,int(u0)-r),min(C,int(u0)+r+1)):
                    n=0; z=0.; g=0; pt=0; o=0
                    for e in range(16):
                        dx=(xx-u0+((e&3)-1.5)*.25)*p; dy=-(yy-v0+((e>>2)-1.5)*.25)*p; U=int((dx*c+dy*q)/.05+W_/2); V=int((-dx*q+dy*c)/.05+H_/2)
                        if U<0 or V<0 or U>=W_ or V>=H_: continue
                        k=CS[s,V,U]
                        if k==0: continue
                        n+=1; z+=ZS[s,V,U]*.01
                        if k==2: g+=1
                        elif k==1: pt+=1
                        else: o+=1
                    if n<3: continue
                    f=n/16.
                    if kind[yy,xx]==1 or kind[yy,xx]==2: continue
                    h[yy,xx]=max(h[yy,xx]*(1-f),z/n) if f>.45 else h[yy,xx]
                    for d in range(3): al[yy,xx,d]=al[yy,xx,d]*(1-f)+f*(pt*K[i,3+d]*.80+g*.012+o*.045)/n
                    mark[yy,xx]=1 if f>.45 else mark[yy,xx]
@nb.njit(parallel=True,fastmath=True)
def light(E,H,NX,NY,kind,L,p,reach):
    R,C=H.shape; T=nb.get_num_threads()*6
    for t in nb.prange(T):
        a,b=R*t//T,R*(t+1)//T
        for i in range(len(L)):
            x,y,hl=L[i,0],L[i,1],L[i,2]; u=x/p+C/2-.5; v=R/2-y/p-.5; he=max(hl*1.15,1.3); rad=min(5.4*he,reach)/p; r0,r1=max(a,int(v-rad)),min(b,int(v+rad)+2)
            if r0>=r1 or u<-rad or u>C+rad: continue
            c0,c1=max(0,int(u-rad)),min(C,int(u+rad)+2); F=L[i,3]+L[i,4]+L[i,5]
            for r in range(r0,r1):
                dy=(v-r)*p
                for c in range(c0,c1):
                    dx=(u-c)*p; d2=dx*dx+dy*dy; z=H[r,c]; k=he-z
                    if d2>(rad*p)**2: continue
                    if k<=.3 and kind[r,c]!=2: continue
                    if k<-3.: continue
                    nx,ny=NX[r,c],NY[r,c]; m=1./np.sqrt(1+nx*nx+ny*ny); q=d2+k*k+.3; cs=(k+nx*dx+ny*dy)*m
                    if kind[r,c]==2: cs=cs*.75+.25*np.sqrt(q)*.6; k=max(k,.25*np.sqrt(q))        # leaves let light through and scatter it
                    if cs<=0: continue
                    e=cs*k/(q*q)*.31831*min(1.,3.*(1-d2/((rad*p)**2)))
                    if e*F<3e-5: continue
                    d=np.sqrt(d2); 
                    if d>p*1.5:
                        n=min(110,int(d/max(p*1.2,.45))+1); hid=0.; z0=z+.05
                        for s in range(1,n):
                            f=s/n; rr=int(r+(v-r)*f+.5); cc=int(c+(u-c)*f+.5)
                            if rr<0 or cc<0 or rr>=R or cc>=C: continue
                            if f*d<.35 or (1-f)*d<1.2: continue
                            over=H[rr,cc]-(z0+(he-z0)*f)
                            if over>0:
                                w=min(1.,over/.30)*(.80 if kind[rr,cc]==2 else 1.)
                                if w>hid: hid=w
                                if hid>=1: break
                        e*=1-hid
                    E[r,c,0]+=e*L[i,3];E[r,c,1]+=e*L[i,4];E[r,c,2]+=e*L[i,5]
def wide(E,L,p):
    """what walls, dust and air send on: a quarter of the light of every lamp once more, spread over the next 50 m"""
    if p<2: return
    q=max(1,int(8/p)); hh,ww=LH//q,LW//q; u=np.floor(L[:,0]/p/q+ww/2).astype(int); v=np.floor(hh/2-L[:,1]/p/q).astype(int); m=(u>=0)&(v>=0)&(u<ww)&(v<hh)
    for c in range(3): d=np.bincount(v[m]*ww+u[m],L[m,3+c],hh*ww).reshape(hh,ww).astype(np.float32)/(p*q)**2; E[...,c]+=.25*cv2.resize(G5(d,45/p/q),(LW,LH))
def albedo(k,A,kind,ref,h):
    """day colour without the day: the short shadows of a high Sun lifted, then the echo of the laser, which knows no Sun, sharpens paint and edges"""
    p=px(k); L=A[...,:3].astype(np.float32).mean(-1); md=cv2_median(L,int(24/p)); q=np.clip(L,1,None)/np.maximum(md,16); g=np.where(q<.80,(.80/np.maximum(q,.12))**.62,1.).astype(np.float32); g[kind==2]=1; g=G5(g,.35/p) if p<1 else g; del md,q
    r=np.clip(ref,40,4000); r=np.log(r); rh=r-G5(r,1.6/p); del r; rh=np.clip(rh,-.5,.75); rh[kind==2]*=.5; g*=np.exp(rh*(.42 if k<2 else .25)); del rh; o=np.empty((LH,LW,3),np.float32)
    for a in range(0,LH,360):
        s=slice(a,a+360); v=A[s,:,:3].astype(np.float32); l=v.mean(-1,keepdims=True); v=np.clip(l+(v-l)*.86,0,255); o[s]=TAB[np.clip(v,0,255).astype(np.uint8)]*(g[s,:,None]*.66)
    o[kind==2]*=.9; return np.clip(o,.012,.62)
# places whose plan could be taken for a sign from above are kept quiet: a plaza between four ball fields, one roof, one swimming pool
QUIET=[(-928,-86,62,.80,(.030,.034,.020)),(-404,-249,55,.35,None),(604,-279,11,1.,(.10,.095,.085))]
def truth(k,out):
    """away from the church the light follows the 8 m map (the astronaut's photograph in the city, dark land outside it) wherever it is wider than about 30 m.
    Round the church, where the film comes from its other part, the light stays as it is in the first three levels and moves to the photograph over the next ones"""
    import photo; z,cov=photo.light(); z=z*hush(5)[...,None]; p=px(k); q=int(round(px(5)/p)); hh,ww=LH//q,LW//q; s=np.s_[LH//2-hh//2:LH//2+hh//2,LW//2-ww//2:LW//2+ww//2]; z,cov=z[s],cov[s]; I=np.stack([cv2.resize(np.asarray(out[...,c],np.float32),(ww//2*2,hh//2*2),interpolation=cv2.INTER_AREA) for c in range(3)],-1); sg=30./px(5); w=np.maximum(G5(cov,sg),1e-3); zb=np.stack([G5(z[...,c]*cov,sg)/w for c in range(3)],-1); ib=np.stack([G5(I[...,c]*cov,sg)/w for c in range(3)],-1)
    X,Y=np.meshgrid((np.arange(ib.shape[1])+.5-ib.shape[1]/2)*px(5),(ib.shape[0]/2-np.arange(ib.shape[0])-.5)*px(5)); t=photo.keep(X,Y)
    if k==2: m=(cov>.99)&(np.hypot(X,Y)<3600)&(ib.mean(-1)>np.percentile(ib.mean(-1),25)); a=float(np.median(ib.mean(-1)[m]/(zb.mean(-1)[m]+1e-4))); np.save(TMP+'photo_level.npy',a); say('  picture to ground light %.3f'%a)
    del zb; f5=DATA+'night_L5.npy'
    if not os.path.exists(f5): return                    # first round: only the strength of the photograph was wanted
    e=(.03+.19*np.clip(cov,0,1))[...,None]*float(np.median(ib)); ib=np.stack([G5(I[...,c],sg) for c in range(3)],-1); T=np.asarray(np.load(f5,mmap_mode='r')[s],np.float32); T=np.stack([G5(T[...,c],sg) for c in range(3)],-1); r=np.clip((T+e)/(ib+e),.05,12.); print('   8 m map over model, 10 50 90 percent',np.percentile(r.mean(-1)[cov>.99],[10,50,90]).round(2),'outside',np.percentile(r.mean(-1)[cov<.5],[10,50,90]).round(2) if (cov<.5).any() else ''); t=t+(1-t)*{3:.33,4:.67}.get(k,0.); r=np.exp(np.log(r)*t[...,None]).astype(np.float32)
    for y0 in range(0,LH,q*30):
        b=np.clip(np.arange(y0//q-2,(y0+q*30)//q+2),0,r.shape[0]-1); rr=cv2.resize(r[b],(LW,len(b)*q),interpolation=cv2.INTER_LINEAR)[2*q:2*q+q*30]; e_=min(LH,y0+q*30); out[y0:e_]=(np.asarray(out[y0:e_],np.float32)*rr[:e_-y0]).astype(np.float16)
def bake(k):
    p=px(k); h,kind,ref,A=surface(k); 
    if k<2:                       # lift the cars of the photograph off the ground before the shapes go down
        K=np.load(TMP+'cars.npy'); q=np.zeros((LH,LW),np.uint8)
        for x,y,t in K[:,:3]:
            u,v=x/p+LW/2,LH/2-y/p
            if -20<u<LW+20 and -20<v<LH+20: cv2.fillPoly(q,[np.round(cv2.boxPoints(((float(u),float(v)),(5.7/p,2.9/p),float(-np.degrees(t))))).astype(np.int32)],1)
        q=(q>0)&(kind!=1)&(kind!=2); w=(~q&(kind!=1)&(kind!=2)).astype(np.float32); w4=cv2.resize(w,(LW//4,LH//4),interpolation=cv2.INTER_AREA); wb=G5(w4,5/p/4)+1e-4
        for c in range(3): f=cv2.resize(A[...,c]*w,(LW//4,LH//4),interpolation=cv2.INTER_AREA); f=cv2.resize(G5(f,5/p/4)/wb,(LW,LH)); A[...,c]=np.where(q,np.clip(f*.92,0,255),A[...,c]).astype(np.uint8)
        ref[q]=np.median(ref[::9,::9][q[::9,::9]]); h[q&(h<2.7)]=0; kind[q]=0; del q,w,w4,wb
    mr=mainroads(p)&(kind!=1)&(kind!=2)          # the cars of the photograph leave the through roads
    for c in range(3): f=cv2_median(A[...,c].astype(np.float32),int(13/p)); A[...,c]=np.where(mr&(np.abs(A[...,c]-f)>22),f,A[...,c]).astype(np.uint8)
    ref[mr]=np.minimum(ref[mr],np.median(ref[mr])*2.2); h[mr&(h<2.7)]=0; kind[mr&(kind==3)]=0; del mr
    al=albedo(k,A,kind,ref,h); del A,ref
    for x_,y_,r_,mx,to in QUIET:
        u,v,n=x_/p+LW/2,LH/2-y_/p,int(r_*1.4/p)+2; s=np.s_[max(0,int(v)-n):max(0,int(v)+n),max(0,int(u)-n):max(0,int(u)+n)]; c=al[s]
        if c.size: yy,xx=np.mgrid[s[0].start:s[0].start+c.shape[0],s[1].start:s[1].start+c.shape[1]]; w=np.clip((1.3-np.hypot(xx-u,yy-v)*p/r_)/.4,0,1)[...,None]*mx; al[s]=c*(1-w)+np.float32(to if to is not None else c.mean((0,1)))*w
    say('  colour'); mark=np.zeros((LH,LW),np.uint8)
    if k<2:
        K[:,3:6]=TAB[np.clip(128+(K[:,3:6]-128)*1.25,6,245).astype(np.uint8)]; Tn=traffic(); Tn[:,3:6]=TAB[Tn[:,3:6].astype(np.uint8)]; K=np.r_[K,Tn]; d=np.load(HERE+'/car_tops.npz'); N=('suv','sedan','sedan80','sedan83','crew','pickup'); SH=np.array([d[n+'_z'].shape for n in N]); ZS=np.zeros((6,50,110),np.float32); CS=np.zeros((6,50,110),np.uint8)
        for i,n in enumerate(N): a,b_=SH[i]; ZS[i,:a,:b_]=d[n+'_z']; CS[i,:a,:b_]=d[n+'_c']
        stamp(K,ZS,CS,SH,p,h,al,kind,mark); kind[mark>0]=4; say('  cars',len(K))
    tp=np.clip(h*5+.5,0,255).astype(np.uint8)        # what the camera sees standing up: roofs, crowns, cars, in fifths of a metre
    if 0<k<3: q=np.load(f"{DATA}top_L{k-1}.npy"); tp[LH//4:LH*3//4,LW//4:LW*3//4]=((q[::2,::2].astype(np.uint16)+q[1::2,::2]+q[::2,1::2]+q[1::2,1::2])//4).astype(np.uint8)
    if k<3: np.save(f'{DATA}top_L{k}.npy',tp)
    del tp
    s=G5(h,.30/p) if p<1 else h; s=np.where((kind==1),G5(h,.55/p),s); gx=np.zeros_like(h); gy=np.zeros_like(h); gx[:,1:-1]=(s[:,2:]-s[:,:-2])/(2*p); gy[1:-1]=(s[:-2]-s[2:])/(2*p); del s; lim=np.where(kind==1,.9,1.5).astype(np.float32); NX=np.clip(-gx,-lim,lim); NY=np.clip(-gy,-lim,lim); e_=np.hypot(gx,gy)>3; NX[e_&(kind!=2)]=0; NY[e_&(kind!=2)]=0; del gx,gy,e_,lim; NX[kind==0]=0; NY[kind==0]=0
    L=np.load(DATA+'lamps.npy'); T=np.load(TMP+'lamps.npy',mmap_mode='r'); m=(L[:,6]<8)&(abs(L[:,0])<LW/2*p+70)&(abs(L[:,1])<LH/2*p+70); L=L[m].astype(np.float64); L=L[np.argsort(-L[:,1])]; E=np.zeros((LH,LW,3),np.float32); light(E,h,NX,NY,kind,L,p,62.); wide(E,L,p); say('  light of',len(L),'lamps')
    ao=1-.62*np.clip(G5(h,2.2/p)-h,0,4)/4; ao*=1-.35*np.clip(G5(h,9./p)-h,0,8)/8; hem=np.where(kind==1,1.25,1.).astype(np.float32); hem=np.where(kind==2,.75+.35*np.clip(h/9,0,1),hem)*ao; del ao
    J=E*al; g=np.stack([cv2.resize(G5(cv2.resize(J[...,c],(LW//4,LH//4),interpolation=cv2.INTER_AREA),9/p/4),(LW,LH)) for c in range(3)],-1); np.savez(f'{TMP}near_L{k}.npz' if 0 else f'{TMP}near_dbg.npz',e=E[::8,::8],al=al[::8,::8],g=g[::8,::8],hem=hem[::8,::8]) if k==0 else None
    out=np.lib.format.open_memmap(f'{DATA}night_L{k}.npy.tmp',mode='w+',dtype=np.float16,shape=(LH,LW,3))
    for r in range(0,LH,240): s=slice(r,r+240); I=J[s]+al[s]*(g[s]*BOUNCE*(1+.8*(kind[s]==1))[...,None]+AMB*hem[s][...,None]); out[s]=(I*256).astype(np.float16)
    out.flush()
    if k: truth(k,out)
    if k:                          # the middle is the finer level, brought down to this size, so nothing changes as the camera passes from one to the next
        I=np.load(f'{DATA}night_L{k-1}.npy',mmap_mode='r'); a,b_=LH//4,LW//4; q=np.minimum(np.minimum(np.arange(LH//2),np.arange(LH//2)[::-1])[:,None],np.minimum(np.arange(LW//2),np.arange(LW//2)[::-1])[None])/60.; w=np.clip(q,0,1).astype(np.float32)[...,None]
        for r in range(0,LH//2,180): v=I[2*r:2*r+360].astype(np.float32); v=.25*(v[::2,::2]+v[1::2,::2]+v[::2,1::2]+v[1::2,1::2]); out[a+r:a+r+180,b_:b_+LW//2]=out[a+r:a+r+180,b_:b_+LW//2]*(1-w[r:r+180])+v*w[r:r+180]
    out.flush(); del out; f=f'{DATA}night_L{k}.npy'; os.path.lexists(f) and os.remove(f); os.replace(f+'.tmp',f); say('level',k,'done')
AMB=np.array([.97,.93,.96],np.float32)*float(os.environ.get('NAMB','9e-4')); BOUNCE=.55
if __name__=='__main__':
    for a in sys.argv[1:]: cars() if a=='cars' else bake(int(a))
