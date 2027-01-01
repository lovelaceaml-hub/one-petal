"""Check the framing, handoffs and rendered motion of the boulevard."""
from pathlib import Path
import argparse
import os
import cv2
import numpy as np
from heart.boulevard import lens,join
cv2.setNumThreads(1)

def project(p,t):
    x=lens.camera(t)
    q=(p-x[:3])@x[3:12].reshape(3,3).T
    if np.any(q[:,2]<=0):raise ValueError('behind camera')
    return .5+q[:,:2]/q[:,2:]*[.5,-8/9]/x[12]

def geometry():
    # Record the time for which the upper structure and balloon envelope
    # share the image. Verify the flight clears the monument during speech.
    from heart.boulevard.lattice import CENTER,TIP
    from heart.boulevard.landmarks import BALLOON,ground
    from heart.air.wind import pose
    z=float(ground(BALLOON[None])[0])+.27
    points=np.vstack([CENTER+[0.,0.,TIP],CENTER+[0.,0.,24.],
                      np.r_[BALLOON,z+54.86],np.r_[BALLOON,z+25.6]])
    route=np.arange(1720,1856)/24.
    ledge=np.array([project(points,t) for t in route])
    contained=((ledge>.012)&(ledge<.988)).all(axis=(1,2))
    seconds=contained.sum()/24
    if seconds<4.25:raise ValueError(('landmarks clipped too soon',seconds))
    marks=(route>=75.875)&(route<76.92)
    petal=np.array([pose(t) for t in route])
    gap=ledge[marks,0,0]-petal[marks,0]-petal[marks,2]*.60
    print('tower and balloon in frame',round(seconds,2),'seconds')
    print('closest gap between tower axis and petal edge during line',round(float(gap.min())*1920,1),'pixels')
    if not contained[marks].all():raise ValueError('landmark cropped during destination')
    if np.min(gap)<.044:raise ValueError('tower covered during line')
    sample=np.arange(lens.FIRST/24.,lens.meet,1./120.)
    if not (np.diff([lens.pose(t)[1] for t in sample])>0.).all():raise ValueError('reverse travel')
    jets=np.array([[5817.2,-3553.2,-82.],[5817.2,-3553.2,-29.]])
    fountains=np.array([project(jets,t) for t in np.arange(79.4,80.6,1/24.)])
    if not ((fountains>.06)&(fountains<.94)).all():raise ValueError('fountain off screen')
    path=np.array([lens.pose(t) for t in np.arange(80.,lens.meet+.2,1/120)])
    if np.any(np.diff(path[:,2])<=0):raise ValueError('rise reversed')
    if np.any(np.diff(path[:,1])<=0):raise ValueError('northward flight reversed')
    t=lens.meet
    np.testing.assert_allclose(lens.cur(t),lens.zdelta(t),atol=1e-6)
    np.testing.assert_allclose(lens.cur(t,1),lens.outgoing,atol=.0001)
    np.testing.assert_allclose(lens.pose(lens.END/24),lens.prior(lens.JOIN),atol=.0001)
    rate=(lens.old(t+.001)-lens.old(t-.001))/.002
    if abs(rate-10.)>.0001:raise ValueError('wrong handoff speed')
    print('matched camera and velocity at',t,'s, joining source frame',lens.JOIN,flush=True)

def follow(a,b,c):
    h,w=b.shape
    x,y=np.meshgrid(np.arange(w,dtype='f4'),np.arange(h,dtype='f4'))
    def towards(q):
        f=cv2.calcOpticalFlowFarneback(b,q,None,.5,4,19,3,7,1.5,0)
        return cv2.remap(q,x+f[...,0],y+f[...,1],cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REPLICATE).astype('f4')
    d=cv2.GaussianBlur(b-.5*(towards(a)+towards(c)),(0,0),2.25)
    return float(np.mean(np.abs(d[12:-12,12:-12])))

def check(folder,partial=False):
    seen=0
    history=[]
    error=[]
    light=[]
    for i in range(lens.FIRST,lens.END):
        p=folder/('%05d.png'%i)
        if not p.is_file():
            if partial:break
            raise FileNotFoundError(p)
        q=cv2.imread(str(p),cv2.IMREAD_UNCHANGED)
        if q is None or q.shape!=(1080,1920,3) or q.dtype!=np.uint8:
            raise ValueError('expected 1920 x 1080 uint8 RGB at '+str(i))
        if i>=round(lens.meet*24):
            np.testing.assert_array_equal(q[:,:,::-1],join.retained(i/24,1920))
        gray=cv2.cvtColor(q,cv2.COLOR_BGR2GRAY)
        a=cv2.resize(gray,(480,270),interpolation=cv2.INTER_AREA)
        if history and np.array_equal(history[-1],a):raise ValueError('duplicate at '+str(i))
        history.append(a)
        if len(history)>3:history.pop(0)
        if len(history)==3:error.append((follow(*history),i-1))
        light.append(float(a.mean()))
        seen+=1
    print('checked',seen,'frames')
    if error:
        print('highest motion residuals',[(i,round(q,2))for q,i in sorted(error,reverse=True)[:8]])
        print('median residual',round(float(np.median([q for q,_ in error])),3))
        i=int(np.argmax(np.abs(np.diff(light))))
        print('largest exposure change',i+lens.FIRST,round(light[i+1]-light[i],2))
    return seen

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--folder',type=Path,default=Path(os.environ.get('ONE_PETAL_WORK','.'))/'boulevard')
    ap.add_argument('--partial',action='store_true')
    ap.add_argument('--camera-only',action='store_true')
    a=ap.parse_args()
    geometry()
    if not a.camera_only:check(a.folder,a.partial)
