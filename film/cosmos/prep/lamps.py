"""Every light of the Las Vegas valley, placed on real Overture / OpenStreetMap geometry (ODbL). Brightness follows how such places are lit (street, car park, wall, sign), then the light the VIIRS satellite measured in each 500 m cell.
Writes t/lamps.npy and data/lamps.npy: columns x, y (frame metres), h (lamp height, m), r, g, b (flux in kilolumen, linear light), k (kind), s (share of light seen straight from above)
kinds: 0 street 1 lot 2 wall 3 home 4 car 5 strip 6 airfield 7 signal 8 spread of a street lamp along its road (never seen as a point)"""
import numpy as np, duckdb, shapely, zlib, sys, time
from geo import *; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
rng=np.random.default_rng(12); con=duckdb.connect(); con.execute("SET memory_limit='900MB'"); con.execute("INSTALL spatial; LOAD spatial"); t0=time.time()
T=lambda q:con.execute(q).fetchnumpy(); S_=lambda a:np.asarray(a).astype(str); ss=lambda x,a,b_:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b_-a),0,1)); say=lambda *a:print(*a,'%.0f s'%(time.time()-t0),flush=True)
geom=lambda a:shapely.from_wkb(np.array([bytes(q) for q in a],object)); toxy=lambda g:shapely.transform(g,lambda c:np.stack(ll2xy(c[:,0],c[:,1]),1)); LN=lambda n,s:np.exp(rng.normal(size=n)*s-s*s/2)
HPS=np.array([1.55,.70,.115]); L27=np.array([1.30,.88,.42]); L30=np.array([1.20,.92,.55]); L40=np.array([1.02,1.0,.80]); L50=np.array([.90,1.03,1.02]); MH=np.array([.86,1.06,.93]); out=[]
def add(x,y,h,col,fl,kind,s):
    n=len(x); col=np.broadcast_to(col,(n,3)); f=np.broadcast_to(fl,n); out.append(np.c_[x,y,np.broadcast_to(h,n),col*f[:,None],np.full(n,kind),np.broadcast_to(s,n)].astype(np.float32))
pick=lambda *cw:np.select([c[:,None] for c,_ in cw[:-1]],[np.broadcast_to(w,(len(cw[0][0]),3)) for _,w in cw[:-1]],cw[-1][1])
# ---- roads ----
R=T(f"select g,class,subclass,name,list_has_any(flatten(list_transform(road_flags,lambda x: x['values'])),['is_tunnel','is_covered','is_indoor','is_under_construction','is_abandoned']) hid,list_contains(flatten(list_transform(road_flags,lambda x: x['values'])),'is_link') lk from '{DL}lv_road.parquet' where subtype='road'")
b0=lambda a:np.ma.filled(np.ma.asarray(a),False).astype(bool); G=geom(R['g']); cls,sub,nm=S_(R['class']),S_(R['subclass']),S_(R['name']); hid,link=b0(R['hid']),b0(R['lk'])|(S_(R['subclass'])=='link')
co,ix=shapely.get_coordinates(G,return_index=True); X,Y=ll2xy(co[:,0],co[:,1]); st=np.searchsorted(ix,np.arange(len(G)+1)); d_=np.hypot(np.diff(X),np.diff(Y)); d_[ix[1:]!=ix[:-1]]=0; cum=np.r_[0,np.cumsum(d_)]; LEN=cum[np.maximum(st[1:]-1,st[:-1])]-cum[st[:-1]]; crc=np.array([zlib.crc32(q.encode()) for q in nm]); named=~np.isin(nm,['None','nan','']); H1=np.where(named,(crc%9973)/9973.,rng.random(len(G))); say('roads',len(G),'hidden in tunnels or not built',hid.sum())
def on(ids,s):
    """positions and unit tangents at distance s along roads ids"""
    c=cum[st[ids]]+s; j=np.clip(np.searchsorted(cum,c,'right')-1,st[ids],np.maximum(st[ids+1]-2,st[ids])); l=np.maximum(cum[j+1]-cum[j],1e-6); f=(c-cum[j])/l; tx,ty=(X[j+1]-X[j])/l,(Y[j+1]-Y[j])/l; return X[j]+(X[j+1]-X[j])*f,Y[j]+(Y[j+1]-Y[j])*f,tx,ty
