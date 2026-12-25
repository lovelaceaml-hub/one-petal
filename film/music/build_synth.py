"""One Petal: the FIRST, fully synthesized version, kept for reference. The current score is build.py. This one writes into ./synth_version.
  build.py                               builds score.wav, stems/*.wav, cues.json and cues.csv in this folder
  build.py --start F0 --end F1 --out DIR also saves the sound of frames F0 up to F1 as DIR/score_F0_F1.wav (uses score.wav if it exists)
D major, 64 beats per minute. Beat 0 is 0.0 s and one beat is 0.9375 s, so bar lines are the film's own bar lines."""
import os,sys,json,csv,wave,time,argparse
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)]
import numpy as np
import spec
from synth import *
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
PARTS=[dict(name='bass',pan=0,nv=6,vib=3,spread=.15,level=.85),dict(name='cello',pan=.30,nv=10,vib=6,spread=.35,level=1.0),
 dict(name='viola',pan=.14,nv=12,vib=8,spread=.45,level=.86),dict(name='violin 2',pan=-.16,nv=14,vib=8,spread=.5,level=.78),
 dict(name='violin 2b',pan=-.26,nv=14,vib=8,spread=.5,level=.72),dict(name='violin 1',pan=-.36,nv=16,vib=9,spread=.5,level=.70)]
# violins sing the phrase in octaves at the widest view and its last note is the one high note that stays
HIGH=[(71,71.5,78,.40,.18),(71.5,72,83,.42,.18),(72,73,81,.46,.2),(73,74,88,.36,.25),(74,75.95,86,.40,.3)]

def part_lines():
    """Turn chords into six legato lines: a note shared by neighbouring chords is held, not bowed again."""
    lines=[[] for _ in PARTS]
    for a,b,ns in CHORDS:
        for p,m in enumerate(ns+[None]*(len(PARTS)-len(ns))):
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
        for i,m in enumerate(ns): add(b,m,(.088,.105,.115,.135)[i],.92,.03*i)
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

# ============================================================ RENDER EACH STEM (dry level curves are in dB)
def make_piano():
    rng=np.random.default_rng(5); x=np.zeros((2,TAIL)); T=TAIL/SR
    for b,m,v,d,h in piano_score():
        t=bt(b)+h+(0 if v>.36 else rng.normal(0,.004)); y=piano(m,v*(1+.04*rng.standard_normal()),bt(d),rng)
        i=int(max(0,t)*SR); k=min(y.shape[1],TAIL-i); x[:,i:i+k]+=y[:,:k]
    x=eq(x,bells=[(210,1.5,1.4),(1100,-.5,1.6),(3200,-1.,1.6)],hp=32,shelf=(6500,-3))
    x=x*curve([(0,0),(44,0),(44.9,-3.5),(52,-4.),(54,0),(78.75,0)],TAIL)
    wet_hall=curve([(0,-11),(11,-11),(15,-13),(33,-12.5),(44,-11.5),(44.8,-24),(52.4,-24),(54,-13),(67,-11),(71,-8),(74,-11),(78.75,-11)],TAIL)
    wet_room=curve([(0,-24),(44,-24),(44.8,-13),(52.4,-13),(54,-24),(78.75,-24)],TAIL)
    return x+reverb(x*wet_hall,HALL)*2.2+reverb(x*wet_room,ROOM)*2.2

STR_DYN=[(0,-60),(11.05,-60),(11.25,-14),(12.6,-10),(14.6,-8.5),(15.4,-5.0),(17,-5.4),(18.75,-6.4),(20.4,-7.0),(22.4,-6.6),(23.3,-5.2),(25.1,-6.2),(26.1,-4.8),(27.9,-5.8),(28.9,-4.2),(30,-6.0),(31.6,-7.5),(33.5,-9),
 (34.6,-11.5),(37.5,-14.5),(41,-17),(42.4,-20.5),(43.6,-32),(44.3,-60),(52.6,-60),(53.4,-21),(55,-15.5),(56.25,-13.5),(60,-10.5),(63.75,-7.6),(66.0,-4.8),(67.0,-2.6),(69.3,-2.4),(69.75,-5.8),(70.2,-17),(70.7,-38),(71.2,-60),(71.6,-60),
 (72.6,-60),(73.3,-16),(75.2,-11.5),(76.2,-13.5),(77.6,-24),(78.5,-46),(78.75,-60)]
