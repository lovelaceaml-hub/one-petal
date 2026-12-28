"""Verify the evaluated Blender insert, source survey and optional re-export."""
import argparse
import hashlib
from pathlib import Path
import zipfile

import numpy as np

from heart.west.harbor import check, project
from heart.harbor.nautical import NORMAL, RIGHT, PANE


def reopen(blend,roundtrip):
    """Check the saved Blender camera, then export into a fresh check file."""
    if not roundtrip or roundtrip.exists():
        raise ValueError('Choose an unused --roundtrip filename for --open')
    from heart.journey.harbor import cove
    cove.bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()))
    scene=cove.bpy.context.scene
    assert scene.render.fps==24
    assert (scene.frame_start,scene.frame_end)==(1296,1723)
    for i in [1296,1350,1456,1522,1600,1643,1689,1723]:
        scene.frame_set(i)
        x,y,z,a,b,c,f=cove.lens(i/24.)
        obj=scene.camera
        assert np.allclose([x,y,z],obj.location,rtol=0,atol=.0007)
        assert np.allclose(obj.matrix_world.to_3x3(),cove.axes(a,b,c).T,rtol=0,atol=.000005)
        assert abs(obj.data.lens-18./np.tan(np.radians(.5*f)))<.00001
    print('Checked Blender lens at eight phases of the flight')
    roundtrip.parent.mkdir(parents=True,exist_ok=True)
    cove.export(roundtrip)


def report(path,roundtrip=None):
    with zipfile.ZipFile(path/'survey.zip') as z:
        assert hashlib.sha256(z.read('shapes.json')).hexdigest()==(
            '36f61e268edaaef54284af4b7504909ae9203d1e62dec7e498fd5405e879369e')
        assert len(z.read('tiles.csv').splitlines())==23
        assert b'OpenStreetMap' in z.read('attribution.txt')
    with np.load(path/'cove.npz',allow_pickle=False) as f:
        data=dict(f)
    v,f,n,m,ids=(data[k] for k in ('v','f','n','m','id'))
    assert v.dtype==n.dtype==np.float32 and f.dtype==np.int32
    assert np.isfinite(v).all() and np.isfinite(n).all()
    assert np.allclose(np.linalg.norm(n,axis=1),1.,atol=.0002)
    assert v.shape==(len(v),3) and f.shape==n.shape==(len(m),3)
    assert f.min()==0 and f.max()==len(v)-1 and np.bincount(f.ravel()).min()>0
    assert np.isfinite(data['uv']).all() and data['uv'].shape==(len(v),2)
    assert data['rgb'].shape==(len(f),3) and data['rgb'].dtype==np.uint8
    for k,dtype in [('id','u2'),('m','u1'),('glow','u1')]:
        assert data[k].dtype==np.dtype(dtype) and data[k].shape==(len(f),)
    for lo in range(0,len(f),40000):
        faces=f[lo:lo+40000]
        a,b,c=v[faces].transpose(1,0,2)
        assert (np.sum(n[lo:lo+len(faces)]*np.cross(b-a,c-a),axis=1)>0).all()
    def part(code):
        points=v[np.unique(f[ids==code])]
        if not len(points):
            raise ValueError(f'Missing surface {code}')
        return points
    # Avoid extrusions where the previous pass exposed a floating roof.
    high=(v[:,0]>671)&(v[:,0]<686)&(v[:,1]>1374)&(v[:,1]<1405)&(v[:,2]>2.6)
    assert not high.any(), 'Inspect open water northeast of Ellis Island'
    for code in [25,26,27,28,101,106,109,112,801,802,803,804,805]:
        part(code)
    assert part(601)[:,1].min()>part(602)[:,1].max()
    assert part(605)[:,0].min()>part(602)[:,0].max()
    assert part(28)[:,2].max()>430
    # A ray straight through the selected pane must remain clear of trim.
    obj=part(606)-PANE
    assert np.max(np.abs(obj@NORMAL))<.33
    assert not ((np.abs(obj@RIGHT)<1.)&(np.abs(obj[:,2])<1.52)).any()
    print('Mesh checked',len(v),'vertices,',len(f),'triangles,',
          np.unique(ids[ids>=10000]).size,'western building parts')
    check()
    for frame in (1722,1723):
        assert np.max(np.abs(project(frame/24.,PANE)-.5))<.02
    if roundtrip:
        with np.load(roundtrip,allow_pickle=False) as second:
            assert sorted(second.files)==sorted(data)
            for k,original in data.items():
                assert np.array_equal(original,second[k]),k
        print('Second Blender evaluation matched every array')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('path',type=Path)
    cli.add_argument('--roundtrip',type=Path)
    cli.add_argument('--open',type=Path,help='Optional Blender source to evaluate with bpy')
    args=cli.parse_args()
    if args.open:
        reopen(args.open,args.roundtrip)
    report(args.path,args.roundtrip)
