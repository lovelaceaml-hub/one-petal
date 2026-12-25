"""One Petal: every instrument, room and noise source used by build.py. All of it is computed, nothing is sampled."""
import os
os.environ.setdefault('NUMBA_NUM_THREADS','2')
import numpy as np
from numba import njit
from scipy.signal import fftconvolve, sosfilt, butter, lfilter
from scipy.interpolate import PchipInterpolator
from scipy.fft import rfft, irfft, next_fast_len
SR=48000
hz=lambda m:440.0*2**((m-69)/12)
db=lambda x:10**(np.asarray(x,float)/20)

def curve(pts,n,sr=SR,kind='db'):
    """Automation through (seconds, value) points. Values are dB unless kind='lin'. Evaluated at 1 kHz and interpolated."""
    t,v=zip(*pts); tt=np.arange(0,n/sr+.002,.001)
    y=PchipInterpolator(t,v,extrapolate=False)(np.clip(tt,t[0],t[-1]))
    if kind=='db': y=db(y)
    return np.interp(np.arange(n)/sr,tt,y)

# ---------------------------------------------------------------- felt piano
@njit(cache=True,fastmath=True)
def _modes(out,w,a,r1,r2,mix,ph,gl,gr,na):
    n=out.shape[1]
    for k in range(w.size):
        z=complex(np.cos(ph[k]),np.sin(ph[k])); rot=complex(np.cos(w[k]),np.sin(w[k]))
        e1=a[k]*(1-mix[k]); e2=a[k]*mix[k]; q1=np.exp(-r1[k]); q2=np.exp(-r2[k])
        for i in range(n):
            s=z.imag*(e1+e2); out[0,i]+=gl[k]*s; out[1,i]+=gr[k]*s
            z*=rot; e1*=q1; e2*=q2
            if e1+e2<1e-7: break
    for i in range(min(na,n)):                       # felt closes round the string: a soft 6 to 12 ms onset, no click
        g=.5-.5*np.cos(np.pi*i/na); out[0,i]*=g; out[1,i]*=g

def piano(m,vel,dur,rng,rel=.22,length=None):
    """One felt piano note, stereo. m MIDI note, vel 0..1, dur seconds until the damper falls."""
    f0=hz(m); L=int(SR*(min(dur,14)+rel*7+.05)); out=np.zeros((2,L))
    B=1.0e-4*2**((m-48)/11.); nh=int(min(34,max(3,9500/f0))); n=np.arange(1,nh+1)
    fn=f0*n*np.sqrt((1+B*n*n)/(1+B))                 # stiff string: upper partials run slightly sharp
    fc=330+1750*vel**1.15+.62*f0                     # soft hits are dark, firmer hits are brighter
    amp=np.exp(-(fn/fc)**.92)*np.maximum(np.abs(np.sin(np.pi*n/8.2)),.12)/n**np.interp(m,[38,55,66,78],[.55,.85,1.15,1.35])
    amp*=1+.16*rng.standard_normal(nh)
    amp/=np.sqrt((amp**2).sum()); amp*=vel**1.35*.5
    t60=np.interp(m,[36,50,62,74,86],[20,17,14,10.5,7])
    sig=6.91/t60*(1+.30*(n-1)+(fn/2600)**1.6)/SR
    nstr=1 if m<40 else (2 if m<50 else 3); det=np.array([0.,.55,-.5])[:nstr]*(1+.15*rng.standard_normal(nstr))
    det-=det.mean()
    W=[];A=[];R1=[];R2=[];M=[];P=[];GL=[];GR=[]
    pan0=np.interp(m,[36,90],[-.22,.22])
    for s in range(nstr):
        W.append(2*np.pi*fn*2**(det[s]/1200)/SR); A.append(amp/nstr**.5*(1+.1*rng.standard_normal(nh)))
        R1.append(sig*2.4); R2.append(sig*.9); M.append(np.full(nh,.42)); P.append(rng.uniform(-.5,.5,nh))
        pan=np.clip(pan0+.35*rng.uniform(-1,1,nh),-1,1); th=(pan+1)*np.pi/4; GL.append(np.cos(th)); GR.append(np.sin(th))
    c=np.concatenate; na=int(SR*(.0125-.006*vel))
    _modes(out,c(W),c(A),c(R1),c(R2),c(M),c(P),c(GL),c(GR),na)
    # hammer and key: a short woolly thump plus a trace of felt
    k=int(.16*SR); t=np.arange(k)/SR; nz=rng.standard_normal((2,k))
    lo=sosfilt(butter(2,[130,620],'band',fs=SR,output='sos'),nz)*np.exp(-t/.016)
    hi=sosfilt(butter(2,[1700,4200],'band',fs=SR,output='sos'),nz)*np.exp(-t/.009)
    th=sum(g*np.sin(2*np.pi*f*t+rng.uniform(0,6))*np.exp(-t/d) for f,g,d in((96,.5,.035),(148,.35,.028),(233,.2,.02)))
    on=np.minimum(1,t/.003)**2*(3-2*np.minimum(1,t/.003))
    ham=(lo*.055+hi*.010*(.5+vel)+th*.018)*on*vel**.9*.42
    e=min(k,L); out[:,:e]+=ham[:,:e]
    i=int(dur*SR)                                    # damper
    if i<L: out[:,i:]*=np.exp(-np.arange(L-i)/(rel*SR))*1.0
    f=min(L,int(.05*SR)); out[:,-f:]*=np.linspace(1,0,f)**2
    return out

