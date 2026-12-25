"""One Petal: the score and sound. Recorded instruments, one measured concert hall and field recordings, played by code from the written score.
  build.py                               builds score.wav, stems/*.wav, cues.json and cues.csv in this folder
  build.py --start F0 --end F1 --out DIR also saves the sound of frames F0 up to F1 as DIR/score_F0_F1.wav (uses score.wav if it exists)
D major, 64 beats per minute. Beat 0 is 0.0 s and one beat is 0.9375 s, so bar lines are the film's own bar lines.
Needs ../assets/audio (made once by prep.py, sources and licences in ../assets/SOURCES.csv). The first version, all synthesized, is build_synth.py and score_synth.wav."""
import os,sys,json,csv,wave,time,argparse
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)]
import numpy as np
import spec
from synth import *
from play import *
N=round(spec.DUR*SR); BEAT=60/spec.BPM; TAIL=N+6*SR
bt=lambda b:b*BEAT
sec=lambda t:t/BEAT
CUES=[]
def cue(t,kind,what): CUES.append(dict(time=round(float(t),4),frame=spec.fr(t),beat=round(float(t/BEAT),3),kind=kind,what=what))

# ============================================================ THE SCORE
# The phrase, one note for each petal: F#4 B4 A4 E5 and then D5, the home note. D5 is held back until 45.0 s:
# before that no top line lands on it, and at Paris the rising line steps from C#5 straight over D5 to F#5.
PHRASE=[(66,0),(71,.5),(69,1),(76,2),(74,3)]         # (note, beats after the phrase begins)

# (from beat, to beat, [notes low to high]). Bass climbs D E F# G A B from the temple to Paris and turns back.
# From Las Vegas outward it climbs again and this time reaches the upper D at 67.5 s, the widest view.
CHORDS=[(12,14,[43,50,59,66,69]),(14,16,[45,55,62,64,71]),                                  # petal lets go: G, then A held open
 (16,18,[38,50,57,62,66,69]),(18,20,[38,50,59,62,67,71]),                                    # temple: D, G over D
 (20,22,[40,47,55,62,67,71]),(22,24,[42,50,57,62,66,69]),                                    # Em7, D over F#
 (24,27,[43,50,59,62,67,71]),(27,30,[45,52,57,61,69,73]),(30,32,[47,54,57,62,69,78]),        # Great Wall G, Giza A, Paris Bm7
 (32,33,[49,54,57,64,69,76]),(33,35,[43,50,59,62,66,71]),(35,36,[43,50,58,64,67,70]),        # sun goes down: F#m7, G, G minor 6
 (36,38,[42,50,57,62,66,69]),(38,40,[None,50,57,62,66,69]),                                  # the Strip: D over F#, then the bass is gone
 (40,42,[None,None,59,62,66,None]),(42,44,[None,None,59,None,66,None]),(44,45.6,[None,None,57,None,64,None]),
 (56,58,[38,50,57,None,None,None]),(58,60,[38,50,57,62,66,None]),                            # lift: D wakes up
 (60,62,[40,47,55,62,67,None]),(62,64,[42,50,57,62,66,69]),(64,66,[43,50,59,62,67,71]),
 (66,68,[45,52,57,64,69,73]),(68,70,[47,54,62,66,69,74]),(70,72,[49,57,61,64,69,76]),
 (72,73,[38,50,57,66,69,74]),(73,74,[45,52,57,64,69,73]),(74,74.35,[43,50,59,62,67,None]),
 (77.9,79,[43,50,59,62,None,None]),(79,80,[45,52,57,61,None,None]),(80,84.5,[38,50,57,62,66,None])]
# violins sing the phrase in octaves at the widest view and its last note is the one high note that stays
HIGH=[(71,71.5,78),(71.5,72,83),(72,73,81),(73,74,88),(74,75.95,86)]

def part_lines():
    """Turn chords into six legato lines: a note shared by neighbouring chords is held, not bowed again."""
    lines=[[] for _ in range(6)]
    for a,b,ns in CHORDS:
        for p,m in enumerate(ns+[None]*(6-len(ns))):
            if m is None: continue
            L=lines[p]
            if L and L[-1][2]==m and abs(L[-1][1]-a)<1e-6: L[-1][1]=b
            else: L.append([a,b,m])
    return lines

