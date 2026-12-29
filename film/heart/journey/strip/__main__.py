"""Journey Strip. Command line options match heart.west.strip."""
import sys
import numpy as np
from heart.boulevard import render, verify
from . import camera
from .base import root


class Boulevard(render.Engine):
    def __init__(self,w,threads=1):
        super().__init__(w, threads, library=root()/'boulevard.so',directory=root()/'mesh')
        # Keep velocities constant within each lane. Whole groups of cars
        # alternate with unobstructed pavement through the signal.
        a=self.vehicles
        gap=.77+.224*np.sin(.026*a[:,1]+.12*a[:,0])+.19*np.cos(.068*a[:,1]-.04*a[:,0])
        self.vehicles=a[np.random.default_rng(16055).random(len(a))<gap].copy()


if __name__=='__main__':
    camera.install()
    verify.geometry()
    if '--verify' in sys.argv:
        verify.check(render.WD)
    elif '--camera-only' not in sys.argv:
        render.main(Boulevard)
