"""Turns a request into a balanced list of jobs, using measured seconds per frame. Every frame that is still missing goes into exactly one job.
python tools/plan.py --section all --step 48 --size 960x540 --quality draft          shows the plan
python tools/plan.py --prove                                                         proves, by numbers, that the whole film is covered"""
import argparse, collections, csv, json, os, re, struct, sys
import kit, data                 # kit comes first: it says what to do when a package is missing
import numpy as np
spec = kit.spec
MACHINES = 40                    # at most this many at once, as the owner asked on 25 December 2026. How many GitHub really gives at a time depends on the plan of the account: the others wait in line
JOB_HOURS = 1.7                  # planned length of the longest job. Frames may then take 3 times as long as measured: tools/job.py stops itself at 5.3 hours, and GitHub stops a job at 6
FRAME_HOURS = 4.5                # only for a single very slow frame: the most that its job may be planned for
JOBS = 256                       # GitHub takes no more for one start. A larger request gets longer jobs
SUPPORT_HOURS = 6                # a run on GitHub with more planned machine time than this needs the yes of GitHub Support. This line is ours: the terms name no number
SPEEDUP = 3.6                    # what 4 cores give over 1
PIECE_MINUTES, PIECE_FRAMES = 30, 40          # finished frames are stored in files of about this much work, so a lost machine loses little
FULL = 950                       # GitHub allows 1000 files in a release

def read_request(args=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); e = lambda n, d: os.environ.get(n) or d
    p.add_argument('--section', default=e('SECTION', 'all')); p.add_argument('--range', default=e('RANGE', ''), help='first-last film frame, both included'); p.add_argument('--step', default=e('STEP', '1'))
    p.add_argument('--size', default=e('SIZE', '3840x2160')); p.add_argument('--quality', default=e('QUALITY', 'final')); p.add_argument('--keep', default=e('KEEP', 'same'), help='finished frames to keep: same (made by this very code) or any (older code too)')
    p.add_argument('--machines', default=e('MACHINES', str(MACHINES))); p.add_argument('--github', action='store_true'); p.add_argument('--support-agreed', action='store_true', default=e('SUPPORT_AGREED', '') == 'true', help='GitHub Support has agreed to a load above %d machine hours' % SUPPORT_HOURS); p.add_argument('--prove', action='store_true'); a = p.parse_args(args)
    a.range = a.range.replace(' ', '')
    ok = {'section': '|'.join(['all', *kit.SECTIONS]), 'range': r'(\d{1,5}-\d{1,5})?', 'step': r'[1-9]\d{0,3}', 'size': r'[1-9]\d{1,3}x[1-9]\d{1,3}', 'quality': 'draft|final', 'keep': 'same|any', 'machines': r'[1-9]\d?'}
    for n, r in ok.items():
        if not re.fullmatch(r, getattr(a, n)): sys.exit('The value for "%s" is not usable. It must match: %s' % (n, r))
    w, h = map(int, a.size.split('x')); a.step, a.machines = int(a.step), min(int(a.machines), MACHINES)
    if w * 9 != h * 16 or w > 3840 or w % 2 or h % 2: sys.exit('The size must have the shape 16 to 9 and be at most 3840 wide.')
    if not kit.wanted(a.section, a.range, a.step): sys.exit('There are no frames of "%s" in that range.' % a.section)
    return a

class Times:
    """Seconds one frame takes on a 4 core machine: the table tools/timings.csv, corrected by frames that GitHub machines have already finished at this size."""
    def __init__(self, size, quality):
        self.setup, self.data, self.table, px = {}, {}, collections.defaultdict(list), lambda s: float(np.prod([int(v) for v in s.split('x')])); less = .35 if quality == 'draft' else 1.
        for r in csv.DictReader(l for l in open(os.path.join(kit.ROOT, 'tools', 'timings.csv')) if not l.startswith('#')):
            if r['frame'] == 'setup': self.setup[r['section']] = float(r['core_seconds'])
            elif r['frame'] == 'data': self.data[r['section']] = float(r['core_seconds']) * (px(size) / px(r['size']) * less if r['size'] else 1.)
            else: self.table[r['section']].append((int(r['frame']), max(1., float(r['core_seconds']) / SPEEDUP * px(size) / px(r['size']) * less)))
    def making(self, pack):
        """Seconds that one machine needs to make this scene data."""
        m = data.PLATES.fullmatch(pack); return self.setup['vegas-plates'] + self.data['vegas-plates'] / int(m[4]) if m else self.data.get(pack, 0.)
    def of(self, section, frames, done={}):
        """One factor per stored file: what its frames took over what the table says for these very frames. A file can mix quick and slow frames, so its average alone says nothing."""
        x, y = zip(*sorted(self.table[section])); t, k = np.interp(frames, x, y), {}
        for name in set(done.values()):
            m = kit.PIECE.fullmatch(name); fs = kit.frames_in(m); timed = int(m[7])
            if timed: r = float(np.clip(int(m[6]) / np.interp(fs[-timed:], x, y).sum(), .2, 6)); k.update((f, r) for f in fs if done.get(f) == name)
        return np.maximum(t * np.interp(frames, sorted(k), [k[f] for f in sorted(k)]) if k else t, .5)