def walk(ids,step,jit):
    """uneven steps along each road: lamps are never set by the ruler. Returns road index, distance, running number"""
    n=np.maximum(0,np.floor(LEN[ids]/step+rng.random(len(ids)))).astype(int); r=np.repeat(ids,n); k=np.arange(len(r))-np.repeat(np.cumsum(n)-n,n); s=(k+.5+rng.normal(size=len(r))*jit)*np.repeat(LEN[ids]/np.maximum(n,1),n); return r,np.clip(s,.2,np.maximum(LEN[r]-.2,.3)),k
# which roads have their two directions drawn as separate lines
art=np.isin(cls,['motorway','trunk','primary','secondary','tertiary'])&~hid&(LEN>2); r,s,_=walk(np.nonzero(art)[0],60,0.); x,y,tx,ty=on(r,s); q=cKDTree(np.c_[x,y]).query(np.c_[x,y],k=10,distance_upper_bound=46); j=np.minimum(q[1],len(x)-1); opp=(q[0]<46)&(q[0]>7)&(crc[r[j]]==crc[r][:,None])&(tx[j]*tx[:,None]+ty[j]*ty[:,None]<-.8); one=np.bincount(r,opp.any(1),len(G))>np.bincount(r,minlength=len(G))*.5
lk=np.nonzero(link&np.isin(cls,['motorway','trunk']))[0]; r,s,_=walk(lk,40,0.); lx,ly,_,_=on(r,s); LK=cKDTree(np.c_[lx,ly]); J=T(f"select g from '{DL}lv_infra.parquet' where class='motorway_junction'"); jx=shapely.get_coordinates(toxy(geom(J['g']))); JK=cKDTree(np.r_[jx,[[1e7,1e7]]])
#        spacing, side offset, height, flux, spread between lamps, share of 30 to 40 percent jitter
SP=dict(motorway=(62,15,14,20,.45),trunk=(56,11,12,20,.45),primary=(47,12.5,11,17,.42),secondary=(50,10.5,10,13.5,.45),tertiary=(56,7.5,9,7.5,.55),residential=(72,5.2,7.5,3.0,.75),unclassified=(75,6,8,3.6,.8),living_street=(60,4,5,2.,.7))
kept=np.zeros((0,2)); Q=T(f"select g from '{DL}lv_infra.parquet' where class='street_lamp'"); m=shapely.get_coordinates(toxy(geom(Q['g']))); rx,ry=m.T
def lampcolour(x,y,h1,main):
    lon,lat=xy2ll(x,y); west=1/(1+np.exp((lon+115.302)*90)); edge=np.maximum(west,1/(1+np.exp((lat-36.012)*110)))        # older orange lamps are commoner in the far west and south, as the 2025 station photograph shows
    a,b_=noise(x,y,2600,2),noise(x,y,1100,3); p=ss(a*.7+b_*.3+edge*.40-(.05 if main else 0.),.44,.84); hp=h1<p*.96; w=(h1*7.13)%1+(noise(x,y,1900,5)-.5)*1.1; return hp,np.where(hp[:,None],HPS,pick((w<.30,L30),(w<.80,L40),(w>-9,L50)))
def level(x,y): return np.exp((noise(x,y,1150,6)-.5)*2.1+(noise(x,y,330,7)-.5)*1.1)                                         # every district has its own brightness
def streets(x,y,tx,ty,h,fl,sd,h1,main,spread):
    hp,c=lampcolour(x,y,h1,main); n=len(x); f=fl*LN(n,sd)*level(x,y)*np.where(hp,.8,1.)*(rng.random(n)>.045)*(np.sin(h1*977+np.floor(noise(x,y,240,8)*9)*2.4)<.93); c=c*(1+rng.normal(size=(n,3))*.05); s=np.where(hp,.028,.009)*LN(n,1.25); k=.40 if spread else 1.
    add(x,y,h,c,f*k,9 if spread else 0,s/k)
    if spread:
        for q in(-1,1): add(x+tx*q*11,y+ty*q*11,h,c,f*.30,8,0.)
