"""Atmosphere, focus, shutter integration and type on the new daylight scene."""
import cv2
import numpy as np
from recut import walking,doors
from recut.look import WD,finish,ink,LINES,smooth,W,H
cv2.setNumThreads(1)

def clamp(a):return np.clip(a,0.,1.)
def curve(a):
    z=clamp(a)
    return z*z*(3.-2.*z)
def daylight(x):
    # ACES fitted response, shoulder set to leave room for the sun in the glass.
    x=np.maximum(x,0.)*np.float32([.765,.716,.656])
    a=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)
    return clamp(a)**(1/2.2)

def desert_sky(cam,w,h):
    """Two layers of wind-stretched cloud seen along the actual sky rays."""
    _,r,u,f=cam[:4]
    lens=cam[5,0]
    hh=int(h*.32)
    s=min(w,1792)/w
    hh2=int(hh*s);ww=int(w*s)
    x=(np.arange(ww,dtype='f4')[None,:]+.5-ww*.5)/(lens*s)
    y=(h*.5*s-.5-np.arange(hh2,dtype='f4')[:,None])/(lens*s)
    vx=f[0]+x*r[0]+y*u[0];vy=f[1]+x*r[1]+y*u[1];vz=f[2]+x*r[2]+y*u[2]
    z=vz/np.sqrt(1+x*x+y*y)
    ray=np.maximum(.024,z+.058)
    rng=np.random.default_rng(7645)
    def fbm(mx,my,octaves):
        value=0.
        for i in range(octaves):
            a=rng.standard_normal((201,201),dtype=np.float32)
            value+=cv2.remap(a,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)*(.543**i)
            mx,my=1.826*mx-.944*my,.944*mx+1.826*my
        return value
    # Low clouds flatten towards the horizon. Upper cirrus has a separate drift.
    xx=vx/ray;yy=vy/ray
    d=fbm(xx*1.14,yy*1.34,6)
    eddy=fbm(xx*.83+38,yy*1.12,4)
    edge=fbm(xx*3.23+d*.85,yy*3.1+eddy*.73,5)
    seed=.78*d+.32*edge
    top=curve((seed-1.19)*1.46)
    low=curve((seed-.76)*1.02)*curve((z-.006)*20)
    wisp=curve(.42*fbm(xx*.76,yy*2.23+.52*xx+.55*d,5)-.31)
    haze=curve((z+.042)*4.84)[...,None]
    blue=np.float32([.207,.529,.801])
    white=np.float32([.948,.905,.822])
    sky=blue*haze+white*(1-haze)
    grazing=curve(.32+.77*x-.6*z)[...,None]
    sky=sky*(1.-.15*grazing)+np.float32([1.,.94,.83])*(.15*grazing)
    line=wisp[...,None]*.155
    sky=sky*(1-line)+.95*line
    cloud=low[...,None]*.70
    # A blue-grey underside and a broad sunlit edge.
    slope=cv2.GaussianBlur(top,(0,0),max(1.,ww*.006))
    rim=clamp(top-cv2.warpAffine(slope,np.float32([[1,0,-ww*.007],[0,1,ww*.005]]),(ww,hh2),borderMode=cv2.BORDER_REPLICATE))
    cumulus=np.float32([.872,.878,.909])+np.maximum(top*.067,rim*.20)[...,None]
    sky=sky*(1-cloud)+cloud*cumulus
    return cv2.resize(clamp(sky),(w,hh),interpolation=cv2.INTER_CUBIC)

