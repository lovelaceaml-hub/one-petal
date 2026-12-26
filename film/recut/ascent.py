"""Use the existing night invitation, the rising city and the 10-bit Earth."""
import cv2
from recut import motion,timing

def climb(r,first,end):
    f0=None
    pair=None
    for i in range(first,end):
        t=timing.source(i)
        f=int(t)
        u=t-f
        if u<.002:q=r(f)
        elif u>.998:q=r(f+1)
        elif f>=1419:
            # The Earth is down to a point now. Preserve the static star field.
            q=cv2.addWeighted(r(f),1-u,r(f+1),u,0.)
        else:
            if f!=f0:
                pair=motion.Pair(r(f),r(f+1),f)
                f0=f
            q=pair.produce(u)
        yield i,q
