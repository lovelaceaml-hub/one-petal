"""The Milky Way from above. There is no photograph of it, so the picture is made from real photographs of Messier 83, a barred spiral of the same kind: the ESO wide field picture (CC BY 4.0) for light and colour, the Hubble mosaic (CC BY 4.0) for the fine detail.
The picture is turned and pressed together a little so that its arms lie as well as they can on the arms measured in our own Galaxy (Reid and others 2019), and its light is raised gently along those arms and along the long bar (28 degrees, 4.6 thousand parsecs half length). It is not wound up: that draws every cluster out into a thread.
The neighbourhood of the Sun, 6 thousand parsecs, takes its star clouds and dust from the Hubble mosaic of Messier 33 (CC BY 4.0), the sharpest picture of a spiral disc there is.
Writes data/mw.f16 (8192 x 8192 x 3 half float, 40 thousand parsecs wide, with smaller copies), data/mwstars.f32 (x y z light r g b) and data/mwsun.u8 (light over its own 600 parsec mean, root coded)"""
import os; os.environ['OPENCV_IO_MAX_IMAGE_PIXELS']='2000000000'
import cv2,numpy as np,sys,time; from geo import *; from scipy.ndimage import gaussian_filter
G=DL+'gal/'; WK,N=40.,8192; CX,CY=1945.,1950.; cv2.setNumThreads(int(os.environ.get('NT','2')))
def light(a): a=a[...,::-1].astype(np.float32)/255; a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); return -np.log(1-a*.955)
def blur(a,s): return np.stack([gaussian_filter(a[...,c],s) for c in range(a.shape[-1])],-1)
def heal(im,used,x,y,q,cen,rng):
    """covers a round spot with picture taken from beside it, at the same distance from the middle of the galaxy, with a soft edge"""
    H,W=im.shape[:2]; big=q>16*max(1,im.shape[1]/9000); q=q*1.5+6 if big else q; w=int(q)+4; x,y=int(round(x)),int(round(y))
    if x-w<0 or y-w<0 or x+w>=W or y+w>=H: return
    dx,dy=x-cen[0],y-cen[1]; l=np.hypot(dx,dy)+1e-6; tx,ty=-dy/l,dx/l; best=None
    for k in (2.3,-2.3,3.2,-3.2,4.4,-4.4):
        u,v=int(x+tx*(k*q+4*np.sign(k))),int(y+ty*(k*q+4*np.sign(k)))
        if u-w<0 or v-w<0 or u+w>=W or v+w>=H: continue
        c=used[v-w:v+w+1:2,u-w:u+w+1:2].mean()+abs(k)*.002
        if best is None or c<best[0]: best=(c,u,v)
    if best is None: return
    _,u,v=best
    if big:       # a large patch takes its slow light from its rim, so no disc is left behind
        P=im[v-w:v+w+1,u-w:u+w+1].copy(); y0,y1,x0,x1=max(0,y-w-3),min(H,y+w+4),max(0,x-w-3),min(W,x+w+4); dst=im[y0:y1,x0:x1].copy(); mk=np.zeros(P.shape[:2],np.uint8); cv2.circle(mk,(w,w),int(q),255,-1); im[y0:y1,x0:x1]=cv2.seamlessClone(P,dst,mk,(x-x0,y-y0),cv2.NORMAL_CLONE); return
    yy,xx=np.mgrid[-w:w+1,-w:w+1]; al=np.clip((q+2.5-np.hypot(xx,yy))/3.5,0,1)[...,None]; src=im[v-w:v+w+1,u-w:u+w+1].astype(np.float32); d=im[y-w:y+w+1,x-w:x+w+1]
    ring=(np.hypot(xx,yy)>q+1); off=np.clip(np.median(d[ring],0)-np.median(src[ring],0),-25,25); d[:]=np.clip(d*(1-al)+(src+off)*al,0,255).astype(np.uint8)
