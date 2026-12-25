"""One Petal, Las Vegas part, 33.4 to 54.9 s.
python render.py --start F0 --end F1 --step K --size 3840x2160 --out DIR [--quality draft|final] [--threads N]
Frame numbers are global at 24 fps, F1 is exclusive. The flight over the valley comes from flight.py; from 41.5 s on the church part comes from hd/.
python render.py --prepare        paints the wear maps (needed once per checkout)
python render.py --plates --size 3840x2160      makes the clean pictures for the still part, needed once per size, then every still frame takes seconds.
                                  Add --tile I/N to share the work: each machine makes its tiles in hd/cache/tiles, then one run without --tile joins them."""
import warnings; warnings.simplefilter('ignore')
import argparse, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, 'hd'))
import numpy as np
import spec
ap = argparse.ArgumentParser(); ap.add_argument('--start', type=int); ap.add_argument('--end', type=int); ap.add_argument('--step', type=int, default=1); ap.add_argument('--size', default='3840x2160'); ap.add_argument('--out', default='')
ap.add_argument('--quality', choices=('draft', 'final'), default='final'); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--spp', type=int, default=0); ap.add_argument('--force', action='store_true'); ap.add_argument('--prepare', action='store_true'); ap.add_argument('--plates', action='store_true'); ap.add_argument('--tile', default='')
a = ap.parse_args(); NT = a.threads or os.cpu_count(); os.environ['NUMBA_NUM_THREADS'] = str(NT); W, H = map(int, a.size.split('x')); FPS = spec.FPS
J0, J1 = 996, 1004                                       # 41.5 to 41.8 s: the valley flight melts into the church part, same camera on both sides
def prepare(force=False):
    need = [n for n in ('asphalt_floor_height', 'plaster_coarse', 'plaster_fine', 'wall_map', 'tower_map', 'tower_smooth', 'lot_tone', 'lot_crack', 'site_tone', 'site_kind', 'site_yel', 'pools_far') if not os.path.exists(os.path.join(HERE, 'hd', 'cache', n+'.png'))]
    if need or force: subprocess.check_call([sys.executable, os.path.join(HERE, 'hd', 'maps.py')]); subprocess.check_call([sys.executable, os.path.join(HERE, 'hd', 'site_.py')]); subprocess.check_call([sys.executable, os.path.join(HERE, 'hd', 'far.py')])
if a.prepare: prepare(True); sys.exit()
fr = spec.frames('vegas'); F0 = fr.start if a.start is None else max(a.start, fr.start); F1 = fr.stop if a.end is None else min(a.end, fr.stop); name = lambda d, f: os.path.join(d, '%05d.png' % f)
if a.out: os.makedirs(a.out, exist_ok=True)
todo = [] if a.plates and not a.out else [f for f in range(F0, F1, a.step) if a.force or not os.path.exists(name(a.out, f))]
SPP = a.spp or dict(draft=10, final=72 if W < 2500 else 32)[a.quality]; HSPP = a.spp or dict(draft=16, final=36)[a.quality]
fl = [f for f in todo if f < J1]; tmp = os.path.join(a.out, '.flight_%d' % os.getpid())
def run(fs, out):
    st = a.step if len(fs) > 1 else 1; q = [sys.executable, os.path.join(HERE, 'strip', 'strip.py'), '--start', str(fs[0]), '--end', str(fs[-1]+1), '--step', str(st), '--size', a.size, '--out', out, '--quality', a.quality, '--threads', str(NT)]; subprocess.check_call(q+(['--force'] if a.force else []))
if [f for f in fl if f < J0]: run([f for f in fl if f < J0], a.out)
mixf = [f for f in fl if f >= J0]
if mixf: run(mixf, tmp)
hd = [f for f in todo if f >= J0]
if hd or a.plates:
    prepare(); import cv2, shutil, resource, scene as S; from shot import Shot, mode_of
    jobs = {m: [f for f in hd if mode_of(f) == m] for m in ('still', 'near', 'far')}
    for m, fs in jobs.items():
        if not fs and not (m == 'still' and a.plates): continue
        t0 = time.time(); sh = Shot(NT, m); print('scene %s built in %.1f s' % (m, time.time()-t0), flush=True)
        if m == 'still' and a.plates:
            for n in sh.VIEWS:
                for l in ('sky', 'lamp'): sh.plate(n, W, HSPP, l, True if not a.tile else tuple(map(int, a.tile.split('/'))))
        for f in fs:
            t1 = time.time(); c1 = time.process_time(); x = sh.frame(f, W, H, HSPP if m == 'still' else SPP)
            if f in mixf: o = cv2.imread(name(tmp, f))[..., ::-1].astype('f4')/255; k = float(spec.smooth(f, J0-1, J1)); x = np.sqrt(np.maximum(o*o*(1-k)+x*x*k, 0))
            S.save(name(a.out, f), x); print('frame %d %.1f s, processor %.1f s, peak %.2f GB' % (f, time.time()-t1, time.process_time()-c1, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6), flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
