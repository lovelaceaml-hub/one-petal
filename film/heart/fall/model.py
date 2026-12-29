"""Export the exact Blender blossom, including all thirty-four stamens.

Use a separate process for this step. The original renderer imports its own
modules by their unqualified names. Keep the cache next to the private frames.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'bloom'), str(ROOT)]
import ending  # noqa: E402
import bpy  # noqa: E402


def get(seq, field, dtype='f4', n=1):
    data = np.empty((len(seq), n), dtype)
    seq.foreach_get(field, data.ravel())
    return data


def model(dst):
    a = SimpleNamespace(threads=1, quality='final', spp=1, shutter=0)
    scene = ending.Section(a, 1920, 1080, [1761])
    mesh = scene.fl.data
    points = get(mesh.vertices, 'co', n=3) * 1000  # the tracer works in mm
    triangles = get(mesh.loop_triangles, 'vertices', 'i4', 3)
    material = get(mesh.loop_triangles, 'material_index', 'i4').ravel()
    # The procedural mesh has separate vertex islands where normals change.
    # Keep the custom split normals at the turned edge of each petal intact.
    vertex = get(mesh.loops, 'vertex_index', 'i4').ravel()
    lu = np.full(len(points), -1, np.int32)
    lu[vertex] = np.arange(len(vertex), dtype='i4')
    normals = get(mesh.corner_normals, 'vector', n=3)[lu]
    uv = [get(mesh.uv_layers[layer].uv, 'vector', n=2)[lu] for layer in ('flat', 'fan')]
    tissue = get(mesh.attributes['tis'].data, 'color', n=4)
    k = np.zeros(len(points), np.int32)
    for d in range(3):
        k[triangles[:, d]] = material
    assert np.all(k[triangles] == material[:, None])
    xy = ConvexHull(points)
    silhouette = xy.vertices.astype('i4')
    p, sx, sy, width = scene.pose(1761 / 24)
    fields = dict(xyz=points, n=normals, uv=np.column_stack(uv), tis=tissue,
                  f=triangles, mat=k, hull=silhouette, rot=scene.M,
                  ref=[*np.array(p)*1000, sx, sy, width*1000],
                  light=scene.L*1000, cup=scene.C*1000, seed=ending.SEED)
    np.savez(dst / 'model.npz', **fields)
    np.savez(dst / 'pose.npz', v=points[silhouette], k=k[silhouette],
             M=scene.M, L=scene.L*1000, C=scene.C*1000)
    print('Blender', bpy.app.version_string, len(points), 'vertices,', len(triangles),
          'triangles,', len(silhouette), 'possible contacts', flush=True)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    model(args.out)
