"""Shared parts of the cloud render kit: which frames a section has, which command makes them, and where finished files are kept.
Every frame number comes from film/spec.py. Nothing here repeats one."""
import tempfile, csv, functools, hashlib, json, math, os, re, shutil, signal, subprocess, sys, tarfile, threading, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'film'))
try: import spec
except ModuleNotFoundError as e: sys.exit('The Python package "%s" is not here. Run first: bash tools/setup_cloud.sh plan      (or, in place of "plan", the part to render)' % e.name)

DATA_TAG = 'scene-data'                                   # the release that holds the prepared scene data
SECTIONS = {                                              # script, extra arguments, code that decides the picture, data it needs
    'micro': ('film/micro/render.py', [], ['film/micro'], []),
    'bloom': ('film/bloom/render.py', ['--section', 'bloom'], ['film/bloom'], ['bloom']),
    'petal': ('film/assemble/petal_layer.py', [], ['film/bloom', 'film/assemble/petal_layer.py'], ['bloom']),
    'world': ('film/world/render.py', [], ['film/world'], ['world']),
    'vegas': ('film/vegas/render.py', [], ['film/vegas', 'film/assets/fonts'], ['vegas']),
    'cosmos': ('film/cosmos/render.py', [], ['film/cosmos', 'tools/cosmos.pack.json'], ['cosmos']),
    'ending': ('film/bloom/render.py', ['--section', 'ending'], ['film/bloom'], ['bloom'])}
assert set(SECTIONS) == set(spec.SECTIONS) | {'petal'}, 'film/spec.py and tools/kit.py name different sections'


# ---- frames
@functools.lru_cache(None)
def frames_of(section):
    """All frames of a section. The petal is a layer of its own, wherever spec.petal() has a place for it."""
    return [f for f in range(spec.N) if spec.petal(f / spec.FPS) is not None] if section == 'petal' else list(spec.frames(section))

def wanted(section, span='', step=1):
    """{section: frames} for a request. span is 'first-last' in film frames, both included, or empty for all of it."""
    a, b = map(int, span.split('-')) if span else (0, spec.N - 1)
    out = {s: [f for f in frames_of(s) if a <= f <= b and (f - a) % step == 0] for s in (SECTIONS if section == 'all' else [section])}
    return {s: fs for s, fs in out.items() if fs}

def runs(frames):
    """Frames as short text: '530-560/1 600-600/1' means 530 to 560 one by one, then 600."""
    fs, out, i = sorted(set(frames)), [], 0
    while i < len(fs):
        j, step = i, (fs[i + 1] - fs[i] if i + 1 < len(fs) else 1)
        while j + 1 < len(fs) and fs[j + 1] - fs[j] == step: j += 1
        out.append('%d-%d/%d' % (fs[i], fs[j], step if j > i else 1)); i = j + 1
    return out

def unrun(text):
    out = []
    for r in text.split():
        a, b, s = map(int, re.fullmatch(r'(\d+)-(\d+)/(\d+)', r).groups()); out += range(a, b + 1, s)
    return out

def tell(frames):
    """The same for people: 105, 122, 130-132, 200-392 step 48."""
    out = []
    for r in runs(frames): fs = unrun(r); a, b, s = re.split('[-/]', r); out += map(str, fs) if len(fs) < (2 if s == '1' else 3) else ['%s-%s%s' % (a, b, '' if s == '1' else ' step ' + s)]
    return ', '.join(out)

def stride(frames):
    """First frame, last frame and the largest step that meets all of them."""
    fs = sorted(frames); return fs[0], fs[-1], math.gcd(*(b - a for a, b in zip(fs, fs[1:]))) or 1

def command(section, span, size, quality, threads, out):
    """span: first frame, last frame, step."""
    script, extra, _, _ = SECTIONS[section]; a, b, s = span; path = os.path.join(ROOT, script)
    cmd = [sys.executable, path, *extra, '--start', a, '--end', b + 1, '--step', s, '--size', size, '--threads', threads, '--out', out]
    if '--quality' in open(path).read(): cmd += ['--quality', quality]                      # micro has only one quality
    return list(map(str, cmd))

def rows(name):
    """The downloads of a data pack: film/NAME/data/assets.csv if the section has one, otherwise its lines in tools/sources.csv."""
    own = os.path.join(ROOT, 'film', name, 'data', 'assets.csv')
    if os.path.exists(own): return [dict(r, use=r.get('use') or 'render', unpack=r.get('unpack') or '') for r in csv.DictReader(open(own))]
    return [r for r in csv.DictReader(open(os.path.join(ROOT, 'tools', 'sources.csv'))) if r['section'] == name]