def piano_score():
    """List of (beat, note, velocity, beats until damped, where the beat sits: 0 exact)."""
    P=[]; add=lambda b,m,v,d,h=0:P.append((b,m,v,d,h))
    def chord(b,ms,v,d,roll=.03):
        for i,m in enumerate(ms): add(b,m,v*(1 if i in(0,len(ms)-1) else .82),d,roll*i)
    def phrase(b,k=5,v=.4,octave=0,d=None,shape=(.92,.96,1,1.06,1.0)):
        for i,(m,o) in enumerate(PHRASE[:k]): add(b+o,m+octave,v*shape[i],(d if d else (3.6-o if i<3 else 3.4)))
    # opening: four notes, the last one sinks under water
    phrase(2,4,.32)
    P[-1]=(P[-1][0],P[-1][1],.33,6.5,0)
    # petal and temple
    chord(12,[55,62],.20,2); chord(14,[57,64],.20,2)
    chord(16,[38,50,57,66],.36,2,.035); chord(18,[50,59,67],.26,2)
    phrase(19,4,.40,d=2.0); chord(20,[40,55],.27,2)
    # flight: easy triplets that rise with each landmark
    arp={22:([57,62,66,69],6,.24),24:([59,62,67,69,71],9,.27),27:([61,64,69,71,73],9,.29),30:([62,66,69,73,76],6,.30),32:([61,64,69,76],3,.23),
         33:([59,62,66,71],6,.22),35:([58,64,67,70],3,.20)}
    pat=[0,1,2,3,-1,3,2,3,1]
    for b,(ns,k,v) in arp.items():
        for i in range(k):
            m=ns[min(pat[i],len(ns)-1)]; add(b+i/3,m,v*(1.12 if i==0 else (.80 if i%3 else .92)),max(1.,(k-i)/3+.15))
    for b,lo,hi,v in((22,42,None,.27),(24,43,71,.34),(27,45,73,.33),(30,47,78,.35),(33,43,71,.27)):
        add(b,lo,v*.85,2.6)
        if hi: add(b,hi,v,2.6,.012)
    # the Strip: fewer and fewer notes, then the four notes again, left open
    chord(36,[42,57,66],.21,2.6); add(38,69,.21,2); chord(40,[59,66],.19,1.9)
    phrase(42,4,.27); P[-1]=(P[-1][0],P[-1][1],.29,3.0,0)
    # the fifth note, alone. Then four quiet chords with air between them
    add(48,74,.37,5.2)
    for b,ns in((49.5,[43,50,59,67]),(51,[42,50,57,66]),(53,[40,52,59,64]),(55,[38,50,57,66])):
        for i,m in enumerate(ns): add(b,m,(.13,.15,.165,.20)[i]*(1.14 if b==53 else 1),.92,.03*i)
    # lift and build
    chord(58,[50,57,62],.17,2); chord(60,[40,55,62],.20,2); chord(62,[42,57,62,69],.23,2)
    arp2={64:([59,62,67,71],.23),66:([57,64,69,73],.27),68:([62,66,69,74],.32),70:([61,64,69,76],.36)}
    for b,(ns,v) in arp2.items():
        for i in range(6): add(b+i/3,ns[[0,1,2,3,2,1][i]],(v+.02*i/6)*(1.1 if i==0 else .84),max(1.,(6-i)/3+.1))
        add(b,{64:43,66:45,68:47,70:49}[b],v*.95,2.1)
    phrase(71,5,.34,d=None); phrase(71,5,.38,octave=12)
    P[:]=[(b,m,v,(74.05-b if 71<=b<74 and m!=74 else d),h) for b,m,v,d,h in P]
    P[:]=[(b,m,v,(.9 if (b==74 and m<80) else d),h) for b,m,v,d,h in P]
    for b,ns,v,d in((72,[38,45,50,57],.30,1),(73,[45,52,57,61],.28,1),(74,[43,50,59],.25,.5)): chord(b,ns,v,d,.012)
    for b,ns in((72,[62,66]),(73,[64,69])):
        for i in range(3): add(b+i/3,ns[i%2],.34,1-i/3)
    # home: the whole phrase, soft, and one last chord
    phrase(77,5,.275,d=None,shape=(.92,.95,1,1.02,1.0))
    P[-1]=(80,74,.29,9,.02)
    chord(78,[55,59],.17,1); chord(79,[57,61],.165,1); chord(80,[38,45,57,62,66],.185,9,.028)
    return P

# ============================================================ RENDER EACH STEM (level curves are in dB)
PLAYED=[]                                            # every piano note and drum stroke with its written and its played time, for check.py
def human(rng,sd=.0045,most=.012): return float(np.clip(rng.normal(0,sd),-most,most))
def split(x,g_spot,g_hall): return x*g_spot,x*g_hall
def spread(y,p,width):
    """Seat a stereo recording at p (left -1 to right 1), keeping some of its own width."""
    M,S=(y[0]+y[1])/2,(y[0]-y[1])/2; a=pan(M,p); return np.stack([a[0]+width*S,a[1]-width*S])

PIANO_EQ=[(230,-.5,1.4),(1500,2.5,2.0),(4200,2.,2.2)]
PEDAL=[2,12,14,16,18,20,22,24,27,30,32,33,35,36,38,40,42,48,49.5,51,53,55,58,60,62,64,66,68,70,72,73,74,77,78,79,80]
def make_piano():
    """Yamaha C5 grand, close microphones, stage left of centre, lid turned to the hall."""
    rng=np.random.default_rng(5); P=Piano(rng); x=np.zeros((2,TAIL)); mech=np.zeros((2,TAIL))
    for b,m,v,d,h in sorted(piano_score()):
        j=0. if b==48 else human(rng)                                                     # the fifth note lands exactly on the picture
        t=max(0,bt(b)+h+j); v=v*(1+.045*rng.standard_normal()); y=P.note(m,v,bt(d),t); add(x,round((t-.010)*SR),y); PLAYED.append(dict(stem='piano',midi=m,written=bt(b),roll=h,played=t,vel=round(v,3),root=P.used[0],layer=P.used[1],trim=float(P.used[2])))
        if d<7: r=round((t+bt(d)-.01)*SR); add(mech,r,P.key_up(m,v,bt(d))); add(mech,r,P.damper(m,v,bt(d)))
    for b in PEDAL:
        if b not in(2,12,48,58,77): add(mech,round((bt(b)+.035)*SR),P.pedal(False))      # foot up as the new harmony sounds, down again just after
        add(mech,round((bt(b)+(-.42 if b in(2,12,48,58,77) else .20)+rng.normal(0,.02))*SR),P.pedal(True))
    ring=strings_ringing(rng); r=np.stack([fftconvolve(x.sum(0)*.7,h)[:TAIL] for h in ring]); x=x+r*db(-31)*curve([(0,0),(69.8,0),(70.5,-34),(72.1,-34),(72.3,0),(78.75,0)],TAIL)
    x=eq(x,bells=PIANO_EQ,hp=30)+eq(mech,hp=45,lp=5200)*curve([(0,-3),(44,-3),(44.8,1),(52,1),(54,-3),(78.75,-3)],TAIL)
    x*=curve([(0,0),(44,0),(44.6,-1.),(45.6,-1.6),(52.3,-1.3),(54,0),(78.75,0)],TAIL)
    wet=curve([(0,-1),(11,-1.5),(15,-4),(33,-4),(44,-2.5),(44.9,-6.5),(52.4,-6),(54,-3.5),(67,-2.5),(71,0),(74,-2),(78.75,-1.5)],TAIL)
    return centre_lows(x+HALL(6,(x*wet).sum(0)*.62),200,-6)