def cut(cost, room):
    """Splits a row of frame costs into the fewest stretches that each fit in room, then evens them out. A frame that does not fit gets a stretch of its own. Returns the ends."""
    def ends(r):
        out, s = [], 0.
        for i, c in enumerate(cost):
            if s and s + c > r: out.append(i); s = 0.
            s += c
        return out + [len(cost)]
    n = len(ends(room)); lo, hi = min(max(cost), room), room
    for _ in range(24): mid = (lo + hi) / 2; lo, hi = (lo, mid) if len(ends(mid)) <= n else (mid, hi)
    return ends(hi)

def wall(lengths, machines):
    m = [0.] * machines
    for v in lengths: m[m.index(min(m))] += v
    return max(m)

def balance(todo, cost, setup, machines):
    """[(section, frames, seconds)], longest first, for the job length that finishes the whole request soonest. A job starts its scene program once, also when its frames have gaps."""
    limit, best = FRAME_HOURS * 3600, None
    for s in todo:                                           # an estimate never refuses a frame: it gets a job of its own and may take as long as a job can
        if n := sum(cost[s] + setup[s] > limit): kit.say('Warning: %d frames of %s are expected to take up to %.1f hours each. Each gets a job of its own.' % (n, s, max(cost[s]) / 3600))
        cost[s] = np.minimum(cost[s], limit - setup[s])
    pair = lambda c: max([*np.add(c[1:], c[:-1]), max(c)])     # room for two neighbouring frames: the first frame of a job is never timed, so a job with one frame teaches the next plan nothing
    most = JOB_HOURS * 3600; least = max(max(max(cost[s]) + setup[s] for s in todo), min(max(pair(cost[s]) + setup[s] for s in todo), most), 60)
    for room in [*np.geomspace(min(least, most), most, 40), *np.arange(most + 180, limit + 1, 180)]:
        if room > most and best: break                       # longer jobs only when GitHub would not take so many short ones
        jobs = []
        for s in todo:
            i = 0
            for j in cut(cost[s], room - setup[s]): jobs.append((s, todo[s][i:j], float(sum(cost[s][i:j]) + setup[s]))); i = j
        jobs.sort(key=lambda q: -q[2]); score = wall([q[2] for q in jobs], machines) + 20 * len(jobs)                       # a few seconds saved are not worth another machine
        if len(jobs) <= JOBS and (best is None or score < best[0]): best = (score, jobs, room)
    if best is None: sys.exit('This request needs more than %d jobs. Ask for one section at a time.' % JOBS)
    if best[2] > most: kit.say('GitHub takes %d jobs for one start, so jobs are planned for up to %.1f hours. They finish in time if frames take up to %.1f times as long as measured, not 3 times.' % (JOBS, best[2] / 3600, 320 * 60 / best[2]))
    return best[1]

def png_width(p): return struct.unpack('>I', open(p, 'rb').read(20)[16:20])[0] if os.path.exists(p) else 0
def still_views():
    """Name and width over the film width of every view the church needs as a clean picture, as film/vegas/hd/shot.py names them: VIEWS = dict(tight=(52.0, 1.12)). Since 26 December 2026 the church renders every frame directly and has none."""
    text = open(os.path.join(kit.ROOT, 'film', 'vegas', 'hd', 'shot.py')).read(); return re.findall(r'(\w+)=\([\d.]+, ([\d.]+)\)', (re.search(r'VIEWS = dict\((.*)', text) or [''] * 2)[1])
def plates(size, quality, frames):
    """The still camera of the church needs clean pictures of two views, each wider than the film. If the project does not hold them large enough, name the parts in which machines make them."""
    lo, hi = spec.BOUNDS[12], spec.BOUNDS[13]; d = os.path.join(kit.ROOT, 'film', 'vegas', 'data', 'plates'); W = int(size.split('x')[0]); views = still_views()
    if not any(lo <= f / spec.FPS <= hi for f in frames) or not views or all(png_width('%s/%s_%s.png' % (d, v, l)) >= round(W * float(k) / 16) * 16 for v, k in views for l in ('sky', 'lamp')): return []
    n = 8 if size == '3840x2160' and quality == 'final' else 2
    return ['vegas-plates-%s-%s-%dof%d' % (size, quality, i, n) for i in range(n)]

