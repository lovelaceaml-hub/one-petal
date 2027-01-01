"""Las Vegas and the land round it from high up: levels 5 to 11 of the map stack (8 m to 512 m a pixel). python wide_city.py 5 6 7 8 9 10 11
Over the city the light is the one the astronaut's camera saw (photo.py). Beyond its edge every lamp of the list throws its own light, brought to the same strength. Farther towns come from region.py.
The open desert has no lamps. It is seen by the sky and by the glow of the city, and both are shaped by the real mountains (relief.py)."""
import sys,os,time,numpy as np,cv2,numba as nb; from geo import *; import photo,relief; from bake import spread,albedo,TAB; from scipy.ndimage import gaussian_filter
nb.set_num_threads(2); G5=lambda a,s:cv2.GaussianBlur(a,(0,0),float(s)); T0=time.time(); say=lambda *a:print(*a,'%.0f s'%(time.time()-T0),flush=True)
def ground(k):
    """day colour in linear light, evened out: where two source pictures meet, their wide tones are brought to those of one picture of the whole Earth"""
    p=px(k); A=albedo(k)[...,:3]; a=TAB[A]; f=min(8,max(1,int(1600/p/6))) if k<9 else 0
    if k<9:
        X,Y=grid(k,16); lo,la=xy2ll(X,Y); B=np.load(TMP+'bm_part.npy',mmap_mode='r') if os.path.exists(TMP+'bm_part.npy') else None; g=np.load(TMP+'bm_gain.npy')
        from scipy.ndimage import map_coordinates; c=[(90-la)*60-.5-2700,(lo+180)*60-.5-1800]; b=np.stack([TAB[np.clip(map_coordinates(B[...,q],c,order=1,mode='nearest',output=np.float32)*g[q],0,255).astype(np.uint8)] for q in range(3)],-1); s=max(2600/p/16,2.); m=a.reshape(LH//16,16,LW//16,16,3).mean((1,3)); r=np.clip((G5(b,s)+.004)/(G5(m,s)+.004),.35,2.8); a*=cv2.resize(r,(LW,LH),interpolation=cv2.INTER_LINEAR); w=cv2.resize(b,(LW,LH),interpolation=cv2.INTER_LINEAR)
    l=a.mean(-1,keepdims=True); a=np.clip(l+(a-l)*.45,.004,.6); return a,(w*.7+a*.3 if k<9 else a)          # the second one, for the unlit desert, is mostly the single picture, so no seam shows
def shape(k):
    """light of the sky and of the glowing city on the slopes, 1 on level ground under the sky"""
    st=2 if k<9 else 4; z=relief.dem(k,st); m=px(k)*st; gx=np.zeros_like(z); gy=np.zeros_like(z); gx[:,1:-1]=(z[:,2:]-z[:,:-2])/(2*m); gy[1:-1]=(z[:-2]-z[2:])/(2*m); X,Y=grid(k,st); n=1/np.sqrt(1+gx*gx+gy*gy); cx,cy=6500.,-3500.          # middle of the light of the valley
    dx,dy=cx-X,cy-Y; r=np.hypot(dx,dy)+1; up=.16; c=(up+(-gx*dx-gy*dy)/r)*n/np.sqrt(1+up*up); city=np.clip(c,0,None)/up/(1+(r/16e3)**2); wx,wy=-.999,.017; w=np.clip((.42+(-gx*wx-gy*wy))*n/np.sqrt(1+.42**2),0,None)/.42*.92       # the west holds the last light of the Moon, just below the horizon
    open_=np.clip(1-(G5(z,3000/m)-z)/900,.55,1.25) if m<900 else 1.; sky=(.30*n*n*open_+.70*np.clip(w,0,2.6)); return sky.astype(np.float32),city.astype(np.float32)
SKY=np.array([.92,.96,1.10],np.float32); GLW=np.array([1.35,.98,.62],np.float32); 
def apron(z):
    """the ground between the four piers of the outer terminal is lit too, so the piers read as one field"""
    cx,cy,R=5299,2214,66; b=np.s_[cy-R*2:cy+R*2,cx-R*2:cx+R*2]; c=z[b].copy(); yy,xx=np.mgrid[-R*2:R*2,-R*2:R*2]; w=np.clip((R*1.15-np.hypot(xx,yy))/(R*.45),0,1); w=(w*w*(3-2*w))[...,None]; m=np.stack([cv2.morphologyEx(c[...,q],cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41))) for q in range(3)],-1); m=np.stack([G5(m[...,q],7) for q in range(3)],-1)
    n=np.random.default_rng(5).normal(size=c.shape[:2]).astype(np.float32); n=G5(n,1.2)*2.6+G5(n,4)*5; f=m*(.62*np.exp(n*.42))[...,None]*np.array([1.,.98,.92]); z=z.copy(); z[b]=c*(1-w*.45)+np.maximum(c,f)*w*.45+np.clip(f-c,0,None)*w*.35; return z
