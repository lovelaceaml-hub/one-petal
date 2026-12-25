"""Everything after Cycles: sky function, aerial haze, cloud march, tone curve, soft glow. Works in linear light."""
import numpy as np, math, struct
from numba import njit, prange
SUN=np.array([-.883*math.cos(math.radians(13)),-.469*math.cos(math.radians(13)),math.sin(math.radians(13))])  # 13 degrees up at compass 90
def lin(c): c=np.asarray(c); c=(c if c.dtype==np.float32 else c.astype(float))/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def srgb(x): x=np.clip(x,0,1); return np.where(x<=.0031308,12.92*x,1.055*np.power(x,1/2.4)-.055)

# ------------------------------------------------ reading an uncompressed, interleaved multilayer EXR
def read_exr(fn):
    b=open(fn,'rb').read(); p=8; ch=[]; dw=None; comp=None
    while b[p]!=0:
        e=b.index(b'\0',p); name=b[p:e].decode(); p=e+1; e=b.index(b'\0',p); p=e+1; n=struct.unpack_from('<i',b,p)[0]; p+=4; d=b[p:p+n]; p+=n
        if name=='channels':
            q=0
            while d[q]!=0: e=d.index(b'\0',q); nm=d[q:e].decode(); t=struct.unpack_from('<i',d,e+1)[0]; ch.append((nm,t)); q=e+17
        elif name=='dataWindow': dw=struct.unpack('<4i',d)
        elif name=='compression': comp=d[0]
    assert comp==0,'EXR must be uncompressed'
    p+=1; w=dw[2]-dw[0]+1; h=dw[3]-dw[1]+1; off=struct.unpack_from('<%dQ'%h,b,p); size=sum({0:4,1:2,2:4}[t] for _,t in ch)*w
    raw=np.stack([np.frombuffer(b,np.uint8,size,o+8) for o in off]); out={}; c=0
    for nm,t in ch:
        k={0:4,1:2,2:4}[t]*w; out[nm]=np.ascontiguousarray(raw[:,c:c+k]).view({0:'<u4',1:'<f2',2:'<f4'}[t]).astype(np.float32); c+=k
    return out

# ------------------------------------------------ noise
def _tile(n,cells,seed):
    r=np.random.default_rng(seed); G=r.random((cells,)*3).astype(np.float32); x=np.arange(n)/n*cells; i=x.astype(int); f=x-i; f=f*f*f*(f*(f*6-15)+10); j=(i+1)%cells
    a=G[i]*(1-f)[:,None,None]+G[j]*f[:,None,None]; a=a[:,i]*(1-f)[None,:,None]+a[:,j]*f[None,:,None]; return a[:,:,i]*(1-f)+a[:,:,j]*f
_N=None
def noise3():
    global _N
    if _N is None:
        a=sum(_tile(96,c,5+k)*w for k,(c,w) in enumerate(((4,.5),(8,.27),(16,.15),(32,.08)))); a=(a-a.mean())/a.std(); _N=np.clip(.5+.2*a,0,1).astype(np.float32)
    return _N
@njit(fastmath=True,cache=True)
def samp(N,x,y,z):
    n=N.shape[0]; x=(x%1.)*n; y=(y%1.)*n; z=(z%1.)*n; i=int(x)%n; j=int(y)%n; k=int(z)%n; fx=x-int(x); fy=y-int(y); fz=z-int(z); I=(i+1)%n; J=(j+1)%n; K=(k+1)%n
    a=(N[i,j,k]*(1-fx)+N[I,j,k]*fx)*(1-fy)+(N[i,J,k]*(1-fx)+N[I,J,k]*fx)*fy; b=(N[i,j,K]*(1-fx)+N[I,j,K]*fx)*(1-fy)+(N[i,J,K]*(1-fx)+N[I,J,K]*fx)*fy; return a*(1-fz)+b*fz
