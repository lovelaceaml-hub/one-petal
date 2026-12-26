"""Scene data for the render jobs. A section is always ready with one command, on any machine, and the command can be repeated.
python tools/data.py check   [SECTION ...]    names every missing address, checksum or file that has to be in Git
python tools/data.py get     SECTION ...      puts the data in place and checks every sha256: from the release if it is there, otherwise it is made here (not with --stored)
python tools/data.py prepare SECTION          makes the data once and stores it for all machines, in parts, with a list of sha256 values. The two halves are called make and store
A finished part is never loaded or made twice, so a stopped command goes on where it was."""
import fnmatch, functools, glob, hashlib, http.client, json, os, re, subprocess, sys, tarfile, tempfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import kit, public_check
from kit import rows, sha
ROOT, spec = kit.ROOT, kit.spec
PART = 1_000_000_000              # raw size of one part. GitHub takes files under 2 GiB, and one part at a time fits on a small disk
PLATES = re.compile(r'vegas-plates-(\d+x\d+)-(draft|final)-(\d+)of(\d+)')
py = lambda folder, code: [sys.executable, '-c', "import os,sys; sys.path[:0]=[%r,%r]; os.chdir(%r); %s; sys.stdout.flush(); os._exit(0)" % (os.path.join(ROOT, folder), os.path.join(ROOT, 'film'), ROOT, code)]
PACKS = {                         # make: used only while the section's render.py has no --prepare. files: what a render job opens. git: small data that nothing here can make again
    'bloom': dict(make=py('film/bloom', "import bloom,ptex,cherry,flora,grove; ptex.ensure(flora.NP,os.cpu_count()); cherry.bark_small(grove.ASSETS); cherry.tree_data(); bloom.sky_file('2k'); bloom.sky_file('4k')"),
                  files=['film/bloom/cache/*'], leave=['*.so', '*.tmp']),
    'world': dict(git=['wg/data_giza.npz', 'wg/data_wall_line.json', 'pc/data/paris.npz', 'pc/data/canyon.npz'], make=py('film/world/wg', "import film,subprocess; film.ready(); subprocess.run([sys.executable,'film/world/pc/film.py','--prepare'],check=True)"),
                  files=['film/world/**/cache/**', 'film/world/ext/*/include/**', 'film/world/ext/*/lib/**', 'film/world/ext/*/doc/*.txt'], leave=['*.pkl', '*/wall_land.npz', '*/shots/*', '*test/*', '*/wt/*', '*/numba/*']),
    'vegas': dict(git=['data/%s.npz' % n for n in ('city', 'dem_150m', 'lidar_half_metre', 'map_to_plan', 'cars', 'trees_640m', 'night_lamps', 'block', 'block_wide', 'town', 'sign_letters')], make=[], files=['film/vegas/hd/cache/*'], leave=['*.tmp*']),
    'cosmos': dict(files=['film/cosmos/data/' + f for f in '''city.bin cloud.bin gals.f32 glow.bin halosA.f32 halosB.f32 lamps.npy land.bin minor.npy moon.bin sky.json stars.npy webA.bin webB.bin
                          mercury.bin venus.bin mars.bin jupiter.bin saturn.bin uranus.bin neptune.bin ring.bin night_L[0-9].npy night_L1[0-9].npy top_L[0-9].npy relief.npy slope.bin'''.split()], leave=['*.tmp*'], hand='tools/cosmos.pack.json',      # by name, because nobody but the maker has seen this folder
                   why='The free machines cannot make it: film/cosmos/prep/build.py makes it from public sources, but by its own note it needs 25 GB of disk, and GitHub promises 14. On the machine that has film/cosmos/data, run "python tools/data.py prepare cosmos" and commit tools/cosmos.pack.json.')}
by_hand = lambda name: 'hand' in PACKS.get(name, {})
full = lambda p: os.path.join(ROOT, p)

# ---- downloads from the public addresses
def here(section): return os.path.exists(full(kit.SECTIONS[section][0]))

