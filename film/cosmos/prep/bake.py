"""Night light on the real ground: every lamp throws its own pool, blocked by real buildings and trees (levels 0..3), summed for coarser levels.
Writes data/night_L<k>.npy: float16 rows x cols x 3, linear luminance of the ground (lamp light and sky light times ground colour)."""
import sys,os,time,numpy as np,numba as nb; from geo import *; from scipy.ndimage import gaussian_filter,label,uniform_filter,binary_opening
nb.set_num_threads(int(os.environ.get('NT','2')))
def lin(a): a=a.astype(np.float32)/255; return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).astype(np.float32)
@nb.njit(parallel=True,fastmath=True)
def pools(E,H,TR,L,p,occl):
    """TR: 1 where the ground is a tree crown. Crowns are round, so a lamp lights the side it stands on"""
    R,C=H.shape; T=nb.get_num_threads()*4
    for t in nb.prange(T):
        a,b=R*t//T,R*(t+1)//T
        for i in range(len(L)):
            x,y,h=L[i,0],L[i,1],max(L[i,2],1.2); u=x/p+C/2-.5; v=R/2-y/p-.5; he=h*1.2; rad=min(5.2*he,60.)/p; r0,r1=max(a,int(v-rad)),min(b,int(v+rad)+2)
            if r0>=r1 or u<-rad or u>C+rad: continue
            c0,c1=max(0,int(u-rad)),min(C,int(u+rad)+2)
            for r in range(r0,r1):
                dy=(r-v)*p
                for c in range(c0,c1):
                    dx=(c-u)*p; d2=dx*dx+dy*dy; z=H[r,c]; k=he-z*1.2
                    if d2>(5.2*he)**2: continue
                    if TR[r,c]:
                        if k<-3.5 or r<1 or c<1 or r>R-2 or c>C-2: continue
                        gx=(H[r,c+1]-H[r,c-1])/(2*p); gy=(H[r-1,c]-H[r+1,c])/(2*p); gx=min(1.6,max(-1.6,gx)); gy=min(1.6,max(-1.6,gy)); q=d2+k*k+.4; m=1/np.sqrt(1+gx*gx+gy*gy)
                        cs=(k+gx*dx-gy*dy)*m
                        if cs<=0: cs=0.
                        e=(cs+.10*np.sqrt(q))*max(k,.22*np.sqrt(q))/(q*q)*.31831
                    else:
                        if k<=.25: continue
                        q=d2+k*k; e=k*k/(q*q)*.31831
                    d=np.sqrt(d2)
                    if occl and d>p*1.5 and e*(L[i,3]+L[i,4]+L[i,5])>2e-5:
                        n=min(26,int(d/max(p,.9))+1); hid=0.
                        for s in range(1,n):
                            f=s/n; rr=int(r+(v-r)*f+.5); cc=int(c+(u-c)*f+.5)
                            if rr<0 or cc<0 or rr>=R or cc>=C: continue
                            over=H[rr,cc]-(z+(h-z)*f)
                            if over>0: hid=max(hid,min(1.,over/.35))
                        e*=1-hid
                    E[r,c,0]+=e*L[i,3];E[r,c,1]+=e*L[i,4];E[r,c,2]+=e*L[i,5]
@nb.njit(parallel=True,fastmath=True)
def spread(E,X,Y,F,S,p):
    R,C=E.shape[:2]; T=nb.get_num_threads()*4
    for t in nb.prange(T):
        a,b=R*t//T,R*(t+1)//T
        for i in range(len(X)):
            u=X[i]/p+C/2-.5; v=R/2-Y[i]/p-.5; s=max(S[i]/p,.42); rad=min(3*s+1,40.); r0,r1=max(a,int(np.ceil(v-rad))),min(b,int(v+rad)+1)
            if r0>=r1 or u<-rad or u>C+rad or u!=u: continue
            c0,c1=max(0,int(np.ceil(u-rad))),min(C,int(u+rad)+1); k=1/(6.2831853*s*s*p*p)
            for r in range(r0,r1):
                ey=(r-v)/s
                for c in range(c0,c1):
                    ex=(c-u)/s; e=k*np.exp(-.5*(ex*ex+ey*ey)); E[r,c,0]+=e*F[i,0];E[r,c,1]+=e*F[i,1];E[r,c,2]+=e*F[i,2]
