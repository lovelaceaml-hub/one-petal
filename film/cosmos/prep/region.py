"""Lights outside the valley. NASA Black Marble 2016 at its full 500 m sets how bright each place is; 9.3 million real Overture road pieces set where inside each 500 m cell the light sits.
Writes t/region_L<k>.npy (float32, klm per m2) for levels 5..12 and t/bmcal.txt"""
import sys,time,numpy as np,duckdb,rasterio; from rasterio.windows import Window; from geo import *; from scipy.ndimage import gaussian_filter,map_coordinates
from bake import spread; import numba as nb; nb.set_num_threads(int(__import__("os").environ.get("NT","2")))
PPD=240; LV=(-115.50,35.86,-114.80,36.42); BOX=(-125.9,26.6,-101.6,46.4)
def bmlin(a):
    a=a.astype(np.float32); w=np.clip(a[...,0]*.75+a[...,1]*.25-14,0,None)                       # the ground under the lights is dark blue in the picture
    warm=np.clip((a[...,0]-a[...,2]*.92+6)/18,0,1); warm=np.maximum(warm,np.clip((a[...,0]-150)/50,0,1)); v=(w/241)**2.1*warm; return v*(1+2.2*np.clip((w-205)/36,0,1)**2)
def tile(name,lat0,lat1,lon0,lon1,x0=-180):
    r=rasterio.open(DL+name); w=Window(int(round((lon0-x0)*PPD)),int(round((90-lat1)*PPD)),int(round((lon1-lon0)*PPD)),int(round((lat1-lat0)*PPD))); return np.moveaxis(r.read([1,2,3],window=w),0,-1)
