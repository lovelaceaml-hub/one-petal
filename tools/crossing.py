"""Trace the retimed arch and ocean directly, retaining the existing sets and sky."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, tempfile
import numpy as np
import kit, plan, check_frames, data
from recut import timing
A,B=timing.CROSSING
SLOTS=40
SIZE='1920x1080'
def frames(slot):
    if not 0<=slot<SLOTS:raise ValueError(slot)
    return list(range(A+slot,B,SLOTS))

def code():
    return hashlib.sha256((kit.key('world')+kit.sha(__file__)+kit.sha(timing.__file__)).encode()).hexdigest()[:8]
def estimate():
    timing.validate()
    ts=plan.Times(SIZE,'final')
    ns=[n for slot in range(SLOTS) for n in frames(slot)]
    assert sorted(ns)==list(range(A,B)) and SLOTS<=plan.MACHINES
    source=np.array([timing.source(i) for i in sorted(ns)])
    seconds=ts.of('world',source).sum()+SLOTS*ts.setup['world']
    hours=float(seconds)/3600.
    if hours>plan.SUPPORT_HOURS:raise ValueError('above the project limit')
    print('%d distinct views, %d workers, %.3f planned machine hours including setup'%(len(ns),SLOTS,hours))

def prepare():
    """Only read the prepared Paris, water and canyon data and their libraries."""
    store=data.release()
    with tempfile.TemporaryDirectory() as tmp:
        q=json.loads(Path(store.get(data.list_name('world'),tmp)).read_text())
        parts=[p for p in q['parts'] if any(n.startswith(('film/world/pc/','film/world/ext/')) for n in p['files'])]
        if not parts:raise RuntimeError('camera data unavailable')
        for part in parts:
            if not all(n.startswith('film/world/') and '..' not in Path(n).parts for n in part['files']):
                raise RuntimeError('unexpected destination')
            if all(data.right(n,d) for n,d in part['files'].items()):continue
            f=store.get(part['name'],tmp)
            if kit.sha(f)!=part['sha256']:raise RuntimeError('bad archive')
            data.unpack(f,part,'world')
            if not all(data.right(n,d) for n,d in part['files'].items()):raise RuntimeError('bad set')
            os.remove(f)

def draw(ids,out,threads,w=1920,spp=None):
    if not ids or not all(A<=i<B for i in ids):raise ValueError('outside crossing')
    sys.path.insert(0,str(Path(kit.ROOT)/'film/world/pc'))
    import film as pc
    look=pc.look
    h=w*9//16
    # Leave the tower vertically true, carry a gentler bank across the water
    # and meet the same canyon camera once the view has left the second cloud.
    bank=look.P.bank
    def roll(t):
        return bank(t)*(1-.69*kit.spec.smooth(t,30.18,30.52)*(1-kit.spec.smooth(t,31.05,31.60)))
    look.P.bank=roll
    try:
        groups={}
        for i in ids:groups.setdefault(look.frame_of(timing.source(i)/24)[0],[]).append(i)
        pc.ready(groups)
        out=Path(out).resolve()
        out.mkdir(exist_ok=True,parents=True)
        for region,nums in groups.items():
            with tempfile.TemporaryDirectory() as temp:
                args=[]
                for i in nums:
                    d=temp+'/'+str(i)
                    os.mkdir(d)
                    t=timing.source(i)/24
                    args.append(look.frame_file(i,w,h,spp or (56 if region=='paris' else 40),
                        d+'/o.npy',d,denoise=.88,adapt=.010,bounces=4,
                        extra=look.extras(t,d),t=t,shutter=170*timing.slope(i)))
                subprocess.run([look.BIN,pc.CACHE+'/%s/scene.txt'%region,*args],check=True,
                    stdout=subprocess.DEVNULL,env=dict(kit.no_token(),WG_THREADS=str(threads)))
                for i in nums:
                    t=timing.source(i)/24
                    im=look.finish(np.load(temp+'/%d/o.npy'%i),t,w,h)
                    pc.save(look.veil(im,t),str(out),i)
    finally:look.P.bank=bank

def store(ids,out):
    target=kit.frame_store(SIZE,'final','world')
    key=code()
    known=target.list()
    if any(n.startswith('crossing.'+key+'.%05d-'%ids[0]) for n in known):
        print('Stored sample already present')
        return
    for i in ids:
        problem=check_frames.fault(str(out/('%05d.png'%i)),'world',i,SIZE)
        if problem:raise ValueError('%d %s'%(i,problem))
    kit.store_frames(target,'crossing',key,ids,str(out))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['plan','prepare','trace','store'])
    p.add_argument('--slot',type=int)
    p.add_argument('--out',type=Path)
    a=p.parse_args();estimate()
    if a.action=='prepare': prepare()
    if a.action=='trace': draw(frames(a.slot),a.out,4)
    if a.action=='store': store(frames(a.slot),a.out)
