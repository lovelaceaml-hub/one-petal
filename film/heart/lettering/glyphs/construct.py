"""Create triangulated, watertight characters with split corner normals.

Generation is deterministic and reads two specific OFL outlines. The outside
profile follows the font. Front and rear edges round inwards. Depth is
measured behind z=0. Blank space advances the pen but has no geometry.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from shapely import Polygon, constrained_delaunay_triangles, get_parts, get_coordinates

if __package__:
    from .outlines import FACES, snapshot
else:
    from outlines import FACES, snapshot

DEPTH = 0.047
RADIUS = 0.006
SECTIONS = 4
CREASE = 25.0


def unit(a):
    return a/np.linalg.norm(a,axis=-1,keepdims=True).clip(1e-30)


def support(ring, radius):
    """Apply an inward parallel offset and reject a folded or excessively long mitre."""
    edge = np.roll(ring,-1,axis=0)-ring
    right = unit(edge[:,[1,0]]*np.array([1,-1]))
    prev = np.roll(right,1,axis=0)
    cosine = (right*prev).sum(axis=1,keepdims=True)
    bisect = (right+prev)
    if cosine.min() <= -0.999:
        raise ValueError('Close-back edge')
    inner = -radius*bisect/(1+cosine)
    if np.linalg.norm(inner,axis=1).max()>5*radius:
        raise ValueError('Long mitre')
    inside = ring+inner
    projected = np.sum((np.roll(inside,-1,0)-inside)*edge,axis=1)/(edge*edge).sum(axis=1)
    if projected.min()<0.10:
        raise ValueError('Bevel folds at a counter')
    soft = cosine>=np.cos(np.deg2rad(CREASE))
    radial = unit(bisect)
    # Each edge has one outward normal at either end. Split the values
    # at tips and other hard changes of direction, keeping positions shared.
    low = np.where(soft,radial,right)
    high = np.where(np.roll(soft,-1,axis=0),np.roll(radial,-1,axis=0),right)
    return inner,low,high


def cap_indices(p, ids):
    triangles = constrained_delaunay_triangles(p)
    xy = get_coordinates(triangles).reshape(-1,4,2)[:,:3]
    tri = np.array([[ids[tuple(pt)] for pt in t] for t in xy],dtype='i4')
    ab = xy[:,1]-xy[:,0]
    ac = xy[:,2]-xy[:,0]
    area2 = ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
    if np.abs(area2).min() < 1.e-13 or abs(np.abs(area2).sum()/2 - p.area) > 2e-8:
        raise ValueError('Ill-conditioned cap triangulation')
    tri[area2<0] = tri[area2<0,::-1]
    return tri


def bands(radius, sections):
    theta = np.linspace(0,np.pi/2,sections+1)[:,None]
    sin = np.sin(theta)
    cos = np.cos(theta)
    cos[-1] = 0.
    offset = 1-sin
    depth = radius*(cos-1)
    planes = np.column_stack((offset,depth,sin,cos))
    back = planes[::-1].copy()
    back[:,1] = -DEPTH-back[:,1]
    back[:,3] *= -1
    return np.vstack([planes,back])


def surface(polygon, radius, sections=SECTIONS):
    """One connected piece, possibly with multiple holes."""
    rings = [np.array(r.coords[:-1]) for r in [polygon.exterior,*polygon.interiors]]
    verts,faces,normals,kinds,base = [],[],[],[],0
    inset = []
    bindings_top,bindings_bot = {},{}
    levels = bands(radius,sections)
    for ring in rings:
        inner,lo,hi = support(ring,radius)
        m = len(ring)
        idx = np.arange(m,dtype='i4')+base
        inc = np.roll(idx,-1)
        inset.append(ring+inner)
        bindings_top.update((tuple(pt),int(i)) for pt,i in zip(inset[-1],idx))
        bindings_bot.update((tuple(pt),int(i)+(len(levels)-1)*m) for pt,i in zip(inset[-1],idx))

        def normal(direction, lev):
            return np.column_stack((direction*lev[2],np.full(m,lev[3])))

        for j,level in enumerate(levels):
            coords = ring+inner*level[0]
            verts.append(np.column_stack((coords,np.full(m,level[1]))))
            if j == len(levels)-1:
                break
            a = idx + m*j
            b = inc + m*j
            start = normal(lo,level)
            finish = normal(hi,level)
            low = normal(lo,levels[j+1])
            high = normal(hi,levels[j+1])
            faces.extend([np.column_stack([a,a+m,b+m]),np.column_stack([a,b+m,b])])
            normals.extend([np.stack([start,low,high],axis=1),np.stack([start,high,finish],axis=1)])
            kinds.append(np.full(m*2,1 if j<sections else 2 if j==sections else 3,dtype='u1'))
        base += m*len(levels)
    cap = Polygon(inset[0],inset[1:])
    if not cap.is_valid or not polygon.buffer(0.000001).covers(cap):
        raise ValueError('Invalid cap shape')
    for back,lookup in enumerate((bindings_top,bindings_bot)):
        tri = cap_indices(cap,lookup)
        const = np.zeros((len(tri),3,3))
        const[:,:,2] = -1 if back else 1
        faces.append(tri[:,::-1] if back else tri)
        normals.append(const)
        kinds.append(np.full(len(tri),4 if back else 0,dtype='u1'))
    return np.vstack(verts),np.vstack(faces),np.vstack(normals),np.concatenate(kinds)


def build(source,face,sections):
    shapes,adv,kern = snapshot(source,face)
    v,f,n,kind = [],[],[],[]
    offset_v,offset_f = [0],[0]
    bounds,radii,topology = [],[],[]
    for i,(ch,shape) in enumerate(zip(face.characters,shapes)):
        radius = 0.00425 if (face.key,ch)==('italic','g') else RADIUS
        pieces = get_parts(shape)
        if len(pieces) == 0 and ch != ' ':
            raise ValueError(f'Missing outline U+{ord(ch):04X}')
        topology.append((len(pieces),sum(len(p.interiors) for p in pieces)))
        radii.append(radius)
        bounds.append(shape.bounds if not shape.is_empty else (0.,0.,0.,0.))
        nv,nf = offset_v[-1],offset_f[-1]
        for p in pieces:
            try:
                vert,tri,norm,surface_id = surface(p,radius,sections)
            except ValueError as err:
                raise ValueError(f'{face.key}, U+{ord(ch):04X}, {err}') from err
            v.append(vert)
            f.append(tri+nv)
            n.append(norm)
            kind.append(surface_id)
            nv += len(vert)
            nf += len(tri)
        offset_v.append(nv)
        offset_f.append(nf)
    return dict(v=np.vstack(v).astype('f4'),f=np.vstack(f).astype('i4'),n=np.vstack(n).astype('f4'),
                kind=np.concatenate(kind),first_v=np.array(offset_v,'i4'),first_f=np.array(offset_f,'i4'),
                chars=np.array(list(face.characters),'U1'),advance=adv.astype('f4'),kern=kern.astype('f4'),
                bounds=np.array(bounds,'f4'),radius=np.array(radii,'f4'),topology=np.array(topology,'i4'),
                font=np.array(face.name),weight=np.array(face.weight,'i4'),
                em=np.array(1000/face.cap,'f4'),depth=np.array(DEPTH,'f4'),
                bevel_sections=np.array(sections,'i4'),source_sha256=np.array(face.sha256))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--sections',type=int,default=SECTIONS,choices=range(1,7))
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for face in FACES:
        data = build(args.source,face,args.sections)
        path = args.output/(face.key+'.npz')
        with path.open('xb') as stream:
            np.savez_compressed(stream,**data)
        print(face.key,len(data['chars']),len(data['v']),len(data['f']),path.stat().st_size)


if __name__=='__main__':
    main()
