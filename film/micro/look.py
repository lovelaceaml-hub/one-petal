#!/usr/bin/env python3
"""The checks this scene was judged with. Pictures it writes are for looking only: keep them outside the repository.
look.py still PICTURE OUT.png [x,y x,y]     the whole picture, and two parts of it at 100 percent (x,y: their upper left corners)
look.py strip DIR OUT.png [COLUMNS]          all frames of a folder side by side, with their numbers
look.py motion DIR [--height NM]             frame to frame: change of the mean, and what is left after the known zoom and turn are taken out.
                                             --height: height of the surface above the atom in nm, 900 for frames 137 to 170. In a deep scene the rest is parallax and says little: look at the strip
look.py join DIR BLOSSOM_DIR                 mean color and contrast of both sides, for every frame that is in both folders"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec
rd = lambda f: Image.open(f).convert('RGB'); num = lambda f: int(os.path.basename(f)[:5])


def still(src, out, *at):
    m = rd(src); w, h = m.size; at = [tuple(map(int, a.split(','))) for a in at] or [((w - 940) // 2, (h - 530) // 2), (w // 12, h // 12)]
    S = Image.new('RGB', (1900, 1610)); S.paste(m.resize((1900, round(1900 * h / w)), Image.LANCZOS), (0, 0)); [S.paste(m.crop((x, y, x + 940, y + 530)), (i * 960, 1080)) for i, (x, y) in enumerate(at[:2])]; S.save(out)


def strip(d, out, cols='5'):
    f, c = sorted(glob.glob(d + '/*.png')), int(cols); w = 1900 // c; h = w * 9 // 16; S = Image.new('RGB', (c * w, -(-len(f) // c) * h)); D = ImageDraw.Draw(S)
    for i, x in enumerate(f): S.paste(rd(x).resize((w - 4, h - 4), Image.LANCZOS), (i % c * w, i // c * h)); D.text((i % c * w + 4, i // c * h + 2), '%d' % num(x), fill=(255, 255, 0))
    S.save(out)


def motion(d, *o):
    from scipy.ndimage import gaussian_filter, map_coordinates
    z0 = float(o[1]) if o else 0.; T = np.tan(np.radians(25.)); wide = lambda n: float(spec.W_small(n / spec.FPS)) * 1e9 - 2 * T * z0; roll = lambda n: np.pi / 2 * float(spec.smooth(n / spec.FPS, 3.75, 7.5)); p = None
    for x in sorted(glob.glob(d + '/*.png')):
        n, a = num(x), np.asarray(rd(x), float); g, m = a.mean(2), a.mean((0, 1))
        if p is not None and n == pn + 1:
            h, w = g.shape; y, X = np.mgrid[0:h, 0:w]; X, Y = X - w / 2 + .5, h / 2 - .5 - y; k, t = wide(n) / wide(pn), roll(n) - roll(pn); X2, Y2 = (X * np.cos(t) + Y * np.sin(t)) * k, (Y * np.cos(t) - X * np.sin(t)) * k
            ok = (abs(X2) < w / 2 - 2) & (abs(Y2) < h / 2 - 2); e = gaussian_filter(g - map_coordinates(p, [h / 2 - .5 - Y2, X2 + w / 2 - .5], order=1, mode='nearest'), 1)
            print('%d mean %s step %+.1f%% left over %.1f of contrast %.1f' % (n, m.round(), 100 * (m.mean() / pm - 1), np.sqrt((e[ok] ** 2).mean()), g.std()))
        p, pn, pm = g, n, m.mean()


def join(a, b):
    for x in sorted(glob.glob(a + '/*.png')):
        y = os.path.join(b, os.path.basename(x))
        if os.path.exists(y): A, B = (np.asarray(rd(q).resize((960, 540), Image.LANCZOS), float) for q in (x, y)); print('%d difference of the mean %s, contrast %s and %s' % (num(x), (A.mean((0, 1)) - B.mean((0, 1))).round(1), A.std((0, 1)).round(1), B.std((0, 1)).round(1)))


if __name__ == '__main__':
    f = dict(still=still, strip=strip, motion=motion, join=join).get(sys.argv[1] if len(sys.argv) > 1 else '')
    if not f or len(sys.argv) < 4 - (sys.argv[1] == 'motion'): sys.exit(__doc__)
    f(*sys.argv[2:])