def in_git(*paths):
    r = subprocess.run(['git', 'ls-files', '-z', '--', *paths], cwd=ROOT, capture_output=True, text=True)
    if r.returncode: sys.exit('This needs a Git checkout of the project.')
    return sorted(filter(None, r.stdout.split('\0')))

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()

# Extra inputs the ray tracers share, independent of the data generators.
FLIGHT = ['film/assemble/__init__.py', 'film/assemble/petal_flight.py',
          'film/assemble/flight_trials/flight_1.py', 'film/bloom/petal_motion.py',
          'film/assemble/journey.py',
          'film/world/path.py', 'film/vegas/path.py', 'film/bloom/route.py']
@functools.lru_cache(None)
def key(section, *, prepared=False):
    """Eight letters for what decides a picture: code, small data and fonts as they are on the disk now, the scans it loads, and the versions of its Python packages (Blender is one of them).
    Frames and scene data with other letters are never mixed in. The compiler and the few fonts that come from the system have no version of ours, so they do not count."""
    lock = re.search(r'tools/lock/\w+\.txt', subprocess.run(['bash', os.path.join(ROOT, 'tools', 'setup_cloud.sh'), section, '--list'], capture_output=True, text=True, check=True).stdout)[0]
    _, _, code, packs = SECTIONS[section]
    native = []
    if not prepared and section == 'petal' and os.environ.get('NATIVE_REVIEW') == 'true':
        code = code + ['tools/native_light.py']
        native = [[s, key(s)] for s in ('bloom', 'world', 'vegas')]
    if not prepared and section in ('petal', 'world', 'bloom', 'vegas'):
        code = code + FLIGHT
        if section == 'petal':
            code += ['film/assemble/petal_light.py', 'film/assemble/petal_light*.npy']
    p = [os.path.join(ROOT, lock)] + [os.path.join(ROOT, f) for f in in_git(*code, 'film/spec.py') if not re.search(r'\.(md|log|patch)$|/(contact|still_)[^/]*$|/sheets/|/old_simple/', f)]
    return hashlib.sha256(json.dumps([[os.path.relpath(f, ROOT), sha(f) if os.path.exists(f) else ''] for f in p] + [rows(n) for n in packs] + native).encode()).hexdigest()[:8]

def no_token():
    """The environment for a render program. The token is taken out of it. That is not a wall: a program of the same user could still read it from the process that started it."""
    return {k: v for k, v in os.environ.items() if k not in ('GH_TOKEN', 'GITHUB_TOKEN')}


# ---- programs that this kit starts. Each runs in a group of its own, and the whole group ends with it, also when this program is stopped by Ctrl-C or a normal stop
gate, groups, stop = threading.RLock(), set(), dict(starting=False, number=0)
def start(cmd, **more):
    with gate:
        stop['starting'] = True
        try: p = subprocess.Popen(list(map(str, cmd)), start_new_session=True, **more); groups.add(p.pid)
        finally: stop['starting'] = False
    if stop['number']: end(p); sys.exit(128 + stop['number'])
    return p

def end(p):
    """Ends a program and whatever it has started. After a normal end this finds nothing left."""
    try: os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError): pass
    p.wait(); groups.discard(p.pid)

def run(cmd, **more):
    """Like subprocess.run(cmd, check=True) for a program that may take long."""
    p = start(cmd, **more)
    try: code = p.wait()
    finally: end(p)
    if code: raise subprocess.CalledProcessError(code, cmd)

def stopped(number, frame=None):
    stop['number'] = number
    with gate:
        if stop['starting']: return                       # start() ends the new program and then leaves
        for g in list(groups):
            try: os.killpg(g, signal.SIGKILL)
            except (ProcessLookupError, PermissionError): pass
    sys.exit(128 + number)

def stop_together():
    """From now on Ctrl-C, a normal stop and a closed window end the started programs too, and temporary folders are removed."""
    for n in 'SIGINT', 'SIGTERM', 'SIGHUP': signal.signal(getattr(signal, n), stopped)


