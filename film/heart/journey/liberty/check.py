"""Validate the evaluated Liberty meshes, lens projection and optional round trip."""
import argparse
from pathlib import Path
import numpy as np
from heart.liberty.check import check as sculpture
from heart.west.harbor import project


def report(path,roundtrip=None):
    sculpture(path/'journey.npz')
    with np.load(path/'garden.npz',allow_pickle=False) as s:
        ground=dict(s)
    v,f,n,m=(ground[k] for k in ('v','f','n','m'))
    assert v.dtype==n.dtype==np.float32 and f.dtype==np.int32
    assert np.isfinite(v).all() and np.isfinite(n).all()
    assert np.allclose(np.linalg.norm(n,axis=1),1.,atol=.0001)
    assert v.shape==(len(v),3) and f.shape==n.shape==(len(m),3)
    assert f.min()==0 and f.max()==len(v)-1 and np.bincount(f.ravel()).min()>0
    assert np.isfinite(ground['uv']).all() and ground['uv'].shape==(len(v),2)
    assert ground['rgb'].shape==(len(f),3)
    for k,dtype in [('id','u2'),('m','u1'),('glow','u1')]:
        assert ground[k].dtype==np.dtype(dtype) and ground[k].shape==(len(f),)
    for start in range(0,len(f),40000):
        t=f[start:start+40000]
        a,b,c=v[t].transpose(1,0,2)
        assert (np.sum(n[start:start+len(t)]*np.cross(b-a,c-a),axis=1)>0).all()
    print('Checked',len(v),'island vertices and',len(f),'island triangles')
    with np.load(path/'journey.npz',allow_pickle=False) as s:
        xyz=s['v'][np.unique(s['f'][s['m']==1])]
    a=np.radians(33.05)
    rot=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
    tip=xyz[xyz[:,2].argmax()]@rot+[0.,0.,49.96]
    beat=project(1462/24.,tip)
    assert .44 < beat[0] < .48 and .10 < beat[1] < .17
    for frame in range(1390,1490):
        uv=project(frame/24.,tip)
        assert .065<uv[0]<.68 and .08<uv[1]<.53, (frame,uv)
    print('Torch at frame 1462',np.round(beat*[1920,1080],1))
    if roundtrip:
        for file in ('journey.npz','garden.npz'):
            with np.load(path/file,allow_pickle=False) as a,np.load(roundtrip/file,allow_pickle=False) as b:
                assert sorted(a.files)==sorted(b.files)
                for key in a.files:
                    assert np.array_equal(a[key],b[key]),(file,key)
        print('Both exported meshes match the second Blender evaluation')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--roundtrip',type=Path)
    args=parser.parse_args()
    report(args.path,args.roundtrip)
