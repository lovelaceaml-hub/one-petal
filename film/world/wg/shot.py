"""Test pictures: shot.py SCENE frame:spp:full[@WxH] or frame:spp:x0,y0,x1,y1 (crop of the 4K picture) ...   Prints times, writes PNGs."""
import sys, os
from wgio import *
import look
from PIL import Image
OUT = os.environ.get('WG_OUT', '/tmp/wg_out')
def main(name, args):
    J = []; sc = CACHE+'/full/scene_%s.txt' % name
    for a in args:
        q, sp, c = a.split(':')[:3]; den = float(a.split(':')[3]) if a.count(':') > 2 else 1.; tag = '%s_%s' % (name, a.replace(':', '_').replace(',', '_').replace('@', '_')); d = CACHE+'/shots/%d_%s' % (os.getpid(), tag); os.makedirs(d, exist_ok=True); full = c.startswith('full'); w, h = (map(int, c.split('@')[1].split('x')) if '@' in c else (1280, 720)) if full else (map(int, c.split('@')[1].split('x')) if '@' in c else (3840, 2160)); cr = None if full else tuple(map(int, c.split('@')[0].split(','))); look.frame_file(int(q), w, h, int(sp), d+'/o.npy', d, crop=cr, denoise=den, extra=look.extras(int(q)/24, d)); J.append((d, int(q), w, h, cr, tag))
    look.trace(sc, [j[0]+'/frame.txt' for j in J])
    for d, q, w, h, c, tag in J: Image.fromarray(look.veil(look.finish(np.load(d+'/o.npy'), q/24, w, h, *(c[:2] if c else (0, 0))), q/24)).save(OUT+'/%s.png' % tag); print(OUT+'/%s.png' % tag)
    import shutil; [shutil.rmtree(j[0]) for j in J]
if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])
