"""One Petal, Las Vegas part, 33.4 to 54.9 s.
python render.py --start F0 --end F1 --step K --size 3840x2160 --out DIR [--quality draft|final] [--threads N]
Frame numbers are global at 24 fps, F1 is exclusive. The flight over the valley comes from flight.py; from 41.5 s on the church part comes from hd/.
python render.py --prepare        paints the wear maps (needed once per checkout)"""
import warnings; warnings.simplefilter('ignore')
import argparse, os, subprocess, sys, time
if 'MALLOC_ARENA_MAX' not in os.environ: os.environ.update(MALLOC_ARENA_MAX='1', MALLOC_MMAP_THRESHOLD_='131072', MALLOC_TRIM_THRESHOLD_='131072'); os.execv(sys.executable, [sys.executable]+sys.argv)      # memory goes back to the machine as soon as it is free, half a gigabyte less at the peak
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, 'hd'))
import numpy as np
import spec
ap = argparse.ArgumentParser(); ap.add_argument('--start', type=int); ap.add_argument('--end', type=int); ap.add_argument('--step', type=int, default=1); ap.add_argument('--size', default='3840x2160'); ap.add_argument('--out', default='')
ap.add_argument('--quality', choices=('draft', 'final'), default='final'); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--spp', type=int, default=0); ap.add_argument('--force', action='store_true'); ap.add_argument('--prepare', action='store_true')
a = ap.parse_args(); NT = a.threads or os.cpu_count(); os.environ['NUMBA_NUM_THREADS'] = str(NT); W, H = map(int, a.size.split('x')); FPS = spec.FPS
J0, J1 = 996, 1004                                       # 41.5 to 41.8 s: the valley flight melts into the church part, same camera on both sides
def prepare(force=False):
    need = [n for n in ('asphalt_floor_height', 'plaster_drag', 'wall_map', 'tower_map', 'tower_smooth', 'lot_all', 'site_tone', 'blk_kind', 'blk_wide', 'pools_far') if not os.path.exists(os.path.join(HERE, 'hd', 'cache', n+'.png'))]
    if need or force: subprocess.check_call([sys.executable, os.path.join(HERE, 'hd', 'maps.py')]); subprocess.check_call([sys.executable, os.path.join(HERE, 'hd', 'site_.py')]); subprocess.check_call([sys.executable, os.path.join(HERE, 'hd', 'far.py')])
if a.prepare: prepare(True); sys.exit()
fr = spec.frames('vegas'); F0 = fr.start if a.start is None else max(a.start, fr.start); F1 = fr.stop if a.end is None else min(a.end, fr.stop); name = lambda d, f: os.path.join(d, '%05d.png' % f)
if a.out: os.makedirs(a.out, exist_ok=True)
todo = [f for f in range(F0, F1, a.step) if a.force or not os.path.exists(name(a.out, f))]
SPP = a.spp or dict(draft=10, final=72 if W < 2500 else 32)[a.quality]
fl = [f for f in todo if f < J1]; tmp = os.path.join(a.out, '.flight_%d' % os.getpid())
def run(fs, out):
    st = a.step if len(fs) > 1 else 1; q = [sys.executable, os.path.join(HERE, 'strip', 'strip.py'), '--start', str(fs[0]), '--end', str(fs[-1]+1), '--step', str(st), '--size', a.size, '--out', out, '--quality', a.quality, '--threads', str(NT)]; subprocess.check_call(q+(['--force'] if a.force else []))
if [f for f in fl if f < J0]: run([f for f in fl if f < J0], a.out)
mixf = [f for f in fl if f >= J0]
if mixf: run(mixf, tmp)
hd = [f for f in todo if f >= J0]
if hd:
    prepare(); import cv2, shutil, resource, scene as S; from shot import Shot, mode_of
    jobs = {m: [f for f in hd if mode_of(f) == m] for m in ('near', 'far')}
    for m, fs in jobs.items():
        if not fs: continue
        t0 = time.time(); sh = Shot(NT, m); print('scene %s built in %.1f s' % (m, time.time()-t0), flush=True)
        for f in fs:
            t1 = time.time(); c1 = time.process_time(); x = sh.frame(f, W, H, SPP)
            if f in mixf: o = cv2.imread(name(tmp, f))[..., ::-1].astype('f4')/255; k = float(spec.smooth(f, J0-1, J1)); x = np.sqrt(np.maximum(o*o*(1-k)+x*x*k, 0))
            S.save(name(a.out, f), x); print('frame %d %.1f s, processor %.1f s, peak %.2f GB' % (f, time.time()-t1, time.process_time()-c1, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6), flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
