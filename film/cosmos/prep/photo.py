"""Las Vegas at night as an astronaut saw it: NASA photograph ISS066-E-106933, January 2022 (public domain), laid exactly over the lamp map.
It gives every quarter its true lamp colour and brightness. The camera shook during the exposure, so the shake is measured on single lamps and taken out first.
Writes t/photo_L5.npy: linear light on the grid of level 5 (8 m), fourth channel 1 where the picture reaches."""
import sys,os,numpy as np,cv2; from geo import *; from scipy.ndimage import gaussian_filter
F=DL+'iss/ISS066-E-106933.jpg'; p=px(5)
def lampmap(s=40.):
    L=np.load(TMP+'lamps.npy'); L=L[(abs(L[:,0])<LW/2*p-9)&(abs(L[:,1])<LH/2*p-9)]; u=np.floor(L[:,0]/p+LW/2).astype(int); v=np.floor(LH/2-L[:,1]/p).astype(int); E=np.stack([np.bincount(v*LW+u,L[:,3+c],LW*LH).reshape(LH,LW)/p/p for c in range(3)],-1).astype(np.float32); return cv2.GaussianBlur(E,(0,0),s/p) if s else E
def shake():
    """the shape the shaking camera drew with every single lamp, from the lamps that stand alone in the dark"""
    from scipy.ndimage import maximum_filter; a=cv2.imread(F)[...,::-1]; g=((a.astype(np.float32)/255)**2.2).mean(-1); s=cv2.GaussianBlur(g,(0,0),4); n=20; y,x=np.nonzero((s==maximum_filter(s,25))&(s>.015)); H,W=g.shape; P=[]
    for r,c in zip(y,x):
        if r<n+6 or c<n+6 or r>H-n-7 or c>W-n-7: continue
        q=g[r-n:r+n+1,c-n:c+n+1]; ring=np.r_[q[:4].ravel(),q[-4:].ravel(),q[:,:4].ravel(),q[:,-4:].ravel()]
        if ring.mean()<=.05*q.max() and .25<q.max()<.97: q=q-np.median(ring); P.append(q/q.sum())
    m=np.median(np.stack(P),0)
    for it in range(6):
        o=[]
        for q in P: z=np.pad(q,6).astype(np.float32); cc=cv2.matchTemplate(z,m.astype(np.float32),cv2.TM_CCOEFF_NORMED); j,i=np.unravel_index(cc.argmax(),cc.shape); o.append((cc.max(),z[j:j+2*n+1,i:i+2*n+1]))
        o.sort(key=lambda t:-t[0]); m=np.clip(np.median(np.stack([z for v,z in o[:max(12,int(len(o)*.55))]]),0),0,None); m/=m.sum()
    m[m<m.max()*.03]=0; print('lamps used for the shake',len(P)); return (m/m.sum()).astype(np.float32)
def sharp(N=24):
    """takes the shake out of the picture (Richardson and Lucy's method, on linear light, held back where only noise is left)"""
    from scipy import fft; a=cv2.imread(F)[...,::-1]; lin=((a.astype(np.float32)/255)**2.2); k=shake(); n=k.shape[0]//2; H,W=lin.shape[:2]; h2,w2=fft.next_fast_len(H+64,True),fft.next_fast_len(W+64,True); K=np.zeros((h2,w2),np.float32); K[:2*n+1,:2*n+1]=k; FK=fft.rfft2(np.roll(K,(-n,-n),(0,1)),workers=2); C=lambda x,f:fft.irfft2(fft.rfft2(x,workers=2)*f,(h2,w2),workers=2); o=np.zeros_like(lin)
    for c in range(3):
        d=cv2.copyMakeBorder(lin[...,c],0,h2-H,0,w2-W,cv2.BORDER_REFLECT)+.002; sat=d>.93; u=cv2.GaussianBlur(d,(0,0),2.)
        for i in range(N):
            b=np.maximum(C(u,FK),1e-4); r=d/b; r=np.where(sat&(r<1),1,r); r=np.where(np.abs(d-b)<.0025+.03*np.sqrt(b*.02),1+(r-1)*.35,r); u=np.clip(u*C(r.astype(np.float32),np.conj(FK)),1e-5,30).astype(np.float32)          # where the picture burnt out only a lower limit is known
            if i%4==3: gx=np.diff(u,axis=1,append=u[:,-1:]); gy=np.diff(u,axis=0,append=u[-1:]); m=np.sqrt(gx*gx+gy*gy+1e-6)+.02*u; u=u/(1-np.clip(.006*(gx/m-np.roll(gx/m,1,1)+gy/m-np.roll(gy/m,1,0)),-.3,.3))
        o[...,c]=u[:H,:W]-.002
    np.save(TMP+'photo_sharp.npy',np.clip(o,0,None).astype(np.float16)); print('shake removed',flush=True)
