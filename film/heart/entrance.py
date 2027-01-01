"""The Heart congregation, vehicle shadows and original entrance coordinate frame."""
import ctypes as C
import json
from pathlib import Path

import cv2
import numpy as np
import OpenEXR

from recut.day_camera import CAMERA, SUN
from recut.doors import Vec, Idx, I, fl, WD
from vegas.path import basis
from heart.people import walking

cv2.setNumThreads(1)


def blockers(folder):
    """The porch and parked vehicles that shield people from morning sun."""
    verts,faces = [],[]
    def mesh(v,f):
        faces.append(f+sum(len(q) for q in verts))
        verts.append(v)
    def box(x,X,y,Y,z,Z):
        v = np.array([(a,b,c) for a in (x,X) for b in (y,Y) for c in (z,Z)])
        quads = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,3,7,5)]
        mesh(v,np.array([(a,b,c) for a,b,c,d in quads]+[(c,d,a) for a,b,c,d in quads]))
    box(-7.97,7.32,-2.72,.18,2.94,3.68)
    box(-3.64,3.64,-2.73,-1.80,.13,6.40)
    for a in (-7.92,-3.74,2.99,6.38):
        box(a,a+.78,-2.63,-1.69,.13,2.95)
    box(-18,27,.18,15,0.,6.59)
    with np.load(folder/'cars.npz') as models:
        lookup = {}
        for x,y,k,n,s,_ in json.loads((folder/'parked.json').read_text()):
            x -= walking.ORG[0]
            y -= walking.ORG[1]
            if abs(x)>21 or y<-25 or y>.1:
                continue
            if n not in lookup:
                lookup[n] = (models[n+'_v'].astype('f4')/8000,models[n+'_t'].astype('i4'))
            v,f = lookup[n]
            mesh(v@walking.rz(k).T*s+[x,y,walking.level(x,y)],f)
    return fl(np.concatenate(verts)),np.ascontiguousarray(np.concatenate(faces),'i4')


def depth_pass(path):
    with OpenEXR.File(str(path),separate_channels=True) as ex:
        return fl(next(v.pixels for part in ex.parts for name,v in part.channels.items()
                       if name.endswith('.Depth.Z')))


class Scene:
    """Static survey, camera and shadow map shared across a run of frames."""
    def __init__(self, key='b', folder=WD):
        folder = Path(folder)
        self.lib = C.CDLL(str(folder/'visitors.so'))
        self.lib.light.argtypes = [I,I,Vec,Vec,I,I,Vec,I,I,Vec,Idx,Vec,I,Vec]
        self.lib.cover.argtypes = [I,I,Vec,Vec,I,I,Vec,Idx]
        self.lib.light.restype = self.lib.cover.restype = None
        self.depth = depth_pass(folder/(key+'.exr'))
        self.base = fl(np.load(folder/(key+'.npy')))
        self.h,self.w = self.base.shape[:2]
        assert self.depth.shape == (self.h,self.w)
        right,up,front = basis(CAMERA)
        lens = self.w*.5/np.tan(np.deg2rad(CAMERA['hfov']*.5))
        self.camera = fl([np.array(CAMERA['pos'])-walking.ORG,right,up,front,SUN,[lens,0,0]])
        self.shadow = np.full((2112,3520),-100.,'f4')
        v,f = blockers(folder)
        self.lib.cover(*self.shadow.shape[::-1],fl(SUN),self.shadow,len(v),len(f),v,f)

    def actors(self,t,ss=2):
        """Expose a single instant in scene-linear RGB, including shade and contact."""
        canvas = self.base.copy()
        v,f,c = walking.geometry(t)
        self.lib.light(self.w,self.h,self.camera,self.depth,*self.shadow.shape[::-1],
                       self.shadow,len(v),len(f),fl(v),np.ascontiguousarray(f,'i4'),fl(c),ss,canvas)
        return canvas