def review_wave(todo, cost, setup, machines, seconds, minimum=2):
    """One long, single-scene motion test. Share its consecutive frames by
    estimated work, including setup in the budget. Never add duplicate frames.
    Keep the ordinary planner for short, multi-scene or expensive jobs."""
    if len(todo) != 1 or machines < 2:
        return
    section, frames = next(iter(todo.items()))
    if len(frames) < 10 * machines or frames[-1] - frames[0] + 1 != len(frames):
        return
    work = np.cumsum(cost[section])
    start = setup[section]
    if work[-1] + machines * start > seconds:
        return
    # The nearest boundary at each multiple of a worker's fair share.
    edges = np.r_[0., work]
    cuts = np.searchsorted((edges[:-1] + edges[1:]) * .5,
                           np.linspace(0, work[-1], machines + 1))
    if np.min(np.diff(cuts)) < minimum:
        return
    jobs = [(section, frames[i:j], float(edges[j] - edges[i] + start))
            for i, j in zip(cuts, cuts[1:])]
    if max(j[2] for j in jobs) <= JOB_HOURS * 3600:
        return sorted(jobs, key=lambda j: -j[2])


def release_cost(frames, baseline, width=3840):
    """The first petal takes the whole temple scene. A final 1956 square
    crop took 46:09 including about 4:36 of setup in the four-core test.
    Scale the remaining seconds by the area of each actual window.
    From 294 to 305 add the second pass in flight as well.
    """
    from assemble import petal_flight as track
    cost = baseline.copy()
    for i, f in enumerate(frames):
        if not 270 <= f < 306:
            continue
        t = f / spec.FPS
        w = track.place(t)[2]
        n = np.ceil(w * width * track.canvas(t) * (1.6 if w < .05 else 1.2 if w < .15 else 1.))
        seconds = (2769 - 276) * (n / 1956) ** 2
        cost[i] = max(seconds, cost[i]) if f < 294 else seconds + cost[i]
    return cost