# ---- the store: GitHub release files, or a plain folder when ONE_PETAL_STORE names one (for tests and for work on one machine)
PATIENCE = 120                                           # seconds after which GitHub's program counts as stuck. A file gets more: 1 second for each MB on GitHub's machines, 20 at home, where the line is slower
class Store:
    """GitHub allows a repository 1000 requests an hour, shared by all its machines. So the list of files is read once, and each write also checks the release is still a draft."""
    def __init__(self, tag):
        self.tag, base = tag, os.environ.get('ONE_PETAL_STORE'); self.dir = os.path.join(base, tag) if base else None; self.at, self.files = None, {}
        self.until = self.end = float('inf')              # times. until: no waiting for another try past this. end: nothing at all runs past this
        if os.environ.get('GITHUB_REPOSITORY'): os.environ.setdefault('GH_REPO', os.environ['GITHUB_REPOSITORY'])

    def gh(self, *a, to=None, size=0, tries=5):
        """Runs GitHub's own program. None only for an absent release on lookup. A busy or silent GitHub is asked again, a used up hour is waited out. size: the bytes that travel."""
        for k in range(tries + 8):
            # A draft can be published while the service asks us to wait.
            if k and a[:3] in (('api', '--method', 'POST'), ('api', '--method', 'PATCH')):
                self.check_write()
            most = max(1, min(PATIENCE + size / 1e6 * (1 if os.environ.get('GITHUB_ACTIONS') else 20), self.end - time.time()))
            try:
                with open(to or os.devnull, 'wb') as f: r = subprocess.run(['gh', *a], stdin=subprocess.DEVNULL, stdout=f if to else subprocess.PIPE, stderr=subprocess.PIPE, timeout=most)
                if r.returncode == 0: return '' if to else r.stdout.decode()
                err = ' '.join(r.stderr.decode(errors='ignore').split())
            except FileNotFoundError: sys.exit('This needs the program "gh" from cli.github.com, signed in. Or set ONE_PETAL_STORE to a folder, which then takes the place of GitHub.')
            except subprocess.TimeoutExpired: err = 'no answer in %.0f s' % most
            low = err.lower()
            if 'not found' in low:
                if a[:2] == ('release', 'view'): return None
                raise OSError('Missing GitHub resource during ' + ' '.join(a[:2]))
            if 'gh auth login' in low: sys.exit('Sign in first with "gh auth login", or set ONE_PETAL_STORE to a folder.')
            # Transport errors can include a signed download URL. Only the
            # category and HTTP status belong in logs, even on the last try.
            status = re.search(r'\bHTTP [1-5][0-9]{2}\b', err)
            detail = status[0] if status else 'request failed'
            if low.startswith('no answer in '): detail = 'request timed out'
            if 'HTTP 422' in err: raise FileExistsError('Asset upload refused (HTTP 422)')
            wait = 15 * 3 ** min(k, 4)
            if 'rate limit' in low:
                detail = 'rate limit'
                try: q = subprocess.run(['gh', 'api', 'rate_limit', '--jq', '.resources.core|"\\(.remaining) \\(.reset)"'], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60).stdout.split()           # this question is free
                except subprocess.TimeoutExpired: q = []
                wait = min(3700, max(5, int(q[1]) - time.time() + 5)) if len(q) == 2 and q[0] == '0' else 60 * 2 ** min(k, 4)
            elif k + 1 >= tries: break
            if time.time() + wait > min(self.until, self.end): break
            print('GitHub did not answer (%s), next try in %d s' % (detail, wait), flush=True); time.sleep(wait)
        raise OSError('GitHub did not answer: gh %s (%s)' % (a[0], detail))

    def release(self):
        if self.at is None:
            r = self.gh('release', 'view', self.tag, '--json', 'apiUrl,uploadUrl,isDraft')
            if not r: return None
            release = json.loads(r)
            if release.get('isDraft') is not True:
                raise OSError('Refusing to use a release that is not a draft: ' + self.tag)
            self.at = release
        return self.at

    def ensure(self, title, notes):
        """Makes the release if it is not there. Always a draft: only people who can write to the repository see it."""
        if self.dir: return os.makedirs(self.dir, exist_ok=True)
        if self.release() is None:
            at = ['--target', os.environ['GITHUB_SHA']] if os.environ.get('GITHUB_SHA') else []
            if self.gh('release', 'create', self.tag, '--draft', '--title', title, '--notes', notes, *at) is None: raise OSError('could not make the release ' + self.tag)

    def list(self):
        """{name: time it was stored}, without frame files that are shorter or longer than their name says."""
        if self.dir: rows = [(n, str(q.st_mtime_ns), q.st_size, n) for n in (os.listdir(self.dir) if os.path.isdir(self.dir) else []) if not n.endswith('.part') for q in [os.stat(os.path.join(self.dir, n))]]
        elif self.release() is None: rows = []
        else: rows = [l.split('\t') for l in (self.gh('api', '--paginate', self.at['apiUrl'] + '/assets?per_page=100', '--jq', '.[]|select(.state=="uploaded")|[.name,.created_at,.size,.url]|@tsv') or '').splitlines()]
        self.files = {}
        for name, when, size, url in rows:
            m = PIECE.fullmatch(name)
            if m and int(m[8]) != int(size): print('Not used, because it is not complete: ' + name, flush=True)
            else: self.files[name] = (when, int(size), url)
        return {n: v[0] for n, v in self.files.items()}

    def check_write(self):
        # A long-running render can outlive the draft state seen at setup.
        if self.release() is None or self.gh('api', self.at['apiUrl'], '--jq', '.draft').strip() != 'true':
            raise OSError('Draft release unavailable for writing: ' + self.tag)

    def put(self, path):
        n = os.path.basename(path)
        if self.dir: os.makedirs(self.dir, exist_ok=True); shutil.copyfile(path, os.path.join(self.dir, n + '.part')); return os.replace(os.path.join(self.dir, n + '.part'), os.path.join(self.dir, n))
        self.check_write()
        size = os.path.getsize(path)
        try: self.gh('api', '--method', 'POST', self.at['uploadUrl'].split('{')[0] + '?name=' + n, '-H', 'Content-Type: application/octet-stream', '--input', path, size=size)
        except FileExistsError:
            if self.tag.startswith('clips-'):
                raise FileExistsError('This review already exists. Keep it and use another run or attempt.')
            # If the response went missing after the service accepted the
            # bytes, an identical retry is complete. Never replace other data.
            if n in self.list() and self.files[n][1] == size:
                with tempfile.TemporaryDirectory(dir=os.environ.get('RUNNER_TEMP')) as d:
                    if sha(self.get(n, d)) == sha(path): return
            raise FileExistsError('The existing asset cannot be replaced: ' + n)

    def get(self, name, folder):
        if name not in self.files: self.list()
        if name not in self.files: raise OSError(name + ' is not in the release ' + self.tag)
        p = os.path.join(folder, name); _, size, url = self.files[name]
        for _ in range(3):
            if self.dir: shutil.copyfile(os.path.join(self.dir, name), p)
            elif self.gh('api', url, '-H', 'Accept: application/octet-stream', to=p, size=size) is None: raise OSError(name + ' is not in the release ' + self.tag)
            if os.path.getsize(p) == size: return p
        raise OSError(name + ' does not arrive complete')

    def rename(self, name, new):
        if self.dir: os.replace(os.path.join(self.dir, name), os.path.join(self.dir, new))
        else:
            self.check_write()
            self.gh('api', '--method', 'PATCH', self.files[name][2], '-f', 'name=' + new)