add(*[np.zeros(0)]*3,np.zeros((0,3)),0.,0,0.)
from collections import OrderedDict
for c,(sp,off,h,fl,sd) in SP.items():
    ids=np.nonzero((cls==c)&~hid&(LEN>6))[0]; r,s,k=walk(ids,sp,.35); x,y,tx,ty=on(r,s); main=c in('motorway','trunk','primary','secondary')
    if c in('motorway','trunk'):        # open highway carries almost no lamps, only traffic. Lamps stand at junctions
        near=np.minimum(JK.query(np.c_[x,y])[0]/1.7,LK.query(np.c_[x,y])[0]*1.4); p=np.where(link[r],.55,.05+.75*np.exp(-(near/200.)**2)); p=np.where((c=='trunk')&~link[r],.55,p); m=rng.random(len(r))<p; r,s,k,x,y,tx,ty=[a[m] for a in(r,s,k,x,y,tx,ty)]
    sg=np.where(one[r]|link[r],1.,np.where((k+(crc[r]&1))%2,1.,-1.)); u=off*(.62 if link[r].any() and c!='motorway' else 1.); x,y=x+ty*sg*u,y-tx*sg*u                       # right hand side of a one way road, both sides in turn elsewhere
    m=cKDTree(np.c_[rx,ry]).query(np.c_[x,y])[0]>22; x,y,tx,ty,r=[a[m] for a in(x,y,tx,ty,r)]; streets(x,y,tx,ty,h,fl,sd,H1[r],main,main or c=='tertiary'); kept=np.r_[kept,np.c_[x,y]]; say(c,len(x))
d,j=cKDTree(kept).query(np.c_[rx,ry]); streets(rx,ry,0*rx+1,0*ry,8.5,6.,.6,np.full(len(rx),.5),False,False); kept=np.r_[kept,np.c_[rx,ry]]; say('mapped lamps',len(rx))
# ---- buildings: touching outlines become one, so no lamp stands on a shared wall ----
B=T(f"select g,class,height from '{DL}lv_bld.parquet'"); bg=shapely.make_valid(toxy(geom(B['g']))); ar=shapely.area(bg); bc=S_(B['class']); hh=np.asarray(np.ma.filled(np.ma.asarray(B['height']).astype(float),np.nan)); cen=shapely.get_coordinates(shapely.centroid(bg)); lon,lat=xy2ll(cen[:,0],cen[:,1])
hh=np.where(np.isfinite(hh)&(hh>1.5),hh,np.where(ar>2500,8.,np.where(ar>600,6.,4.4))); np.savez(TMP+'bld.npz',wkb=np.array(shapely.to_wkb(bg),object),h=hh.astype(np.float32),area=ar.astype(np.float32),cen=cen.astype(np.float32)); BT=shapely.STRtree(bg); say('buildings',len(bg))
def inside(x,y,least=0.):
    q,b_=BT.query(shapely.points(np.c_[x,y].astype(np.float64)),predicate='within'); m=np.zeros(len(x),bool); m[q[ar[b_]>least]]=True; return m
sx=(lon+115.1725-(lat-36.115)*.16)*89.9e3; onstrip=(np.abs(sx)<620)&(lat>36.086)&(lat<36.1465); dt=np.hypot((lon+115.1435)*89.9e3,(lat-36.1705)*111e3)<520; onstrip|=dt
home=np.isin(bc,['house','detached','apartments','residential','terrace','semidetached_house','carport','roof','shed','garage','garages']); seed=np.nonzero((ar>650)&~home)[0]; a,b_=BT.query(bg[seed],predicate='dwithin',distance=.7); a=seed[a]; k=ar[b_]>12; a,b_=a[k],b_[k]; n,lab=connected_components(coo_matrix((np.ones(len(a)),(a,b_)),(len(bg),len(bg))),directed=False); use=np.unique(np.r_[a,b_]); o=use[np.argsort(lab[use],kind='stable')]; cut=np.nonzero(np.diff(lab[o]))[0]+1; grp=np.split(o,cut); say('big buildings',len(seed),'joined into',len(grp))
def ring(q):
    if hasattr(q,'geoms'): q=max((e for e in q.geoms if e.geom_type=='Polygon'),key=lambda e:e.area)
    c=np.array(q.exterior.coords); return c if np.sum(c[:-1,0]*c[1:,1]-c[1:,0]*c[:-1,1])>0 else c[::-1]
