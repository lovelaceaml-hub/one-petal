"""One Petal: plays recorded instruments. A small sampler, a string section made of separate players, and one measured concert hall.
Recordings: ../assets/audio (see ../assets/SOURCES.csv). Helpers for filters, curves and loudness come from synth.py."""
import os,re,json,glob
os.environ.setdefault('NUMBA_NUM_THREADS','2')
import numpy as np,soundfile as sf
from numba import njit
from scipy.signal import resample_poly,fftconvolve,butter,sosfilt,sosfiltfilt
from synth import SR,hz,db,curve,sweep,eq,noise,wander,kweight,PchipInterpolator
LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','audio')
dB=lambda x:20*np.log10(np.maximum(x,1e-12))

# ---------------------------------------------------------------- reading at any speed: 24 point windowed sinc
_T=24;_P=512
def _table():
    k=np.arange(-_T//2+1,_T//2+1)[None]-np.arange(_P+1)[:,None]/_P; w=np.i0(8.6*np.sqrt(np.clip(1-(k/(_T/2))**2,0,1)))/np.i0(8.6); t=np.sinc(k*.985)*.985*w; return t/t.sum(1,keepdims=True)
TAB=_table()
@njit(cache=True,fastmath=True)
def _read(src,pos,rate,tab):
    n=rate.size; C=src.shape[0]; m=src.shape[1]; out=np.zeros((C,n)); p=pos
    for i in range(n):
        j=int(p); f=(p-j)*512; q=int(f); a=f-q
        if j-11>=0 and j+13<m:
            for c in range(C):
                s=0.
                for k in range(24): s+=src[c,j-11+k]*(tab[q,k]*(1-a)+tab[q+1,k]*a)
                out[c,i]=s
        p+=rate[i]
    return out
def read(src,pos,rate,n):
    r=np.full(n,float(rate)) if np.isscalar(rate) else np.asarray(rate,float); return _read(src,float(pos),r,TAB)

# ---------------------------------------------------------------- the library, measured once and remembered
_cache={}
NM=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
def _midi(s): m=re.match(r'([A-G])([#b]?)(-?\d)$',s); return 12*(int(m[3])+1)+NM[m[1]]+{'#':1,'b':-1,'':0}[m[2]]
def wav(p):
    if p not in _cache:
        x,sr=sf.read(os.path.join(LIB,p),always_2d=True,dtype='float64'); x=x.T
        if sr==44100: x=resample_poly(x,160,147,axis=1)
        elif sr!=SR: raise ValueError(p)
        _cache[p]=x.astype(np.float32)
    return _cache[p]
def tune(y,m):
    """How many cents sharp a recording is, from the repeat distance of its waveform over four to twelve cycles near note m."""
    f0=hz(m); y=y-y.mean(); n=1<<int(np.ceil(np.log2(len(y)*2))); X=np.abs(np.fft.rfft(y*np.hanning(len(y)),n))**2; f=np.fft.rfftfreq(n,1/SR); X[(f<f0*.7)|(f>f0*9)]=0; a=np.fft.irfft(X); c0=0.
    for cyc in(1,4,12):
        L=cyc*SR/f0*2**(-c0/1200); w=L*(.035 if cyc==1 else .012/ (cyc/4)); i=np.arange(max(1,int(L-w)),int(L+w)+2); j=i[a[i].argmax()]; d=a[j-1]-2*a[j]+a[j+1]; j=j+(.5*(a[j-1]-a[j+1])/d if d else 0); c0=1200*np.log2(cyc*SR/j/f0)
    return c0
def measure():
    P=os.path.join(LIB,'measured.json')
    if os.path.exists(P): return json.load(open(P))
    M={}
    for p in sorted(glob.glob(LIB+'/strings/**/*.*',recursive=True)+glob.glob(LIB+'/piano/[A-G]*v*.flac')):
        if p.endswith('.json'): continue
        k=os.path.relpath(p,LIB); b=os.path.basename(p); piano=k.startswith('piano')
        if piano: m,ly=re.match(r'([A-G]#?\d)v(\d+)',b).groups(); m=_midi(m); ly=int(ly); g='piano'
        elif 'iowa' in k: ins,dy,st,m=re.match(r'(\w+?)_(\w+?)_sul(\w)_(\d+)',b).groups(); m=int(m); ly=dict(pp=1,mf=2,ff=3)[dy]; g='iowa_'+ins.lower()
        else:
            m=_midi(re.search(r'_([A-G]#?\d)_',b)[1])+(0 if 'solo_violin' in k else 12); ly=2 if re.search(r'_(v[23]|f)[_.]',b) else 1; g=k.split(os.sep)[1]
        x=wav(k); _cache.pop(k); x=sosfiltfilt(butter(2,max(28,hz(m)*.6),'high',fs=SR,output='sos'),x.astype(float)); h=240; e=np.sqrt((x[:,:x.shape[1]//h*h]**2).mean(0).reshape(-1,h).mean(1)); e=np.convolve(e,np.ones(5)/5,'same'); q=np.sort(e)[int(.7*len(e))] if not piano else e.max()
        on=np.flatnonzero(e>q*db(-24 if not piano else -20))[0]*h/SR; end=np.flatnonzero(e>q*db(-9))[-1]*h/SR
        if piano:
            i=int(on*SR); w=np.abs(x[:,max(0,i-960):i+2400]).max(0); on=(max(0,i-960)+np.flatnonzero(w>w.max()*.12)[0])/SR; y=x[:,int((on+.15)*SR):int((on+1.6)*SR)]; lv=dB(np.sqrt((kweight(x[:,int(on*SR):int((on+.5)*SR)])**2).mean()))
        else: y=x[:,int((on+.5)*SR):int(max(on+1.4,min(end-.3,on+5))*SR)]; lv=dB(np.sqrt((kweight(y)**2).mean()))
        M[k]=dict(g=g,m=m,ly=ly,on=round(on,4),end=round(end,3),lv=round(float(lv),2),cents=round(float(tune(y[0]+(y[1] if np.corrcoef(y)[0,1]>0 else -y[1]),m)),2),st=(k.split('sul')[1][0] if 'sul' in k else ''))
    json.dump(M,open(P,'w'),indent=0); return M
MEAS=None
def bank(g):
    global MEAS
    if MEAS is None: MEAS=measure()
    return [dict(v,p=k) for k,v in MEAS.items() if v['g']==g]

# ---------------------------------------------------------------- the hall: Detmold Konzerthaus, measured by loudspeakers on stage
LEAD=.009                                            # the hall's direct sound follows the close microphones by 9 ms, so distance is heard but the beat stays tight
def hall_ir(s):
    """Stereo answer of the hall for stage place s (1 to 8). Front row pair: omni plus sideways figure of eight. Outriggers: omnis far left and right."""
    r=lambda k,q:sf.read(f'{LIB}/hall/{k}_S{s}R{q}.wav')[0]
    m,sd=r('Omni',10),r('Fig8',10); on=np.flatnonzero(abs(m)>.25*abs(m).max())[0]; c=on-int(LEAD*SR); f=lambda y:y[c:c+int(1.42*SR)]
    L=f(m)-1.35*f(sd)+.50*f(r('Omni',67)); R=f(m)+1.35*f(sd)+.50*f(r('Omni',52)); h=np.stack([L,R]); n=h.shape[1]; t=np.arange(n)/SR
    h*=np.where(t<.004,(t/.004)**2,1)*np.where(t>1.05,np.cos(np.clip((t-1.05)/(n/SR-1.05),0,1)*np.pi/2)**2,1)
    return sosfilt(butter(2,38,'high',fs=SR,output='sos'),h)
class Hall:
    def __init__(s):
        s.h={i:hall_ir(i) for i in range(1,9)}; g=np.sqrt(np.mean([(h**2).sum()/2 for h in s.h.values()])); s.h={i:h/g for i,h in s.h.items()}
    def __call__(s,place,mono):
        return np.stack([fftconvolve(mono,c)[:mono.size] for c in s.h[place]])

_ext={}
def longer(p,on,end,need):
    """A recording that ends too soon is carried on from its own steady middle, joined where the two waves line up best."""
    k=(p,round(need,1))
    if k in _ext: return _ext[k]
    x=wav(p).astype(float); e=int((end-.12)*SR); a0=int((on+min(.7,.3*(end-on)))*SR); f=int(.22*SR); y=x[:,:e]; ref=x[:,e-f:e]; r=np.arange(f)/f; w1,w0=np.sin(r*np.pi/2),np.cos(r*np.pi/2); rng=np.random.default_rng(len(p)+e)
    while y.shape[1]<(on+need+.3)*SR:
        a=a0+int(rng.uniform(0,max(1,.25*(e-a0)))); W=int(.03*SR); c=[(x[:,a+j:a+j+f:3]*ref[:,::3]).sum()/np.sqrt((x[:,a+j:a+j+f:3]**2).sum()+1e-12) for j in range(0,W,2)]; a+=2*int(np.argmax(c)); rho=max(c)/np.sqrt((ref[:,::3]**2).sum())
        g=1/np.sqrt(w0*w0+w1*w1+2*rho*w0*w1); j=(y[:,-f:]*w0+x[:,a:a+f]*w1)*g; y=np.concatenate([y[:,:-f],j,x[:,a+f:e]],1)
    _ext[k]=y; return y
def centre_lows(x,f=300.,cut=-12.):
    """As in a real recording, the lowest octaves come to both ears alike."""
    M,D=(x[0]+x[1])/2,(x[0]-x[1])/2; L=D.size+SR; X=np.fft.rfft(D,L); q=np.maximum(np.fft.rfftfreq(L,1/SR),1)/f; X*=db(cut/(1+q**2.5)); D=np.fft.irfft(X,L)[:D.size]; return np.stack([M+D,M-D])
def pan(y,p):
    th=(np.clip(p,-1,1)+1)*np.pi/4; return np.stack([y*np.cos(th),y*np.sin(th)])*2**.5
def add(buf,i,y):
    if i<0: y=y[...,-i:]; i=0
    k=min(y.shape[-1],buf.shape[-1]-i)
    if k>0: buf[...,i:i+k]+=y[...,:k]

# ---------------------------------------------------------------- the piano: Yamaha C5, 13 of its 16 dynamic layers
class Piano:
    def __init__(s,rng):
        B=bank('piano'); s.S={(b['m'],b['ly']):b for b in B}; s.roots=sorted({b['m'] for b in B}); s.rng=rng; s.last={}; s.firm=6.                 # played a little firmer and mixed lower: the tone of a real recital, not of a whisper
        s.ref=np.array([np.mean([s.S[r,l]['lv'] for r in s.roots if 48<=r<=78]) for l in range(1,14)])       # how loud each layer is on average
        s.smooth={r:np.mean([s.S[q,5]['lv']-s.ref[4] for q in s.roots if abs(q-r)<=6]) for r in s.roots}
    def note(s,m,v,d,t):
        """Returns stereo sound that starts 10 ms before its attack. v 0..1 chooses the layer, d is seconds until the damper falls."""
        rng=s.rng; want=s.ref[6]+25*np.log10(v/.40)+s.firm; l0=np.interp(want,s.ref,np.arange(1,14)); c=[]
        for r in s.roots:
            if abs(r-m)>2: continue
            for l in range(max(1,int(np.floor(l0-.3))),min(13,int(np.ceil(l0+.6)))+1): c.append((abs(r-m)*.55+abs(l-l0)*.8+rng.uniform(0,.35)+sum(1.6/(1+k) for k,u in enumerate(reversed(s.last.get(m,[])[-3:])) if u==(r,l))+sum(.5/(1+k) for k,u in enumerate(reversed(s.last.get(m,[])[-2:])) if u[0]==r),r,l))
        _,r,l=min(c); s.last.setdefault(m,[]).append((r,l)); b=s.S[r,l]; x=wav(b['p']).astype(float)
        rate=2**((m-r-b['cents']/100)/12); g=want-s.ref[l-1]-.6*(b['lv']-s.ref[l-1]-s.smooth[r]); tau=np.interp(m,[36,50,62,74,84,90],[.24,.20,.15,.11,.12,.35]); L=int(SR*(min(d,14)+tau*7)); y=sosfilt(butter(3,np.clip(.45*hz(m),28,95),'high',fs=SR,output='sos'),read(x,(b['on']-.010)*SR,rate,L))*db(g-s.firm)
        i=int((d+.010)*SR); 
        if i<L: y[:,i:]*=np.exp(-np.arange(L-i)/(tau*SR))
        y[:,:96]*=np.linspace(0,1,96); f=min(L,2400); y[:,-f:]*=np.linspace(1,0,f)**2
        q=np.corrcoef(y[:,480:480+int(.5*SR)])[0,1]; y[1]*=1 if q>-.05 else -1                          # the two close microphones are kept in step, so a mono phone loses nothing
        M,S=(y[0]+y[1])/2,(y[0]-y[1])/2; p=np.interp(m,[36,90],[-.20,.16]); th=(p+1)*np.pi/4; k=2**.5; s.used=(r,l,round(g,1))
        return np.stack([M*k*np.cos(th)+.5*S,M*k*np.sin(th)-.5*S])
    def key_up(s,m,v,held):
        x=wav(f'piano/rel{int(np.clip(m-20,16,70))}.flac').astype(float); return x*db(-35+18*np.log10(v/.4)-1.2*min(held,6)+s.rng.uniform(-2,2))
    def damper(s,m,v,held):
        r=min((q for q in range(21,91,3)),key=lambda q:abs(q-m)); n='C C# D D# E F F# G G# A A# B'.split(); p=f"piano/harm{'S' if v<.33 else 'L'}{n[r%12]}{r//12-1}.flac"; x=wav(p).astype(float); return read(x,0,2**((m-r)/12),int(x.shape[1]/2**((m-r)/12))-30)*db(-5-7*min(held,4)+14*np.log10(v/.4))
    def pedal(s,down): x=wav(f"piano/pedal{'D' if down else 'U'}{s.rng.integers(1,3)}.flac").astype(float); return x*db(-17+s.rng.uniform(-2.5,1))
def strings_ringing(rng,n=int(4.5*SR)):
    """With the pedal down every free string answers softly. This is the answer of 62 open strings to a short knock."""
    t=np.arange(n)/SR; h=np.zeros((2,n))
    for m in range(28,90):
        f0=hz(m); B=1e-4*2**((m-48)/11)
        for k in range(1,7):
            f=f0*k*np.sqrt(1+B*k*k)*2**(rng.normal(0,1.2)/1200)
            if f>6000: break
            th=rng.uniform(.25,1.32); y=np.sin(2*np.pi*f*t+rng.uniform(0,6.28))*np.exp(-t/np.interp(f,[60,500,3000],[2.2,1.1,.35]))*k**-.9*rng.uniform(.5,1.4); h[0]+=y*np.cos(th); h[1]+=y*np.sin(th)
    h*=np.clip(t/.012,0,1)*np.clip((n/SR-t)/.5,0,1); return h/np.sqrt((h**2).sum(1,keepdims=True))

# ---------------------------------------------------------------- strings: every player bows alone
def _swell(n,a,kind):
    """Fade shapes. Equal power, so two bows that overlap keep one level."""
    x=np.clip(np.arange(n)/max(1,a),0,1); return np.sin(x*np.pi/2) if kind=='in' else np.cos(x*np.pi/2)
class Player:
    """One player, or one recorded group of players, holding a line. Notes that follow each other are slurred. Long notes change bow."""
    BUSY=[]                                          # (start, end, recording) of everything that sounds, so no recording doubles itself
    def __init__(s,group,rng,level=0.,vib=0.,rate=5.4,bow=(3.0,4.6),lag=0.,mono=False,strings=None,reach=2,body=0,detune=0.,breath=2.6):
        s.breath=breath
        s.B=[b for b in bank(group) if strings is None or b['st'] in strings]; s.rng=rng; s.level=level; s.vib=vib; s.rate=rate; s.bow=bow; s.lag=lag; s.mono=mono; s.reach=reach; s.group=group; s.last=[]; s.detune=detune; s.body=body
    def pick(s,m,ly,need,t0,t1):
        c=[]
        for b in s.B:
            sh=m-b['m']-b['cents']/100; av=(b['end']-b['on'])/2**(sh/12)-.15
            if abs(sh)>s.reach+.6: continue
            busy=any(p==b['p'] and a<t1 and e>t0 for a,e,p in Player.BUSY)
            c.append((abs(sh)*.6+abs(b['ly']-ly)*1.1+(3 if busy else 0)+(1.5 if b['p'] in s.last[-1:] else .7 if b['p'] in s.last[-3:] else 0)+max(0,need-av)*(.35 if s.mono else 1.2)+s.rng.uniform(0,.5),b['p'],b,sh,av))
        return min(c)[2:] if c else None
    def one(s,out,m,t0,t1,fi,fo,dyn,skip,kind):
        """One bow from t0 to t1 (seconds) with fades fi, fo. dyn(t) gives the dynamic in dB, which also chooses soft or strong recordings."""
        rng=s.rng; mid=dyn(np.linspace(t0,t1,9)); 
        lys=sorted({b['ly'] for b in s.B}); lo,hi=(lys[0],lys[-1]); n=int((t1-t0+fo)*SR); T=np.arange(n)/SR; layers=[]
        x=np.clip((mid.mean()+15)/12,0,1)                                                              # -15 dB and below soft, -3 dB strong
        if s.mono: layers=[(lo+int(round(x*(hi-lo)+rng.uniform(-.2,.2))),None)]
        else:
            w=np.clip((np.interp(T+t0,np.linspace(t0,t1+fo,40),dyn(np.linspace(t0,t1+fo,40)))+15)/12,0,1); w=w*w*(3-2*w)
            if w.max()<.06: layers=[(lo,None)]
            elif w.min()>.94: layers=[(hi,None)]
            else: layers=[(lo,np.cos(w*np.pi/2)),(hi,np.sin(w*np.pi/2))]
        for ly,g in layers:
            q=s.pick(m,ly,t1-t0+fo,t0,t1+fo)
            if q is None: raise RuntimeError(f'{s.group}: no recording for {m}')
            b,sh,av=q; s.last.append(b['p']); Player.BUSY.append((t0,t1+fo,b['p'])); rt=2**(sh/12); src=(wav(b['p']) if av>t1-t0+fo+.8 else longer(b['p'],b['on'],b['end'],(t1-t0+fo+1.2)*rt)).astype(float); src=src[:1] if s.mono else src
            room=max(0,av-(t1-t0+fo)); st=b['on']+(skip if skip<.05 else skip+min(room,rng.uniform(0,.8)))-(.02 if kind=='attack' else 0)
            c=np.full(n,s.detune+rng.normal(0,1.6)); c+=2.2*np.interp(T,np.arange(0,n/SR+1,.5),rng.standard_normal(len(np.arange(0,n/SR+1,.5))))
            if s.vib:
                k=len(np.arange(0,n/SR+1,.4)); r=s.rate*(1+.05*np.interp(T,np.arange(0,n/SR+1,.4),rng.standard_normal(k))); d=s.vib*np.clip((T-(.25 if kind=='attack' else .05))/.7,0,1)*(1+.22*np.interp(T,np.arange(0,n/SR+1,.4),rng.standard_normal(k)))*(.65+.5*x)
                ph=2*np.pi*np.cumsum(r)/SR+rng.uniform(0,6.28); c+=d*np.sin(ph)
            y=sosfilt(butter(2,.62*hz(m),'high',fs=SR,output='sos'),read(src,max(0,st)*SR,2**((sh+c/100)/12),n))
            if s.vib: y*=1+.045*np.sin(ph+rng.uniform(.6,1.6))*d/max(s.vib,1e-6)
            u=np.clip(T/max(.2,t1-t0),0,1); sw=db(-(s.breath*rng.uniform(.7,1.3))*np.abs(2*(u-rng.uniform(.38,.6)))**1.8)                          # each bow grows and rests a little, as an arm does
            e=_swell(n,int(fi*SR),'in'); k=int(fo*SR); e[-k:]*=_swell(k,k,'out')
            add(out,int(t0*SR),y*e*sw*db(-24-b['lv']+s.level)*(1 if g is None else g))
    def line(s,out,notes,dyn,lead=.16,rel=.5,tight=.012):
        """notes: list of [start s, end s, midi]. Slurs where one note runs into the next."""
        rng=s.rng
        for i,(a,b,m) in enumerate(notes):
            join=i>0 and abs(notes[i-1][1]-a)<.02; more=i+1<len(notes) and abs(notes[i+1][0]-b)<.02
            j=float(np.clip(rng.normal(s.lag,tight*.5),s.lag-tight,s.lag+tight)); t0=a+j-(.06 if join else lead); t1=b if more else b-.04
            cuts=[t0]; 
            while t1-cuts[-1]>s.bow[1]: 
                step=rng.uniform(*s.bow)
                if t1-cuts[-1]-step<1.1: step=(t1-cuts[-1])/2
                cuts.append(cuts[-1]+step)
            cuts.append(t1)
            for u,(p,q) in enumerate(zip(cuts[:-1],cuts[1:])):
                last=u==len(cuts)-2; kind='slur' if (u==0 and join) else 'attack' if u==0 else 'bow'
                fi=dict(slur=rng.uniform(.10,.15),attack=rng.uniform(.05,.09),bow=rng.uniform(.07,.11))[kind]; fo=(rel*rng.uniform(.85,1.2) if not more else rng.uniform(.12,.17)) if last else rng.uniform(.08,.12)
                s.one(out,m,p,q if not(last and more) else q-.06+.0,fi,fo,dyn,dict(slur=.16,attack=0,bow=.045)[kind],kind)
        return out
def wood(x,rng,lo=250,hi=4200,n=26,q=24,depth=3.2):
    """The box of a violin or cello has fixed narrow resonances. With vibrato the partials move across them and shimmer."""
    N=x.shape[-1]; L=N+SR; X=np.fft.rfft(x,L); f=np.fft.rfftfreq(L,1/SR); g=np.zeros_like(f)
    for c in np.geomspace(lo,hi,n)*2**rng.uniform(-.09,.09,n): g+=rng.normal(0,depth)*np.exp(-.5*((f-c)/(c/q/2))**2)
    return np.fft.irfft(X*db(np.clip(g,-7,6)),L)[...,:N]

def play_free():
    """Let go of recordings that the next instrument does not need."""
    _cache.clear(); _ext.clear()
