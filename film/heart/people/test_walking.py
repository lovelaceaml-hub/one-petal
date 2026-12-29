"""Checks for the fifteen seconds of arrivals.

Run with python -m heart.people.test_walking --all --parking PATH/parked.json
where cars.npz is beside parked.json. Only the static car bounds are needed.
Omit --all for a fast selection of times, including both planted holds.
"""
import argparse
from pathlib import Path
import json
import numpy as np
from . import walking as w


def car_boxes(layout, models):
    with np.load(models) as lib:
        extents = {}
        for x,y,theta,name,scale,_ in layout:
            if name not in extents:
                v = np.abs(lib[name+'_v'].astype(float)/8000.)
                extents[name] = v.max(0)[:2]
            ctr = np.array([x-w.ORG[0],y-w.ORG[1]])
            yield ctr,w.rz(theta)[:2,:2],extents[name]*scale


def hit(pts, box):
    """Signed clearance from the nearest separating plane of a rectangle."""
    x0,y0,x1,y1 = box
    x,y = pts[:,0],pts[:,1]
    return np.maximum(np.maximum(x0-x,x-x1),np.maximum(y0-y,y-y1)).min()


def check_footwork(routes):
    hold = 0
    samples = np.arange(361)/24.
    charts = []
    worst = 0.
    rates = []
    for r in routes:
        p = r.part
        phases = r.phase(samples)
        assert np.all(np.diff(phases)>=0)
        for side in (-1,1):
            key = p.lead if side>0 else 1-p.lead
            for j in range(-45,45):
                if j%2 != key:
                    continue
                mask = (phases>=j-.285)&(phases<=j+.158)
                if not mask.any():
                    continue
                feet = np.stack([r.foot(t,side)[0] for t in samples[mask]])
                target = r.contact(j)[0]+w.Z*w.HEEL*r.scale
                worst = max(worst,float(np.linalg.norm(feet-target,axis=1).max()))
            if p.hold:
                # Both feet stay in place while weight shifts over the hips.
                mask = (samples>p.cue+.02)&(samples<p.cue+p.hold-.02)
                v = np.stack([r.foot(t,side)[0] for t in samples[mask]])
                assert np.max(np.abs(v-v[0]))<.00001
        if p.hold:
            hold += 1
        charts.append((phases-p.lead)*np.pi)
        rates.append(1./p.beat)
    assert hold==2 and worst<.0001 and max(rates)-min(rates)>.4
    starts = [r.part.cue for r in routes if r.part.hold]
    assert abs(starts[0]-starts[1])>.8
    # A value near one throughout would indicate lockstep. Ignore the
    # portion after an actor is inside, where they cannot be seen.
    xy = np.stack([np.array([r.point(r.distance(r.phase(t))) for t in samples])
                   for r in routes])
    present = xy[:,:,1]<-.55
    coherence = np.abs(np.sum(np.exp(1j*np.stack(charts))*present,axis=0))/present.sum(0)
    assert np.mean(coherence)<.5
    print(f'Planted ankle drift {1000*worst:.4f} mm, {hold} holds, nominal step rates '
          f'{min(rates):.2f} to {max(rates):.2f} per second, mean phase agreement {np.mean(coherence):.3f}')


