"""Perspective view of the last gravity field as the cosmic heart."""
import ctypes as ct
import numpy as np,cv2
import spec
P,F,I=ct.c_void_p,ct.c_float,ct.c_int
class Heart:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.sw,self.sh=(w+95)//32*32,(h+95)//32*32
        self.grid=[np.empty((self.sh>>k,self.sw>>k,3),'f') for k in range(6)]
        self.pointers=(P*6)(*(a.ctypes.data for a in self.grid))
        self.bright=np.empty_like(self.grid[0])
        self.frame=np.empty((self.h,self.w,3),'<u2')
        self.lib=ct.CDLL('./matter.so')
        self.lib.initialize.restype=ct.c_ulong
        self.lib.knots.restype=ct.c_ulong
        self.lib.matter.argtypes=[P,P,I,I,I,I,F,F,F]
        self.lib.gas.argtypes=[P,P,I,I,F,F]
        self.lib.expose.argtypes=[P,P,P,I,I,I,I,F,F,F,F]
        self.lib.matter.restype=self.lib.gas.restype=self.lib.expose.restype=None
        count=self.lib.initialize()
        if not count:raise FileNotFoundError('structures/webB.bin')
        print('3D emitters',count,'resolved knots',self.lib.knots(),flush=True)
        self.meta=(self.w,self.h,self.sw,self.sh)
    def render(self,i,log,step):
        r=self.w*.5*spec.SPHERE_D/10**log
        sec=i/24.
        image=self.grid[0]
        if log<28.97:
            for q in self.grid:q.fill(0.)
            self.bright.fill(0.)
            self.lib.matter(self.pointers,self.bright.ctypes.data,*self.meta,log,r,sec)
            # Coarse gas is diffuse. Dense, unresolved knots retain much
            # smaller point spread functions. Adjacent levels overlap.
            for k in range(5,-1,-1):
                a=self.grid[k]
                cv2.GaussianBlur(a,(5,5),.70,dst=a)
                if k>0:
                    b=self.grid[k-1]
                    cv2.add(b,cv2.resize(a,(b.shape[1],b.shape[0]),interpolation=cv2.INTER_LINEAR),b)
            cv2.GaussianBlur(self.bright,(5,5),.675,dst=self.bright)
            self.lib.gas(image.ctypes.data,self.bright.ctypes.data,self.sw,self.sh,log,sec)
            small=cv2.resize(image,(self.sw//4,self.sh//4),interpolation=cv2.INTER_AREA)
            broad=cv2.resize(small,(self.sw//16,self.sh//16),interpolation=cv2.INTER_AREA)
            bloom=cv2.GaussianBlur(small,(7,7),1.)
            box=(self.sw//4,self.sh//4)
            m=cv2.resize(cv2.GaussianBlur(broad,(11,11),1.84),box)
            l=cv2.resize(cv2.GaussianBlur(broad,(25,25),4.83),box)
            cv2.addWeighted(bloom,.42,m,.34,0,bloom)
            cv2.addWeighted(bloom,1.,l,.24,0,bloom)
        else:
            image.fill(0.)
            bloom=np.zeros((self.sh//4,self.sw//4,3),'f')
        self.lib.expose(image.ctypes.data,bloom.ctypes.data,self.frame.ctypes.data,*self.meta,log,step,sec,r)
        return self.frame
