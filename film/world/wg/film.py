"""Frames 530 to 671 (22.1 to 28.0 s): Great Wall, snow range, cloud sea, Giza. Used by ../render.py; keeps its frame numbers and file names.
Quality: draft (6 samples) or final (32 samples in detailed places, fewer in plain sky). First use builds the scene files (about 3 minutes, 0.5 GB in cache/)."""
import glob, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from wgio import *
import look, spec
from PIL import Image
Q = dict(draft=dict(spp=6, adapt=.03, denoise=1.), final=dict(spp=32, adapt=.010, denoise=.9))
END = 672                                                                 # first frame of the next scene
def ready():
    s = CACHE+'/full/scene_all.txt'
    if not os.path.exists(s):
        if not os.path.exists(CACHE+'/wall_land.npz'): subprocess.run([sys.executable, os.path.join(HERE, 'wall_terrain.py')], check=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'build_all.py'), 'land', 'wall', 'plants', 'giza'], check=True)
    if CACHE+'/' not in open(s).readline():                                                                              # the folder was moved or copied: correct the paths
        for f in glob.glob(CACHE+'/full/*.txt')+glob.glob(CACHE+'/clouds/*.txt'): q = open(f).read(); open(f, 'w').write(re.sub(r'(?<!\S)/\S*/wg/cache/', lambda m: CACHE+'/', q))
    try: ok = subprocess.run([look.BIN], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 1       # it only prints its usage
    except OSError: ok = False
    if not ok: subprocess.run(['bash', os.path.join(HERE, 'build.sh')], check=True)                                   # missing, or compiled for another processor
    return s
def save(o, out, f): q = '%s/.%05d.tmp.png' % (out, f); Image.fromarray(o).save(q, compress_level=3); os.replace(q, '%s/%05d.png' % (out, f))
def flat(c, W, H): return np.broadcast_to(np.array(c, np.uint8), (H, W, 3)).copy()
def render(frames, W, H, out, quality='final', threads=2, spp=0, verbose=False):
    t0 = time.time(); q = dict(Q[quality]); q['spp'] = spp or q['spp']; todo = []
    for f in frames:
        t = f/spec.FPS
        if t <= look.CLOUD_IN[0]: save(flat(spec.C['cloud'], W, H), out, f)
        elif t >= look.CLOUD_OUT[1]: save(flat(look.WHITE, W, H), out, f)
        else: todo.append(f)
    if not todo: return
    s = ready(); tmp = tempfile.mkdtemp(prefix='wg_', dir=os.environ.get('WG_TMP') or None); F = []
    try:
        for f in todo: d = '%s/%d' % (tmp, f); os.makedirs(d); F.append(look.frame_file(f, W, H, q['spp'], d+'/o.npy', d, denoise=q['denoise'], adapt=q['adapt'], extra=look.extras(f/spec.FPS, d)))
        p = subprocess.Popen([look.BIN, s]+F, env=dict(os.environ, WG_THREADS=str(threads or 2)), stdout=None if verbose else subprocess.DEVNULL)
        for f in todo:
            o = '%s/%d/o.npy' % (tmp, f)
            while not os.path.exists(o):
                if p.poll() is not None and not os.path.exists(o): raise RuntimeError('tracer stopped with code %s at frame %d' % (p.returncode, f))
                time.sleep(.1)
            if os.environ.get('WG_KEEP'): np.save('%s/%05d_%d.npy' % (os.environ['WG_KEEP'], f, W), np.load(o).astype(np.float16))          # scene light, for tests of the film response
            t = f/spec.FPS; save(look.veil(look.finish(np.load(o), t, W, H), t), out, f); shutil.rmtree('%s/%d' % (tmp, f))
        p.wait()
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print('done %d frames %.1f s' % (len(frames), time.time()-t0), flush=True)
