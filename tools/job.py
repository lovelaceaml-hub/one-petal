"""The work of one machine. The workflow starts it; it also works at home, see tools/README.md.
python tools/job.py render     renders the frames of one job and stores them a few at a time, so a machine that stops loses little
python tools/job.py join       joins finished frames into a review clip (and the full size film), with film/assemble as it is
Settings come from the environment: SECTION RUNS SIZE QUALITY [PIECE KEY LIMIT] for render, SECTION RANGE STEP SIZE QUALITY KEEP CLIP_SIZES for join.
A scene program must pass over a frame whose picture is already in its --out folder. All of them do."""
import atexit, collections, csv, glob, os, pathlib, re, shutil, subprocess, sys, tarfile, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
import kit
from check_frames import fault
E = os.environ; spec = kit.spec; ROOT = kit.ROOT
SOUND = ROOT + '/film/music/score.wav'            # the music alone, always. The voices never go into Git or onto GitHub: tools/add_sound.py puts the finished mix under the finished film at home
ASSEMBLE = ROOT + '/film/assemble/assemble.py'
SCALE = ROOT + '/film/bloom/temple_scale.json'    # without this file film/assemble leaves the scale bar "10 METERS" out and says nothing
BEGAN = float(E.get('JOB_START') or time.time()); MINUTES = float(E.get('MINUTES', 320))     # a job stops itself this long after its start and stores what is done; GitHub would stop it at 355 and lose it
LIMIT = float(E.get('LIMIT', 60))                 # minutes without a new picture after which a program counts as stuck. tools/plan.py sets it from the planned time
late = lambda: time.time() > BEGAN + MINUTES * 60
gone = lambda p: pathlib.Path(p).unlink(missing_ok=True)

def space_capacity(free, size, piece):
    """Room for RGB pictures while a space worker is waiting to upload.
    Leave space for one archive, PNG headers and the compiler."""
    w, h = map(int, size.split('x'))
    bound = 3 * w * h + 256 * 1024
    capacity = (free - 1024**3) // bound
    return max(0, capacity - piece)

