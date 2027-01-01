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
def bands(H, n, o=64):
    """Cuts a picture of H lines into n strips that overlap by o lines, so that a long frame can be made in shorter runs."""
    e = np.linspace(0, H, n+1).astype(int); return [(max(0, a-(o//2 if k else 0)), min(H, b+(o//2 if k < n-1 else 0))) for k, (a, b) in enumerate(zip(e[:-1], e[1:]))]
def join(P, B, H, W):
    """Puts the strips together with a soft change over the lines they share"""
    I = np.zeros((H, W, 3), np.float32); S = np.zeros((H, 1, 1), np.float32)
    for p, (a, b) in zip(P, B):
        y = np.arange(a, b); w = np.ones(b-a, np.float32)
        if a > 0: w = np.minimum(w, (y-a+1)/65.)
        if b < H: w = np.minimum(w, (b-y)/65.)
        w = w[:, None, None]; I[a:b] += p*w; S[a:b] += w
    return I/S
def render(frames, W, H, out, quality='final', threads=2, spp=0, verbose=False, shutter=0, nb=1, only=None, keep=None):
    """nb: number of strips a frame is made in. only: make just this strip and leave it in the folder keep; when all strips are there the picture is put together."""
    if shutter: os.environ['WG_SHUTTER'] = str(shutter)
    t0 = time.time(); q = dict(Q[quality]); q['spp'] = spp or q['spp']; todo = list(frames)
    if not todo: return
    s = ready(); tmp = tempfile.mkdtemp(prefix='wg_', dir=os.environ.get('WG_TMP') or None); F = []; B = bands(H, nb); J = [(f, k) for f in todo for k in range(nb) if only is None or k == only]
    try:
        for f, k in J: d = '%s/%d_%d' % (tmp, f, k); os.makedirs(d); F.append(look.frame_file(f, W, H, q['spp'], d+'/o.npy', d, crop=(0, B[k][0], W, B[k][1]) if nb > 1 else None, denoise=q['denoise'], adapt=q['adapt'], extra=look.extras(f/spec.FPS, d)))
        p = subprocess.Popen([look.BIN, s]+F, env=dict(os.environ, WG_THREADS=str(threads or 2)), stdout=None if verbose else subprocess.DEVNULL); S = {}
        for f, k in J:
            o = '%s/%d_%d/o.npy' % (tmp, f, k)
            while not os.path.exists(o):
                if p.poll() is not None and not os.path.exists(o): raise RuntimeError('tracer stopped with code %s at frame %d' % (p.returncode, f))
                time.sleep(.1)
            S[k] = np.load(o); shutil.rmtree('%s/%d_%d' % (tmp, f, k))
            if keep: np.save('%s/%05d_%d_%d_%d.npy' % (keep, f, W, nb, k), S[k]); n_ = ['%s/%05d_%d_%d_%d.npy' % (keep, f, W, nb, i) for i in range(nb)]; S = {i: np.load(q_) for i, q_ in enumerate(n_)} if all(map(os.path.exists, n_)) else S
            if len(S) == nb: t = f/spec.FPS; save(look.finish(join([S[i] for i in range(nb)], B, H, W) if nb > 1 else S[0], t, W, H), out, f); S = {}
        p.wait()
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print('done %d frames %.1f s' % (len(frames), time.time()-t0), flush=True)
