"""Downloads the CC0 Poly Haven files this scene uses into film/assets and logs them in SOURCES.csv."""
import json, os, sys, urllib.request, fcntl, io
from concurrent.futures import ThreadPoolExecutor
A = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets')); UA = {'User-Agent': 'asset-fetch/1.0'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
def log(rows):
    f = open(A+'/SOURCES.csv', 'a+'); fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = f.read()
    if not t: f.write('file,source page,license,credit line\n')
    for r in rows:
        if r[0]+',' not in t: f.write(','.join('"%s"' % c if ',' in c else c for c in r)+'\n')
    f.close()
def save(u, rel, page, lic='CC0', credit='Poly Haven'):
    p = os.path.join(A, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): b = get(u); open(p+'.part', 'wb').write(b); os.replace(p+'.part', p)
    log([(rel, page, lic, credit)]); return p
def texture(n, res='2k', maps=('Diffuse', 'Displacement')):
    d = json.loads(get('https://api.polyhaven.com/files/'+n)); out = []
    for m in maps:
        k = m if m in d else {'Diffuse': next((q for q in d if q.lower() in ('diffuse', 'diff', 'col', 'albedo')), next((q for q in d if 'diff' in q.lower() or 'col' in q.lower()), None)), 'Displacement': next((q for q in d if 'disp' in q.lower()), None)}.get(m)
        if not k: print(n, 'has no', m, list(d)); continue
        f = d[k][res]; e = 'jpg' if 'jpg' in f else 'png'; out.append(save(f[e]['url'], 'wall_giza/tex/%s_%s_%s.%s' % (n, m[:4].lower(), res, e), 'https://polyhaven.com/a/'+n))
    return out
def hdri(n, res): d = json.loads(get('https://api.polyhaven.com/files/'+n)); f = d['hdri'][res]; e = 'exr' if 'exr' in f else 'hdr'; return save(f[e]['url'], 'wall_giza/sky/%s_%s.%s' % (n, res, e), 'https://polyhaven.com/a/'+n)
def model(n, res='1k'):
    d = json.loads(get('https://api.polyhaven.com/files/'+n)); g = d['gltf'][res]['gltf']; b = 'wall_giza/models/%s/' % n; save(g['url'], b+n+'.gltf', 'https://polyhaven.com/a/'+n)
    for k, v in g['include'].items():
        if '_arm_' in k or '_rough' in k or '_metal' in k or '_nor_' in k: continue
        save(v['url'], b+k, 'https://polyhaven.com/a/'+n)
if __name__ == '__main__':
    J = [(texture, x) for x in ('aerial_grass_rock aerial_ground_rock dirt_aerial_03 rock_face_03 rock_face marble_cliff_05 aerial_rocks_04 forest_leaves_03 snow_02 snow_field_aerial aerial_beach_01 aerial_sand coast_sand_01 gravelly_sand sandy_gravel worn_rock_natural_01 rock_boulder_dry lichen_rock old_sandstone_02 rock_pitted_mossy coast_sand_05 rocky_trail leaves_forest_ground aerial_rocks_01').split()]
    J += [(model, x) for x in 'boulder_01 namaqualand_boulder_02 namaqualand_boulder_03 namaqualand_boulder_04 namaqualand_boulder_05 namaqualand_boulder_06 rock_07 rock_09 namaqualand_rocks_01 stone_01 rock_moss_set_01 sand_rocks_small_01 rock_face_01 rock_face_02'.split()]
    J += [(lambda n: hdri(n, '8k'), x) for x in ('kloofendal_43d_clear_puresky', 'kloofendal_38d_partly_cloudy_puresky', 'rocky_ridge_puresky', 'qwantani_afternoon_puresky')]
    def run(j):
        try: j[0](j[1]); return 'ok '+j[1]
        except Exception as e: return 'FAIL %s %r' % (j[1], e)
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(run, J): print(r, flush=True)
