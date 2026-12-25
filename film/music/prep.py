"""One Petal: collects the recorded instruments, the measured hall and the field recordings into ../assets/audio.
  prep.py RAW     RAW is a scratch folder that holds the downloads (git clones, zips and field recordings).
Only needed once. build.py reads the library this makes. Nothing is changed in the recordings except where a cut is named."""
import sys,os,glob,shutil,re,json,subprocess
import numpy as np,soundfile as sf
from scipy.signal import resample_poly
RAW=os.path.abspath(sys.argv[1]); HERE=os.path.dirname(os.path.abspath(__file__)); LIB=os.path.join(HERE,'..','assets','audio'); SR=48000
def d(n): p=os.path.join(LIB,n); os.makedirs(p,exist_ok=True); return p
NM=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
def midi(s): m=re.match(r'([A-G])([#b]?)(-?\d)$',s); return 12*(int(m[3])+1)+NM[m[1]]+{'#':1,'b':-1,'':0}[m[2]]
def piano():
    s=os.path.join(RAW,'git/SalamanderGrandPiano/Samples'); o=d('piano')
    for p in glob.glob(s+'/*.flac'):
        b=os.path.basename(p)[:-5]; m=re.match(r'([A-G]#?\d)v(\d+)$',b)
        if (m and 36<=midi(m[1])<=90 and int(m[2])<=13) or b.startswith('pedal') or (b.startswith('rel') and 36<=int(b[3:])+20<=90) or re.match(r'harm[LS]',b): shutil.copy(p,o)
def vsco():
    s=os.path.join(RAW,'git/VSCO-2-CE/Strings')
    for a,b in(('Violin Section/susVib','violin_section'),('Viola Section/susvib','viola_section'),('Cello Section/susvib','cello_section'),('Solo Contrabass/SusVib','contrabass'),('Solo Violin/Arco Vib','solo_violin')):
        o=d('strings/'+b)
        for p in glob.glob(f'{s}/{a}/*.wav'): shutil.copy(p,o)
def drums():
    s=os.path.join(RAW,'git/VCSL/Membranophones/Struck Membranophones'); o=d('drums')
    for g in('Frame Drum/*Hit*','Bass Drum 1/*_v[23]_*','Bass Drum 3 - Legacy/bdrum_muted_p*'):
        for p in glob.glob(f'{s}/{g}'): shutil.copy(p,o)
def true_f0(y,sr,lo=35,hi=1800):
    n=1<<int(np.ceil(np.log2(len(y)*2))); X=np.abs(np.fft.rfft(y*np.hanning(len(y)),n))**2; a=np.fft.irfft(X); a/=a[0]; i0=int(sr/hi); q=a[i0:int(sr/lo)]
    pk=[i for i in range(1,len(q)-1) if q[i]>q[i-1] and q[i]>=q[i+1]]; m=max((q[i] for i in pk),default=0)
    if m<=0: return np.nan
    i=next(i for i in pk if q[i]>.86*m); a0,b0,c0=q[i-1:i+2]; return sr/(i+i0+.5*(a0-c0)/(a0-2*b0+c0))
def iowa():
    """Cut the chromatic runs into single notes, 48 kHz 24 bit, one file per note, named by instrument, dynamic, string and MIDI note."""
    want=dict(Violin=(54,90),Viola=(50,73),Cello=(42,62),Bass=(34,54)); o=d('strings/iowa'); kept=0; meta={}
    for ins,(lo,hi) in want.items():
        for p in sorted(glob.glob(f'{RAW}/iowa/{ins}/*.aif')):
            b=os.path.basename(p); dy=re.search(r'\.(pp|mf|ff)\.',b)[1]; st=re.search(r'sul([A-Z])',b)[1]; x,sr=sf.read(p,always_2d=True); x=x.T
            h=int(.01*sr); e=np.sqrt((x[:,:x.shape[1]//h*h]**2).mean(0).reshape(-1,h).mean(1)); e=np.convolve(e,np.ones(5)/5,'same'); on=20*np.log10(e/e.max()+1e-9)>-38; i=0
            while i<len(on):
                if not on[i]: i+=1; continue
                j=i
                while j<len(on) and on[j:j+15].any(): j+=1
                a,c=i*.01,j*.01; i=j
                if c-a<1.9: continue
                y=x[:,int(max(0,a-.05)*sr):int((c+.35)*sr)]; q=y.mean(0)[int(.45*sr):int(min(c-a-.2,3.5)*sr)]; f=true_f0(q,sr)
                if not np.isfinite(f): continue
                m=69+12*np.log2(f/440); r=round(m)
                k=len(q)//5; mm=[69+12*np.log2(true_f0(q[u*k:(u+1)*k],sr)/440) for u in range(5)]
                if not np.isfinite(mm).all() or not lo<=r<=hi or abs(m-r)>.45 or max(mm)-min(mm)>.22: continue
                z=resample_poly(y,1,sr//SR,axis=1) if sr!=SR else y; n=f'{ins}_{dy}_sul{st}_{r}.flac'; g=.5/abs(z).max(); sf.write(os.path.join(o,n),(z*g).T,SR,subtype='PCM_24'); meta[n]=dict(source=b,cut_seconds=[round(a,2),round(c,2)],gain_db=round(20*np.log10(g),2)); kept+=1
    json.dump(meta,open(os.path.join(o,'cuts.json'),'w'),indent=0); print('iowa notes',kept)
def hall():
    """Detmold Konzerthaus: 8 places on stage, three seats, an omni and a sideways figure of eight at each."""
    o=d('hall'); s=f'{RAW}/hall/det/SetC_DenseKH_LSOrchestra/Data'
    for r in(10,67,52):
        for i in range(1,9):
            for k in('Omni','Fig8'): shutil.copy(f'{s}/{k}/S{i}R{r}.wav',f'{o}/{k}_S{i}R{r}.wav')
FIELD=[('tree_breeze','aporee_14378_16732',18,28),('blossom_leaves','aporee_58287_66859',640,30),('dry_flowers','aporee_36896_42279',36,24),('under_water_plants','aporee_71289_83152',186,34),('under_water_reeds','aporee_65152_75247',30,30),
 ('mountain_wind','aporee_65562_75723',96,48),('desert_wind','aporee_44293_50371',96,30),('mojave_wind','aporee_13595_15862',20,40),('distant_city','aporee_14700_17141',70,40),('cricket_near','aporee_40891_66567',392,40),('crickets_far','aporee_48843_55605',56,40),
 ('paper_flutter','aporee_19383_22509',58,24),('paper_flutter_soft','aporee_19383_22509',4,14)]
def field():
    o=d('field')
    for n,i,a,l in FIELD:
        p=glob.glob(f'{RAW}/field/{i}.*')[0]; b=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(l),'-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2); g=min(4.,.7/abs(b).max()); sf.write(f'{o}/{n}.flac',b*g,SR,subtype='PCM_24')
if __name__=='__main__':
    for f in[globals()[n] for n in sys.argv[2:]] or(piano,vsco,drums,iowa,hall,field): f(); print(f.__name__,'done',flush=True)