BRIGHT=((1252,1743,34),(2566,2384,40))       # two stars of our own Galaxy in front of Messier 83, in the wide field
def unstar(im,cen,scale,wide):
    """im: 8 bit BGR, changed in place. Foreground stars are near white, round and far brighter than a wide median"""
    H,W=im.shape[:2]; rng=np.random.default_rng(1); big=[]
    for turn in range(2):
        L=im.min(-1); X=im.max(-1); med=cv2.medianBlur(L,int(31*scale)|1).astype(np.int16)
        if wide: lo=cv2.resize(cv2.medianBlur(cv2.resize(L,(W//6,H//6),interpolation=cv2.INTER_AREA),41),(W,H),interpolation=cv2.INTER_LINEAR).astype(np.int16)
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); r=np.hypot(xx-cen[0],yy-cen[1])/scale; del yy,xx
        if wide: med=np.where(r>1000,lo,med); d=L.astype(np.int16)-med; c=np.where(r<430,False,np.where(r<1150,(d>70)&(X>247)&(L>150),d>24))
        else: d=L.astype(np.int16)-med; c=(r>330)&(d>95)&(X>250)&(L>175)
        c=(c*255).astype(np.uint8); n,lab,st,ce=cv2.connectedComponentsWithStats(c); o=np.argsort(-st[:,4]); k=0
        for i in o:
            if i==0: continue
            ar=st[i,4]/scale**2; x,y=ce[i]; w,h=st[i,2],st[i,3]; ri=r[int(y),int(x)]
            if ri<1150 and (ar<(5 if wide else 3.2) or max(w,h)>1.9*min(w,h) or st[i,4]<.5*w*h or ar>900): continue
            q=(3.6+.95*np.sqrt(ar))*scale if wide else (3.4+1.5*np.sqrt(ar))*scale; q=min(q,130*scale)
            heal(im,c,x,y,q*(1.25 if ar>300 else 1),cen,rng); k+=1
            if wide and ri>880 and ar>90 and turn==0: big.append((x,y,q))
            if ar>140:
                for e in np.arange(q,q*(3.6 if ar>600 else 2.4),5*scale):
                    for ax,ay in ((1,0),(-1,0),(0,1),(0,-1)): heal(im,c,x+ax*e,y+ay*e,6*scale,cen,rng)
        print('stars covered',k,'of',n,flush=True)
    if big: level(im,big,cen)
    return im
def level(im,big,cen):
    """big foreground stars leave a glow far beyond their own disc. The light there comes from well outside the glow, the fine detail from clean disc at the same distance from the centre"""
    H,W=im.shape[:2]; h,w=H//4,W//4; hole=np.zeros((h,w),np.float32); m=np.zeros((h,w),np.float32); sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
    for x,y,q in big:
        e=int(q*4.4/4)+6; x,y=x/4,y/4; a,b=max(0,int(y)-e),min(h,int(y)+e); c,d=max(0,int(x)-e),min(w,int(x)+e)
        if a>=b or c>=d: continue
        yy,xx=np.mgrid[a:b,c:d].astype(np.float32); u,v=np.abs(xx-x)*4,np.abs(yy-y)*4; r=np.hypot(u,v)/q; ray=np.minimum(u,v); ln=np.maximum(u,v)/q
        hole[a:b,c:d]=np.maximum(hole[a:b,c:d],np.maximum(sm((2.25-r)/.2),sm((18-ray)/6)*sm((4.2-ln)/.3))); m[a:b,c:d]=np.maximum(m[a:b,c:d],np.maximum(sm((2.15-r)/.75),sm((15-ray)/8)*sm((4.1-ln)/.6)))
    s4=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32); K=1-hole; est=None
    for sg in(70,30,13):
        k=cv2.GaussianBlur(K,(0,0),sg)[...,None]; v=cv2.GaussianBlur(s4*K[...,None],(0,0),sg)/np.maximum(k,1e-4); est=v if est is None else est+(v-est)*sm((k-.06)/.34)
    low=cv2.GaussianBlur(s4,(0,0),5); up=lambda a_:cv2.resize(a_,(W,H),interpolation=cv2.INTER_LINEAR); hp=im.astype(np.float32)-up(low); don=np.zeros_like(hp); g=np.zeros((H,W),np.float32); clean=up(np.maximum(hole,cv2.dilate(m,None)))<.02
    for t in(7,-7,13,-13,21,-21,34,-34,55,-55,90):
        R=cv2.getRotationMatrix2D((float(cen[0]),float(cen[1])),t,1); ok=(cv2.warpAffine(clean.astype(np.uint8),R,(W,H))>0)&(g<1); don[ok]=cv2.warpAffine(hp,R,(W,H),flags=cv2.INTER_LINEAR)[ok]*1.25; g[ok]=1
    mm=up(m)[...,None]; o=im*(1-mm)+(up(est)+don)*mm; np.clip(o+.5,0,255,out=o); im[:]=o.astype(np.uint8); print('glow of',len(big),'big stars levelled',flush=True)
def cover(im,cen,M_=None):
    for x,y,q in BRIGHT:
        k=1.
        if M_ is not None: x,y=M_@np.array([x,y,1.]); k=np.sqrt(abs(np.linalg.det(M_[:,:2]))); q*=k
        w=int(q); g=im[int(y)-w:int(y)+w,int(x)-w:int(x)+w].min(-1).astype(np.float32); g=np.maximum(g-200,0); 
        if g.sum()>0: yy,xx=np.mgrid[0:g.shape[0],0:g.shape[1]]; x,y=int(x)-w+(g*xx).sum()/g.sum(),int(y)-w+(g*yy).sum()/g.sum()
        heal(im,ZERO(im),x,y,q,cen,None)
        for e in np.arange(q,q*2.6,8*k):
            for ax,ay in((1,0),(-1,0),(0,1),(0,-1)): heal(im,ZERO(im),x+ax*e,y+ay*e,7*k,cen,None)
_Z={}
def ZERO(im):
    if im.shape[:2] not in _Z: _Z[im.shape[:2]]=np.zeros(im.shape[:2],np.uint8)
    return _Z[im.shape[:2]]
def ss(x,a,b_): t=np.clip((x-a)/(b_-a),0,1); return t*t*(3-2*t)
# Reid and others 2019, table 2: azimuth and radius of the kink, pitch before and after it, width
ARM=dict(norma=(18,4.46,-1.,19.5,.14),scutum=(23,4.91,14.1,12.1,.23),sagittarius=(24,6.04,17.1,1.0,.27),local=(9,8.26,11.4,11.4,.31),perseus=(40,8.87,10.3,8.7,.35),outer=(18,12.24,3.,9.4,.65))
def armbeta(k,R):
    """azimuth (radians, from the Sun, growing with the turning of the Galaxy) of an arm at radius R"""
    bk,Rk,a,b_,_=ARM[k]; l=np.log(np.maximum(R,.1)/Rk); return np.radians(bk)-np.where(l>0,l/np.tan(np.radians(a if a>2 else 11.)),l/np.tan(np.radians(b_ if b_>2 else 11.)))
INC,PA=np.radians(24.),np.radians(45.)
def plane2eso(x,y):
    """Messier 83 is seen 24 degrees from face on; undo that"""
    ax,ay=-np.sin(PA),np.cos(PA); u=x*ax+y*ay; v=-x*ay+y*ax; v=v*np.cos(INC); return CX+u*ax-v*ay,CY-(u*ay+v*ax)
ORDER=(('scutum',1.05),('perseus',.95),('sagittarius',.50),('norma',.38),('outer',.60),('local',.42))
def arms(R,be):
    f=np.zeros_like(R)
    for n,g in ORDER:
        d=(be-armbeta(n,R)+np.pi)%(2*np.pi)-np.pi; wd=ARM[n][4]*(1.25+.02*R); f+=g*np.exp(-.5*(d*R*np.sin(np.radians(12.))/wd)**2)*ss(R,3.4,4.6)*(1-ss(R,13.5,18.)*.8)*(np.exp(-.5*(((be+np.pi)%(2*np.pi)-np.pi)*R/3.2)**2) if n=='local' else 1)
    return f
BAR=np.pi-np.radians(28.); Rq=np.linspace(0,30,3001)
def lay(p):
    """how a radius here (thousand parsecs) goes to a radius in the picture (pixels) and by how much the picture is turned there. Beyond the bar the radius is only pressed together by a power and the turning grows slowly, so nothing in the picture is drawn out by more than about 1.7 to 1"""
    g,s_,off,r15=p; rb=r15*(4.6/15.)**g; R=np.maximum(Rq,1e-3); x=R/4.6; rs=np.where(R<4.6,rb*x*(1+(1-g)*(1-x)),r15*(R/15.)**g); rs=gaussian_filter(np.r_[-rs[:0:-1],rs],25,mode='nearest')[len(rs)-1:]; D=gaussian_filter(np.where(R>4.6,off+s_*np.log(R/4.6),off),45,mode='nearest'); return rs,D
def fit(E):
    """finds the best place for the picture: its light against the arms measured in our Galaxy, 4.5 to 14 thousand parsecs"""
    from scipy.ndimage import map_coordinates
    r=np.arange(60,1500,6.); a=np.arange(720)/720*2*np.pi; Q,A=np.meshgrid(r,a,indexing='ij'); X,Y=plane2eso(Q*np.cos(A),Q*np.sin(A)); L=gaussian_filter(E.mean(-1),11); v=np.log(cv2.remap(L,X.astype(np.float32),Y.astype(np.float32),cv2.INTER_LINEAR)+.006); v-=v.mean(1,keepdims=True); v/=v.std(1,keepdims=True)+.15; v=np.c_[v,v[:,:1]]
    i=r.searchsorted(150); j=r.searchsorted(270); c=np.fft.fft(v[i:j,:720],axis=1)[:,2].sum(); bar83=-np.angle(c)/2
    R=np.arange(4.5,14.,.12); al=np.arange(0,720,3)/720*2*np.pi; RR,AA=np.meshgrid(R,al,indexing='ij'); f=arms(RR,np.pi-AA); f-=f.mean(1,keepdims=True); f/=f.std(); wt=np.sqrt(RR); best=None
    for g in(1.0,1.1,1.2,1.3,1.4):
        for s_ in(0.,-.15,-.3,-.45):
            for r15 in(980,1060,1140,1220):
                for h in(0,np.pi):
                    for e in np.radians((-24,-16,-8,0,8,16,24)):
                        p=(g,s_,bar83-BAR+h+e,r15); rs,D=lay(p); src=(AA+np.interp(RR,Rq,D))%(2*np.pi)/(2*np.pi)*720; o=map_coordinates(v,[(np.interp(RR,Rq,rs)-60)/6,src],order=1,mode='nearest'); q=(o*f*wt).mean()/np.sqrt((o*o*wt).mean()*(f*f*wt).mean())-.10*abs(s_)-.06*(g-1)-.05*(e/np.radians(24))**2
                        if best is None or q>best[0]: best=(q,p,(o*f*wt).mean()/np.sqrt((o*o*wt).mean()*(f*f*wt).mean()),np.degrees(e))
    print('bar of Messier 83 at %.0f degrees'%np.degrees(bar83),'power %.2f shear %.2f turn %.2f r15 %.0f'%best[1],'agreement with the measured arms %.2f'%best[2],'bar off by %.0f'%best[3],flush=True); return best[1]
if __name__=='__main__':
    t0=time.time(); A=cv2.imread(G+'eso0825a.jpg'); unstar(A,(CX,CY),1.,True); cover(A,(CX,CY)); E=light(A); del A; print('wide field',E.shape,'%.0f s'%(time.time()-t0),flush=True)
    yy,xx=np.mgrid[0:4000,0:4000].astype(np.float32); rr=np.hypot(yy-CY,xx-CX); sky=np.median(E[(rr>1450)&(rr<1680)],0); del yy,xx,rr; E=np.maximum(E-sky*1.02,0); print('sky',sky); RS,D=lay(fit(E)); LS=17.; LE=blur(E,LS)+6e-4
    T=np.load(TMP+'M83.npy'); B=cv2.imread(G+'heic1403a_full.jpg',cv2.IMREAD_REDUCED_COLOR_2); T2=T.copy(); T2[:,:2]*=2; inv=cv2.invertAffineTransform(T2); c=inv@np.array([CX,CY,1]); unstar(B,(c[0],c[1]),3.35,False); cover(B,(c[0],c[1]),inv); Bl=light(B); del B; h,w=Bl.shape[:2]; sc=np.sqrt(abs(np.linalg.det(inv[:,:2]))); LH_=cv2.resize(blur(cv2.resize(Bl,(w//4,h//4),interpolation=cv2.INTER_AREA),LS*sc/4),(w,h),interpolation=cv2.INTER_LINEAR)+2e-3; Bl/=LH_; del LH_; print('Hubble detail %.0f s'%(time.time()-t0),'pixels for one of the wide field',sc,flush=True)
    O=np.empty((N,N,3),np.float32); k=WK/N; rng=np.random.default_rng(4); bar=BAR
    for r0 in range(0,N,512):
        x=(np.arange(N)+.5-N/2)*k; y=-(np.arange(r0,r0+512)+.5-N/2)*k; x,y=np.meshgrid(x,y); R=np.hypot(x,y); al=np.arctan2(y,x); as_=al+np.interp(R,Rq,D); rs=np.interp(R,Rq,RS); X,Y=plane2eso(rs*np.cos(as_),rs*np.sin(as_)); X,Y=X.astype(np.float32),Y.astype(np.float32); m=lambda a,X=X,Y=Y,f=cv2.INTER_CUBIC:cv2.remap(a,X,Y,f,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0))
        le=m(LE,f=cv2.INTER_LINEAR); e=np.maximum(m(E),0)/np.maximum(le,6e-4); u=(inv[0,0]*X+inv[0,1]*Y+inv[0,2]).astype(np.float32); v=(inv[1,0]*X+inv[1,1]*Y+inv[1,2]).astype(np.float32); hd=np.maximum(cv2.remap(Bl,u,v,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0); ed=np.minimum(np.minimum(u,w-u),np.minimum(v,h-v))/sc; a=ss(ed,8,190)[...,None]       # the hand over is 180 wide field pixels, 2 thousand parsecs, and touches only the fine detail: light and colour have one source
        o=le*np.exp((1-a)*np.log(e+.02)+a*np.log(.12*hd.mean(-1,keepdims=True)+.88*hd+.02)); del e,hd
        f=arms(R,np.pi-al)
        lo=le.mean(-1); m_=o.mean(-1,keepdims=True); o=m_+(o-m_)*np.array([.62,.80,.80]); o*=(.78+.62*f)[...,None]; blue=np.clip(f,0,1)[...,None]*ss(R,3,5)[...,None]; o*=1+blue*np.array([-.05,.0,.10])
        bx=x*np.cos(bar)+y*np.sin(bar); by=-x*np.sin(bar)+y*np.cos(bar); q=((np.abs(bx)/4.6)**2.6+(np.abs(by)/1.05)**2.6)**(1/2.6); tx=np.clip(o.mean(-1)/(gaussian_filter(o.mean(-1),26)+2e-3),.3,1.8); g=.40*np.exp(-1.15*q**1.7)+.75*np.exp(-R/.42); o=o*(1-.30*ss(1.4-q,0,.8))[...,None]+(g*(.40+.60*tx))[...,None]*np.array([1.,.79,.52])
        o*=(lo**1.4/(lo**1.4+(.0035+.012*ss(R,12,19))**1.4)*(1-ss(R,17.2,19.6)))[...,None]; O[r0:r0+512]=o      # the disc ends where its own light ends, unevenly, not on a circle
    print('map %.0f s'%(time.time()-t0),'pct',np.percentile(O[::9,::9],[50,90,99,99.9],axis=(0,1)),flush=True); del Bl
    with open(DATA+'mw.f16','wb') as f:
        a=O
        while a.shape[0]>=64: f.write(a.astype(np.float16).tobytes()); a=.25*(a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])
    # single stars and clusters follow the light, the blue ones the arms
    p=O[::4,::4]; L=p.mean(-1); hp=np.clip(p[...,2]-gaussian_filter(p[...,2],9),0,None); n=2500000; cd=np.cumsum((np.clip(L-.004,0,None)**.75*.6+hp*5).ravel()); i=np.searchsorted(cd,rng.random(n)*cd[-1]); y,x=np.divmod(i,N//4); X=(x+rng.random(n)-N/8)*k*4; Y=-(y+rng.random(n)-N/8)*k*4; R=np.hypot(X,Y); blue=np.clip((p[y,x,2]/(p[y,x,0]+1e-3)-.75)*1.3+rng.normal(size=n)*.28,0,1); z=rng.normal(size=n)*(.09+.35*np.exp(-R/1.3)); l=np.minimum((rng.random(n)+3e-6)**-.85*.02,9.); col=np.where(blue[:,None]>.5,np.array([.72,.86,1.22]),np.where(rng.random((n,1))<.35,np.array([1.3,.80,.48]),np.array([1.12,1.,.82]))); o=np.argsort(-l); np.c_[X,Y,z,l,col].astype(np.float32)[o].tofile(DATA+'mwstars.f32')
    cv2.imwrite(TMP+'mw_q.png',(255*np.clip((1-np.exp(-O[::6,::6,::-1]*1.4)),0,1)**(1/2.2)).astype(np.uint8)); del O; print('done %.0f s'%(time.time()-t0),flush=True)
