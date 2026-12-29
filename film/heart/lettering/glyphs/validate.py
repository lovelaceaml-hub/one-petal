"""Reopen type meshes and compare their structure to the OFL source contours."""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json

import numpy as np
from shapely import Polygon, union_all

if __package__:
    from .outlines import FACES, snapshot
else:
    from outlines import FACES, snapshot


def need(result,message):
    if not result:
        raise ValueError(message)


def component_count(edges,size):
    parent = list(range(size))

    def root(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for a,b in edges.tolist():
        a,b = root(a),root(b)
        if a!=b:
            parent[b] = a
    return len({root(j) for j in range(size)})


def inspect(face,source,assets):
    path = assets/(face.key+'.npz')
    with np.load(path,allow_pickle=False) as data:
        pack = dict(data)
    v,f,n,k = (pack[key] for key in ('v','f','n','kind'))
    need(''.join(pack['chars']) == face.characters, 'Character set')
    need(str(pack['source_sha256'])==face.sha256, 'Font source digest')
    need(v.dtype=='f4' and f.dtype=='i4' and n.dtype=='f4' and k.dtype=='u1', 'Data types')
    need(n.shape==(len(f),3,3) and f.shape==(len(f),3) and k.shape==(len(f),),'Polygon arrays')
    need(v.shape[1:]==(3,) and np.isfinite(v).all() and np.isfinite(n).all(), 'Position or normal')
    need(np.max(np.abs(np.linalg.norm(n,axis=2)-1)) < 1.e-5,'Nonunit normal')
    need(abs(float(pack['depth'])-.047)<1.e-7,'Extrusion')
    for key,limit in [('first_v',len(v)),('first_f',len(f))]:
        ix = pack[key]
        need(ix[0]==0 and ix[-1]==limit and len(ix)==len(face.characters)+1
             and np.min(np.diff(ix))>=0, 'Offset table')
    contours,adv,kern = snapshot(source,face)
    need(np.allclose(adv,pack['advance'],rtol=0,atol=1.e-6),'Advance change')
    need(np.allclose(kern,pack['kern'],rtol=0,atol=1.e-6),'Kerning change')
    count = 0
    worst_dot,largest_error,min_twice_area = 1.,0.,1.
    pieces,holes = 0,0
    for j,(ch,contour) in enumerate(zip(face.characters,contours)):
        v0,v1 = pack['first_v'][j:j+2]
        f0,f1 = pack['first_f'][j:j+2]
        if ch==' ':
            need(v0==v1 and f0==f1 and adv[j]>0,'Space')
            continue
        code = f'{face.key} U+{ord(ch):04X}'
        q = f[f0:f1]-v0
        points = v[v0:v1].astype('f8')
        need(np.min(q)==0 and np.max(q)==len(points)-1,'Local index '+code)
        need(np.unique(points,axis=0).shape==points.shape,'Repeated position '+code)
        normals = n[f0:f1]
        zones = k[f0:f1]
        need(set(zones)=={0,1,2,3,4},'Surface tags '+code)
        geometry = points[q]
        need(np.max(points[:,2])==0. and abs(np.min(points[:,2])+.047)<1.e-7,'Depth '+code)
        need((geometry[zones==0,:,2]==0.).all() and (normals[zones==0,:,2]==1.).all(),'Front '+code)
        need((normals[zones==4,:,2]==-1.).all(),'Rear '+code)
        edge = np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]])
        pairs = np.sort(edge,axis=1)
        order = np.lexsort((pairs[:,1],pairs[:,0]))
        directed = edge[order]
        need(np.array_equal(directed[0::2],directed[1::2,::-1]),'Oriented edge '+code)
        unique = pairs[order][::2]
        need(not np.any(np.all(np.diff(unique,axis=0)==0,axis=1)),'Nonmanifold edge '+code)
        num,counters = map(int,pack['topology'][j])
        need(component_count(unique,len(points))==num,'Component count '+code)
        need(len(points)-len(unique)+len(q)==2*(num-counters),'Euler characteristic '+code)
        pieces += num
        holes += counters
        cross = np.cross(geometry[:,1]-geometry[:,0],geometry[:,2]-geometry[:,0])
        area2 = np.linalg.norm(cross,axis=1)
        need(area2.min()>1.e-10,'Degenerate face '+code)
        geometric = cross/area2[:,None]
        need(np.sum(cross*geometry[:,0])>0,'Negative winding '+code)
        alignment = (geometric[:,None,:]*normals).sum(axis=2)
        need(np.min(alignment)>.90,'Normal disagrees with triangle '+code)
        worst_dot = min(worst_dot,float(np.min(alignment)))
        min_twice_area = min(min_twice_area,float(area2.min()))
        # Reconstruct the silhouette by joining only the visible triangles.
        # This catches a counter that has been capped even on a closed solid.
        seen = union_all([Polygon(tri[:,:2]) for tri in geometry[zones<2]],grid_size=.000001)
        error = seen.symmetric_difference(contour).area/contour.area
        need(error<.00005,'Outline difference '+code)
        largest_error = max(largest_error,float(error))
        count += 1
    return dict(face=face.name,weight=face.weight,characters=count,
                spaces=1,components=pieces,counters=holes,vertices=len(v),triangles=len(f),
                nonzero_pairs=int(np.count_nonzero(pack['kern'])),
                worst_corner_dot=round(worst_dot,8),min_triangle_area=min_twice_area/2,
                largest_relative_silhouette_error=largest_error,sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('assets',type=Path)
    args = cli.parse_args()
    checks = [inspect(face,args.source,args.assets) for face in FACES]
    print(json.dumps(checks,indent=2))


if __name__=='__main__':
    main()
