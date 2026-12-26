"""Retime the supplied One Petal mix using the recorded score and speech mix settings.
Keep both input and output outside the repository, together with any listening copies.
"""
from pathlib import Path
import re
import argparse
import json
import subprocess
import numpy as np
from scipy import signal, ndimage as ndi
import soundfile as sf

SR = 48000
DURATION = 120
N = SR * DURATION
BEAT = 45000
ORIGINAL = (0.9,8.0,15.2,18.85,23.6,28.4,33.6,47.6,49.45,57.6,62.8,67.9,73.55,76.65)

def samples(s): return round(s*SR)
def amp(d): return 10.**(d/20)
def db(x): return 20*np.log10(np.maximum(x, 1e-12))
def ramp(n): return .5-.5*np.cos(np.linspace(0.,np.pi,n))
def rms(x): return float(np.sqrt(np.mean(x*x)))

def read(p, mono=False):
    x, rate = sf.read(p)
    if rate != SR or x.shape[1:] != (() if mono else (2,)):
        raise ValueError("Check input sample rate and channels")
    return x

def filtered(x):
    x=signal.lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0)
    return signal.lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x,axis=0)
def level(x):
    y=filtered(x)
    return -.691+10*np.log10(np.sum(np.mean(y**2,axis=0))*(2 if y.ndim==1 else 1)+1e-20)

def ducks(env, start, end, gain, attack=.45, release=1.9):
    b=max(0,start-samples(attack))
    e=min(len(env),end+samples(release))
    env[b:start]=np.minimum(env[b:start],gain*ramp(start-b))
    env[start:end]=np.minimum(env[start:end],gain)
    env[end:e]=np.minimum(env[end:e],gain*ramp(samples(release))[::-1][:e-end])

def ff(x, filt):
    channels=1 if x.ndim==1 else 2
    r=subprocess.run(['ffmpeg','-nostdin','-nostats','-v','error','-filter_threads','1','-threads','1',
          '-f','f32le','-ar',str(SR),'-ac',str(channels),'-i','pipe:0','-af',filt,
          '-threads','1','-f','f64le','-ar',str(SR),'-ac',str(channels),'pipe:1'],
          input=x.astype('<f4').tobytes(),stdout=subprocess.PIPE,check=True)
    y=np.frombuffer(r.stdout,dtype='<f8')
    return y if channels==1 else y.reshape(-1,2)

def peak(x):
    y=ff(x,'aresample=192000,alimiter=limit=0.86:attack=4:release=90:level=false:latency=true,aresample=48000')
    return np.pad(y[:len(x)],((0,max(0,len(x)-len(y))),(0,0)))

def hall_gain(src,wet):
    return amp(level(src)-23-level(wet))

def extract(score,mix,takes,ir):
    """Recreate the known backing track and undo the original mono room send."""
    assert len(score)==len(mix)==84*BEAT
    duck=np.zeros(len(score))
    lines=[]
    for i,(take,t) in enumerate(zip(takes,ORIGINAL,strict=True)):
        a=int(t*SR)-int(.1*SR)
        b=a+int((take[2]+.12)*SR)-max(0,int((take[1]-.1)*SR))
        music=level(score[a:b])
        target=np.interp(music,[-26,-10],[-20.5,-13.2])+(2.5 if i==len(takes)-1 else 0)
        ducks(duck,a,b,min(0.,target-7-music))
        lines.append((a,b))
    bed=peak(.25*score*amp(duck)[:,None])*4
    # The dry voice and the measured hall are mono. The stereo difference therefore
    # carries the actual gain, including any short reductions by the original limiter.
    side=bed[:,0]-bed[:,1]
    raw=mix[:,0]-mix[:,1]
    m=(np.abs(side)>.007)
    gain_db=round(float(db(np.median(raw[m]/side[m]))),1)
    side*=amp(gain_db)
    vol=ndi.uniform_filter1d(raw*side,49)/np.maximum(1e-16,ndi.uniform_filter1d(side*side,49))
    vol=np.where(vol>.9999,1.,np.clip(vol,.2,1.))
    mono=mix.mean(1)/amp(gain_db)/vol-bed.mean(1)
    if not np.isfinite(mono).all() or db(rms(raw-side*vol))>-65:
        raise ValueError('Mix and score do not appear to be aligned')
    # The original room return was normalized relative to the *dry* dialogue.
    # Solve the short echo filter in the frequency domain and refine the gain.
    x=mono.copy()
    n=len(x)+len(ir)
    src=np.fft.rfft(mono,n)
    wet=np.fft.rfft(ir,n)
    for _ in range(3):
        g=hall_gain(x,signal.oaconvolve(x,ir)[:len(x)])
        x=np.fft.irfft(src/(1.+g*wet),n)[:len(x)]
    outside=np.ones(len(x),bool)
    for a,b in lines:outside[a:b]=False
    if not np.isfinite(x).all() or db(rms(x[outside]))>-65:
        raise ValueError('Check mix version and take timing')
    return [x[a:b].copy() for a,b in lines]

