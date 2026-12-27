"""Evening lens. Time is in seconds and the harbor positions are ENU metres."""
import numpy as np
from scipy.interpolate import CubicSpline
from heart.measures import axes

# Window bay on the west elevation of the surveyed office block.
NORMAL=np.array([-.9594715,.2818057,0.])
RIGHT=np.array([-.2818057,-.9594715,0.])
PANE=np.array([2432.10,2589.05,130.24])+RIGHT*.276
def approach(t,d,slide,z,a,b,c,fov):
    return (t,*(PANE+NORMAL*d+RIGHT*slide+[0.,0.,z]),a,b,c,fov)
# Film second, ENU, azimuth, tilt down, bank, horizontal field of view.
# We pass to the east of the torch so the city can emerge from the right.
FLIGHT=[
(48.15,1760,-2831.,29.,-48.8,37.,-3.3,66.4),
(48.58,1749,-2814.,25.,-44.3,61.3,-1.1,65.97),
(49.00,1742,-2804.,21.48,-41.45,77.30,-.2,66.03),
(49.20,1739.2,-2800.5,20.29,-40.45,77.49,.15,66.01),
(49.64,1733.,-2793.,18.6,-38.76,70.9,.7,66.),
(50.25,1723.,-2776.,16.5,-37.2,48.4,.68,66.),
(50.95,1700.,-2734.,14.2,-35.3,24.1,.02,65.5),
(51.64,1651.,-2652.,13.1,-34.2,10.1,-1.,64.8),
(52.42,1571.,-2518.,14.,-33.9,6.75,-1.68,63.9),
(53.50,1410.,-2235.,17.,-34.7,5.6,-.43,61.25),
(54.75,1125.,-1740.,20.2,-36.4,4.7,1.52,59.2),
(55.84,862.,-1280.,22.85,-37.85,3.6,1.26,57.35),
(56.95,602.,-873.,26.,-38.24,2.,.34,55.6),
(58.1,352.,-526.,31.,-37.7,.28,-.58,53.),
(59.2,183.,-301.,37.,-35.2,-1.65,-1.22,49.84),
(60.0,118.,-216.,41.85,-31.,-3.12,-1.47,48.86),
(60.75,83.,-177.,46.4,-24.98,-3.93,-1.03,49.14),
(61.35,66.5,-148.,50.32,-18.4,-5.25,.36,51.64),
(61.90,55.,-121.,55.4,-8.69,-6.77,1.64,54.2),
(62.5,48.,-86.,62.,7.12,-7.95,2.85,56.8),
(63.25,51.,-27.,73.1,29.46,-4.08,2.02,58.1),
(64.,90.,99.,82.5,45.76,-1.45,-.62,58.3),
(64.75,200.,427.,89.,50.3,-.74,-2.05,58.5),
(65.50,480.,947.,93.,51.9,-1.,-1.64,59.),
(66.,742.,1320.,95.,53.45,-1.78,-.85,59.5),
(66.75,1160.,1814.,104.,58.74,-2.96,.42,61.),
(67.46,1540.,2213.,112.,65.8,-4.65,1.79,64.),
(68.,1810.,2410.,116.,73.9,-5.52,2.5,67.),
(68.5,2016.,2538.,120.,82.1,-5.30,1.43,68.5),
(69.,2163.,2603.,123.6,89.56,-3.38,-.61,69.),
(69.45,2254.,2624.8,126.1,95.34,-1.53,-.85,68.),
(69.90,2321.,2617.,128.8,100.14,-.77,.04,66.2),
approach(70.30,62.0,2.42,-.66,103.95,-.36,.32,65.1),
approach(70.70,27.7,1.04,-.25,105.27,-.22,.21,65.),
approach(71.00,12.2,.42,-.06,105.92,-.09,.09,65.),
approach(71.32,4.12,.094,-.014,106.29,-.022,.02,65.),
approach(71.64,1.54,.013,0.,106.36,0.,0.,65.),
approach(71.85,1.21,0.,0.,106.37,0.,0.,65.)]
a=np.array(FLIGHT)
# Retain the outgoing direction and speed of the original city pass.
m=np.searchsorted(a[:,0],68.5)
v=np.array([353.51669798367357,193.2480877012847,8.03650617845115,16.13438485486963,
            2.3179438888004893,-3.928494585933792,2.0269803343894095])
far=CubicSpline(a[:m+1,0],a[:m+1,1:],bc_type=('not-a-knot',(1,v)))
near=CubicSpline(a[m:,0],a[m:,1:],bc_type=((1,v),(1,np.array([-.05,0.,0.,0.,0.,0.,0.]))))
def lens(t,nu=0):
    return np.where((np.asarray(t)<68.5)[...,None],far(t,nu),near(t,nu))
# Unbroken water advects more slowly just before the horizon. At range
# the motion merges naturally into the reflection of the first land.
def smooth(t,a,b):
    u=min(1,max(0,(t-a)/(b-a)))
    return u*u*(3.-2.*u)
def ease(t,a,b):return 1.-smooth(t,a,b)
def velocity(i):
    t=i/24
    return lens(t,1)[:3]
def settings(t):
    o=lens(t)
    x,y,z,a,b,c,l=o
    return np.r_[t,x,y,z,axes(a,b,c).ravel(),np.tan(np.deg2rad(l/2))]
def project(t,q):
    x,y,z,h,p,r,l=lens(t)
    u,v,b=axes(h,p,r)@(np.asarray(q)-[x,y,z])
    return np.array([960.,540.])+np.array([u,-v])*(960./np.tan(np.deg2rad(l/2))/-b)
if __name__=='__main__':
    for t in np.arange(55.5,71.9,.5):
        xyz=[(0,0,50),(0,0,96)] if t<63 else [(2651,2637,300),PANE]
        print(round(t,2),lens(t).round(1),*[project(t,q).round(1) for q in xyz])