TAB=(lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4).astype(np.float32))(np.arange(256)/255.)
def heights(k,alb):
    import rasterio.features,shapely; from affine import Affine; p=px(k); d=np.load(TMP+'bld.npz',allow_pickle=True); c=d['cen']; m=(abs(c[:,0])<LW/2*p+80)&(abs(c[:,1])<LH/2*p+80)&(d['area']>9); g=shapely.from_wkb(d['wkb'][m]); H=np.zeros((LH,LW),np.float32); h=d['h'][m]; o=np.argsort(h)
    A_=Affine(p,0,-LW/2*p,0,-p,LH/2*p); rasterio.features.rasterize(zip(g[o],h[o]),out=H,transform=A_); dull=[q.buffer(3) for q in g if q.distance(shapely.Point(-404,-249))<6]; del g; B=H>0
    if dull: z=rasterio.features.rasterize(((q,1) for q in dull),out_shape=(LH,LW),transform=A_,dtype=np.uint8)>0; m=alb[z,:3].astype(np.float32); alb[z,:3]=np.clip(156+.35*(m-m.mean(0)),0,255).astype(np.uint8) if len(m) else 156       # one roof whose wings meet like a cross from above stays a plain dark shape
    r,n=alb[...,0].astype(np.int16),alb[...,3].astype(np.int16); tree=((n-r)*10>(n+r+1))&(r+alb[...,1]+alb[...,2]<354)&~B; del r,n; tree=binary_opening(tree,iterations=max(1,int(1.0/p))) if p<=1 else tree
    from scipy.ndimage import distance_transform_edt; m=tree&~B; d=distance_transform_edt(m[::2,::2]).astype(np.float32)*2*p if p<1 else distance_transform_edt(m).astype(np.float32)*p; d=np.repeat(np.repeat(d,2,0),2,1) if p<1 else d
    g=np.random.default_rng(4).random((LH//2,LW//2)).astype(np.float32); g=gaussian_filter(g,.8/p/2+.3); g=(g-g.mean())/g.std(); g=np.repeat(np.repeat(g,2,0),2,1); th=np.where(m,1.2+4.6*(1-np.exp(-d/1.7))+g*.45,0).astype(np.float32); th=gaussian_filter(th,.7/p,output=np.float32) if p<1.2 else th; m=(th>.5)&~B; H[m]=th[m]   # domes with an uneven top and a soft skirt
    if p<=.5:                          # parked cars stand 1.4 m high and throw shadows
        L=np.load(TMP+'lamps.npy',mmap_mode='r'); L=L[(L[:,6]==1)&(abs(L[:,0])<LW/2*p+40)&(abs(L[:,1])<LH/2*p+40)]; z=np.zeros((LH//8+1,LW//8+1),bool); a=((LH/2*p-L[:,1])/p/8).astype(int); b_=((L[:,0]+LW/2*p)/p/8).astype(int); k_=(a>=0)&(b_>=0)&(a<z.shape[0])&(b_<z.shape[1]); z[a[k_],b_[k_]]=True; z=distance_transform_edt(~z)*8*p<27; z=np.repeat(np.repeat(z,8,0),8,1)[:LH,:LW]&~B&~m
        lum=alb[...,:3].astype(np.float32).mean(-1); md=cv2_median(lum,int(9/p)); v=np.abs(lum-md)+1.2*np.abs(alb[...,0].astype(np.float32)-alb[...,2])*0; c=binary_opening((v>26)&z,iterations=max(1,int(.45/p))); lb,n=label(c)
        if n: ar=np.bincount(lb.ravel())*p*p; ok=(ar>3.)&(ar<42); ok[0]=False; H[ok[lb]&~m]=1.45; print('   cars',ok.sum())
    return H,B,m
def cv2_median(a,n):
    import cv2; h,w=a.shape; s_=cv2.resize(a,(w//4,h//4),interpolation=cv2.INTER_AREA); s_=cv2.medianBlur(np.clip(s_,0,255).astype(np.uint8),max(3,(n//4)|1)); return cv2.resize(s_,(w,h),interpolation=cv2.INTER_LINEAR).astype(np.float32)
def night_ground(a,tr,p):
    """an aerial photograph is a day picture. Lift its sun shadows to the ground around them, calm its colours, darken leaves"""
    L=a[...,:3].astype(np.float32).mean(-1); md=cv2_median(L,int(26/p)); q=np.clip(L,1,None)/np.maximum(md,18); g=np.where(q<.86,(.86/np.maximum(q,.12))**.72,1.); hi=np.where(q>1.35,(1.35/q)**.45,1.); g*=hi
    if tr is not None: g=np.where(tr,.80,g)
    for r in range(0,LH,360):
        v=a[r:r+360,:,:3].astype(np.float32)*g[r:r+360,:,None]; l=v.mean(-1,keepdims=True); k=np.where(tr[r:r+360,:,None],.42,.55) if tr is not None else .55; a[r:r+360,:,:3]=np.clip(l+(v-l)*k,0,255).astype(np.uint8)
    return a
def bluemarble(k):
    """ground colour from NASA Blue Marble (no gaps between satellite passes), brought to the colour of the finer map"""
    f=f'{TMP}bm_L{k}.npy'
    if os.path.exists(f): return np.load(f)
    from scipy.ndimage import map_coordinates; c0=TMP+'bm_part.npy'
    if not os.path.exists(c0):
        from PIL import Image; Image.MAX_IMAGE_PIXELS=None; np.save(c0,np.asarray(Image.open(DL+'bmng_bathy_21600.jpg').convert('RGB'))[2700:6300,1800:12600])
    B=np.load(c0,mmap_mode='r'); o=np.zeros((LH,LW,3),np.uint8); g=np.ones(3)
    if k>9: p9=np.load(f'{TMP}bm_gain.npy'); g=p9
    for i in range(2 if k==9 else 1):
        for a in range(0,LH,240):
            X,Y=grid(k,1,a,a+240); lo,la=xy2ll(X,Y); c=[(90-la)*60-.5-2700,(lo+180)*60-.5-1800]
            for q in range(3): o[a:a+240,:,q]=np.clip(map_coordinates(B[...,q],c,order=1,mode='nearest',output=np.float32)*g[q],0,255)
        if k==9 and i==0: w=np.load(f'{TMP}weld_L8.npy')[::16,::16].reshape(-1,3).astype(float); m=o[LH//4:LH*3//4:8,LW//4:LW*3//4:8].reshape(-1,3).astype(float); g=np.clip(np.median(w,0)/np.median(m,0),.5,1.8); print('gain',g); np.save(f'{TMP}bm_gain.npy',g)
    np.save(f,o); return o
def albedo(k):
    if k>=9: return bluemarble(k)
    if k>=7: return np.clip(np.load(f'{TMP}weld_L{k}.npy'),0,255).astype(np.uint8)
    a=np.load(f'{TMP}alb_L{k}.npy')
    if k<5: return a
    w=np.load(f'{TMP}weld_L{k}.npy')
    hole=(a.max(-1)<4); hole=uniform_filter(hole.astype(np.float32),41)>.02; ok=~hole
    for c in range(3): q=w[...,c].astype(np.float32); v=a[...,c][ok]; a[...,c][hole]=np.clip((q[hole]-q[ok].mean())/q[ok].std()*v.std()*.9+v.mean(),0,255)
    return a
AMB0=AMB=np.array([1.02,.93,.84],np.float32)*float(os.environ.get('AMB','2.3e-4')); ALB=np.array([.92,.92,.90],np.float32); DIRECT=.55
def bake(k,save=True):
    t0=time.time(); p=px(k); A8=albedo(k); L=np.load(TMP+'lamps.npy'); L=L[(abs(L[:,0])<LW/2*p+90)&(abs(L[:,1])<LH/2*p+90)]; print('L',k,'lamps',len(L),flush=True); D=None
    if k<4:
        H,B,tr_=heights(k,A8); A8=night_ground(A8,tr_,p); E=np.zeros((LH,LW,3),np.float32); pools(E,H,tr_,L[np.argsort(-L[:,1])],p,k<3); print('  pools %.0f s'%(time.time()-t0),flush=True)
        gl=np.stack([gaussian_filter((E[::4,::4,c]*TAB[A8[::4,::4,c]]),22/p/4) for c in range(3)],-1).astype(np.float32); ao=1-.55*np.clip(gaussian_filter(H,3./p)-H,0,5)/5; roof=B&(H>2.5); del H,tr_     # light bounced between walls, ground and air
        S_=None
        if p<=2:                     # a few swimming pools are lit from inside
            r,g,b_=[A8[...,c].astype(np.int16) for c in range(3)]; m=(b_*100>r*128)&(g*100>r*122)&(g>95)&~B; del r,g,b_; m=binary_opening(m,iterations=2 if p<.6 else 1); lb,n=label(m)
            if n: on=np.random.default_rng(3).random(n+1)<.055; on[0]=False; S_=gaussian_filter(on[lb].astype(np.float32),.5/p)
            del lb,m
    else:
        A8=night_ground(A8,None,p) if k<7 else A8; E=np.zeros((LH,LW,3),np.float32); spread(E,L[:,0],L[:,1],L[:,3:6].astype(np.float32),np.where(L[:,6]==4,3.,np.maximum(L[:,2]*1.0,3.)).astype(np.float32),p); ao=None; S_=None
        if k>=5:
            R=np.load(f'{TMP}region_L{k}.npy',mmap_mode='r'); D=np.zeros_like(E)
            if k>=10: spread(D,L[:,0],L[:,1],(L[:,3:6]*np.clip(L[:,8 if L.shape[1]>8 else 7],0,None)[:,None]).astype(np.float32),np.full(len(L),2.,np.float32),p)
    out=np.lib.format.open_memmap(f'{DATA}night_L{k}.npy' if save else f'{TMP}try_L{k}.npy',mode='w+',dtype=np.float16,shape=(LH,LW,3)); prev=np.load(f'{DATA}night_L{k-1}.npy',mmap_mode='r') if k and os.path.exists(f'{DATA}night_L{k-1}.npy') else None
    y0,x0=LH//4,LW//4; yy=np.minimum(np.arange(LH//2),np.arange(LH//2)[::-1])[:,None]; xx=np.minimum(np.arange(LW//2),np.arange(LW//2)[::-1])[None]; W=np.minimum(1,np.minimum(yy,xx)/60.)[...,None].astype(np.float32); ra=[];st=240
    def synth(r):
        s=slice(r,r+st); al=TAB[A8[s,:,:3]]*ALB
        if k<4:
            g4=np.repeat(np.repeat(gl[r//4:(r+st)//4],4,0),4,1); g4=g4*np.where(roof[s],.55,1.)[...,None]; I=al*(E[s]+g4*1.1+AMB*ao[s][...,None]); l_=I.mean(-1,keepdims=True); I=l_+(I-l_)*np.clip(.35+.65*l_/(l_+6e-4),0,1)   # colour fades where there is little light
            if S_ is not None: I+=S_[s][...,None]*np.array([.0009,.0034,.0040],np.float32)
            return I,0
        e=E[s]*.92
        if k>=5:
            am=AMB
            if k>=9: yy_=(LH/2-np.arange(r,r+st)-.5)*p; xx_=(np.arange(LW)+.5-LW/2)*p; q_=np.clip((np.hypot(xx_[None],yy_[:,None])-260e3)/420e3,0,1); am=AMB*((1-q_*q_*(3-2*q_))*np.where(al[...,2]>al[...,0]*1.3,.3,1.))[...,None].astype(np.float32)   # far out the globe brings its own starlight
            t_=min(1,max(0,(k-5)/3))*.7; ab=al*(1-t_)+(al.mean(-1,keepdims=True)*.5+.075)*t_       # lamps stand over streets and roofs, which are gray, not over the forest around them
            return ab*(e+R[s]*.92*RSH)+DIRECT*(D[s]+R[s]*RDIR),(al*.25+al.mean(-1,keepdims=True)*.75)*am
        return al*e,(al*.35+al.mean(-1,keepdims=True)*.65)*AMB
    fit=np.ones(3,np.float32); global AMB; AMB=AMB0*[1,1,.9,.7,.24,.24,.24,.24,.24,.24,.24,.24,.24][k]   # starlight on open ground, less as the exposure opens up
    if k>=4:                          # open ground keeps one brightness from level to level, so no frame edge shows around the finer maps
        f_=lambda j:f'{TMP}amb_L{j}.npy'; q=TAB[A8[::8,::8,:3]]*ALB*(AMB0*.24); med=lambda x:float(np.median(x.reshape(-1,3).mean(1))); g_=1. if k==4 else float(np.load(f_(k-1)))/med(q[LH//32:LH*3//32,LW//32:LW*3//32]); np.save(f_(k),g_*med(q)); AMB=AMB*np.float32(g_); print('   open ground gain %.2f'%g_)
    if prev is not None and k>=4:     # a coarser level keeps the brightness of the finer one inside it
        z=[]
        cut=lambda q:q[:,LW//4:LW*3//4].mean((0,1))
        for r in range(LH//4,LH*3//4,st*2): a_=r-LH//4; q1,q2=synth(r); z.append((cut(q1),cut(q2),np.asarray(prev[2*a_:2*(a_+st):3,::3],np.float32).mean((0,1))/256))
        z=np.array(z).mean(0); fit=np.clip((z[2]-z[1])/z[0],.4,2.2).astype(np.float32); print('   fit',fit)
    for r in range(0,LH,st):
        s=slice(r,r+st); I,I2=synth(r); I=I*fit+I2
        if prev is not None and r+st>y0 and r<y0+LH//2:
            a_,b_=max(r,y0),min(r+st,y0+LH//2); q=np.asarray(prev[2*(a_-y0):2*(b_-y0)],np.float32).reshape(b_-a_,2,LW//2,2,3).mean((1,3))/256; w=W[a_-y0:b_-y0]; z=I[a_-r:b_-r,x0:x0+LW//2]; ra.append((z.mean((0,1)),q.mean((0,1)))); I[a_-r:b_-r,x0:x0+LW//2]=z*(1-w)+q*w
        out[s]=(I*256).astype(np.float16)
    if ra: z=np.array(ra).mean(0); print('   this level / finer level',z[0]/z[1])
    print('L',k,'%.0f s'%(time.time()-t0),'pct',np.percentile(np.asarray(out[::7,::7,1],np.float32),[1,25,50,75,95,99,99.9]),flush=True); out.flush()
RSH,RDIR=.85,.16       # outside the valley: share of the light that lands on the ground, share seen directly from above
if __name__=='__main__':
    for k in range(int(sys.argv[1]),int(sys.argv[2])+1): bake(k)