# ---------------------------------------------------------------- slow string ensemble
@njit(cache=True,fastmath=True)
def _voice(out,tab,i0,f0,cents,gl,gr,vr,vd,vp,na,ns,nr,seed):
    np.random.seed(seed); N=out.shape[1]; T=tab.size; ph=np.random.random()*T; n=ns+nr
    drift=0.;ddr=0.;fl=0.;flt=0.;inc=0.;inc1=0.;am=1.;am1=1.;H=64; vphase=vp; vrate=vr
    for i in range(n):
        if i%H==0:
            ts=i/48000.
            ddr=.985*ddr+.32*np.random.standard_normal(); drift=.97*drift+.03*ddr*3.0
            flt=.97*flt+.020*np.random.standard_normal(); vrate=vr*(1+.10*np.sin(.9*ts+vp))
            vphase+=2*np.pi*vrate*H/48000.
            dep=vd*min(1.,max(0.,(ts-.25)/1.1))
            c=cents+drift+dep*np.sin(vphase); new=f0*2**(c/1200.)*T/48000.
            na1=1+flt+.05*dep/8.*np.sin(vphase+1.1)
            if i==0: inc=new; am=na1
            else: inc=inc1; am=am1
            inc1=new; am1=na1
        x=(i%H)/H; ph+=inc+(inc1-inc)*x
        if ph>=T: ph-=T
        j=int(ph); fr=ph-j; s=tab[j]+(tab[(j+1)%T]-tab[j])*fr
        e=1.
        if i<na: e=.5-.5*np.cos(np.pi*i/na)
        if i>=ns: e*=.5+.5*np.cos(np.pi*(i-ns)/nr)
        s*=e*(am+(am1-am)*x); k=i0+i
        if 0<=k<N: out[0,k]+=gl*s; out[1,k]+=gr*s

def strings(out,m,t0,t1,rng,level=1.,atk=.55,rel=.75,nv=14,pan=0.,spread=.5,vib=8.,detune=9.):
    """A section of nv players holding one note from t0 to t1, bowing in and out gently."""
    f0=hz(m); nh=int(np.clip(9000/f0,4,70)); n=np.arange(1,nh+1); T=4096; tabs=[]
    for _ in range(4):
        a=n**-1.12*db(1.6*rng.standard_normal(nh)); p=rng.uniform(0,2*np.pi,nh)
        x=(a[:,None]*np.sin(2*np.pi*np.outer(n,np.arange(T))/T+p[:,None])).sum(0); tabs.append(x/np.sqrt((x*x).mean()))
    c=np.linspace(-1,1,nv)*detune if nv>1 else np.zeros(1); c=c+rng.uniform(-1.5,1.5,nv); c-=c.mean(); rng.shuffle(c)
    for v in range(nv):
        q=np.clip(pan+spread*rng.uniform(-1,1),-1,1); th=(q+1)*np.pi/4; g=level/np.sqrt(nv)*.1*(1+.15*rng.standard_normal())
        st=t0+rng.uniform(-.02,.05); a=atk*rng.uniform(.8,1.25)
        _voice(out,tabs[v%4],int(st*SR),f0,c[v],g*np.cos(th),g*np.sin(th),rng.uniform(4.4,5.7),vib*rng.uniform(.7,1.25),rng.uniform(0,6.28),
               max(1,int(a*SR)),max(1,int((t1-st)*SR)),int(rel*rng.uniform(.85,1.2)*SR),int(rng.integers(1<<30)))

