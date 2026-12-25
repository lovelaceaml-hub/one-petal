"""Puts one voice over the score. python mix.py <name> [--out DIR]   Reads voice/takes.json (which take of each line to use) and voice/original/*.mp3.
The score is lowered only under each line, just enough for the words to be clear, and comes back slowly. No line plays while the petal lands at 45.0 s."""
import argparse,json,os,subprocess,numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,lfilter,resample_poly
import soundfile as sf
H=os.path.dirname(os.path.abspath(__file__)); a=argparse.ArgumentParser(); a.add_argument('name'); a.add_argument('--out',default=H); A=a.parse_args(); SR=48000
START=[0.9,8.0,15.2,18.85,23.6,28.4,33.6,47.6,49.45,57.6,62.8,67.9,73.55,76.65]      # seconds in the film
GAP=7.0      # the voice stands at least this many loudness units over the music
def load(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True,check=True).stdout,'f4').astype('f8')
def kw(x):   # loudness weighting of ITU-R BS.1770 at 48 kHz
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0); return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x,axis=0)
def lufs(x): # mean loudness of a short piece, stereo counts both sides
    y=kw(x); p=np.sum(np.mean(y**2,axis=0)) if y.ndim>1 else 2*np.mean(y**2); return -.691+10*np.log10(p+1e-12)
T=json.load(open(H+'/takes.json'))[A.name]; score,sr=sf.read(H+'/../score.wav'); assert sr==SR; N=len(score); voice=np.zeros((N,2)); duck=np.zeros(N); rep=[]; end=0
hp=butter(2,85,'high',fs=SR,output='sos'); src={}
def piece(f,t0,t1):
    if f not in src: src[f]=sosfiltfilt(hp,load(f'{H}/original/{f}'))
    i0=max(0,int((t0-.10)*SR)); x=src[f][i0:int((t1+.12)*SR)].copy(); n=int(.02*SR); m=int(.10*SR); x[:n]*=np.linspace(0,1,n); x[-m:]*=np.linspace(1,0,m)**2
    env=np.sqrt(sosfilt(butter(1,12,'low',fs=SR,output='sos'),x**2).clip(1e-10)); lv=20*np.log10(env/np.sqrt(np.mean(x**2))); x*=10**(-np.clip(lv-1,0,None)*.4/20)   # evens out the loudest syllables by a third
    return x
for k,(L,s) in enumerate(zip(T,START)):
    if isinstance(L,dict):   # everyone says this line: each at its own side, joined on the S of "see", equally loud
        parts=[]; late=max([.445]+[c[5] for c in L['all']])
        for f,t0,t1,pan,_,hiss in L['all']:
            y=piece(f,t0,t1); y=y*10**((-20-lufs(y))/20); off=int(round((late-hiss)*SR)); y=np.r_[np.zeros(off),y]; th=(pan+1)*np.pi/4; parts.append(np.stack([y*np.cos(th),y*np.sin(th)],1))
        n=max(map(len,parts)); x=sum(np.pad(y,((0,n-len(y)),(0,0))) for y in parts); t0,t1=0,n/SR-.22
    else: f,t0,t1=L[:3]; x=piece(f,t0,t1); x=np.stack([x,x],1)
    p=int(s*SR)-int(.10*SR); q=min(N,p+len(x)); x=x[:q-p]; mus=lufs(score[p:q]); want=np.interp(mus,[-26,-10],[-20.5,-13.2])+(4.0 if isinstance(L,dict) else 2.5 if k==len(T)-1 else 0); x*=10**((want-lufs(x))/20); voice[p:q]+=x
    d=min(0,(want-GAP)-mus); u=np.zeros(N); at=int(.45*SR); re=int(1.9*SR); b0=max(0,p-at); u[b0:p]=.5-.5*np.cos(np.linspace(0,np.pi,p-b0)); u[p:q]=1; r1=min(N,q+re); u[q:r1]=(.5+.5*np.cos(np.linspace(0,np.pi,re)))[:r1-q]; duck=np.minimum(duck,d*u)
    assert s>=end+.2,(k,s,end); end=s+(t1-t0); rep.append([k+1,s,round(end,2),round(float(mus),1),round(float(d),1),round(float(want),1)])
mus=score*10**(duck/20)[:,None]; v=voice
ir=H+'/hall.wav'
if os.path.exists(ir):
    from scipy.signal import fftconvolve
    r,_=sf.read(ir); r=r[:int(1.4*SR)]; r=r if r.ndim>1 else np.stack([r,r],1); w=np.stack([fftconvolve(voice.mean(1),r[:,c])[:N] for c in (0,1)],1); w*=10**((lufs(v)-23-lufs(w))/20); v=v+w
mix=mus+v; import re,tempfile; TMP=tempfile.mktemp('.wav')
def meter(x):
    sf.write(TMP,x,SR,subtype='FLOAT'); t=subprocess.run(['ffmpeg','-hide_banner','-i',TMP,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; os.remove(TMP); return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',t)[-1]),float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',t)[-1])
I,P=meter(mix); g=-16-I; mix*=10**(g/20)
sf.write(TMP,mix,SR,subtype='FLOAT'); mix=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',TMP,'-af','aresample=192000,alimiter=limit=0.86:attack=4:release=90:level=false:latency=true,aresample=48000','-f','f64le','-ac','2','-'],capture_output=True,check=True).stdout,'f8').reshape(-1,2)[:N].copy()   # catches only the few highest peaks
mix=np.pad(mix,((0,N-len(mix)),(0,0))); I,P=meter(mix); os.makedirs(A.out,exist_ok=True)
sf.write(f'{A.out}/mix_{A.name}.wav',mix,SR,subtype='PCM_24'); sf.write(f'{A.out}/voice_{A.name}.wav',v*10**(g/20),SR,subtype='PCM_24')
print(A.name,'loudness',I,'LUFS, true peak',P,'dBFS, length',N/SR); print('line start end music duck voice'); [print(*r) for r in rep]