def lengthen(x, factor):
    """Lengthen held voiced sounds by repeating matched pitch cycles with short fades.
    The original pitch, consonants and pauses stay intact. Silence is never synthesized.
    """
    if factor==1.:return x.copy()
    wish=round(len(x)*(factor-1))
    half=samples(.006)
    low=samples(.0032)
    high=samples(.0144)
    step=samples(.003)
    # Match on the waveform and its derivative. Unvoiced attacks score poorly.
    wave=x+.3*np.gradient(x)
    energy=np.concatenate(([0],np.cumsum(wave**2)))
    floor=max(1e-8,rms(x)**2*.006)
    intervals=[]
    for j in range(high+half,len(x)-half,step):
        a=j-half
        b=j+half
        e=energy[b]-energy[a]
        if e<2*half*floor:continue
        s=wave[a:b]
        corr=signal.correlate(wave[a-high:b-low],s,mode='valid',method='fft')
        denom=(energy[b-high:b-low+1]-energy[a-high:a-low+1])+e
        corr=2*corr/np.maximum(denom,1e-14)
        # Favor the shortest comparably good period.
        i=int(np.argmax(corr+np.linspace(0,.025,len(corr))))
        period=high-i
        if corr[i]>.72 and 1<i<len(corr)-2:
            intervals.append((j,period,corr[i]))
    use=[]
    count=0
    for gap in [.034,.024,.017,.013]:
        for j,d,score in sorted(intervals,key=lambda s:(-s[2],s[0])):
            if count>=wish-samples(.003):break
            if any(abs(j-p)<samples(gap) for p,_ in use):continue
            if count+d>wish+samples(.004):continue
            if gap>.016 and score<.92:continue
            use.append((j,d))
            count+=d
    chunks=[]
    idx=0
    t=ramp(2*half)
    for j,period in sorted(use):
        a=j-half;b=j+half
        assert a>=idx
        chunks.extend([x[idx:a],x[a:b]*(1-t)+x[a-period:b-period]*t])
        idx=b-period
    y=np.concatenate(chunks+[x[idx:]])
    assert len(y)==len(x)+count
    return y

# Phrase, time in the recovered line, time out, new spoken start, expansion, trim dB
# A small amount of lead-in remains before the first consonant on each phrase.
LINES = [
(1,0,None,.9,1.00,0),
(2,0,None,8.,1.,0),
(3,0,None,15.2,1.12,0),
(4,0,None,20.35,1.13,0),
(5,0,1.207,27.4,1.18,0),
(5,1.207,None,31.90,1.18,0),
(6,0,.763,39.4,1.14,0),
(6,.763,None,44.27,1.17,0),
(7,0,None,52.3,1.18,0),
(8,0,None,66.55,1.12,0),
(9,0,None,68.85,1.09,0),
(10,0,None,77.2,1.15,0),
(11,0,None,85.5,1.16,0),
(12,0,None,98.55,1.18,0),
(13,0,None,112.6,1.15,0),
(14,0,None,117.45,1.17,0)
]

