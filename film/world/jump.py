"""Frame to frame check: mean brightness, mean absolute change, flags for black frames and sudden steps. jump.py DIR F0 F1"""
import sys, os, numpy as np
from PIL import Image
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); p = None; L = []
for f in range(a, b):
    q = '%s/%05d.png' % (d, f)
    if not os.path.exists(q): p = None; continue
    I = np.asarray(Image.open(q).resize((160, 90), Image.BOX), float); m = I.mean(); L.append((f, m, np.abs(I-p[0]).mean() if p else 0, m-p[1] if p else 0)); p = (I, m)
for f, m, k, dm in L: print('%d %.2f mean %5.1f change %5.1f dmean %+5.1f %s' % (f, f/24, m, k, dm, '***' if k > 28 or abs(dm) > 14 else ''))
