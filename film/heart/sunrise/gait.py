"""Retarget the upper body of 100STYLE Neutral_FW on a planted step clock.

The recording uses centimetres, positive Y up, forward on Z and local YXZ
Euler angles. Calibrate from the feet and path rather than root Euler angles.
"""
from functools import lru_cache
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
from .reference import checked


def motion():
    with checked('Neutral_FW.bvh').open() as f:
        keys,offsets,parent,stack = [],[],[],[]
        for line in f:
            w = line.strip().split()
            if not w:
                continue
            if w[0] in ('ROOT','JOINT','End'):
                if w[0]=='End':
                    current = None
                else:
                    current = len(keys)
                    keys.append(w[1])
                    parent.append(stack[-1] if stack else -1)
            elif w[0]=='{':
                stack.append(current)
            elif w[0]=='}':
                stack.pop()
            elif w[0]=='OFFSET' and stack[-1] is not None:
                offsets.append(np.float64(w[1:]))
            elif w[0]=='CHANNELS':
                assert w[-3:]==['Yrotation','Xrotation','Zrotation']
            elif w[0]=='MOTION':
                break
        count = int(next(f).split()[-1])
        dt = float(next(f).split()[-1])
        assert abs(1./dt-60.)<.01
        data = np.loadtxt(f)
    rot = Rotation.from_euler('YXZ',data[:,3:].reshape(-1,3),degrees=True)
    matrices = rot.as_matrix().reshape(count,len(keys),3,3)
    point = np.empty((count,len(keys),3))
    for k,i in enumerate(parent):
        if i<0:
            point[:,k] = data[:,:3]
        else:
            point[:,k] = point[:,i]+matrices[:,i]@offsets[k]
            matrices[:,k] = matrices[:,i]@matrices[:,k]
    return {key:point[:,i]*.01 for i,key in enumerate(keys)}


def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1.e-9)


def dot(a,b):
    return (a*b).sum(1)


def analyse():
    p = motion()
    path = gaussian_filter1d(p['Hips'],15.,axis=0)
    d = np.gradient(path,axis=0)*60.
    d[:,1] = 0.
    f = unit(d)
    right = np.cross(f,[0.,1.,0.])
    facing = unit(p['RightHip']-p['LeftHip'])
    speed = np.linalg.norm(d,axis=1)*dot(facing,right)
    stride = dot(p['RightAnkle']-p['LeftAnkle'],f)
    # Midstance for a loaded right foot coincides with the free left foot
    # moving through from behind. Its longitudinal lead changes sign.
    marks = np.flatnonzero(np.diff(np.signbit(stride))!=0)
    anchors = [i+stride[i]/(stride[i]-stride[i+1]) for i in marks]
    return p,f,right,speed,stride,np.array(anchors)


@lru_cache(1)
def library():
    from scipy.interpolate import CubicSpline, PchipInterpolator
    p,f,right,speed,stride,anchors = analyse()
    axis = unit(p['RightShoulder']-p['LeftShoulder'])
    torso = unit(p['Neck']-p['Hips'])
    neck = unit(p['Head']-p['Neck'])
    y = dot(axis,f)
    records = np.column_stack((
        y,axis[:,1],dot(torso,f),dot(torso,right),dot(neck,f),dot(neck,right)))
    # Remove the long arcs from the capture volume. Each subject takes
    # bends from their own footpath. Keep the higher frequency asymmetry.
    records -= gaussian_filter1d(records,24.,axis=0)
    forward = unit(np.cross([0.,1.,0.],axis))
    side = unit(np.cross(forward,[0.,1.,0.]))
    arms = []
    for tag,sign in (('Left',-1.),('Right',1.)):
        a = unit(p[tag+'Elbow']-p[tag+'Shoulder'])
        b = unit(p[tag+'Wrist']-p[tag+'Elbow'])
        arms.extend([np.arctan2(dot(a,forward),-a[:,1]),
                     np.arcsin(dot(a,side))*sign,
                     np.arctan2(dot(b,forward),-b[:,1]),
                     np.arcsin(dot(b,side))*sign])
    line = np.column_stack([records]+arms)
    animated = CubicSpline(np.arange(len(line)),gaussian_filter1d(line,1.36,axis=0))
    phase = np.arange(12*60+1)/60.
    charts = []
    for i,mark in enumerate([90,122,58,82,96,54,118,56,100,86,92,80,120]):
        q = anchors[mark:mark+13]
        assert stride[int(q[0])]>0 and speed[int(q[0]):int(q[-1])].min()>.47
        x = animated(PchipInterpolator(np.arange(13),q)(phase))
        # Join through two steps of the same foot. This preserves a long
        # unbroken piece of the performance and continuous velocities.
        u = .5+.5*np.cos(np.linspace(0.,np.pi,121))[:,None]
        x[:121] += (x[600:]-x[:121])*u
        x[600] = x[0]
        charts.append(CubicSpline(phase[:601],x[:601],bc_type='periodic'))
    return charts


def gesture_frame(i,q):
    return library()[i]((q+2*(i%5))%10)
