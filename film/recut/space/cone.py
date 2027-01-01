"""Perspective projection for multi-epoch samples from the numerical matter simulation."""
from pathlib import Path
from functools import lru_cache
import ctypes as ct
import numpy as np,cv2,spec
from scipy.ndimage import gaussian_filter1d
import os
def smooth(x,a,b):
    x=min(1,max(0,(x-a)/(b-a)))
    return x*x*x*(x*(6*x-15)+10)
@lru_cache(maxsize=3)
def plate(i):
    im=cv2.imread(str(Path('numeric')/('%05d.png'%i)),cv2.IMREAD_COLOR)
    if im is None:raise RuntimeError(i)
    assert im.shape==(1080,1920,3)
    # Gamma-adjusted luminance is adequate for subpixel registration.
    gray=cv2.resize(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(480,270),interpolation=cv2.INTER_AREA)
    return im,gray
class Volume:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.frame=np.empty((h,w,3),'<u2')
        self.logs=np.log10(spec.SPHERE_D/spec.sphere_frac(np.arange(1599,1708)/24))
        self._map=np.empty((h,w),'f'); self.segment=-1
        y,x=np.mgrid[0:270,0:480].astype('f')
        self.x=x-239.5;self.y=y-134.5
        self.base=self.x*self.x+self.y*self.y+298.
        self.flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        self.flow.setFinestScale(0);self.flow.setPatchSize(10);self.flow.setPatchStride(4)
        self.flow.setGradientDescentIterations(9);self.flow.setVariationalRefinementIterations(1)
        self.lib=ct.CDLL('./volume.so')
        self.lib.reproject.argtypes=[ct.c_void_p]*4+[ct.c_int]*2+[ct.c_float]*6
        self.lib.reproject.restype=None
        # Keep exposure consistent while passing through the brightest knots.
        self.gains=np.ones(109,'f')
        q=np.array([11.2,11.2,11.3,11.3,11.3,11.3,11.3,11.4,11.7,12.3,12.7,13.5,15.5,18.4,21.5,24.2,27.6,35.4,43.7,48.6,52.5,58.1,66.2,71.1,75,79.3,82.2,82,80.9,78,73.9,77.1,80.6,85.3,89.9,91.9,93.1,89.8,87.5,85.8,84.3,83.4,83.7,83.6,84.1,84.3,84.4,85.9,87.5,88.6,88.2,87,85.3,84.4,83.9,85.4,87.3,89.6,91.7,93.3,93.2,89.8,84,77.6,71.5,65.9,60.9,56.3,51.9,47.6])
        self.gains[:len(q)]=np.clip(gaussian_filter1d(q,1.57)/q,.938,1.059)
        self.gains[65:]=1.
    def render(self,log,step,message):
        pair=int(np.clip(np.searchsorted(self.logs,log)-1,0,len(self.logs)-2))
        a,b=self.logs[pair:pair+2]
        ratio=float(10**(b-a))
        dt=float(np.clip((10**(log-a)-1)/(ratio-1),0,1))
        u,v=plate(1599+pair),plate(1600+pair)
        if self.segment!=pair:
            # Every light ray should move radially. Only the component parallel
            # to the epipolar line survives. Smooth edge confidence and limit
            # depth near the principal point, where parallax is unobservable.
            if a<27.80:
                old=cv2.remap(u[1],self.x*ratio+239.5,self.y*ratio+134.5,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
                delta=self.flow.calc(v[1],old,None)
                rad=(delta[:,:,0]*self.x+delta[:,:,1]*self.y)/self.base
                across=(delta[:,:,0]*self.y-delta[:,:,1]*self.x)/np.sqrt(self.base)
                g=np.clip((np.minimum(240-abs(self.x*ratio),135-abs(self.y*ratio))-2)/8,0.,1.)
                trust=(g/(1+across*across*.32))*(.86*(1-smooth(a,27.22,27.80)))
                corr=cv2.GaussianBlur(np.clip(rad*ratio,-.32*(ratio-1),.42*(ratio-1))*trust,(9,9),1.48)
                cv2.resize(ratio+corr,(self.w,self.h),self._map,interpolation=cv2.INTER_LINEAR)
            else:self._map.fill(ratio)
            self.segment=pair
        gain=(1.-.026*smooth(log,24.,24.75))*(1.+.037*smooth(log,27.1,27.38))
        grade=smooth(log,23.45,24.75)*(1-smooth(log,27.82,28.85))
        self.lib.reproject(u[0].ctypes.data,v[0].ctypes.data,self._map.ctypes.data,self.frame.ctypes.data,self.w,self.h,dt,step*.33,self.gains[pair]*gain,self.gains[pair+1]*gain,message,grade)
        return self.frame
