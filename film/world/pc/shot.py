"""Test pictures: shot.py SCENE frame:spp:WxH or frame:spp:x0,y0,x1,y1 (crop of the 4K picture) ...   PC_OUT names the folder."""
from pcio import *
import look, shutil
from PIL import Image
OUT = os.environ.get('PC_OUT', CACHE+'/shots'); os.makedirs(OUT, exist_ok=True)
def main(name, args):
    J = {}
    for a in args:
        q, sp, c = a.split(':')[:3]; cr = None; w, h = 3840, 2160
        if 'x' in c: w, h = map(int, c.split('x'))
        else: cr = tuple(map(int, c.split(',')))
        d = CACHE+'/tmp_%d_%s' % (os.getpid(), a.replace(':', '_').replace(',', '_')); os.makedirs(d, exist_ok=True); fl = look.frame_file(int(q), w, h, int(sp), d+'/o.npy', d, crop=cr, extra=look.extras(int(q)/24, d) if hasattr(look, 'extras') else ''); J[a] = (d, fl, int(q)/24, w, h, cr)
    look.trace(CACHE+'/%s/scene.txt' % name, [j[1] for j in J.values()])
    for a, (d, _, t, w, h, c) in J.items(): p = OUT+'/%s_%s.png' % (name, a.replace(':', '_').replace(',', '_')); Image.fromarray(look.finish(np.load(d+'/o.npy'), t, w, h, *(c[:2] if c else (0, 0)))).save(p); print(p); shutil.rmtree(d)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])
