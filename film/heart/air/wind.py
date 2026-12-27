"""Follow the single falling petal between the two original tracking shots.

The original bend and orientation clock continues at a gentler rate. The
camera floats around the petal on a separate path, with position and speed
matched at both ends. Positions are in screen fractions and time in seconds.
"""
from pathlib import Path
import os
import numpy as np
from scipy.interpolate import CubicSpline
from recut import timing
from recut.motion import track
from heart.harbor.nautical import smooth

BASE=Path(os.environ['ONE_PETAL_WORK'])/'flight'
W,H=1920,1080
FIRST=666
END=2148
a=timing.source(FIRST)
b=timing.source(1428)
TURN=[
    (27.75,a),(29.6,583.),(31.8,601.),(33.6,615.5),(36.2,633.),
    (39.4,652.),(41.3,667.),(43.5,687.),(45.9,709.),(48.85,726.),
    (51.5,738.),(54.5,751.),(57.5,764.),(60.5,778.),
    (62.75,793.),(66.,811.),(69.9,835.),(73.,849.),(76.8,866.),
    (79.6,878.),(82.,890.),(84.,900.),(86.15,911.),(87.85,933.),(88.77,955.04),(89.50,b)]
# Leave the figure and its torch clear on approach. Stay out of the
# letterforms of the real sign, and slip right for the water show.
BLOCK=[
 (27.75,.415,.589,.10),
 (28.62,.382,.54,.102),(29.53,.444,.455,.081),(30.32,.577,.486,.087),
 (31.16,.633,.560,.122),(31.97,.551,.66,.157),(32.66,.425,.594,.137),
 (33.54,.306,.469,.094),(34.62,.341,.513,.071),(35.62,.421,.691,.084),
 (36.68,.569,.632,.111),(37.60,.619,.484,.125),(38.61,.545,.390,.097),
 (39.50,.384,.493,.091),(40.52,.268,.639,.117),(41.32,.318,.524,.102),
 (42.4,.404,.395,.077),(43.50,.385,.598,.077),(44.66,.247,.512,.093),
 (45.64,.338,.404,.105),(46.46,.506,.452,.111),(47.23,.643,.578,.086),
 (48.27,.584,.627,.109),(49.24,.429,.528,.139),(50.18,.316,.387,.112),
 (51.25,.408,.379,.097),(52.24,.535,.573,.077),(53.26,.644,.661,.091),
 (54.35,.692,.500,.109),(55.63,.533,.348,.088),(56.82,.327,.472,.082),
 (58.07,.290,.638,.086),(59.21,.384,.675,.068),(60.25,.302,.537,.070),
 (61.02,.273,.545,.063),(61.82,.385,.716,.068),(62.76,.565,.533,.087),
 (63.98,.687,.620,.093),(65.1,.604,.694,.083),(66.29,.373,.641,.081),
 (67.53,.294,.421,.113),(68.4,.361,.354,.134),(69.48,.562,.464,.101),
 (70.5,.619,.615,.077),(71.62,.522,.641,.079),(72.72,.369,.492,.112),
 (73.58,.411,.379,.107),(74.71,.582,.491,.083),(75.67,.679,.557,.073),
 (76.79,.712,.401,.071),(77.93,.614,.346,.089),(79.00,.527,.457,.091),
 (80.12,.615,.616,.098),(81.30,.663,.479,.121),(82.34,.499,.365,.103),
 (83.2,.356,.534,.088),(84.42,.387,.630,.082),(85.6,.555,.449,.084),
 (86.6,.593,.472,.109),(87.6,.508,.667,.107),(88.4,.457,.625,.10),
 (89.50,.439,.634,.096)]
tumble=CubicSpline(*zip(*TURN),bc_type=((1,timing.slope(FIRST)*24),(1,timing.slope(1428)*24)))
def turn(t,order=0):
    if np.ndim(t):return np.array([turn(v,order) for v in t])
    if order:return (turn(t+.0002)-turn(t-.0002))/.0004
    f=smooth(t,28.38,29.38) if t<60 else 1-smooth(t,88.25,88.80)
    i=t*24 if t<60 else (t-30)*24
    return float(tumble(t)) if f==1. else (1.-f)*timing.source(i)+f*float(tumble(t))
