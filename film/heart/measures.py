"""World camera, on the original sets. Coordinates in metres, time in seconds."""
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

# x, y, ground elevation plus height, azimuth, downward tilt, roll, field width.
# The walk bears right and reaches the watchtower a few metres past this bend.
TRAIL=[
(27.50,  0, 80.8, 176.02,-5.36,14.52,-2.45,70),
(27.75,  0, 90.74,176.22,-5.29,14.244,-2.09,70),
(28.25,  1.3,112.4,175.0,-1.75,16.6,-1.08,70),
(28.95,  6.3,142.7,166.5, 5.75,19.6, 2.0,69),
(29.60, 10.4,165.6,158.2, 8.5,16.0, 4.4,67),
(30.12, 12.96,180.4,154.42,11.25,12.5,3.4,66),
(30.58, 13.62,191.25,153.07,19.3,16.5,1.5,66),
(31.08, 16.24,201.18,153.24,24.0,31,0.55,65),
(31.58, 19.50,208.0,152.75,25.3,62,-.22,65),
(32.00, 21.05,211.33,151.90,26.5,82,-.46,65),
(32.50, 22.16,213.58,151.54,27.15,88,-.52,65)]
# The second leg rolls under the visor of the lens as sand covers the last brick.
# End just south of the eastern corner. Looking into the facet occludes the valley.
PLATEAU=[
(31.40, -75.5,4290.,78.96,25.3,87,-.53,65),
(32.00, -73.1,4294.6,78.63,26.,82,-.46,65),
(32.28, -71.9,4296.95,78.69,27.4,74,-.26,65),
(32.75, -67.7,4304.,79.82,29.,48,-.2,65),
(33.26, -56.,4321.,85.55,30.45,19.,.65,65),
(33.86, -31.,4370.,96.,31.4,3.25,1.8,65),
(34.55,  7.,4443.,113.,32.6,2.4,1.2,65),
(35.35, 61.,4531.,128.,34.7,4.,-1.1,66),
(36.10,135.,4620.,131.,36.35,4.8,-2.7,67),
(36.85,230.,4718.,127.,36.1,4.5,-2.1,68),
(37.64,349.,4822.,118.,33.7,1.4,-.75,69),
(38.22,436.,4901.,105.,31.4,-2.5,1.75,69),
(38.70,489.,4937.,99.,27.,-4.3,2.5,69),
(39.08,522.,4935.8,98.,22.,-6.,1.3,70),
(39.34,542.5,4931.4,99.,19.,-8.,0,70),
(39.64,568.,4931.,102.,16.,-9.,-.52,70),
(40.00,603.,4936.,109.,14.,-10.,-.5,70),
(40.50,651.,4944.,115.,11.,-11.,-.32,70)]
# x,y are relative to the tower. Enter through the centre of the iron arch,
# bank left of the bridge, and follow the water between its two mapped banks.
SEINE=[
(38.75,-63.,-1090.,142.,-3.5,-1.6,2.1,70),
(39.5,-33.,-956.,124.,-4.85,-1.94,1.8,70),
(40.25,-14.,-819.,112.,-6.,-2.7,.35,70),
(41.12,-6.,-657.,97.,-8.,-5.3,-.95,70),
(42.,-1.7,-518.,76.,-9.1,-8.5,-.53,70),
(43.0,0.,-373.,55.5,-10.1,-11.04,.22,70),
(43.5,0.,-307.,49.6,-9.9,-12.45,.16,70),
(44.0,0.,-243.,45.4,-8.9,-12.9,-.09,70),
(44.6,0.,-172.,41.4,-5.1,-13.36,-.3,70),
(45.25,-.75,-101.,37.64,-2.6,-13.04,-.36,70),
(45.82,-2.5,-42.,36.4,-1.75,-8.8,-.9,70),
(46.20,-4.6,0.,36.5,-2.55,-2.2,-1.75,70),
(46.65,-9.4,52.,37.5,-7.5,7.,-3.8,70),
(47.10,-19.,107.,38.6,-13.6,12.2,-5.6,69),
(47.60,-35.,167.,36.9,-16.5,19,-5.5,68),
(48.05,-50.,211.5,32.1,-12.8,31.5,-3.8,67),
(48.45,-56.6,236.0,26.6,-8.7,53.5,-1.8,66),
(48.86,-58.95,248.,22.5,-5.3,74.5,-.5,66),
(49.30,-59.8,257.7,19.8,-3.,76.5,.3,66),
(49.85,-60.2,269.1,18.02,-1.,64.5,.8,66),
(50.40,-60.35,280.,16.5,0.,42.,.5,66)]
KEYS={'wall':TRAIL,'giza':PLATEAU,'paris':SEINE}
@lru_cache(None)
def spline(name):
    ar=np.asarray(KEYS[name])
    return CubicSpline(ar[:,0],ar[:,1:])

def axes(h,p,r):
    a,b,c=np.radians([h,p,r])
    x=np.array([np.cos(a),-np.sin(a),0.])
    v=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),-np.sin(b)])
    y=np.cross(x,v)
    return np.array([np.cos(c)*x+np.sin(c)*y,np.cos(c)*y-np.sin(c)*x,-v])

def geo(x,y,h):
    ar=x/50000
    br=y/50000
    sa,ca,sb,cb=np.sin(ar),np.cos(ar),np.sin(br),np.cos(br)
    local=np.array([[ca,-sa*sb,-sa*cb],[0.,cb,-sb],[sa,ca*sb,ca*cb]])
    return local[-1]*(50000+h)-[0.,0.,50000.],local

# The view of the pyramid changes fastest near its southeast corner.
# Ease off before the last lit row, then regain speed along the shaded face.
# The end knots preserve the tangents of the original two approaches.
_CORNER=np.array([(920.,920.),(927.,927.47),(932.,933.14),(935.,936.98),
    (937.,938.55),(939.,939.69),(941.,940.58),(942.,940.87),
    (943.,941.18),(944.,941.75),(945.,942.84),(949.,947.84),
    (954.,953.8),(959.,959.)])
_corner=CubicSpline(_CORNER[:,0],_CORNER[:,1],bc_type=((1,1.),(1,1.)))

def camera(name,t):
    if name=='giza' and 920.<t*24.<959.:
        t=float(_corner(t*24.))/24.
    x,y,z,h,p,r,l=spline(name)(t)
    o,m=geo(x,y,z)
    return o,axes(h,p,r)@m,float(l)

def control(name,t):
    if name=='wall':return 564.251/24+min(.95,(t-27.75)*.36)
    if name=='giza':return 26.59+.67*float(np.clip((t-32)/7.6,0.,1.))
    a=np.interp(t,[39,40.25,41.12,42.,43,43.5,44,44.6,45.25,45.82,46.2,46.65,47.1,47.6,48,48.86,50.4],[686.,691.,694.,698.,702,705,708.6,712.6,716.8,720.4,722.9,724.8,726,727,727.6,728,728.4])
    return a/24

def cam_text(name,t,shutter=146):
    # Finite shutter in edit seconds, independent of the sky or flight clock.
    d=shutter/(2*24*360)
    def values(x):
        o,q,l=camera(name,x)
        return ' '.join('%.10g'%i for i in np.r_[o,q.ravel()])
    return '\n'.join('cam '+values(a) for a in np.linspace(t-d,t+d,7))
