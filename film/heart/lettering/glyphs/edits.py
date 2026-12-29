"""Carry local mesh edits from a copy of Letters.blend into a new NPZ pair.

This path preserves the triangular topology, font metrics, pen and bevel
recipe. Work in Edit Mode on an existing library mesh. To change an outline
source or topology, regenerate instead with construct.py and studio.py.
"""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
import sys

import bpy
import numpy as np


def require(ok,tag):
    if not ok:
        raise ValueError(tag)


def read(geo,pack,index):
    tag = geo.name
    v0,v1 = pack['first_v'][index:index+2]
    f0,f1 = pack['first_f'][index:index+2]
    require(len(geo.vertices)==v1-v0 and len(geo.polygons)==f1-f0 and
            len(geo.loops)==(f1-f0)*3,'Topology changed at '+tag)
    v = np.empty((v1-v0,3),'f4')
    f = np.empty((f1-f0,3),'i4')
    n = np.empty((f1-f0,3,3),'f4')
    kind = np.empty(f1-f0,'i4')
    geo.vertices.foreach_get('co',v.ravel())
    geo.loops.foreach_get('vertex_index',f.ravel())
    geo.corner_normals.foreach_get('vector',n.ravel())
    geo.attributes['surface_region'].data.foreach_get('value',kind)
    require(np.array_equal(f,pack['f'][f0:f1]-v0),'Connectivity changed at '+tag)
    require(np.array_equal(kind,pack['kind'][f0:f1]),'Surface regions changed at '+tag)
    require(abs(v[:,2].max())<1.e-6 and abs(v[:,2].min()+pack['depth'])<1.e-6,
            'Depth changed at '+tag)
    require(np.isfinite(v).all() and np.isfinite(n).all(),'Nonfinite values at '+tag)
    require(np.allclose(np.linalg.norm(n,axis=2),1.,atol=1.e-5),'Invalid normals at '+tag)
    triangle = v[f].astype('f8')
    cross = np.cross(triangle[:,1]-triangle[:,0],triangle[:,2]-triangle[:,0])
    area2 = np.linalg.norm(cross,axis=1)
    require(area2.min()>1.e-10,'Collapsed triangle at '+tag)
    orientation = ((cross/area2[:,None])[:,None,:]*n).sum(axis=-1)
    require(orientation.min()>.85, 'Normals disagree with edited geometry at '+tag)
    require(np.max(abs(triangle[kind==0,:,2]))<1.e-6,'Front moved in depth at '+tag)
    require(np.max(abs(triangle[kind==4,:,2]+pack['depth']))<1.e-6,'Rear moved in depth at '+tag)
    require(cross[kind==0,2].min()>0 and cross[kind==4,2].max()<0,'Face reversal at '+tag)
    require(len(np.unique(v,axis=0))==len(v),'Coincident vertices at '+tag)
    originals = pack['n'][f0:f1]
    if (np.array_equal(v,pack['v'][v0:v1])
            and np.min(np.sum(n*originals,axis=-1))>=.999999):
        return False
    pack['v'][v0:v1] = v
    pack['n'][f0:f1] = n
    pack['bounds'][index] = [*v[:,:2].min(axis=0),*v[:,:2].max(axis=0)]
    return True


def export(original,blend,output):
    require(not output.exists(),'Use a new directory')
    packs = {k:dict(np.load(original/(k+'.npz'),allow_pickle=False)) for k in ['main','italic']}
    pending = {(k,c) for k,p in packs.items() for c in p['chars'] if c!=' '}
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()),use_scripts=False)
    scene = bpy.data.scenes['02   The alphabet']
    changed = []
    for ob in scene.objects:
        if ob.type!='MESH' or not ob.data.get('glyph_key'):
            continue
        require(not ob.modifiers and ob.data.shape_keys is None,'Mesh edits only at '+ob.name)
        key,ch = ob.data['glyph_key'],ob.data['character']
        require((key,ch) in pending,'Unrecognized or duplicate mesh at '+ob.name)
        pending.remove((key,ch))
        pack = packs[key]
        index = list(pack['chars']).index(ch)
        if read(ob.data,pack,index):
            changed.append(f'{key} U+{ord(ch):04X}')
    require(not pending,'Library has missing characters')
    output.mkdir(parents=True)
    for key,pack in packs.items():
        path = output/(key+'.npz')
        with path.open('xb') as target:
            np.savez_compressed(target,**pack)
        with np.load(path,allow_pickle=False) as fresh:
            require(all(np.array_equal(fresh[k],v) for k,v in pack.items()),'Write mismatch')
    print(f'Changed {len(changed)} glyphs',*sorted(changed))


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('original',type=Path)
    cli.add_argument('blend',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    export(args.original,args.blend,args.output)
