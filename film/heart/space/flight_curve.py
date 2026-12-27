"""Heart cut. Camera width in log10 metres on the subject plane."""
import numpy as np
from scipy.interpolate import CubicSpline
import spec
FIRST,LAST=2736,3407
A,B=(np.log10(spec.SPHERE_D/float(spec.sphere_frac(f/24))) for f in (1488,1710))
START_V=.62*np.log10(spec.W_large(62.+1/48)/spec.W_large(62.-1/48))
# Preserve the entering dolly and slow before the first spiral arm. The
# galactic nucleus is outside frame until the local parallax has settled.
POINTS=np.array([
 (0,A),(33,16.23),(65,18.36),(90,19.32),(118,19.90),(147,20.295),(168,20.55),
 (188,20.75),(211,20.947),(243,21.18),(270,21.35),(291,21.50),(310,21.76),
 (337,22.45),(365,23.30),(399,24.31),(446,25.72),(470,26.43),(483,26.805),
 (495,27.095),(504,27.194),(515,27.226),(537,27.249),(560,27.274),
 (580,27.318),(595,27.443),(612,27.88),(643,28.85),(658,29.091),(671,B)])
S=CubicSpline(POINTS[:,0],POINTS[:,1],bc_type=((1,START_V),(1,.0001)))
def logwidth(frame):
    return S(np.asarray(frame)-FIRST)
def rate(frame):
    return S(np.asarray(frame)-FIRST,1)
def pan(logm):
    # Never slide the optical axis while Sun-centred star cells are visible.
    t=np.clip((logm-20.75)/(21.57-20.75),0.,1.)
    return t*t*t*(10+t*(6*t-15))
def nucleus(logm,p):
    # Screen displacement to the right from the principal point at 1080p.
    f=960/np.tan(np.deg2rad(28))
    return 8.07656092*(1-p)*f/((10**logm/3.0857e19)*f/1920+1.11415948*(1-p))
if __name__=='__main__':
    a=np.arange(FIRST,LAST+1)
    q=logwidth(a);r=rate(a)
    print('speed range',r.min(),r.max(),'acceleration',np.diff(r).min(),np.diff(r).max())
    assert min(np.diff(q))>0
    pos=nucleus(q,pan(q))
    speed=-np.gradient(pos)
    for i in range(0,len(a),8):
        n=a[i]; l=q[i]; v=r[i]
        size=3.0857e19*30 if l<23 else spec.SPHERE_D
        print('%d %3d %6.2fs %7.3f (%7.5f) %6.1f %4.1f %7.1f'%(n,i,n/24,l,v,pos[i],speed[i],1920*size/10**l))
