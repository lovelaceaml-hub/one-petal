"""Downloads the Poly Haven scans (CC0) of this scene into film/assets/paris_canyon and turns them into arrays."""
import hashlib, io, json, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pcio import *
TEX = 'aerial_asphalt_01 asphalt_04 large_grey_tiles gravelly_sand aerial_grass_rock leafy_grass rock_face_03 cliff_side aerial_rocks_02 sandstone_cracks dirt_aerial_03 gravel_floor_02 aerial_ground_rock red_sand'.split()
SKIES = 'wasteland_clouds industrial_sunset_02 belfast_sunset'.split(); UA = {'User-Agent': 'asset-fetch/1.0'}
import csv
SHA = {r['file']: r['sha256'] for r in csv.DictReader(open(os.path.join(HERE, '../../../tools/sources.csv')))}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=170).read()
def one(j):
    kind, n = j
    try:
        d = json.loads(get('https://api.polyhaven.com/files/'+n+('_puresky' if kind == 'sky' else ''))); o = []
        if kind == 'sky': o.append((d['hdri']['8k']['exr'], 'sky/%s_puresky_8k.exr' % n))
        else:
            for m, k in (('diff', next(q for q in d if q.lower() in ('diffuse', 'diff', 'col', 'albedo') or 'diff' in q.lower() or 'col' in q.lower())), ('disp', next(q for q in d if 'disp' in q.lower()))): o.append((d[k]['2k']['jpg'], 'tex/%s_%s_2k.jpg' % (n, m)))
        r = []
        for f, p in o:
            q = os.path.join(ASSETS, p); os.makedirs(os.path.dirname(q), exist_ok=True)
            if not os.path.exists(q): b = get(f['url']); w = SHA.get('paris_canyon/'+p); assert w in (None, hashlib.sha256(b).hexdigest()), p+': wrong checksum'; open(q+'.part', 'wb').write(b); os.replace(q+'.part', q)
            r.append((p, f['url'], hashlib.sha256(open(q, 'rb').read()).hexdigest(), 'https://polyhaven.com/a/'+n+('_puresky' if kind == 'sky' else '')))
        return r
    except Exception as e: print('FAIL', n, repr(e)); return []
def tex(S, name, n):
    from PIL import Image
    for m, k in (('diff', 'c'), ('disp', 'h')):
        c = CACHE+'/tex_%s_%s.npy' % (n, m)
        if not os.path.exists(c): i = Image.open(ASSETS+'/tex/%s_%s_2k.jpg' % (n, m)); np.save(c, np.asarray(i.convert('RGB' if m == 'diff' else 'L')))
        S.tex(name+'_'+k, c, 'srgb' if k == 'c' else 'lin')
def mean(n): a = np.load(CACHE+'/tex_%s_diff.npy' % n).reshape(-1, 3)[::97]; return lin(a).mean(0)
def tint(n, rgb): return ['%.4g' % v for v in np.asarray(rgb)/mean(n)]
if __name__ == '__main__':
    with ThreadPoolExecutor(8) as ex: R_ = [q for r in ex.map(one, [('tex', n) for n in TEX]+[('sky', n) for n in SKIES]) for q in r]
    json.dump(R_, open(CACHE+'/assets.json', 'w')); print(len(R_), 'files')
