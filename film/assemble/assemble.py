"""Joins the sections, adds the petal, words and scale bars, and encodes the film."""
import sys,os,subprocess,argparse,json; _R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,_R); sys.path.append(os.path.join(_R,'bloom'))
from assemble import petal_flight as track, petal_light as light
import numpy as np, spec; from PIL import Image,ImageDraw,ImageFont,ImageFilter
a=argparse.ArgumentParser(); a.add_argument('--frames',required=True); a.add_argument('--size',default='640x360'); a.add_argument('--start',type=int,default=0); a.add_argument('--end',type=int,default=spec.N); a.add_argument('--step',type=int,default=1); a.add_argument('--list',default=''); a.add_argument('--out',required=True,help='mp4 file, or a folder for stills'); a.add_argument('--audio'); a.add_argument('--master',help='also write a 10 bit HEVC mp4 here, for the finished film'); a.add_argument('--plain',action='store_true'); a.add_argument('--strict', action='store_true', help='Require every native layer, with no resizing or placeholder frames'); A=a.parse_args()
W,H=map(int,A.size.split('x')); U=W/1920; FR=A.frames
# one exact file for each kind, so every machine draws the same letters: Inter 4.0, in film/assets/fonts. INTER_DIR names another folder that holds the three.
FONTS=dict(Light='InterDisplay-Light.otf',Regular='Inter-Regular.otf',Medium='Inter-Medium.otf')
FD=os.environ.get('INTER_DIR') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets','fonts')
for q in [] if A.plain else FONTS.values():
    if not os.path.isfile(os.path.join(FD,q)): raise SystemExit(f'The font {q} is not in the folder '+('that INTER_DIR names. Put it there, or unset INTER_DIR to use film/assets/fonts.' if os.environ.get('INTER_DIR') else 'film/assets/fonts. Get it from Git again, or name a folder that holds it with INTER_DIR.'))
def font(kind,px): return ImageFont.truetype(os.path.join(FD,FONTS[kind]),max(8,round(px*U)))
SS=2; GRAIN=1.5      # of 255 levels, a grain of its own in every colour channel, only in the 8 bit film
def text(items,shadow=.55):
    """items: (string, font kind, px, x fraction, y fraction, anchor, tracking em). Returns premade RGBA float layers (white text alpha, soft shadow alpha)."""
    im=Image.new('L',(W*SS,H*SS),0); d=ImageDraw.Draw(im)
    for s,k,px,x,y,an,tr in items:
        f=font(k,px*SS); X=x*W*SS; Y=y*H*SS
        if tr:
            w=sum(f.getlength(ch)+tr*px*U*SS for ch in s)-tr*px*U*SS; X-= {'l':0,'m':w/2,'r':w}[an[0]]
            for ch in s: d.text((X,Y),ch,255,font=f,anchor='l'+an[1]); X+=f.getlength(ch)+tr*px*U*SS
        else: d.text((X,Y),s,255,font=f,anchor=an)
    im=im.resize((W,H),Image.LANCZOS); t=np.asarray(im,np.float32)/255
    sh=np.asarray(im.filter(ImageFilter.GaussianBlur(26*U)),np.float32)/255*2.4+np.asarray(im.filter(ImageFilter.GaussianBlur(5*U)),np.float32)/255*.9
    return t,np.clip(sh,0,1)*shadow
LAY={'main':lambda s:[(s,'Light',76,.5,.83,'ms',0)],'place':lambda s:[(s,'Medium',42,.075,.845,'ls',.01)],'invite':lambda s:[(s,'Light',84,.5,.545,'ms',0)],'address':lambda s:[(s,'Regular',44,.5,.945,'ms',.01)]}
def card():
    x=.075; return [('World Mission Society','Medium',62,x,.375,'ls',0),('Church of God','Medium',62,x,.445,'ls',0),('6720 W Sahara Ave, Las Vegas','Regular',42,x,.535,'ls',.005),('We love because he first loved us.','Light',42,x,.655,'ls',0),('1 Jn 4:19','Regular',40,x,.712,'ls',.01)]