def along(c,step,o,jit=0.):
    d=np.hypot(*np.diff(c,axis=0).T); s=np.r_[0,np.cumsum(d)]; L=np.arange(o*step,s[-1],step); L=np.clip(L+rng.normal(size=len(L))*jit*step,0,s[-1]-1e-3)
    if len(L)==0: return None
    j=np.clip(np.searchsorted(s,L,'right')-1,0,len(d)-1); f=(L-s[j])/np.maximum(d[j],1e-6); p=c[j]+(c[j+1]-c[j])*f[:,None]; t=(c[j+1]-c[j])/np.maximum(d[j],1e-6)[:,None]; return p,np.c_[t[:,1],-t[:,0]],j
mainroad=np.isin(cls,['primary','secondary','tertiary'])&~hid; r,s,_=walk(np.nonzero(mainroad)[0],20,0.); mx,my,_,_=on(r,s); MR=cKDTree(np.c_[mx,my]); W=[]; F=[]
OWN=[(117,92,HPS,.9),(233,-94,L40,.45),(-189,-31,L30,.8)]   # three large buildings beside the church whose lamps the part before already shows in these colours
for g_ in grp:
    if onstrip[g_].any(): continue
    q=bg[g_[0]] if len(g_)==1 else shapely.unary_union(shapely.buffer(bg[g_],.4,join_style='mitre')); 
    if q.is_empty: continue
    c=ring(q); A=q.area; h_=float(np.median(hh[g_])); u=rng.random(); r=along(c,rng.uniform(17,34),rng.random(),.3); base=float(np.exp(rng.normal()*.95))
    if r is None or u<.15 or q.distance(shapely.Point(-404,-249))<6: continue
    p,n,j=r; p=p+n*.7; col=L40 if u<.52 else L50 if u<.74 else L30 if u<.88 else HPS
    for ox,oy,oc,ob in OWN:
        if abs(ox)+abs(oy)<900 and shapely.dwithin(q,shapely.Point(ox,oy),12.): col,base=oc,ob
    W.append(np.c_[p,np.full(len(p),min(h_*.8,6.)),np.tile(col*1.5*base,(len(p),1))])
    near=MR.query(c[:-1])[0]
    if A>700 and near.min()<150 and u>.30:       # the front that looks at the main road: lit glass and lights under the eaves, uneven, in white only
        l=np.hypot(*np.diff(c,axis=0).T); k=np.argmax(np.where(l>9,l/(40+near),0)); a,b_=c[k],c[k+1]; L=l[k]; m=int(L/6)
        if m>1: f=np.sort(rng.random(m)); nv=np.array([(b_-a)[1],-(b_-a)[0]])/L; cc=np.where(rng.random((m,1))<.6,L30,L40); F.append(np.c_[a+(b_-a)*f[:,None]+nv*1.6,np.full(m,3.6),cc*(np.exp(rng.normal(size=(m,1))*.9)*1.3*base)])
W=np.concatenate(W); F=np.concatenate(F); 
for A,z in((W,'wall'),(F,'front')): A=A[~inside(A[:,0],A[:,1])]; add(A[:,0],A[:,1],A[:,2],A[:,3:6],LN(len(A),.7),2,.022*LN(len(A),1.3)); say(z,'lamps',len(A))
hm=np.nonzero((ar>70)&(ar<650)&~onstrip&~np.isin(bc,['shed','carport','roof','garage','garages']))[0]; hm=hm[rng.random(len(hm))<.065]; P=[]
for i in hm:
    c=ring(bg[i]); r=along(c,1e4,rng.random()*.98*np.hypot(*np.diff(c,axis=0).T).sum()/1e4)
    if r is not None: P.append((r[0]+r[1]*.7)[0])