@njit(fastmath=True,cache=True)
def sky1(dx,dy,dz,S):
    h=min(max(dz,0.),1.); k=(1-h)**5.5; k2=(1-h)**2
    r=.16+.20*k2+.47*k; g=.34+.24*k2+.30*k; b=.70+.13*k2+.06*k
    d=max(0.,dx*S[0]+dy*S[1]+dz*S[2]); w=.32*d**5*k+.55*d**22+.5*d**180; return r+w*1.05,g+w*.70,b+w*.34
@njit(fastmath=True,cache=True)
def cloudsky(dx,dy,dz,S,N):
    """Sky with a few soft high clouds, used for the background and for reflections."""
    r,g,b=sky1(dx,dy,dz,S)
    if dz>.015:
        q=1./(dz+.10); u=dx*q*.105+.37; v=dy*q*.150+.11; n=.62*samp(N,u,v,.2)+.38*samp(N,u*2.7+.3,v*2.7,.6); c=min(max((n-.515)/.20,0.),1.); c=c*c*(3-2*c)*min(1.,(dz-.015)/.22)*.80
        d=max(0.,dx*S[0]+dy*S[1]+dz*S[2]); R=.93+.25*d**3; G=.92+.15*d**3; B=.93+.02*d**3; r+=(R-r)*c; g+=(G-g)*c; b+=(B-b)*c
    return r,g,b
@njit(parallel=True,fastmath=True,cache=True)
def bake_sky(w,h,S,N):
    out=np.ones((h,w,4),np.float32)
    for j in prange(h):
        el=((j+.5)/h-.5)*math.pi; ce=math.cos(el); se=math.sin(el)
        for i in range(w):
            az=-((i+.5)/w-.5)*2*math.pi   # Cycles equirectangular: u = .5 - atan2(y,x)/2pi, row 0 is straight down
            dx=math.cos(az)*ce; dy=math.sin(az)*ce
            r,g,b=cloudsky(dx,dy,max(se,0.),S,N); k=min(max(-se*6,0.),1.)*.72
            out[j,i,0]=r*(1-k)+.17*k; out[j,i,1]=g*(1-k)+.165*k; out[j,i,2]=b*(1-k)+.14*k
    return out
PUFFS=((655,40,250,270,1.),(1500,-820,300,360,.9),(1750,760,340,420,.95),(2700,-150,480,560,.8),(980,1250,260,320,.75),(1300,-2100,420,420,.8),(3700,1650,700,800,.9),(3900,-1800,700,900,.9),(5800,200,900,1500,.8),(2300,2700,500,600,.8),(330,-820,190,230,.7))
def cloudmap(n=512,w0=-1000.,s0=-5000.,size=10000.):
    """Cloud amount seen from above, along (west, south) in metres: a handful of soft cumulus puffs."""
    a=(np.arange(n)+.5)/n*size; w,s=np.meshgrid(w0+a,s0+a,indexing='ij'); M=np.zeros((n,n))
    for cw,cs,rw,rs,k in PUFFS: M=np.maximum(M,k*np.clip(1-(((w-cw)/rw)**2+((s-cs)/rs)**2)*.5,0,1))
    return M.astype(np.float32)
@njit(fastmath=True,cache=True)
def cden(M,N,x,y,z):
    w=(x*.883+y*.469+1000.)/10000.*512-.5; s=(-x*.469+y*.883+5000.)/10000.*512-.5
    if not(0<=w<510 and 0<=s<510): return 0.,0.
    i=int(w);j=int(s);fw=w-i;fs=s-j; m=(M[i,j]*(1-fw)+M[i+1,j]*fw)*(1-fs)+(M[i,j+1]*(1-fw)+M[i+1,j+1]*fw)*fs
    if m<=.02: return 0.,0.
    h=(z-228.)/(70+330.*m)
    if h<=0 or h>=1: return 0.,0.
    q=m*min(1.,h*7.)*(1-h*h*h)
    n=.62*samp(N,x/1100.,y/1100.,z/900.)+.38*samp(N,x/330.+.2,y/330.,z/300.+.4); return min(max((q*1.25+(n-.5)*1.7-.42)*2.2,0.),1.),h
