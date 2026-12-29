"""Camera for the uninterrupted pullback. Distances are log10 metres across the frame at the subject plane."""
import numpy as np
from scipy.interpolate import CubicSpline
import spec
FIRST,LAST=2016,2495
A,B=(np.log10(spec.SPHERE_D/float(spec.sphere_frac(f/24))) for f in (1488,1710))
START_V=.62*np.log10(spec.W_large(62.0+1./48)/spec.W_large(62.0-1./48))
POINTS=np.array([
 (0,A),(33,16.23),(68,18.61),(96,20.02),(119,20.87),(139,21.22),(159,21.34),
 (180,21.46),(202,21.74),(230,22.43),(258,23.28),(292,24.29),(339,25.70),
 (367,26.48),(389,27.02),(405,27.24),(421,27.31),(431,27.375),(443,27.69),
 (462,28.66),(LAST-FIRST,B)])
S=CubicSpline(POINTS[:,0],POINTS[:,1],bc_type=((1,START_V),(1,.0001)))
def logwidth(frame):
    return S(np.asarray(frame)-FIRST)
def rate(frame):
    return S(np.asarray(frame)-FIRST,1)
def pan(logm):
    t=np.clip((logm-19.95)/(21.52-19.95),0,1)
    return t*t*t*(10+t*(6*t-15))
def center(frame):
    l=logwidth(frame)
    gc=np.array([.9873546192590871,.08111083818709043,-.13620531471210298])
    return -8.18*gc*(1-pan(l))+np.array([0.,0.,10**l/3.0857e19/(2*np.tan(np.deg2rad(28)))])
if __name__=='__main__':
    a=np.arange(FIRST,LAST+1)
    q=logwidth(a);r=rate(a)
    print('min max velocity', np.min(r),np.max(r),'min max acceleration',np.min(np.diff(r)),np.max(np.diff(r)))
    assert min(np.diff(q))>0
    for i in range(0,len(a),12):
        n=a[i]; l=q[i]; v=r[i]
        size=3.0857e19*30 if l<23 else spec.SPHERE_D
        print('%d %5.2f %6.2f %7.4f %7.1f'%(n,n/24,l,v,1920*size/10**l))