P=np.array(BLOCK)
def old(t):
    i=t*24 if t<60 else (t-30)*24
    return np.asarray(track.place(timing.source(i)/24))
def speed(t):
    return (old(t+.003)-old(t-.003))/.006
P[0,1:]=old(27.75)
P[-1,1:]=old(89.50)
curve=CubicSpline(P[:,0],P[:,1:],bc_type=((1,speed(27.75)),(1,speed(89.50))))
aerial=CubicSpline([83.50,89.50],[884.,b],bc_type=((1,10.),(1,24*timing.slope(1428))))

def pose(t):
    x,y,w=curve(t)
    # Ease away from the glass shortly before it fills the aperture.
    # Leave an open sight line for the tower, then return above the lake.
    x-=.15*smooth(t,67.9,70.5)*(1.-smooth(t,71.4,72.85))
    x-=.181*smooth(t,73.36,75.27)*(1.-smooth(t,76.77,78.80))
    y-=.042*smooth(t,73.4,75.37)*(1.-smooth(t,76.6,78.25))
    h=smooth(t,27.75,29.55)*(1.-smooth(t,87.32,89.5))
    # High-frequency deviations stay subservient to the wider swing.
    x+=h*(.010*np.sin(3.1*t-2.)+.0037*np.cos(5.21*t))
    y+=h*(.017*np.cos(2.8*t-1.38)+.005*np.sin(5.04*t-.3))
    w*=1+h*(.029*np.sin(4.2*t+.81)+.023*np.cos(2.55*t))
    if t>88.08:
        f=smooth(t,88.08,88.80)
        x,y,w=np.array([x,y,w])*(1.-f)+old(t)*f
    if t<28.67:
        f=smooth(t,28.34,28.67)
        x,y,w=np.array([x,y,w])*f+old(t)*(1.-f)
    return np.array([x,y,w])

def rotation(t):
    u=turn(t)/24.
    a=track.PM.turn(u)
    # Allow continued flutter in the longer spans of the journey.
    k=smooth(t,28.2,30.5)*(1.-smooth(t,86.72,89.12))
    roll=.139*np.sin(2.401*t+.44)+.085*np.sin(1.14*t-.65)
    pitch=.118*np.sin(2.93*t-2.23)+.067*np.cos(4.*t)
    return track.PM.rot((0,0,1),k*roll)@track.PM.rot((0,1,0),k*pitch)@a

def fov(t):
    if 48.5<t<71.72:
        from heart.harbor.nautical import lens
        field=lens(t)[-1]
        if t<=69.25:return field
        from heart.boulevard.lens import pose as camera
        return field+(camera(t)[6]-field)*smooth(t,69.25,71.72)
    if 71.72<=t<83.25:
        from heart.boulevard.lens import pose as camera
        return camera(t)[6]
    return np.interp(t,[27.75,30.58,32.,35.,38.,40.,47.,48.5,70.,83.25,86.,89.5],
                        [70.,66.,65.,65.,69.,70.,69.,66.,65.,70.,70.,69.48])
def distance(t):
    return 13./(pose(t)[2]*2*np.tan(np.deg2rad(fov(t)/2)))
def path(t):
    x,y,w=pose(t)
    width=2*np.tan(np.deg2rad(fov(t)/2))
    return np.r_[W*x,H*y,13./(w*width),W/width,rotation(t).ravel()]

def test():
    u=np.arange(666,2149)/24.
    q=np.array([pose(x) for x in u])
    d=np.diff(q,axis=0)*[W,H,W]
    assert np.all(turn(u,1)>2)
    assert np.min(q[:,0])>.18 and q[:,0].max()<.78
    assert np.min(q[:,1])>.15 and q[:,1].max()<.81
    assert np.all(q[(u>=74.)&(u<77.4),0]<.62)
    assert np.max(abs(d))<28.
    for k in [27.75,89.5]:
        assert np.max(abs(pose(k)-old(k)))<1.e-6
    print('speed extremes',d.min(0).round(2),d.max(0).round(2))
    print('positions',q.min(0).round(3),q.max(0).round(3))
    print('orientation clock',np.round([turn(u,1).min(),turn(u,1).max()],3))
if __name__=='__main__':test()
