"""Light on pollen released by the moving Blender flower. All times in frames.

Work in a camera-relative frame in millimetres. Select an actual margin vertex
on the bent tissue at release, then integrate a drag law independent of the
petal's rotation. The compositor projects the resulting trajectories again at
every sub-exposure, including changes of lens and depth. This is a luminous
dust study, not a measurement of pollen dimensions or local wind speed.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import os

import cv2
import numpy as np

from heart.air import trace, wind

WORK = Path(os.environ['ONE_PETAL_WORK'])
W, H = 1920, 1080
CENTER = np.array([960., 540.])
SIGN = np.array([1., -1.])
SEED = 60821
# First possible release, last release, population, breeze and intensity.
# The first grains fall away at the flower. The last catch fountain light.
WIND = (
    (306, 322, 6, (5.4, -2.6), 1.05),
    (685, 719, 15, (-8.4, 3.7), 1.13),
    (831, 885, 19, (-7.1, 4.2), 1.64),
    (1018, 1041, 8, (5.5, 3.4), 1.48),
    (1175, 1215, 16, (6.2, 3.8), 1.18),
    (1242, 1248, 3, (-5.9, 4.7), .78),
    (1566, 1619, 19, (7.9, -1.6), .64),
    (1790, 1806, 6, (-6.8, -2.1), .60),
    (1885, 1926, 17, (-6.5, 4.2), .90),
)
SHUTTER = np.linspace(-.20, .20, 7)
SHAPE = np.array([.6, .9, 1., 1., 1., .9, .6])
SHAPE /= SHAPE.sum()


def optical(t):
    """Petal origin, focal length, rotation and original simulation time."""
    if t < 666:
        u = wind.timing.source(t)/24.
        x, y, w = wind.track.place(u)
        d = wind.track.distance(u)*1000.
        focal = W*w*d/13.
        rot = wind.track.PM.turn(u)
    else:
        if 1296 <= t < 2004:
            from heart.journey.fold import path
        else:
            path = wind.path
        x, y, d, focal, *r = path(t/24.)
        x, y, w, u = x/W, y/H, 0., wind.turn(t/24.)/24.
        rot = np.reshape(r, (3, 3))
    return np.r_[(np.array([W*x,H*y])-CENTER)*SIGN*d/focal, -d], focal, rot, u


def project(points, focal):
    return CENTER-SIGN*points[...,:2]*np.asarray(focal)[...,None]/points[...,2:]


@lru_cache(1)
def rim():
    with np.load(wind.BASE/'hero.npz') as m:
        a = np.where((m['surface'][:,8] < .011) & (m['surface'][:,10] > .8))[0]
        if len(a) < 100:
            raise ValueError('Expected the margin of the original flight mesh')
        return a, np.ascontiguousarray(m['xyz'][a])


def candidates(t):
    origin, f, rot, u = optical(t)
    points = trace.skin(rim()[1],u) @ rot.T + origin
    return points, project(points,f), f


@dataclass(frozen=True)
class Grain:
    birth: float
    lifetime: float
    vertex: int
    origin: np.ndarray
    drift: np.ndarray
    target: np.ndarray
    turn: np.ndarray
    drag: float
    rate: float
    phase: float
    radius: float
    warmth: float
    gain: float

    def cloud(self, age):
        """Solution of dv/dt = drag*(target-v) with a gentle cross wind."""
        z = np.asarray(age)[...,None]
        s = -np.expm1(-self.drag*z)/self.drag
        sweep = .5*z*z/(1+.062*z)
        return (self.origin + self.target*z + (self.drift-self.target)*s
                + self.turn*sweep)

    def glint(self, age):
        u = np.clip(np.asarray(age)/self.lifetime,0.,1.)
        pulse = .29+.71*np.cos(self.phase+self.rate*age)**6
        return np.sin(np.pi*u)**1.25*pulse*self.gain


def emit(rng, t, breeze, weight):
    xyz, xy, f = candidates(t)
    before = candidates(t-.24)
    after = candidates(t+.24)
    velocity = (np.median(after[1],axis=0)-np.median(before[1],axis=0))/.48
    axis = np.asarray(breeze)-velocity*.70
    angle = np.arctan2(axis[1],axis[0]) + rng.uniform(-1.12, 1.12)
    d = np.array([np.cos(angle), np.sin(angle)])
    score = xy @ d
    # Select near the silhouette, not deep inside the petal.
    ids = np.flatnonzero(score > score.max()-rng.uniform(.42,2.7))
    j = int(rng.choice(ids))
    point = xyz[j]
    velocity3 = (after[0][j]-before[0][j])/.48
    unit = -point[2]/f
    push = (d*rng.uniform(2.8,8.5)+np.asarray(breeze)*.38)*SIGN*unit
    target = np.r_[(breeze+d*rng.uniform(1.5,6.2))*SIGN*unit, rng.uniform(-2.65,-.75)]
    drift = velocity3*rng.uniform(.47,.76)+np.r_[push, rng.uniform(-1.75,-.1)]
    lift = np.r_[rng.uniform(-.92,.92),rng.uniform(-.88,-.21),0.]*unit
    return Grain(t, rng.uniform(9.4,16.5), int(rim()[0][j]), point, drift, target, lift,
                 rng.uniform(.22,.52), rng.uniform(.24,.456),rng.uniform(0,np.pi),
                 rng.uniform(.062,.132),rng.uniform(.15,.97), weight*rng.uniform(.6,1.38))


@lru_cache(1)
def grains():
    rng = np.random.Generator(np.random.PCG64(SEED))
    made=[]
    for start,stop,n,breeze,energy in WIND:
        births = np.sort(rng.uniform(start,stop,n))
        for birth in births:
            made.append(emit(rng,birth,breeze,energy))
    return tuple(made)


def active(frame):
    if all(frame < start-1 or frame >= stop+17 for start,stop,*_ in WIND):
        return ()
    return tuple(g for g in grains() if -.20 < frame-g.birth < g.lifetime+.20)


def coverage(i):
    if i < 666:
        # The early branch shot only has a finished backing. Project its
        # original bent rim and protect an extra two pixels at the claw.
        _, xy, _ = candidates(i)
        cloud = cv2.convexHull(np.int32(np.round(xy)))
        mask = np.zeros((H,W),'u1')
        cv2.fillConvexPoly(mask,cloud,255,cv2.LINE_AA)
        return 0, 0, cv2.dilate(mask,np.ones((5,5),'u1'))
    x,y,side = trace.box(i)
    folder = WORK/'flight/fold' if 1296<=i<1997 else trace.CACHE
    buf = cv2.imread(str(folder/f'{i:05d}.png'),-1)
    if buf is None or buf.shape != (side,side,4):
        raise ValueError(('Missing flight foreground',i))
    return x,y,buf[:,:,3]


def visible(x,y,width,height,matte):
    mx,my,mask = matte
    z = np.ones((height,width),np.float32)
    l,top = max(x,mx),max(y,my)
    r,b = min(x+width,mx+mask.shape[1]), min(y+height,my+mask.shape[0])
    if r > l and b > top:
        z[top-y:b-y,l-x:r-x] -= mask[top-my:b-my,l-mx:r-mx]/255.
    return z


def expose(frame, i, amount=1.):
    """Seven sub-exposures, depth-scaled light, soft highlight shoulder.

    The input is the 16-bit BGR print. Only affected pixels are touched.
    The matte is evaluated at the same exposure as the folded petal.
    """
    alive = active(i)
    if not alive:
        return frame
    if frame.dtype != np.uint16 or frame.shape != (H,W,3):
        raise ValueError('Supply a full 16-bit print')
    matte = coverage(i)
    poses = [optical(i+k) for k in SHUTTER]
    lens = np.array([q[1] for q in poses])
    depth = -poses[3][0][2]
    for grain in alive:
        age = (i-grain.birth)+SHUTTER
        points = grain.cloud(age)
        xy = project(points,lens)
        scale = -lens[3]/points[3,2]
        sunlight = 1.29 if 800 < i < 1100 else 1.
        sigma = np.clip(grain.radius*scale*sunlight,.83*sunlight,2.5)
        defocus = np.clip(abs(points[3,2]+depth)*scale*.017,0.,5.)
        spread = np.hypot(sigma,defocus)
        rad = int(np.ceil(10.*spread))+6
        x,y = np.maximum(0,np.floor(xy.min(0)).astype(int)-rad)
        right,bottom = np.minimum((W,H),np.ceil(xy.max(0)).astype(int)+rad)
        if right<=x or bottom<=y:
            continue
        px = np.arange(x,right,dtype='f4')[None,:]+.5
        py = np.arange(y,bottom,dtype='f4')[:,None]+.5
        core = np.zeros((bottom-y,right-x),'f4')
        for (u,v),a in zip(xy.astype('f4'), SHAPE*grain.glint(age)):
            r = ((px-u)**2+(py-v)**2)/spread**2
            core += np.float32(a)*(.89*np.exp(-.5*r)+.085*np.exp(-.058*r))
        gate = visible(x,y,right-x,bottom-y,matte)
        power = (sigma/spread)**1.55
        pulse = core*gate*power*amount
        part = frame[y:bottom,x:right]
        # Work with light. Halation is warmer on the peach tissue and cooler
        # when a droplet rises into the cross light over the fountain.
        tint = grain.warmth
        color = np.float32([.58-.34*tint, .95-.25*tint, 1.])
        if i >= 1860:
            color = np.float32([.92,.97,1.])*(1-tint)+np.float32([.70,.85,1.])*tint
        orig = part.astype('f4')/65535.
        light = orig**2.2
        # Saturate towards the shoulder without burning out a bright sky.
        result = light+(1.-light)*(-np.expm1(-pulse[:,:,None]*color*2.04))
        part[:] = np.uint16(np.clip(result,0.,1.)**(1./2.2)*65535.+.5)
    return frame
