"""Test actual deformed geometry and measured support for the directed cast."""
import argparse
import json
from pathlib import Path

import numpy as np

from heart.sunrise import HOME, check, inspect_motion, soles
from heart.west.ending import FixedLens
from .performance import cast, directed


def inspect():
    people, clothing = cast()[:2]
    times = np.arange(360)/24.
    rows = [row for i,(person,wardrobe) in enumerate(zip(people,clothing,strict=True))
            for row in soles.measure(person, wardrobe, i, times)]
    steps = [r for r in rows if r['code']=='step' and r['frames']>=2]
    pauses = [r for r in rows if r['code']=='pause']
    drift = max(r['drift_mm'] for r in rows)
    heights = [r['contact_mm'] for r in rows]
    report = {
        'footplants': len(steps),
        'planted_feet_on_holds': len(pauses),
        'peak_drift_mm': drift,
        'contact_range_mm': [min(heights), max(heights)],
    }
    assert len(steps)>210 and len(pauses)==4 and drift<=.01
    assert np.isfinite([drift,*heights]).all()
    assert min(heights)>-.03 and max(heights)<.3
    timeline = np.arange(-.5,15.5,1./120.)
    # A large instantaneous turn would signal a discontinuity in the gaze.
    glances = []
    for r in people:
        p = r.phase(timeline)
        assert np.all(np.diff(p)>=0.)
        angle = np.array([r.gaze(t,s,r.heading(s,.27))[0]
                          for t,s in zip(timeline,r.distance(p),strict=True)])
        speed = np.abs(np.diff(angle))*120.
        glances.append((r.index,float(np.max(speed)),float(timeline[np.argmax(speed)])))
    report['gaze_peak_rad_per_s'] = glances
    assert max(speed for _,speed,_ in glances)<4.1
    assert all(FixedLens.iris(t+147.) == 8.55 for t in times)
    print(json.dumps(report,indent=2),flush=True)
    return dict(summary=report,sole_samples=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path)
    p.add_argument('--motion',type=int,nargs=2,metavar=('START','STOP'),
                   help='Check a completed run of exposures, excluding STOP')
    opt = p.parse_args()
    if opt.report and opt.report.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
        p.error('Use a private report outside the checkout')
    if opt.motion:
        results = inspect_motion.inspect(HOME/'company',*opt.motion)
        print('Checked',len(results),'mattes and',len(results)-1,'pairs')
        for key in ('pixels','upper','lower','matte_change','mean_light_difference'):
            values = [r[key] for r in results if key in r]
            print(key,min(values),max(values))
    else:
        with directed():
            check.people(True)
            results = inspect()
    if opt.report:
        with opt.report.open('x') as f:
            json.dump(results,f,indent=2,allow_nan=False)


if __name__ == '__main__':
    main()
