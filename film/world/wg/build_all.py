"""Builds the scene in parts that are kept apart, so one part can be rebuilt alone.
build_all.py part [part...]   parts: land wall plants range giza   then the scene lists: scene_wall.txt, scene_all.txt"""
import sys, time, pickle
from wgio import *
ORDER = ['land', 'wall', 'plants', 'giza']
def run(parts):
    t0 = time.time(); say = lambda *a: print('%.0f s' % (time.time()-t0), *a, flush=True); name = 'full'
    for p in ORDER:
        if p not in parts: continue
        S = Scene(name)
        if p == 'land': import wall_land; r = wall_land.build(S); pickle.dump(r, open(CACHE+'/land.pkl', 'wb'))
        else: r = pickle.load(open(CACHE+'/land.pkl', 'rb')) if p != 'giza' else None
        if p == 'wall': import wall_build; wall_build.build(S, *r)
        if p == 'plants': import wall_build, plants; plants.protos(S); plants.place(S, wall_build.Line(*r), *r)
        if p == 'giza': import giza_build; giza_build.build(S)
        S.save_part(p); say(p, 'copies', sum(v for k, v in S.stats.items() if k.startswith('inst')))
    for out, ps in (('wall', ORDER[:3]), ('all', ORDER), ('giza', ORDER[3:]), ('bare', ORDER[:2])):
        if all(os.path.exists(CACHE+'/full/%s.json' % p) for p in ps):
            S = Scene(name)
            for p in ps: S.load_part(p)
            os.makedirs(CACHE+'/'+out, exist_ok=True); L = []
            seen = set(); 
            for l in S.L:
                w = l.split()
                if w[0] in ('tex', 'mat'):
                    if (w[0], w[1]) in seen: continue
                    seen.add((w[0], w[1]))
                L.append(l)
            open(CACHE+'/full/scene_%s.txt' % out, 'w').write('\n'.join(L)+'\n')
if __name__ == '__main__': run(sys.argv[1:])
