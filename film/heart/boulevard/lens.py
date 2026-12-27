"""Continuous camera in the coordinates of the Strip survey. +Y points north."""
import numpy as np
from scipy.interpolate import CubicSpline
from vegas import path as path
from vegas.strip import town as T

FIRST,END=1660,2004
RATE=10.
JOIN=884
def old(t):
    return JOIN+(t-END/24)*RATE

def prior(f):
    cam=path.cam(f/24)
    r,u,v=path.basis(cam)
    V=np.array([np.r_[a[:2]@T.R_,a[2]]for a in (r,u,v)])
    az=np.degrees(np.arctan2(V[2,0],V[2,1]))
    elev=-np.degrees(np.arcsin(V[2,2]))
    roll=-np.degrees(np.arctan2(V[0,2],V[1,2]))
    return np.r_[T.to_map(cam['pos'][:2]),cam['pos'][2],az,elev,roll,cam['hfov']]

# The camera moves forward during the window reflection. Track north
# above the eastern lanes, keeping room on both sides of the road before
# banking over the lake. The start of the climb meets the original flight.
keys=np.array([
    (1660/24,5932.,-4080.,-26.8,1.8,-1.3,.35,65.),
    (70.45,5939.,-4038.,-30.1,.58,-2.15,.71,66.),
    (71.8,5947.,-3993.,-33.2,-1.5,-2.72,.74,68.),
    (73.2,5956.,-3947.,-35.2,-3.57,-3.84,.26,71.),
    (74.60,5962.,-3899.,-34.5,-5.87,-4.83,-.51,74.),
    (75.7,5965.,-3857.,-33.4,-8.31,-5.97,-1.26,78.),
    (76.7,5965.,-3811.,-32.6,-13.21,-6.86,-2.06,81.),
    (77.4,5958.8,-3775.,-34.8,-22.55,-3.63,-2.83,82.),
    (78.3,5949.,-3725.,-39.4,-41.6,1.35,-3.29,79.),
    (79.4,5947.,-3671.,-39.9,-59.5,2.82,-2.03,76.),
    (80.34,5945.,-3630.,-33.,-70.75,3.70,-.1,76.),
    (81.15,5936.,-3606.,-10.3,-68.2,6.87,1.95,75.),
    (81.95,5922.,-3595.,79.,-53.2,11.96,3.44,72.),
    (82.47,5905.8,-3572.,179.,-37.7,11.80,2.18,70.),
    (82.93,5878.5,-3527.,255.,-26.8,8.61,-1.23,70.),
])
def smooth(x):
    r=np.clip(x,0.,1.)
    return r*r*r*(r*(6*r-15)+10)
def zdelta(t):
    """Carry genuine positions and velocities from the prior aerial view."""
    return prior(old(t))
meet=83.25
k=np.vstack([keys,np.r_[meet,zdelta(meet)]])
incoming=np.array([5.23,32.74,-2.45,-.67,-.84,.22,.64])
outgoing=(zdelta(meet+.001)-zdelta(meet-.001))/.002
cur=CubicSpline(k[:,0],k[:,1:],bc_type=((1,incoming),(1,outgoing)))
def pose(t):
    if t>=meet:return zdelta(t)
    v=cur(t)
    # Keep the full observation deck through the last syllable. This
    # framing correction has zero velocity and acceleration at both ends.
    v[1]-=18.3*smooth((t-73.2)/3.6)*smooth((79.98-t)/3.24)
    v[4]-=1.14*smooth((t-75.48)/1.40)*smooth((78.19-t)/1.31)
    return v
def frame(row):
    x,y,z,a,p,r,fov=row
    a,p,r=np.radians((a,p,r))
    R=np.array([np.cos(a),-np.sin(a),0])
    up=np.array([np.sin(p)*np.sin(a),np.sin(p)*np.cos(a),np.cos(p)])
    front=np.array([np.cos(p)*np.sin(a),np.cos(p)*np.cos(a),-np.sin(p)])
    return np.r_[[x,y,z],R*np.cos(r)-up*np.sin(r),up*np.cos(r)+R*np.sin(r),front,np.tan(np.radians(fov*.5))]
def camera(t):
    return frame(pose(t))