STR_DYN=[(0,-60),(11.05,-60),(11.25,-14),(12.6,-10),(14.6,-8.5),(15.4,-5.0),(17,-5.4),(18.75,-6.4),(20.4,-7.0),(22.4,-6.6),(23.3,-5.2),(25.1,-6.2),(26.1,-4.8),(27.9,-5.8),(28.9,-4.2),(30,-6.0),(31.6,-7.5),(33.5,-9),
 (34.6,-11.5),(37.5,-14.5),(41,-17),(42.4,-20.5),(43.6,-32),(44.3,-60),(52.6,-60),(53.4,-21),(55,-15.5),(56.25,-13.5),(60,-10.5),(63.75,-7.6),(66.0,-4.8),(67.0,-2.6),(69.3,-2.4),(69.75,-5.8),(70.2,-17),(70.7,-38),(71.2,-60),(71.6,-60),
 (72.6,-60),(73.3,-16),(75.2,-11.5),(76.2,-13.5),(77.6,-24),(78.5,-46),(78.75,-60)]
_dy=PchipInterpolator(*zip(*STR_DYN)); dynamics=lambda t:_dy(np.clip(t,0,78.75))
# The desks. Each line of the harmony is one recorded group plus single players with their own hands, bows and timing.
# place = where in the measured hall they sit (1 to 4 front row left to right, 5 to 8 the row behind), at = left to right in the close microphones
SEATS=[dict(name='bass',at=.26,desks=[(8,'contrabass',dict(level=0,bow=(5,7.5))),(8,'iowa_bass',dict(level=-6,vib=5,rate=4.6,bow=(2.6,3.8),mono=True))],level=-1.0),
 dict(name='cello',at=.40,desks=[(4,'cello_section',dict(level=0,bow=(3.6,5.2))),(4,'iowa_cello',dict(level=-5,vib=15,rate=5.3,bow=(2.7,4.0),mono=True)),(8,'iowa_cello',dict(level=-6.5,vib=13,rate=4.9,bow=(3.0,4.4),mono=True))],level=0.),
 dict(name='viola',at=.16,desks=[(3,'viola_section',dict(level=0,bow=(3.6,5.2))),(3,'iowa_viola',dict(level=-5,vib=16,rate=5.4,bow=(2.6,3.9),mono=True)),(7,'iowa_viola',dict(level=-7,vib=15,rate=5.0,bow=(2.8,4.2),mono=True))],level=-1.5),
 dict(name='violin 2',at=-.14,desks=[(2,'violin_section',dict(level=0,bow=(3.4,5.0))),(2,'iowa_violin',dict(level=-6,vib=18,rate=5.6,bow=(2.6,3.9),mono=True))],level=-2.2),
 dict(name='violin 2b',at=-.26,desks=[(6,'violin_section',dict(level=-1,bow=(3.2,4.8))),(2,'iowa_violin',dict(level=-6,vib=17,rate=5.2,bow=(2.4,3.7),mono=True)),(6,'iowa_violin',dict(level=-8,vib=18,rate=5.8,bow=(2.8,4.0),mono=True))],level=-2.8),
 dict(name='violin 1',at=-.44,desks=[(1,'violin_section',dict(level=0,bow=(3.2,4.8))),(1,'solo_violin',dict(level=-5.5,bow=(3.0,4.6))),(5,'iowa_violin',dict(level=-7,vib=19,rate=5.7,bow=(2.4,3.6),mono=True))],level=-3.0)]
def seat_out(buf,send,place,y,at,mono,rng):
    p=at+rng.uniform(-.05,.05); y=wood(y,rng) if mono else y
    buf+=pan(y[0],p) if y.shape[0]==1 else spread(y,p,.45); send[place]=send.get(place,0)+(y[0]*1.4142 if y.shape[0]==1 else (y[0]+y[1])*.7071)
