"""Photo scans to arrays for the tracer."""
from wgio import *
from PIL import Image
import glob
def tex(n, res='4k', size=None):
    """returns (colour path, height path) as uint8 npy"""
    o = []
    for m in ('diff', 'disp'):
        f = glob.glob(ASSETS+'/wall_giza/tex/%s_%s_%s.*' % (n, m, res)); c = CACHE+'/tex_%s_%s_%s.npy' % (n, m, res)
        if not f: raise SystemExit('The surface photo %s_%s_%s is missing in film/assets/wall_giza/tex. Its address belongs in tools/sources.csv; then run: python tools/data.py get world' % (n, m, res))
        if not os.path.exists(c):
            i = Image.open(f[0]); i = i.convert('RGB') if m == 'diff' else i.convert('L')
            if size: i = i.resize((size, size), Image.LANCZOS)
            np.save(c, np.asarray(i))
        o.append(c)
    return o
def add(S, name, n):
    a, b = tex(n); S.tex(name+'_c', a, 'srgb'); S.tex(name+'_h', b, 'lin'); return name
def mean(n):
    a = np.load(tex(n)[0]).reshape(-1, 3)[::97]/255.; a = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4); return a.mean(0)
def to(n, rgb):
    """tint that brings a scan to a wanted mean reflectance"""
    return ['%.4g' % v for v in np.asarray(rgb)/mean(n)]
