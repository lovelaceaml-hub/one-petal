"""Bounded silent backgrounds for Heart. Use only the prepared Paris scene."""
import argparse
from pathlib import Path
import hashlib
import os

import numpy as np
import kit, plan, check_frames
from crossing import prepare
from heart import measures, pathtrace

SIZE='1920x1080'
# Take the high-speed latticed arch at every frame. Keep even samples on
# the distant skyline and the outgoing bank. Each batch has a constant step.
def batches(start,end,step,workers):
    return [list(map(int,q)) for q in np.array_split(np.arange(start,end,step),workers)]

SLOTS=(batches(940,1078,2,16) + batches(1078,1127,1,17) + batches(1128,1180,2,7))

def code():
    files=(__file__,measures.__file__,pathtrace.__file__)
    payload=kit.key('world')+''.join(kit.sha(f) for f in files)
    return hashlib.sha256(payload.encode()).hexdigest()[:8]

def estimate():
    ids=[n for frames in SLOTS for n in frames]
    assert len(SLOTS)==40<=plan.MACHINES and all(2<=len(q)<=5 for q in SLOTS)
    assert ids==sorted(set(range(940,1180,2))|set(range(1079,1127,2)))
    for frames in SLOTS:
        assert len(kit.runs(frames))==1
    ts=plan.Times(SIZE,'final')
    source=np.array([24*measures.control('paris',n/24) for n in ids])
    seconds=ts.of('world',source).sum()+len(SLOTS)*ts.setup['world']
    hours=float(seconds)/3600.
    if hours>plan.SUPPORT_HOURS:
        raise ValueError('above the project limit')
    print('%d distinct views, %d workers, %.3f planned machine hours including setup' %
          (len(ids),len(SLOTS),hours))
    return hours

def store(ids,out):
    for i in ids:
        fault=check_frames.fault(str(out/('%05d.png'%i)),'world',i,SIZE)
        if fault:raise ValueError('%d %s'%(i,fault))
    key=code()
    target=kit.frame_store(SIZE,'final','world')
    for n in target.list():
        if (m:=kit.PIECE.fullmatch(n)) and m[1]=='seine' and m[2]==key and kit.frames_in(m)==ids:
            print('These views are already in the draft')
            return
    kit.store_frames(target,'seine',key,ids,str(out))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['plan','prepare','trace','store'])
    p.add_argument('--slot',type=int,choices=range(len(SLOTS)))
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    estimate()
    if a.action=='plan': print('Set',code())
    if a.action=='prepare':prepare()
    if a.action in ('trace','store'):
        if a.out is None or a.slot is None:p.error('supply both slot and out')
        ids=SLOTS[a.slot]
        if a.action=='trace':
            for key in ('GH_TOKEN','GITHUB_TOKEN'):os.environ.pop(key,None)
            pathtrace.trace('paris',ids,a.out,1920,56,4,156)
        else:store(ids,a.out)