def pieces(lines):
    for i,cut,stop,time,factor,trim in LINES:
        x=lines[i-1]
        start=samples(cut)
        end=len(x) if stop is None else samples(stop)
        part=x[start:end].copy()
        if cut:part[:samples(.014)]*=ramp(samples(.014))
        if stop:part[-samples(.012):]*=ramp(samples(.012))[::-1]
        lead=.1 if cut==0 else .03
        y=lengthen(part,factor)
        if i==14:
            # Give the final invitation a little more room, one speaker throughout.
            y=lengthen(lengthen(y,1.14),1.14)
        p=samples(time-lead)
        yield i,p,y,trim

# Musical time in the supplied 64 BPM score. Source phrases keep their original
# tempo, pitch, stereo phase, room and played timing inside each phrase.
# New beat, source beat, start/end gain in dB, crossfade in seconds, upper shelf.
CUTS = [
    (0,   0,   0,  0,   0,    0),  # atoms, release and temple
    (22, 58,   5,  6, .22,   0),  # hold the temple
    (26, 22,  -2, -1, .24,   0),  # ascent to the wall
    (31, 66,  -2, -1, .16,  -2),
    (35, 27,  -3,  0, .18,   0),  # desert
    (38, 64,   1, -1, .17,   0),
    (42, 30,  -2, -2, .16,   0),  # tower
    (45, 22,   0, -1, .18,  -3),  # ocean crossing
    (50, 66,  -2, -1, .19,  -3),
    (52, 32,  -1,  0, .205,  0),  # canyon, Strip, fifth note and lift
    (88, 16,  -2, -3, .24,  -5),  # reprise as Earth recedes
    (95, 60,   3, -2, .24,   0),  # spiral to the widest view
]
def tone(x,hz,kind='lowpass',order=2):
    return signal.sosfilt(signal.butter(order,hz,fs=SR,btype=kind,output='sos'),x,axis=0)
def faded(x,n,m):
    y=x.copy()
    if n:y[:n]*=ramp(n)[:,None]
    if m:y[-m:]*=ramp(m)[::-1,None]
    return y