def make_strings():
    rng=np.random.default_rng(11); Player.BUSY.clear(); dry=np.zeros((2,TAIL)); send={}
    gain=curve(STR_DYN,TAIL); soft=np.interp(20*np.log10(np.maximum(gain,1e-4)),[-34,-18,-10,-4],[3200,5500,11000,18000])     # very soft bowing is darker than any recording here
    for S,L in zip(SEATS,part_lines()):
        notes=[[bt(a),bt(b),m] for a,b,m in L]
        for k,(place,grp,kw) in enumerate(S['desks']):
            kw=dict(kw); mono=kw.get('mono',False); kw['level']+=S['level']; pl=Player(grp,rng,lag=rng.uniform(-.006,.006),detune=rng.uniform(-3,3) if mono else 0,**kw); out=np.zeros((1 if mono else 2,TAIL)); pl.line(out,notes,dynamics,lead=.13 if mono else .15,rel=.55)
            seat_out(dry,send,place,sweep(out*gain,soft,.6),S['at'],mono,rng)
    # the violins sing the phrase in octaves at the widest view, and one high note stays
    hg=curve([(0,-60),(66.4,-60),(66.5,-3.5),(69.3,-2.),(69.7,-2),(70.2,0),(70.9,-1),(71.15,-7),(71.45,-32),(78,-60)],TAIL); hd=lambda t:np.interp(t,[0,69.3,69.9,70.6,78],[-3,-3,-7,-11,-12]); notes=[[bt(a),bt(b),m] for a,b,m in HIGH]
    for place,grp,at,kw in((1,'violin_section',-.40,dict(level=-2)),(1,'solo_violin',-.36,dict(level=-3)),(5,'iowa_violin',-.46,dict(level=-7,vib=13,rate=5.6,mono=True)),(5,'violin_section',-.30,dict(level=-6))):
        mono=kw.get('mono',False); pl=Player(grp,rng,lag=rng.uniform(-.004,.004),bow=(4,6),**kw); out=np.zeros((1 if mono else 2,TAIL)); pl.line(out,notes,hd,lead=.07,rel=.35); seat_out(dry,send,place,sweep(out*hg,np.where(np.arange(TAIL)<69.6*SR,14000.,8000.),.6),at,mono,rng)
    # the one low warm tone that opens the film: D, very dark, a single bass and the cellos hardly moving
    fc=curve([(0,460),(3.6,560),(4.6,300),(7.4,320),(9.4,760),(11.25,1000),(14,1000)],TAIL,kind='lin'); lg=curve([(0,-34),(.5,-19),(1.4,-9),(2.6,-5.5),(4,-5.5),(5.5,-5.5),(8,-5),(10.8,-3.5),(12,-9),(13.4,-40),(78,-60)],TAIL); ld=lambda t:np.full(np.shape(t),-13.)
    for place,grp,m,at,kw in((8,'contrabass',38,.10,dict(level=-6,bow=(6.2,8))),(4,'cello_section',50,.24,dict(level=-3,bow=(4.0,5.4))),(4,'iowa_cello',50,.16,dict(level=-8,vib=6,rate=4.6,bow=(3.2,4.6),mono=True))):
        mono=kw.get('mono',False); pl=Player(grp,rng,**kw); out=np.zeros((1 if mono else 2,TAIL)); pl.line(out,[[.05,bt(12)+.35,m]],ld,lead=.05,rel=1.3); y=sweep(out*lg,fc,.6); seat_out(dry,send,place,y,at,False if not mono else True,rng)
    wet=curve([(0,-1),(11,-.5),(15,-2),(33,-2),(45,0),(52,0),(67,-1.5),(71,1.5),(78.75,0)],TAIL); y=dry*.8
    for p,s in send.items(): y+=HALL(p,s*wet)*.60
    return centre_lows(eq(y,bells=[(80,-2,1.6),(240,-1.5,1.3),(1500,-.5,2.0),(4000,1.,1.8)],hp=34,shelf=(7000,5.5)))

