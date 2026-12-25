"""Frames 672 to 818 (28.0 to 34.1 s): Paris and the Eiffel Tower, the ocean at sunset, the Grand Canyon, the dark plateau. Started by ../render.py in its own process.
film.py --frames 690,706 --size 3840x2160 --out DIR --quality draft|final --threads N      First use fetches about 1 GB of CC0 scans and builds the scene files (about 3 minutes, 3 GB in cache/)."""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcio import *
import look, spec
from PIL import Image
Q = dict(draft=dict(spp=6, adapt=.03, denoise=1., bounces=3), final=dict(spp=40, adapt=.010, denoise=.88, bounces=4))
PARTS = dict(paris=['city0', 'city1', 'city2', 'city3', 'tower', 'land', 'trees'], west=['land', 'scrub', 'ocean'], sea=['ocean'])
def run(*c): subprocess.run([sys.executable]+[str(q) for q in c], check=True, cwd=HERE)
def libraries():
    """Embree and Open Image Denoise, the releases named in tools/sources.csv, when ../../../tools/data.py has not put them there"""
    import csv, tarfile, urllib.request
    root = os.path.abspath(os.path.join(HERE, '../../..')); have = {'embree': '../ext/embree/include', 'oidn': '../ext/oidn-2.3.3.x86_64.linux/include'}
    for r in csv.DictReader(open(os.path.join(root, 'tools/sources.csv'))):
        n = next((k for k in have if r['file'].startswith('programs/'+k)), None)
        if not n or os.path.isdir(os.path.join(HERE, have[n])): continue
        b = urllib.request.urlopen(urllib.request.Request(r['download'], headers={'User-Agent': 'asset-fetch/1.0'}), timeout=170).read()
        if hashlib.sha256(b).hexdigest() != r['sha256']: raise RuntimeError(r['file']+': wrong checksum')
        import io; d = os.path.join(root, r['unpack']); os.makedirs(d, exist_ok=True); tarfile.open(fileobj=io.BytesIO(b)).extractall(d, filter='data')
def mark(*names):
    """Fingerprint of the files a cached thing was made from: when one changes, it is built again"""
    h = hashlib.sha256()
    for n in names: h.update(open(os.path.join(HERE, n), 'rb').read())
    return h.hexdigest()
def fresh(f, *names): return os.path.exists(f) and open(f).read() == mark(*names)
WEST = ('canyon.py', 'plants.py', 'waves.py', 'gen.py', 'data/canyon.npz'); TRACER = ('pc.cpp', 'build.sh')
def ready(sets):
    libraries(); os.makedirs(CACHE, exist_ok=True)
    try: ok = subprocess.run([look.BIN], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 1
    except OSError: ok = False
    if not ok or not fresh(CACHE+'/tracer.mark', *TRACER): subprocess.run(['bash', os.path.join(HERE, 'build.sh')], check=True); open(CACHE+'/tracer.mark', 'w').write(mark(*TRACER))
    import get_tex; new = [s for s in sets if not os.path.exists(CACHE+'/%s/scene.txt' % s) or (s != 'paris' and not fresh(CACHE+'/west.mark', *WEST))]; skies = [n for n in get_tex.SKIES if not os.path.exists(CACHE+'/sky_%s.npz' % n)]      # the scans are needed only to make these
    if (new and not all(os.path.exists(ASSETS+'/tex/%s_%s_2k.jpg' % (n, m)) for n in get_tex.TEX for m in ('diff', 'disp'))) or not all(os.path.exists(ASSETS+'/sky/%s_puresky_8k.exr' % n) for n in skies): run('get_tex.py')
    for n in skies: look.sky(n)
    for s in new:
        if s != 'paris':
            if not (os.path.exists(CACHE+'/%s/scene.txt' % s) and fresh(CACHE+'/west.mark', *WEST)): run('canyon.py'); open(CACHE+'/west.mark', 'w').write(mark(*WEST))      # makes sea and west
        else:
            P = [subprocess.Popen([sys.executable, 'city.py', str(i), '4'], cwd=HERE) for i in range(4)]
            if any([p.wait() for p in P]): raise RuntimeError('the city could not be built')
            run('eiffel.py'); run('land.py')
    for f in glob.glob(CACHE+'/*/scene.txt'):                                                # the folder was moved or copied: correct the paths
        q = open(f).read(); w = re.sub(r'(?<!\S)/\S*/pc/cache/', lambda m: CACHE+'/', q)
        if w != q: open(f+'.%d' % os.getpid(), 'w').write(w); os.replace(f+'.%d' % os.getpid(), f)
def save(o, out, f): q = '%s/.%05d.tmp.png' % (out, f); Image.fromarray(o).save(q, compress_level=3); os.replace(q, '%s/%05d.png' % (out, f))
def render(frames, W, H, out, quality='final', threads=4, spp=0, verbose=False):
    t0 = time.time(); q = Q[quality]; os.makedirs(out, exist_ok=True); J = {}
    for f in frames:
        t = f/spec.FPS
        if t <= look.IN[0]: save(np.broadcast_to(np.array(look.WHITE, np.uint8), (H, W, 3)).copy(), out, f)
        else: J.setdefault(look.frame_of(t)[0], []).append(f)
    if J: ready(J)
    for s, F in J.items():
        tmp = tempfile.mkdtemp(prefix='pc_', dir=os.environ.get('PC_TMP') or None)
        try:
            L = []
            for f in F: d = '%s/%d' % (tmp, f); os.makedirs(d); L.append(look.frame_file(f, W, H, spp or int(q['spp']*(1.4 if quality == 'final' and s == 'paris' else 1)), d+'/o.npy', d, denoise=q['denoise'], adapt=q['adapt'], bounces=q['bounces'], extra=look.extras(f/spec.FPS, d)))
            p = subprocess.Popen([look.BIN, CACHE+'/%s/scene.txt' % s]+L, env=dict(os.environ, WG_THREADS=str(threads)), stdout=None if verbose else subprocess.DEVNULL)
            for f in F:
                o = '%s/%d/o.npy' % (tmp, f)
                while not os.path.exists(o):
                    if p.poll() is not None and not os.path.exists(o): raise RuntimeError('tracer stopped with code %s at frame %d' % (p.returncode, f))
                    time.sleep(.1)
                t = f/spec.FPS; save(look.veil(look.finish(np.load(o), t, W, H), t), out, f); shutil.rmtree('%s/%d' % (tmp, f))
            p.wait()
        finally: shutil.rmtree(tmp, ignore_errors=True)
    print('done %d frames %.1f s' % (len(frames), time.time()-t0), flush=True)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--prepare', action='store_true'); ap.add_argument('--frames'); ap.add_argument('--size', default='640x360'); ap.add_argument('--out'); ap.add_argument('--quality', default='final'); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--spp', type=int, default=0); ap.add_argument('--verbose', action='store_true'); a = ap.parse_args()
    if a.prepare: ready(list(PARTS)); sys.exit()
    render([int(f) for f in a.frames.split(',')], *map(int, a.size.split('x')), a.out, a.quality, a.threads or os.cpu_count(), a.spp, a.verbose)
