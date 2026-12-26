"""Run beside walking.py with the original site data available.

The default check exercises the complete 3D figures at representative
instants. Add --all --parking parked.json to compare each visible frame
with the conservative 3D model bounds of every parked car.
"""
import argparse
from pathlib import Path
import json
import os
import numpy as np
import walking as w


def car_boxes(layout, site):
    models = np.load(site/'cars.npz')
    for x,y,theta,name,scale,_ in layout:
        ctr = np.array([x-w.ORG[0],y-w.ORG[1]])
        r = np.abs(models[name+'_v'].astype(float)/8000.).max(0)
        yield ctr, w.rz(theta)[:2,:2], r[:2]*scale


def hit(pts, box):
    """Signed clearance against the easiest separating plane."""
    x0,y0,x1,y1=box
    x,y=pts[:,0],pts[:,1]
    return np.maximum(np.maximum(x0-x,x-x1),np.maximum(y0-y,y-y1)).min()


def check(all_frames=False, parking=None):
    guests,tailors,faces,colors=w.actors()
    boxes=[]
    if parking is not None:
        # Independent of the daylight renderer, so the check needs no Blender.
        models=next((r/'vegas/data' for r in (Path(w.__file__).parent,*Path(w.__file__).parents)
                     if (r/'vegas/data/cars.npz').is_file()),None)
        if models is None:
            root=Path(os.environ.get('ONE_PETAL_ROOT',os.environ.get('F','.')))
            models=(root/'film' if (root/'film').is_dir() else root)/'vegas/data'
        boxes=list(car_boxes(json.loads(parking.read_text()),models))
    n=sum(len(m.xyz) for m in tailors)
    assert faces.shape==colors.shape and faces.shape[1]==3
    assert faces.dtype==np.int32 and colors.dtype==np.float32
    assert np.min(faces)==0 and np.max(faces)==n-1
    assert np.all(np.bincount(faces.ravel())>0)
    assert np.isfinite(colors).all() and colors.min()>=0. and colors.max()<1.5
    portal=entry=wheel=car=spacing=height=100.
    curb=100.
    through=set()
    peak_z=0.
    prev=None
    times=np.arange(241)/24. if all_frames else (0.,2.,4.375,5.,7.125,8.75,10.)
    for t in times:
        v,f,c=w.geometry(t)
        assert v.dtype==np.float32 and v.shape==(n,3)
        assert f is faces and c is colors
        assert np.isfinite(v).all()
        starts=np.cumsum([0]+[len(a.xyz) for a in tailors])
        positions=[]
        heads=[]
        for i,(r,m) in enumerate(zip(guests,tailors)):
            points=v[starts[i]:starts[i+1]]
            heads.append(float(points[:,2].max()))
            p=r.point(r.distance(r.phase(t)))[:2]
            positions.append(p)
            if p[0]*r.side<2.70 and p[1]>-1.10:
                through.add(i)
            for xy,rot,ext in boxes:
                if max(abs(p-xy))<4.2:
                    sep=(abs((points[:,:2]-xy)@rot)-ext).max(1)
                    car=min(car,sep.min())
            if -3.75<p[1]<1.4:
                u=points.copy()
                u[:,0]=abs(u[:,0])
                # Inner pilaster and outer column, whose east edge differs.
                entry=min(entry,hit(u,(2.78,-2.603,3.668,-1.735)),
                          hit(u,(6.372 if r.side>0 else 7.032,-2.585,7.90,-1.70)))
                for area in [(2.60,-.27,2.70,.19),(2.60,-1.735,2.70,-1.185),
                             (2.04,.18,2.62,.36),(0.,-2.715,2.78,-2.425)]:
                    portal=min(portal,hit(u,area))
                height=min(height,2.245-points[:,2].max())
                for x in [-11.05,-8.1,-2.42,.03,2.48,7.45,11.55,16.]:
                    if abs(p[0]-x)>2:continue
                    shoe=points[points[:,2]<.215]
                    if not len(shoe):continue
                    y=-3.13 if abs(x)<3 else -3.36
                    wheel=min(wheel,hit(shoe,(x-.92,y-.099,x+.92,y+.099)))
                if -3.5<p[1]<-2.1:
                    depth=-u[:,1]-np.interp(u[:,0],[3.7,4.6,6.3,7.6],[2.80,2.86,2.95,2.985])
                    top=.165-.0025*points[:,0]-.012*np.minimum(1.,-u[:,1]/2.8)
                    curb=min(curb,np.maximum(depth,u[:,2]-top).min())
        x=np.array(positions)
        spacing=min(spacing,(np.linalg.norm(x[:,None]-x[None,:],axis=2)+np.eye(len(x))*100.).min())
        if prev is not None:peak_z=max(peak_z,float(np.abs(np.array(heads)-prev).max()))
        prev=np.array(heads)
    print(f'{len(times)} samples, {len(guests)} walkers, {len(through)} crossed, {n} vertices, {len(faces)} triangles')
    print(f'Minimum clearance in metres. Bodies {spacing:.3f}, portals {portal:.3f}, columns {entry:.3f}, wheel blocks {wheel:.3f}, curb {curb:.3f}, headroom {height:.3f}')
    if boxes:print(f'{len(boxes)} parked vehicles, minimum conservative clearance {car:.3f} m')
    if all_frames:print(f'Largest vertical motion of a crown {peak_z:.4f} m per frame')
    assert len(through)>=5 and spacing>.80 and portal>.025
    assert min(entry,wheel,car,height)>.035 and curb>-.009
    if all_frames:assert peak_z<.030


if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--all',action='store_true')
    a.add_argument('--parking',type=Path)
    opts=a.parse_args()
    check(opts.all,opts.parking)