# ---------------------------------------------------------------- calm pulse and hand drum
def heart(vel,rng):
    """A low, rounded pulse with enough warmth above 120 Hz to be felt on a phone."""
    n=int(.62*SR); t=np.arange(n)/SR; f=70+26*np.exp(-t/.028); ph=2*np.pi*np.cumsum(f)/SR
    x=.62*np.sin(ph)*np.exp(-t/.105)+.42*np.sin(2*ph+.4)*np.exp(-t/.08)+.20*np.sin(3.02*ph+1)*np.exp(-t/.05)
    nz=sosfilt(butter(2,[90,420],'band',fs=SR,output='sos'),rng.standard_normal(n))*np.exp(-t/.022)*.5
    on=np.clip(t/.011,0,1); on=on*on*(3-2*on); x=(x+nz)*on*vel*.5
    x*=np.clip((n/SR-t)/.08,0,1); return np.stack([x,x])
def handdrum(vel,rng,f0=118.,pan=.18):
    """Frame drum played with the finger pads: membrane modes with soft skin noise."""
    n=int(.55*SR); t=np.arange(n)/SR; x=np.zeros(n); f0=f0*rng.uniform(.99,1.01)
    for r,g,d in((1,1,.15),(1.594,.55,.10),(2.136,.34,.07),(2.296,.26,.06),(2.653,.2,.05),(3.156,.13,.036),(3.6,.09,.03)):
        x+=g*np.sin(2*np.pi*f0*r*t*(1+.012*np.exp(-t/.03))+rng.uniform(-.6,.6))*np.exp(-t/(d*(.8+.4*vel)))
    nz=rng.standard_normal(n); skin=sosfilt(butter(2,[380,1500],'band',fs=SR,output='sos'),nz)*np.exp(-t/.018)*.55
    air=sosfilt(butter(2,[1600,4200],'band',fs=SR,output='sos'),nz)*np.exp(-t/.012)*.09
    on=np.clip(t/.006,0,1); on=on*on*(3-2*on); x=(x*.42+skin+air)*on*vel*.3
    x*=np.clip((n/SR-t)/.06,0,1); th=(pan+1)*np.pi/4; return np.stack([x*np.cos(th),x*np.sin(th)])*1.3

# ---------------------------------------------------------------- filters, noise, rooms
@njit(cache=True,fastmath=True)
def _svf(x,fc,q,mode):
    y=np.empty_like(x)
    for c in range(x.shape[0]):
        s1=0.;s2=0.;k=1/q
        for i in range(x.shape[1]):
            g=np.tan(np.pi*min(fc[i],21000.)/48000.); a1=1/(1+g*(g+k)); v3=x[c,i]-s2
            v1=a1*(s1+g*v3); v2=s2+g*v1; s1=2*v1-s1; s2=2*v2-s2
            y[c,i]=v2 if mode==0 else (v1*k if mode==1 else x[c,i]-k*v1-v2)
    return y
def sweep(x,fc,q=.7,mode='lp'):
    fc=np.broadcast_to(np.asarray(fc,float),(x.shape[1],)).copy(); return _svf(x,fc,q,dict(lp=0,bp=1,hp=2)[mode])
def noise(n,rng,tilt=0.,corr=.25):
    """Stereo noise. tilt in dB per octave (pink is -3). corr is how alike the two sides are."""
    a=rng.standard_normal((3,n)); x=np.stack([a[0]*(1-corr)**.5+a[2]*corr**.5,a[1]*(1-corr)**.5+a[2]*corr**.5])
    if tilt:
        L=next_fast_len(n); X=rfft(x,L); f=np.fft.rfftfreq(L,1/SR); g=(np.maximum(f,30)/1000)**(tilt/6.02); X*=g; x=irfft(X,L)[:,:n]
    return x/x.std()
def wander(n,rng,rate,depth_db):
    """Slow, smooth random level: this is what makes wind sound like wind."""
    k=int(n/SR*rate)+6; v=rng.standard_normal(k); y=PchipInterpolator(np.arange(k)/rate,v)(np.arange(0,n/SR+.01,.01)); return db(depth_db*np.interp(np.arange(n)/SR,np.arange(len(y))*.01,y))
def eq(x,bells=(),lp=None,hp=None,shelf=None):
    """Smooth tone shaping of a whole stem: bells (Hz, dB, octaves wide), gentle low and high cuts, high shelf (Hz, dB)."""
    n=x.shape[1]; L=next_fast_len(n+SR); X=rfft(x,L); f=np.maximum(np.fft.rfftfreq(L,1/SR),1.); g=np.zeros_like(f); o=np.log2(f)
    for fb,gd,w in bells: g+=gd*np.exp(-.5*((o-np.log2(fb))/(w/2))**2)
    if shelf: g+=shelf[1]/(1+(shelf[0]/f)**2)
    h=db(g)
    if lp: h/=np.sqrt(1+(f/lp)**4)
    if hp: h*=(f/hp)**2/np.sqrt(1+(f/hp)**4)
    X*=h; return irfft(X,L)[:,:n]