CACHE={}
def layer(key,mk):
    if key not in CACHE: CACHE[key]=text(mk())
    return CACHE[key]
def ramp(t,a,b,fi=.45,fo=.45): return float(spec.smooth(t,a,a+fi)*(1-spec.smooth(t,b-fo,b))) if b<spec.DUR-.01 else float(spec.smooth(t,a,a+fi))
def put(img,lay,al):
    if al<=.002: return img
    t,s=lay; img=img*(1-(s*al)[...,None]); return img+(np.array([255,250,244],np.float32)-img)*(t*al)[...,None]
TS=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'bloom','temple_scale.json'); TSC=json.load(open(TS)) if os.path.exists(TS) else None
def framewidth(kind,t):
    if kind=='s': return float(spec.W_small(t)) if t<13 else None
    if kind=='l': return float(spec.W_large(t)) if 55<t<69.7 else None
    if TSC and 15.0<=t<=18.2: return float(np.interp(t,TSC['t'],TSC['frame_width_m']))
def bars(img,t):
    for name,m,kind in spec.BARS:
        fw=framewidth(kind,t)
        if not fw: continue
        px=m*1920/fw
        al=ramp(t,15.1,17.9) if kind=='temple' else float(spec.smooth(np.log(px),np.log(90),np.log(135))*(1-spec.smooth(np.log(px),np.log(720),np.log(900))))
        if al<=.003: continue
        x0=.075*W; y=.895*H; im=Image.new('L',(W*SS,H*SS),0); d=ImageDraw.Draw(im); h=max(2,4*U*SS); d.rectangle((x0*SS,y*SS-h/2,(x0+px*U)*SS,y*SS+h/2),fill=255); im=im.resize((W,H),Image.BOX); b=np.asarray(im,np.float32)/255
        img=put(img,(b,np.asarray(im.filter(ImageFilter.GaussianBlur(7*U)),np.float32)/255*.6),al); img=put(img,layer('bar'+name,lambda:[(name,'Medium',40,.075,.948,'ls',.06)]),al)
    return img
def load(sec,f):
    p=f'{FR}/{sec}/{f:05d}.png'
    if not os.path.exists(p):
        if A.strict: raise FileNotFoundError(f'{sec} frame {f}')
        return None
    im=Image.open(p).convert('RGB')
    if A.strict and im.size != (W,H): raise ValueError(f'{sec} {f} requires {W}x{H}, found {im.size}')
    im=im if im.size==(W,H) else im.resize((W,H),Image.LANCZOS)
    return np.asarray(im,np.float32)
ORDER=list(spec.SECTIONS)
def base(f):
    t=f/spec.FPS
    for A_,B_,a0,b0 in spec.FADES:
        if a0<=t<=b0:
            x,y=load(A_,f),load(B_,f); k=float(spec.smooth(t,a0,b0))
            if x is None or y is None: return y if x is None else x
            return (((x/255)**2.2*(1-k)+(y/255)**2.2*k)**(1/2.2))*255
    for s in ORDER:
        lo=next((b for A_,B_,a,b in spec.FADES if B_==s),-1); hi=next((a for A_,B_,a,b in spec.FADES if A_==s),1e9)
        if lo<t<hi or(lo==-1 and t<hi): return load(s,f)
