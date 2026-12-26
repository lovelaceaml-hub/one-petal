"""Camera path from the blossom to the first cloud, in the temple's coordinates.
The petal and the lens must know the same speed and heading without starting Blender."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator as Pc, CubicSpline
import spec

P0=np.array([40.,-57.,5.])                     # hero petal in building space (front centre of the temple on the ground is 0,0,0)
FWD=0.; EL0=math.radians(9.)    # the lens looks this way (from +y toward +x) and this far down at the petal
def dirv(yaw,pit): return np.array([math.sin(yaw)*math.cos(pit),math.cos(yaw)*math.cos(pit),math.sin(pit)])
def cam_axes(yaw,pit,roll=0.):
    F=dirv(yaw,pit); R=np.array([math.cos(yaw),-math.sin(yaw),0.]); U=np.cross(R,F); c,s=math.cos(roll),math.sin(roll); return R*c-U*s,U*c+R*s,F
D0=-dirv(FWD,-EL0)                             # unit vector petal to lens
T1=14.25; TF=17.0
def _dist():
    """Distance petal to lens. Follows spec.W_small up to T1, then eases to a near float at 17 s."""
    tt=np.arange(8.8,TF+.0005,.001); W=spec.W_small(tt); D=W/2/np.tan(np.radians(spec.hfov(tt))/2); i=int(np.searchsorted(tt,T1)); lv=np.gradient(np.log(D),tt)[i]
    t2=tt[i:]; v=D[i]*lv*np.exp(lv*.55*np.minimum(t2-T1,.55)*(1-.0*t2)); x=np.clip((t2-T1-.25)/(TF-T1-.25),0,1); e=(1-x)**1.75*(1+1.75*x); vv=D[i]*lv*np.exp(np.cumsum(np.where(t2-T1<.55,lv*(1-(t2-T1)/.55),0))*.001)*e+1.3*(1-e)
    D[i:]=D[i]+np.concatenate([[0],np.cumsum((vv[1:]+vv[:-1])/2*.001)]); return Pc(tt[::10],D[::10]),float(D[-1])
DIST,DF=_dist()
def _early(t):
    t=float(t); D=float(DIST(min(t,TF))); k=float(spec.smooth(t,13.9,17.6)); az=FWD-math.radians(6)*k; el=EL0+math.radians(17)*k
    return P0-dirv(az,-el)*D
_p17=_early(TF); _v17=(_early(TF)-_early(TF-.02))/.02
_KT=[17,17.55,18.2,18.85,19.5,20.25,20.9,21.5,22.1,22.9]
_KP=np.array([_p17,_p17+[-.3,1.5,.8],(39,-79.5,28),(28,-51,40.5),(20,-19,55),(27,9,74),(72,40,128),(185,101,218),(410,221,325),(880,470,465)])
_path=CubicSpline(_KT,_KP,bc_type=((1,_v17),(1,np.array([640.,340.,200.]))))
_yaw=Pc([8,12.3,13.2,14.0,15.0,16.0,17.0,17.6,18.3,18.9,19.6,20.3,21.0,21.6,24],[0,0,-1.5,-6,-16,-25.5,-29.5,-29.2,-26,-17,9,42,58,62,62])
_pit=Pc([8,12.3,13.2,14.0,15.0,16.0,17.0,17.6,18.3,18.9,19.6,20.3,21.0,21.8,22.4,24],[-9,-9,-8.5,-6.5,-2.2,-1.4,-1.6,-1.4,.2,-4.5,-11,-10.5,-7.5,-4.5,-3,-2])
_rol=Pc([8,17.5,18.6,19.5,20.2,21.0,21.9,24],[0,0,1.5,9,12,7,1.5,0])