P=np.array(P); u=rng.random(len(P)); add(P[:,0],P[:,1],2.6,pick((u<.55,L27),(u<.85,L30),(u>-1,L50)),.16*LN(len(P),1.1),3,.02*LN(len(P),1.)); say('homes with a light on',len(P))
# ---- car parks ----
def polys(tab,where):
    d=T(f"select g,class from '{DL}{tab}.parquet' where {where}"); return shapely.make_valid(toxy(geom(d['g']))),S_(d['class'])
def grid_in(g,step,shrink,jit=.16):
    g=g.buffer(-shrink)
    if g.is_empty or g.area<150: return np.zeros((0,2))
    r=g.minimum_rotated_rectangle; q=np.array(r.exterior.coords)[:3]; a,b_=q[1]-q[0],q[2]-q[1]; la,lb=np.hypot(*a),np.hypot(*b_); a/=max(la,1e-6);b_/=max(lb,1e-6); na,nb=max(1,int(round(la/step))),max(1,int(round(lb/step))); i,j=np.meshgrid((np.arange(na)+.5)*la/na,(np.arange(nb)+.5)*lb/nb); P=q[0]+i.ravel()[:,None]*a+j.ravel()[:,None]*b_+rng.normal(size=(na*nb,2))*step*jit; return P[shapely.contains_xy(g,P[:,0],P[:,1])&(rng.random(len(P))>.07)]
isp="ST_GeometryType(ST_GeomFromWKB(g))::VARCHAR in ('POLYGON','MULTIPOLYGON')"; g,_=polys('lv_infra',"class='parking' and "+isp); P=[]
for i,q in enumerate(g):
    for e in (q.geoms if hasattr(q,'geoms') else [q]):
        if e.geom_type=='Polygon' and e.area>400: p=grid_in(e,rng.uniform(31,46),6); P.append(np.c_[p,np.full(len(p),rng.random()),np.full(len(p),rng.normal()),np.full(len(p),e.area)])
P=np.concatenate(P); ids=np.nonzero((sub=='parking_aisle')&~hid&(LEN>14))[0]; r,s,_=walk(ids,40,.3); x,y,tx,ty=on(r,s); m=cKDTree(P[:,:2]).query(np.c_[x,y])[0]>24; x,y=x[m],y[m]; cx,cy=np.floor(x/170).astype(int),np.floor(y/170).astype(int); h1=((cx*73856093^cy*19349663)%9973)/9973.; h2=((cx*83492791^cy*2971215073)%9973)/9973.; from scipy.special import ndtri; P=np.r_[P,np.c_[x,y,h1,ndtri(np.clip(h2,.004,.996)),np.full(len(x),1500.)]]; say('car park lamps',len(P),'of them on aisles without an outline',len(x))
flats,_=polys('lv_use',"class='residential' and "+isp); q,_=shapely.STRtree(flats).query(shapely.points(P[:,:2]),predicate='within'); res=np.zeros(len(P),bool); res[q]=True; shop,_=polys('lv_use',"class in ('retail','commercial') and "+isp); q,_=shapely.STRtree(shop).query(shapely.points(P[:,:2]),predicate='within'); ret=np.zeros(len(P),bool); ret[q]=True; ret|=(MR.query(P[:,:2])[0]<130)&~res
lv=np.exp(P[:,3]*.75)*np.where(ret,1.7,np.where(res,.30,.8))*np.where((P[:,2]*31.7)%1<.30,.16,1.)*np.where(((P[:,2]*57.3)%1<.05)&(P[:,4]>4000)&~res,3.2,1.); P=np.c_[P,lv]; bad=inside(P[:,0],P[:,1],40)|(cKDTree(kept).query(P[:,:2])[0]<9)&~ret; P=P[~bad]; u=P[:,2]; o_=np.hypot(P[:,0]-243,P[:,1]+80)<150; P[o_,5]*=.45; P[o_,2]=.5; u=P[:,2]; add(P[:,0],P[:,1],9.5,pick((u<.34,L50),(u<.70,L40),(u<.80,L30),(u<.90,MH),(u>-1,HPS)),17*P[:,5]*LN(len(P),.38),1,.010*LN(len(P),1.2))
# filling stations: canopies beside main roads, away from homes, schools and parks. The light spills out round the canopy
_q,_=polys('lv_use',"class in ('residential','school','park','playground','grass','college','university','garden','sports_centre','pitch','golf_course','dog_park','schoolyard')"); _T=shapely.STRtree(_q); _c=np.nonzero((bc=='roof')&(ar>130)&(ar<1000)&~onstrip)[0]; _in=np.zeros(len(_c),bool); _in[_T.query(shapely.points(cen[_c]),predicate='within')[0]]=True; _c=_c[(MR.query(cen[_c])[0]<80)&~_in]; n=0
for i in _c:
    r=along(ring(bg[i]),9.,rng.random(),.1)
    if r is None: continue
    p,nv,_=r; p=p+nv*1.2; add(p[:,0],p[:,1],5.,L50 if rng.random()<.7 else L40,float(np.exp(rng.normal()*.5))*8.,1,.02*LN(len(p),.8)); n+=1