def gaps(name):
    if not here(name): return ['this part is not in the project yet']
    out = ['no %s for %s' % (w, r['file']) for r in rows(name) for k, w in (('download', 'address'), ('sha256', 'checksum')) if not (r.get(k) or '').strip()]
    git = ['film/%s/%s' % (name, f) for f in PACKS[name].get('git', [])]; have = kit.in_git(*git) if git else []
    out += ['not in Git: %s. Nothing can make it again. Look at .gitignore' % f for f in git if f not in have]
    if by_hand(name) and not os.path.exists(full(PACKS[name]['hand'])): out.append(PACKS[name]['why'])
    return out

def fetch(r):
    p = full('film/assets/' + r['file']); mark = full('%s/.%s.sha256' % (r['unpack'], os.path.basename(p))) if r['unpack'] else None
    if mark and os.path.exists(mark) and open(mark).read() == r['sha256']: return 0
    n = 0
    if not (os.path.exists(p) and sha(p) == r['sha256']):
        os.makedirs(os.path.dirname(p), exist_ok=True); part = p + '.part'
        for k in range(6):
            at = os.path.getsize(part) if os.path.exists(part) else 0
            try:
                with urllib.request.urlopen(urllib.request.Request(r['download'], headers={'User-Agent': 'asset-fetch/1.0', **({'Range': 'bytes=%d-' % at} if at else {})}), timeout=120) as u, open(part, 'ab' if at and u.status == 206 else 'wb') as f:
                    end = f.tell() + int(u.headers.get('Content-Length') or 0)
                    while b := u.read(1 << 20): f.write(b); n += len(b)
                if os.path.getsize(part) < end: raise OSError('the connection ended early')
            except (OSError, http.client.HTTPException) as e:
                if getattr(e, 'code', 0) != 416:          # 416: the part was complete already
                    if k == 5: sys.exit('This address does not answer: %s (%s)' % (r['download'], e))
                    time.sleep(2 ** k); continue
            if sha(part) == r['sha256']: os.replace(part, p); break
            os.remove(part)
        else: sys.exit('The file at this address is not the one the film was made with: %s' % r['download'])
    if mark:
        os.makedirs(full(r['unpack']), exist_ok=True)
        with tarfile.open(p) as t: t.extractall(full(r['unpack']), filter='data')
        open(mark, 'w').write(r['sha256']); os.remove(p)
    return n

def fetch_all(name):
    if g := gaps(name): sys.exit('\n'.join(g))
    rs = rows(name)
    with ThreadPoolExecutor(6) as ex: n = sum(ex.map(fetch, rs))
    print('%s: %d source files ready, %.0f MB loaded' % (name, len(rs), n / 1e6), flush=True)

# ---- making the data
def run(cmd): kit.run(cmd, env=kit.no_token())

def make(name):
    if m := PLATES.fullmatch(name):
        if not all(os.path.exists(full('film/assets/' + r['file'])) for r in rows('vegas') if r['use'] == 'render'): make('vegas')
        return run([sys.executable, full(kit.SECTIONS['vegas'][0]), '--plates', '--size', m[1], '--quality', m[2], '--threads', str(os.cpu_count()), '--tile', '%s/%s' % (m[3], m[4])])
    if by_hand(name): return trial(name)
    if name == 'bloom': run([sys.executable, full('tools/test_release.py')])
    fetch_all(name); script, extra, _, _ = kit.SECTIONS[name]
    if '--prepare' in open(full(script)).read(): run([sys.executable, full(script), *extra, '--prepare'])
    elif PACKS[name]['make']: run(PACKS[name]['make'])
    trial(name)