@njit(parallel=True,fastmath=True,cache=True)
def air(img,dist,cam,Rx,Ux,Fw,tx,ty,S,N,M,L,dens,wh,cl,hz=1):
    """Aerial haze by distance, then a march through the cloud puffs, then a whiteout by wh toward the join colour cl."""
    H,W,_=img.shape; out=np.empty_like(img); CL=np.zeros((H,W,4),np.float32); NS=44; zb=228.; zt=628.
    for j in prange(H):
        for i in range(W):
            a=((i+.5)/W*2-1)*tx; b=(1-(j+.5)/H*2)*ty; x=Fw[0]+a*Rx[0]+b*Ux[0]; y=Fw[1]+a*Rx[1]+b*Ux[1]; z=Fw[2]+a*Rx[2]+b*Ux[2]; q=1/math.sqrt(x*x+y*y+z*z); x*=q;y*=q;z*=q
            d=dist[j,i]; r,g,bb=img[j,i,0],img[j,i,1],img[j,i,2]; hr,hg,hb=sky1(x,y,.03,S); hr*=.95; hg*=.97
            if hz==0: pass
            elif d<28000.: T=math.exp(-d/L); r=r*T+hr*(1-T); g=g*T+hg*(1-T); bb=bb*T+hb*(1-T)
            elif abs(z)<.07: k=1-abs(z)/.07; r+=(hr-r)*k; g+=(hg-g)*k; bb+=(hb-bb)*k
            if dens>0:
                if abs(z)<1e-5: z=1e-5
                ta=(zb-cam[2])/z; tb=(zt-cam[2])/z
                if ta>tb: ta,tb=tb,ta
                t0=max(0.,ta); t1=min(min(d,6500.),tb)
                if t1>t0:
                    A=1.; cr=cg=cb=0.; jt=(52.9829189*((.06711056*i+.00583715*j)%1.))%1.; lg=math.log((t1+120)/(t0+120))
                    for s in range(NS):
                        t=(t0+120)*math.exp(lg*(s+jt)/NS)-120; dt=(t+120)*lg/NS; px=cam[0]+x*t; py=cam[1]+y*t; pz=cam[2]+z*t; c,h=cden(M,N,px,py,pz)
                        if c<=0: continue
                        o=1-math.exp(-c*dens*dt); c2,_=cden(M,N,px+S[0]*70,py+S[1]*70,pz+S[2]*70+30); lit=min(max(.30+.45*h+(c-c2)*.75+.20*(1-c2),0.),1.)
                        ex=math.exp(-t/(L*1.6)); lr=cl[0]*(.74+.40*lit); lg2=cl[1]*(.79+.29*lit); lb=cl[2]*(.88+.13*lit); lr=lr*ex+hr*(1-ex); lg2=lg2*ex+hg*(1-ex); lb=lb*ex+hb*(1-ex)
                        cr+=A*o*lr; cg+=A*o*lg2; cb+=A*o*lb; A*=1-o
                        if A<.01: break
                    CL[j,i,0]=cr; CL[j,i,1]=cg; CL[j,i,2]=cb; CL[j,i,3]=1-A
            out[j,i,0]=r; out[j,i,1]=g; out[j,i,2]=bb
    for j in prange(H): # the march offset pattern repeats over 3 x 3 pixels, so a 3 x 3 mean removes it
        for i in range(W):
            a0=0.;a1=0.;a2=0.;a3=0.
            if dens>0:
                for v in range(-1,2):
                    for u in range(-1,2): jj=min(max(j+v,0),H-1); ii=min(max(i+u,0),W-1); a0+=CL[jj,ii,0]; a1+=CL[jj,ii,1]; a2+=CL[jj,ii,2]; a3+=CL[jj,ii,3]
            t=1-a3/9; out[j,i,0]=(out[j,i,0]*t+a0/9)*(1-wh)+cl[0]*wh; out[j,i,1]=(out[j,i,1]*t+a1/9)*(1-wh)+cl[1]*wh; out[j,i,2]=(out[j,i,2]*t+a2/9)*(1-wh)+cl[2]*wh
    return out
