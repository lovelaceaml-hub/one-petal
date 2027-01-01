"""Independent geometry and parking checks for the Daylight camera."""
import json
import math
import sys
from pathlib import Path
from collections import Counter
import numpy as np
from shapely.geometry import Polygon, Point
from .fleet import DESIGNS, arrange
from .coach import Coach


def check(layout_folder=None):
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'recut'))
    from recut import daylight
    placements = arrange(daylight.parking())
    records = [item[0] for item in placements]
    counts = Counter(row for x,y,a,design,s,row in records)
    assert counts=={0:14,1:9,2:9,3:4,4:4,5:8,6:6,7:6,18:12,19:12}
    kinds = set(row[3] for row in records)
    assert kinds==set(DESIGNS)
    assert all((0<=rgb).all() and (rgb<=1).all() for row,rgb in placements)
    blockers = {}
    totals = np.zeros(4,int)
    for kind,spec in DESIGNS.items():
        v,q,m,sv,st = Coach(kind).build()
        assert np.min(v[:,2])==0.
        assert np.all(np.max(np.abs(v),axis=0) < spec.envelope+.0001)
        assert len(q)==len(m) and 0<=m.min() and m.max()<16
        assert np.isfinite(v).all() and q.min()>=0 and q.max()<len(v)
        areas = np.linalg.norm(np.cross(v[q[:,0]]-v[q[:,2]],v[q[:,1]]-v[q[:,3]]),axis=1)
        assert areas.min()>1.e-12
        assert sv.dtype==np.int16 and st.min()>=0 and st.max()<len(sv)
        assert np.all(np.abs(sv/8000.)<=spec.envelope+.0001)
        totals += [len(v),len(q),len(sv),len(st)]
        blockers[kind+'_v'] = sv
        blockers[kind+'_t'] = st
    if layout_folder is not None:
        data = Path(layout_folder)
        assert json.loads((data/'parked.json').read_text())==records
        with np.load(data/'cars.npz') as saved:
            for key,expected in blockers.items():
                np.testing.assert_array_equal(saved[key],expected)
    rect = []
    for x,y,a,design,s,row in records:
        h,w,_ = DESIGNS[design].envelope*s
        rot = np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
        rect.append(Polygon(np.array([[-h,-w],[h,-w],[h,w],[-h,w]]) @ rot +[x,y]))
    gap = min(p.distance(q) for i,p in enumerate(rect) for q in rect[i+1:])
    poles = min(p.distance(Point(x,y))-.33 for p in rect for _,_,x,y in daylight.site.STAND)
    walls = min(p.distance(daylight.site.CHURCH) for p in rect)
    assert gap>.14 and poles>.045 and walls>2.3
    print(f'{len(placements)} vehicles, {len(kinds)} designs, {totals[0]} vertices, {totals[1]} quads')
    print(f'{totals[2]} vertices and {totals[3]} triangles across the eight shadow proxies')
    print(f'Minimum distance in metres between conservative bounds. Cars {gap:.3f}, lamps {poles:.3f}, walls {walls:.3f}')


if __name__=='__main__':
    check(*sys.argv[1:])
