"""A diagonal pass over the lake for the East to West cut."""
import sys

import cv2
import numpy as np
from scipy.interpolate import CubicSpline

from heart.boulevard import lens, join, render, verify

# Survey metres. Adjust optical pitch independently of the bank. Keep the
# wheel left of the tower and the balloon clear of the lower frame edge.
KEYS = np.array([
    (1660/24,5828,-3842,79,23.10,17.47,.05,81.4),
    (70.45,5833,-3838,73,22.95,17.27,.16,81.6),
    (71.80,5839,-3834,66,22.56,16.54,.29,81.85),
    (73.20,5846,-3830,58,21.90,15.96,.25,82.25),
    (74.60,5852,-3826,49,21.14,14.93,-.03,83.1),
    (75.70,5859,-3822,41,20.31,13.83,-.46,84.0),
    (76.70,5866,-3817,34,18.51,12.70,-1.,85.0),
    (77.40,5872,-3809,28,13.40,11.60,-1.40,84.5),
    (78.30,5883,-3782,14,-6.45,10.,-2.60,81.),
    (79.40,5903,-3723,-7.5,-34.4,9.5,-2.23,76.),
    (79.84,5913,-3692,-10.1,-48.,9.7,-1.2,75.),
    (80.66,5925,-3640,-1.7,-62.,10.25,.60,75.),
    (81.15,5929,-3616,14.,-64.5,11.,1.95,75.),
    (81.95,5922,-3595,90.,-53.2,11.96,3.44,72.),
    (82.47,5905.8,-3572,179.,-37.7,11.80,2.18,70.),
    (82.93,5878.5,-3527,255.,-26.8,8.61,-1.23,70.),
])
entry = (KEYS[1,1:]-KEYS[0,1:])/(KEYS[1,0]-KEYS[0,0])
curve = CubicSpline(np.r_[KEYS[:,0],lens.meet],
                    np.vstack([KEYS[:,1:],lens.zdelta(lens.meet)]),
                    bc_type=((1,entry),(1,lens.outgoing)))


def pose(t):
    return curve(t) if t<lens.meet else lens.zdelta(t)


def install():
    # Only the West executable selects this lens. Reprojection and all
    # automated coverage checks share that exact camera during the run.
    lens.cur, lens.pose = curve, pose


class Promenade(render.Engine):
    def __init__(self,w,threads=1):
        super().__init__(w,threads,library='promenade.so',directory='west')
        # The slow outside lanes collect gaps between groups. Preserve
        # longitudinal order, no car ever changes speed through another.
        a=self.vehicles
        rng=np.random.default_rng(16055)
        gap=(.58+.29*np.sin(a[:,1]*.024+a[:,0]*.167)+
             .2*np.cos(.075*a[:,1]-.012*a[:,0]))
        self.vehicles=a[rng.random(len(a))<np.clip(gap+.176,.12,1.)].copy()

    def picture(self,t,n):
        if t>=lens.meet:
            return join.retained(t,self.w)
        img,depth=self.expose(t,n)
        return join.rejoin(develop(img,depth,t),depth,t)


def develop(img,depth,t):
    return render.develop(img,depth,t)


if __name__=='__main__':
    install()
    verify.geometry()
    if '--camera-only' in sys.argv:
        sys.exit()
    if '--verify' in sys.argv:
        verify.check(render.WD)
    else:
        render.main(Promenade)