def level(k):
    """how bright unlit ground is: brightest near the city, one smooth curve for every level so no edge shows"""
    X,Y=grid(k,16); q=np.log10(np.hypot(X,Y)/1000+1); return cv2.resize(np.interp(q,[0,1.2,1.8,2.5,3],[.0092,.0088,.0066,.0042,.0036]).astype(np.float32),(LW,LH),interpolation=cv2.INTER_LINEAR)
def bake(k):
    p=px(k); al,op=ground(k); L=np.load(TMP+'lamps.npy'); L=L[(abs(L[:,0])<LW/2*p+300)&(abs(L[:,1])<LH/2*p+300)]; E=np.zeros((LH,LW,3),np.float32); F=L[:,3:6].astype(np.float32); h=np.maximum(L[:,2],3.).astype(np.float32); h[L[:,6]==6]=np.maximum(h[L[:,6]==6],30); say('level',k,'lamps',len(L))
    if k<9: spread(E,L[:,0],L[:,1],F*.66,h,p); spread(E,L[:,0],L[:,1],F*.22,np.full(len(L),20.,np.float32),p); W=np.zeros_like(E); spread(W,L[:,0],L[:,1],F*.12,np.full(len(L),.42*p,np.float32),p); E+=np.stack([G5(W[...,c],max(50/p,.3)) for c in range(3)],-1); del W
    else: spread(E,L[:,0],L[:,1],F,np.full(len(L),20.,np.float32),p)
    R=np.load(f'{TMP}region_L{k}.npy',mmap_mode='r'); gl=float(np.load(TMP+'photo_level.npy')); street=.5*al+.5*(al.mean(-1,keepdims=True)*.5+.075); I=E*street; del E
    if k==5:
        z,cov=photo.light(); m=cov>.99; z=apron(z)*hush(5)[...,None]
        s=60/p; a_=np.stack([G5(z[...,c]*cov,s) for c in range(3)],-1).mean(-1)*gl; b_=np.stack([G5(I[...,c]*cov,s) for c in range(3)],-1).mean(-1); q=m&(b_>np.percentile(b_[m],50)); X,Y=grid(5); q&=X<3000; fit=float(np.median(a_[q])/np.median(b_[q])); np.save(TMP+'wide_fit.npy',fit); say('  lamps brought to the picture: %.3f'%fit); l=z.mean(-1,keepdims=True); d=np.stack([G5(z[...,c],1.1) for c in range(3)],-1); t=np.clip(d.mean(-1,keepdims=True)/.06,0,1); z=d*(1-t)+z*t         # only noise is left in the darkest parts
        # the camera's own floor of noise and haze is taken off, and the edge of the picture is let out over two kilometres
        b_=cv2.resize(z,(LW//32,LH//32),interpolation=cv2.INTER_AREA); c_=cv2.erode(cv2.resize(cov,(LW//32,LH//32),interpolation=cv2.INTER_AREA),np.ones((5,5)))>.99; l_=b_.mean(-1); dk=np.median(b_[c_&(l_<np.percentile(l_[c_],6))],0); print('  floor of the picture',dk.round(4)); z=np.clip(z-dk*.9,0,None)
        z=.66*z+.34*np.stack([G5(z[...,c],2.4) for c in range(3)],-1)          # part of every lamp lies spread on its street, yard and walls
        # where the camera burnt out (the big avenues, the Strip) it holds no detail: there the lamps themselves give the pattern and the picture gives the strength and colour
        del d,t,a_; b_=G5(z.mean(-1),2.6); w=np.clip((b_-.42)/.75,0,1); w=w*w*(3-2*w); b_=np.clip((b_-1.3)/2.2,0,1); b_=b_*b_*(3-2*b_); D=I.mean(-1)+1e-6; D/=G5(D,64/p); np.clip(D,.22,6,out=D); D*=.92; D+=.18+.30*b_; D*=1+.35*b_; print('  burnt out share',float(w[cov>.99].mean()))
        for c in range(3): v=.30*z[...,c]; v+=.70*G5(z[...,c],2.6); v*=D; v-=z[...,c]; v*=w; z[...,c]+=v
        del w,D,v
        # round the church the near maps were lit for the other part of the film: there the lamps draw the ground, and the picture only lifts or lowers them, so nothing flares up when the maps change
        X,Y=grid(5); b_=1-photo.keep(X,Y); y0,x0=[int(v.min()) for v in np.nonzero(b_>0)]; y1,x1=[int(v.max())+1 for v in np.nonzero(b_>0)]; q=np.s_[y0-60:y1+60,x0-60:x1+60]; b_=b_[q][...,None]; m_=I[q]*(fit/gl); r_=((G5(z[q].mean(-1),6)+.02)/(G5(m_.mean(-1),6)+.02)).clip(.2,14)**.62; z[q]=z[q]*(1-b_)+m_*r_[...,None]*b_; del X,Y,m_,r_
        e=cv2.distanceTransform((cov>.98).astype(np.uint8),cv2.DIST_L2,5)*p; cov=np.clip(e/2000,0,1); cov=cov*cov*(3-2*cov)
        I*=fit; z*=gl
        for c in range(3): I[...,c]*=1-cov; I[...,c]+=z[...,c]*cov
        del z,b_
    else: fit=float(np.load(TMP+'wide_fit.npy')); I*=fit
    I+=np.asarray(R)*street*fit; sky,city=shape(k); up=lambda v:cv2.resize(v,(LW,LH),interpolation=cv2.INTER_LINEAR); lm=op.mean(-1,keepdims=True); o_=(op*.6+lm*.4)*level(k)[...,None]; g=o_*(up(sky)[...,None]*SKY+np.minimum(up(city),6)[...,None]*GLW*1.5); print('   open ground, stored, 5 50 95 percent',np.percentile(g[::8,::8].mean(-1),[5,50,95]).round(5)); I+=g; del g
    if k>5:
        v=np.load(f'{DATA}night_L{k-1}.npy',mmap_mode='r'); w=np.clip(np.minimum(np.minimum(np.arange(LH//2),np.arange(LH//2)[::-1])[:,None],np.minimum(np.arange(LW//2),np.arange(LW//2)[::-1])[None])/90.,0,1)[...,None].astype(np.float32); w=w*w*(3-2*w); y0,x0=LH//4,LW//4
        for r in range(0,LH//2,240): q=np.asarray(v[2*r:2*r+480],np.float32); q=.25*(q[::2,::2]+q[1::2,::2]+q[::2,1::2]+q[1::2,1::2]); c=I[y0+r:y0+r+240,x0:x0+LW//2]; c*=1-w[r:r+240]; c+=q*w[r:r+240]
    f=f'{DATA}night_L{k}.npy'; np.save(f+'.tmp.npy',I.astype(np.float16)); os.path.lexists(f) and os.remove(f); os.replace(f+'.tmp.npy',f); say('  level',k,'done, mean',I.mean((0,1)).round(4))
if __name__=='__main__':
    for a in sys.argv[1:]: bake(int(a))
