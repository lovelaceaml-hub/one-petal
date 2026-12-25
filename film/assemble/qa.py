"""Checks a finished preview: missing sections, black or frozen frames, sudden jumps, flashes, join mismatches. Also writes contact sheets."""
import sys,os,subprocess,argparse; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, spec; from PIL import Image,ImageDraw
a=argparse.ArgumentParser(); a.add_argument('mp4'); a.add_argument('--frames'); a.add_argument('--sheets'); a.add_argument('--every',type=int,default=12); A=a.parse_args()
w,h=320,180; raw=subprocess.run(['ffmpeg','-v','error','-i',A.mp4,'-vf',f'scale={w}:{h}:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
V=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3); n=len(V); print('frames',n,'expected',spec.N,'OK' if n==spec.N else 'WRONG')
f=V.astype(np.float32); L=(f@np.array([.2126,.7152,.0722],np.float32)); m=L.mean((1,2)); d=np.abs(np.diff(f,axis=0)).mean((1,2,3))
mag=((np.abs(V.astype(int)-[60,0,60])<12).all(-1)).mean((1,2)); print('missing-section frames',np.where(mag>.8)[0][:10])
bl=np.where((m<3)&(L.max((1,2))<40))[0]; print('black frames',len(bl),bl[:10])
fz=np.where(d<.02)[0]; print('frozen steps',len(fz),fz[:10])
med=np.array([np.median(d[max(0,i-6):i+7]) for i in range(len(d))]); j=np.where((d>3*med+2.5))[0]; print('sudden jumps (frame, time, change, local median):',[(int(i+1),round((i+1)/24,2),round(float(d[i]),1),round(float(med[i]),1)) for i in j])
# flash rule: opposing changes of 10 percent relative luminance over a quarter of the picture, more than three pairs in one second
lin=(L/255)**2.2; g=lin.reshape(n,18,10,32,10).mean((2,4)); s=np.diff(g,axis=0); up=(s>.1).mean((1,2))>.25; dn=(s<-.1).mean((1,2))>.25; seq=np.where(up,1,np.where(dn,-1,0)); worst=0
for i in range(0,n-24):
    q=[x for x in seq[i:i+24] if x]; worst=max(worst,sum(1 for k in range(1,len(q)) if q[k]!=q[k-1]))
print('worst flash changes in one second',worst,'limit 6')
if A.frames:
    for X,Y,a0,b0 in spec.FADES:
        r=[]
        for t in(a0,(a0+b0)/2,b0):
            k=spec.fr(t); p=[f'{A.frames}/{s_}/{k:05d}.png' for s_ in(X,Y)]
            if all(map(os.path.exists,p)):
                u,v=[np.asarray(Image.open(x).convert('RGB').resize((w,h)),np.float32) for x in p]; r.append((round(float(np.abs(u-v).mean()),1),(u.mean((0,1))-v.mean((0,1))).round(1).tolist()))
        print('join',X,Y,r)
if A.sheets:
    os.makedirs(A.sheets,exist_ok=True); ks=list(range(0,n,A.every)); per=30
    for q in range(0,len(ks),per):
        o=Image.new('RGB',(5*w,6*(h+14)),(20,20,20)); D=ImageDraw.Draw(o)
        for i,k in enumerate(ks[q:q+per]): x,y=i%5*w,i//5*(h+14); o.paste(Image.fromarray(V[k]),(x,y+14)); D.text((x+4,y+1),f'{k}  {k/24:.2f}s',fill=(230,230,230))
        o.save(f'{A.sheets}/sheet_{q//per:02d}.png')