def trial(name):
    """Tiny pictures from all over the section. They make whatever is made on first use, and they show now, not on 14 machines, if the section does not run or lacks data."""
    import check_frames; size, fs = '192x108', kit.frames_of(name)[::24]
    with tempfile.TemporaryDirectory() as d:
        try: run(kit.command(name, kit.stride(fs), size, 'draft', os.cpu_count(), d))
        except subprocess.CalledProcessError as e: print('the program of "%s" stopped with code %d' % (name, e.returncode), flush=True)
        if bad := [f for f in fs if check_frames.fault(os.path.join(d, '%05d.png' % f), name, f, size)]: sys.exit('The test pictures of "%s" are missing or not right, so nothing is stored: %s' % (name, bad))

def files(name):
    """The files of a pack that Git does not hold already."""
    m = PLATES.fullmatch(name); p = dict(files=['film/vegas/hd/cache/tiles/*'], leave=[]) if m else PACKS[name]
    git = set(kit.in_git('film')); out = [] if m else ['film/assets/' + r['file'] for r in rows(name) if r['use'] == 'render']
    for g in p['files']: out += [os.path.relpath(q, ROOT) for q in glob.glob(full(g), recursive=True) if os.path.isfile(q) and '__pycache__' not in q]
    return sorted(f for f in set(out) - git if not any(fnmatch.fnmatch(f, w) for w in p['leave']))

def inspect(name, fs):
    """What public_check.py would stop in Git does not go into the store either. A download with the right sha256 is public already, and so are the libraries unpacked from one."""
    down = {} if PLATES.fullmatch(name) else {'film/assets/' + r['file']: r['sha256'] for r in rows(name)}; libs = tuple(r['unpack'] + '/' for r in ([] if PLATES.fullmatch(name) else rows(name)) if r['unpack']); bad = []
    for f in fs:
        if f.startswith(libs) or (f in down and sha(full(f)) == down[f]): continue
        with open(full(f), 'rb') as q:
            b, binary, k = q.read(1 << 26), None, set()
            while b: binary = public_check.noise(b) if binary is None else binary; k.update(public_check.faults(f, b, binary)); m = q.read(1 << 26); b = b[-4096:] + m if m else b''
        bad += ['%s: %s' % (w, f) for w in sorted(k)]
        if os.path.getsize(full(f)) <= public_check.MOST: bad += ['%s: %s, inside it %s' % (w, f, q) for w, q in public_check.packed(f, open(full(f), 'rb').read())[0]]
        if by_hand(name) and not public_check.credited(f): bad.append('no line in film/assets/SOURCES.csv: ' + f)
    if by_hand(name): bad += ['not on the list in tools/data.py, so nobody has said that the film needs it: ' + os.path.relpath(q, ROOT) for q in glob.glob(full(os.path.dirname(PACKS[name]['files'][0])) + '/*') if os.path.relpath(q, ROOT) not in fs and not any(fnmatch.fnmatch(q, w) for w in PACKS[name]['leave'])]
    pictures = [f for f in fs if f not in down and f.lower().rsplit('.', 1)[-1] in ('jpg', 'jpeg', 'png', 'tif', 'tiff', 'webp', 'exr', 'hdr', 'blend')]
    if pictures: print('look at these pictures of "%s": %s' % (name, ', '.join(os.path.basename(f) for f in pictures)))
    if bad: sys.exit('Nothing of "%s" is stored, because it would leave this machine with it:\n%s' % (name, '\n'.join(bad)))

# ---- parts and their list
release = functools.lru_cache(None)(lambda: kit.Store(kit.DATA_TAG))
def make_release(store): store.ensure('Scene data', 'Prepared scene data for the render jobs. As a draft it is seen only by people who can write to the repository. Sources and credits: film/assets/SOURCES.csv')
def list_name(name):
    key = kit.key('vegas') if PLATES.fullmatch(name) else kit.key(name, prepared=True)
    return '%s.%s.json' % (name, key)
# The old hand-built pack also holds six files from the earlier sky.
# A mixed archive still has to pass its original digest. Never install
# those files or require a download for an archive containing only those.
HISTORICAL_SKY = frozenset('film/cosmos/data/' + x for x in
                           'mw.f16 mwstars.f32 mwsun.u8 near.f16 sprites.f16 sprites.txt'.split())