def check(all_frames=False, parking=None, models=None):
    guests,tailors,faces,colors = w.actors()
    boxes = []
    if parking is not None:
        models = models or parking.parent/'cars.npz'
        boxes = list(car_boxes(json.loads(parking.read_text()),models))
    n = sum(len(m.xyz) for m in tailors)
    starts = np.cumsum([0]+[len(a.xyz) for a in tailors])
    assert faces.shape==colors.shape and faces.shape[1]==3
    assert faces.dtype==np.int32 and colors.dtype==np.float32
    assert np.min(faces)==0 and np.max(faces)==n-1
    assert np.all(np.bincount(faces.ravel())>0)
    assert np.isfinite(colors).all() and colors.min()>=0. and colors.max()<1.5
    check_footwork(guests)
    portal = entry = wheel = car = spacing = height = curb = separate = 100.
    through = {}
    heads = []
    times = np.arange(361)/24. if all_frames else (0.,1.62,3.5,5.25,7.12,9.,12.29,13.5,14.66,15.)
    for t in times:
        v,f,c = w.geometry(t)
        assert v.dtype==np.float32 and v.shape==(n,3)
        assert f is faces and c is colors
        assert np.isfinite(v).all()
        parts = [v[starts[i]:starts[i+1]] for i in range(len(guests))]
        heads.append([float(u[:,2].max()) for u in parts])
        nearby = []
        for i,(r,points) in enumerate(zip(guests,parts)):
            p = r.sample(r.support,t)[:2]
            if p[0]*r.side<2.70 and p[1]>-1.10:
                through.setdefault(i,t)
            if p[1]>.45:
                continue
            for j,other in nearby:
                delta = p-other
                d = np.linalg.norm(delta)
                spacing = min(spacing,d)
                if d<1.4:
                    # A gap between the projections separates all triangles,
                    # including a carried bag or a fully extended hand.
                    axis = delta/d
                    gap = (points[:,:2]@axis).min()-(parts[j][:,:2]@axis).max()
                    separate = min(separate,gap)
            nearby.append((i,p))
            for xy,rot,ext in boxes:
                if max(abs(p-xy))<4.2:
                    sep = (abs((points[:,:2]-xy)@rot)-ext).max(1)
                    car = min(car,sep.min())
            if -3.75<p[1]:
                u = points.copy()
                u[:,0] = abs(u[:,0])
                entry = min(entry,hit(u,(2.78,-2.603,3.668,-1.735)),
                            hit(u,(6.372 if r.side>0 else 7.032,-2.585,7.90,-1.70)))
                for area in [(2.60,-.27,2.70,.19),(2.60,-1.735,2.70,-1.185),
                             (2.04,.18,2.62,.36),(0.,-2.715,2.78,-2.425)]:
                    portal = min(portal,hit(u,area))
                height = min(height,2.245-points[:,2].max())
                for x in [-11.05,-8.1,-2.42,.03,2.48,7.45,11.55,16.]:
                    if abs(p[0]-x)>2:
                        continue
                    shoe = points[points[:,2]<.215]
                    if not len(shoe):
                        continue
                    y = -3.13 if abs(x)<3 else -3.36
                    wheel = min(wheel,hit(shoe,(x-.92,y-.099,x+.92,y+.099)))
                if -3.5<p[1]<-2.1:
                    depth = -u[:,1]-np.interp(u[:,0],[3.7,4.6,6.3,7.6],[2.80,2.86,2.95,2.985])
                    top = .165-.0025*points[:,0]-.012*np.minimum(1.,-u[:,1]/2.8)
                    curb = min(curb,np.maximum(depth,u[:,2]-top).min())
    print(f'{len(times)} samples of {len(guests)} adults, {len(through)} crossed, '
          f'{n} vertices and {len(faces)} triangles')
    if all_frames:
        print('Door crossing seconds',', '.join(f'{t:.2f}' for t in sorted(through.values())))
    print(f'Minimum clearances in metres. Body centres {spacing:.3f}, full meshes {separate:.3f}, '
          f'portals {portal:.3f}, columns {entry:.3f}, wheel blocks {wheel:.3f}, '
          f'curb {curb:.3f}, headroom {height:.3f}')
    if boxes:
        print(f'{len(boxes)} parked vehicles, minimum conservative clearance {car:.3f} m')
    if all_frames:
        peak_z = np.abs(np.diff(np.array(heads),axis=0)).max()
        print(f'Largest vertical motion of a crown {peak_z:.4f} m per frame')
        assert peak_z<.027
    assert len(through)>=7 and spacing>.77 and portal>.025
    assert min(entry,wheel,car,height)>.035 and curb>-.009
    assert separate>.012


if __name__=='__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--all',action='store_true')
    a.add_argument('--parking',type=Path)
    a.add_argument('--models',type=Path)
    opts = a.parse_args()
    check(opts.all,opts.parking,opts.models)