class Drums:
    """Recorded strokes, brought to one level, chosen so that the same stroke never comes twice in a row."""
    def __init__(s,rng): s.rng=rng; s.last={}
    def __call__(s,names,v,rate=1.,cut=None):
        c=[n for n in names if n not in s.last.get(names,[])[-max(1,len(names)//2):]] or list(names); n=c[s.rng.integers(len(c))]; s.last.setdefault(names,[]).append(n); k='drums/'+n+'.wav'
        x=wav(k).astype(float); a=np.abs(x).max(0); i=max(0,np.flatnonzero(a>a.max()*.10)[0]-int(.004*SR)); L=min(x.shape[1]-i-40,int((cut or 1.6)*SR)); y=read(x,i,rate*s.rng.uniform(.985,1.015),int(L/rate/1.02)); e=np.sqrt((kweight(y[:,:int(.25*SR)])**2).mean()); y=y/e*.05*v; f=min(y.shape[1],int(.12*SR)); y[:,-f:]*=np.linspace(1,0,f)**2; y[:,:96]*=np.linspace(0,1,96); return y
BASS_SOFT=('bdrum_muted_ppp_rr1','bdrum_muted_ppp_rr2','bdrum_muted_pp_rr1','bdrum_muted_pp_rr2','bdrum_muted_pp_rr3'); SKIN=('HDrumL_HitMuted_v2_rr1_Sum','HDrumL_HitMuted_v2_rr2_Sum')
LOW_HAND=('HDrumL_Hit_v2_rr1_Sum','HDrumL_Hit_v2_rr2_Sum','HDrumL_HitMuted_v2_rr1_Sum','HDrumL_HitMuted_v2_rr2_Sum'); FINGERS=('HDrumS_Hit_v2_rr1_Sum','HDrumS_Hit_v2_rr2_Sum','HDrumS_HitMuted_v2_rr1_Sum','HDrumS_HitMuted_v2_rr2_Sum')
def make_pulse():
    rng=np.random.default_rng(21); D=Drums(rng); h=np.zeros((2,TAIL)); d=np.zeros((2,TAIL))
    def put(buf,y,b,what,p,w):
        t=bt(b)+human(rng,.004,.010); add(buf,round((t-(.010 if what=='heart' else .006))*SR),spread(y,p,w)); PLAYED.append(dict(stem='pulse',what=what,written=bt(b),played=t))
    lvl=PchipInterpolator([21.5,23,30,33,36,38,40,42],[.16,.42,.46,.36,.30,.20,.11,.05]); lvl2=PchipInterpolator([62,64,68,71,72,74],[.08,.16,.30,.40,.42,.36])
    def stroke(v,b): y=D(BASS_SOFT,v,rng.choice([.94,1.,1.06])); z=D(SKIN,v*.34,.72); n=max(y.shape[1],z.shape[1]); q=np.zeros((2,n)); q[:,:y.shape[1]]+=y; q[:,:z.shape[1]]+=z; put(h,q,b,'heart',.02,.3)
    def beat(b,v): stroke(v,b); stroke(v*.42,b+1/3)                                         # two soft strokes, like a heart at rest
    for b in range(22,42): beat(b,float(lvl(b)))
    for b in range(62,75): beat(b,float(lvl2(b)))
    dl=PchipInterpolator([21.5,24,30,33,36],[.14,.34,.38,.28,.14]); dl2=PchipInterpolator([64,68,71,74],[.12,.28,.40,.36])
    def drum(b,v,first):
        for o,g,low,p in((0,1.0 if first else .72,1,.16),(2/3,.44,0,.24),(1+1/3,.36,0,.24),(1+2/3,.50,0,.2)): put(d,D(LOW_HAND if low else FINGERS,max(.02,v*g*rng.uniform(.88,1.1)),1.0 if low else .92,1.1),b+o,'hand drum',p,.5)
    put(d,D(FINGERS,.12,.92,1.),21.5,'hand drum',.2,.5)
    b=22
    while b<35: drum(b,float(dl(b)),b in(24,27,30,33)); b+=2 if b<24 or b>=33 else 1.5
    for b in range(64,74,2): drum(b,float(dl2(b)),False)
    put(d,D(LOW_HAND,.34,1.,1.4),74,'hand drum',.16,.5)
    h=eq(h,hp=36,bells=[(150,2.5,1.2)],lp=2600); d=eq(d,hp=60,shelf=(5000,-4)); x=h*1.35+d*.62; return x+HALL(7,(x*db(-4)).sum(0)*.55)

# ---------------------------------------------------------------- field recordings, placed under the picture
def field(name,n,start=0.,at=0.,xf=1.5,rate=None,seed=0):
    """A recording laid from time 'at' (s) onward. If it is shorter than needed it is joined to itself with a slow crossfade."""
    x=wav(f'field/{name}.flac').astype(float); x=sosfilt(butter(2,35,'high',fs=SR,output='sos'),x); i=int(start*SR); f=int(xf*SR); y=x[:,i:]; out=np.zeros((2,n)); need=n-int(at*SR)
    if need<=0: return out
    if rate is not None: y=read(np.concatenate([y,x[:,:]],1),20,rate,need); out[:,-need:]=y; return out
    w=np.sin(np.linspace(0,np.pi/2,f)); z=y
    while z.shape[1]<need: z=np.concatenate([z[:,:-f],z[:,-f:]*w[::-1]+x[:,:f]*w,x[:,f:]],1)
    out[:,int(at*SR):]=z[:,:need]; return out
def make_sfx():
    n=TAIL; T=np.arange(n)/SR; S=lambda s:np.random.default_rng(s); out=np.zeros((2,n)); off=-130; lin=lambda p:curve(p,n,kind='lin')
    def layer(name,x,pts):
        c=curve(pts,n); w=c>c.max()*.05; y=x/(np.sqrt((x[:,w]**2).mean())+1e-12)*c; out[:]+=y                       # levelled where it is heard
    even=lambda x,a=.35: x/np.maximum(np.sqrt(np.maximum(1e-14,sweep(np.repeat((x**2).mean(0)[None],1,0),np.full(n,.5),.6)[0])),1e-6)**a      # tames gusts that belong to the recording, not to this film
    def tame(x,k=1.8):                                                                      # softens single knocks and crackles that stand far above their surroundings
        e=(x**2).mean(0)[None]; f=np.full(n,45.); a=np.sqrt(np.maximum(sweep(e,f,.6)[0],1e-14)); b=np.sqrt(np.maximum(sweep(e,np.full(n,.9),.6)[0],1e-14)); g=np.minimum(1,k*b/a); g=np.minimum(g,np.r_[g[240:],np.ones(240)]); g=np.minimum(g,np.r_[g[120:],np.ones(120)]); return x*sweep(g[None],np.full(n,120.),.5)[0]
    def under_water():
        # under water: hydrophone in a pond, dark, then it opens to clear air
        fc=lin([(0,150),(3.3,170),(4.2,320),(7,360),(7.8,750),(8.6,2000),(9.4,5200),(10.5,7000),(12,7000)])
        w=sweep(sweep(tame(tame(even(field('under_water_reeds',n,2,0),.5),1.5),1.5),fc,.75),70.,.7,'hp')*.8; bed=noise(n,S(1),-3,.4); bed=sweep(sweep(bed,fc,.75),90.,.7,'hp')*wander(n,S(2),1.1,2.2); rms=lambda y:np.sqrt((y[:,:9*SR]**2).mean()); w=w/rms(w)+.55*bed/rms(bed)
        layer('water',w,[(0,off),(.2,-58),(3.2,-52),(4.1,-37.5),(6.8,-36),(8.2,-39),(9.4,-47),(10.4,-70),(11,off)])
        bub=sweep(sweep(field('under_water_plants',n,13,3.9),700.,.7,'hp'),2600.,.7)*1.; e=np.abs(bub).max(0); bub*=np.clip((np.maximum(sweep(e[None],60.,.6)[0],0)/(np.percentile(e[int(4*SR):int(9*SR)],90)+1e-9)-.5),0,3)          # only the ticks of oxygen leaving the plants, not the hiss between
        r=S(3); own=np.zeros((2,n))
        for t0 in(4.35,4.62,5.38,5.55,6.31,6.92,7.12,7.45):                                     # and eight bubbles of our own: a ringing sphere of air, rising in pitch as it nears the surface
            k=int(.14*SR); t=np.arange(k)/SR; f0=r.uniform(330,760); dl_=r.uniform(.018,.034); y=np.sin(2*np.pi*np.cumsum(f0*(1+1.1*t/.14))/SR)*np.exp(-t/dl_)*np.clip(t/.0025,0,1); th=r.uniform(.3,1.27); add(own,int(t0*SR),np.stack([y*np.cos(th),y*np.sin(th)])*r.uniform(.4,1))
        own=sweep(own,1100.,.7); own+=HALL(3,own.sum(0)*.25); layer('bubbles',own/own[:,int(4*SR):int(9*SR)].std()+.45*tame(bub/bub[:,int(4*SR):int(9*SR)].std(),2.5),[(0,off),(3.9,off),(4.2,-51),(7.6,-51),(8.4,off)])
    def breeze_and_twigs():
        # breeze in a real tree, then morning air at the temple
        a=sweep(field('tree_breeze',n,2,6.0),90.,.7,'hp'); lv=field('blossom_leaves',n,5,8.0); br=even(sweep(a,lin([(0,900),(9,1100),(11.4,3800),(13,3000),(15,2000),(20,2200),(78,1800)]),.65),.3)
        layer('breeze',br,[(0,off),(8.0,off),(9.4,-46),(11.1,-38),(12.4,-38.5),(14.4,-43),(16,-48.5),(20,-47.5),(21,-60),(22,off)])
        lf=sweep(sweep(even(field('dry_flowers',n,0,3.2),.2),6500.,.7),1500.,.7,'hp'); layer('petals and twigs',lf/lf[:,int(9*SR):int(16*SR)].std()+sweep(lv,2200.,.7,'hp')/lv[:,int(9*SR):int(16*SR)].std(),[(0,off),(9,off),(10.6,-53),(11.4,-47),(12.6,-51),(14.6,-59),(16,off)])
    def petal_wings():
        # the petal itself, close to the ear: thin paper turning in wind, slowing as it leaves
        rate=np.interp(T[int(10.8*SR):],[10.8,11.4,12.4,13.6,15.4,90],[1.9,1.8,1.5,1.2,1.05,1.05]); f=field('paper_flutter',n,2.0,10.8,rate=rate); q=field('blossom_leaves',n,14,10.8); f=sweep(sweep(tame(even(f,.8),1.3),900.,.7,'hp'),7500.,.7); q=sweep(q,1800.,.7,'hp'); w=slice(int(11.2*SR),int(15*SR)); f=f/f[:,w].std()+.7*q/q[:,w].std()
        beat=curve([(0,13),(11.2,13.5),(12.2,10.5),(13.4,7),(15,5.5),(78,5)],n,kind='lin')*wander(n,S(41),3,.7); ph=np.cumsum(beat)/SR; am=.10+(.5+.5*np.sin(2*np.pi*ph))**2.2*wander(n,S(10),4,1.8); f=tame(f,1.6)*am                                    # the wing beats of the petal, uneven as air is
        pn=.55*np.sin(2*np.pi*(T-11.25)/3.3); f=pan(f.mean(0),0)*np.stack([np.cos((pn+1)*np.pi/4),np.sin((pn+1)*np.pi/4)])*1.2+.25*f; r=2.2*f[:,w].std(); f=r*np.tanh(f/r)
        layer('petal flutter',f,[(0,off),(11.12,off),(11.32,-45),(11.9,-42),(13.0,-48),(14.6,-59),(15.4,off)])
    def flight_wind():
        # wind in flight: a mountain summit, then desert wind held in the canyon walls
        mw=field('mountain_wind',n,4,15); cw=even(sweep(sweep(mw,lin([(0,700),(20,700),(21.3,2400),(22.4,1500),(25,1200),(29,1300),(33,1000),(78,900)]),.6),130.,.7,'hp'),.45); air=sweep(sweep(field('tree_breeze',n,9,15),1200.,.7),200.,.7,'hp'); cw=cw/cw[:,int(20*SR):int(33*SR)].std()+.5*air/air[:,int(20*SR):int(33*SR)].std()
        layer('cloud wind',cw,[(0,off),(19.4,off),(20.6,-40),(21.4,-34.5),(22.3,-36.5),(23.6,-42),(27,-42.5),(30.5,-43),(32.8,-44),(34,-52),(36,off)])
        t0=29.8; u=T-t0; p=field('mountain_wind',n,18,26); p=sweep(p,150.,.7,'hp'); p2=field('blossom_leaves',n,14,26); p=p/p[:,int(28*SR):int(32*SR)].std()+1.1*p2/p2[:,int(28*SR):int(32*SR)].std(); pf=360+1250/(1+(u/.5)**2)*np.where(u<0,1,.8); p=sweep(sweep(p,pf,.75),120.,.7,'hp'); th=(np.tanh(u/.35)*.7+1)*np.pi/4
        layer('pass under the arch',even(p,.3)*np.stack([np.cos(th),np.sin(th)])*(1/(1+(u/np.where(u<0,.62,.95))**2)**1.2),[(0,off),(28.2,off),(28.9,-44),(29.8,-36),(31,-45),(32.2,off)])
        k=even(sweep(field('desert_wind',n,4,28),160.,.7,'hp'),.3); k=k/k[:,int(30*SR):int(35*SR)].std(); m=sweep(field('mojave_wind',n,3,28),300.,.7,'hp'); k=k+.3*m/m[:,int(30*SR):int(35*SR)].std()
        cy=sweep(k,lin([(0,340),(30.4,340),(31.6,430),(32.3,360),(33.2,300),(78,300)])*wander(n,S(17),1.2,1.2),1.7,'bp')+.35*sweep(k,lin([(0,820),(31,760),(32,980),(33,700),(78,700)])*wander(n,S(18),1.0,1.2),2.6,'bp')+.5*sweep(k,1500.,.7)
        layer('canyon wind',cy+HALL(2,cy.sum(0)*.5),[(0,off),(30.2,off),(31.2,-38.5),(32.2,-36.5),(33.1,-41),(34.4,-54),(35.4,off)])
    def city():
        # the city, far away and all one soft hush
        ci=field('distant_city',n,3,30); ci=eq(ci,bells=[(500,5,1.6),(1100,7,1.6)]); ci=sweep(sweep(ci,lin([(0,420),(33.6,360),(35.5,1300),(38,700),(78,500)]),.6),120.,.7,'hp')
        layer('city hush',ci,[(0,off),(33.3,off),(34.4,-41),(35.6,-37.5),(37.2,-39.5),(39,-46),(42,-53),(45,-58),(53,-60),(55,off)])
    def church_evening():
        # evening at the church: still air and real field crickets across the lawn
        e=field('tree_breeze',n,0,38); ev=sweep(sweep(even(e,.8),900.,.6),130.,.7,'hp'); layer('evening air',ev,[(0,off),(39,off),(42.5,-54),(45,-55),(51.8,-55),(53.6,-58),(55,off)])
        q=butter(4,[4600,5400],'band',fs=SR,output='sos'); c1=sosfilt(q,field('cricket_near',n,2,39)); c2=sosfilt(q,field('crickets_far',n,6,39)); w=slice(int(41*SR),int(54*SR)); c1=np.stack([c1[0]*.95,c1[0]*.55])/c1[0,w].std(); c2=np.stack([c2[1]*.4,c2[1]*.9])/c2[1,w].std(); cr=c1+.5*c2; e=np.sqrt(np.maximum(sweep((cr**2).mean(0)[None],np.full(n,14.),.6)[0],0)); cr=cr*np.clip(e/np.percentile(e[w],85),.0,1.6)**1.3      # chirps forward, tape hiss back
        layer('crickets',cr,[(0,off),(41,off),(44.6,-66),(46,-64.5),(51.6,-64.5),(53,-63.5),(54.2,off)])
        tch=sweep(sweep(field('paper_flutter_soft',n,.2,44.5),3200.,.7),350.,.7,'hp')*np.exp(-np.maximum(0,T-45.0)/.045)*np.clip((T-44.985)/.02,0,1)*np.clip((45.18-T)/.06,0,1); layer('petal touches down',tame(tch,3.),[(0,off),(44.9,-64),(45.3,-64),(46,off)])
    def breath():
        # a slow breath in as we begin to rise: one real gust in the leaves, shaped like a breath
        b=even(field('blossom_leaves',n,9,48),.4); fb=lin([(0,500),(52.3,520),(54.0,1700),(54.6,1000),(78,600)]); b=.6*sweep(b,fb,1.2,'bp')+.35*sweep(b,fb*2.1,1.6,'bp')+.12*b
        layer('breath in',b,[(0,off),(52.3,off),(52.6,-53),(53.3,-44),(53.95,-38),(54.35,-41),(55.0,-56),(55.8,off)])
    def space():
        # empty space: low soft rushes that follow how fast the picture is really opening
        tt=np.arange(53,70.2,.05); z=np.gradient(spec._L(np.clip(tt,45,69.75)),.05)[:]; z=np.convolve(np.pad(z,6,mode='edge'),np.hanning(13)/np.hanning(13).sum(),'valid')
        gate=np.interp(tt,[53,54,56,59,69.2,69.9],[0,.5,.5,1,1,0]); zz=np.interp(T,tt,np.clip(.22+.78*z/2.4,0,1.15)*gate,left=0,right=0)
        r1=even(field('mountain_wind',n,6,50),.7); r1=sweep(sweep(r1,170+620*zz,.8),62.,.7,'hp')*(zz**1.6+1e-6); layer('rush of space',r1,[(0,off),(52.9,off),(53,-41),(60,-41),(64.5,-38.5),(67,-37.5),(71,-37.5),(72,off)])
    def last():
        # inside the last blossom: a trace of the first breeze
        layer('last air',sweep(sweep(field('tree_breeze',n,2,70.5),2200.,.65),110.,.7,'hp'),[(0,off),(71.4,off),(72.6,-59),(74,-55),(76.4,-57),(78,-71),(78.6,off)])
    for part in(under_water,breeze_and_twigs,petal_wings,flight_wind,city,church_evening,breath,space,last): part()
    return eq(out,hp=40,shelf=(11000,-2))

# ============================================================ MIX
GAIN=dict(piano=-1.5,strings=1.7,pulse=1.8,sound_effects=8.)
RIDE=[(0,.3),(3.7,.3),(4.6,1.2),(10.8,1.2),(11.4,0),(37.5,0),(39.5,.8),(44.3,.8),(44.95,0),(66.2,0),(67.4,-.7),(69.6,-1.),(70.1,0),(78.75,0)]
def underwater(x):
    """The music bus sinks with the picture from 3.75 s and comes up into clear air by 9.4 s. Untouched afterwards."""
    n=int(10*SR); fc=curve([(0,16000),(3.7,15000),(4.25,900),(4.8,480),(7.3,460),(8.3,1700),(9.0,6500),(9.4,15000),(10,18000)],n,kind='lin')
    y=sweep(sweep(x[:,:n],fc,.62),fc,.62); w=np.clip((np.arange(n)/SR-9.45)/.4,0,1); w=w*w*(3-2*w); x=x.copy(); x[:,:n]=y*(1-w)+x[:,:n]*w; return x

def thin(x):
    """As the universe shrinks to a point the low notes drain away until only the high D is left."""
    a,b=int(69.3*SR),int(72*SR); n=b-a; fc=curve([(0,25),(.35,30),(.7,160),(1.1,620),(1.4,960),(2.7,960)],n,kind='lin'); y=sweep(sweep(x[:,a:b],fc,.62,'hp'),fc,.62,'hp'); T=np.arange(n)/SR
    w=np.minimum(np.clip(T/.1,0,1),np.clip((2.7-T)/.1,0,1)); x=x.copy(); x[:,a:b]=y*w+x[:,a:b]*(1-w); return x

def write24(path,x):
    v=np.clip(np.round(x.T*8388607),-8388608,8388607).astype('<i4'); b=v.reshape(-1).view(np.uint8).reshape(-1,4)[:,:3].tobytes()
    with wave.open(path,'wb') as w: w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b)
def read24(path):
    with wave.open(path,'rb') as w: b=np.frombuffer(w.readframes(w.getnframes()),np.uint8).reshape(-1,3); 
    v=np.zeros((len(b),4),np.uint8); v[:,1:]=b; return (v.view('<i4').reshape(-1,2)>>8).T/8388608.

def build(out=HERE,log=print):
    global HALL
    t0=time.time(); PLAYED.clear(); HALL=Hall(); stems={}
    for k,f in dict(piano=make_piano,strings=make_strings,pulse=make_pulse,sound_effects=make_sfx).items(): stems[k]=f(); log(f'{k} {time.time()-t0:.1f} s'); play_free()
    for k in stems:
        y=stems[k]*db(GAIN[k]); y=thin(underwater(y) if k in('piano','strings') else y)
        T=np.arange(N)/SR; e=np.clip(T/.03,0,1)*np.interp(T,[0,76.9,78.55,78.75],[1,1,0,0]); e=e*e*(3-2*e)                 # last chord settles to true silence
        # a held breath between the universe and the blossom
        e=e*curve([(0,0),(71.0,0),(71.32,-9),(71.55,-22),(72.0,-26),(72.12,-8),(72.18,0),(78.75,0)],N); stems[k]=y[:,:N]*e
    ride=curve(RIDE,N); stems={k:v*ride for k,v in stems.items()}                                                       # one hand on the main fader, small moves only
    mix=sum(stems.values()); target=-16.; g=db(target-lufs(mix))
    for _ in range(4):                                                       # reach -16 LUFS after peak control, same gain on every stem
        lg=limiter_gain(mix*g,-1.25); L=lufs(mix*g*lg); g*=db(target-L)
    lg=limiter_gain(mix*g,-1.25); tot=g*lg; stems={k:v*tot for k,v in stems.items()}; mix=sum(stems.values())
    red=-20*np.log10(lg); log(f'peak control: over 1 dB for {(red>1).mean()*spec.DUR:.2f} s, over 3 dB for {(red>3).mean()*spec.DUR:.2f} s, first {np.flatnonzero(red>1)[0]/SR if (red>1).any() else 0:.2f} s, last {np.flatnonzero(red>1)[-1]/SR if (red>1).any() else 0:.2f} s')
    log(f'gain {20*np.log10(g.max()):.2f} dB, most peak control {20*np.log10(lg.min()):.2f} dB, {lufs(mix):.2f} LUFS, peak {20*np.log10(abs(mix).max()):.2f} dBFS')
    os.makedirs(os.path.join(out,'stems'),exist_ok=True); write24(os.path.join(out,'score.wav'),mix)
    for k,v in stems.items(): write24(os.path.join(out,'stems',k+'.wav'),v)
    json.dump(PLAYED,open(os.path.join(out,'played.json'),'w'),indent=0); cues(out); log(f'built in {time.time()-t0:.1f} s'); return mix,stems

def cues(out):
    CUES.clear()
    for i,(m,o) in enumerate(PHRASE[:4]): cue(bt(2+o),'phrase',f'opening, note {i+1} of 5')
    for i,(m,o) in enumerate(PHRASE[:4]): cue(bt(19+o),'phrase',f'temple, note {i+1} of 5')
    for i,(m,o) in enumerate(PHRASE[:4]): cue(bt(42+o),'phrase',f'leaving the Strip, note {i+1} of 5, left open')
    for i,(m,o) in enumerate(PHRASE): cue(bt(71+o),'phrase',f'widest view, note {i+1} of 5')
    for i,(m,o) in enumerate(PHRASE): cue(bt(77+o),'phrase',f'last blossom, note {i+1} of 5')
    for t,w in((3.75,'music sinks under water'),(9.4,'clear air'),(11.25,'petal lets go: strings open, flutter close by'),(15,'temple: first full harmony, D'),(20.15625,'first soft hand drum'),
      (20.625,'calm pulse begins'),(22.5,'Great Wall: harmony lifts to G'),(25.3125,'Giza: lifts to A'),(28.125,'Paris: lifts to B minor, high F sharp'),(29.8,'gentle pass under the tower arch'),(30,'harmony turns tender'),
      (32.8125,'last of the sun: G minor sixth'),(33.75,'the Strip: hand drum gone'),(35.6,'basses gone'),(38.4,'pulse gone'),(41.25,'only two string lines left'),(43.6,'strings gone, evening air and crickets only'),
      (45,'THE FIFTH NOTE, alone: petal lands'),(46.40625,'quiet chord 1'),(47.8125,'quiet chord 2'),(49.6875,'quiet chord 3'),(51.5625,'quiet chord 4'),(52.5,'slow breath in, lift'),(53.4,'low strings wake'),
      (58.125,'pulse returns'),(60,'hand drum returns, G'),(67.5,'widest view: full D major'),(69.375,'fifth note in full, everything starts to leave it'),(70.3,'one high note left'),(71.25,'held breath'),(75,'last chord'),(78.55,'silence')): cue(t,'event',w)
    assert all(0<=c['time']<=spec.DUR for c in CUES); CUES.sort(key=lambda c:c['time']); json.dump(dict(bpm=spec.BPM,beat_seconds=BEAT,key='D major',phrase=['F#4','B4','A4','E5','D5'],cues=CUES),open(os.path.join(out,'cues.json'),'w'),indent=1)
    with open(os.path.join(out,'cues.csv'),'w',newline='') as f: w=csv.DictWriter(f,['time','frame','beat','kind','what']); w.writeheader(); w.writerows(CUES)

if __name__=='__main__':
    import resource; a=argparse.ArgumentParser(); a.add_argument('--start',type=int); a.add_argument('--end',type=int); a.add_argument('--out'); a=a.parse_args()
    p=os.path.join(HERE,'score.wav')
    if a.start is None or not os.path.exists(p): build(); print(f'peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.2f} GB')
    if a.start is not None:
        x=read24(p); s=SR//spec.FPS; d=a.out or HERE; os.makedirs(d,exist_ok=True); write24(os.path.join(d,f'score_{a.start:05d}_{a.end:05d}.wav'),x[:,a.start*s:a.end*s])
