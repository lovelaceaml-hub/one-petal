"""Measure the accepted city plates, keeping simultaneous render clocks separate."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import re
from statistics import median

HUDSON = re.compile(r'^(\d+) 1920 (\d+) mean [\d.]+ wall ([\d.]+)$', re.M)
STRIP = re.compile(r'^frame (\d+) time [\d.]+ mean [\d.]+ seconds ([\d.]+) mean [\d.]+ MiB (\d+)$', re.M)
FIELDS = ['layer', 'frame', 'time_s', 'method', 'samples_per_pixel', 'wall_s', 'high_water_mib']


def read(harbor, boulevard):
    rows = []
    for i, samples, seconds in HUDSON.findall(harbor):
        if int(samples)!=32:
            raise ValueError('Wrong harbor quality')
        rows.append(('Hudson', int(i), round(int(i)/24, 6), 'render', int(samples), float(seconds), ''))
    for i, seconds, mib in STRIP.findall(boulevard):
        i = int(i)
        method, count = ('render', 32 if i<1860 else 40) if i<1998 else ('retained', '')
        rows.append(('Strip', i, round(i/24, 6), method, count, float(seconds), int(mib)))
    for layer, first, stop in [('Hudson',1464,1724),('Strip',1660,2004)]:
        part = [r for r in rows if r[0]==layer]
        if [r[1] for r in part] != list(range(first,stop)) or any(r[5]<=0 for r in part):
            raise ValueError('Incomplete, duplicate, invalid or unordered frame in '+layer)
    return rows


def group(rows):
    results = []
    for name, lo, hi in [('Hudson',1464,1724),('Strip',1660,1860),
                         ('Strip',1860,1998),('Strip',1998,2004)]:
        subset = [r for r in rows if r[0]==name and lo<=r[1]<hi]
        times = [row[5] for row in subset]
        results.append(dict(layer=name, first=lo, stop=hi, count=len(times), method=subset[0][3],
                            samples_per_pixel=subset[0][4] or None,
                            wall_s=round(sum(times),3), median_s=round(median(times),4),
                            longest_s=max(times), longest_frame=subset[times.index(max(times))][1]))
    return results


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('hudson',type=Path)
    cli.add_argument('strip',type=Path)
    cli.add_argument('out',type=Path)
    a=cli.parse_args()
    rows=read(a.hudson.read_text(),a.strip.read_text())
    with (a.out/'City frame times.csv').open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    print(json.dumps(group(rows),indent=2))