def tone(x,a=.88):
    """Identity up to a, then a soft shoulder so bright glass and white walls never clip hard."""
    x=np.maximum(x,0); m=np.max(x,-1,keepdims=True); y=np.where(m>a,a+(1-a)*(1-np.exp(-(m-a)/(1-a))),m); k=y/np.maximum(m,1e-6); c=x*k
    over=np.clip((m-1.0)/2.5,0,.6); return c+(y-c)*over
def to8(x): return (srgb(x)*255+.5).astype(np.uint8)
@njit(parallel=True,fastmath=True,cache=True)
def mblur(img,dist,cam,Rx,Ux,Fw,tx,ty,c0,R0,U0,F0,x0,y0,c1,R1,U1,F1,x1,y1):
    """Motion blur for a still world and a moving lens: each pixel is averaged along its own path from shutter open to shutter close."""
    H,W,_=img.shape; out=np.empty_like(img)
    for j in prange(H):
        for i in range(W):
            a=((i+.5)/W*2-1)*tx; b=(1-(j+.5)/H*2)*ty; x=Fw[0]+a*Rx[0]+b*Ux[0]; y=Fw[1]+a*Rx[1]+b*Ux[1]; z=Fw[2]+a*Rx[2]+b*Ux[2]; q=dist[j,i]/math.sqrt(x*x+y*y+z*z); X=cam[0]+x*q; Y=cam[1]+y*q; Z=cam[2]+z*q
            u=X-c0[0]; v=Y-c0[1]; w=Z-c0[2]; d=max(u*F0[0]+v*F0[1]+w*F0[2],1e-9); px0=((u*R0[0]+v*R0[1]+w*R0[2])/d/x0+1)*.5*W-.5; py0=(1-(u*U0[0]+v*U0[1]+w*U0[2])/d/y0)*.5*H-.5
            u=X-c1[0]; v=Y-c1[1]; w=Z-c1[2]; d=max(u*F1[0]+v*F1[1]+w*F1[2],1e-9); px1=((u*R1[0]+v*R1[1]+w*R1[2])/d/x1+1)*.5*W-.5; py1=(1-(u*U1[0]+v*U1[1]+w*U1[2])/d/y1)*.5*H-.5
            dx=px1-px0; dy=py1-py0; L=math.sqrt(dx*dx+dy*dy); m=.09*W
            if L>m: dx*=m/L; dy*=m/L; L=m
            n=int(min(max(L*.8,1.),28.)); r=0.;g=0.;bb=0.
            for s in range(n):
                f=(s+.5)/n-.5 if n>1 else 0.; sx=min(max(i+dx*f,0.),W-1.001); sy=min(max(j+dy*f,0.),H-1.001); i0=int(sx); j0=int(sy); fx=sx-i0; fy=sy-j0
                w00=(1-fx)*(1-fy); w10=fx*(1-fy); w01=(1-fx)*fy; w11=fx*fy
                r+=img[j0,i0,0]*w00+img[j0,i0+1,0]*w10+img[j0+1,i0,0]*w01+img[j0+1,i0+1,0]*w11; g+=img[j0,i0,1]*w00+img[j0,i0+1,1]*w10+img[j0+1,i0,1]*w01+img[j0+1,i0+1,1]*w11; bb+=img[j0,i0,2]*w00+img[j0,i0+1,2]*w10+img[j0+1,i0,2]*w01+img[j0+1,i0+1,2]*w11
            out[j,i,0]=r/n; out[j,i,1]=g/n; out[j,i,2]=bb/n
    return out
def despike(img,lim=.013):
    """The petal close up is smooth, so a thin line there can only be the denoiser inventing one from sparse noise. Such pixels take the local median."""
    from scipy.ndimage import median_filter, maximum_filter
    l=img.mean(2); m=median_filter(l,7,mode='nearest'); hit=maximum_filter(np.abs(l-m)>lim*m,7)
    if not hit.any(): return img
    out=img.copy()
    for c in range(3): out[...,c][hit]=median_filter(img[...,c],7,mode='nearest')[hit]
    return out

