"""Make a compact ledger from City and Cycles records, without private paths.

Run once while the measured background plates are still available. The file
is a set of observations, not a cloud bill. See the finishing notes for which
renders are retained and how repeated tests are distinguished from the print.
"""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from statistics import median

import cv2
import numpy as np

PORT=re.compile(r'^(\d+) 1920 (\d+) mean ([.\d]+) wall ([.\d]+)$',re.M)
LAKE=re.compile(r'^frame (\d+) time [.\d]+ mean ([.\d]+) seconds ([.\d]+) mean [.\d]+ MiB (\d+)$',re.M)
EXPOSED=re.compile(r'^Exposed (\d+) elapsed ([.\d]+)s CPU ([.\d]+)s peak ([.\d]+) MiB$',re.M)
SAMPLES=re.compile(r'^Frame (\d+) samples (\d+) visitor pixels and light change ',re.M)
KEYS=('set','frame','rate','method','spp','wall_s','process_s','peak_mib',
      'bytes','sha256','alpha_min','alpha_mean','alpha_max')
ROOT=Path(__file__).resolve().parents[3]


def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def plates(history,lake=False):
    readings={}
    for text in history:
        entries=LAKE.findall(text) if lake else PORT.findall(text)
        for row in entries:
            if lake:
                s,mean,wall,mem=row
                i=int(s)
                samples=(48 if i<1860 else 64) if i<1998 else ''
            else:
                s,quality,mean,wall=row
                i=int(s)
                samples=int(quality)
                require(samples==48,'Unexpected Hudson setting')
                mem=''
            require(float(wall)>0,('Frame duration',i))
            # Only an exposure that matches the deliverable is eligible.
            readings.setdefault(i,[]).append((float(mean),samples,float(wall),mem))
    return readings


def plate(where,i,meta,lake):
    path=where/f'{i:05d}.png'
    raw=path.read_bytes()
    img=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
    alpha=not lake and i>=1660
    require(img is not None and img.dtype=='uint8' and img.shape==(1080,1920,3+alpha),('Raster',i))
    avg=float(img.mean())
    precision=.051 if lake else .0051
    kept=[row for row in meta[i] if abs(row[0]-avg)<=precision]
    require(kept,('No matching log',i))
    _,samples,seconds,peak=kept[-1]
    a=['','','']
    if alpha:
        values=img[:,:,3]
        a=[int(values.min()),round(float(values.mean()),5),int(values.max())]
        require((i!=1660 or a[2]==0) and (i<1722 or a[0]==255),('Bad glass edge',i,a))
    method='aerial handle' if lake and i>=1998 else 'ray trace'
    return ['Boulevard' if lake else 'Harbor',i,24,method,samples,seconds,'',peak,len(raw),sha256(raw).hexdigest(),*a]


def motion(log,source):
    orders=dict((int(i),int(n)) for i,n in SAMPLES.findall(log))
    previous=(0,0,None)
    rows={}
    for clock,elapsed,cpu,mem in EXPOSED.findall(log):
        i=int(clock)
        samples=orders[i]
        require(samples==(16 if 3573<=i<3735 else 8 if 3552<=i<3784 else 6),('Samples',i))
        time,use=float(elapsed),float(cpu)
        if samples!=previous[2] or time<=previous[0] or use<=previous[1]:
            previous=(0,0,None)
        gap,process=round(time-previous[0],3),round(use-previous[1],3)
        previous=time,use,samples
        data=(source/f'd{i:04d}.npz').read_bytes()
        require(gap>0 and process>0 and len(data)>0,('Cycles record',i))
        rows[i]=['Arrivals',i,24,'moving difference',samples,gap,process,float(mem),
                 len(data),sha256(data).hexdigest(),'','','']
    return rows


def collect(opts):
    group=opts.section
    if group=='arrivals':
        require(len(opts.logs)==1,'Supply the combined production log')
        result=motion(opts.logs[0].read_text(),opts.source)
        first,stop=3535,3888
        take=result.__getitem__
    else:
        lake=group=='lake'
        first,stop=(1660,2004) if lake else (1296,1724)
        result=plates([log.read_text() for log in opts.logs],lake)
        take=lambda i:plate(opts.source,i,result,lake)
    if opts.test:
        require(not opts.output,'A sample cannot stand for a full record')
        ids=sorted(set(opts.test))
        require(all(first<=i<stop for i in ids),group)
    else:
        require(opts.output and not opts.output.exists() and not opts.output.resolve().is_relative_to(ROOT),
                'Choose a new private CSV')
        ids=list(range(first,stop))
        require(set(result)==set(ids),'Incomplete log')
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(KEYS)
    kept=set()
    times=[]
    levels=Counter()
    for i in ids:
        row=take(i)
        require(len(row)==len(KEYS) and row[9] not in kept,('Duplicate print',i))
        kept.add(row[9])
        writer.writerow(row)
        times.append(row[5])
        levels[row[4] or 'retained']+=1
    if not opts.test:
        with opts.output.open('x',newline='') as out:
            out.write(buf.getvalue())
    print(json.dumps(dict(group=group,probe=bool(opts.test),frames=len(kept),samples=dict(levels),
                          duration_median_s=round(median(times),3),duration_max_s=max(times),
                          sha256=sha256(buf.getvalue().encode()).hexdigest())),flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('section',choices=('harbor','lake','arrivals'))
    p.add_argument('source',type=Path)
    p.add_argument('logs',type=Path,nargs='+')
    p.add_argument('--test',nargs='+',type=int)
    p.add_argument('--output',type=Path)
    cv2.setNumThreads(1)
    collect(p.parse_args())
