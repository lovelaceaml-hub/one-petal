"""Whole Earth maps with smaller copies behind them. land.bin: NASA Blue Marble with sea floor shading.
cloud.bin: thickness and height of real clouds, 8 April 2026, from the GOES 18 and GOES 19 weather satellites (NOAA, public domain), 8K cloud map beyond their view. The film's night is 11 April 2027, for which no satellite picture can exist yet, so this is the same week one year earlier.
Thickness of high cloud comes from its infrared temperature, which has no sunlight in it; only low, flat cloud uses the daylight channel. So no shading of an old Sun is baked in.
city.bin: every lit 500 m cell of NASA Black Marble 2016 (in the Southwest the real roads inside it) as a light of its own. glow.bin: the same light blurred to 12 km, seen through cloud, as the cube root of light / .012."""
import sys,time,numpy as np,h5py; from geo import *; from PIL import Image; Image.MAX_IMAGE_PIXELS=None; from scipy.ndimage import gaussian_filter,map_coordinates,percentile_filter,zoom
WW,HH=21600,10800
def pyr(name,a):
    with open(DATA+name,'wb') as f:
        while a.shape[1]>=64:
            f.write(np.ascontiguousarray(a).tobytes())
            h,w=a.shape[0]//2,a.shape[1]//2; o=np.empty((h,w,a.shape[2]),np.uint8)
            for r in range(0,h,540): e=min(h,r+540); o[r:e]=(a[2*r:2*e].astype(np.uint16)[:, :2*w].reshape(e-r,2,w,2,-1).sum((1,3))+2)//4
            a=o
    print(name,'saved',flush=True)
def land(): pyr('land.bin',np.asarray(Image.open(DL+'bmng_bathy_21600.jpg').convert('RGB')))
def ll2fix(lat,lon,l0):
    a,b_,H=6378137.,6356752.31414,42164160.; e=1-(b_/a)**2; la=np.radians(lat); lc=np.arctan((b_/a)**2*np.tan(la)); rc=b_/np.sqrt(1-e*np.cos(lc)**2); d=np.radians(lon-l0); sx=H-rc*np.cos(lc)*np.cos(d); sy=-rc*np.cos(lc)*np.sin(d); sz=rc*np.sin(lc); n=np.sqrt(sx**2+sy**2+sz**2); vis=(H*(H-sx)>=sy**2+(a/b_)**2*sz**2); cg=np.cos(np.radians(lat))*np.cos(d); vz=(cg*42164.-6371.)/np.sqrt(42164.**2+6371.**2-2*42164*6371*cg); return np.arcsin(-sy/n),np.arctan(sz/sx),np.where(vis,vz,-1)
