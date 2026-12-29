"""Extract measured per-frame work from accepted Morning exposures only."""

import csv
import json
import os
import re
import statistics as stat
import sys
from decimal import Decimal as N, ROUND_HALF_UP
from pathlib import Path
from heart.sunrise import density

if len(sys.argv) != 2 or not re.fullmatch('[0-9a-f]{40}', sys.argv[1]):
    raise SystemExit('Pass the exact source revision of the rendered set.')
revision = sys.argv[1]
w = Path(os.environ['W'])
out = Path(os.environ['TIME_RECORDS'])
out.mkdir(exist_ok=True, parents=True)
tmp = w / 'tmp'


def read(p):
    return json.loads(p.read_text())


marks = read(w / 'qa/all_motion.json')
obs = {}
for n in (16, 8, 6):
    logs = (tmp / f'members{n}.log').read_text()
    matches = re.findall(
        r'^Frame (\d+) samples (\d+) visitor pixels and light change \((\d+), ([0-9.]+)\)\s*Seconds ([0-9.]+)',
        logs,
        re.M,
    )
    for f, h, p, r, t in matches:
        i = int(f)
        assert 3535 <= i < 3888 and N(t) > 0 and int(h) == n == density(i) and i not in obs
        a = marks[i - 3535]
        assert i == a['frame'] and a['pixels'] == int(p) and abs(a['changed'] - float(r)) < 0.00010
        obs[i] = (n, N(t), p, r)
assert len(marks) == 353 and sorted(obs) == list(range(3535, 3888))
total = sum(a[1] for a in obs.values())


def fmt(n):
    return str(n.quantize(N('0.01'), rounding=ROUND_HALF_UP))


print('total', total)
for n in (6, 8, 16):
    t = [a[1] for a in obs.values() if a[0] == n]
    print(n, len(t), min(t), max(t), fmt(stat.median(t)), sum(t))
csvpath = out / 'One Petal - Exposure times.csv'
with csvpath.open('x', newline='') as f:
    rows = csv.writer(f)
    rows.writerow(
        [
            'film_frame_0',
            'timecode_24fps',
            'fitting_room_frame_1',
            'sample_count',
            'elapsed_seconds',
            'visitor_matte_pixels',
            'fraction_rgb_samples_changed_over_0.01',
            'asset_revision',
        ]
    )
    for i, (n, t, p, r) in sorted(obs.items()):
        rows.writerow(
            [
                i,
                '00:%02d:%02d:%02d' % (i // 1440, i // 24 % 60, i % 24),
                i - 3527,
                n,
                fmt(t),
                p,
                r,
                revision,
            ]
        )
log = list(csv.DictReader(csvpath.open()))
assert len(log) == 353 and sum(N(a['elapsed_seconds']) for a in log) == total
