"""World section, 22.1 to 34.1 s: Great Wall, pyramids, Eiffel Tower, ocean, Grand Canyon, dark plateau, on one stand-in globe.
render.py --start F0 --end F1 --step K --size 640x360 --out DIR [--quality draft|final]   (global 24 fps frame numbers, end exclusive)
Two path traced scenes: wg/film.py up to frame 671 (Great Wall and Giza), pc/film.py from 672 on (Paris to the plateau). The seam is inside a cloud: frame 672 is the plain colour WHITE of both look.py files.
pc runs in a process of its own, because its modules share names with those of wg."""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SEAM = 672
ap = argparse.ArgumentParser(); ap.add_argument('--start', type=int, required=True); ap.add_argument('--end', type=int, required=True); ap.add_argument('--step', type=int, default=1); ap.add_argument('--size', default='640x360'); ap.add_argument('--out', required=True); ap.add_argument('--threads', type=int, default=0)
ap.add_argument('--quality', choices=('draft', 'final'), default='final'); ap.add_argument('--spp', type=int, default=0); ap.add_argument('--force', action='store_true'); ap.add_argument('--verbose', action='store_true')
ap.add_argument('--shutter', type=float, default=0, help='Great Wall and Giza: shutter angle in degrees for single stills; leave it out for film frames'); ap.add_argument('--bands', type=int, default=1, help='Great Wall and Giza: make each frame in this many strips'); ap.add_argument('--strip', type=int, default=None, help='make only this strip (0 is the top) and leave it in --keep'); ap.add_argument('--keep', default=None); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True); out = os.path.abspath(a.out); todo = [f for f in range(a.start, a.end, a.step) if a.force or not os.path.exists('%s/%05d.png' % (out, f))]
wall, paris = [f for f in todo if f < SEAM], [f for f in todo if f >= SEAM]; threads = a.threads or os.cpu_count()
if wall: sys.path.insert(0, os.path.join(HERE, 'wg')); import film; film.render(wall, *map(int, a.size.split('x')), out, a.quality, threads, a.spp, a.verbose, a.shutter, a.bands, a.strip, a.keep)
if paris: sys.exit(abs(subprocess.run([sys.executable, os.path.join(HERE, 'pc', 'film.py'), '--frames', ','.join(map(str, paris)), '--size', a.size, '--out', out, '--quality', a.quality, '--threads', str(threads), '--spp', str(a.spp)]+(['--verbose'] if a.verbose else [])).returncode))
