"""Composite the articulated meshes, their shadows and the Cycles depth pass in linear light."""
import ctypes as C
import math, os, json, sys
from pathlib import Path
import cv2, numpy as np, OpenEXR
from recut import walking
from recut.day_camera import CAMERA, SUN
from vegas.path import basis
cv2.setNumThreads(1)
WD=Path(os.environ.get('ONE_PETAL_WORK',os.environ.get('B','.')))/'daylight'
ROOT=Path(__file__).resolve().parents[1]
Vec=np.ctypeslib.ndpointer(dtype='f4',flags=('C_CONTIGUOUS',))
Idx=np.ctypeslib.ndpointer(dtype='i4',flags=('C_CONTIGUOUS',))
I=C.c_int
def fl(x):return np.ascontiguousarray(x,dtype=np.float32)

def blockers(file):
    cars=np.load(ROOT/'vegas/data/cars.npz')
    vv=[];ff=[]
    def mesh(v,f):
        ff.append(f+sum(len(q) for q in vv));vv.append(v)
    def box(x,X,y,Y,z,Z):
        v=np.array([(a,b,c)for a in (x,X)for b in(y,Y)for c in(z,Z)])
        quads=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,3,7,5)]
        mesh(v,np.array([(a,b,c)for a,b,c,d in quads]+[(c,d,a) for a,b,c,d in quads]))
    box(-7.97,7.32,-2.72,.18,2.94,3.68)
    box(-3.64,3.64,-2.73,-1.80,.13,6.40)
    for a in (-7.92,-3.74,2.99,6.38):box(a,a+.78,-2.63,-1.69,.13,2.95)
    box(-18,27,.18,15,0.,6.59)
    for x,y,k,n,s,_ in json.loads(file.read_text()):
        x-=walking.ORG[0];y-=walking.ORG[1]
        if abs(x)>21 or y<-25 or y>.1:continue
        v=cars[n+'_v'].astype('f4')/8000
        z=walking.level(x,y)
        mesh(v@walking.rz(k).T*s+[x,y,z],cars[n+'_t'].astype('i4'))
    return fl(np.concatenate(vv)),np.ascontiguousarray(np.concatenate(ff),'i4')

class Scene:
    def __init__(self,key='b',camera=CAMERA):
        self.lib=C.CDLL(str(WD/'visitors.so'))
        self.lib.light.argtypes=[I,I,Vec,Vec,I,I,Vec,I,I,Vec,Idx,Vec,I,Vec]
        self.lib.cover.argtypes=[I,I,Vec,Vec,I,I,Vec,Idx]
        self.lib.light.restype=self.lib.cover.restype=None
        self.base=fl(np.load(WD/(key+'.npy')))
        self.h,self.w=self.base.shape[:2]
        ex=OpenEXR.File(str(WD/(key+'.exr')),separate_channels=True)
        self.depth=fl(next(v.pixels for p in ex.parts for k,v in p.channels.items() if k.endswith('.Depth.Z')))
        assert self.depth.shape==(self.h,self.w)
        R,U,F=basis(camera)
        self.camera=fl([np.array(camera['pos'])-walking.ORG,R,U,F,SUN,[self.w*.5/math.tan(math.radians(camera['hfov']*.5)),0,0]])
        self.shadow=np.full((2112,3520),-100.,'f4')
        v,f=blockers(WD/'parked.json')
        self.lib.cover(*self.shadow.shape[::-1],fl(SUN),self.shadow,len(v),len(f),v,f)
    def actors(self,t,ss=2):
        canvas=self.base.copy()
        v,f,c=walking.geometry(t)
        assert c.shape==f.shape and f.shape[1]==v.shape[1]==3
        self.lib.light(self.w,self.h,self.camera,self.depth,*self.shadow.shape[::-1],self.shadow,
                       len(v),len(f),fl(v),np.ascontiguousarray(f,'i4'),fl(c),ss,canvas)
        return canvas

def preview(rgb,ev=-.48):
    x=np.maximum(0.,rgb*2.**ev)
    z=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)
    return np.uint8(255*np.clip(z,0,1)**(1/2.2)+.5)
if __name__=='__main__':
    import time
    key=sys.argv[1]
    camera=CAMERA if key!='a' else CAMERA|dict(pos=[walking.ORG[0]-3.70,-53.3,8.12],h=6.60,p=9.75)
    sc=Scene(key,camera)
    for ts in sys.argv[2:]:
        start=time.monotonic()
        a=sc.actors(float(ts),3)
        cv2.imwrite(str(WD/(key+'-crowd-'+ts+'.png')),preview(a)[:,:,::-1])
        print('time',ts,round(time.monotonic()-start,2),flush=True)
