"""Verify geometry, color, lighting and camera clearances on a prepared set."""
import argparse
import hashlib
from pathlib import Path

import numpy as np

from data import default_work, rows


def check(path):
    with np.load(path,allow_pickle=False) as scene:
        keys='v f n m rgb id uv glow'.split()
        assert sorted(scene.files)==sorted(keys)
        v,f,n,m,rgb,key,uv,glow=(scene[name]for name in keys)
    assert v.dtype==uv.dtype==n.dtype==np.float32
    assert f.dtype==np.int32 and key.dtype==np.uint16
    assert m.dtype==glow.dtype==rgb.dtype==np.uint8
    assert v.shape==(len(v),3) and uv.shape==(len(v),2)
    assert len(f)<2_000_000 and len(f)>1_000_000
    assert m.shape==key.shape==glow.shape==(len(f),)
    assert f.shape==n.shape==rgb.shape==(len(f),3)
    assert all(np.all(np.isfinite(a))for a in (v,n,uv))
    assert np.array_equal(np.unique(m),np.arange(14))
    assert f.max()==len(v)-1 and f.min()==0 and np.min(np.bincount(f.ravel()))>0
    assert np.max(abs(np.linalg.norm(n,axis=1)-1.))<.001
    assert np.min(glow[m>=11])>0
    assert np.max(np.abs(uv))<1000.
    loaded=set(np.unique(key))
    assert set(int(row['id'])for row in rows('meshes.csv'))<=loaded
    assert not loaded.intersection({2,6,52,84})
    assert len(rows('maps.csv'))==9
    # The abbreviated side corridors close to the harbor stop before the
    # tower facade. Check the height of every intersecting triangle box.
    tower=v[f[key==28]].reshape(-1,3)
    assert np.allclose(tower.min(0),[2606.39,2592.63,3.],atol=.035)
    assert np.allclose(tower.max(0),[2693.13,2679.44,544.88],atol=.035)
    for start in range(0,len(f),45_000):
        q=slice(start,start+45_000)
        p=v[f[q]]
        a,b,c=p.transpose(1,0,2)
        assert np.min(np.sum(np.cross(b-a,c-a)*n[q],axis=1))>0
        lo,hi=p.min(1),p.max(1)
        through=np.all((hi>[2200.,2625.,108.])&(lo<[2570.,2649.,163.]),axis=1)
        assert not np.any(through)
    print(f'Checked {len(v):,} vertices, {len(f):,} triangles and {len(loaded):,} IDs')
    print('SHA256',hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('path',nargs='?',type=Path,default=default_work()/'city.npz')
    check(parser.parse_args().path)
