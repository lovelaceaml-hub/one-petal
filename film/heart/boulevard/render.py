"""Render the Heart boulevard layer from the survey, without type or foreground petal."""
import argparse,ctypes as C,os,sys,time,resource
from pathlib import Path
import cv2
import numpy as np
from heart.boulevard import lens,join,marquee
cv2.setNumThreads(1)
WD=Path(os.environ['ONE_PETAL_WORK'])/'boulevard'
def f32(q):return np.ascontiguousarray(q,dtype='f4')

class Engine:
    def __init__(self,w,threads=1):
        self.w=w; self.h=w*9//16
        t0=time.monotonic()
        lib=C.CDLL(str(WD/'terrace.so'))
        self.lib=lib
        lib.init.restype=C.c_int
        lib.init.argtypes=[C.c_char_p,C.c_int]
        m=lib.init(str(WD/'build').encode(),threads)
        if m<1:raise RuntimeError('invalid geometry')
        print('scene',m,'triangles',round(time.monotonic()-t0,2),'seconds',
              round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),'MiB',flush=True)
        ptr=np.ctypeslib.ndpointer(dtype='f4',flags=('C_CONTIGUOUS',))
        lib.picture.restype=C.c_int
        lib.picture.argtypes=[C.c_float,C.c_int,C.c_int,C.c_int,ptr,ptr,C.c_int,ptr,C.c_int,ptr,ptr,ptr]
        self.road=np.fromfile(WD/'build/median.bin','f4').reshape(-1,3)
        self.traffic=dict(np.load(WD/'build/traffic.npz'))
        rng=np.random.default_rng(4105)
        cars=[]
        for side in (-1,1):
            for lane in range(5):
                if lane in (1,2):speed=rng.uniform(12.,15.)
                elif lane==3:speed=rng.uniform(7.,10.)
                else:speed=rng.uniform(3.,5.)
                u=-4280.+rng.uniform(0,18.)
                while u<-2670:
                    cars.append([side*(6.26+3.63*lane+rng.normal(0.,.12)),u,side*speed,
                                 rng.uniform(.92,1.12),rng.integers(6),rng.random()])
                    u+=rng.uniform(7.1,12.)+rng.exponential(speed*.85)
        self.vehicles=np.array(cars)
    def traffic_at(self,t):
        a=self.vehicles
        y=a[:,1]+a[:,2]*(t-70.5)
        s=np.interp(y,self.road[:,0],self.road[:,1])
        z=np.interp(y,self.road[:,0],self.road[:,2])
        dx=np.interp(y+.30,self.road[:,0],self.road[:,1])-np.interp(y-.30,self.road[:,0],self.road[:,1])
        c=np.c_[a[:,0]+s,y,z+.276,np.sign(a[:,2])*np.pi/2.-np.arctan2(dx,.60),a[:,3],a[:,4],a[:,2],a[:,5]]
        B=self.traffic
        q=B['cars']; d=B['d'];route=B['p']
        u=q[:,0]+q[:,1]*(t-70.5)
        i=np.clip(np.searchsorted(d,u)-1,0,len(d)-2)
        f=(u-d[i])/np.maximum(d[i+1]-d[i],1e-6)
        dp=route[i+1]-route[i]
        p=route[i]+f[:,None]*dp
        direction=dp/np.maximum(np.linalg.norm(dp,axis=1,keepdims=True),.001)
        pos=lens.pose(t)[:3]
        towards=pos-p
        l=np.maximum(np.linalg.norm(towards,axis=1),1.)
        dot=np.sum(towards*direction,axis=1)/l
        rgb=np.where((dot<0)[:,None],[1.,.029,.01],[1.,.84,.65])
        glow=q[:,2]*(.16+np.abs(dot)**1.7)*np.where(dot<0,.95,2.5)
        p[:,2]+=1.
        return f32(c),f32(np.c_[p,rgb,glow,np.full(len(p),.98)])
    def expose(self,t,n):
        # Shift the whole exposure window, except at the exact matching panel.
        width=(.47+.071*float(lens.smooth((t-79.)/3.)))*float(.23+.77*lens.smooth((t-70.5)/1.32))
        shutter=((np.arange(n)+.5)/n-.5)*width/24.
        camera=f32([lens.camera(t+offset) for offset in shutter])
        cars,moving=self.traffic_at(t)
        image=np.zeros((self.h,self.w,3),'f4')
        depth=np.zeros(image.shape[:2],'f4')
        first=np.zeros((*depth.shape,4),'f4')
        ok=self.lib.picture(t,self.w,self.h,len(camera),camera,cars,len(cars),moving,len(moving),image,depth,first)
        if not ok:raise RuntimeError('trace failed')
        return image,depth,first
    def picture(self,t,n):
        if t==lens.FIRST/24:return marquee.center(self.w)
        if t>=83.25:return join.retained(t,self.w)
        img,depth,panel=self.expose(t,n)
        return join.rejoin(develop(img,depth,panel,t),depth,t)

