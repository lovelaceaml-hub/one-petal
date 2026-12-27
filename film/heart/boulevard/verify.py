"""Check the framing, handoffs and rendered motion of the boulevard."""
from pathlib import Path
import argparse
import os
import cv2
import numpy as np
from heart.boulevard import lens,join,marquee
cv2.setNumThreads(1)

def project(p,t):
    x=lens.camera(t)
    q=(p-x[:3])@x[3:12].reshape(3,3).T
    if np.any(q[:,2]<=0):raise ValueError('behind camera')
    return .5+q[:,:2]/q[:,2:]*[.5,-8/9]/x[12]

def sign(t):
    p=np.asarray([5895.5,-3742.,-45.5])
    a=.24
    r=np.r_[np.cos(a),np.sin(a),0.]*19.
    up=np.r_[0.,0.,19.*848/2400]
    return project(np.array([p-r+up,p+r+up,p+r-up,p-r-up]),t)

def geometry():
    # The edge of the screen sits one sixth of the frame outside both
    # sides of the aperture. Its pattern moves from right to left.
    x,y,z,w=lens.PANEL
    p=np.array([[x-w/2,y,z],[x,y,z],[x+w/2,y,z]])
    s=project(p,lens.FIRST/24)
    np.testing.assert_allclose(s[:,0],[-1/6,.5,1+1/6],atol=.00001)
    eps=.00001
    def uv(t):
        u=project(p,t)[:,0]
        f=1./(u[2]-u[0])
        return np.array([(.5-u[0])*f,f])
    start=lens.FIRST/24
    np.testing.assert_allclose((uv(start+eps)-uv(start-eps))/(2*eps),[.4,-.06],atol=.00001)
    # During the destination line the luminous letters fit within the frame.
    quads=np.array([sign(i/24) for i in range(1821,1847)])
    visible=(quads[:,0]+.07*(quads[:,1]-quads[:,0]))[:,0]
    if visible.min()<=0 or quads[:,:,1].min()<=0:raise ValueError('text clipped')
    print('leftmost letter margin',round(float(visible.min()*1920),1),'pixels')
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
    faces=[]
    for i in range(lens.FIRST,lens.END):
        p=folder/('%05d.png'%i)
        if not p.is_file():
            if partial:break
            raise FileNotFoundError(p)
        q=cv2.imread(str(p),cv2.IMREAD_UNCHANGED)
        if q is None or q.shape!=(1080,1920,3) or q.dtype!=np.uint8:
            raise ValueError('expected 1920 x 1080 uint8 RGB at '+str(i))
        if i==lens.FIRST:
            np.testing.assert_array_equal(q[:,:,::-1],marquee.center())
        if i>=round(lens.meet*24):
            np.testing.assert_array_equal(q[:,:,::-1],join.retained(i/24,1920))
        gray=cv2.cvtColor(q,cv2.COLOR_BGR2GRAY)
        if 1821<=i<=1846:
            corners=np.float32(sign(i/24)*[1920,1080])
            transform=cv2.getPerspectiveTransform(corners,np.float32([[0,0],[340,0],[340,120],[0,120]]))
            face=cv2.warpPerspective(gray,transform,(340,120))[28:77,24:316]
            faces.append(face)
        a=cv2.resize(gray,(480,270),interpolation=cv2.INTER_AREA)
        if history and np.array_equal(history[-1],a):raise ValueError('duplicate at '+str(i))
        history.append(a)
        if len(history)>3:history.pop(0)
        if len(history)==3:error.append((follow(*history),i-1))
        light.append(float(a.mean()))
        seen+=1
    print('checked',seen,'frames')
    if len(faces)>1:
        mean=np.mean(faces,axis=0)
        cc=[np.corrcoef(f.ravel(),mean.ravel())[0,1] for f in faces]
        if min(cc)<.65:raise ValueError('sign covered during line')
        print('least sign correlation during narration',round(min(cc),3))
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