def register():
    a=cv2.imread(F)[...,::-1]; h,w=a.shape[:2]; g=(a.astype(np.float32).mean(-1)/255)**2.2; g=cv2.GaussianBlur(g,(0,0),2.2); E=lampmap(18.).mean(-1); A=np.log(E+np.percentile(E[E>1e-6],50)).astype(np.float32); B=np.log(g+.012).astype(np.float32); hp=lambda q,s1,s2:cv2.GaussianBlur(q,(0,0),s1)-cv2.GaussianBlur(q,(0,0),s2)
    R=np.array([(2570,1290),(2655,1450),(2414,914),(1870,490)],np.float32); P=np.array([(2865,2100),(3045,2391),(2586,1380),(1500,585)],np.float32); m=(R-[1920,1080])*(55722./3840)/p+[LW/2,LH/2]; H=np.vstack([cv2.estimateAffinePartial2D(m.astype(np.float32),P)[0],[0,0,1]]); inv=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR; dU=dV=None
    def grid_():
        x,y=np.meshgrid(np.arange(LW,dtype=np.float32),np.arange(LH,dtype=np.float32)); z=H[2,0]*x+H[2,1]*y+H[2,2]; return ((H[0,0]*x+H[0,1]*y+H[0,2])/z).astype(np.float32),((H[1,0]*x+H[1,1]*y+H[1,2])/z).astype(np.float32)
    for it,(n,step,s1,s2,tol,sr) in enumerate(((700,350,4,30,12,90),(560,280,3,22,8,45),(420,210,2,16,6,24),(320,160,1.5,12,4,14),(260,130,1.2,10,3,9),(220,110,1.2,10,2.5,7))):
        U,V=grid_(); W=cv2.remap(B,U,V,cv2.INTER_LINEAR,borderValue=-99.); bad=(W<-90).astype(np.float32); W[bad>0]=float(np.median(B)); x0,y0=hp(A,s1,s2),hp(W,s1,s2); T=[]
        for r in range(sr,LH-n-sr+1,step):
            for k in range(sr,LW-n-sr+1,step):
                x=x0[r:r+n,k:k+n]; y=y0[r-sr:r+n+sr,k-sr:k+n+sr]
                if bad[r:r+n,k:k+n].mean()>.05 or x.std()<.10: continue
                c=cv2.matchTemplate(np.clip(y,-1,1.2),np.clip(x,-1,1.2),cv2.TM_CCOEFF_NORMED); j,i=np.unravel_index(c.argmax(),c.shape)
                if c[j,i]<.12 or min(i,j)<1 or max(i,j)>=2*sr: continue
                sx=.5*(c[j,i+1]-c[j,i-1])/(2*c[j,i]-c[j,i+1]-c[j,i-1]); sy=.5*(c[j+1,i]-c[j-1,i])/(2*c[j,i]-c[j+1,i]-c[j-1,i]); T.append((k+n/2,r+n/2,i-sr+sx,j-sr+sy,c[j,i]))
        T=np.array(T); T=T[T[:,4]>np.percentile(T[:,4],25)]; q=T[:,:2]+T[:,2:4]; t=cv2.perspectiveTransform(q[None].astype(np.float32),H)[0]; H,ok=cv2.findHomography(T[:,:2].astype(np.float32),t,cv2.RANSAC,tol,maxIters=20000); ok=ok.ravel()>0; e=np.hypot(*(cv2.perspectiveTransform(T[:,:2][None].astype(np.float32),H)[0]-t).T); print('pass',it,'match %.2f'%np.median(T[:,4]),'blocks',len(T),'agree',ok.sum(),'shift %.1f cells'%np.median(np.hypot(T[:,2],T[:,3])),'left over %.2f photo pixels'%np.median(e[ok]),flush=True)
    U,V=grid_(); lin=cv2.GaussianBlur(np.load(TMP+'photo_sharp.npy').astype(np.float32),(0,0),.55); np.save(TMP+'photo_H.npy',H); o=np.zeros((LH,LW,4),np.float32); o[...,:3]=cv2.remap(lin,U,V,cv2.INTER_LINEAR); o[...,3]=np.clip(np.minimum(np.minimum(U,w-1-U),np.minimum(V,h-1-V))/60,0,1); o[...,:3]*=o[...,3:]>0; np.save(TMP+'photo_L5.npy',o.astype(np.float16)); W=cv2.remap(B,U,V,cv2.INTER_LINEAR); m=o[...,3]>.99; print('correlation of the two maps %.3f'%np.corrcoef(A[m][::7],W[m][::7])[0,1],H.round(5).tolist())
    s=np.s_[1700:2600,3900:5300]; v=np.stack([np.clip((x0[s]+.6)/1.8,0,1),np.clip((hp(W,1.2,12)[s]+.6)/1.8,0,1),np.clip((x0[s]+.6)/1.8,0,1)],-1); cv2.imwrite(TMP+'photo_check.png',(v[...,::-1]*255).astype(np.uint8))
def light():
    """the picture as light: 0 where it is black, 1.6 where it is nearly white, more where it burnt out"""
    o=np.load(TMP+'photo_L5.npy').astype(np.float32); v=np.clip(o[...,:3],0,1.6); g=np.maximum(v[...,0],v[...,1]); v[...,2]=np.minimum(v[...,2],g*1.30+np.clip(g-.35,0,1)*2+.004); z=-np.log(1-np.minimum(v,.86))+np.clip(v-.86,0,None)*4.; return z,o[...,3]