def aces(x):
    return np.maximum(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0)**(1/2.2)
def downsample_bloom(q,scale,r):
    w,h=q.shape[1],q.shape[0]
    b=cv2.resize(q,(max(1,w//scale),max(1,h//scale)),interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(b,(0,0),r),(w,h),interpolation=cv2.INTER_CUBIC)
def develop(img,depth,panel,t):
    h,w=depth.shape
    wfrac=w/1920.
    scene=np.minimum(img,9.)
    alpha=panel[...,3]
    opening=alpha>.995
    # The display in the near field is already in display RGB.
    bloom=np.maximum(scene-.13,0)
    bloom[opening]=0.
    glow=downsample_bloom(bloom,2,1.7*wfrac)*.173
    glow+=downsample_bloom(bloom,4,max(.69,2.72*wfrac))*.164
    glow+=downsample_bloom(bloom,8,max(.87,4.32*wfrac))*.112
    exposure=.736-.071*float(lens.smooth((t-80.2)/2.4))
    m=aces((scene+glow)*exposure)
    m*=np.float32([1.,.996,1.012])
    gray=cv2.cvtColor(m,cv2.COLOR_RGB2GRAY)
    m=m*.823+gray[...,None]*.177
    if w>=1280:
        m=cv2.GaussianBlur(m,(5,5),.54*w/1920.)
    # Just enough grain for a smooth sky and the optics of the retained
    # background. The final pass handles stock effects across the cut.
    rng=np.random.default_rng(201+round(t*24))
    m+=(rng.standard_normal((h,w),dtype='f4')*.0049*np.sqrt(np.maximum(.01,gray)))[...,None]
    if t<71.60:
        m=m*(1.-alpha[...,None])+panel[...,:3]
    m=np.clip(m,0,1)
    return np.uint8(np.clip(m*255+.5,0,255))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--start',type=int,default=lens.FIRST)
    ap.add_argument('--end',type=int,default=lens.END)
    ap.add_argument('--step',type=int,default=1)
    ap.add_argument('--frames',type=str)
    ap.add_argument('--quality',choices=['draft','final'],default='draft')
    ap.add_argument('--size',default='640x360')
    ap.add_argument('--threads',default=1,type=int)
    ap.add_argument('--samples',default=0,type=int)
    ap.add_argument('--out',type=Path,default=WD/'check')
    ap.add_argument('--force',action='store_true')
    a=ap.parse_args()
    w,h=map(int,a.size.split('x'))
    assert w*9==h*16
    n=a.samples or (2 if a.quality=='draft' else 6)
    ids=list(map(int,a.frames.split(','))) if a.frames else list(range(a.start,a.end,a.step))
    a.out.mkdir(exist_ok=True,parents=True)
    todo=[f for f in ids if a.force or not (a.out/('%05d.png'%f)).is_file()]
    if not todo:return
    engine=Engine(w,a.threads)
    times=[]
    for i in todo:
        t0=time.monotonic()
        q=engine.picture(i/24,n)
        temp=a.out/('.%05d.png'%i)
        if not cv2.imwrite(str(temp),q[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,2]):raise OSError(temp)
        temp.replace(a.out/('%05d.png'%i))
        times.append(time.monotonic()-t0)
        print('frame',i,'time',round(i/24,3),'mean',round(float(q.mean()),1),'seconds',round(times[-1],3),
              'mean',round(float(np.mean(times)),3),'MiB',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),flush=True)

if __name__=='__main__':
    main()