def petal(img,f):
    t=f/spec.FPS; p=track.place(t); fn=f'{FR}/petal/{f:05d}.png'
    if p is None: return img
    if A.strict and os.environ.get('NATIVE_REVIEW') == 'true' and 306 <= f < 1070 and not os.environ.get('ONE_PETAL_LIGHT'):
        raise ValueError('Strict native assembly needs the measured light table for this flight')
    if not os.path.exists(fn):
        if A.strict: raise FileNotFoundError(f'petal frame {f}')
        return img
    x,y,w=p; S=w*W*track.canvas(t); im=Image.open(fn).convert('RGBA'); cx,cy=x*W,y*H; k=im.size[0]/S
    if A.strict and (im.width != im.height or k < .95):
        raise ValueError(f'petal {f} is too small for native assembly')
    q=im.convert('RGBa').transform((W,H),Image.AFFINE,(k,0,im.size[0]/2-cx*k,0,k,im.size[1]/2-cy*k),Image.BICUBIC) if k<1.4 else None
    if q is None:
        n=max(4,int(round(S))); sm=im.convert('RGBa').resize((n,n),Image.LANCZOS); kk=n/S; q=sm.transform((W,H),Image.AFFINE,(kk,0,n/2-cx*kk,0,kk,n/2-cy*kk),Image.BICUBIC)
    q=np.asarray(q,np.float32); al=q[...,3:]/255
    return light.lay(img,q[...,:3],al,t)          # its shadow on the asphalt is part of the petal pictures, and it leaves the frame by itself
def frame(f):
    t=f/spec.FPS; img=base(f)
    if img is None and A.strict: raise ValueError(f'no background at {f}')
    if img is None: img=np.full((H,W,3),(60,0,60),np.float32)
    if A.plain: return img
    img=petal(img,f)
    for a0,b0,k,s in spec.TEXT:
        if a0<=t<=b0 and k in LAY:
            if s=='God is love.': img=put(img,layer(s,lambda:[(s,'Light',104,.5,.52,'ms',0)]),ramp(t,a0,b0))
            else: img=put(img,layer(k+s,lambda:LAY[k](s)),ramp(t,a0,b0,.35 if t<1 else .45))
    if t>=73.5: img=put(img,layer('card',card),float(spec.smooth(t,73.5,74.2)))
    return bars(img,t)
if __name__=='__main__':
    R=[int(x) for x in A.list.split()] if A.list else range(A.start,A.end,A.step); mp4=A.out.endswith('.mp4'); rng=np.random.default_rng(1)
    TAG='-colorspace bt709 -color_primaries bt709 -color_trc bt709'.split(); RATE='-maxrate 120M -bufsize 240M'.split(); SND=['-ss',str(A.start/spec.FPS),'-i',A.audio,'-c:a','aac','-b:a','224k','-shortest'] if A.audio else []      # the ceiling only matters at 3840x2160: a whole film stays under 1.3 GB
    def film(path,pix,*codec): return subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt',pix,'-s',f'{W}x{H}','-r',str(spec.FPS),'-i','-',*SND,'-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int',*codec,*RATE,*TAG,'-movflags','+faststart',path],stdin=subprocess.PIPE)
    # 8 bit H.264 plays everywhere, but in smooth dark places it draws rings, in brightness and in colour. Fine grain in every colour channel dissolves both, if the colours are kept well (chromaoffset). The master has 10 bits and needs none.
    out=[film(A.out,'rgb24','-c:v','libx264','-preset','slow','-tune','grain','-crf','18','-aq-mode','3','-chromaoffset','-8','-pix_fmt','yuv420p')] if mp4 else []
    if A.master: out.append(film(A.master,'rgb48le','-c:v','libx265','-preset','medium','-crf','15','-x265-params','log-level=error:aq-mode=3:sao=0:open-gop=0:keyint=48:min-keyint=1:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited','-pix_fmt','yuv420p10le','-tag:v','hvc1'))
    if not mp4: os.makedirs(A.out,exist_ok=True)
    for f in R:
        im=frame(f); n=rng.uniform(-.5,.5,im.shape[:2])[...,None]; g=rng.normal(0,GRAIN,im.shape)+rng.uniform(-.5,.5,im.shape)-n if mp4 else 0; eight=np.clip(im+n+g,0,255).round().astype(np.uint8)
        if mp4: out[0].stdin.write(eight.tobytes())
        else: Image.fromarray(eight).save(f'{A.out}/{f:05d}.png')
        if A.master: out[-1].stdin.write(np.clip((im+n/4)*257,0,65535).round().astype('<u2').tobytes())
    for p in out: p.stdin.close()
    sys.exit(max([abs(p.wait()) for p in out],default=0))
