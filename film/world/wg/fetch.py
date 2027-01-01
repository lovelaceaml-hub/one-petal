"""Downloads the CC0 Poly Haven files this scene uses into film/assets and logs them in SOURCES.csv."""
import hashlib, json, os, sys, urllib.request, fcntl, io
from concurrent.futures import ThreadPoolExecutor
A = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets')); UA = {'User-Agent': 'asset-fetch/1.0'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
def log(rows):
    """rows: file, source page, license, credit line, download. The checksum of the file is worked out here."""
    f = open(A+'/SOURCES.csv', 'a+'); fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = f.read(); import csv
    if not t: f.write('file,source page,license,credit line,download,sha256\n')
    have = {r[0] for r in csv.reader(io.StringIO(t)) if r}; w = csv.writer(f, lineterminator='\n')
    for r in rows:
        if r[0] not in have: p = os.path.join(A, r[0]); w.writerow(list(r)+['']*(5-len(r))+[hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else ''])
    f.close()
def save(u, rel, page, lic='CC0', credit='Poly Haven'):
    p = os.path.join(A, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): b = get(u); open(p+'.part', 'wb').write(b); os.replace(p+'.part', p)
    log([(rel, page, lic, credit, u)]); return p
def texture(n, res='4k', maps=('Diffuse', 'Displacement')):
    d = json.loads(get('https://api.polyhaven.com/files/'+n)); out = []
    for m in maps:
        k = m if m in d else {'Diffuse': next((q for q in d if q.lower() in ('diffuse', 'diff', 'col', 'albedo')), next((q for q in d if 'diff' in q.lower() or 'col' in q.lower()), None)), 'Displacement': next((q for q in d if 'disp' in q.lower()), None)}.get(m)
        if not k: print(n, 'has no', m, list(d)); continue
        f = d[k][res]; e = 'jpg' if 'jpg' in f else 'png'; out.append(save(f[e]['url'], 'wall_giza/tex/%s_%s_%s.%s' % (n, m[:4].lower(), res, e), 'https://polyhaven.com/a/'+n))
    return out
def hdri(n, res): d = json.loads(get('https://api.polyhaven.com/files/'+n)); f = d['hdri'][res]; e = 'exr' if 'exr' in f else 'hdr'; return save(f[e]['url'], 'wall_giza/sky/%s_%s.%s' % (n, res, e), 'https://polyhaven.com/a/'+n)
if __name__ == '__main__':
    J = [(texture, x) for x in 'aerial_rocks_01 gravelly_sand rock_face_03 forest_leaves_03 marble_cliff_05 sandy_gravel aerial_beach_01 rock_boulder_dry'.split()]+[(lambda n: hdri(n, '8k'), x) for x in ('kloofendal_43d_clear_puresky', 'qwantani_afternoon_puresky')]
    def run(j):
        try: j[0](j[1]); return 'ok '+j[1]
        except Exception as e: return 'FAIL %s %r' % (j[1], e)
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(run, J): print(r, flush=True)
