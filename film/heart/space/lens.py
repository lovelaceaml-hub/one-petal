"""One Petal, Heart. 28 seconds from the Sun to the luminous point."""
import argparse,ctypes as ct,math,time
from pathlib import Path
import cv2,numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
from flight_curve import FIRST,LAST,rate,logwidth,pan
from recut.space.lens import Camera as Base,anchor,resize,smooth,label
from recut.space.cone import Volume
import spec
cv2.setNumThreads(1)
P,D,F,I=ct.c_void_p,ct.c_double,ct.c_float,ct.c_int
exposure=PchipInterpolator(
    [13.8,16.3,18.3,19.35,20.1,20.49,20.78,21.04,21.34,21.75,22.5,23.5,24.5,25.3],
    [1.,1.02,1.05,.97,.93,.885,.85,.99,1.07,1.055,1.09,1.20,.83,.85])
class Camera(Base):
    """Use the same three Cycles scales and tilted companion models as Daylight."""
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
        self.available=set()
        if labels:self.size=label(w,h,spec.BARS[-1][0],'size')
        if web:self.volume=Volume(w,h)
        self.heart=None
    def stars(self,log,step,shift,speed):
        w,h=self.w,self.h
        self.maps(log)
        if 16.24<log<22.49 and self.mask&8 and 19 not in self.available:
            from gas import clouds
            gas=clouds()
            self.optics.lightmap(19,gas.shape[0],gas.ctypes.data)
            self.available.add(19)
        q,u=self.np0,self.np1
        q.fill(0.);u.fill(0.)
        self.optics.spiral(q.ctypes.data,u.ctypes.data,log,step,shift,speed,self.mask)
        cv2.GaussianBlur(u,(5,5),max(.55,.655*w/1920.),dst=u)
        cv2.add(q,u,q)
        # Glow is calculated from uncapped linear radiance. A tiny amount of
        # horizontal scattering around bright stars gives the lens a soft edge.
        glow=cv2.resize(q,(w//4,h//4),interpolation=cv2.INTER_AREA)
        np.minimum(glow,9,out=glow)
        small=cv2.GaussianBlur(glow,(7,5),1.06,sigmaY=.82)
        far=cv2.resize(glow,(w//16,h//16),interpolation=cv2.INTER_AREA)
        medium=cv2.resize(cv2.GaussianBlur(far,(9,9),1.52),(w//4,h//4),interpolation=cv2.INTER_LINEAR)
        large=cv2.resize(cv2.GaussianBlur(far,(23,23),4.5),(w//4,h//4),interpolation=cv2.INTER_LINEAR)
        cv2.addWeighted(small,.52,medium,.31,0,glow)
        cv2.addWeighted(glow,1.,large,.17,0,glow)
        out=self.frame
        self.color.color(q.ctypes.data,glow.ctypes.data,out.ctypes.data,w,h,log,float(exposure(log)),0.)
        return out
    def render(self,i):
        w,h=self.w,self.h
        log=float(logwidth(i));step=float(rate(i)*math.log(10))
        vp=float(pan(logwidth(i+.5))-pan(logwidth(i-.5)))
        fade=smooth(log,22.90,23.61) if self.web else 0.
        heart=smooth(log,26.51,26.86) if self.web else 0.
        if fade<1.:out=self.stars(log,step,pan(log),vp)
        if fade>0 and heart<1.:
            web=self.volume.render(log,step,0.)
            if fade==1.:out=web
            else:cv2.addWeighted(out,1.-fade,web,fade,0,out)
        if heart>0:
            if self.heart is None:
                from heart_lens import Heart
                self.heart=Heart(w,h)
            light=self.heart.render(i,log,step)
            if heart==1.:out=light
            else:cv2.addWeighted(out,1.-heart,light,heart,0,out)
        if i<FIRST+22:
            # Exact 1488 opening and matching incoming distance derivative.
            f=brentq(lambda a:np.log10(spec.W_large(a/24))-log,1487,1507,xtol=1e-6)
            k=int(max(1488.,f));r=max(0.,f-k)
            clean=cv2.addWeighted(resize(anchor(k),w,h),1-r,resize(anchor(k+1),w,h),r,0)
            m=smooth(i,FIRST+10,FIRST+22)
            cv2.addWeighted(out,m,clean,1-m,0,out)
        if i>LAST-10:
            m=smooth(i,LAST-10,LAST)
            cv2.addWeighted(out,1-m,resize(anchor(1710),w,h),m,0,out)
        if self.labels:
            # The later verse belongs to the film's common lettering pass.
            width=spec.BARS[-1][1]*1920/(10**log)
            alpha=smooth(width,95,193)*(1-smooth(width,728,936))
            if alpha>.0002:
                x=.075*w;y=.895*h;end=x+width*w/1920.;s=4.
                z0=int(y-s*w/3840.);z1=int(y+s*w/3840.+1.);outer=int(end)+1
                sq=out[z0:z1,int(x):outer]
                coverage=np.clip(end-np.arange(int(x),outer,dtype='f'),0,1)*alpha
                sq[:]=(sq*(1-coverage[None,:,None])+np.array([255,250,244])*257.*coverage[None,:,None]).astype(np.uint16)
                self.size(out,alpha)
        return out
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--width',type=int,default=1920)
    a.add_argument('--mask',type=int,default=63)
    a.add_argument('--no-web',action='store_true')
    a.add_argument('--no-labels',action='store_true')
    a.add_argument('frames',type=int,nargs='+')
    a.add_argument('--out',type=Path,default=Path('probe'))
    args=a.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    c=Camera(args.width,args.mask,not args.no_web,not args.no_labels)
    for i in args.frames:
        p=args.out/('%04d.png'%i)
        t=time.perf_counter();cpu=time.process_time()
        frame=c.render(i)
        print(i,round(time.perf_counter()-t,3),round(time.process_time()-cpu,3),round(float(frame.mean()/257),2),round(float(frame.max()/257),2),flush=True)
        assert cv2.imwrite(str(p),cv2.cvtColor(frame,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_PNG_COMPRESSION,1])
