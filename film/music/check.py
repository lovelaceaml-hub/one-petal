"""Checks score.wav with numbers and pictures, since nobody can listen here. Writes checks/overview.png and checks/moments.png.
Also measures the same things on real public domain recordings (../assets/audio/reference, used only here, never in the film): checks/beside_real_recordings.png"""
import os,sys,subprocess,re
from build import *
from PIL import Image,ImageDraw,ImageFont
from scipy.signal import butter,sosfilt,stft
from scipy.ndimage import median_filter
D=os.path.join(HERE,'checks'); os.makedirs(D,exist_ok=True)
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',s)
P=os.path.join(HERE,'score.wav'); x=read24(P); stems={k:read24(os.path.join(HERE,'stems',k+'.wav')) for k in('piano','strings','pulse','sound_effects')}
seg=lambda y,a,b:y[:,int(a*SR):int(b*SR)]
SC=[(0,3.75,'atom'),(3.75,7.5,'cell'),(7.5,11.25,'blossom'),(11.25,15,'tree'),(15,20.25,'temple'),(20.25,22.5,'cloud'),(22.5,25.25,'Great Wall'),(25.25,28,'Giza'),(28,31,'Paris'),(31,33.75,'canyon'),(33.75,37.5,'Strip'),(37.5,45,'arrival'),(45,52.5,'church'),(52.5,57,'lift'),(57,60,'Earth'),(60,62.5,'planets'),(62.5,66.25,'galaxy'),(66.25,69.75,'universe'),(69.75,71.25,'point'),(71.25,72.1,'held breath'),(72.1,75,'blossom'),(75,78.75,'end card')]
def numbers():
    print('samples',x.shape[1],'seconds',x.shape[1]/SR,'| stems add up to the score within',f'{20*np.log10(abs(x-sum(stems.values())).max()+1e-12):.0f} dBFS')
    o=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',P,'-af','ebur128=peak=true+sample','-f','null','-'],capture_output=True,text=True).stderr
    print(re.search(r'Stream #0.*',o).group(0)); s=o[o.rindex('Summary'):]; print(' '.join(s.split()))
    assert not [q for q in piano_score() if q[1]==74 and q[0]<48],'D5 is heard too early'; assert not [q for q in CHORDS if q[0]<48 and max(z for z in q[2] if z)==74]
    print('home note D5 is not played by the piano, nor on top of the strings, before 45.0 s: yes')
    print(f'\n{"scene":12s} {"sec":>13s} {"LUFS":>6s} {"max":>6s} {"phone":>6s} | '+' '.join(f'{k[:7]:>7s}' for k in stems)+' | L/R corr')
    hp=butter(4,350,'high',fs=SR,output='sos'); ph=sosfilt(hp,x)
    for a,b,n in SC:
        y=seg(x,a,b); print(f'{n:12s} {a:6.2f}-{b:6.2f} {meanloud(y):6.1f} {loud(y)[1].max():6.1f} {meanloud(seg(ph,a,b)):6.1f} | '+' '.join(f'{meanloud(seg(s,a,b)):7.1f}' for s in stems.values())+f' | {np.corrcoef(y)[0,1]:.2f}  mono {meanloud(np.repeat(y.mean(0)[None],2,0))-meanloud(y):+.1f}')
    print('\nDC offset',x.mean(1),'first sample',x[:,0],'last 0.15 s peak',f'{20*np.log10(abs(seg(x,78.6,78.75)).max()+1e-9):.0f} dBFS; last 0.05 s {20*np.log10(abs(seg(x,78.70,78.75)).max()+1e-9):.0f} dBFS')
def balance():
    print('\ntone balance: level in each octave, dB relative to the 200 to 400 Hz octave'); B=[25,50,100,200,400,800,1600,3200,6400,12800]
    for a,b,n in((0,3.75,'atom'),(3.75,11.25,'cell, blossom'),(15,20.25,'temple'),(22.5,31,'flight'),(45,52.5,'church'),(57,62.5,'Earth, planets'),(66.25,69.75,'universe'),(70.4,71.2,'one high note'),(72.1,78,'last blossom')):
        y=seg(x,a,b); Z=(abs(np.fft.rfft(y*np.hanning(y.shape[1])))**2).sum(0); f=np.fft.rfftfreq(y.shape[1],1/SR); e=[10*np.log10(Z[(f>=l)&(f<2*l)].sum()+1e-20) for l in B]; print(f'  {n:15s}'+' '.join(f'{l}:{v-e[3]:+.0f}' for l,v in zip(B,e)))
