"""Measure sole drift and height against the surveyed walk on all film frames."""
import argparse
import json
from pathlib import Path

import numpy as np

from recut.walking import L_THIGH, R_THIGH, level
from .arrivals import cast


def measure(route, clothing, index, times):
    transforms = np.stack([route.joints(t) for t in times])
    phase = route.phase(times)
    for sign, bone in ((1, R_THIGH+2), (-1, L_THIGH+2)):
        soles = np.flatnonzero((clothing.weights[:, bone] > .999) &
                               (clothing.xyz[:, 2] < .0001))
        if len(soles) <= 5:
            raise ValueError('No supported sole')
        base = np.c_[clothing.xyz[soles], np.ones(len(soles))]
        world = base @ transforms[:, bone]
        key = route.part.lead if sign > 0 else 1-route.part.lead
        intervals = [('step', (phase >= j-.285) & (phase <= j+.158))
                     for j in range(-47, 49) if j % 2 == key]
        if route.part.hold:
            cue = route.part.cue
            intervals.append(('pause', (times > cue+.02) &
                              (times < cue+route.part.hold-.02)))
        for code, which in intervals:
            samples = world[which]
            if not len(samples):
                continue
            drift = np.linalg.norm(samples-samples.mean(axis=0), axis=2).max()
            floor = min(p[2]-level(p[0], p[1]) for p in samples[0])
            frames = np.flatnonzero(which)+3528
            yield dict(index=index, side=sign, frames=len(samples),
                       sole_vertices=len(soles), start=int(frames[0]),
                       end=int(frames[-1]), code=code, drift_mm=1000*float(drift),
                       contact_mm=1000*float(floor))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--report', type=Path)
    args = cli.parse_args()
    times = np.arange(360)/24.
    rows = [row for i, (r, a) in enumerate(zip(*cast()[:2], strict=True))
            for row in measure(r, a, i, times)]
    steps = [r for r in rows if r['code'] == 'step' and r['frames'] >= 2]
    pauses = [r for r in rows if r['code'] == 'pause']
    if not steps or not pauses:
        raise ValueError('No measurable walking or pause intervals')
    peak = max(r['drift_mm'] for r in rows)
    heights = [r['contact_mm'] for r in rows]
    print('Steps measured over multiple frames', len(steps), 'paused feet', len(pauses))
    print('Maximum drift in mm', peak, 'sole plane range in mm', min(heights), max(heights))
    if args.report:
        args.report.write_text(json.dumps(rows, indent=2)+'\n')
    if not np.isfinite([peak, *heights]).all() or peak > .01:
        raise ValueError('Inspect supported shoes for sliding')


if __name__ == '__main__':
    main()
