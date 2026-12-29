"""Compact indexed triangle output with flat normals and continuous elevation UVs."""
import numpy as np
import shapely as sh

LAND,ASPHALT,QUAY,STONE,STEEL,GLASS,PANE,BRICK,MASONRY,ROOF,TREE,LAMP,BEACON,ACCENT=range(14)
GRADE=3.
TAU=2*np.pi


def color(c):
    return np.asarray(np.clip(np.round(c),0,255),'u1')


def normal(q):
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1.e-13)


def triangulate(p):
    """Return counterclockwise top faces for arbitrary polygons with holes."""
    if not p.is_valid:
        p=sh.make_valid(p)
    if p.is_empty or p.area<.01:
        return np.empty((0,3,2))
    t=sh.constrained_delaunay_triangles(p)
    faces=sh.get_coordinates(t).reshape(-1,4,2)[:,:3]
    a,b,c=faces.transpose(1,0,2)
    neg=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])<(c[:,0]-a[:,0])*(b[:,1]-a[:,1])
    faces[neg]=faces[neg,::-1]
    return faces


def level(xy,z):
    q=np.empty((*xy.shape[:-1],3),np.float32)
    q[...,:2]=xy
    q[...,2]=z
    return q


def tris(quad):
    return np.asarray(quad).reshape(-1,4,3)[:,[0,1,2,0,2,3]].reshape(-1,3,3)


def walls(ring,z0,z1):
    ring=np.asarray(ring)
    bottom,top=level(ring,z0),level(ring,z1)
    return tris(np.stack([bottom[:-1],bottom[1:],top[1:],top[:-1]],axis=1))


def facade(p,centre,width,height,base=GRADE):
    # Quantizing the tangent to a quarter degree keeps narrow facets and
    # adjacent triangles on a wall in the same bay grid, even on the tapers.
    axis=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    a=np.round(np.arctan2(axis[:,0],-axis[:,1])*(720/np.pi))*(np.pi/720)
    u=((p[:,:,0]-centre[0])*np.cos(a)[:,None]+
       (p[:,:,1]-centre[1])*np.sin(a)[:,None])/width
    return np.stack([u,(p[:,:,2]-base)/height],axis=-1)


class Mesh:
    def __init__(self):
        self.queue=[]
        self.parts=[]
        self.queued=0
        self.total=0

    def add(self,p,m,rgb,k=0,glow=0,uv=None):
        p=np.asarray(p,dtype='f4').reshape(-1,3,3)
        count=len(p)
        if not count:
            return
        # Most stock details have solid colors. Reuse one broadcast row for
        # the primitive before joining and indexing the current batch.
        self.queue.append((p,np.broadcast_to(np.asarray(m,'u1'),(count,)),
                          np.broadcast_to(color(rgb),(count,3)),
                          np.broadcast_to(np.asarray(k,'u2'),(count,)),
                          np.broadcast_to(np.asarray(glow,'u1'),(count,)),
                          np.zeros((count,3,2),'f4')if uv is None else np.asarray(uv,'f4')))
        self.queued+=count
        if self.queued>48000 or len(self.queue)>3200:
            self.flush()

    def flush(self):
        if not self.queue:
            return
        p,m,rgb,k,glow,uv=(np.concatenate(values)for values in zip(*self.queue))
        self.queue.clear()
        self.queued=0
        n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        length=np.linalg.norm(n,axis=1)
        good=length>1.e-7
        n=n[good]/length[good,None]
        # Only exact matches are welded. A shared corner with two different
        # tangents must keep both UV pairs so the windows do not shear.
        v=np.concatenate([p[good],uv[good]],axis=2).reshape(-1,5)
        raw=np.ascontiguousarray(v).view('V20').ravel()
        _,use,f=np.unique(raw,return_index=True,return_inverse=True)
        self.parts.append((v[use,:3],f.reshape(-1,3).astype('i4')+self.total,n,m[good],
                           rgb[good],k[good],v[use,3:],glow[good]))
        self.total+=len(use)

    def stats(self):
        self.flush()
        return self.total,sum(len(c[1])for c in self.parts)

    def save(self,target):
        self.flush()
        keys='v f n m rgb id uv glow'.split()
        fields={key:np.concatenate(rows)for key,rows in zip(keys,zip(*self.parts))}
        self.parts.clear()
        print('Material totals',np.bincount(fields['m']),flush=True)
        print('Local bounds',fields['v'].min(0),fields['v'].max(0),flush=True)
        assert np.all(np.isfinite(fields['v'])) and np.all(np.isfinite(fields['uv']))
        assert np.allclose(np.linalg.norm(fields['n'],axis=1),1.,atol=.0001)
        assert fields['f'].min()==0 and fields['f'].max()==len(fields['v'])-1
        tmp=target.with_suffix('.tmp.npz')
        np.savez_compressed(tmp,**fields)
        tmp.replace(target)

    def cap(self,p,z,m,rgb,k=0):
        self.add(level(triangulate(p),z),m,rgb,k)

    def block(self,p,z0,z1,m,rgb,k=0,glow=0,scale=None,top=(97,102,108)):
        p=sh.orient_polygons(p)
        rings=[np.asarray(p.exterior.coords)]+[np.asarray(g.coords)for g in p.interiors]
        q=np.concatenate([walls(r,z0,z1)for r in rings])
        uv=facade(q,p.centroid.coords[0],*scale) if scale is not None else None
        self.add(q,m,rgb,k,glow,uv)
        if top is not None:
            self.cap(p,z1,ROOF,top,k)

    def boxes(self,xy,z0,z1,w,d,angle,m,rgb,k=0,glow=0):
        xy=np.asarray(xy).reshape(-1,2)
        if not len(xy):
            return
        theta=np.asarray(angle)
        u=np.stack([np.cos(theta),np.sin(theta)],axis=-1)*np.asarray(w)[...,None]*.5
        v=np.stack([-np.sin(theta),np.cos(theta)],axis=-1)*np.asarray(d)[...,None]*.5
        ring=np.stack([xy-u-v,xy+u-v,xy+u+v,xy-u+v],axis=1)
        a=level(ring,np.asarray(z0)[...,None])
        b=level(ring,np.asarray(z1)[...,None])
        panels=np.concatenate([np.stack([a,np.roll(a,-1,axis=1),np.roll(b,-1,axis=1),b],axis=2),
                               b[:,None]],axis=1)
        def spread(x,vector=False):
            arr=np.asarray(x)
            return arr if arr.ndim<=int(vector) else np.repeat(arr,10,axis=0)
        self.add(tris(panels),spread(m),spread(rgb,True),spread(k),spread(glow))