def tuning():
    print('\npiano tuning (cents from equal temperament, A = 440)'); p=stems['piano']
    for off,lab,k in((2,'opening',4),(19,'temple',4),(42,'Strip',4),(48-3,'fifth note',5),(71,'widest',5),(77,'last',5)):
        for i,(m,o) in enumerate(PHRASE[:k]):
            if lab=='fifth note' and i<4: continue
            t=bt(off+o); y=seg(p,t+.06,t+(.40 if o<1 else .85)).sum(0); y=y*np.hanning(y.size); Z=np.abs(np.fft.rfft(y,1<<20)); f=np.fft.rfftfreq(1<<20,1/SR); w=abs(1200*np.log2(np.maximum(f,1)/hz(m)))<60; j=np.flatnonzero(w)[Z[w].argmax()]
            print(f'  {lab:10s} {t:6.3f}s midi {m} {f[j]:8.2f} Hz {1200*np.log2(f[j]/hz(m)):+.1f}',end='' if (i+1)%2 else '\n')
        print()
def clicks():
    pl=[p['played'] for p in json.load(open(os.path.join(HERE,'played.json'))) if p['stem']=='pulse']
    """A click is a burst of very high frequency far above its neighbourhood that no note or drum explains."""
    print('\nclick scan (12 kHz and up, 1 ms blocks, dB over the 60 ms median; only blocks louder than -84 dBFS)')
    for n,s in dict(score=x,**stems).items():
        h=sosfilt(butter(6,12000,'high',fs=SR,output='sos'),s); e=np.sqrt((h[:,:h.shape[1]//48*48]**2).reshape(2,-1,48).mean(2).max(0)); m=median_filter(e,61); r=20*np.log10((e+1e-9)/(m+1e-7)); bad=np.flatnonzero((r>16)&(e>db(-84))); bad=np.array([q for q in bad if n!='pulse' or min(abs(q/1000-t) for t in pl)>.03],int)
        j=np.abs(np.diff(s)).max(); print(f'  {n:14s} blocks {len(bad)}',[f'{b/1000:.3f}s {r[b]:.0f}dB at {20*np.log10(e[b]):.0f}' for b in bad[:6]],f'largest step between samples {j:.3f}')
COL=dict(piano=(196,84,120),strings=(70,110,180),pulse=(200,140,50),sound_effects=(90,150,110))
def spectrogram(y,W,H,fmin=40,fmax=16000,lo=-100,hi=-28,nfft=8192):
    f,t,Z=stft(y.mean(0),SR,nperseg=nfft,noverlap=nfft-max(256,y.shape[1]//W),boundary='zeros'); M=20*np.log10(abs(Z)+1e-9); ff=np.geomspace(fmax,fmin,H); fi=np.interp(ff,f,np.arange(len(f))); ti=np.linspace(0,M.shape[1]-1,W).astype(int)
    a=fi.astype(int).clip(0,len(f)-2); w=(fi-a)[:,None]; I=M[a][:,ti]*(1-w)+M[a+1][:,ti]*w; v=np.clip((I-lo)/(hi-lo),0,1)
    stops=np.array([[12,14,28],[46,40,92],[140,62,120],[226,130,110],[252,226,190]],float); q=v*4; i=q.astype(int).clip(0,3); w=(q-i)[...,None]; return Image.fromarray((stops[i]*(1-w)+stops[i+1]*w).astype(np.uint8))
def axis(d,x0,y0,W,H,a,b,step):
    for s in np.arange(np.ceil(a/step)*step,b+1e-6,step): X=x0+(s-a)/(b-a)*W; d.line([(X,y0),(X,y0+H)],fill=(225,225,230)); d.text((X+2,y0+H+2),f'{s:g}',font=F(14),fill=(90,90,100))
def fticks(d,x0,y0,H,fmin=40,fmax=16000):
    for f in(50,100,200,400,800,1600,3200,6400,12800): Y=y0+H*np.log(fmax/f)/np.log(fmax/fmin); d.text((x0-52,Y-8),f'{f}',font=F(13),fill=(90,90,100))
def overview():
    W=1700;X=80; im=Image.new('RGB',(W+110,1330),(250,250,252)); d=ImageDraw.Draw(im)
    d.text((X,8),'One Petal score: loudness of the mix (black, 0.4 s) and of each stem, LUFS',font=F(20),fill=(30,30,40)); y0=60;H=420; axis(d,X,y0,W,H,0,78.75,3.75)
    Yv=lambda v:y0+H*(np.clip(v,-65,-5)+5)/-60
    for v in range(-60,-4,10): d.line([(X,Yv(v)),(X+W,Yv(v))],fill=(225,225,230)); d.text((X-40,Yv(v)-8),str(v),font=F(14),fill=(90,90,100))
    for i,(a,b,n) in enumerate(SC): xa=X+a/78.75*W; d.text((xa+3,40 if i%2 else 28 ),n,font=F(12),fill=(120,60,90)); d.line([(xa,y0),(xa,y0+H)],fill=(205,170,185))
    for k,s in list(stems.items())+[('mix',x)]:
        t,L=loud(s,.4,.05); d.line([(X+a/78.75*W,Yv(v)) for a,v in zip(t,L)],fill=COL.get(k,(20,20,25)),width=2 if k!='mix' else 3)
    for i,(k,c) in enumerate(list(COL.items())+[('mix',(20,20,25))]): d.rectangle([X+W-150,y0+300+i*22,X+W-136,y0+314+i*22],fill=c); d.text((X+W-130,y0+298+i*22),k.replace('_',' '),font=F(14),fill=(40,40,50))
    y1=530;h=150; d.text((X,y1-22),'waveform',font=F(15),fill=(30,30,40)); n=x.shape[1]//W; m=x[:,:n*W].reshape(2,W,n)
    for i in range(W): d.line([(X+i,y1+h/2-m[:,i].max()*h/2),(X+i,y1+h/2-m[:,i].min()*h/2)],fill=(70,80,110))
    y2=720;H2=560; d.text((X,y2-24),'spectrogram, 40 Hz to 16 kHz',font=F(15),fill=(30,30,40)); im.paste(spectrogram(x,W,H2),(X,y2)); axis(d,X,y2+H2,W,0,0,78.75,3.75); fticks(d,X,y2,H2); im.save(os.path.join(D,'overview.png'))
def moments():
    MM=[(0,11.25,'opening: four notes, under water, clear air'),(11,22.5,'petal lets go, temple, cloud'),(22,34,'flight: G, A, B minor, then tender'),(33.5,45,'the Strip: instruments leave'),(44,53.5,'the fifth note at 45.0 and four quiet chords'),(52,64,'breath in and lift'),(63,71.5,'widest view, then one high note'),(71,78.75,'held breath, whole phrase, last chord')]
    W=820;H=330; im=Image.new('RGB',(2*(W+90),4*(H+60)),(250,250,252)); d=ImageDraw.Draw(im)
    for i,(a,b,n) in enumerate(MM): X=70+(i%2)*(W+90); Y=26+(i//2)*(H+60); d.text((X,Y-22),n,font=F(16),fill=(30,30,40)); im.paste(spectrogram(seg(x,a,b),W,H,lo=-105,hi=-35),(X,Y)); axis(d,X,Y+H,W,0,a,b,1); fticks(d,X,Y,H)
    im.save(os.path.join(D,'moments.png'))
def church():
    """The church must be the quietest scene and still be heard on a phone, whose small speaker gives little below about 350 Hz."""
    hp=butter(4,350,'high',fs=SR,output='sos'); m={n:meanloud(seg(x,a,b)) for a,b,n in SC if n!='held breath'}; q=sorted(m,key=m.get); print(f'\nquietest scenes: {q[0]} {m[q[0]]:.1f}, then {q[1]} {m[q[1]]:.1f} LUFS'); assert q[0]=='church'
    for t,n in((45,'fifth note'),(46.40625,'chord 1'),(47.8125,'chord 2'),(49.6875,'chord 3'),(51.5625,'chord 4')): y=seg(x,t,t+.4); print(f'  {n:11s} {meanloud(y):6.1f} LUFS, phone band {meanloud(sosfilt(hp,seg(x,t-.1,t+.4))[:,int(.1*SR):]):6.1f}, evening air under it {meanloud(seg(stems["sound_effects"],t,t+.4)):6.1f}')
def onsets():
    """Compares when each note is heard with when it is written. Piano: the attack is measured inside the very recording each note uses, so chords cannot hide it."""
    pl=json.load(open(os.path.join(HERE,'played.json'))); print('\nonset times against the written score (ms)'); S={(b['m'],b['ly']):b for b in bank('piano')}; off={}
    for p in pl:
        if p['stem']!='piano' or (p['root'],p['layer']) in off: continue
        b=S[p['root'],p['layer']]; i=int((b['on']-.010)*SR); w=wav(b['p'])[:,max(0,i):i+int(.11*SR)]; e=np.sqrt(np.convolve((sosfilt(butter(2,150,'high',fs=SR,output='sos'),w)**2).sum(0),np.ones(144)/144,'same')); off[p['root'],p['layer']]=(np.flatnonzero(e>.3*e.max())[0]-min(480,480+i))/SR*1000
    d=np.array([1000*(p['played']-p['written']-p['roll'])+off[p['root'],p['layer']] for p in pl if p['stem']=='piano']); print(f'  piano, {len(d)} notes, {len(off)} different recordings: mean {d.mean():+.1f}, spread {d.std():.1f}, 95 in 100 within {np.percentile(abs(d-np.median(d)),95):.1f} of the middle, largest {abs(d-np.median(d)).max():.1f}')
    s=stems['pulse']; h=sosfilt(butter(2,[70,900],'band',fs=SR,output='sos'),s); e=np.sqrt(np.convolve((h**2).sum(0),np.ones(240)/240,'same')); d=[]; D_=[p for p in pl if p['stem']=='pulse']; T_=sorted({round(p['written'],4) for p in D_})
    for k,t in enumerate(T_):
        if (k and t-T_[k-1]<.12): continue
        i=int(t*SR); w=e[i-1920:i+2400]; lo=w[:960].mean(); j=w[960:].argmax()+960; c=np.flatnonzero(w[:j]<lo+.5*(w[j]-lo)); d.append((c[-1]-1920)/48) if w[j]>2.5*lo and c.size else None
    d=np.array(d); print(f'  drums, {len(d)} strokes that stand clear in the finished stem: median {np.median(d):+.1f}, middle 80% {np.percentile(d,10):+.1f} to {np.percentile(d,90):+.1f}; hand timing planned within {max(1000*abs(p["played"]-p["written"]) for p in D_):.1f}')
    i=int(45*SR); b=np.sqrt(np.convolve((stems['piano'][:,i-2400:i+2400]**2).sum(0),np.ones(48)/48,'same')); g=np.flatnonzero(b>3*b[:2000].max()); print(f'  the fifth note stands clear of the ringing before it at {45000+(g[0]-2400)/48:.1f} ms (written 45000)')
def string_tuning():
    print('\nstrings: pitch of held notes in the finished stem (cents), lines that no other line doubles'); st=stems['strings']; r=[]
    for a,b,ns in CHORDS:
        ns=[n for n in ns if n]
        for m in ns:
            if (b-a)<1.5 or m-12 in ns or m-19 in ns or m-24 in ns: continue
            y=seg(st,bt(a)+.35,min(bt(b)-.1,78)).sum(0); y=y*np.hanning(y.size); Z=np.abs(np.fft.rfft(y,1<<20))**2; f=np.fft.rfftfreq(1<<20,1/SR); w=abs(1200*np.log2(np.maximum(f,1)/hz(m)))<45; c=1200*np.log2(f[w]/hz(m)); r.append((c*Z[w]).sum()/Z[w].sum())
    r=np.array(r); print(f'  {len(r)} notes: mean {r.mean():+.1f}, spread {r.std():.1f}, largest {abs(r).max():.1f}')
def noise_floor():
    print('\nquietest 50 ms in places that should be near silence (dBFS rms): '+', '.join(f'{n} {min(20*np.log10(seg(x,a+i*.05,a+i*.05+.05).std()+1e-9) for i in range(int((b-a)/.05))):.0f}' for a,b,n in((0,.4,'before the first note'),(71.5,72.1,'held breath'),(78.55,78.75,'end'))))
    for k,s in stems.items(): h=sosfilt(butter(4,9000,'high',fs=SR,output='sos'),s); print(f'  {k:14s} above 9 kHz, tenth percentile {20*np.log10(np.percentile(np.sqrt((h[:,:h.shape[1]//2400*2400]**2).mean(0).reshape(-1,2400).mean(1)),10)+1e-9):.0f} dBFS')
OCT=[50,100,200,400,800,1600,3200,6400]
def octaves(y):
    X=np.fft.rfft(y,axis=1); f=np.fft.rfftfreq(y.shape[1],1/SR); e=[];c=[]
    for l in OCT: w=(f>=l)&(f<2*l); a,b=X[0,w],X[1,w]; ea,eb=(abs(a)**2).sum(),(abs(b)**2).sum(); e.append(10*np.log10(ea+eb+1e-20)); c.append(np.real((a*np.conj(b)).sum())/np.sqrt(ea*eb+1e-30))
    r=10*np.log10(np.mean([10**(e[i]/10) for i in(2,3)])); return [v-r for v in e],c
def beside_real(folder):
    """The same measurements on real recordings of real players, so 'sounds recorded' is a comparison and not an opinion."""
    import soundfile as sf,glob; from scipy.signal import resample_poly
    def rd(p): y,sr=sf.read(p,always_2d=True); y=y.T[:2]; return resample_poly(y,160,147,axis=1) if sr==44100 else resample_poly(y,1,2,axis=1) if sr==96000 else y
    print('\nbeside real recordings: level per octave (dB against 200 to 800 Hz) and likeness of left and right'); print(' '*34+' '.join(f'{o:5d}' for o in OCT)); W,H=860,300; rows=[]
    def show(n,y): e,c=octaves(y); print(f'  {n:32s}'+' '.join(f'{v:+5.0f}' for v in e)+'   |'+' '.join(f'{v:+.2f}' for v in c))
    for k,parts in(('strings',((15,33,'temple, flight'),(56,69,'rise'))),('piano',((15,33,'temple, flight'),(45,52.4,'church'),(72,78,'last blossom')))):
        for a,b,n in parts: show(f'score, {k}, {n}',seg(stems[k],a,b))
        for p in sorted(glob.glob(os.path.join(folder,k+'_*.flac'))): y=rd(p); show('REAL '+os.path.basename(p)[:-5],y); rows.append((k,os.path.basename(p)[:-5],y))
    im=Image.new('RGB',(2*(W+80),4*(H+50)),(250,250,252)); d=ImageDraw.Draw(im); g=lambda y:y/np.sqrt((y**2).mean())*.05
    pick=[('score, strings, temple',g(seg(stems['strings'],15,27)),0),('score, piano, last blossom',g(seg(stems['piano'],71.8,78.4)),1),('score, strings, rise',g(seg(stems['strings'],57,69)),0),('score, piano, church',g(seg(stems['piano'],44.8,52.4)),1)]
    for c,k in enumerate(('strings','piano')): pick+=[('REAL recording: '+n,g(seg(y,30,42 if not c else 37.6)),c) for kk,n,y in rows if kk==k][:2]
    seen=[0,0]
    for n,y,c in pick: r=seen[c]; seen[c]+=1; X=62+c*(W+80); Y=26+r*(H+50); d.text((X,Y-22),n,font=F(16),fill=(30,30,40)); im.paste(spectrogram(y,W,H,lo=-110,hi=-35),(X,Y)); axis(d,X,Y+H,W,0,0,y.shape[1]/SR,1); fticks(d,X,Y,H)
    im.save(os.path.join(D,'beside_real_recordings.png'))
if __name__=='__main__':
    numbers(); church(); balance(); tuning(); string_tuning(); onsets(); noise_floor(); clicks(); overview(); moments()
    R=os.path.join(LIB,'reference')
    if os.path.isdir(R): beside_real(R)