say('filling stations',n)
# ---- the Strip and downtown: no names, only light. In a photograph from the space station (ISS073-E-75845, 2025) this ground is 6 to 8 times as bright as the neighborhoods beside it; STRIP sets that. Every resort has its own brightness, most of it warm or white, on the forecourts and low fronts; roofs stay dark ----
STRIP=2.7; PAL=np.array([[1.32,.93,.48],[1.18,.95,.62],[1.04,1.,.84],[.93,1.03,1.04],[1.60,.35,.85],[.62,.35,1.55],[.35,.62,1.6],[.40,1.25,1.15],[1.7,.36,.24]]); PW=np.array([.36,.27,.19,.10,.022,.012,.018,.010,.018]); PW/=PW.sum(); W=[]; idx=np.nonzero(onstrip&(ar>250))[0]
for i in idx:
    c=ring(bg[i]); h=hh[i]; main=PAL[rng.choice(9,p=PW)]; base=float(np.exp(rng.normal()*1.05-.35)); r=along(c,5.,rng.random(),.45)
    if r is None: continue
    p,nv,j=r; l=np.exp((noise(p[:,0],p[:,1],70,41)-.5)*4.6)*LN(len(p),.8)*(rng.random(len(p))<.75); out_=np.where(rng.random(len(p))<.35,rng.gamma(1.6,6.,len(p)),rng.uniform(6,95,len(p))); sl=np.c_[-nv[:,1],nv[:,0]]*rng.normal(size=(len(p),1))*(out_*.35)[:,None]; W.append(np.c_[p+nv*(1.+out_[:,None])+sl,rng.uniform(3,7,len(p)),np.where(rng.random((len(p),1))<.8,main,PAL[rng.choice(4,len(p))])*(l*base*10.5*STRIP)[:,None],np.full(len(p),.022)])
    if h>25:                            # light from the windows and edges of the towers, faint from above
        z=np.arange(12,h,18.); 
        for q in z: r=along(c,15.,rng.random(),.4); p,nv,j=r; W.append(np.c_[p+nv*.8,np.full(len(p),q),np.broadcast_to(PAL[1],(len(p),3))*(base*1.3*STRIP*LN(len(p),1.))[:,None],np.full(len(p),.09)])