def garden(score):
    """Return the original leaves and breeze as a quiet, distant daylight layer."""
    # The bubbles have ended by 9.4. Remove the low held string note, then
    # attenuate tonal peaks so only the upper stereo air of the leaves remains.
    air=score[samples(9.525):samples(11.135)]
    bed=tone(tone(air,700,'highpass',6),8100,'lowpass',2)[samples(.025):]
    bed/=rms(bed)
    opts=dict(nperseg=3072,noverlap=2688,fs=SR)
    _,_,spec=signal.stft(bed.T,**opts)
    mag=np.sqrt(np.mean(abs(spec)**2,axis=0))
    ref=ndi.percentile_filter(mag,40,(17,7))
    ref=ndi.gaussian_filter(ref,(4.,2.))
    mask=np.minimum(1.,(1.4*ref/np.maximum(mag,1e-9))**1.4)
    _,bed=signal.istft(spec*mask,**opts)
    bed=bed.T[:len(air)-samples(.025)]
    bed/=rms(bed)
    power=ndi.uniform_filter1d(np.mean(bed*bed,axis=1),samples(.12))
    bed/=np.maximum(.06,power)[:,None]**.41
    out=np.zeros((samples(16.5),2))
    # Stagger the tree bursts between the two sides of the entrance.
    rng=np.random.default_rng(239)
    for j in range(60):
        start=rng.integers(samples(.72))
        n=rng.integers(samples(.58),samples(.84))
        u=signal.resample_poly(bed[start:start+n],rng.integers(18,27),20,axis=0)
        n=len(u)
        if j%2:u=u[:,::-1]
        if j%5 in (1,4):u=u[::-1]
        t=samples(.254*j+rng.uniform(0,.198))
        out[t:t+n]+=faded(u,n//2,n//2)
    power=ndi.uniform_filter1d(np.mean(out*out,axis=1),samples(.28))
    out/=np.maximum(.065,power)[:,None]**.37
    out*=amp(-54-level(out))
    return faded(out,samples(1.65),samples(2.15))

def sustain(x,tail=.22):
    """Let a played chord ring beyond a splice using its strongest matching lag."""
    k=samples(tail)
    left=samples(.022)
    mono=x.mean(1)
    a=samples(.105)
    b=samples(.355)
    last=mono[-left:]
    before=mono[-b-left:-a]
    dot=signal.correlate(before,last,mode='valid',method='fft')
    sums=np.cumsum(np.r_[0,before**2])
    norm=sums[left:]-sums[:-left]+np.sum(last**2)
    period=b-int(np.argmax(dot/np.maximum(norm,1e-12)))
    delayed=x[-period-left:][:left+k].copy()
    while len(delayed)<k+left:
        delayed=np.vstack((delayed,delayed[-period:]))
    delayed=delayed[:k+left]
    t=ramp(left)[:,None]
    delayed[:left]=x[-left:]*(1-t)+delayed[:left]*t
    return delayed

def recut(score,ir):
    music=np.zeros((N,2))
    for j,(new,old,g1,g2,blade,soft) in enumerate(CUTS):
        end=CUTS[j+1][0] if j+1<len(CUTS) else 111.86
        pre=samples(blade)
        pre+=samples(.020) if pre else 0
        n=round(new*BEAT)-pre; m=round(end*BEAT)
        a=round(old*BEAT)-pre
        part=score[a:a+m-n].copy()
        if soft:
            low=tone(part,4300)
            part=amp(soft)*part+(1-amp(soft))*low
        if new==22:
            # Remove the breath that belongs only to the lift.
            low=tone(part,1150,order=4)
            blend=np.interp(np.arange(len(part))/SR,[0,.45,1.5],[0,0,1])[:,None]
            part=part*blend+(1-blend)*low
        part*=amp(np.linspace(g1,g2,len(part)))[:,None]
        if pre:
            # Continue the outgoing harmony through the attack of the new one.
            ahead=round(new*BEAT)-samples(.019)
            old=music[ahead-samples(.4):ahead]
            tail=sustain(old)
            music[ahead-samples(.022):ahead-samples(.022)+len(tail)]=tail
            t=ramp(pre+samples(.136))
            part[:len(t)]*=np.sqrt(t)[:,None]
            part[:len(t)]+=music[n:n+len(t)]*np.sqrt(1.-t)[:,None]
        music[n:m]=part
    # The great pullback comes to rest. Carry a faint, natural hall tail while
    # the point of light closes, then let the first soft chord find the blossom.
    n=round(111.86*BEAT)
    music[n-samples(.22):n]*=ramp(samples(.22))[::-1,None]
    k=samples(3); tail=signal.oaconvolve(music[n-k:n],ir[:,None],axes=0)
    y=n-k
    tail=faded(tail,samples(1.9),samples(.24))
    music[y:y+len(tail)]+=tail*amp(-24)
    # The quiet four chords from the invitation return in daylight. Filter out
    # the evening insects and start the last full piano statement on beat 121.
    n=round(114*BEAT)-samples(.12)
    z=score[round(49.5*BEAT)-samples(.12):round(55.92*BEAT)]
    z=tone(z,3100,order=8)
    tail=sustain(z[-samples(.45):],.78)
    z=np.vstack((z[:-samples(.022)],tail))
    z=faded(z,samples(.105),samples(.87))
    music[n:n+len(z)]+=z*amp(2.4)
    k=round(121*BEAT)-samples(.18)
    music[k:]+=faded(score[77*BEAT-samples(.18):],samples(.13),0)
    # Air returns before the caption. Finish with an actual short silence.
    day=garden(score)
    music[samples(103.5):]+=day
    return music

def dialog(music,lines,ir):
    dry=np.zeros(N)
    dips=np.zeros(N)
    report=[]
    for i,p,y,trim in pieces(lines):
        q=p+len(y)
        bed=level(music[p:q])
        target=np.interp(bed,[-26,-16,-10],[-20.0,-15.9,-14.3])+trim
        if i==14:target=-17.75
        if i==12:target=-14.25
        d=min(0.,target-7.5-bed)
        if i==12:
            ducks(dips,p,q,d,attack=1.02,release=1.18)
        else:
            ducks(dips,p,q,d,attack=.55,release=1.65)
        dry[p:q]+=y*amp(target-level(y))
        actual=np.flatnonzero(np.abs(y)>amp(-46))
        report.append(dict(line=i, start=round((p+actual[0])/SR,4),
                      end=round((p+actual[-1])/SR,4), music_duck_db=round(float(d),2),
                      voice_loudness_before_mastering=round(float(target),1)))
    wet=signal.oaconvolve(dry,ir)[:N]
    speech=dry+hall_gain(dry,wet)*wet
    return music*amp(dips)[:,None]+speech[:,None],report

def meter(x):
    r=subprocess.run(['ffmpeg','-v','info','-hide_banner','-nostdin','-nostats','-filter_threads','1','-threads','1',
        '-f','f32le','-ac','2','-ar',str(SR),'-i','pipe:0','-af','ebur128=peak=true',
        '-threads','1','-f','null','-'],input=x.astype('<f4').tobytes(),stderr=subprocess.PIPE,check=True)
    log=r.stderr.decode('utf8','replace')
    return float(re.findall(r'I:\s+(-?[0-9.]+) LUFS',log)[-1]),float(re.findall(r'Peak:\s+(-?[0-9.]+) dBFS',log)[-1])

def finish(mixed,original,report,output):
    raw,peak_in=meter(mixed)
    print('Raw program',raw,peak_in,flush=True)
    gain=-16-raw
    audio=peak(mixed*amp(gain))
    # Preserve the original release, first two lines and their surroundings.
    a=samples(12.5)
    b=samples(14.5)
    t=ramp(b-a)[:,None]
    audio[:a]=original[:a]
    audio[a:b]=original[a:b]*(1.-t)+audio[a:b]*t
    audio[-samples(.1):]=0.
    assert audio.shape==(N,2) and np.isfinite(audio).all() and np.max(np.abs(audio))<1
    sf.write(output,audio,SR,subtype='PCM_24')
    saved=read(output)
    assert np.array_equal(saved[:a],original[:a])
    loud,tp=meter(saved)
    print('Delivery',loud,tp,flush=True)
    audit=dict(seconds=DURATION,frames=DURATION*24,sample_rate=SR,samples=N,
        lufs=loud,dBTP=tp,anchors=report)
    output.with_suffix('.json').write_text(json.dumps(audit,indent=2)+'\n')
    if not(-16.6<=loud<=-15.4 and tp<=-1.0):
        raise ValueError("Check integrated loudness and intersample peak")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mix',type=Path,required=True,help="Original 78.75 second stereo WAV")
    parser.add_argument('--out',type=Path,required=True,help="New private WAV file")
    parser.add_argument('--music',type=Path,default=Path(__file__).resolve().parent,
                        help="Directory containing the original score and mixing data")
    a=parser.parse_args()
    if a.out.suffix.lower()!='.wav' or a.out.exists() or a.out.with_suffix('.json').exists():
        raise ValueError("Choose an unused .wav filename")
    if any((p/'.git').exists() for p in a.out.resolve().parents):
        raise ValueError("Keep the private soundtrack outside version control")
    original=read(a.mix)
    score=read(a.music/'score.wav')
    ir=read(a.music/'voice/hall.wav',mono=True)[:samples(1.4)]
    takes=json.loads((a.music/'voice/takes.json').read_text())['together']
    lines=extract(score,original,takes,ir)
    music=recut(score,ir)
    mixed,report=dialog(music,lines,ir)
    assert all(x['end']<y['start'] for x,y in zip(report,report[1:]))
    assert len(set(r['line'] for r in report))==14 and len(report)==16
    a.out.parent.mkdir(parents=True,exist_ok=True)
    finish(mixed,original,report,a.out)

if __name__=='__main__':
    main()