def checkpoints(section, frames, slow, each, native):
    """Minutes without a complete image and images per saved archive."""
    limit = int(20 + 6 * slow / 60)
    piece = int(np.clip(PIECE_MINUTES * 60 / each,
                        -(-len(kit.frames_of(section)) // 600), PIECE_FRAMES))
    if section == 'micro' and 135 in frames:
        # First contact with the cuticle covers an unusually large shadow
        # grid. Save the preceding pictures before this exposure begins.
        return max(limit, 120), 1
    if native and section == 'petal' and any(270 <= f < 306 for f in frames):
        # The attached petal may need six tiles. At 294 to 305 both views
        # must finish before any picture of the handoff can be written.
        # A retry for a single missing picture still needs that setup.
        return max(limit, 120), 1
    return limit, piece


def plan(a, listing, stored):
    """The jobs for a request, and the scene data that must be prepared first."""
    want = kit.wanted(a.section, a.range, a.step); T = Times(a.size, a.quality); todo, cost, setup, packs, kept = {}, {}, {}, {}, {}
    for s, fs in want.items():
        done = kit.finished(listing, s, a.keep); left = [f for f in fs if f not in done]; kept[s] = len(fs) - len(left)
        if left: todo[s], cost[s], setup[s], packs[s] = left, T.of(s, left, done), T.setup[s], kit.SECTIONS[s][3]
    native = os.environ.get('NATIVE_REVIEW') == 'true'
    if native and 'petal' in todo:
        cost['petal'] = release_cost(todo['petal'], cost['petal'], int(a.size.split('x')[0]))
        setup['petal'] = max(276, setup['petal'])
    jobs, prepare, slowest = [], [], {s: max(c) for s, c in cost.items()}
    per_frame = dict(zip(todo.get('petal', []), cost.get('petal', [])))
    wave = None
    if a.quality == 'draft' and len(todo) == 1:
        packaging = sum(T.making(n) for n in next(iter(packs.values())) if not data.stored(n, stored))
        wave = review_wave(todo, cost, setup, a.machines, SUPPORT_HOURS * 3600 - packaging)
    batch = (wave or balance(todo, cost, setup, a.machines)) if todo else []
    if native and 'petal' in todo:
        # Light is measured after the backgrounds. The independent layer
        # pass can then use all available workers, with setup still counted.
        layers = review_wave({'petal': todo['petal']}, cost, setup, a.machines, 240*3600, minimum=1)
        if layers:
            # The petal workers cannot run until the camera pass has finished.
            # Balance that pass by itself and give it all available workers.
            scenes = {s: fs for s, fs in todo.items() if s != 'petal'}
            batch = (balance(scenes, cost, setup, a.machines) if scenes else []) + layers
    for s, fs, sec in batch:
        p = packs[s] + (plates(a.size, a.quality, fs) if s == 'vegas' else []); each = (sec - setup[s]) / len(fs)
        slow = max(per_frame[f] for f in fs) if native and s == 'petal' else slowest[s]
        limit, piece = checkpoints(s, fs, slow, each, native)
        jobs.append(dict(name='%s %d to %d' % (s, fs[0], fs[-1]), section=s,
                         runs=' '.join(kit.runs(fs)), key=kit.key(s), limit=limit,
                         piece=piece, packs=' '.join(p), minutes=round(sec / 60, 1)))
        prepare += [q for q in p if q not in prepare and not data.stored(q, stored)]
    got = collections.Counter((j['section'], f) for j in jobs for f in kit.unrun(j['runs']))              # the proof: every missing frame once, no other frame
    assert got == collections.Counter((s, f) for s in todo for f in todo[s]), 'the plan does not cover the request exactly once'
    return want, todo, kept, jobs, prepare

def prove():
    a = read_request(['--section', 'all', '--range', '', '--step', '1', '--size', '3840x2160', '--quality', 'final']); want, todo, _, jobs, _ = plan(a, {}, {}); need = set()
    for f in range(spec.N):                                  # what film/assemble needs for each film frame, worked out from the fades, not from the section list
        t = f / spec.FPS; order = list(spec.SECTIONS); fade = [q for q in spec.FADES if q[2] <= t <= q[3]]
        if fade: need |= {(fade[0][0], f), (fade[0][1], f)}
        else: need.add((order[sum(t > q[3] for q in spec.FADES)], f))
        if spec.petal(t) is not None: need.add(('petal', f))
    got = [(j['section'], f) for j in jobs for f in kit.unrun(j['runs'])]
    for s in kit.SECTIONS: print('%-7s %4d frames asked, %4d planned in %2d jobs, %5.1f machine hours estimated' % (s, len(kit.frames_of(s)), sum(q[0] == s for q in got), sum(j['section'] == s for j in jobs), sum(j['minutes'] for j in jobs if j['section'] == s) / 60))
    print('%d jobs, longest %.1f hours, %.0f machine hours, about %.1f hours on %d machines' % (len(jobs), max(j['minutes'] for j in jobs) / 60, sum(j['minutes'] for j in jobs) / 60, wall([j['minutes'] / 60 for j in jobs], a.machines), a.machines))
    print('film frames %d, pictures planned %d, different pictures %d, needed for joining %d, needed but not planned %d' % (spec.N, len(got), len(set(got)), len(need), len(need - set(got))))
    assert len(got) == len(set(got)) == sum(len(kit.frames_of(s)) for s in kit.SECTIONS) and not need - set(got); print('covered: every frame once, overlaps included')

def native_review(a, hours, *, announce=True):
    """One full native pass by the owner, with assembly disabled by the workflow."""
    if os.environ.get('NATIVE_REVIEW') != 'true':
        return False
    if (not a.github or os.environ.get('OWNER_RUN') != 'true' or a.support_agreed or
            a.size != '1920x1080' or a.quality != 'final' or a.section != 'all' or
            a.range or a.step != 1 or a.keep != 'same' or a.machines != 40 or
            not 0 <= hours <= 90):
        sys.exit('The native test requires the owner, final 1080p, every frame of all scenes, matching code and up to 40 standard workers within the approved test plan.')
    if announce: kit.say('Owner requested a native 1080p test of the renderer on up to 40 machines. Only matching layers go into draft storage. No film will be joined. This is an owner decision, with no Support attestation.')
    return True

def main():
    a = read_request()
    if a.prove: return prove()
    F, D = {s: kit.frame_store(a.size, a.quality, s) for s in kit.wanted(a.section, a.range, a.step)}, kit.Store(kit.DATA_TAG)
    lists = {s: f.list() for s, f in F.items()}; want, todo, kept, jobs, prepare = plan(a, {n: t for l in lists.values() for n, t in l.items()}, D.list())
    if os.environ.get('NATIVE_REVIEW') == 'true' and a.github:
        # Validate the complete request before writing to any draft. Never
        # count these transfers as new ray tracing in the timing history.
        limit = sum(j['minutes'] for j in jobs) / 60 + 2
        limit += sum(map(Times(a.size, a.quality).making, prepare)) / 3600
        if native_review(a, limit, announce=False):
            from reuse import transfer
            saved = sum(transfer(s, todo.get(s, []), F[s]) for s in ('micro', 'vegas'))
            if saved:
                lists = {s: f.list() for s, f in F.items()}
                want, todo, kept, jobs, prepare = plan(a, {n: t for l in lists.values() for n, t in l.items()}, D.list())
    if absent := [s for s in todo if not os.path.exists(os.path.join(kit.ROOT, kit.SECTIONS[s][0]))]: sys.exit('Not in the project yet: %s. Choose another section.' % ', '.join(absent))
    if bad := sorted({g for s in todo for p in kit.SECTIONS[s][3] for g in data.gaps(p)}): sys.exit('\n'.join(bad))
    for p in prepare:
        if data.by_hand(p): sys.exit('The scene data "%s" is not in the release "%s" yet. %s' % (p, kit.DATA_TAG, data.PACKS[p]['why']))
    T = Times(a.size, a.quality); hours, making = sum(j['minutes'] for j in jobs) / 60, sum(map(T.making, prepare)) / 3600; longest = max([j['minutes'] for j in jobs] or [0])
    for s, l in lists.items():
        new = sum(-(-len(kit.unrun(r)) // j['piece']) for j in jobs if j['section'] == s for r in j['runs'].split()); old = [n for n in l if not n.startswith('%s.%s.' % (s, kit.key(s)))]
        if new + len(l) > FULL: sys.exit('The release "%s" holds %d files, this would make %d more, and GitHub allows 1000. %s' % (F[s].tag, len(l), new, ('%d of them are damaged or were made by older code. Delete these, and keep the others, whose names begin with "%s.%s.". With the program gh, in one line:\n'
            'gh release view %s --json assets --jq ".assets[].name" | grep -v "^%s\\.%s\\." | xargs -n1 gh release delete-asset %s --yes' % (len(old), s, kit.key(s), F[s].tag, s, kit.key(s), F[s].tag)) if old else 'Ask for fewer frames.'))
    kit.say('**Plan**: %s, step %d, %s, %s. %d pictures asked, %d already finished, %d to render.' % (a.section + (' frames ' + a.range if a.range else ''), a.step, a.size, a.quality, sum(map(len, want.values())), sum(kept.values()), sum(map(len, todo.values()))))
    if jobs: kit.say('Estimate: %.1f machine hours in %d jobs on up to %d machines, about %.1f hours in all, longest job %.1f hours. Scene data to prepare first: %s.' % (hours, len(jobs), a.machines, wall([j['minutes'] / 60 for j in jobs], a.machines), longest / 60, '%s. This is estimated to take %.1f machine hours more, once' % (', '.join(prepare), making) if prepare else 'none'))
    if os.environ.get('NATIVE_REVIEW') == 'true' and 'petal' in todo:
        # Include a conservative reservation for a single light worker.
        making += 2
        kit.say('Allow two additional machine hours for metering native frames. Petal jobs run only after that pass.')
    native = native_review(a, hours + making)
    if a.github and hours + making > SUPPORT_HOURS and not a.support_agreed and not native:
        kit.say('**Stopped before any machine renders.** This run is planned for about %.0f machine hours. Whether large renders are allowed on GitHub\'s free machines is a gray area, the terms name no number, and the penalty can fall on the whole account. Our own line is %d machine hours: above it, ask GitHub Support first (tools/README.md has the text). After a yes, start again and tick "GitHub Support has agreed to this load".' % (hours + making, SUPPORT_HOURS)); sys.exit(1)
    if a.github:
        for s, f in F.items(): f.ensure('Frames %s %s %s' % (s, a.size, a.quality), 'Finished frames of the film, kept only until the film is approved. Delete this draft then.')
        data.make_release(D)
    for j in jobs: print('  %-20s %5.0f min  %-28s files of %d  data: %s' % (j['name'], j['minutes'], j['runs'][:60], j['piece'], j['packs'] or 'none'))
    if a.github and os.environ.get('GITHUB_OUTPUT'):
        petal = [j for j in jobs if j['section'] == 'petal'] if native else []
        if native: jobs = [j for j in jobs if j['section'] != 'petal']
        with open(os.environ['GITHUB_OUTPUT'], 'a') as o:
            for k, v in dict(render=json.dumps(jobs), petal=json.dumps(petal), prepare=json.dumps(prepare), machines=a.machines, section=a.section, range=a.range, step=a.step, size=a.size, quality=a.quality, keep=a.keep).items(): o.write('%s=%s\n' % (k, v))
if __name__ == '__main__': main()
