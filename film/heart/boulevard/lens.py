"""Continuous camera in the coordinates of the Strip survey. +Y points north."""
import numpy as np
from scipy.interpolate import CubicSpline
from vegas import path as path
from vegas.strip import town as T

FIRST,END=1692,2004
RATE=10.
JOIN=884
PANEL=(5898.5,-4053.,-49.,23.)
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

# The first lens points normal to a screen. Its boundary and derivative
# agree with the last shot over the other coast. Lateral movement brings
# the boulevard into view, with traffic under the eye and façades beyond.
D=.75*PANEL[3]/(2*np.tan(np.radians(35)))
keys=np.array([
    (70.5,PANEL[0],PANEL[1]-D,PANEL[2],0.,0.,0.,70.),
    (71.0,5905.71,-4064.63,-49.0,.78,.18,.49,70.),
    (71.5,5917.8,-4056.,-48.4,2.8,.59,1.64,70.),
    (72.,5928.,-4038.,-47.,4.2,2.34,1.82,70.),
    (72.65,5934.,-4003.,-46.,4.75,3.83,1.02,69.),
    (73.7,5937.7,-3948.,-47.,3.09,4.68,-.25,67.),
    (74.8,5938.8,-3896.,-48.25,-.98,4.02,-.96,66.),
    (75.7,5940.,-3851.,-48.56,-6.66,3.09,-1.56,67.),
    (76.7,5941.2,-3800.,-46.6,-16.70,2.56,-2.10,70.),
    (77.4,5942.,-3766.,-44.9,-28.45,.56,-2.8,74.),
    (78.3,5944.,-3725.,-43.2,-43.1,1.24,-3.55,75.),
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
incoming=np.array([PANEL[3]*.4,D*.08,0,0,0,0,0.])
outgoing=(zdelta(meet+.001)-zdelta(meet-.001))/.002
cur=CubicSpline(k[:,0],k[:,1:],bc_type=((1,incoming),(1,outgoing)))
def pose(t):
    return zdelta(t) if t>=meet else cur(t)
def frame(row):
    x,y,z,a,p,r,fov=row
    a,p,r=np.radians((a,p,r))
    R=np.array([np.cos(a),-np.sin(a),0])
    up=np.array([np.sin(p)*np.sin(a),np.sin(p)*np.cos(a),np.cos(p)])
    front=np.array([np.cos(p)*np.sin(a),np.cos(p)*np.cos(a),-np.sin(p)])
    return np.r_[[x,y,z],R*np.cos(r)-up*np.sin(r),up*np.cos(r)+R*np.sin(r),front,np.tan(np.radians(fov*.5))]
def camera(t):
    return frame(pose(t))