def cpu():
    try: return next(l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name'))
    except (OSError, StopIteration): return 'unknown processor'

def render():
    section, size, quality = E['SECTION'], E['SIZE'], E['QUALITY']; code = E.get('KEY') or kit.key(section); want = kit.unrun(E['RUNS']); n = int(E.get('PIECE', 10)); store = kit.frame_store(size, quality, section); store.end = BEGAN + (MINUTES + 28) * 60
    out = tempfile.mkdtemp(prefix='frames_', dir=E.get('RUNNER_TEMP')); atexit.register(shutil.rmtree, out, True); path = lambda f: '%s/%05d.png' % (out, f); pieces = [fs[i:i + n] for r in kit.runs(want) for fs in [kit.unrun(r)] for i in range(0, len(fs), n)]
    left, aside, stuck, faults, clock, took, turn, quiet, empty = set(want), set(), set(), {}, {}, [], 0, 0., set()                # clock: {frame: (which start of the program, when the picture came)}

    def sweep(last):
        """Stores every piece that is complete. last: also the pieces that are not, and then it waits for GitHub if it must."""
        nonlocal quiet
        here = {int(q.name[:5]): q.stat().st_mtime for q in os.scandir(out) if re.fullmatch(r'\d{5}\.png', q.name)}      # nothing else: a program may write 00530.png.tmp.png first and then give it its name
        here = {f: t for f, t in here.items() if f not in empty}
        for f, t in here.items(): clock.setdefault(f, (turn, t))
        if time.time() < quiet and not last: return
        store.until = store.end if last else 0.
        for p in pieces:
            fs = [f for f in p if f in left and f in here]
            if not fs or (not last and len(fs) < len([f for f in p if f in left - aside])): continue
            for f in list(fs):
                if w := fault(path(f), section, f, size): print('%s %05d %s' % (section, f, w), flush=True); faults[f] = w; gone(path(f)); fs.remove(f); aside.add(f)
            for r in kit.runs(fs):
                g = kit.unrun(r); each = [clock[f][1] - max([t for k, t in clock.values() if k == clock[f][0] and t < clock[f][1]] or [0.]) for f in g]; fresh = max([i + 1 for i, v in enumerate(each) if v > 1e8] or [0])      # the first picture of a start also waits for the scene to load, so it is not timed
                try: kit.store_frames(store, section, code, g, out, round(sum(each[fresh:])), len(g) - fresh)
                except OSError as e:
                    print('not stored yet: %s' % e, flush=True); quiet = time.time() + 120                        # the pictures stay here and are offered again
                    if last: continue
                    return
                left.difference_update(g); took.append((sum(each[fresh:]), len(g) - fresh)); print('stored %s %s, %.0f s a frame, %d to go' % (section, kit.tell(g), sum(each[fresh:]) / max(len(g) - fresh, 1), len(left)), flush=True)
                for f in g: gone(path(f)); faults.pop(f, 0)

    def start(fs):
        """Runs the program once for these frames. Returns the pictures that came, and whether it got stuck. Where frames in between are not wanted, an empty file stands in their place, so the program passes over them and loads its scene only once."""
        nonlocal turn
        turn += 1; [clock.pop(f, 0) for f in fs]; span = kit.stride(fs); empty.update(f for f in range(span[0], span[1] + 1, span[2]) if f not in fs and not os.path.exists(path(f))); [open(path(f), 'w').close() for f in empty]
        cmd = kit.command(section, span, size, quality, os.cpu_count(), out); print('start', ' '.join(cmd[1:]), flush=True); news, count = time.time(), len(clock)
        p = kit.start(cmd, env=kit.no_token(), cwd=ROOT)
        try:
            while p.poll() is None and not late() and time.time() - news < LIMIT * 60:
                time.sleep(1); sweep(False)
                if len(clock) > count: news, count = time.time(), len(clock)
            why = '' if p.poll() is not None else 'time is up, storing what is done' if late() else 'no new picture for %.0f minutes, so the program is stopped' % LIMIT
        finally: kit.end(p)                               # also when this program is stopped, or fails
        if why: print(why, flush=True)
        elif p.returncode: print('the program stopped with code %d' % p.returncode, flush=True)
        [gone(path(f)) for f in empty]; empty.clear(); sweep(False); return [f for f in fs if f in clock], bool(why) and not late()

    def go(frames, patience):
        """Renders frames. The one that stops the program is set aside, so the frames behind it are still made. patience: starts in a row that may bring nothing."""
        todo, dry = [sorted(frames)], 0
        while todo and not late() and dry < patience:
            fs = todo.pop(0)
            if section == 'cosmos':
                # A single job can have over 300 frames. If the service
                # stalls, drain full archives before starting more work.
                room = space_capacity(shutil.disk_usage(out).free, size, n)
                if room < min(n, len(fs)):
                    sweep(True)
                    room = space_capacity(shutil.disk_usage(out).free, size, n)
                if room < min(n, len(fs)):
                    print('Waiting frames leave too little disk for another archive.', flush=True)
                    break
                if room < len(fs):
                    cut = room // n * n
                    todo.insert(0, fs[cut:])
                    fs = fs[:cut]
            came, hang = start(fs); miss = [f for f in fs if f not in came]; parts = [miss]
            if miss and (came or not dry or len(miss) == 1):                   # the programs work from the first frame to the last, some in stretches of their own order: the one after the newest picture is the one that failed
                newest = max(came, key=lambda f: clock[f][1]) if came else -1; bad = next((f for f in miss if f > newest), miss[0]); aside.add(bad); stuck.update([bad] if hang else []); miss.remove(bad)
            elif miss: parts = [miss[len(miss) // 2:], miss[:len(miss) // 2]]  # nothing came, twice in a row: look for the frames that work by halves
            dry = 0 if came else dry + 1; todo = [q for q in parts if q] + todo
        sweep(True)
    go(left, 8); again = left - stuck
    if again and not late(): print('once more: %s' % kit.tell(again), flush=True); aside.clear(); go(again, 3)
    s, t = map(sum, zip(*took)) if took else (0, 0)
    kit.say('%s, %d of %d frames stored, %.0f s a frame on average, %.0f minutes, %d threads, %s' % (E.get('NAME', section), len(want) - len(left), len(want), s / max(t, 1), (time.time() - BEGAN) / 60, os.cpu_count(), cpu()))
    shutil.rmtree(out, True)
    packs = ' '.join(kit.SECTIONS[section][3]); first = 'bash tools/setup_cloud.sh %s%s' % (section, ', then python tools/data.py get ' + packs if packs else '')
    if left: sys.exit('Not finished: %s %s.%s%s%s' % (section, kit.tell(left), ' Faults: %s.' % ', '.join('%d %s' % q for q in sorted(faults.items())) if faults else '', ' Stuck: %s.' % kit.tell(stuck) if stuck else '',
                                                    ' Not one picture came. On a new machine this comes first: %s.' % first if not clock and not late() else ''))

LICENSES = {'CC BY 4.0': 'https://creativecommons.org/licenses/by/4.0/', 'CC BY 3.0': 'https://creativecommons.org/licenses/by/3.0/', 'CC0': 'https://creativecommons.org/publicdomain/zero/1.0/', 'ODbL': 'https://opendatacommons.org/licenses/odbl/1-0/',
            'SIL OFL 1.1': 'https://openfontlicense.org/', 'Apache 2.0': 'https://www.apache.org/licenses/LICENSE-2.0'}
OPEN = re.compile(r'(?i)\s*\([^)]*\bconfirm\b[^)]*\)')                        # a remark such as (confirm ...) is a question to the owner of the list. It must not reach the film
SEEN = 'A text file or a video description is not enough for the ESO and ESA/Hubble pictures (%d in film/assets/SOURCES.csv). They ask for a credit that viewers can see, at the end of the film, and this film does not show one. See "The credits" in tools/README.md.'
def on_screen(): return SEEN % len({u for r in csv.reader(open(ROOT + '/film/assets/SOURCES.csv')) for u in r[1:2] if re.search(r'(eso\.org|esahubble\.org)/(public/)?images/', u)})
# Older camera studies used four groups of galaxy images. Keep their
# provenance in the ledger. The new Blender models do not read those assets.
EARLIER_GALAXIES = ('cosmos/data/sprites.f16 ', 'cosmos/data/near.f16 ',
                    'cosmos/data/mw.f16 ', 'cosmos/data/mwsun.u8 ')
def credits(voices=False, *, earlier_galaxies=False):
    """The credits as text, one short line of those that a license asks for, and the open questions. voices: whether the sound has them in it. Our own work and recordings that nobody hears are only in SOURCES.csv."""
    by, doubts = collections.defaultdict(dict), []; rows = list(csv.reader(open(ROOT + '/film/assets/SOURCES.csv')))[1:]
    for r in rows:
        name, page, lic, who = [v.strip() for v in (r + [''] * 4)[:4]]
        if not earlier_galaxies and name.startswith(EARLIER_GALAXIES): continue
        if name.startswith('music/voice/') and not voices: continue
        if lic == 'own work' or 'not heard in the film' in who: continue
        if OPEN.search(lic): doubts.append('%s: %s' % (name, lic)); lic = OPEN.sub('', lic)
        if lic.startswith('CC BY') and 'changed' not in who: who += ' (adapted for this film)'
        by[lic + (', ' + LICENSES[lic] if lic in LICENSES else '')].setdefault(who, []).append(page)
    free = re.compile(r'(?i)cc0|public domain'); text = ['One Petal: outside sources, by license. Every file is named in film/assets/SOURCES.csv of the project.']
    for lic in sorted(by, key=lambda q: (bool(free.search(q)), q)): text += ['', lic] + ['  %s: %s' % (who, ', '.join(dict.fromkeys(pages))) for who, pages in sorted(by[lic].items())]
    return '\n'.join(text) + '\n', ' '.join('%s: %s.' % (lic, '; '.join(sorted(by[lic])).rstrip('.')) for lic in sorted(by) if not free.search(lic)), doubts

def revision(store):
    # A new comparison must leave every older picture, clip and its credits intact.
    if store.dir: return ''
    run, attempt = E.get('GITHUB_RUN_ID',''), E.get('GITHUB_RUN_ATTEMPT','')
    if not (run.isdigit() and attempt.isdigit()):
        raise ValueError('A review in draft releases needs its run number and attempt')
    return '.r' + run + '-' + attempt

def join(flight=False):
    if flight:
        import flight_clip
        flight_clip.request(E)
    section, span, step, size, quality = E.get('SECTION') or 'all', E.get('RANGE', ''), int(E.get('STEP') or 1), E['SIZE'], E['QUALITY']; out = kit.Store('clips-%s-%s' % (size, quality)); stores = {s: kit.frame_store(size, quality, s) for s in kit.SECTIONS}
    for q in [out, *stores.values()]: q.until, q.end = BEGAN + 330 * 60, BEGAN + 335 * 60
    want = kit.wanted(section, span, step)
    if not want: sys.exit('There are no frames of "%s" in that range.' % section)
    have = {s: kit.finished(stores[s].list(), s, E.get('KEEP') or 'same') for s in kit.SECTIONS}
    if any(f not in have[s] for s, fs in want.items() for f in fs): sys.exit('Some frames are missing. tools/check_frames.py names them.')
    film = sorted({f for fs in want.values() for f in fs}); whole = step == 1 and film == list(range(film[0], film[-1] + 1)); full_film = film == list(range(spec.N)); work = tempfile.mkdtemp(prefix='join_', dir=E.get('RUNNER_TEMP')); atexit.register(shutil.rmtree, work, True); made = []
    clips = list(dict.fromkeys((E.get('CLIP_SIZES') or '1920x1080').split())); N = 48; groups = [film[i:i + N] for i in range(0, len(film), N)]; tens = whole and quality == 'final'; t0 = time.time(); asked = set(film); damaged = {}
    text, short, doubts = credits()
    if doubts and full_film and '3840x2160' in clips: sys.exit('The film is not joined at full size while film/assets/SOURCES.csv holds an open question. Settle it, then take the remark out. ' + '; '.join(doubts))
    if not os.path.exists(SCALE) and any(15 <= f / spec.FPS <= 18.2 for f in film): kit.say('The scale bar "10 METERS" at the temple is not in this clip, because film/bloom/temple_scale.json is missing.')
    for s in kit.SECTIONS: os.makedirs('%s/f/%s' % (work, s))
    r = subprocess.run([sys.executable, ASSEMBLE, '--frames', work + '/f', '--start', '0', '--end', '0', '--out', work + '/none'], env=kit.no_token(), capture_output=True, text=True)          # no frames: it only looks whether the fonts are there
    if r.returncode: sys.exit((r.stderr.strip() or 'film/assemble/assemble.py does not start').split('\n')[-1])
    env = kit.no_token(); lock = collections.defaultdict(threading.Lock); loaded = set()
    def load(s, name):
        """Brings one stored file here, once, and checks every picture in it. A damaged file is set aside in the store and its good pictures are stored again, so the next start renders only the bad ones."""
        with lock[name]:
            if name in loaded: return
            store = stores[s]; d = '%s/f/%s' % (work, s); fs = [f for f in have[s] if have[s][f] == name]; box = tempfile.mkdtemp(dir=work); p = store.get(name, box)
            if flight and not store.dir:
                digest = store.gh('api', store.files[name][2], '--jq', '.digest').strip()
                if digest != 'sha256:' + kit.sha(p):
                    raise ValueError('Flight archive checksum mismatch')
            try:
                with tarfile.open(p, 'r:') as t: [t.extract(m, box, filter='data') for m in t if m.name in {'%05d.png' % f for f in fs}]
            except (tarfile.TarError, OSError, EOFError) as e: print('%s does not open: %s' % (name, e), flush=True)
            os.remove(p); bad = {f: w for f in fs if (w := fault('%s/%05d.png' % (box, f), s, f, size))}
            if bad and flight:
                raise ValueError('Flight pictures require review. Original archives left in place.')
            if bad:
                damaged[name] = (s, bad)
                for r in kit.runs(set(fs) - set(bad)): kit.store_frames(store, s, kit.PIECE.fullmatch(name)[2], kit.unrun(r), box)
                store.rename(name, 'damaged.' + name)
            for f in fs:
                if f in asked and f not in bad: os.replace('%s/%05d.png' % (box, f), '%s/%05d.png' % (d, f))
            shutil.rmtree(box); loaded.add(name)
    def stretch(k):
        """A short stretch: load its frames, join them at every size, delete them. The disk never holds the whole film."""
        fs = groups[k]; mine = [(s, f) for s in kit.SECTIONS for f in fs if f in have[s]]
        for s, name in sorted({(s, have[s][f]) for s, f in mine}): load(s, name)
        for clip in clips if not damaged else []:
            kit.run([sys.executable, ASSEMBLE, '--frames', work + '/f', '--size', clip, '--list', ' '.join(map(str, fs)), '--out', '%s/%s.%04d.mp4' % (work, clip, k)] + (['--master', '%s/%s.10bit.%04d.mp4' % (work, clip, k)] if tens else []) + (['--strict'] if flight else []), env=env)
        for s, f in mine:
            if os.path.exists(p := '%s/f/%s/%05d.png' % (work, s, f)): os.remove(p)
        print('%s %d to %d, %.0f s so far' % ('checked' if damaged else 'joined', fs[0], fs[-1], time.time() - t0), flush=True)
    with ThreadPoolExecutor(2 if '3840x2160' in clips else int(E.get('JOIN_AT_ONCE', 3))) as ex: list(ex.map(stretch, range(len(groups))))
    if damaged:
        for name, (s, bad) in sorted(damaged.items()): kit.say('Damaged in the store, set aside as damaged.%s: %s %s' % (name, s, ', '.join('%d %s' % q for q in sorted(bad.items()))))
        kit.say('Start the workflow again with the same choices. It renders only these %d frames.' % sum(len(b) for _, b in damaged.values())); sys.exit(1)
    out.ensure('Clips %s %s' % (size, quality), 'Clips for review, and the film when it is finished. Seen only by people who can write to the repository, as long as this stays a draft.')
    suffix = revision(out)
    credit_file = 'CREDITS' + suffix + '.txt'
    open(work + '/' + credit_file, 'w').write(text)
    out.put(work + '/' + credit_file)
    part = '%s.%05d-%05d.%d' % (section, film[0], film[-1], step)
    for clip in [c + kind for c in clips for kind in ('', '.10bit')[:1 + tens]]:                      # the 10 bit film is the one to keep and to upload: no rings in the dark. The other one plays everywhere
        if flight and not clip.endswith('.10bit'): continue
        lst = work + '/list.txt'; open(lst, 'w').write(''.join("file '%s/%s.%04d.mp4'\n" % (work, clip, k) for k in range(len(groups)))); final = '%s/%s.%s.mp4' % (work, ('film' if full_film else 'review.' + part) + suffix, clip); cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst]
        if flight: cmd += flight_clip.score_args(film[0], len(film))
        elif whole: cmd += ['-ss', str(film[0] / spec.FPS), '-i', SOUND, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', *(['-tag:v', 'hvc1'] if clip.endswith('.10bit') else []), '-c:a', 'aac', '-b:a', '256k', '-t', str(len(film) / spec.FPS)]
        else: cmd += ['-vf', 'setpts=%d*PTS' % min(step, 12), '-r', str(spec.FPS), '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p']                        # a test with gaps: each picture stays long enough to look at
        kit.run(cmd + ['-metadata', 'title=One Petal', '-metadata', 'comment=Credits. %s The full list is in %s.' % (short, credit_file), '-movflags', '+faststart', final], env=env, stdin=subprocess.DEVNULL)
        if flight: flight_clip.verify(final, film[0], len(film))
        made.append(final); out.put(final)
        kit.say('%s: %d film frames, %.0f MB, %.0f minutes since the join began. It is in the release "%s", with %s.' % (os.path.basename(final), len(film), os.path.getsize(final) / 1e6, (time.time() - t0) / 60, out.tag, credit_file))
    if flight: return
    every = max(1, len(film) // 90) if whole else min(step, 12); sheets = work + '/sheets'                      # small contact sheets beside the clip, and the automatic report when no frame is skipped
    r = subprocess.run([sys.executable, ROOT + '/film/assemble/qa.py', made[0], '--sheets', sheets, '--every', str(every)], capture_output=True, text=True, env=env)
    if r.returncode: print('The automatic check of the clip did not finish (code %d), so its report and contact sheets are missing or incomplete.' % r.returncode, flush=True)
    if whole or r.returncode: kit.say('\n'.join('    ' + l for l in (r.stdout + r.stderr).splitlines() if full_film or not l.startswith('frames ')))
    from PIL import Image
    for q in sorted(glob.glob(sheets + '/*.png')): j = '%s.%s.jpg' % (made[0][:-4], os.path.basename(q)[:-4]); Image.open(q).convert('RGB').save(j, quality=88); out.put(j)

if __name__ == '__main__':
    kit.stop_together()
    try: {'render': render, 'join': join}.get((sys.argv[1:] or [''])[0], lambda: sys.exit(__doc__))()
    except subprocess.CalledProcessError as e: sys.exit('%s stopped with code %d. What it said stands above.' % (os.path.basename(e.cmd[1] if e.cmd[0] == sys.executable else e.cmd[0]), e.returncode))
