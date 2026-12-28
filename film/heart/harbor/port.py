"""Render dusk on the Atlantic, Liberty Island and an approach to Manhattan."""
import os,time,ctypes as C,argparse
from pathlib import Path
import numpy as np,cv2
from heart.harbor.nautical import settings,smooth

W=Path(os.environ['ONE_PETAL_WORK'])
DEST=W/'port'
CACHE=Path(__file__).resolve().parents[2]/'world'/'pc'/'cache'
cv2.setNumThreads(1)

def spectral():
    """Seven octave bands advect at different phase velocities in the lens."""
    n=512
    rng=np.random.default_rng(6034)
    y,x=np.mgrid[-256:256,-256:256].astype('f4')
    spectrum=np.zeros((7,n,n,2),'f4')
    for i in range(7):
        s,c=np.sin([.61,1.36,.9,.34,1.05,.87,2.04][i]),np.cos([.61,1.36,.9,.34,1.05,.87,2.04][i])
        u=x*c-y*s
        v=x*s+y*c
        r=(u/1.7)**2+v*v
        e=np.exp(-r/3500.)*(1.-np.exp(-r/500.))
        a=np.fft.fft2(rng.standard_normal((n,n)))*np.fft.ifftshift(e)
        for j,f in enumerate((x,y)):
            field=np.fft.ifft2(a*np.fft.ifftshift(f)*1j).real
            spectrum[i,:,:,j]=field/field.std()
    return spectrum,rng.standard_normal((n,n),dtype=np.float32)

def sky(name):
    q=np.load(CACHE/('sky_'+name+'.npz'))
    return np.ascontiguousarray(q['hi'],dtype=np.float32),float(q['suna'])/360,np.radians([q['e0'],q['e1']])

class Lens:
    library = 'bay.so'
    camera = staticmethod(settings)
    meshes = ('liberty/liberty','ny/city','ny/garden')
    def prepare(self,key,data,positions):
        return positions
    def shutter(self,t):
        return .34+.06*smooth(t,61,62.5)+.07*smooth(t,66.7,69)
    def __init__(self,threads=1):
        self.lib=lib=C.CDLL(str(DEST/self.library))
        self.threads=threads
        self.data=[]
        def ptr(x):
            if x is None:return None
            x=np.ascontiguousarray(x)
            self.data.append(x)
            return x.ctypes.data
        I,P,F=C.c_int,C.c_void_p,C.c_float
        lib.harbor.argtypes=[I,P,P,I,I,F,F,F,F,P,P]
        lib.harbor.restype=None
        lib.model.argtypes=[I,I,I]+[P]*9
        lib.model.restype=None
        lib.commit.argtypes=[]
        lib.commit.restype=I
        lib.expose.argtypes=[I,I,I,I,P,P]
        lib.expose.restype=None
        a,p,r=sky('industrial_sunset_02')
        b,q,_=sky('belfast_sunset')
        sw,noise=spectral()
        lib.harbor(threads,ptr(a),ptr(b),a.shape[1],a.shape[0],*r,p,q,ptr(sw),ptr(noise))
        for key,file in enumerate(self.meshes):
            with np.load(W/(file+'.npz')) as data:m=dict(data)
            v,f,n=m['v'],m['f'],m['n']
            if not key:
                c,s=np.cos(np.deg2rad(33.05)),np.sin(np.deg2rad(33.05))
                rot=np.float32([[c,s,0],[-s,c,0],[0,0,1]])
                v=v@rot+np.float32([0,0,49.96])
                n=n@rot
            assert v.dtype==n.dtype==np.float32 and f.dtype==np.int32
            # One extra float safely covers the last SSE vertex load.
            positions=self.prepare(key,m,np.vstack((v,np.zeros((1,3),'f4'))))
            lib.model(key,len(v),len(f),ptr(positions),ptr(f),ptr(n),ptr(m['m']),
                 ptr(m['glow' if key else 'lamp']),ptr(m['rgb' if key else 'tint']),
                 ptr(m.get('id')),ptr(m.get('uv')),ptr(m.get('ao')))
        if lib.commit():raise RuntimeError('scene not ready')
    def linear(self,i,w,samples):
        # Open the shutter as the camera turns towards the windows.
        t=i/24
        phase=(np.arange(samples)+.5)/samples-.5
        shutter=self.shutter(t)
        cams=np.ascontiguousarray([self.camera(t+x*shutter/24.) for x in phase],'f4')
        h=w*9//16
        picture=np.empty((h,w,4),'f4')
        self.lib.expose(w,h,samples,self.threads,cams.ctypes.data,picture.ctypes.data)
        return picture
    def picture(self,i,w=1920,samples=4):
        src=self.linear(i,w,samples)
        c=finish(src,i/24)
        if i>=1660:
            alpha=np.uint8(np.clip(src[:,:,3]*255.+.5,0,255))
            return np.dstack((c,alpha))
        return c
    def close(self):
        self.lib.drop()
        self.data=[]