def make_strings():
    rng=np.random.default_rng(11); x=np.zeros((2,TAIL)); low=np.zeros((2,TAIL)); hi=np.zeros((2,TAIL))
    for p,L in zip(PARTS,part_lines()):
        for a,b,m in L:
            t0=bt(a)-(.15 if a not in(12,56) else 0); long=(b-a)>1.6
            strings(x,m,max(0,t0),bt(b)-.05,rng,level=p['level'],atk=(.62 if long else .45),rel=(.85 if b<74.5 else 1.0),nv=p['nv'],pan=p['pan'],spread=p['spread'],vib=p['vib'])
    for a,b,m,g,at in HIGH: strings(hi,m,bt(a)-.05,bt(b)-.02,rng,level=g,atk=at,rel=(.32 if b<75 else .55),nv=14,pan=-.25,spread=.55,vib=10,detune=7)
    # the one low warm tone that opens the film: D, very dark
    strings(low,50,0,bt(12)+.3,rng,level=1.1,atk=2.2,rel=1.6,nv=10,pan=.1,spread=.5,vib=3,detune=6); strings(low,38,0,bt(12)+.3,rng,level=.55,atk=2.4,rel=1.6,nv=6,pan=0,spread=.2,vib=2,detune=5)
    low=sweep(low,curve([(0,420),(3.6,520),(4.6,260),(7.4,280),(9.4,700),(11.25,900),(14,900)],TAIL,kind='lin'),.6)*curve([(0,-10),(2.5,-6.5),(4,-7),(5.5,-8),(8,-7),(10.8,-4.5),(12,-9),(14,-30)],TAIL)
    dyn=curve(STR_DYN,TAIL); bright=1100+5400*np.clip(dyn,0,1.2)**.9
    # an even rosin breath follows the bows
    x=x*dyn; air=noise(TAIL,rng,-1.5); env=np.sqrt(np.maximum(0,sweep(x**2,np.full(TAIL,6.),.6).sum(0,keepdims=True))); air=sweep(sweep(air,2400.,.7,'bp'),7500.,.7)*env*.014
    x=sweep(sweep(x+air,bright,.55),np.maximum(bright*1.7,2600),.6)
    hi=sweep(hi,4600.,.6)*curve([(0,0),(69.3,0),(69.8,2),(70.3,5),(70.9,4),(71.15,-2),(71.45,-24),(78,-60)],TAIL)
    y=x+low+hi
    y=eq(y,bells=[(170,-2.5,1.2),(260,-2.,1.3),(470,1.8,.8),(950,1.2,.9),(1500,-2.2,.8),(2700,1.2,1.0)],hp=34,shelf=(7000,-4))
    wet=curve([(0,-10),(11,-9),(15,-11),(33,-11),(45,-9),(52,-9),(67,-9.5),(71,-7),(78.75,-8)],TAIL)
    return y*.80+reverb(y*wet,HALL)*1.9

def make_pulse():
    rng=np.random.default_rng(21); h=np.zeros((2,TAIL)); d=np.zeros((2,TAIL))
    def put(buf,y,b): i=int(bt(b)*SR); buf[:,i:i+y.shape[1]]+=y
    lvl=PchipInterpolator([21.5,23,30,33,36,38,40,42],[.16,.42,.46,.36,.30,.20,.11,.05]); lvl2=PchipInterpolator([62,64,68,71,72,74],[.08,.16,.30,.40,.42,.36])
    def beat(b,v):
        put(h,heart(v,rng),b); put(h,heart(v*.42,rng),b+1/3)                                   # two soft strokes, like a heart at rest
    for b in range(22,42): beat(b,float(lvl(b)))
    for b in range(62,75): beat(b,float(lvl2(b)))
    dl=PchipInterpolator([21.5,24,30,33,36],[.14,.34,.38,.28,.14]); dl2=PchipInterpolator([64,68,71,74],[.12,.28,.40,.36])
    def drum(b,v,first):
        for o,g,f,p in((0,1.0 if first else .72,112,.16),(2/3,.44,150,.24),(1+1/3,.36,150,.24),(1+2/3,.50,150,.2)):
            if o<1 or not first or True: put(d,handdrum(max(.02,v*g*rng.uniform(.9,1.08)),rng,f,p),b+o+rng.normal(0,.004))
    put(d,handdrum(.12,rng,150,.2),21.5)
    b=22
    while b<35: drum(b,float(dl(b)),b in(24,27,30,33)); b+=2 if b<24 or b>=33 else 1.5
    for b in range(64,74,2): drum(b,float(dl2(b)),False)
    put(d,handdrum(.34,rng,112,.16),74)
    h=eq(h,hp=38,bells=[(150,2.5,1.2)],lp=2200); d=eq(d,hp=70,shelf=(4000,-6))
    x=h*.95+d*.72; return x+reverb(x*db(-13),HALL)*1.6