# ---- finished frames in the store, a few to a file: section.key.first-last.step.seconds.timed.bytes.tar     seconds: what the last "timed" frames of the file took together
PIECE = re.compile(r'([a-z]+)\.([0-9a-f]{8})\.(\d+)-(\d+)\.(\d+)\.(\d+)\.(\d+)\.(\d+)\.tar')
frames_in = lambda m: list(range(int(m[3]), int(m[4]) + 1, int(m[5])))
def frame_store(size, quality, section): return Store('frames-%s-%s-%s' % (size, quality, section))       # one release for each part of the film: GitHub allows 1000 files in one

def finished(listing, section, keep='same'):
    """{frame: file}. keep: 'same' takes frames made by this very code, 'any' also older ones. The newest file wins."""
    out, now = {}, key(section)
    for name, when in sorted(listing.items(), key=lambda q: q[1]):
        m = PIECE.fullmatch(name)
        if not m or m[1] != section or (keep != 'any' and m[2] != now): continue
        for f in frames_in(m):
            if m[2] == now or '.%s.' % now not in out.get(f, ''): out[f] = name
    return out

def store_frames(store, section, code, frames, folder, seconds=0, timed=0):
    """Puts finished pictures FOLDER/00530.png into the store as one file. The frames must have one step."""
    [(a, b, s)] = [map(int, re.split('[-/]', r)) for r in runs(frames)]; part = os.path.join(folder, 'part.tar')
    with tarfile.open(part, 'w') as t:
        for f in frames: t.add('%s/%05d.png' % (folder, f), '%05d.png' % f)
    name = os.path.join(folder, '%s.%s.%05d-%05d.%d.%d.%d.%d.tar' % (section, code, a, b, s, seconds, timed, os.path.getsize(part))); os.replace(part, name)
    try: store.put(name)
    finally: os.remove(name)

def say(text):
    """Prints a line, and shows it on the page of the run when GitHub runs this."""
    print(text, flush=True)
    if os.environ.get('GITHUB_STEP_SUMMARY'): open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write(text + '\n\n')