if __name__=='__main__':
    t0=time.time(); lonW,latN=-127.,47.; B=bmlin(tile('BlackMarble_2016_A1_geo.tif',26.,47.,lonW,-101.)); nr,nc=B.shape; print('map',B.shape,np.percentile(B,[50,90,99,99.9]),time.time()-t0,flush=True)
    c=duckdb.connect(); c.execute("SET memory_limit='800MB'"); d=c.execute(f"select class,x::FLOAT x,y::FLOAT y,(dx)::FLOAT dx,(dy)::FLOAT dy from '{DL}sw_roads_pts.parquet' where not (x>{LV[0]} and x<{LV[2]} and y>{LV[1]} and y<{LV[3]})").fetchnumpy()
    cl=np.asarray(d['class']).astype('U4'); x,y,dx,dy=[np.asarray(d[k],np.float64) for k in('x','y','dx','dy')]; Ln=np.hypot(dx*111.3e3*np.cos(np.radians(y)),dy*111e3); w=np.full(len(x),.4,np.float32)
    for k,v in dict(moto=2.6,trun=2.4,prim=3.2,seco=2.8,tert=1.7,resi=1.25,uncl=.45,serv=1.1,livi=1.).items(): w[cl==k]=v
    w*=np.maximum(Ln,20); print('pieces',len(x),'%.0f'%(time.time()-t0),flush=True)
    rng=np.random.default_rng(5); n=np.clip(np.ceil(Ln/170),1,40).astype(np.int32); i=np.repeat(np.arange(len(x)),n); print('points',len(i)); sg=np.where(rng.random(len(x))<.5,1,-1)[i]; f=rng.random(len(i))-.5; px_,py_=x[i]+f*dx[i],y[i]+f*dy[i]*sg; w=(w/n)[i]*np.exp(rng.normal(size=len(i))*.8-.2).astype(np.float32); arterial=np.isin(cl,['moto','trun','prim','seco'])[i]; del x,y,dx,dy,Ln,cl,i,f,sg,d
    r=((latN-py_)*PPD).astype(np.int32); q=((px_-lonW)*PPD).astype(np.int32); ok=(r>=0)&(q>=0)&(r<nr)&(q<nc); px_,py_,w,r,q,arterial=[a[ok] for a in(px_,py_,w,r,q,arterial)]
    area=(111000/PPD)*(111320/PPD*np.cos(np.radians(latN-(np.arange(nr)+.5)/PPD)))[:,None]; S=np.bincount(r*nc+q,w,nr*nc).reshape(nr,nc).astype(np.float32); Ss=gaussian_filter(S,.9)+14
    # the satellite is burnt out over the great cities, a flat plate. There the density of the streets, over its own 5 km mean, gives the light its unevenness; the local sum stays
    st_=gaussian_filter(np.clip((B-.45)/1.1,0,1),1.); un=np.clip((gaussian_filter(S,.6)+20)/(gaussian_filter(S,10)+20),.12,5.)**1.25*np.exp(gaussian_filter(rng.normal(size=S.shape).astype(np.float32),.8)*1.1); un/=gaussian_filter(un,10); B*=1+st_*(un-1); del un,st_; P=B*area                                          # P: light of a cell in picture units
    la,lo=latN-(np.arange(nr)+.5)/PPD,lonW+(np.arange(nc)+.5)/PPD; inv=(la>LV[1])[:,None]&(la<LV[3])[:,None]&(lo>LV[0])[None]&(lo<LV[2])[None]; A=np.load(TMP+'lamps.npy',mmap_mode='r'); tot=float(A[:,3:6].mean(1).sum()); cal=tot/float(P[inv].sum()); print('valley flux klm',tot,'calibration',cal); open(TMP+'bmcal.txt','w').write(repr(cal))
    fl=(P/Ss)[r,q]*w*cal; got=np.bincount(r*nc+q,fl,nr*nc).reshape(nr,nc); rest=np.clip(P*cal-got,0,None)*~inv; print('light on roads %.3f, elsewhere %.3f'%(got.sum()/(P[~inv].sum()*cal),rest.sum()/(P[~inv].sum()*cal)))
    k=fl>1e-4*np.median(fl[fl>0]); px_,py_,fl,arterial=px_[k],py_[k],fl[k],arterial[k]; rr,qq=np.nonzero(rest>1e-3*rest.max()); m=np.clip((rest[rr,qq]/np.percentile(rest[rr,qq],60)).astype(int)+1,1,6); j=np.repeat(np.arange(len(rr)),m); px_=np.r_[px_,lonW+(qq[j]+rng.random(len(j)))/PPD]; py_=np.r_[py_,latN-(rr[j]+rng.random(len(j)))/PPD]; fl=np.r_[fl,(rest[rr,qq]/m)[j]]; arterial=np.r_[arterial,np.zeros(len(j),bool)]
    X,Y=np.empty(len(px_),np.float32),np.empty(len(px_),np.float32)
    for a in range(0,len(px_),2000000): X[a:a+2000000],Y[a:a+2000000]=ll2xy(px_[a:a+2000000],py_[a:a+2000000])
    # one kind of lamp to a quarter, as towns buy them
    from geo import noise; u=rng.random(len(X)); town=noise(X,Y,9000,31)*.45+noise(X,Y,1900,32)*.55; hp=np.where(arterial,noise(X,Y,5200,35)>.56,town>.50); u=noise(X,Y,1300,36); HPS=np.array([1.55,.70,.115]); L4=np.array([1.05,1.0,.76]); L3=np.array([1.22,.92,.52]); col=np.where(hp[:,None],HPS,np.where((u<.5)[:,None],L4,L3)).astype(np.float32); rural=(S[np.clip(((latN-py_)*PPD).astype(int),0,nr-1),np.clip(((px_-lonW)*PPD).astype(int),0,nc-1)]<np.percentile(S[S>0],55))&arterial; col[rural]=np.where((rng.random(rural.sum())<.45)[:,None],[1.55,.42,.30],[1.16,1.0,.74])   # on the open road only head lamps and tail lamps
    F=col*fl[:,None].astype(np.float32); print('kept',len(X),'on the open road',rural.sum(),'%.0f'%(time.time()-t0),flush=True); del px_,py_,town,u,hp,col,fl,rural
    # the same lights for the view from orbit: dim ones are thinned at random and the ones that stay carry their light
    f_=F.mean(1); lo_f,hi_f=1e-3,1e4
    for _ in range(40): f0=(lo_f*hi_f)**.5; lo_f,hi_f=(f0,hi_f) if np.minimum(1,f_/f0).sum()>2.6e6 else (lo_f,f0)
    pr=np.minimum(1,f_/f0); k=rng.random(len(X))<pr; V=A[:,:2]; vf=A[:,3:6]; q=(np.floor(V[:,0]/140).astype(np.int64)+20000)*40000+np.floor(V[:,1]/140).astype(np.int64)+20000; uq,iq=np.unique(q,return_inverse=True); w_=vf.mean(1).astype(np.float64)+1e-9; sw=np.bincount(iq,w_); vx,vy=np.bincount(iq,w_*V[:,0])/sw,np.bincount(iq,w_*V[:,1])/sw; vc=np.stack([np.bincount(iq,vf[:,c]) for c in range(3)],1); g_=sw>.5
    np.save(TMP+'sw_points.npy',np.r_[np.c_[X[k],Y[k],F[k]/pr[k][:,None]],np.c_[vx,vy,vc][g_]].astype(np.float32)); print('orbit points',k.sum(),'valley',g_.sum(),'least flux',f0,flush=True); del f_,pr,k,V,vf,q,uq,iq,w_
    edge=lambda lo,la:np.clip(np.minimum(np.minimum(lo-BOX[0],BOX[2]-lo),np.minimum(la-BOX[1],BOX[3]-la))/.8,0,1)
    for lv in range(5,13):
        p=px(lv); E=np.zeros((LH,LW,3),np.float32); m=(abs(X)<LW/2*p+200)&(abs(Y)<LH/2*p+200); spread(E,X[m],Y[m],F[m],np.full(m.sum(),10.,np.float32),p)
        if lv>=10:                    # beyond the road data: the 500 m picture itself
            if lv==10: tA=B; 
            la_=np.zeros((LH//4,LW//4)); gx,gy=grid(lv,4); lo4,la4=xy2ll(gx,gy); lo4=np.where(lo4>90,lo4-360,lo4); e=edge(lo4,la4).astype(np.float32); e=np.repeat(np.repeat(e,4,0),4,1); E*=e[...,None]
            big={}
            for nm,x0 in(('BlackMarble_2016_A1_geo.tif',-180),('BlackMarble_2016_B1_geo.tif',-90)):
                m4=(lo4>x0-.5)&(lo4<x0+90.5)&(la4>0)
                if not m4.any(): continue
                l0,l1=np.floor(max(x0,lo4[m4].min()-.1)),np.ceil(min(x0+90,lo4[m4].max()+.1)); a0,a1=np.floor(max(0,la4[m4].min()-.1)),np.ceil(min(90,la4[m4].max()+.1))
                T=np.concatenate([bmlin(tile(nm,max(a0,a1-(s+1)*10),a1-s*10,l0,l1,x0)) for s in range(int(np.ceil((a1-a0)/10)))]).astype(np.float32); T=gaussian_filter(T,.5*max(1,p/463)) if p>600 else T
                for a in range(0,LH,360):
                    GX,GY=grid(lv,1,a,a+360); lo_,la_=xy2ll(GX,GY); lo_=np.where(lo_>90,lo_-360,lo_); m=(lo_>=x0)&(lo_<x0+90)&(la_>.1)&(e[a:a+360]<1)
                    if not m.any(): continue
                    v=map_coordinates(T,[(a1-la_[m])*PPD-.5,(lo_[m]-l0)*PPD-.5],order=1,mode='nearest')*cal; nz=noise(GX[m],GY[m],26000,33)*.7+noise(GX[m],GY[m],7000,34)*.3; c3=np.where((nz>.53)[:,None],HPS*.5+L3*.5,L4*.6+L3*.4); E[a:a+360][m]+=(v*(1-e[a:a+360][m]))[:,None]*c3
                del T
        np.save(f'{TMP}region_L{lv}.npy',E.astype(np.float16) if False else E); print('L',lv,E.mean(),E.max(),'%.0f s'%(time.time()-t0),flush=True)