W=np.concatenate(W); W=W[~inside(W[:,0],W[:,1],30)|(W[:,2]>9)]; add(W[:,0],W[:,1],W[:,2],W[:,3:6],1.,5,W[:,6]*LN(len(W),1.)); la_=np.linspace(36.088,36.1465,1500); x,y=ll2xy(-115.1725+(la_-36.115)*.16,la_); off=rng.choice([-1,1],len(x))*rng.uniform(14,85,len(x)); e=np.exp((noise(y,x*0,190,51)-.5)*5.2); add(x+off*cb,y+off*sb,rng.uniform(3,14,len(x)),PAL[rng.choice(9,len(x),p=PW)],e*11.*STRIP*LN(len(x),1.1),5,.09*LN(len(x),1.)); say('strip lights',len(W),'towers',(hh[idx]>30).sum())
# ---- airports: black, but for the terminals and the ground in front of them ----
inframe=lambda c:polys('lv_infra',f"class in ({c})")[0]
def pts_line(gs,step,off):
    P=[]
    for q in gs:
        for e in (q.geoms if hasattr(q,'geoms') else [q]):
            if e.geom_type not in('Polygon','LineString'): continue
            r=along(np.array(e.exterior.coords if e.geom_type=='Polygon' else e.coords),step,rng.random())
            if r is not None: P+=[r[0]] if e.geom_type=='Polygon' else [r[0]+r[1]*off,r[0]-r[1]*off]
    return np.concatenate(P)
p=pts_line(inframe("'taxiway','taxilane'"),60,12); p=p[rng.random(len(p))<.10]; add(p[:,0],p[:,1],.4,np.array([.10,.28,1.6]),.012,6,.25); p=pts_line(inframe("'runway'"),60,23); p=p[rng.random(len(p))<.35]; add(p[:,0],p[:,1],.4,np.array([1.1,1.,.8]),.02,6,.25)
ap=[e for q in inframe("'apron'") for e in (q.geoms if hasattr(q,'geoms') else [q]) if e.geom_type=='Polygon']; P=np.concatenate([grid_in(e,48,8) for e in ap]); term=np.nonzero((ar>4000)&(shapely.dwithin(bg,shapely.unary_union(ap),60.)))[0]; TT=shapely.STRtree(bg[term]); q,_=TT.query(shapely.points(P),predicate='dwithin',distance=75.); near=np.zeros(len(P),bool); near[q]=True; P=P[near&~inside(P[:,0],P[:,1],100)]; add(P[:,0],P[:,1],16.,L50,30.*LN(len(P),.5),6,.012*LN(len(P),1.)); say('apron lamps',len(P))
# ---- traffic just after midnight ----
HW=dict(motorway=70,trunk=90,primary=120,secondary=170,tertiary=380,residential=2200,unclassified=1500); C=[]
for c,w in HW.items():
    ids=np.nonzero((cls==c)&~hid&(LEN>4))[0]; n=rng.poisson(LEN[ids]/w*np.where(one[ids]|link[ids],1,2)); r=np.repeat(ids,n); s=rng.random(len(r))*LEN[r]; x,y,tx,ty=on(r,s); sg=np.where(one[r]|link[r],1.,rng.choice([-1,1],len(r))); off=rng.choice([1.8,5.2,8.8] if c in('motorway','trunk','primary','secondary') else [1.8],len(r))-(5 if c=='motorway' else 0); C.append(np.c_[x+ty*sg*off,y-tx*sg*off,tx*sg,ty*sg])