def keep(x,y): t=np.clip((np.maximum(np.abs(x)/1150,np.abs(y)/720)-1.02)/.9,0,1); return t*t*(3-2*t)     # 0 over the ground both parts of the film show, 1 away from it
def match():
    """gives each lamp outside the ground shared with the vegas part the colour and strength the picture has there. Beyond the picture's edge the quarters are continued by reflection, colour only"""
    f0=TMP+'lamps0.npy'
    if not os.path.exists(f0): np.save(f0,np.load(TMP+'lamps.npy'))
    L=np.load(f0); z,cov=light(); s_=60.; B=lambda a:cv2.GaussianBlur(a,(0,0),s_/p); m=cov>.99; z[~m]=0; w=np.maximum(B(m.astype(np.float32)),1e-3); zb=B(z)/w[...,None]; u=np.floor(L[:,0]/p+LW/2).astype(int); v=np.floor(LH/2-L[:,1]/p).astype(int); ins=(u>1)&(v>1)&(u<LW-2)&(v<LH-2); fix=np.isin(L[:,6],[4,7]); G=np.ones((len(L),3),np.float32)
    def dens(F): return np.stack([np.bincount(v[ins]*LW+u[ins],F[ins,c],LW*LH).reshape(LH,LW)/p/p for c in range(3)],-1).astype(np.float32)
    D=B(dens(L[:,3:6])); n=np.zeros((LH,LW),bool); n[LH//2-560:LH//2+560,LW//2-820:LW//2+820]=True; q=n&m&(D.mean(-1)>np.percentile(D[n].mean(-1),30)); a=float(D[q].mean()/zb[q].mean()); print('picture to flux %.3e'%a,'whole valley: lamps %.3f, picture %.3f'%(D[m].mean(),zb[m].mean()*a)); np.save(TMP+'photo_scale.npy',a)
    R=np.ones((LH,LW,3),np.float32)
    for it in range(4):
        D=B(dens(L[:,3:6]*G)); e=np.percentile(D[m].mean(-1),25)*.25; r=np.clip((zb*a+e*.2)/(D+e),.2,5.); r=np.where(m[...,None],r,1.); g=r[np.clip(v,0,LH-1),np.clip(u,0,LW-1)]; g[~ins|fix]=1; G=np.clip(G*g**.9,.04,14.); print('  round',it,'ratio of the two, 10 50 90 percent',np.percentile(((zb*a+e)/(D+e)).mean(-1)[m][::37],[10,50,90]).round(2),flush=True)
    # beyond the edge: reflect the colours
    j=np.nonzero(m.any(0))[0]; i=np.nonzero(m.any(1))[0]; x0,x1,y0,y1=j[0]+40,j[-1]-40,i[0]+60,i[-1]-60; rf=lambda t,lo,hi:np.where(t<lo,2*lo-t,np.where(t>hi,2*hi-t,t)); U,V=np.clip(rf(u,x0,x1),x0,x1),np.clip(rf(v,y0,y1),y0,y1); out=~((u>=x0)&(u<=x1)&(v>=y0)&(v<=y1)); hue=zb[V,U]+1e-3; hue/=hue.mean(1,keepdims=True); old=L[:,3:6]; fo=old.mean(1,keepdims=True); k=out&~fix; md=np.median(G[~out&~fix].mean(1)); G[k]=(hue*fo*md/np.maximum(old,1e-9))[k]; print('lamps beyond the picture',k.sum(),'their gain %.2f'%md)
    t=keep(L[:,0],L[:,1])[:,None]; N=L.copy(); N[:,3:6]=L[:,3:6]*(1+(G-1)*t); N[:,3:6]=np.clip(N[:,3:6],0,None); print('total flux before and after',L[:,3:6].sum(0).round(0),N[:,3:6].sum(0).round(0)); np.save(TMP+'lamps.npy',N.astype(np.float32))
    d=(np.hypot(N[:,0]+928,N[:,1]+86)<92)&(N[:,6]!=4); N[d,3:6]*=.05; print('dimmed round one plaza',d.sum())          # its lit paths would draw a sign on the ground
    N[:,3:6]*=hushat(N[:,0],N[:,1])[:,None]
    f=DATA+'lamps.npy'; f1=TMP+'lamps0_seen.npy'         # the renderer's own list: the lamps that can be seen from above, each with all of its light
    if not os.path.exists(f1): np.save(f1,np.load(f))
    S=np.load(f1); i=np.nonzero((L[:,6]!=8)&(L[:,7]>0))[0]; assert len(i)==len(S) and np.allclose(S[:,0],L[i,0]); S[:,3:6]*=N[i,3:6]/np.maximum(L[i,3:6],1e-12); os.path.lexists(f) and os.remove(f); np.save(f,S.astype(np.float32)); q=(np.abs(S[:,0])<1150)&(np.abs(S[:,1])<720); print('unchanged round the church:',np.array_equal(S[q],np.load(f1)[q]),q.sum())
if __name__=='__main__':
    for n in sys.argv[1:] or ('sharp','register','match'): globals()[n]()
