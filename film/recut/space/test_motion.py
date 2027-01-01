"""Fast deterministic checks for the two camera joins, acceleration, legibility and scale."""
import numpy as np
from recut import timing
from flight_curve import FIRST,LAST,logwidth,rate,pan
import spec

def check_motion():
    frames=np.arange(FIRST,LAST+1)
    old=np.arange(1488,1711)
    width=np.log10(spec.SPHERE_D/spec.sphere_frac(old/24))
    new=logwidth(frames)
    assert FIRST==timing.PULL[0] and LAST+1==timing.PULL[1]
    assert timing.source(FIRST)==1488 and timing.source(LAST+1)==1710
    assert abs(width[0]-new[0])<1.e-8 and abs(width[-1]-new[-1])<1.e-8
    assert np.all(rate(np.arange(FIRST,LAST+1.e-8,.0625))>0)
    assert np.all(np.diff(new)>0)
    before=np.log10(spec.W_large(timing.source(FIRST-1)/24))
    v0,v1=new[0]-before,new[1]-new[0]
    assert abs(v1-v0)<.0025
    assert abs(rate(LAST))<.00015
    # Compare on the same scale interval, from the visible disc to the full sphere.
    def envelope(points):
        q=points[(points>=21.15)&(points<=27.34)]
        return len(q),float(np.max(np.diff(q))),float(np.max(np.abs(np.diff(q,n=2))))
    previous,current=map(envelope,(width,new))
    assert current[1]<.032 and current[2]<.002
    assert current[0]>previous[0]*1.6
    sphere=spec.SPHERE_D/10**new*1920
    dwell=frames[(sphere>=640)&(sphere<=1080)]
    assert len(dwell)>30
    assert np.min(sphere[-10:])>=11.99
    assert abs(new[139]-21.22)<.002
    print('zero-based frames',FIRST,LAST,'inclusive')
    print('log scale on the two sides of the first join',v0,v1)
    print('original frames, max log scale change, max acceleration',*previous)
    print('new frames, max log scale change, max acceleration',*current)
    print('full sphere between 640 and 1080 px',dwell[0],dwell[-1],'seconds',len(dwell)/24)
    return new
if __name__=='__main__':check_motion()