C=np.concatenate(C); u=rng.random(len(C))[:,None]; hc=np.where(u<.62,np.array([.95,1.,1.02]),np.array([1.2,.95,.6])); f=LN(len(C),.4)
for dist,h,k in((9,1.2,.26),(19,2.2,.32),(34,3.6,.26)): add(C[:,0]+C[:,2]*dist,C[:,1]+C[:,3]*dist,h,hc,f*k,4,0.)
add(C[:,0]+C[:,2]*2.2,C[:,1]+C[:,3]*2.2,.7,hc,f*.05,4,.8); add(C[:,0]-C[:,2]*2.6,C[:,1]-C[:,3]*2.6,.8,np.array([2.0,.06,.03]),f*.04,4,.8); say('cars',len(C))
# the church: small warm wall lights at the entrance, no brighter than the lamps around them
add(np.array([-2.6,0.,2.7]),np.array([.4,.9,.3]),np.array([2.7,3.1,2.7]),L27,np.array([.55,.9,.5]),2,.0); add(np.zeros(1),np.zeros(1),3.,L27,.9,3,.30)
Q=T(f"select g from '{DL}lv_infra.parquet' where class='traffic_signals'"); m=shapely.get_coordinates(shapely.centroid(toxy(geom(Q['g'])))); x,y=m.T
for k in range(3): a=rng.random(len(x))*6.28; r=rng.uniform(4,14,len(x)); add(x+r*np.cos(a),y+r*np.sin(a),5.5,np.where(rng.random((len(x),1))<.6,np.array([1.9,.08,.03]),np.array([.05,1.6,.9])),.05,7,.35)
A=np.concatenate(out); del out; A=A[np.isfinite(A).all(1)&(A[:,3:6].sum(1)>1e-5)]; m=np.isin(A[:,6],[0,1,4,6,9]); i=np.nonzero(m)[0]; A=np.delete(A,i[inside(A[i,0],A[i,1],40)],0); k=A[:,6]; say('all lights',len(A))
# highways across the open desert carry no lamps: street lamps fade out with the houses
_c=250.; _m=np.isin(k,[2,3]); _lo=A[:,:2].min(0)-2000; _n=((A[:,:2].max(0)-_lo+2000)/_c).astype(int)+1; _H=gaussian_filter(np.histogram2d(A[_m,0],A[_m,1],bins=_n,range=[[_lo[0],_lo[0]+_n[0]*_c],[_lo[1],_lo[1]+_n[1]*_c]])[0],2.2); m=np.isin(k,[0,8,9]); _i=((A[m,:2]-_lo)/_c).astype(int); _d=_H[_i[:,0],_i[:,1]]; A[m,3:6]*=(.03+.97*ss(_d,.05,1.6))[:,None].astype(np.float32)
# what the satellite measured in each 500 m cell decides how strongly shops, car parks and walls there shine
import region; lv_=(-115.50,35.86,-114.80,36.42); Bm=region.bmlin(region.tile('BlackMarble_2016_A1_geo.tif',lv_[1],lv_[3],lv_[0],lv_[2])); lo,la=xy2ll(A[:,0],A[:,1]); r=np.clip(((lv_[3]-la)*region.PPD).astype(int),0,Bm.shape[0]-1); q=np.clip(((lo-lv_[0])*region.PPD).astype(int),0,Bm.shape[1]-1); fl=A[:,3:6].mean(1); com=np.isin(k,[1,2,5]); H=lambda w:np.bincount(r*Bm.shape[1]+q,w,Bm.size).reshape(Bm.shape); al,cm=gaussian_filter(H(fl),.8),gaussian_filter(H(fl*com),.8); cal=al.sum()/Bm.sum(); want=np.clip(Bm*cal-(al-cm),.12*cm,None); g=np.clip((want/np.maximum(cm,1e-3)),.15,5.)**.55; g=gaussian_filter(g,.6); A[com,3:6]*=g[r[com],q[com]][:,None].astype(np.float32); print('cell gain',np.percentile(g[cm>1],[5,25,50,75,95]).round(2),'match before and after',np.corrcoef(np.log(al[al>1]+1),np.log(Bm[al>1]*cal+1))[0,1].round(3),np.corrcoef(np.log(gaussian_filter(H(A[:,3:6].mean(1)),.8)[al>1]+1),np.log(Bm[al>1]*cal+1))[0,1].round(3))
A=A[rng.permutation(len(A))]; k=A[:,6].copy(); A[k==9,6]=0; np.save(TMP+'lamps.npy',A); B_=A[(k!=8)&(A[:,7]>0)]; q=k[(k!=8)&(A[:,7]>0)]==9; B_[q,3:6]/=.40; B_[q,7]*=.40; np.save(DATA+'lamps.npy',B_)   # in the renderer's own list every lamp carries all of its light
k=A[:,6]; say('saved',len(A),'flux klm by kind',[(i,int((k==i).sum()),int(A[k==i,3:6].mean(1).sum()),round(float((A[k==i,3:6].mean(1)*A[k==i,7]).sum()))) for i in range(9)])
