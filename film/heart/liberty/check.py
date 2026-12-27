"""Check the Liberty mesh, orientation and baked lighting before a render."""
import argparse
from pathlib import Path
import numpy as np


def check(path):
    with np.load(path, allow_pickle=False) as archive:
        v, n, f, m, ao, tint, lamp = (archive[k] for k in 'v n f m ao tint lamp'.split())
    assert v.dtype == n.dtype == np.float32 and f.dtype == np.int32
    assert all(q.dtype == np.uint8 for q in (m, ao, tint, lamp))
    assert v.shape == n.shape == tint.shape == (len(v), 3)
    assert ao.shape == lamp.shape == (len(v),)
    assert f.shape == (len(m), 3)
    assert np.all(np.isfinite(v)) and np.all(np.isfinite(n))
    assert np.allclose(np.linalg.norm(n,axis=1), 1., atol=.0001)
    assert f.min() == 0 and f.max() == len(v)-1 and np.bincount(f.ravel()).min() > 0
    assert np.array_equal(np.unique(m),np.arange(9))
    # Verify triangle orientation in small batches to limit peak memory.
    for start in range(0,len(f),50_000):
        idx = f[start:start+50_000]
        a, b, c = v[idx].transpose(1,0,2)
        area = np.cross(b-a,c-a)
        assert np.min(np.sum(area*n[idx].mean(axis=1),axis=1)) > 0
    assert np.allclose([v[:,2].min(),v[:,2].max()],[-46.9,46.])
    assert np.allclose(np.ptp(v[:,:2],axis=0),[96.91,101.20],atol=.10)
    gold = np.unique(f[m==1])
    assert np.all(v[gold,:2]<0) and v[gold,2].min()>43 and v[gold,2].max()==46
    assert lamp[gold].max()>200
    x,y,z = v.T
    front = (np.abs(x-1.29)<1.1)&(y<-2.4)&(z>30)&(z<32.5)&(n[:,1]<-.6)
    assert front.sum()>200 and np.median(lamp[front])>80
    assert np.ptp(ao)>200 and np.ptp(tint)>20 and np.abs(tint.mean()-200)<10
    print(f'Checked {len(v):,} vertices and {len(f):,} triangles')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mesh',type=Path)
    check(parser.parse_args().mesh)