def clouds():
    import datetime
    out=np.zeros((HH,WW,2),np.uint8); G=np.asarray(Image.open(DL+'8k_earth_clouds.jpg').convert('L')); gh,gw=G.shape; st=180; sats=[]
    for s,l0 in((18,-137.),(19,-75.)):
        f=h5py.File(f'{DL}goes/g{s}_C01.nc'); v=f['Rad']; a=v[()]; a[a>=v.attrs['_FillValue'][0]]=0; sc,of=v.attrs['scale_factor'][0]*f['kappa0'][()],v.attrs['add_offset'][0]*f['kappa0'][()]
        T=datetime.datetime(2000,1,1,12)+datetime.timedelta(seconds=float(f['t'][()])); dn=(T-datetime.datetime(2026,1,1)).total_seconds()/86400; de=np.radians(-23.44*np.cos(2*np.pi*(dn+10)/365.25)); hr=(T.hour+T.minute/60)
        g=h5py.File(f'{DL}goes/g{s}_C13.nc'); v=g['Rad']; r=v[()]; c=[g['planck_'+x][()] for x in('fk1','fk2','bc1','bc2')]; so=(v.attrs['scale_factor'][0],v.attrs['add_offset'][0])
        bright=(lambda q,c=c,so=so:(c[1]/np.log(c[0]/np.maximum(q*so[0]+so[1],.01)+1)-c[2])/c[3]); sats.append((s,l0,a,sc,of,r,bright,de,-(hr-12)*15.)); print(s,T,flush=True)
    lon=(-180+(np.arange(WW)+.5)*360/WW).astype(np.float32); bgs=[]
    for s,l0,a,sc,of,t,br,de,hl in sats:    # clear sky brightness: the darkest tenth of each neighbourhood
        la,lo=np.meshgrid(90-(np.arange(900)+.5)*.2,-180+(np.arange(1800)+.5)*.2,indexing='ij'); x,y,vz=ll2fix(la,lo,l0); cz=np.sin(np.radians(la))*np.sin(de)+np.cos(np.radians(la))*np.cos(de)*np.cos(np.radians(lo-hl)); q=map_coordinates(a[::4,::4],[(.151844-y)/.000112+.0,(x+.151844)/.000112],order=1,output=np.float32)*sc+of; q=np.where((vz>.05)&(cz>.05),q/np.maximum(cz,.12),np.nan); m=np.isnan(q); q[m]=.2; b_=percentile_filter(q,12,size=(23,31)); bgs.append(gaussian_filter(b_,5).astype(np.float32))
    for r in range(0,HH,st):
        lat=(90-(np.arange(r,r+st)+.5)*180/HH).astype(np.float32); la,lo=np.meshgrid(lat,lon,indexing='ij'); cf=np.zeros(la.shape,np.float32); hh=np.zeros(la.shape,np.float32); wt=np.zeros(la.shape,np.float32)
        for (s,l0,a,sc,of,t,br,de,hl),bg in zip(sats,bgs):
            cg=np.cos(np.radians(la))*np.cos(np.radians(lo-l0)); m=cg>.2
            if not m.any(): continue
            lam,lom=la[m],lo[m]; x,y,vz=ll2fix(lam,lom,l0); cz=np.sin(np.radians(lam))*np.sin(de)+np.cos(np.radians(lam))*np.cos(de)*np.cos(np.radians(lom-hl)); q=(map_coordinates(a,[(.151858-y)/.000028,(x+.151858)/.000028],order=1,output=np.float32)*sc+of)/np.maximum(cz,.12); b_=map_coordinates(bg,[(90-lam)/.2-.5,(lom+180)/.2-.5],order=1,mode='nearest'); f=np.clip((q-b_-.03)/np.maximum(.95-b_,.3),0,1.1); f=1-np.exp(-2.6*f); bt=br(map_coordinates(t,[(.151844-y)/.000056,(x+.151844)/.000056],order=1,output=np.float32)); ts=300-.0085*np.clip(abs(lam)-12,0,90)**2*1.2; h=np.clip((ts-bt)/6.8-.6,0,13); fi=np.clip((ts-bt-9)/52,0,1); fi=1-np.exp(-2.3*fi**1.15); wh=np.clip((h-2.2)/2.6,0,1); wh=wh*wh*(3-2*wh); f=np.minimum(f,1)*(1-wh)+fi*wh
            w=np.clip((vz-.10)/.35,0,1)**1.5*np.clip((cz-.06)/.25,0,1); cf[m]+=f*w; hh[m]+=np.maximum(h,1.3*np.clip(f*2,0,1))*w; wt[m]+=w
        g=map_coordinates(G,[(90-la)/180*gh-.5,(lo+180)/360*gw-.5],order=1,mode='grid-wrap',output=np.float32)/255; g=np.clip((g-.08)/.80,0,1); w=np.clip(wt/.12,0,1); wt=np.maximum(wt,1e-6); cf=cf/wt*w+g*(1-w); hh=hh/wt*w+(1.5+7*g**1.5)*(1-w)*(g>.02); out[r:r+st,:,0]=np.clip(cf,0,1)*255; out[r:r+st,:,1]=np.clip(hh/14,0,1)*255
    pyr('cloud.bin',out); Image.fromarray(out[::9,::9,0]).save(TMP+'cloud_q.png'); Image.fromarray(out[::9,::9,1]).save(TMP+'cloudh_q.png')