class Morning:
    def __init__(self,key='b'):
        c=doors.CAMERA
        if key=='a':c=c|dict(pos=[walking.ORG[0]-3.70,-53.3,8.12],h=6.60,p=9.75)
        self.scene=s=doors.Scene(key,c)
        h,w=s.h,s.w
        self.h,self.w=h,w
        self.still=daylight(s.base)
        sky=desert_sky(s.camera,w,h)
        m=sky.shape[0]
        far=(s.depth[:m]>30000).astype('f4')
        far=cv2.GaussianBlur(far,(3,3),.60)[...,None]
        self.still[:m]+=far*(sky-self.still[:m])
        self.still=clamp(self.still)
        # The same glass and painted panels shine throughout the approach.
        # A physically small source spreads in the lens, softly at two radii.
        energy=clamp((s.base@np.float32([.21,.72,.07])-1.5)*.37)
        energy[:int(.22*h)]=0
        glow=cv2.GaussianBlur(energy,(0,0),w*.0028)
        glow+=cv2.GaussianBlur(energy,(0,0),w*.0084)*.45
        self.glow=glow
        self.still[self.still<0]=0
        # Limit expensive new exposures to the portion containing the walkers.
        self.clip=slice(int(.376*h),int(.85*h))
        self.plate=self.still.copy()
        self.plate+=self.glow[...,None]*np.float32([.092,.074,.055])
        self.plate=np.uint16(clamp(self.plate)*65535.+.5)
        self.smallgrad=self.light_roll()
        self.still=None
    @staticmethod
    def light_roll():
        # Warm flare from high camera right. At the transition it shares the
        # blossom centre, then quickly falls off as the new lens finds focus.
        y,x=np.mgrid[:270,:480].astype('f4')
        x=x/480;y=y/270
        return np.exp(-((x-1.08)**2+(.67*y+.1)**2)*5.7)*.21
    def picture(self,i,preview=False):
        s=self.scene
        t=(i-2640)/24
        time=t if t>=.76 else max(0.,t+.76)**2/3.04
        if preview:
            a=s.actors(time,2)[self.clip]
        else:
            a=cv2.addWeighted(s.actors(max(0.,time-.122/24),2)[self.clip],.5,
                              s.actors(time+.122/24,2)[self.clip],.5,0)
        # In the plate resolve moving colour only where there is a change.
        lo=max(int(.38*self.h),self.clip.start)
        base=self.plate.copy()
        diff=cv2.absdiff(a,s.base[self.clip])
        mask=cv2.cvtColor(diff,cv2.COLOR_RGB2GRAY)>1.e-7
        base[self.clip][mask]=np.uint16(65535.*clamp(daylight(a[mask])+self.glow[self.clip][mask,None]*np.float32([.092,.074,.055]))+.5)
        t0=smooth(time,0.,10.6)
        # Optical push. Every sample in the closest framing has a native pixel.
        zoom=1.012+.444*(1.-(1-min(1.,time/10.24))**1.90)
        center=.5+.027*t0
        k=s.w/(W*zoom)
        m=np.float32([[k,0,(s.w-1)*.5-k*(W-1)*.5],[0,k,center*(s.h-1)-k*(H-1)*.5]])
        if s.w<W: m[0,2]-=s.w*.019
        if k>1.075:base=cv2.GaussianBlur(base,(3,3),.51*(k-1.)/.47+.26)
        b=cv2.warpAffine(base[...,::-1],m,(W,H),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
        picture=finish(b,i)
        intensity=.48+.48*(1-smooth(t,0.,3.48))
        tint=np.float32([54480,62100,65535])
        fog=cv2.resize(self.smallgrad*intensity,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]
        return np.uint16(picture+(tint-picture)*fog+.5)

def type_over_picture(img,i):
    """Keep the wall lettering and every doorway in the clear above the text."""
    t=i/24.
    a=smooth(t,110.74,111.95)
    b=smooth(t,111.80,112.65)
    if a<=.0001:return img
    top=round(.559*H)
    ry=(np.arange(top,H,dtype='f4')/H-.559)/.426
    tint=np.float32([5890,3545,3090])
    haze=(.934*curve(ry*.94+.12)*a)[:,None,None]
    bar=img[top:]
    img[top:]=np.uint16(bar*(1-haze)+tint*haze+.5)
    first,second=LINES['name'].rsplit(' Church ',1)
    ink(img,first,119,850,'medium',51,a,shadow=.53)
    ink(img,'Church '+second,119,911,'medium',51,a,shadow=.53)
    ink(img,LINES['cardaddr'],120,981,'regular',36,a,shadow=.36)
    ink(img,LINES['verse'],1800,913,'regular',44,b,align='right',shadow=.40)
    ink(img,LINES['ref'],1800,979,'medium',35,b,.022,'right',rgb=(255,218,185),shadow=.33)
    return img

if __name__=='__main__':
    import sys,time
    start=time.monotonic()
    key=sys.argv[1]
    day=Morning(key)
    for arg in sys.argv[2:]:
        i=int(arg)
        pic=type_over_picture(day.picture(i,True),i)
        cv2.imwrite(str(WD/'daylight'/(key+'-view-%04d.jpg'%i)),np.uint8(pic>>8),[1,95])
        print(i,'elapsed',round(time.monotonic()-start,1),flush=True)