def make_sfx():
    n=TAIL; T=np.arange(n)/SR; rng=np.random.default_rng(31); S=lambda s:np.random.default_rng(s); out=np.zeros((2,n)); L={}
    def layer(name,x,pts): y=x/(np.sqrt((x**2).mean())+1e-12)*curve(pts,n); L[name]=y
    lin=lambda p:curve(p,n,kind='lin'); off=-90
    # under water: dark hush that opens to clear air
    w=noise(n,S(1),-3,.4); fc=lin([(0,150),(3.3,170),(4.2,300),(7,330),(7.8,700),(8.6,2000),(9.4,5200),(10.5,7000),(12,7000)])
    layer('water',sweep(sweep(w,fc,.75),90.,.7,'hp')*wander(n,S(2),1.1,2.2),[(0,off),(.2,-58),(3.2,-52),(4.1,-38),(6.8,-36.5),(8.2,-39),(9.4,-47),(10.4,-70),(11,off)])
    bub=np.zeros((2,n)); r=S(3)                                                            # a few tiny bubbles far away
    for t0 in(4.35,4.62,5.38,5.55,6.31,6.92,7.12,7.45):
        k=int(.11*SR); t=np.arange(k)/SR; f0=r.uniform(330,760); f=f0*(1+1.6*t/.11); y=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.022)*np.clip(t/.004,0,1); th=r.uniform(.3,1.27); i=int(t0*SR)
        bub[:,i:i+k]+=np.stack([y*np.cos(th),y*np.sin(th)])*r.uniform(.4,1)
    bub=reverb(sweep(bub,900.,.7),ROOM); layer('bubbles',bub,[(0,-62),(78.75,-62)])
    # breeze in the tree, then morning air at the temple
    a=noise(n,S(4),-3,.2); br=sweep(sweep(a,lin([(0,900),(9,900),(11.4,1900),(13,1300),(15,1000),(20,1100),(78,1000)])*wander(n,S(5),.8,1.6),.65),160.,.7,'hp')*wander(n,S(6),.9,2.6)
    layer('breeze',br,[(0,off),(8.0,off),(9.4,-46),(11.1,-37.5),(12.4,-38),(14.4,-43),(16,-49),(20,-48),(21,-60),(22,off)])
    lf=noise(n,S(7),0,.1); g=np.clip(wander(n,S(8),9,5.5),0,5); lf=sweep(sweep(lf,4600.,.9,'bp'),2300.,.7,'hp')*g
    layer('petals and twigs',lf,[(0,off),(9,off),(10.6,-54),(11.4,-47.5),(12.6,-52),(14.6,-60),(16,off)])
    # the petal itself, close to the ear: quick soft wing beats of air that slow down
    f=noise(n,S(9),-1,0.); rate=lin([(0,13),(11.2,13.5),(12.2,10.5),(13.4,7),(15,5.5),(78,5)]); ph=np.cumsum(rate)/SR; am=(.5+.5*np.sin(2*np.pi*(ph+.10*np.sin(2*np.pi*.7*T))))**2.4
    f=sweep(sweep(f,lin([(0,1500),(11.2,1300),(12.2,2100),(14,1300),(78,1300)]),1.0,'bp'),420.,.7,'hp')*am*wander(n,S(10),3,1.8); pan=.55*np.sin(2*np.pi*(T-11.25)/3.3)
    f=np.stack([f[0]*np.cos((pan+1)*np.pi/4),f[0]*np.sin((pan+1)*np.pi/4)]); layer('petal flutter',f,[(0,off),(11.12,off),(11.32,-46),(11.9,-43),(13.0,-49),(14.6,-60),(15.4,off)])
    # wind in flight: over the roof and through cloud, steady air, then the canyon
    c=noise(n,S(12),-3,.15); cw=sweep(sweep(c,lin([(0,500),(20,480),(21.3,1350),(22.4,900),(25,800),(29,900),(33,700),(78,600)])*wander(n,S(13),.9,1.8),.6),110.,.7,'hp')*wander(n,S(14),.7,1.8)
    layer('cloud wind',cw,[(0,off),(19.4,off),(20.6,-40),(21.4,-34.5),(22.3,-36.5),(23.6,-42),(27,-42.5),(30.5,-43),(32.8,-44),(34,-52),(36,off)])
    t0=29.8; u=T-t0; p=noise(n,S(15),-2,.35); pf=360+1250/(1+(u/.5)**2)*np.where(u<0,1,.8); p=sweep(sweep(p,pf,.75),120.,.7,'hp'); th=(np.tanh(u/.35)*.7+1)*np.pi/4
    layer('pass under the arch',p*np.stack([np.cos(th),np.sin(th)])*(1/(1+(u/np.where(u<0,.62,.95))**2)**1.2),[(0,off),(28.2,off),(28.9,-50),(29.8,-51),(31,-53),(32.2,off)])
    k=noise(n,S(16),-3,.05); cy=sweep(k,lin([(0,340),(30.4,340),(31.6,430),(32.3,360),(33.2,300),(78,300)])*wander(n,S(17),1.2,1.5),2.6,'bp')+.35*sweep(k,lin([(0,820),(31,760),(32,980),(33,700),(78,700)])*wander(n,S(18),1.0,1.4),4.,'bp')+.35*sweep(k,700.,.7)
    layer('canyon wind',reverb(cy*wander(n,S(19),1.1,2.2),HALL)+.6*cy,[(0,off),(30.2,off),(31.2,-38.5),(32.2,-36.5),(33.1,-41),(34.4,-54),(35.4,off)])
    # the city, far away and all one soft hush
    q=noise(n,S(20),-4,.35); ci=sweep(sweep(q,lin([(0,420),(33.6,300),(35.5,620),(38,420),(78,400)]),.6),75.,.7,'hp')*wander(n,S(21),.8,1.3)
    layer('city hush',ci,[(0,off),(33.3,off),(34.4,-41),(35.6,-37.5),(37.2,-39.5),(39,-46),(42,-53),(45,-58),(53,-60),(55,off)])
    # evening at the church: still air and a few crickets across the lawn
    e=noise(n,S(22),-3,.2); ev=sweep(sweep(e,750.,.6),130.,.7,'hp')*wander(n,S(23),.5,1.3)
    layer('evening air',ev,[(0,off),(39,off),(42.5,-54),(45,-55),(51.8,-55),(53.6,-58),(55,off)])
    cr=np.zeros((2,n)); r=S(24)
    for fq,gap,g,pn,ph0 in((4180,.86,1.,-.55,.1),(4420,1.02,.62,.6,.45),(3960,1.31,.4,.15,.7)):
        t=40.5+ph0
        while t<54.2:
            for j in range(3):
                m=int(.019*SR); s=np.arange(m)/SR; y=np.sin(2*np.pi*fq*(1+.004*r.standard_normal())*s)*np.sin(np.pi*s/.019)**2*g*(.75+.25*j/2); i=int((t+j*.031)*SR); th=(pn+1)*np.pi/4
                cr[0,i:i+m]+=y*np.cos(th); cr[1,i:i+m]+=y*np.sin(th)
            t+=gap*r.uniform(.93,1.09)+(r.uniform(.6,1.4) if r.random()<.16 else 0)
    cr=cr+reverb(cr,ROOM)*1.2; layer('crickets',cr,[(0,off),(41,off),(44.6,-67),(46,-65.5),(51.6,-65.5),(53,-64),(54.2,off)])
    tch=noise(n,S(25),-2,.6)*np.exp(-np.maximum(0,T-45.0)/.05)*np.clip((T-44.985)/.02,0,1); layer('petal touches down',sweep(sweep(tch,1500.,.7),250.,.7,'hp'),[(0,-76),(78.75,-76)])
    # a slow breath in as we begin to rise
    b=noise(n,S(26),-1.5,.55); fb=lin([(0,500),(52.3,520),(54.0,1500),(54.6,900),(78,600)]); b=.7*sweep(b,fb,1.6,'bp')+.3*sweep(b,fb*2.1,2.2,'bp')
    layer('breath in',b,[(0,off),(52.3,off),(52.6,-53),(53.3,-45),(53.95,-39.5),(54.35,-42),(55.0,-56),(55.8,off)])
    # empty space: low soft rushes that follow how fast the picture is really opening
    tt=np.arange(53,70.2,.05); z=np.gradient(spec._L(np.clip(tt,45,69.75)),.05)[:]; z=np.convolve(np.pad(z,6,mode='edge'),np.hanning(13)/np.hanning(13).sum(),'valid')
    gate=np.interp(tt,[53,54,56,59,69.2,69.9],[0,.5,.5,1,1,0]); zz=np.interp(T,tt,np.clip(.22+.78*z/2.4,0,1.15)*gate,left=0,right=0)
    r1=noise(n,S(27),-4.5,.3); r1=sweep(sweep(r1,130+420*zz,.8),55.,.7,'hp')*(zz**1.6+1e-6); layer('rush of space',r1,[(0,-45),(60,-45),(64.5,-42.5),(67,-41.5),(78.75,-41.5)])
    # inside the last blossom: a trace of the first breeze
    layer('last air',br*1.0,[(0,off),(71.4,off),(72.6,-60),(74,-56),(76.4,-58),(78,-72),(78.6,off)])
    global SFXL; SFXL=L
    for y in L.values(): out+=y
    return eq(out,hp=40,shelf=(9000,-3))