def active_parts(name, parts):
    if name != 'cosmos':
        return parts
    out = []
    for p in parts:
        keep = {k: v for k, v in p['files'].items() if k not in HISTORICAL_SKY}
        if keep:
            out.append(dict(p, files=keep))
    return out

def stored(name, listing):
    if by_hand(name): p = full(PACKS[name]['hand']); return os.path.exists(p) and all(q['name'] in listing for q in active_parts(name, json.load(open(p))['parts']))
    return list_name(name) in listing

class Sum:                       # passes bytes on and counts and hashes them on the way
    def __init__(s, f): s.f, s.h, s.n = f, hashlib.sha256(), 0
    def write(s, b): s.h.update(b); s.n += len(b); return s.f.write(b)
    def read(s, n=-1): b = s.f.read(n); s.h.update(b); s.n += len(b); return b
    def flush(s): s.f.flush()

def pack(name, store):
    import zstandard
    fs, groups, size = files(name), [[]], 0; stamp = lambda: [(os.stat(full(f)).st_size, os.stat(full(f)).st_mtime_ns) for f in fs]; before = stamp()
    if not fs: sys.exit('There is nothing to store for "%s". Make the data first.' % name)
    inspect(name, fs); make_release(store)
    for f in fs:
        n = os.path.getsize(full(f))
        if groups[-1] and size + n > PART: groups.append([]); size = 0
        groups[-1].append(f); size += n
    have, parts = store.list(), []
    for g in groups:
        meta = {}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'part')
            with open(p, 'wb') as raw:
                out = Sum(raw)
                with zstandard.ZstdCompressor(level=3, threads=-1).stream_writer(out, closefd=False) as z, tarfile.open(fileobj=z, mode='w|') as t:
                    for f in g:
                        q = full(f); i = tarfile.TarInfo(f); i.mode = 0o755 if os.access(q, os.X_OK) else 0o644
                        if os.path.islink(q): i.type, i.linkname = tarfile.SYMTYPE, os.readlink(q); t.addfile(i); meta[f] = {'link': i.linkname}; continue
                        i.size = os.path.getsize(q)
                        with open(q, 'rb') as src: s = Sum(src); t.addfile(i, s); meta[f] = {'size': i.size, 'sha256': s.h.hexdigest()}
            n = '%s-%s.tar.zst' % (name, out.h.hexdigest()[:16]); parts.append(dict(name=n, size=out.n, sha256=out.h.hexdigest(), files=meta))
            if out.n > 1.9e9: sys.exit('%s would be %.1f GB, and GitHub takes less than 2.' % (n, out.n / 1e9))
            if n not in have: q = os.path.join(d, n); os.rename(p, q); store.put(q)
            print('%s: %d files, %.0f MB, stored as %.0f MB' % (n, len(g), sum(v.get('size', 0) for v in meta.values()) / 1e6, out.n / 1e6), flush=True)
    if stamp() != before: sys.exit('Files of "%s" changed while they were stored. Wait until nothing writes there, then start again.' % name)
    text = json.dumps(dict(pack=name, parts=parts), indent=1) + '\n'
    if by_hand(name): open(full(PACKS[name]['hand']), 'w').write(text); return print('Commit %s.' % PACKS[name]['hand'])
    with tempfile.TemporaryDirectory() as d: q = os.path.join(d, list_name(name)); open(q, 'w').write(text); store.put(q)

def right(f, m):
    p = full(f)
    if 'link' in m: return os.path.islink(p) and os.readlink(p) == m['link']
    return os.path.isfile(p) and os.path.getsize(p) == m['size'] and sha(p) == m['sha256']

