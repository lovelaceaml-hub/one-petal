"""Hudson view, gliding from the torch to an office window at the cove."""
from pathlib import Path
import argparse
import ctypes as C
import cv2
import numpy as np
from scipy.interpolate import CubicSpline

from heart.harbor import nautical as base, port
from heart.measures import axes

# Retain the original camera at both joins, including its velocities.
# Travel more nearly abeam of the west shore. Make the spire readable
# above the basin towers until the first part of the line has been heard.
START, END = 62.12, 70.30
keys = np.array([
    (START,*base.lens(START)),
    (62.5,48.,-85.,60.,7.12,-7.77,2.70,56.0),
    (63.25,56.,49.,64.,30.79,-4.62,1.64,52.65),
    (64.,121.,362.,60.,48.28,-2.73,-.40,43.80),
    (64.65,200.,761.,55.,53.86,-2.64,-1.03,37.82),
    (65.50,365.,1300.,53.,60.14,-3.50,-.35,36.35),
    (66.50,648.,1870.,57.,67.54,-4.65,.43,41.52),
    (67.50,1036.,2266.,68.,75.32,-5.94,.77,48.24),
    (68.40,1515.,2494.,87.,82.15,-8.43,1.06,59.66),
    (69.00,1884.,2592.,109.7,89.66,-8.12,.51,65.82),
    (69.50,2156.,2630.,123.4,96.84,-3.97,-.47,67.60),
    (69.90,2291.,2622.,128.2,101.29,-1.33,.02,66.21),
    (END,*base.lens(END))])
glide = CubicSpline(keys[:,0], keys[:,1:],
                    bc_type=((1,base.lens(START,1)), (1,base.lens(END,1))))


def lens(t, order=0):
    if START < t < END:
        return glide(t, order)
    return base.lens(t, order)


def project(t, point):
    x,y,z,h,p,r,f = lens(t)
    u,v,w = axes(h,p,r) @ (np.asarray(point)-[x,y,z])
    return np.array([.5,.5])+np.array([u,-v*16/9])*(.5/np.tan(np.deg2rad(f*.5))/-w)


def settings(t):
    x,y,z,a,b,c,fov = lens(t)
    return np.r_[t,x,y,z,axes(a,b,c).ravel(),np.tan(np.deg2rad(fov*.5))]


class Hudson(port.Lens):
    library = 'hudson.so'
    camera = staticmethod(settings)
    meshes = (*port.Lens.meshes, 'ny/ferry','ny/plaza')

    def prepare(self,key,data,positions):
        if key==3:
            self.v = positions
            self.home = positions.copy()
            self.speed = data['motion']
            self.lib.moveBoat.argtypes=[C.c_void_p,C.c_float]
            self.lib.moveBoat.restype=None
        return positions

    def linear(self,i,w,samples):
        self.v[:] = self.home + self.speed*(i/24.-66.)
        self.lib.moveBoat(self.speed.ctypes.data,i/24.)
        src = super().linear(i,w,samples)
        if 1490<=i<1660:
            # Only reflected rays have negative coverage. Filter their
            # premultiplied radiance so shore and boat edges stay sharp.
            mask = np.clip(-src[:,:,3],0.,1.)
            region = cv2.boundingRect(np.uint8(mask>0))
            x,y,dx,dy = region
            if dx>0 and dy>0:
                m = mask[y:y+dy]
                rgb = src[y:y+dy,:,:3]
                a = (rgb*m[...,None]).copy()
                k = max(.51,w/1920.)
                def diffuse(sx,sy):
                    def blur(z):
                        return cv2.GaussianBlur(z,(0,0),sx*k,sigmaY=sy*k)
                    return blur(a)/np.maximum(blur(m),.002)[...,None]
                swell = diffuse(2.17, .82)
                sheen = diffuse(8.1, 3.05)
                light = diffuse(12.5, 12.5)
                change = base.smooth(i,1494,1532)
                filtered = .57*swell+.25*sheen+.18*light
                rgb += (filtered-rgb)*(.876*change*m)[...,None]
        return src


    def shutter(self,t):
        return super().shutter(t) - .12*base.smooth(t,62.1,64.) - .065*base.smooth(t,66.4,68.9)


def check():
    for end in [START, END]:
        for k in [0,1]:
            assert np.allclose(glide(end,k), base.lens(end,k))
    for t in np.arange(64.,68.65,.02):
        peak = project(t, (2650.,2636.,544.))
        foot = project(t, (2650.,2636.,4.))
        assert .33 < peak[0] < .67, (t,peak)
        assert .025 < peak[1] < .397 and .56 < foot[1] < .98, (t, peak, foot)
    for t in np.arange(START,END,.02):
        assert lens(t,1)[0] > -24 and lens(t)[2] > 48.
    print('Endpoint velocities, height and crown framing passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('frames', nargs='*')
    parser.add_argument('--width',type=int,default=1920)
    parser.add_argument('--samples',type=int,default=16)
    parser.add_argument('--threads',type=int,default=3)
    parser.add_argument('--out',type=Path,default=port.DEST/'prints')
    args = parser.parse_args()
    check()
    if args.frames:
        port.make(port.frame_list(args.frames),args.out,args.width,
                  args.samples,args.threads,renderer=Hudson)
