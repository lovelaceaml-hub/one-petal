"""Check lens kinematics and visible timing using subframe samples."""
import numpy as np
import spec
from recut.space import flight_curve as day
import flight_curve as new
def entrance(curve):
    f=np.arange(curve.FIRST,curve.LAST+.01,1/32)
    q=curve.logwidth(f)
    x=new.nucleus(q,curve.pan(q))
    speed=-np.gradient(x,f)
    acc=np.gradient(speed,f)
    visible=(x<960)&(x>.0001)
    return speed[visible].max(),np.abs(acc[visible]).max(),(np.sum((x>48)&(x<960))/32)/24
def check():
    f=np.arange(new.FIRST,new.LAST+.01,1/32)
    q=new.logwidth(f)
    assert len(f)==671*32+1 and new.FIRST/24==114 and (new.LAST+1)/24==142
    assert np.all(np.diff(q)>0) and new.rate(new.LAST)<.00015
    # Both end frames and the entrance velocity match the earlier cut.
    for i,j in ((new.FIRST,day.FIRST),(new.LAST,day.LAST)):
        assert abs(new.logwidth(i)-day.logwidth(j))<1e-7
    assert abs(new.rate(new.FIRST)-day.rate(day.FIRST))<1.e-8
    assert not np.any(new.pan(q[q<=20.74]))
    prev,current=map(entrance,(day,new))
    print('Peak on-screen nucleus speed (px/frame), acceleration (px/frame²), edge to 48 px from centre (s)')
    print('Daylight',*prev);print('Heart',*current)
    assert current[0]<21 and current[1]<.64 and current[2]>3.4
    size=1920*spec.SPHERE_D/10**new.logwidth(np.arange(3240,3292))
    assert size.max()<1080 and size.min()>870
    print('Heart width range during the line',size.min(),size.max())
    assert new.logwidth(116.5*24)<18.55
if __name__=='__main__':check()
