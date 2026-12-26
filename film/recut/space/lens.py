"""One Petal. Render the 20 second uninterrupted slow camera, frames 2016 through 2495."""
from pathlib import Path
import argparse,time,math
import ctypes as ct
import numpy as np
import cv2
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import spec
from flight_curve import FIRST,LAST,rate,logwidth,pan
cv2.setNumThreads(1)
P,D,F,I=ct.c_void_p,ct.c_double,ct.c_float,ct.c_int
def smooth(v,a,b):
    u=max(0,min(1,(v-a)/(b-a)))
    return u*u*u*(10+u*(6*u-15))
@lru_cache(maxsize=3)
def anchor(i):
    p=Path('anchors')/('%d.png'%i)
    im=cv2.imread(str(p),cv2.IMREAD_UNCHANGED)
    if im is None:raise FileNotFoundError(p)
    return cv2.multiply(im,(16,16,16,16))
from scipy.interpolate import PchipInterpolator
# Ease exposure through the first appearance of the core. Keep the incoming
# camera exactly level until the solar-system handoff is complete.
exposure=PchipInterpolator(
    [13.8,16.3,18.3,19.35,20.1,20.49,20.78,21.04,21.34,21.75,22.5,23.5,24.5,25.3],
    [1.,1.,.94,.86,.79,.72,.70,.875,.987,1.015,1.08,1.20,.83,.85])
def read_plate(name):
    import OpenEXR
    p=Path('stars')/(name+'.exr')
    with OpenEXR.File(str(p)) as exr:
        a=exr.channels()['RGB'].pixels
        assert a.ndim==3 and a.shape[2]==3
        return np.asarray(a,'f').copy()
def resize(im,w,h):
    return im if im.shape[:2]==(h,w) else cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
def label(w,h,words,category):
    geom={'verse':('InterDisplay-Light.otf',104,.50,.52,'ms',0),
          'size':('Inter-Medium.otf',40,.075,.948,'ls',.06)}[category]
    filename,px,x,y,align,tracking=geom
    font_path=Path(spec.__file__).resolve().parent/'assets'/'fonts'/filename
    u=w/1920;ss=3
    font=ImageFont.truetype(str(font_path),round(px*u*ss))
    m=Image.new('L',(w*ss,h*ss),0)
    z=ImageDraw.Draw(m)
    pos=x*w*ss
    if tracking:
        for ch in words:
            z.text((pos,y*h*ss),ch,font=font,anchor=align,fill=255)
            pos+=font.getlength(ch)+px*u*ss*tracking
    else:z.text((pos,y*h*ss),words,font=font,anchor=align,fill=255)
    m=m.resize((w,h),Image.Resampling.LANCZOS)
    l,t,r,b=m.getbbox();r=min(w,r+int(71*u));l=max(0,l-int(71*u));t=max(0,t-int(71*u));b=min(h,b+int(71*u))
    a=np.ascontiguousarray(np.asarray(m,dtype='f')[t:b,l:r])/255.
    v=max(.6,26*u)
    shadow=np.clip(cv2.GaussianBlur(a,(0,0),v)*2.2+cv2.GaussianBlur(a,(0,0),max(.6,4*u))*.82,0,1)*.65
    def apply(img,alpha):
        q=img[t:b,l:r]
        base=q.astype('f')*((1-shadow*alpha)*(1-a*alpha))[...,None]
        q[:]=np.clip(base+(a*alpha)[...,None]*np.array([255,250,244],'f')*257+.5,0,65535).astype(np.uint16)
    return apply