def room(t60,seed,pre=.014,bright=1.,early=.5):
    """A smooth stereo room: dense noise with its own decay time in every octave, plus a few soft early reflections."""
    rng=np.random.default_rng(seed); n=int(SR*t60*1.25); t=np.arange(n)/SR; h=np.zeros((2,n))
    # each octave: centre, decay, level, and how alike left and right are (low notes stay centred, so a mono phone keeps them)
    for fc,k,g,co in((88,1.0,.62,.94),(177,1.0,.85,.82),(354,1.02,1,.55),(707,.98,1,.32),(1414,.88,.92,.2),(2828,.70,.70*bright,.15),(5657,.46,.42*bright,.1),(11314,.27,.18*bright,.1)):
        s=butter(2,[fc/2**.5,min(fc*2**.5,22000)],'band',fs=SR,output='sos'); a=rng.standard_normal((3,n)); a=np.stack([a[0]*(1-co)**.5+a[2]*co**.5,a[1]*(1-co)**.5+a[2]*co**.5])
        h+=g*sosfilt(s,a)*np.exp(-6.91*t/(t60*k))
    b=np.clip(t/.022,0,1); h*=b*b*(3-2*b); h/=np.sqrt((h**2).sum(1,keepdims=True))
    e=np.zeros((2,n))
    for c in(0,1):
        for d in np.sort(rng.uniform(.006,.075,9)): e[c,int(d*SR)]+=rng.choice([-1,1])*np.exp(-d/.03)
    e=sosfilt(butter(1,[180,4200],'band',fs=SR,output='sos'),e); h=h+early*e/np.sqrt((e**2).sum(1,keepdims=True))*.6
    f=int(.1*SR); h[:,-f:]*=np.linspace(1,0,f)**2
    return np.concatenate([np.zeros((2,int(pre*SR))),h],1)
def reverb(x,h): return np.stack([fftconvolve(x[c],h[c])[:x.shape[1]] for c in(0,1)])

# ---------------------------------------------------------------- measuring (ITU-R BS.1770) and peak control
def kweight(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x)
def _blocks(x,win,hop):
    k=kweight(x); p=np.concatenate([[0],np.cumsum((k**2).sum(0))]); w=int(win*SR); i=np.arange(0,x.shape[1]-w+1,int(hop*SR)); return (i+w/2)/SR,(p[i+w]-p[i])/w
def loud(x,win=.4,hop=.1):
    t,p=_blocks(x,win,hop); return t,-.691+10*np.log10(p+1e-12)
def lufs(x):
    """Integrated loudness with both gates."""
    _,p=_blocks(x,.4,.1); L=-.691+10*np.log10(p+1e-12); p1=p[L>-70]; thr=-.691+10*np.log10(p1.mean())-10
    return -.691+10*np.log10(p[(L>-70)&(L>thr)].mean())
def meanloud(x): return -.691+10*np.log10((kweight(x)**2).sum(0).mean()+1e-12)
def limiter_gain(x,ceil_db,look=.006,rel=.18):
    """Look-ahead gain so the four times oversampled peak stays under the ceiling. The same gain is used on every stem."""
    from scipy.signal import resample_poly
    from scipy.ndimage import minimum_filter1d
    n=x.shape[1]; pk=np.zeros(n)
    for c in(0,1): pk=np.maximum(pk,np.abs(resample_poly(x[c],4,1)).reshape(n,4).max(1))
    pk=np.maximum(pk,np.maximum(np.r_[pk[1:],0],np.r_[0,pk[:-1]]))
    g=np.minimum(1,db(ceil_db)/np.maximum(pk,1e-9)); w=int(look*SR)|1; g=minimum_filter1d(g,2*w+1)
    g=_release(g,np.exp(-1/(rel*SR))); k=np.hanning(w+2)[1:-1]; k/=k.sum()
    return fftconvolve(np.pad(g,w//2,mode='edge'),k,'valid')
@njit(cache=True)
def _release(g,a):
    y=np.empty_like(g); s=1.
    for i in range(g.size): s=min(g[i],1-(1-s)*a); y[i]=s
    return y