def lights():
    from region import bmlin,tile,PPD; from geo import noise; import rasterio; from rasterio.windows import Window; from scipy.ndimage import binary_dilation; cal=float(open(TMP+'bmcal.txt').read()); rng=np.random.default_rng(8); GH,GW=2700,5400; glow=np.zeros((GH,GW,3),np.float32); LM=np.memmap(DATA+'land.bin',np.uint8,'r',shape=(HH,WW,3)); out=[]
    HPS=np.array([1.55,.70,.115]); L4=np.array([1.05,1.0,.76]); L3=np.array([1.22,.92,.52]); FL=np.array([1.5,.62,.12]); la0_,lo0_=spec.CHURCH_LATLON; sl0,cl0=np.sin(np.radians(la0_)),np.cos(np.radians(la0_))
    def unit(la,lo): la,d=np.radians(la),np.radians(lo-lo0_); e=np.cos(la)*np.sin(d); n=np.sin(la)*cl0-np.cos(la)*np.cos(d)*sl0; return np.stack([e*cb-n*sb,e*sb+n*cb,np.sin(la)*sl0+np.cos(la)*np.cos(d)*cl0],1)
    def colour(la,lo): k=np.cos(np.radians(la)); nz=noise(lo*111*k,la*111,60,33)*.55+noise(lo*111*k,la*111,14,34)*.25+rng.random(len(la))*.20; return np.where((nz>.50)[:,None],HPS*.72+L3*.28,np.where((nz>.36)[:,None],L3,L4))
    F0=60.   # kilolumen: the least a single far light carries
    def cells(v,la0,lo0,step):
        """v: light per m2 of a block of cells, rows south from la0, columns east from lo0"""
        r,q=np.nonzero(v>0); la,lo=la0-(r+rng.random(len(r)))*step,lo0+(q+rng.random(len(r)))*step; f=v[r,q]*(111000*step)*(111320*step)*np.cos(np.radians(la)); kx=111*np.cos(np.radians(la)); sat=np.clip((v[r,q]/cal-.45)/1.1,0,1); f*=1+sat*(np.exp(.9*(noise(lo*kx,la*111,7,51)-.5)*3+.7*(noise(lo*kx,la*111,2.4,52)-.5)*3-.35)-1); lr,lc=np.clip(((90-la)*60).astype(int),0,HH-1),np.clip(((lo+180)*60).astype(int),0,WW-1); c=np.asarray(LM[lr.min():lr.max()+1] if len(lr) else LM[:1])[lr-(lr.min() if len(lr) else 0),lc].astype(int) if len(lr) else np.zeros((0,3),int)
        sea=(c[:,2]>c[:,0]*1.25+12)&(c[:,0]<60)           # lights far out at sea are gas flares, platforms and fishing boats: weak and orange
        nr=np.zeros(len(lr),bool)
        for dy,dx in((0,4),(0,-4),(4,0),(-4,0)): z=np.asarray(LM[np.clip(lr+dy,0,HH-1),(lc+dx)%WW]).astype(int) if len(lr) else c; nr|=~((z[:,2]>z[:,0]*1.25+12)&(z[:,0]<60))
        fl=sea&~nr; f=np.where(fl,np.minimum(f*.05,400),f); col=np.where(fl[:,None],FL,colour(la,lo)); np.add.at(glow,(np.clip(((90-la)*15).astype(int),0,GH-1),np.clip(((lo+180)*15).astype(int),0,GW-1)),(col*f[:,None]).astype(np.float32)); p=np.minimum(1,f/F0); k=rng.random(len(f))<p; return unit(la[k],lo[k]),f[k]/p[k],col[k]
    BOXI=(-125.1,27.4,-102.4,45.6)
    for n,x0,y1 in(('BlackMarble_2016_A1_geo.tif',-180,90),('BlackMarble_2016_B1_geo.tif',-90,90),('BlackMarble_2016_A2.jpg',-180,0),('BlackMarble_2016_B2.jpg',-90,0)):
        r=rasterio.open(DL+n)
        for s_ in range(0,21600,1440):
            la1=y1-s_/PPD
            if la1>72.01 or la1<-56: continue
            v=bmlin(np.moveaxis(r.read([1,2,3],window=Window(0,s_,21600,1440)),0,-1))*cal; v[~np.isfinite(v)]=0; yy=la1-(np.arange(1440)+.5)/PPD; xx=x0+(np.arange(21600)+.5)/PPD
            sw=((yy>BOXI[1])&(yy<BOXI[3]))[:,None]&((xx>BOXI[0])&(xx<BOXI[2]))[None]
            if sw.any(): z=np.where(sw,v,0); rr,qq=np.nonzero(z>0); f=z[rr,qq]*(111000/PPD)*(111320/PPD)*np.cos(np.radians(yy[rr])); np.add.at(glow,(np.clip(((90-yy[rr])*15).astype(int),0,GH-1),np.clip(((xx[qq]+180)*15).astype(int),0,GW-1)),(np.array([1.25,.88,.45])*f[:,None]).astype(np.float32)); v[sw]=0
            out.append(cells(v,la1,x0,1/PPD))
        print(n,sum(len(o[1]) for o in out),flush=True)
    a=np.asarray(Image.open(DL+'BlackMarble_2016_3km.jpg').convert('RGB')); v=bmlin(a)*cal; v[(a[...,2].astype(int)-a[...,0]>12)]=0; v[:int(18*37.5)]=0; v[:,:int(180*37.5)]=0; v[int(150*37.5):]=0; out.append(cells(v,90.,-180.,1/37.5)); print('rest of the world',len(out[-1][1]))
    S_=np.load(TMP+'sw_points.npy'); rr=np.hypot(S_[:,0],S_[:,1])+1e-6; an=rr/6371000.; U=np.r_[np.concatenate([o[0] for o in out]),np.c_[np.sin(an)*S_[:,0]/rr,np.sin(an)*S_[:,1]/rr,np.cos(an)]]; f=np.r_[np.concatenate([o[1] for o in out]),S_[:,2:5].mean(1)]; c=np.r_[np.concatenate([o[2] for o in out]),S_[:,2:5]/np.maximum(S_[:,2:5].mean(1),1e-9)[:,None]]
    k=U[:,2]>.10; k&=f>0; U,f,c=U[k],f[k],c[k]; o=rng.permutation(len(f)); T=np.empty(len(f),np.dtype([('p','<f4',3),('f','<f4'),('c','u1',4)])); T['p']=U[o]; T['f']=f[o]*np.exp(rng.normal(size=len(f))*.35-.06); T['c'][:,:3]=np.clip(c[o]*100,0,255); T['c'][:,3]=0; T.tofile(DATA+'city.bin'); print('points',len(T),'flux pct',np.percentile(f,[1,50,99,99.9]))
    ar=(111000/15)*(111320/15)*np.cos(np.radians(90-(np.arange(GH)+.5)/15))[:,None,None]; g=np.stack([gaussian_filter(glow[...,k_]/np.maximum(ar[...,0],1e6),1.5,mode=('nearest','wrap')) for k_ in range(3)],-1); pyr('glow.bin',np.clip(np.cbrt(g*.15*.92/.012)*255+.5,0,255).astype(np.uint8))
if __name__=='__main__':
    for f in sys.argv[1:]: t0=time.time(); globals()[f](); print(f,'%.0f s'%(time.time()-t0),flush=True)
