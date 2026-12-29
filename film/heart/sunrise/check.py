"""Check wheel contact, model clearances and the animated walk in this version."""
import argparse
from collections import Counter
import json
import numpy as np
from . import HOME, arrivals, vehicles


def people(all_frames):
    from heart.people import test_walking
    from unittest.mock import patch
    # Run the original foot plant, crowd and building tests on the new meshes.
    with patch.object(test_walking.w,'actors',lambda: arrivals.cast()[:4]), \
            patch.object(test_walking.w,'geometry',arrivals.pose):
        test_walking.check(all_frames,HOME/'parked.json',HOME/'cars.npz')


def cars():
    from heart import daylight_set
    from recut import daylight
    from shapely.geometry import Point
    placed = vehicles.layout(daylight.parking())
    plan = [p for p,c in placed]
    written = json.loads((HOME/'parked.json').read_text())
    for p,w in zip(plan,written,strict=True):
        assert p[3]==w[3] and np.allclose(p[:3]+p[4:],w[:3]+w[4:])
    assert Counter(row for x,y,a,k,s,row in plan)=={
        0:14,1:9,2:9,3:4,4:4,5:8,6:6,7:6,18:12,19:12}
    polys = list(vehicles.bounds(placed))
    gap = min(p.distance(q) for i,p in enumerate(polys) for q in polys[i+1:])
    posts = min(p.distance(Point(x,y))-.33 for p in polys for _,_,x,y in daylight.site.STAND)
    walls = min(p.distance(daylight.site.CHURCH) for p in polys)
    print('Spacing, posts, walls in m', np.round([gap,posts,walls],4))
    assert gap>.14 and posts>.045 and walls>2.3
    total = np.zeros(2,int)
    with np.load(HOME/'cars.npz') as proxies:
        for name,v,q,m,sv,st in vehicles.meshes():
            assert v[:,2].min()==0. and np.isfinite(v).all()
            assert len(q)==len(m) and m.min()>=0 and m.max()<24
            assert q.min()>=0 and q.max()<len(v)
            assert np.all(np.abs(v)<=vehicles.FLEET[name].envelope+.0001)
            a = np.cross(v[q[:,0]]-v[q[:,2]],v[q[:,1]]-v[q[:,3]])
            assert np.linalg.norm(a,axis=1).min()>1.e-12
            np.testing.assert_array_equal(proxies[name+'_v'],sv)
            np.testing.assert_array_equal(proxies[name+'_t'],st)
            total += [len(v),len(q)]
    print(len(placed),'vehicles,',len(vehicles.FLEET),'body designs, vertices and quads',total)


if __name__=='__main__':
    arg = argparse.ArgumentParser()
    arg.add_argument('--cars',action='store_true')
    arg.add_argument('--people',action='store_true')
    arg.add_argument('--all',action='store_true')
    opt = arg.parse_args()
    if opt.cars:
        cars()
    if opt.people:
        people(opt.all)