class Camera:
    def __init__(self,w,mask=63,web=True,labels=True):
        h=w*9//16
        assert w%64==0 and h%4==0
        self.w,self.h,self.mask,self.web,self.labels=w,h,mask,web,labels
        self.np0=np.empty((h,w,3),'f');self.np1=np.empty_like(self.np0)
        self.frame=np.empty((h,w,3),'<u2')
        self.color=ct.CDLL('./color.so')
        self.color.color.argtypes=[P,P,P,I,I,F,F,F]
        self.color.color.restype=None
        self.optics=ct.CDLL('./spiral.so')
        self.optics.start(w,h)
        self.optics.lightmap.argtypes=[I,I,P]
        self.optics.spiral.argtypes=[P,P,D,D,D,D,I]
        self.optics.spiral.restype=None
        from cone import Volume
        if web:self.volume=Volume(w,h)
        self.available=set()
        if labels:
            self.verse=label(w,h,spec.TEXT[6][3],'verse')
            self.size=label(w,h,spec.BARS[-1][0],'size')
    def maps(self,log):
        def install(i,img):
            a=np.ascontiguousarray(img,'f')
            assert a.shape[0]==a.shape[1] and a.shape[2]==3 and np.isfinite(a).all()
            self.optics.lightmap(i,a.shape[0],a.ctypes.data);self.available.add(i)
        if 16.249<log<23.551 and self.mask&8:
            # Match the active physical support of each plate in spiral.cpp.
            for i,n,need in ((0,'wide',log>19.69),(1,'inner',18.95<log<20.20),(2,'solar',log<19.56)):
                if need and i not in self.available:install(i,read_plate(n))
        if 20.35<log<24.45 and self.mask&16 and 3 not in self.available:
            for k in range(4):install(k+3,read_plate('neighbour%d'%(2+k)))
        if 20.53<log<25.07 and self.mask&32 and 7 not in self.available:
            a=read_plate('remote');assert a.shape==(960,1280,3)
            for i in range(12):
                x,y=320*(i%4),320*(i//4)
                c=a[y:y+320,x:x+320]
                c=c/max(.025,float(np.percentile(c.mean(-1),99.62)))
                install(i+7,np.minimum(3.0,c))
    def render(self,i):
        w,h=self.w,self.h
        t=i/24.
        log=float(logwidth(i))
        step=float(rate(i)*math.log(10))
        vp=float(pan(logwidth(i+.5))-pan(logwidth(i-.5)))
        message=smooth(t,98.07,98.68)*(1-smooth(t,101.63,102.30)) if self.labels else 0
        fade=smooth(log,22.90,23.61) if self.web else 0.
        if fade<1.:
            q,u=self.np0,self.np1
            q.fill(0.);u.fill(0.)
            if log<25.08:
                self.maps(log)
                self.optics.spiral(q.ctypes.data,u.ctypes.data,log,step,pan(log),vp,self.mask)
                sigma=max(.55,.675*w/1920.)
                cv2.GaussianBlur(u,(5,5),sigma,dst=u)
                cv2.add(q,u,q)
            # The same optical shoulder is used throughout so that stars enter smoothly.
            glow=cv2.resize(q,(w//4,h//4),interpolation=cv2.INTER_AREA)
            np.minimum(glow,7,out=glow)
            small=cv2.GaussianBlur(glow,(5,5),.83)
            far=cv2.resize(glow,(w//16,h//16),interpolation=cv2.INTER_AREA)
            medium=cv2.resize(cv2.GaussianBlur(far,(9,9),1.4),(w//4,h//4),interpolation=cv2.INTER_LINEAR)
            large=cv2.resize(cv2.GaussianBlur(far,(23,23),4.5),(w//4,h//4),interpolation=cv2.INTER_LINEAR)
            cv2.addWeighted(small,.55,medium,.28,0,glow)
            cv2.addWeighted(glow,1.,large,.17,0,glow)
            out=self.frame
            self.color.color(q.ctypes.data,glow.ctypes.data,out.ctypes.data,w,h,log,float(exposure(log)),message)
        if fade>0:
            web=self.volume.render(log,step,message)
            if fade==1.:out=web
            else:cv2.addWeighted(out,1.-fade,web,fade,0,out)
        if i<FIRST+22:
            # Retain the shrinking Sun and inner bodies through the lift into the local catalogue.
            from scipy.optimize import brentq
            f=brentq(lambda a:np.log10(spec.W_large(a/24))-log,1487,1507,xtol=1e-6)
            k=int(max(1488.,f));r=max(0.,f-k)
            clean=cv2.addWeighted(resize(anchor(k),w,h),1-r,resize(anchor(k+1),w,h),r,0)
            m=smooth(i,FIRST+10,FIRST+22)
            cv2.addWeighted(out,m,clean,1-m,0,out)
        if i>LAST-9:
            m=smooth(i,LAST-9,LAST)
            cv2.addWeighted(out,1-m,resize(anchor(1710),w,h),m,0,out)
        if self.labels:
            if message>.0002:self.verse(out,message)
            width=spec.BARS[-1][1]*1920/(10**log)
            alpha=smooth(width,95,193)*(1-smooth(width,728,936))
            if alpha>.0002:
                x=.075*w;y=.895*h;end=x+width*w/1920.;s=4.
                z0=int(y-s*w/3840.);z1=int(y+s*w/3840.+1.);outer=int(end)+1
                sq=out[z0:z1,int(x):outer]
                coverage=np.minimum(1,np.maximum(0,end-np.arange(int(x),outer,dtype='f')))*alpha
                sq[:]=(sq*(1-coverage[None,:,None])+np.array([255,250,244])*257.*coverage[None,:,None]).astype(np.uint16)
                self.size(out,alpha)
        return out
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--width',type=int,default=1920)
    a.add_argument('--mask',type=int,default=63)
    a.add_argument('--no-web',action='store_true')
    a.add_argument('--no-labels',action='store_true')
    a.add_argument('--start',type=int,default=FIRST);a.add_argument('--end',type=int,default=LAST+1)
    a.add_argument('--step',type=int,default=1);a.add_argument('--list',type=int,nargs='+')
    a.add_argument('--out',type=Path,default=Path('probe'))
    args=a.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    c=Camera(args.width,args.mask,not args.no_web,not args.no_labels)
    for i in args.list or range(args.start,args.end,args.step):
        p=args.out/('%04d.png'%i)
        t=time.perf_counter();cpu=time.process_time()
        frame=c.render(i)
        print(i,round(time.perf_counter()-t,3),round(time.process_time()-cpu,3),round(float(frame.mean()/257),2),round(float(frame.max()/257),2),flush=True)
        assert cv2.imwrite(str(p),cv2.cvtColor(frame,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_PNG_COMPRESSION,1])
