"""Export the original dry and open forms of the flight petal from Blender.

Run this step on its own, outside the compositor, to use the original
bloom module names. The petal uses the same tissue maps as the closing shot.
"""
import os,sys
from pathlib import Path
import numpy as np
from heart.fall.bake import channels
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'bloom'),str(ROOT)]
import bpy,flight
from heart.fall.model import get

OUT=Path(os.environ['ONE_PETAL_WORK'])/'flight'

def export(n=192):
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    petal=flight.build(bpy.context.scene.collection,
        [bpy.data.materials.new('tissue'),bpy.data.materials.new('margin')],n)
    cube=petal.data
    mesh=cube.loop_triangles
    faces=get(mesh,'vertices','i4',3)
    kind=get(mesh,'material_index','i4').ravel()*24
    vertex=get(cube.vertices,'co',n=3)*1000.
    normals=get(cube.vertices,'normal',n=3)
    loops=get(cube.loops,'vertex_index','i4').ravel()
    lookup=np.zeros(len(vertex),np.int32)
    lookup[loops]=np.arange(len(loops))
    uv=np.hstack([get(cube.uv_layers[q].uv,'vector',n=2)[lookup] for q in ('flat','fan')])
    tissue=get(cube.attributes['tis'].data,'color',n=4)
    mat=np.zeros(len(vertex),'i4')
    for k in range(3):mat[faces[:,k]]=kind
    a,b=flight.forms(n)
    assert np.max(abs(a['V']-vertex))<.001
    ink=channels(dict(xyz=vertex,n=normals,uv=uv,tis=tissue,mat=mat))
    reference=a['V']*.58+b['V']*.42
    used=np.unique(faces)
    ji=np.zeros(len(vertex),np.int32)
    ji[used]=np.arange(len(used),dtype='i4')
    lay=np.c_[ink[:,6:12],ink[:,14],ink[:,15],tissue[:,0],tissue[:,1],mat*.04]
    out=OUT/'hero.npz'
    np.savez(out,xyz=reference[used],f=ji[faces],surface=np.float32(lay[used]),
        n=n,raw=used)
    print('Blender',bpy.app.version_string,'petal',n,len(used),len(faces),out.stat().st_size,flush=True)
if __name__=='__main__':export()