def finish(src,t):
    """Gently compress highlights. Apply bloom before the final picture grade."""
    h,w=src.shape[:2]
    if not np.isfinite(src).all():raise ValueError('invalid color')
    q=src[:,:,:3].copy()
    tiny=cv2.resize(q,(w//4,h//4),interpolation=cv2.INTER_AREA)
    radiance=np.maximum(tiny-196.**2,0.)
    if t>=52.3:
        bright=cv2.resize(np.maximum(q-174.**2,0.),(w//4,h//4),interpolation=cv2.INTER_AREA)
        radiance=cv2.addWeighted(radiance,1.-.63*smooth(t,52.3,54),bright,.63*smooth(t,52.3,54),0.)
    f=w/1920.
    dim=1.-.70*smooth(t,70.5,71.58)
    blur=cv2.GaussianBlur
    if dim:
        fog=blur(radiance,(0,0),max(.63,1.33*f))*.085
        fog+=blur(radiance,(0,0),max(.86,5.73*f))*.069
        fog+=blur(radiance,(0,0),max(1.03,17.6*f))*.039
        fog+=blur(radiance,(0,0),max(.81,f*16.3),sigmaY=max(.52,.78*f))*.024
        q+=cv2.resize(fog*dim,(w,h),interpolation=cv2.INTER_LINEAR)
    q=cv2.sqrt(np.maximum(q,0))
    high=np.maximum(0.,q-196.)
    knee=(196.+59.*(1.-np.exp(-high/59.)))-q
    q+=np.minimum(knee,0.)
    rng=np.random.default_rng(round(t*24))
    y=np.uint8(np.clip(q+rng.random((h,w,1),dtype='f4'),0,255))
    return y

def frame_list(specs):
    return list(dict.fromkeys(i for c in specs for i in
               (range(*map(int,c.split(':'))) if ':' in c else [int(c)])))

def make(ids,out,width,samples,threads,renderer=Lens):
    lens=renderer(threads)
    try:
        out.mkdir(parents=True,exist_ok=True)
        for i in ids:
            name=out/('%05d.png'%i)
            if name.exists():continue
            t=time.monotonic()
            c=lens.picture(i,width,samples)
            if c.shape[2]==4:
                print('glass',i,c[:,:,3].min(),round(c[:,:,3].mean(),2),c[:,:,3].max(),flush=True)
                c=cv2.cvtColor(c,cv2.COLOR_RGBA2BGRA)
            else:c=c[:,:,::-1]
            temp=name.with_suffix('.tmp.png')
            if not cv2.imwrite(str(temp),c,[cv2.IMWRITE_PNG_COMPRESSION,2]):raise RuntimeError(temp)
            temp.replace(name)
            print(i,width,samples,'mean',round(c.mean(),2),'wall',round(time.monotonic()-t,2),flush=True)
    finally:lens.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('frames',nargs='+')
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--out',type=Path,default=DEST/'prints')
    a=p.parse_args()
    make(frame_list(a.frames),a.out,a.width,a.samples,a.threads)