# ============================================================ MIX
GAIN=dict(piano=-3.2,strings=0.,pulse=2.,sound_effects=6.5)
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

OUT=os.path.join(HERE,'synth_version')
def build(out=OUT,log=print):
    global HALL,ROOM
    t0=time.time(); HALL=room(3.3,101,pre=.020,bright=.8,early=.35); ROOM=room(1.25,102,pre=.007,bright=.8,early=.8)
    stems=dict(piano=make_piano(),strings=make_strings(),pulse=make_pulse(),sound_effects=make_sfx())
    for k in stems:
        y=stems[k]*db(GAIN[k]); 
        y=thin(underwater(y) if k in('piano','strings') else y)
        T=np.arange(N)/SR; e=np.clip(T/.03,0,1)*np.interp(T,[0,76.9,78.55,78.75],[1,1,0,0])**1.0; e=e*e*(3-2*e)     # last chord settles to true silence
        # a held breath between the universe and the blossom
        e=e*curve([(0,0),(71.0,0),(71.32,-9),(71.55,-22),(72.0,-26),(72.12,-8),(72.18,0),(78.75,0)],N); stems[k]=y[:,:N]*e
    mix=sum(stems.values()); target=-16.; g=db(target-lufs(mix))
    for _ in range(4):                                                       # reach -16 LUFS after peak control, same gain on every stem
        lg=limiter_gain(mix*g,-1.25); L=lufs(mix*g*lg); g*=db(target-L)
    lg=limiter_gain(mix*g,-1.25); tot=g*lg; stems={k:v*tot for k,v in stems.items()}; mix=sum(stems.values())
    red=-20*np.log10(lg); log(f'peak control: over 1 dB for {(red>1).mean()*spec.DUR:.2f} s, over 3 dB for {(red>3).mean()*spec.DUR:.2f} s, first {np.flatnonzero(red>1)[0]/SR if (red>1).any() else 0:.2f} s, last {np.flatnonzero(red>1)[-1]/SR if (red>1).any() else 0:.2f} s')
    log(f'gain {20*np.log10(g):.2f} dB, most peak control {20*np.log10(lg.min()):.2f} dB, {lufs(mix):.2f} LUFS, peak {20*np.log10(abs(mix).max()):.2f} dBFS')
    os.makedirs(os.path.join(out,'stems'),exist_ok=True); write24(os.path.join(out,'score.wav'),mix)
    for k,v in stems.items(): write24(os.path.join(out,'stems',k+'.wav'),v)
    cues(out); log(f'built in {time.time()-t0:.1f} s'); return mix,stems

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
    a=argparse.ArgumentParser(); a.add_argument('--start',type=int); a.add_argument('--end',type=int); a.add_argument('--out'); a=a.parse_args()
    p=os.path.join(OUT,'score.wav')
    if a.start is None or not os.path.exists(p): build()
    if a.start is not None:
        x=read24(p); s=SR//spec.FPS; d=a.out or HERE; os.makedirs(d,exist_ok=True); write24(os.path.join(d,f'score_{a.start:05d}_{a.end:05d}.wav'),x[:,a.start*s:a.end*s])