def unpack(path, part, name=None):
    import zstandard
    with open(path, 'rb') as raw, zstandard.ZstdDecompressor().stream_reader(raw) as z, tarfile.open(fileobj=z, mode='r|') as t:
        for i in t:
            if name == 'cosmos' and i.name in HISTORICAL_SKY and i.isfile():
                continue
            m, p = part['files'].get(i.name), full(i.name)
            if m is None or '..' in i.name.split('/') or i.name.startswith('/'): sys.exit('%s holds a file that is not on its list: %s' % (part['name'], i.name))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if 'link' in m:
                if os.path.lexists(p): os.remove(p)
                os.symlink(m['link'], p); continue
            src = Sum(t.extractfile(i))
            with open(p + '.part', 'wb') as f:
                while b := src.read(1 << 20): f.write(b) if b.count(0) < len(b) else f.seek(len(b), 1)               # empty stretches take no room on the disk
                f.truncate(m['size'])
            if src.h.hexdigest() != m['sha256']: sys.exit('This file does not match its sha256: ' + i.name)
            os.chmod(p + '.part', i.mode); os.replace(p + '.part', p)

def get(name, stored_only=False):
    store = release(); listing = store.list()
    if not PLATES.fullmatch(name) and (g := gaps(name)): sys.exit('\n'.join(g))
    if by_hand(name): q = json.load(open(full(PACKS[name]['hand'])))
    elif list_name(name) in listing:
        with tempfile.TemporaryDirectory() as d: q = json.load(open(store.get(list_name(name), d)))
    elif stored_only: sys.exit('"%s" is not in the release "%s". Look at the job that prepares it.' % (name, kit.DATA_TAG))
    else: print('"%s" is not in the release, making it here' % name, flush=True); return make(name)
    q['parts'] = active_parts(name, q['parts'])
    for part in q['parts']:
        if all(right(f, m) for f, m in part['files'].items()): continue
        if part['name'] not in listing: sys.exit('The release "%s" does not have %s, a part of "%s".' % (kit.DATA_TAG, part['name'], name))
        for k in range(3):
            with tempfile.TemporaryDirectory(dir=os.environ.get('RUNNER_TEMP')) as d:
                p = store.get(part['name'], d)
                if sha(p) == part['sha256']: unpack(p, part, name); break
            print('%s arrived damaged, try %d of 3' % (part['name'], k + 1), flush=True)
        else: sys.exit('%s does not match its sha256.' % part['name'])
    now = time.time()                                       # one new date for all: the scenes rebuild data that is older than their code, and a fresh checkout makes all code new
    for part in q['parts']:
        for f, m in part['files'].items():
            if 'link' not in m: os.utime(full(f), (now, now))
    print('%s: %d files in place, every sha256 checked, %.0f MB loaded at most' % (name, sum(len(p['files']) for p in q['parts']), sum(p['size'] for p in q['parts']) / 1e6), flush=True)

if __name__ == '__main__':
    kit.stop_together()
    todo, names = (sys.argv[1:2] or [''])[0], [n for n in sys.argv[2:] if n != '--stored']
    if todo not in ('check', 'get', 'make', 'store', 'prepare') or any(n not in PACKS and n not in kit.SECTIONS and not PLATES.fullmatch(n) for n in names): sys.exit(__doc__)
    names = [p for n in names or PACKS for p in (kit.SECTIONS[n][3] if n in kit.SECTIONS and n not in PACKS else [n])]
    if todo == 'check':
        for n in [n for n in names if not here(n)]: print('%s: not in the project yet, so not checked' % n); names.remove(n)
        bad = [(n, g) for n in names for g in gaps(n)]
        for n, g in bad: print('%s: %s' % (n, g))
        print('%d of %d data packs have everything they need' % (len(names) - len({n for n, _ in bad}), len(names))); sys.exit(bool(bad))
    for n in names:
        if todo == 'get': get(n, '--stored' in sys.argv); continue
        s = release()
        if todo == 'prepare' and stored(n, s.list()): print('%s is stored already' % n); continue
        if todo == 'prepare' and PLATES.fullmatch(n) and stored('vegas', s.list()): get('vegas')
        if todo != 'store': make(n)
        if todo != 'make': pack(n, s)
