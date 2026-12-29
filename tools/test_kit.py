"""Tests of the render kit itself, without GitHub and without the scenes. A few minutes. Needs git, gh and ffmpeg (bash tools/setup_cloud.sh join).
python tools/test_kit.py [NAME ...]        the names are at the end of this file. Without one: all of them"""
import collections, contextlib, glob, gzip, hashlib, http.server, io, json, os, re, runpy, shutil, signal, subprocess, sys, tarfile, tempfile, threading, time, urllib.parse, zipfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))

def stand_in(a):
    """Takes the place of a render program: --start --end --step --size --out. Like all of them it passes over a frame whose picture is there. FAULT says what goes wrong at which frame."""
    q = dict(zip(a[::2], a[1::2])); W, H = map(int, q['--size'].split('x')); F = json.loads(os.environ.get('FAULT', '{}'))
    for f in range(int(q['--start']), int(q['--end']), int(q['--step'])):
        p = '%s/%05d.png' % (q['--out'], f)
        if os.path.exists(p): continue
        w = F.get(str(f), ''); once = '%s/../once_%d' % (q['--out'], f)
        if w.endswith(' once'): w = '' if os.path.exists(once) else w[:-5]; open(once, 'w').close()
        if w == 'crash': sys.exit(9)
        if w == 'helper': subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(999)', q['--out']])           # like the blossom part, which starts itself again for a part of its frames
        if w in ('hang', 'helper'): time.sleep(999)
        if w == 'never': continue
        im = np.full((H, W, 3), 0 if w == 'black' else 140, np.uint8); im = im[::2, ::2] if w == 'size' else im
        Image.fromarray(im).save(p + '.tmp.png')
        if w == 'slow': time.sleep(1.5)                      # the church part writes 00996.png.tmp.png first, and at full size that takes a while
        os.replace(p + '.tmp.png', p)
if sys.argv[1:2] == ['--stand-in']: sys.exit(stand_in(sys.argv[2:]))

import kit, plan, job, data
starts = []
def stand_in_command(section, span, size, quality, threads, out): starts.append(span); a, b, s = map(str, (span[0], span[1] + 1, span[2])); return [sys.executable, __file__, '--stand-in', '--start', a, '--end', b, '--step', s, '--size', size, '--out', out]
kit.command = stand_in_command
if sys.argv[1:2] == ['--program']: sys.argv = sys.argv[2:]; runpy.run_path(os.path.join(HERE, sys.argv[0]), run_name='__main__'); sys.exit()       # a program of the kit as people start it, with the stand-in in place of the scenes
class All(dict):
    __contains__ = lambda s, k: True                       # a release that holds all scene data
def ended(f):
    try: f(); return ''
    except SystemExit as e: return str(e.code or '')

def ask(step=1, section='all', span=''): return plan.read_request(['--section', section, '--range', span, '--step', str(step), '--size', '3840x2160', '--quality', 'final', '--keep', 'same'])
def play(slow, looks, look=None):
    """Plans the film at 4K, renders it in thought on machines so much slower than the table, and plans again until nothing is left. looks: (section, step) before the whole film, on machines "look" times slower. Returns the names of the stored files, how many starts it took, and how many jobs the time limit stopped."""
    T = plan.Times('3840x2160', 'final'); cost = {s: dict(zip(kit.frames_of(s), T.of(s, kit.frames_of(s)))) for s in kit.SECTIONS}; store, clock, began, stopped = {}, 0, 0, 0
    final = slow
    for turn, (section, step) in enumerate(looks + [('all', 1)] * 6):
        slow = (look or final) if turn < len(looks) else final
        _, _, _, jobs, _ = plan.plan(ask(step, section), store, All())
        if not jobs: break
        began += step == 1; hours = 0
        for j in jobs:
            s, t, n, done = j['section'], T.setup[j['section']] * slow, j['piece'], []
            for f in kit.unrun(j['runs']):
                t += cost[s][f] * slow
                if t > 320 * 60: stopped += 1; break
                done.append(f)
            hours += t / 3600
            for r in kit.runs(done):
                for i in range(0, len(kit.unrun(r)), n):
                    g = kit.unrun(r)[i:i + n]; timed = g[1:] if g[0] == done[0] else g; a, b, st = re.split('[-/]', kit.runs(g)[0]); clock += 1
                    store['%s.%s.%05d-%05d.%s.%d.%d.0.tar' % (s, j['key'], int(a), int(b), st, round(sum(cost[s][f] * slow for f in timed)), len(timed))] = '%07d' % clock
        est = sum(j['minutes'] for j in jobs) / 60; print('  machines %.1f times slower, %s step %2d: %3d jobs, planned %5.0f h, really %5.0f h' % (slow, section, step, len(jobs), est, hours), flush=True)
    assert not jobs, 'the film is not complete after 6 starts'
    return store, began, stopped, est / hours

def test_plan():
    """The whole film at 4K on machines 1 to 3 times slower than the table, with and without a look first, also when only the look ran at full speed. One start must be enough, and no job may be stopped by the time limit."""
    for slow, looks, look in [(3, [('all', 48)], 1), (3, [('world', 16)], 1), (1, [], None), (1, [('all', 48)], None), (1, [('all', 12)], None), (1.5, [('all', 48)], None), (2, [], None), (2.5, [('bloom', 48)], None), (3, [], None), (3, [('all', 48)], None), (3, [('bloom', 48)], None)]:
        store, began, stopped, ratio = play(slow, looks, look); most = max(collections.Counter(n.split('.')[0] for n in store).values())
        print('  complete after %d start, %d jobs stopped by the limit, %d files, at most %d in one release' % (began, stopped, len(store), most)); assert began == 1 and stopped == 0 and most < plan.FULL / 2
        if looks == [('all', 48)] and not look: assert .8 < ratio < 1.25, 'the look did not correct the plan'

def test_draft():
    """A missing or public draft flag must stop the upload before it starts."""
    for status in ({}, {'isDraft': False}, {'isDraft': 'true'}, {'isDraft': True}):
        s = kit.Store('test-only')
        s.dir = None
        def view(*args):
            assert args[:2] == ('release', 'view') and 'isDraft' in args[-1]
            return json.dumps(status)
        s.gh = view
        try: s.release()
        except OSError as e:
            assert 'not a draft' in str(e) and s.at is None and status.get('isDraft') is not True
        else: assert status.get('isDraft') is True and s.at == status

    s.at = {'apiUrl': 'https://example.invalid/draft', 'isDraft': True}
    s.gh = lambda *args: 'false'
    try: s.check_write()
    except OSError: pass
    else: raise AssertionError('the release was no longer a draft')
    import unittest.mock
    failed = subprocess.CompletedProcess([], 1, b'', b'Not Found (HTTP 404)')
    with unittest.mock.patch('subprocess.run', return_value=failed):
        s = kit.Store('test')
        assert s.gh('release', 'view') is None
        for method in ('POST', 'PATCH', 'GET'):
            try: s.gh('api', '--method', method)
            except OSError: pass
            else: raise AssertionError('missing resource was treated as success')
    for status in (403, 422):
        text = 'HTTP %d https://example.invalid/file?temporary=private-test-marker' % status
        failed = subprocess.CompletedProcess([], 1, b'', text.encode())
        with unittest.mock.patch('subprocess.run', return_value=failed):
            try: s.gh('api', 'example', tries=1)
            except OSError as e:
                assert 'private-test-marker' not in str(e) and str(status) in str(e)
            else: raise AssertionError('a failed download was treated as success')

    for method in ('POST', 'PATCH'):
        s = kit.Store('private-test')
        s.at = dict(apiUrl='check', isDraft=True)
        refused = subprocess.CompletedProcess([], 1, b'', b'connection lost')
        closed = subprocess.CompletedProcess([], 0, b'false', b'')
        with unittest.mock.patch('subprocess.run', side_effect=[refused, closed]) as calls, unittest.mock.patch('time.sleep'):
            try: s.gh('api', '--method', method, 'example')
            except OSError as e: assert 'Draft release' in str(e)
            else: raise AssertionError('write retried after publication')
        assert calls.call_args.args[0][2] == 'check'

def test_camera_keys():
    """The camera drives four picture keys. The same meshes can still be used."""
    def keys():
        kit.key.cache_clear()
        return {s: kit.key(s) for s in kit.SECTIONS}, {s: data.list_name(s) for s in ('world','bloom','vegas')}
    original = kit.sha
    try:
        a, p = keys()
        for file, changed in (('assemble/petal_flight.py', {'world','petal','bloom','vegas'}),
                              ('assemble/petal_light.npy', {'petal'})):
            kit.sha = lambda f: 'changed' if f.endswith('film/'+file) else original(f)
            b, q = keys()
            assert p == q and {s for s in a if a[s] != b[s]} == changed
        kit.sha = lambda f: 'changed' if f.endswith('film/bloom/ptex.py') else original(f)
        _, q = keys()
        assert p['bloom'] != q['bloom']
    finally:
        kit.sha = original
        kit.key.cache_clear()

def test_wave():
    """A long draft motion test uses all requested workers once, with setup and data counted."""
    a = plan.read_request(['--section', 'vegas', '--size', '960x540', '--step', '1', '--quality', 'draft'])
    want, _, _, jobs, packs = plan.plan(a, {}, {})
    assert len(jobs) == a.machines == 40
    assert sorted(f for j in jobs for f in kit.unrun(j['runs'])) == want['vegas']
    hours = sum(j['minutes'] for j in jobs)/60 + sum(plan.Times(a.size, a.quality).making(p) for p in packs)/3600
    assert hours < plan.SUPPORT_HOURS
    costs = {'s': np.ones(440)}
    assert not plan.review_wave({'s': list(range(440))}, costs, {'s': 20}, 40, 1000)
    assert not plan.review_wave({'s': list(range(0, 880, 2))}, costs, {'s': 20}, 40, 2000)
    assert not plan.review_wave({'s': list(range(2))}, costs, {'s': 20}, 40, 2000)
    print('  %d unique frames in %d jobs, %.2f machine hours estimated' % (len(want['vegas']), len(jobs), hours))

def test_flight():
    """The tracked camera preserves the chosen shot, the release and the landing. Native light uses a complete and continuous set of scenes."""
    import native_light as n
    from assemble import petal_flight as track
    from assemble.flight_trials import flight_1
    from vegas import path as city
    assert n.SIZE == '1920x1080' and (n.HEIGHT, n.WIDTH, n.CELL) == (1080, 1920, 40)
    options = n.ingredients()
    assert np.allclose(sum(options.values()), 1)
    assert options['vegas'][810-n.FIRST] == .5
    assert np.all(options['vegas'][815-n.FIRST:] == 1.)
    assert options['world'][540-n.FIRST] == .5
    for t in np.arange(11.25, 53.60, 1/24):
        place = track.place(t)
        if t <= 11.75 or t >= 44.6: assert place == track.PM.place(t)
        if flight_1.A <= t <= flight_1.B: assert track.state(t) == flight_1.state(t)
        if 11.75 < t < 44.6:
            x, y, w = place
            assert min(x, 1-x, y*9/16, (1-y)*9/16) > .60*w > 0
            assert np.isfinite(track.canvas(t)) and track.canvas(t) >= 1.5
        if 33.4 <= t < 45:
            basis = np.stack(city.basis(city.cam(t)))
            assert np.allclose(basis@basis.T, np.eye(3), atol=1.e-10)
    field = np.ones((len(n.FRAMES), n.light.MH, n.light.MW, 3), np.float32)*.15
    table = n.table(field)
    assert np.array_equal(table['frame'], n.FRAMES)
    assert np.allclose(np.linalg.norm(table['sun'], axis=1), 1, atol=1.e-5)
    import pathlib, unittest.mock
    with tempfile.TemporaryDirectory() as root:
        store = kit.Store('test-light-retry')
        dest = pathlib.Path(root)
        name = 'light-test.npy'
        with unittest.mock.patch.object(n, 'maps', return_value=field) as meter:
            digest = n.metered(store, name, dest)
            assert n.metered(store, name, dest) == digest
            assert meter.call_count == 1
            table['frame'][0] = -1
            np.save(dest/name, table, allow_pickle=False)
            store.put(dest/name)
            try: n.metered(store, name, dest)
            except ValueError as e: assert 'Incomplete' in str(e)
            else: raise AssertionError('accepted an incorrect frame in a saved light table')
            table['frame'][0] = n.FIRST
            table['light'][9] = 0
            np.save(dest/name, table, allow_pickle=False)
            store.put(dest/name)
            try: n.metered(store, name, dest)
            except ValueError as e: assert 'Incomplete' in str(e)
            else: raise AssertionError('accepted a blank light measurement')
    print('  all tracked positions, 741 light samples and both dissolves checked')

def test_camera_sizes():
    """A distant or very near petal passes the same size check the renderer uses. Truncated, black and empty layers fail."""
    from assemble import petal_flight as track
    from check_frames import fault
    with tempfile.TemporaryDirectory() as work:
        path = work + '/layer.png'
        for f in (285, 401, 672, 693, 717, 724, 731, 780, 1015, 1170):
            t = f / kit.spec.FPS
            w = track.place(t)[2] * 1920 * track.canvas(t)
            n = int(np.ceil(w))
            if f == 724: assert n < 220
            for m, colour, ok in [(n, (255, 180, 200, 255), True),
                                  (int(w * .89), (255, 180, 200, 255), False),
                                  (n, (0, 0, 0, 255), False),
                                  (n, (255, 180, 200, 0), False)]:
                Image.new('RGBA', (m, m), colour).save(path)
                assert (fault(path, 'petal', f, '1920x1080') is None) == ok, (f, m, ok)
    print('  10 petal sizes, 30 faulty pictures rejected')

def test_frame():
    """Two frames that take 2.5 and 7 hours by the estimate get a job each, planned for 4.5 hours at the most. All other jobs stay under 1.7 hours."""
    of = plan.Times.of; plan.Times.of = lambda s, section, frames, done={}: np.array([{612: 9000., 640: 25000.}.get(f, 600.) for f in frames])
    try: _, _, _, jobs, _ = plan.plan(ask(1, 'world'), {}, All())
    finally: plan.Times.of = of
    print('  ' + ', '.join('%s: %.1f h' % (j['runs'].replace('/1', ''), j['minutes'] / 60) for j in jobs[:4])); long = [j for j in jobs if j['minutes'] > 1.7 * 60 + .1]; assert sorted(j['runs'] for j in long) == ['612-612/1', '640-640/1'] and max(j['minutes'] for j in jobs) == 4.5 * 60

def test_full():
    """After the film was made on machines 3 and 4 times slower, one missing frame can still be asked for. The real plan program is asked, not a part of it. A release full of old files names them, and only them."""
    base = os.environ['ONE_PETAL_STORE']; os.environ['ONE_PETAL_STORE'] = base + '_full'
    def asked(*a):
        with contextlib.redirect_stdout(io.StringIO()) as o: sys.argv = ['plan.py', '--section', 'bloom', '--size', '3840x2160', '--quality', 'final', '--keep', 'same', *a]; e = ended(plan.main)
        return e, o.getvalue()
    for slow in 3, 4:
        shutil.rmtree(base + '_full', True); store, _, _, _ = play(slow, [('all', 48)])
        for n in store: d = kit.frame_store('3840x2160', 'final', n.split('.')[0]).dir; os.makedirs(d, exist_ok=True); open(d + '/' + n, 'w').close()
        d = kit.frame_store('3840x2160', 'final', 'bloom').dir; gone = max(n for n in store if n.startswith('bloom.')); one = '%d-%d' % (2 * (int(gone.split('.')[2][:5]),)); os.remove(d + '/' + gone); e, o = asked('--range', one); print('  %d files, one taken away: %s' % (len(store), o.split(chr(10))[0])); assert not e and '1 to render' in o, (e, o)
    now = len(os.listdir(d)); [open('%s/bloom.0123abcd.%05d-%05d.1.1.1.0.tar' % (d, f, f), 'w').close() for f in range(plan.FULL - now + 1)]; open(d + '/damaged.' + gone, 'w').close(); e, _ = asked('--range', one); print('  a full release: ' + e.replace(chr(10), chr(10) + '    ')); assert '%d of them' % (plan.FULL - now + 2) in e
    line = e.split(chr(10))[1].split('|')[1].strip(); left = subprocess.run(['bash', '-c', 'ls "%s" | %s' % (d, line)], capture_output=True, text=True).stdout.split(); assert len(left) == plan.FULL - now + 2 and not any(n.startswith('bloom.' + kit.key('bloom')) for n in left)
    shutil.rmtree(base + '_full'); os.environ['ONE_PETAL_STORE'] = base

def render(runs, faults, limit=60, piece=5, section='micro'):
    job.LIMIT = limit; os.environ.update(SECTION=section, RUNS=runs, SIZE='64x36', QUALITY='draft', PIECE=str(piece), FAULT=json.dumps(faults)); return ended(job.render)
def micro(): return kit.frame_store('64x36', 'draft', 'micro')
def missing(span): os.environ.update(SECTION='micro', RANGE=span, STEP='1', KEEP='same'); want, todo, _, _, _ = plan.plan(plan.read_request([]), micro().list(), All()); return kit.tell(todo.get('micro', []))

def test_render():
    """One bad frame costs only itself, a picture that is still being written is left alone, and a job with gaps starts its program once."""
    assert job.space_capacity(2 * 1024**3, '3840x2160', 40) < 40
    assert 40 <= job.space_capacity(4 * 1024**3, '3840x2160', 40) < 321
    assert job.space_capacity(12 * 1024**3, '3840x2160', 40) >= 321
    import unittest.mock
    with tempfile.TemporaryDirectory() as d, unittest.mock.patch.dict(os.environ, ONE_PETAL_STORE=d):
        starts.clear()
        with unittest.mock.patch.object(job, 'space_capacity', return_value=6):
            assert not render('1380-1391/1', {}, piece=5, section='cosmos')
            assert starts == [(1380,1384,1), (1385,1389,1), (1390,1391,1)]
        with unittest.mock.patch.object(job, 'space_capacity', return_value=0):
            assert render('1392-1396/1', {}, piece=5, section='cosmos')
            assert len(starts) == 3
    e = render('100-139/1', {'105': 'crash', '111': 'crash once', '117': 'black once', '122': 'size', '130': 'never', '131': 'crash', '132': 'crash'}); print('  ' + e); assert missing('100-139') == '105, 122, 130-132', missing('100-139')
    e = render('140-149/1', {'143': 'hang'}, .1); print('  ' + e); assert missing('140-149') == '143' and 'Stuck: 143' in e
    t = time.time(); e = render('150-189/1', {str(f): 'crash' for f in range(150, 190)}); print('  a program that never works is given up after %.0f s' % (time.time() - t)); assert e and time.time() - t < 60 and 'setup_cloud.sh micro' in e
    e = render('0-19/1', {str(f): 'slow' for f in range(20)}, piece=1); assert not e and not missing('0-19'), e; print('  20 slowly written pictures, one to a file: all stored')
    starts.clear(); e = render('20-24/1 26-49/1 60-99/4', {'33': 'crash'}); assert starts == [(20, 96, 1), (34, 96, 1), (33, 33, 1)] and e.startswith('Not finished: micro 33.') and missing('20-49') == '25, 33', (starts, e); print('  frames with gaps: one start, and two more for the frame that crashes')

def test_damage():
    """A stored file that is cut off, one with a black picture and one that does not open: the join names them, keeps the good pictures, and the next plan has only the bad ones."""
    assert not render('190-209/1', {}); d = micro().dir; fs = sorted(glob.glob(d + '/micro.*.0019*.tar') + glob.glob(d + '/micro.*.0020*.tar')); assert len(fs) == 4
    b = open(fs[0], 'rb').read(); open(fs[0], 'wb').write(b[:len(b) // 2]); assert missing('190-209') == '190-194'; assert not render('190-194/1', {})                    # too short: seen without opening it
    b = bytearray(open(fs[1], 'rb').read()); b[:512] = b'x' * 512; open(fs[1], 'wb').write(b)
    with tempfile.TemporaryDirectory() as t:
        with tarfile.open(fs[2]) as a: a.extractall(t, filter='data')
        Image.new('RGB', (64, 36)).save(t + '/00202.png'); n = os.path.basename(fs[2]); os.remove(fs[2]); kit.store_frames(micro(), 'micro', n.split('.')[1], list(range(200, 205)), t)
    os.environ.update(SECTION='micro', RANGE='190-209', STEP='1', KEEP='same', CLIP_SIZES='64x36'); assert ended(job.join) == '1' and missing('190-209') == '195-199, 202', missing('190-209')
    assert not render('195-199/1 202-202/1', {}) and not ended(job.join); c = os.listdir(kit.Store('clips-64x36-draft').dir); print('  in the release of the clips: ' + ', '.join(sorted(c))); assert len(c) == 3 and 'CREDITS.txt' in c and any(n.endswith('.sheet_00.jpg') for n in c)

def test_bytes():
    """A stored picture with one changed byte and the same length. It opens and looks fine, only its own checksum tells."""
    assert not render('215-219/1', {}); d = micro().dir; n = next(q for q in os.listdir(d) if '.00215-' in q)
    with tempfile.TemporaryDirectory() as t:
        with tarfile.open(d + '/' + n) as a: a.extractall(t, filter='data')
        p = t + '/00218.png'; im = (90 + np.random.default_rng(3).integers(0, 3, (36, 64, 3)).cumsum(0)).astype(np.uint8); Image.fromarray(im).save(p); good = open(p, 'rb').read(); found = 0
        for k in range(200, len(good) - 200):                # look for a byte that can change without Pillow's load() noticing
            open(p, 'wb').write(good[:k] + bytes([good[k] ^ 64]) + good[k + 1:])
            try: found = int((np.asarray(Image.open(p)) != im).any(-1).sum())
            except Exception: continue
            if found: break
        assert found; print('  byte %d of %d changed: the picture opens, and %d of its %d points are wrong' % (k, len(good), found, 64 * 36)); os.remove(d + '/' + n); kit.store_frames(micro(), 'micro', n.split('.')[1], list(range(215, 220)), t)
    os.environ.update(SECTION='micro', RANGE='215-219', STEP='1', KEEP='same', CLIP_SIZES='64x36'); assert ended(job.join) == '1' and missing('215-219') == '218', missing('215-219'); print('  named, and only this picture is planned again')

def test_empty():
    """A range in which the part has no frames ends with a sentence."""
    os.environ.update(SECTION='cosmos', RANGE='200-300', STEP='1', SIZE='64x36', QUALITY='draft', KEEP='same', CLIP_SIZES='64x36'); e = ended(job.join); print('  ' + e); assert e == 'There are no frames of "cosmos" in that range.'

def test_scale():
    """The scale bar at the temple needs a file. Without it the join says that the bar is missing, once, and only for a clip that shows the temple."""
    def said(span):
        os.environ.update(SECTION='bloom', RANGE=span, STEP='1', SIZE='64x36', QUALITY='draft', KEEP='same', CLIP_SIZES='64x36')
        with contextlib.redirect_stdout(io.StringIO()) as o: e = ended(job.join)
        assert not e, e; return o.getvalue().count('temple_scale.json')
    assert not render('330-334/1 380-384/1', {}, section='bloom'); real = getattr(job, 'SCALE', ''); job.SCALE = os.environ['RUNNER_TEMP'] + '/no such file'; a, b = said('380-384'), said('330-334'); job.SCALE = __file__; c = said('380-384'); job.SCALE = real
    print('  temple without the file: %d line, before the temple: %d, with the file: %d' % (a, b, c)); assert (a, b, c) == (1, 0, 0)

def test_stop():
    """Ctrl-C, as a terminal sends it, and a normal stop: the scene program and what it started end too, and so does the join. No temporary folder stays."""
    base = tempfile.mkdtemp(dir=os.environ['RUNNER_TEMP']); mine = lambda: [l for l in subprocess.run(['ps', '-axww', '-o', 'pid=,args='], capture_output=True, text=True).stdout.splitlines() if base in l]
    os.environ.update(SIZE='64x36', QUALITY='draft', KEEP='same', CLIP_SIZES='1920x1080', STEP='1', SECTION='micro', RANGE='100-147', RUNS='100-147/1', PIECE='48', FAULT='{}'); assert not ended(job.render)
    for what, number, whole in ('render', signal.SIGINT, True), ('render', signal.SIGTERM, False), ('join', signal.SIGTERM, False):
        store = base + '/store' if what == 'render' else os.environ['ONE_PETAL_STORE']
        p = subprocess.Popen([sys.executable, __file__, '--program', 'job.py', what], env=dict(os.environ, RUNNER_TEMP=base, ONE_PETAL_STORE=store, FAULT='{"103": "helper"}'), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); t = time.time()
        while len(mine()) < 2 and time.time() - t < 60: time.sleep(.05)              # the program, and the helper that it started
        n = len(mine()); assert n >= 2, mine(); time.sleep(.5); os.killpg(p.pid, number) if whole else os.kill(p.pid, number); code = p.wait(60); time.sleep(.5); left = mine(); folders = [q for q in os.listdir(base) if q != 'store']
        for l in left: os.kill(int(l.split()[0]), signal.SIGKILL)
        print('  %s, %s: %d programs were running, %d are left, %d temporary folders, code %d' % (what, signal.Signals(number).name, n, len(left), len(folders), code)); assert not left and not folders and code == 128 + number

class GitHub(http.server.BaseHTTPRequestHandler):
    """The few answers of GitHub that the kit needs, with a small allowance of requests an hour. An hour is 6 seconds here."""
    protocol_version, base, files, C, allow = 'HTTP/1.1', 'http://api.github.localhost', {}, collections.Counter(), 25
    def log_message(s, *a): pass
    def out(s, code, v): b = v if isinstance(v, bytes) else json.dumps(v).encode(); s.send_response(code); s.send_header('Content-Type', 'application/octet-stream' if isinstance(v, bytes) else 'application/json'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def asset(s, i): n, b = s.files[i]; return dict(id=i, name=n, state='uploaded', size=len(b), url='%s/repos/o/r/releases/assets/%d' % (s.base, i), created_at='2026-01-01T00:00:%02dZ' % (i % 60))
    def do(s):
        C = s.C; path, _, query = s.path.replace(s.base, '').partition('?'); name = urllib.parse.parse_qs(query).get('name', [''])[0]; body = s.rfile.read(int(s.headers.get('Content-Length') or 0)); now = time.time()
        if now > C['reset']: C['reset'], C['used'] = int(now) + 6, 0
        if path == '/rate_limit': return s.out(200, dict(resources=dict(core=dict(remaining=max(0, s.allow - C['used']), reset=C['reset']))))
        if path == '/graphql': C['graphql'] += 1; return s.out(200, dict(data=dict(repository=dict(release=dict(databaseId=1, isDraft=True)))))
        # Force a real refusal once even if the host is too slow to spend
        # the entire allowance in a six-second test window.
        if C['reject_once']:
            C['reject_once'] = 0
            C['used'], C['reset'] = s.allow, int(now) + 1
        C['used'] += 1; C['asked'] += 1
        if C['used'] > s.allow: C['refused'] += 1; return s.out(403, dict(message='API rate limit exceeded for installation.'))
        q = re.fullmatch('/repos/o/r/releases/assets/([0-9]+)', path)
        if q and s.command == 'GET': return s.out(200, s.files[int(q[1])][1])
        if q and s.command == 'PATCH': s.files[int(q[1])][0] = json.loads(body)['name']; return s.out(200, s.asset(int(q[1])))
        if q and s.command == 'DELETE': del s.files[int(q[1])]; return s.out(200, {})
        if path == '/up' and s.command == 'POST' and name in [v[0] for v in s.files.values()]: return s.out(422, dict(message='Validation Failed', errors=[dict(resource='ReleaseAsset', code='already_exists', field='name')]))
        if path == '/up' and s.command == 'POST' and C['silent'] and C['id'] == C['silent']:
            C['silent'], C['reject_once'] = 0, 1
            time.sleep(60)
            s.close_connection = True
            return
        if path == '/up' and s.command == 'POST': C['id'] += 1; s.files[C['id'] + 1000] = [name, body]; return s.out(201, s.asset(C['id'] + 1000))
        if path == '/repos/o/r/releases/1': return s.out(200, dict(id=1, tag_name='x', name='x', draft=True, url=s.base + path, upload_url=s.base + '/up{?name,label}', assets=[s.asset(i) for i in s.files]))
        if path == '/repos/o/r/releases/1/assets': return s.out(200, [s.asset(i) for i in s.files] if 'page=2' not in query else [])
        s.out(404, dict(message='Not Found'))
    do_GET = do_POST = do_PATCH = do_DELETE = do

def test_hour():
    """The real program gh against a stand-in for GitHub that refuses after 25 requests and leaves one upload without an answer: storing, joining and setting aside go on and lose nothing."""
    kept = {k: os.environ.pop(k, None) for k in ('ONE_PETAL_STORE', 'GITHUB_REPOSITORY')}; srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), GitHub); threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ.update(GITHUB_RUN_ID='1234', GITHUB_RUN_ATTEMPT='2', GH_HOST='github.localhost', GH_REPO='github.localhost/o/r', GH_TOKEN='stand-in', HTTP_PROXY='http://127.0.0.1:%d' % srv.server_port, http_proxy='http://127.0.0.1:%d' % srv.server_port, NO_PROXY='', no_proxy='', GH_CONFIG_DIR=tempfile.gettempdir(), GITHUB_ACTIONS='true'); C = GitHub.C; C['silent'] = 3; kit.PATIENCE = 5
    t = time.time(); assert not render('20-199/1', {}); assert not C['silent']; print('  one upload hung and was tried again, %.0f s in all' % (time.time() - t)); n = len(GitHub.files); print('  stored %d files with %d requests, %d refused' % (n, C['asked'], C['refused'])); assert n == 36 and C['refused']
    s, p = micro(), os.path.join(os.environ['RUNNER_TEMP'], 'x.txt')
    open(p, 'w').write('one')
    s.put(p)
    s.put(p)
    open(p, 'w').write('two')
    try: s.put(p)
    except FileExistsError: pass
    else: raise AssertionError('replaced a different file of the same size')
    s.list()
    assert open(s.get('x.txt', tempfile.mkdtemp(dir=os.environ['RUNNER_TEMP']))).read() == 'one'
    print('  identical retries are safe and different files are kept')
    C['used'] = 0; C['reject_once'] = 1; C['asked'] = C['refused'] = 0; os.environ.update(SECTION='micro', RANGE='20-199', STEP='1', CLIP_SIZES='64x36 128x72', KEEP='same'); assert not ended(job.join); print('  joined two sizes from %d files in 7 releases with %d requests, %d refused' % (n, C['asked'] - C['refused'], C['refused'])); assert C['asked'] - C['refused'] <= n + 32 + 5 and C['refused']
    saved = {name: blob for name, blob in GitHub.files.values() if '.r1234-2.' in name}
    assert 'CREDITS.r1234-2.txt' in saved and sum(k.endswith('.mp4') for k in saved) == 2
    collision = os.path.join(os.environ['RUNNER_TEMP'], 'CREDITS.r1234-2.txt')
    open(collision, 'w').write('do not replace the earlier credits')
    try: kit.Store('clips-64x36-draft').put(collision)
    except FileExistsError: pass
    else: raise AssertionError('an old review could be replaced')
    assert all(saved.get(k, v) == v for k, v in GitHub.files.values())
    i = next(i for i, v in GitHub.files.items() if '.00050-' in v[0]); GitHub.files[i][1] = b'x' * len(GitHub.files[i][1]); assert ended(job.join) == '1' and GitHub.files[i][0].startswith('damaged.') and missing('20-199') == '50-54'; print('  the damaged file is set aside')
    srv.shutdown(); os.environ.update({k: v for k, v in kept.items() if v})

x = lambda *a: ''.join(a)                                # keeps the made-up secrets of these tests in pieces, so that the check does not find them in this file
class Sample:
    """A small made-up project in a Git folder of its own, with the check in it. "zorbel" counts as the name of an assistant there."""
    def __init__(s, *files):
        s.top = tempfile.mkdtemp(dir=os.environ['RUNNER_TEMP']); [os.makedirs(s.top + d) for d in ('/tools', '/film/assets')]
        t = open(HERE + '/public_check.py').read(); assert t.count('NAMES = {') == 1; open(s.top + '/tools/public_check.py', 'w').write(t.replace('NAMES = {', 'NAMES = {%r, ' % hashlib.sha256(b'zorbel').hexdigest()[:8]))
        s.put('film/assets/SOURCES.csv', 'file,source page,license,credit line\nx/data/tree_1..3.npy,own work,own work,\nmusic/voice/original/*.mp3,https://voices.example.com,terms,Voices\n')
        s.git('init', '-q'); s.git('config', 'user.name', 'One Petal'); s.git('config', 'user.email', x('123+someone', '@', 'users.noreply.github.com')); s.git('add', '-A'); s.git('commit', '-qm', 'one')
    def git(s, *a): return subprocess.run(['git', '-c', 'commit.gpgsign=false', *a], cwd=s.top, check=True, capture_output=True, text=True).stdout
    def put(s, f, v): p = s.top + '/' + f; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(v if isinstance(v, bytes) else v.encode())
    def credit(s, *files): s.put('film/assets/SOURCES.csv', open(s.top + '/film/assets/SOURCES.csv').read() + ''.join('%s,own work,own work,%s' % (re.sub('^film/', '', f), chr(10)) for f in files))
    def check(s, words='', **env): r = subprocess.run([sys.executable, 'tools/public_check.py'], cwd=s.top, capture_output=True, text=True, env={**{k: v for k, v in os.environ.items() if k != 'CI'}, 'PRIVATE_WORDS': words, **env}); assert not r.stderr, r.stderr; return r.returncode, r.stdout
    def named(s, files, rule, words=''):
        """Every one of the files is a problem of this kind: lying in the folder, staged only, and taken out by a later commit."""
        for f, v in files.items(): s.put(f, v)
        for when in '', ' (staged, and not the file you see in the folder)', ' (in an earlier commit)':
            code, o = s.check(words); missed = [f for f in files if 'PROBLEM %s: %s%s\n' % (rule, f, when) not in o]; assert code == 1 and not missed, ('not named%s' % when, missed, o)
            if not when: s.git('add', '-A'); [os.remove(s.top + '/' + f) for f in files]
            elif 'staged' in when: s.git('commit', '-qm', 'two'); s.git('add', '-A'); s.git('commit', '-qm', 'three')
        print('  %d files, in the folder, staged, and in an earlier commit: all named' % len(files))

def test_keys():
    """Forms of keys that passed before: signed addresses of two kinds, keys that begin with sk_live_ and npm_, and the address of a chat webhook. Paths of a Windows machine. Links to a work session and to a chat."""
    long = 'aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3z'; p = Sample()
    p.named({'a.txt': x('https://store.example.com/map.tif?sv=2026&si', 'g=', long, '%3D'), 'b.txt': x('sk_li', 've_', long[:24]), 'c.txt': x('np', 'm_', long + 'ab'), 'd.txt': x('https://hooks.sla', 'ck.com/services/', 'T0/B0/', long[:20]), 'e.txt': x('https://store.example.com/map.tif?X-Amz-Sig', 'nature=', '0123456789abcdef' * 4), 'f.bin': b'\0' * 99 + x('https://a.example/?si', 'g=', long, long).encode() + b'\0' * 99}, 'key')
    Sample().named({'w.txt': x('hdnts=exp=1700000000~acl=/*~hm', 'ac=', '0123456789abcdef' * 4)}, 'key'); Sample().named({'w1.txt': x('C:\\Us', 'ers\\jane\\film'), 'w2.json': x('{"at": "d:\\\\Us', 'ers\\\\jane.sample\\\\film"}'), 'w3.md': x('C:/Us', 'ers/jane/film')}, 'path of a private machine')
    Sample().named({'g.txt': x('https://work.example.com/code/ses', 'sion_', long[:24]), 'h.md': x('see https://talk.example.com/ch', 'at/0a1b2c3d-1111-2222-3333-444455556666')}, x('link to a work ses', 'sion or chat'))
    q = Sample(); q.put('fine.txt', 'https://example.com/share/pictures/ https://example.com/c/readme https://example.com/map?design=0123456789012345678901234 npm_config_cache c:\\users guide'); code, o = q.check(); assert code == 0, o; print('  ordinary addresses pass')

def test_kinds():
    """Pictures and archives of every kind need a line in SOURCES.csv, wherever they lie, and are listed for a person to look at."""
    noise = bytes(np.random.default_rng(1).integers(0, 256, 4000, np.uint8)); p = Sample(); fs = {f: noise for f in ('film/x/church.jpg', 'film/x/church.avif', 'film/x/church.jp2', 'film/ref.tar.gz', 'film/ref.7z', 'film/x/no_ending', 'home.bin')}; fs['film/x/drawing.svg'] = '<svg/>'
    p.put('film/x/data/tree_2.npy', noise); code, o = p.check(); assert code == 0 and re.search('^(  |look at it before publishing: )film/x/data/tree_2.npy$', o, re.M), o
    for f, v in fs.items(): p.put(f, v)
    code, o = p.check(); assert all(re.search('^(  |look at it before publishing: )' + re.escape(f) + ('( .packed, not opened.)' if '.tar' in f or '.7z' in f else '') + '$', o, re.M) for f in fs), o; p.named(fs, 'no line in film/assets/SOURCES.csv')

def test_voices():
    """The recordings, a mix that holds them, and a film with them, under whatever name and also under a wrong ending or in an archive: always a problem, also when SOURCES.csv has a line for them. The finished .gitignore hides all of them."""
    wav = b'RIFF\x24\0\0\0WAVEfmt '; fs = {f: wav + f.encode() for f in ('film/music/film.wav', 'film/music/mix_together.wav', 'film/music/voice_together.wav', 'film/music/voice/mix_three.wav', 'film/music/voice/voice_three.flac', 'film/music/voice/original/first_1.mp3', 'one-petal-voice-together.mp3',
          'one-petal.mp4', 'film.3840x2160.mp4', 'film/music/together.wav', 'film/music/final_mix.wav', 'film/music/voice/first_1.mp3', 'film/music/take.m4a', 'film/music/take.ogg', 'home.wav', 'film/x/end.mov', 'film/x/end.MKV', 'film/x/end.webm')}
    wrong = {'film/music/voice/first_2.dat': b'ID3\4\0\0' + bytes(50), 'film/music/voice/first_3.bin': b'\xff\xfb\xb4\x64' + bytes(50), 'film/x/together': wav, 'film/x/ending.bin': b'\0\0\0\x20ftypisom' + bytes(50)}; rule = 'the voices never go into Git or onto GitHub. No film and no sound does, except score.wav and hall.wav'
    q = Sample(); q.credit(*fs, *wrong); q.named({**fs, **wrong}, rule); z = io.BytesIO(); a = zipfile.ZipFile(z, 'w'); a.writestr('takes/first_1.mp3', b'ID3'); a.close(); q.credit('film/x/all.zip'); q.put('film/x/all.zip', z.getvalue()); o = q.check()[1]; assert 'PROBLEM %s: film/x/all.zip, inside it takes/first_1.mp3\n' % rule in o, o
    p = Sample(); [p.put(f, wav) for f in ('film/music/score.wav', 'film/music/voice/hall.wav')]; p.credit('film/music/score.wav', 'film/music/voice/hall.wav'); code, o = p.check(); assert code == 0 and o.count('listen to it') == 2, o; row = open(p.top + '/film/assets/SOURCES.csv').read(); num = row.replace('music/score.wav,own work,own work,', 'music/score.wav,own work,own work,,,' + hashlib.sha256(wav).hexdigest()); assert num != row; p.put('film/assets/SOURCES.csv', num); assert p.check()[0] == 0; p.put('film/music/score.wav', wav + b'voices'); code, o = p.check(); assert code == 1 and 'PROBLEM not the sound that was checked' in o and o.count('PROBLEM') == 1, o; p.put('film/music/score.wav', wav); p.put('film/assets/SOURCES.csv', row); print('  a score.wav that is not the checked one is a problem'); p.git('add', '-A'); p.git('commit', '-qm', 'two'); print('  the score and the hall pass, and a person is asked to listen to them')
    shutil.copy(HERE + '/gitignore.txt', p.top + '/.gitignore'); [p.put(f, v) for f, v in {**{f: v for f, v in fs.items() if 'MKV' not in f}, 'my film.mp4': b'\0', 'film/music/voice/original/notes.txt': 'x'}.items()]
    assert p.git('status', '--short', '-uall').split() == ['??', '.gitignore'], p.git('status', '--short', '-uall'); assert p.check()[0] == 0; print('  "git add" passes over all of them')

def test_talk():
    """A commit whose text names an assistant and links to a work session, written by an assistant, and a branch and a tag named after one: listed for a person, counted in the last line, and no problem. The same in a file, in its name or folder, or in the text inside a picture is a problem."""
    p = Sample(); link = x('https://work.example.com/code/ses', 'sion_', '01AbCdEf23456789GhJk'); p.git('commit', '-q', '--allow-empty', '-m', 'note\n\nMade-With: Zorbel\nSes' + 'sion: ' + link, '--author', x('Zorbel <', 'noreply', '@', 'zorbel.example>')); h = p.git('log', '-1', '--format=%h').strip(); p.git('tag', '-a', 'v1', '-m', 'by zorbel')
    code, o = p.check(); last = o.strip().split('\n')[-1]; print('  ' + last); lines = [l for l in o.split('\n') if h in l]; assert code == 0 and 'PROBLEM' not in o, o
    for w in 'text of commit %s holds a link to a work ses' % h, 'text of commit %s names an assistant' % h, 'author of commit %s carries the name of an assistant' % h, 'text of the tag refs/tags/v1 names an assistant': assert w in o, (w, o)
    assert 'FOR A PERSON TO LOOK AT' in o and re.search('0 problems, and [1-9][0-9]* things for a person to look at .4 about', last), last; assert link not in o, 'the link itself is printed'
    p.git('branch', 'zorbel/fix-church'); p.git('tag', 'light-zorbel'); code, o = p.check(); assert code == 0 and re.search('things for a person to look at .6 about', o), o
    for w in 'heads/zorbel/fix-church', 'tags/light-zorbel': assert 'the name of refs/%s holds the name of an assistant' % w in o, (w, o)
    from PIL import PngImagePlugin; b, info = io.BytesIO(), PngImagePlugin.PngInfo(); info.add_text('Comment', 'drawn by Zorbel'); Image.new('RGB', (8, 8)).save(b, 'PNG', pnginfo=info)
    Sample().named({'note.txt': 'made with zorbel', 'ZORBEL.md': '@AGENTS.md', '.zorbel/settings.json': '{}', 'film/x/askZorbel.py': '', 'film/x/data/tree_1.npy': b.getvalue()}, 'name of an assistant')

def test_ignore():
    """What the finished .gitignore lets through and what it hides, asked from "git add" itself."""
    show = 'film/assets/SOURCES.csv film/assets/fonts/A.ttf film/vegas/data/city.npz film/world/wg/data_giza.npz film/music/score.wav film/music/voice/hall.wav film/music/voice/mix.py film/bloom/temple_scale.json film/world/pc/data/paris.npz film/world/pc/data/canyon.npz tools/cosmos.pack.json .gitignore'.split()
    hide = 'BUILD-NOTES.md film/music/voice/original/a_1.mp3 film/cosmos/data/sky.json film/cosmos/old_simple/x.py film/micro/old_simple/x.py preview/1.jpg one-petal-draft.mp3 film/assets/polyhaven/a.jpg film/world/wg/cache/a.txt film/world/data/giza.json film/bloom/still_1.jpg film/x/big.npz film/stills/1.png film/DETAIL.md film/music/film.wav film/music/together.wav film/music/voice/a_1.mp3 film/music/score_synth.wav one-petal-with-voices.mp4 film/x/end.mov'.split()
    p = Sample(); [p.put(f, 'x') for f in show + hide]; shutil.copy(HERE + '/gitignore.txt', p.top + '/.gitignore'); got = set(re.findall("add '(.*)'", p.git('add', '-An'))) | set(p.git('ls-files').split()); assert not [f for f in show if f not in got] and not [f for f in hide if f in got], ([f for f in show if f not in got], [f for f in hide if f in got])
    own = os.path.join(kit.ROOT, '.gitignore'); assert not os.path.exists(own) or open(own).read() == open(HERE + '/gitignore.txt').read(), 'the .gitignore of the project is not the finished one: cp tools/gitignore.txt .gitignore'; print('  %d let through, %d hidden' % (len(show), len(hide)))

def test_master():
    """A finished stretch gives two films: one that plays everywhere, and a 10 bit one without rings in the dark. Both hold every picture once, in order, at the right time, also where two pieces of 48 pictures meet, and add_sound.py takes the 10 bit one too."""
    size, fs = '256x144', list(range(100, 211)); s = kit.frame_store(size, 'final', 'micro'); box = tempfile.mkdtemp(dir=os.environ['RUNNER_TEMP']); g = np.linspace(8, 24, 256)[None, :, None] + np.zeros((144, 1, 3)); rng = np.random.default_rng(3); level = lambda f: 4 * (f * 5 % 7)
    for f in fs: Image.fromarray((g + level(f) + rng.uniform(-.5, .5, (144, 256, 1))).round().astype(np.uint8)).save('%s/%05d.png' % (box, f))
    kit.store_frames(s, 'micro', kit.key('micro'), fs, box); was = {k: os.environ.get(k) for k in ('SIZE', 'QUALITY')}
    try: os.environ.update(SECTION='micro', RANGE='100-210', STEP='1', KEEP='same', CLIP_SIZES=size, SIZE=size, QUALITY='final'); e = ended(job.join); assert not e, e
    finally: [os.environ.pop(k, 0) if v is None else os.environ.update({k: v}) for k, v in was.items()]
    d = kit.Store('clips-%s-final' % size).dir; plain, ten = ['%s/review.micro.00100-00210.1.%s%s.mp4' % (d, size, k) for k in ('', '.10bit')]; means = []; ask = lambda f, *a: subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', *a, '-of', 'csv=p=0', f], check=True, capture_output=True, text=True).stdout.split()
    for f, kind in (plain, 'h264,avc1,yuv420p,bt709'), (ten, 'hevc,hvc1,yuv420p10le,bt709'):
        assert ask(f, '-show_entries', 'stream=codec_name,codec_tag_string,pix_fmt,color_space') == [kind], (f, ask(f, '-show_entries', 'stream=codec_name,codec_tag_string,pix_fmt,color_space')); t = sorted(float(q.strip(',')) for q in ask(f, '-show_entries', 'packet=pts_time')); assert len(t) == len(fs) and abs(t[0]) < 1e-3 and max(abs(b - a - 1 / 24) for a, b in zip(t, t[1:])) < 2e-3, (len(t), t[:3])
        means.append(np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'gray16le', '-'], check=True, capture_output=True).stdout, '<u2').reshape(len(fs), -1)[:, :256 * 40].mean(1) / 257)
    want = np.array([16 + level(f) for f in fs]); far = [float(abs(m - want).max()) for m in means]; assert max(far) < .6, far; print('  111 pictures in both, in order, at most %.2f and %.2f of 255 levels off' % tuple(far))
    out = os.path.join(box, 'x.mp4'); subprocess.run(['ffmpeg', '-v', 'error', '-i', ten, '-vn', '-c:a', 'pcm_s16le', box + '/x.wav'], check=True); r = subprocess.run([sys.executable, HERE + '/add_sound.py', ten, box + '/x.wav', out], capture_output=True, text=True); assert not r.returncode, r.stderr; assert ask(out, '-show_entries', 'stream=codec_tag_string') == ['hvc1']; print('  ' + r.stdout.strip().split('\n')[0].replace(box + '/', '')[:110])

def test_finish():
    """Three short synthetic chapters preserve every display time and stereo sample. Wrong order and incomplete inputs stop."""
    import finish
    from pathlib import Path
    from unittest.mock import patch
    cuts = [0, 5, 13, 20]
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as tmp:
        box = Path(tmp)
        mix = box / 'noise.wav'
        original = np.random.default_rng(21).integers(0, 256, 20 * 2000 * 6, dtype=np.uint8).tobytes()
        subprocess.run(['ffmpeg','-v','error','-f','s24le','-ar','48000','-ac','2','-i','-',
                        '-c:a','pcm_s24le',mix], input=original, check=True)
        parts = []
        for a, b in zip(cuts, cuts[1:]):
            part = box / ('sample %d.mp4' % a)
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=1920x1080:r=24:c=0x%06x'%((a+1)*123456),
                '-i',mix,'-vf','trim=end_frame=%d,format=yuv420p10le'%(b-a),'-af',
                'atrim=start_sample=%d:end_sample=%d,asetpts=PTS-STARTPTS'%(a*2000,b*2000),
                '-c:v','libx265','-preset','ultrafast','-x265-params','pools=none:frame-threads=2:log-level=error:open-gop=0:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited',
                '-tag:v','hvc1','-pix_fmt','yuv420p10le','-color_range','tv','-colorspace','bt709',
                '-color_trc','bt709','-color_primaries','bt709','-c:a','alac','-sample_fmt','s32p',
                '-movie_timescale','24000','-video_track_timescale','24000',part], check=True)
            parts.append(part)
        expected = finish.chapters(parts, original)
        for bad in [parts[::-1], parts[:-1], [parts[0]]*4]:
            try: finish.chapters(bad, original)
            except ValueError: pass
            else: raise AssertionError('Incorrect chapter list accepted')
        out = box / 'film.mp4'
        if os.environ.get('GITHUB_ACTIONS'):
            try: finish.assemble(parts, mix, out)
            except ValueError as exc: assert 'private computer' in str(exc)
            else: raise AssertionError('A private join was allowed in Actions')
        else:
            with patch.object(kit.spec, 'N', 20):
                finish.assemble(parts, mix, out)
                assert finish.inspect(out) == expected and finish.pcm(out) == original
                try: finish.assemble(parts, mix, out)
                except ValueError as exc: assert 'new MP4' in str(exc)
                else: raise AssertionError('Existing film would be replaced')

def test_numbers():
    """Tables of numbers that spell a key or an address by chance, as colours of the Paris scene did, are no problem. A real key or address in such a table is, and so is one in a table of words or of anything."""
    def table(a, v=(1, 0), **k): b = io.BytesIO(); np.lib.format.write_array(b, a, version=v, **k); return b.getvalue()
    import public_check; look = lambda b: public_check.faults('film/x/data/a.npy', b); rng = np.random.default_rng(4); roof = np.tile(np.frombuffer(x('hf', '_d', 'lf_dl').encode()[:4], np.uint8), (4000, 1)); photo = rng.integers(40, 120, (300, 300, 3), np.uint8); photo.reshape(-1)[30:33] = list(b'<S3'); photo.reshape(-1)[5000:5009] = list(x(' i', '@', 'zY.zW ').encode())
    key, mail = x('hf', '_', 'Qz7Lk2Vx9Tn4Rb8Wm1Yc6Hd3Pf5Gs0Ja').encode(), x('jane.sample', '@', 'mailbox.com').encode()
    def planted(a, w): a = a.copy(); a.reshape(-1)[7000:7000 + len(w)] = list(w); return table(a)
    chance = {'one colour repeated': table(roof), 'a photo': table(photo), 'a photo, newer kind of file': table(photo, (2, 0))}; real = {'a key among the colours': planted(roof, b' ' + key + b' '), 'an address in the photo': planted(photo, b' ' + mail + b' '), 'words': table(np.array(['x', mail.decode()])), 'bytes': table(np.array([b'x', mail])), 'anything': table(np.array([mail.decode(), 1], object), allow_pickle=True)}
    said = {k: look(b) for k, b in {**chance, **real}.items()}; print('  ' + ', '.join('%s: %s' % (k, v or 'fine') for k, v in said.items())); assert not any(said[k] for k in chance) and all(said[k] for k in real), said

def test_native():
    """Only an explicit owner test of the whole native timeline can use the review path. Ordinary starts keep the six hour guard."""
    import unittest.mock
    opts = dict(OWNER_RUN='true', NATIVE_REVIEW='true', SUPPORT_AGREED='false')
    with unittest.mock.patch.dict(os.environ, opts):
        pilot = plan.release_cost([270, 282, 294, 305, 306], np.full(5, 80.))
        assert plan.release_cost([270], np.array([80.]), 1920)[0] == 2493 / 4
        assert pilot[0] == 2493 and np.all(np.diff(pilot) < 0) and pilot[-1] == 80
        assert pilot[2] > 80 + 2493 * (1150 / 1956)**2
        # The cost of a short retry can be much smaller than the time
        # before two camera views are ready to blend into the first PNG.
        for fs in ([270], [293, 294], [299], [305, 306], list(range(294, 306))):
            assert plan.checkpoints('petal', fs, 80, 80, True) == (120, 1)
        assert plan.checkpoints('petal', [305], 1200, 80, True) == (140, 1)
        assert plan.checkpoints('petal', [306], 80, 80, True) == (28, 22)
        assert plan.checkpoints('petal', [299], 80, 80, False) == (28, 22)
        assert plan.checkpoints('bloom', [299], 80, 80, True) == (28, 22)
        for native in (True, False):
            assert plan.checkpoints('micro', [134, 135, 136], 80, 80, native) == (120, 1)
            assert plan.checkpoints('micro', [135], 1200, 80, native) == (140, 1)
            assert plan.checkpoints('micro', [136], 80, 80, native) == (28, 22)
        a = plan.read_request(['--github', '--step', '1', '--section', 'all', '--range', '', '--size', '1920x1080', '--quality', 'final', '--keep', 'same', '--machines', '40'])
        assert plan.native_review(a, 75)
        for key, value in dict(size='3840x2160', quality='draft', section='vegas', range='10-41', step=2, keep='any', machines=39, github=False, support_agreed=True).items():
            with unittest.mock.patch.object(a, key, value):
                assert ended(lambda: plan.native_review(a, 75))
        for h in (91, float('nan'), -1):
            assert ended(lambda: plan.native_review(a, h))
        os.environ['OWNER_RUN'] = 'false'
        assert ended(lambda: plan.native_review(a, 75))
        os.environ.pop('NATIVE_REVIEW')
        assert not plan.native_review(a, 75)

def test_reuse():
    """Only exact final scene images can be carried to 1080p, leaving the source untouched."""
    import reuse
    from PIL import Image
    from pathlib import Path
    import unittest.mock
    with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ, ONE_PETAL_STORE=tmp):
        src = kit.frame_store('3840x2160', 'final', 'micro')
        dst = kit.frame_store('1920x1080', 'final', 'micro')
        key = kit.key('micro')
        Image.new('RGB', (3840, 2160), (164, 190, 188)).save(Path(tmp)/'00001.png')
        kit.store_frames(src, 'micro', key, [1], tmp)
        kit.store_frames(src, 'micro', 'bad0bad0', [1], tmp)
        before = src.list()
        assert reuse.transfer('micro', [1, 2], dst) == 1
        assert set(kit.finished(dst.list(), 'micro')) == {1}
        assert reuse.transfer('micro', [2], dst) == 0
        assert not reuse.transfer('world', [1], dst)
        assert before == src.list()


def test_flight_clip():
    """The score-only clip requires an owner review of just the selected saved 1080p frames."""
    import flight_clip
    cfg = dict(SECTION='all', RANGE='282-1070', STEP='1', SIZE='1920x1080', QUALITY='final',
               KEEP='same', OWNER_RUN='true', NATIVE_REVIEW='true', CLIP_SIZES='1920x1080')
    flight_clip.request(cfg)
    for k in cfg:
        try: flight_clip.request(dict(cfg, **{k: '0-1889' if k == 'RANGE' else ''}))
        except ValueError: pass
        else: raise AssertionError(k)
    args = flight_clip.score_args(282, 789)
    assert 'atrim=start_sample=564000:end_sample=2142000,asetpts=PTS-STARTPTS' in args
    assert args[1] == job.SOUND and 'copy' in args and 'alac' in args


def test_guard():
    """The ordinary plan stops before storage above six machine hours. Test both sides of the limit with a sparse sample and the legacy missing church plates."""
    base, out = os.environ['ONE_PETAL_STORE'], os.environ['RUNNER_TEMP'] + '/output'; gaps, by_hand, width, views = data.gaps, data.by_hand, plan.png_width, plan.still_views; assert views() or not plan.plates('3840x2160', 'final', [1100]); data.gaps, data.by_hand, plan.png_width, plan.still_views = lambda n: [], lambda n: False, lambda p: 9999, lambda: [('tight', '1.12'), ('wide', '1.5')]
    def asked(step, **more):
        os.environ.update(ONE_PETAL_STORE=base + '_guard', GITHUB_OUTPUT=out, SECTION='all', RANGE='', STEP=step, SIZE='3840x2160', QUALITY='final', KEEP='same', **more); open(out, 'w').close(); shutil.rmtree(base + '_guard', True)
        with contextlib.redirect_stdout(io.StringIO()) as o: sys.argv = ['plan.py', '--github']; e = ended(plan.main)
        return e, o.getvalue(), 'render=' in open(out).read(), os.path.exists(base + '_guard')
    try:
        for more in {}, {'SUPPORT_AGREED': ''}, {'SUPPORT_AGREED': 'false'}: e, o, go, made = asked('1', **more); assert e and not go and not made and 'GitHub Support' in o and 'Our own line is 6 machine hours' in o and 'the terms name no number' in o and re.search('about [1-9][0-9][0-9] machine hours', o.replace('**', '')), (e, o[-600:], go, made)
        print('  ' + next(l for l in o.splitlines() if 'Stopped' in l))
        q = asked('1', SUPPORT_AGREED='true')
        assert q[2:] == (True, True) and not q[0], q[:2]
        # These are simulated costs. With the new Cycles pass a step of 48
        # and all setup costs can now exceed the ordinary review allowance.
        e, o, go, made = asked('48', SUPPORT_AGREED='false')
        assert e and not go and not made and 'Stopped' in o, o
        q = asked('64', SUPPORT_AGREED='false')
        assert q[2:] == (True, True) and not q[0], q[:2]
        print('  ' + next(l for l in q[1].splitlines() if 'Estimate' in l))
        plan.png_width = lambda p: 0
        e, o, go, made = asked('64', SUPPORT_AGREED='false')
        assert e and not go and not made and 'Stopped' in o, o
        print('  without the church pictures: ' + next(l for l in o.splitlines() if 'Stopped' in l)[:110])
    finally: data.gaps, data.by_hand, plan.png_width, plan.still_views = gaps, by_hand, width, views; shutil.rmtree(base + '_guard', True); os.environ['ONE_PETAL_STORE'] = base; [os.environ.pop(k, 0) for k in ('GITHUB_OUTPUT', 'SUPPORT_AGREED')]

def test_sound():
    """The join takes the music alone, also when a mix with voices lies in the project. At home add_sound.py puts a mix under a clip: the picture stream stays the same, the sound is in step, the voices are in the credits, and a wrong length, a clip that did not arrive complete and a missing folder end with a sentence."""
    p = Sample(); shutil.copytree(HERE, p.top + '/tools', dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(kit.ROOT + '/film/assets/fonts', p.top + '/film/assets/fonts'); shutil.copy(kit.ROOT + '/film/assets/SOURCES.csv', p.top + '/film/assets/'); shutil.copy(kit.ROOT + '/film/spec.py', p.top + '/film/'); p.put('film/music/score.wav', b'x'); p.put('film/music/film.wav', b'x')
    s = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "tools"); import job; print(job.SOUND)'], cwd=p.top, capture_output=True, text=True).stdout.strip(); print('  the join takes ' + os.path.basename(s)); assert s.endswith('score.wav')
    ff = lambda *a: subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True, capture_output=True).stdout; T = str(kit.spec.DUR); clip, mix, short, out = (p.top + '/' + n for n in ('clip.mp4', 'mix_x.wav', 'mix_short.wav', 'out.mp4'))
    ff('-f', 'lavfi', '-i', 'testsrc=s=64x36:r=24:d=' + T, '-f', 'lavfi', '-i', 'anoisesrc=d=%s:c=pink:seed=5' % T, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-t', T, clip); ff('-f', 'lavfi', '-i', 'anoisesrc=d=%s:c=brown:seed=6:r=48000' % T, '-ac', '2', mix); ff('-i', mix, '-t', '78', short)
    add = lambda *a: subprocess.run([sys.executable, 'tools/add_sound.py', *a], cwd=p.top, capture_output=True, text=True); r = add(clip, short, out); print('  ' + r.stderr.strip()); assert r.returncode and 'do not belong together' in r.stderr and not os.path.exists(out), r
    r = add(clip, mix, clip); assert r.returncode and 'a name of its own' in r.stderr, r; r = add(clip, mix, out); print('  ' + r.stdout.strip().replace(p.top + '/', '')); assert not r.returncode, r.stderr
    packets = lambda f: ff('-i', f, '-map', '0:v', '-c', 'copy', '-f', 'framehash', '-'); assert packets(clip) == packets(out) and packets(out).count(b'\n0,') == kit.spec.N; wave = lambda f: np.frombuffer(ff('-i', f, '-map', '0:a', '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'), 'f4')
    a, b = wave(mix), wave(out); n = min(len(a), len(b)); near = [float(np.corrcoef(a[100:n - 100], b[100 + k:n - 100 + k])[0, 1]) for k in range(-40, 41)]; assert int(np.argmax(near)) == 40 and max(near) > .98 and abs(len(a) - len(b)) < 400, (np.argmax(near), max(near), len(a), len(b)); print('  1890 pictures unchanged, the sound in step to 1/8000 s (likeness %.3f)' % max(near))
    assert 'ESA/Hubble pictures' not in r.stdout
    assert 'esahubble.org/images/' not in open(out[:-4] + '.CREDITS.txt').read()
    prior = add('--earlier-galaxies', clip, mix, p.top + '/old.mp4')
    assert prior.returncode == 0 and 'ESA/Hubble pictures' in prior.stdout
    assert 'esahubble.org/images/' in open(p.top + '/old.CREDITS.txt').read()
    ff('-i', clip, '-c', 'copy', '-movflags', '+faststart', p.top + '/fast.mp4'); whole = open(p.top + '/fast.mp4', 'rb').read(); two = p.top + '/two.mp4'
    for name, a in ('the last 3 percent', (whole[:len(whole) * 97 // 100], mix, two)), ('all but 100 KB', (whole[:100000], mix, two)), ('the last 5 bytes', (whole[:-5], mix, two)), ('no folder', (whole, mix, p.top + '/none/two.mp4')), ('no sound', (whole, two[:-4] + '.txt', two)), ('no film', (b'x' * 5000, mix, two)):
        open(p.top + '/k.mp4', 'wb').write(a[0]); open(p.top + '/two.txt', 'w').write('no sound'); r = add('k.mp4', *a[1:]); assert r.returncode and len(r.stderr.strip().split(chr(10))) == 1 and 'Traceback' not in r.stderr and not os.path.exists(two), (name, r); print('  %s: %s' % (name, r.stderr.strip().replace(p.top + '/', '')))
        assert name[:3] not in ('the', 'all') or re.search('[0-9]+ of 1890 pictures.*did not arrive complete', r.stderr), r.stderr
    ff('-i', mix, '-b:a', '256k', p.top + '/mix.mp3'); r = add('fast.mp4', 'mix.mp3', two); assert not r.returncode, r.stderr; c = wave(two); n = min(len(a := wave(mix)), len(c)); near = [float(np.corrcoef(a[100:n - 100], c[100 + k:n - 100 + k])[0, 1]) for k in range(-40, 41)]; assert int(np.argmax(near)) == 40, np.argmax(near); print('  the mix as MP3: taken, and in step too')
    voices = [l.split(',') for l in open(kit.ROOT + '/film/assets/SOURCES.csv') if l.startswith('music/voice/original')]; assert voices; text = open(p.top + '/out.CREDITS.txt').read(); note = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format_tags=comment', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout
    for v in voices: assert v[1] in text and v[2].split(' (')[0] in note and 'confirm' not in text + note, (v, note[-300:])
    assert not [f for f in os.listdir(p.top) if '.new.' in f]; print('  the voices are in the credits. ' + ('An open question is named' if 'open question' in r.stdout else 'No open question'))

def test_fonts():
    """A font is missing: the join ends with one sentence that says where to put it, before it does any work, and names INTER_DIR only when the person has set it."""
    p = Sample(); shutil.copytree(HERE, p.top + '/tools', dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__')); shutil.copy(HERE + '/gitignore.txt', p.top + '/.gitignore'); shutil.copy(kit.ROOT + '/film/spec.py', p.top + '/film/'); shutil.copytree(kit.ROOT + '/film/assemble', p.top + '/film/assemble', ignore=shutil.ignore_patterns('__pycache__')); shutil.copy(kit.ROOT + '/film/bloom/petal_motion.py', p.top + '/film/bloom/petal_motion.py') if os.path.isdir(p.top + '/film/bloom') else p.put('film/bloom/petal_motion.py', open(kit.ROOT + '/film/bloom/petal_motion.py').read()); p.put('film/micro/render.py', ''); p.git('add', '-A')
    env = dict({k: v for k, v in os.environ.items() if k != 'INTER_DIR'}, ONE_PETAL_STORE=p.top + '/../store_fonts', SECTION='micro', RUNS='100-101/1', RANGE='100-101', STEP='1', SIZE='64x36', QUALITY='draft', KEEP='same', CLIP_SIZES='64x36', PIECE='5', FAULT='{}')
    do = lambda what, **more: subprocess.run([sys.executable, 'tools/test_kit.py', '--program', 'job.py', what], cwd=p.top, capture_output=True, text=True, env={**env, **more}); r = do('render'); assert not r.returncode, r.stderr
    fonts = [f for f in os.listdir(kit.ROOT + '/film/assets/fonts') if f.startswith('Inter')]; [p.put('film/assets/fonts/' + f, open(kit.ROOT + '/film/assets/fonts/' + f, 'rb').read()) for f in fonts if f != 'Inter-Medium.otf']
    r = do('join'); print('  ' + r.stderr.strip()); assert r.returncode == 1 and r.stderr.strip() == 'The font Inter-Medium.otf is not in the folder film/assets/fonts. Get it from Git again, or name a folder that holds it with INTER_DIR.', r.stderr
    os.makedirs(p.top + '/empty'); r = do('join', INTER_DIR=p.top + '/empty'); print('  ' + r.stderr.strip()); assert r.returncode == 1 and 'the folder that INTER_DIR names' in r.stderr and r.stderr.count(chr(10)) == 1, r.stderr; assert not os.path.exists(p.top + '/../store_fonts/clips-64x36-draft')

def test_packed():
    """Private things inside zip, gz, tar and npz files, also one inside the other, are named with the file inside. What cannot be opened is marked in the list for a person. The store for the scene data looks inside too."""
    word, place = 'Quelmora Vint', x('/Us', 'ers/quelmora/film/'); z, y, g, n, m, e = (io.BytesIO() for _ in range(6))
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as a: a.writestr('note.txt', 'by %s ' % word * 9)
    with zipfile.ZipFile(y, 'w') as a: a.writestr('deep/more.zip', z.getvalue())
    with gzip.GzipFile('list.txt', 'wb', fileobj=g) as a: a.write((place + 'x ').encode() * 9)
    np.savez_compressed(n, who=np.array([word, 'b']), at=np.zeros(9)); np.savez_compressed(m, at=np.zeros((99, 9)))
    t = tarfile.open(fileobj=e, mode='w:xz'); i = tarfile.TarInfo('a.txt'); i.size, i.uname = 5, word; t.addfile(i, io.BytesIO(b'clean')); t.close(); fs = {'film/x/a.zip': z, 'film/x/b.zip': y, 'film/x/c.gz': g, 'film/x/d.npz': n, 'film/x/e.tar.xz': e, 'film/x/fine.npz': m}
    p = Sample(); p.credit(*fs, 'film/x/broken.zip', 'film/x/f.7z'); [p.put(f, v.getvalue()) for f, v in fs.items()]; p.put('film/x/broken.zip', z.getvalue()[:60]); p.put('film/x/f.7z', b"7z\xbc\xaf'\x1c" + bytes(99)); p.git('add', '-A'); p.git('commit', '-qm', 'two'); code, o = p.check(word)
    for w in 'private word: film/x/a.zip, inside it note.txt', 'private word: film/x/b.zip, inside it deep/more.zip, note.txt', 'path of a private machine: film/x/c.gz, inside it list.txt', 'private word: film/x/d.npz, inside it who.npy', 'private word: film/x/e.tar.xz, inside it content, a.txt, its owner', 'private word: film/x/e.tar.xz, inside it content': assert 'PROBLEM ' + w + chr(10) in o, (w, o)
    for w in 'broken.zip (packed, not opened)', 'f.7z (packed, not opened)', 'fine.npz (packed, files inside: 1, all read)': assert '  film/x/' + w + chr(10) in o, (w, o)
    assert o.count('PROBLEM') == 6 and code == 1, o; print('  5 of 5 named, 2 marked as not opened, 1 clean one read')
    shutil.copytree(HERE, p.top + '/tools', dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__')); shutil.copy(kit.ROOT + '/film/spec.py', p.top + '/film/')
    store = lambda f: subprocess.run([sys.executable, '-c', "import sys; sys.path.insert(0, 'tools'); import data; data.inspect('bloom', [sys.argv[1]])", f], cwd=p.top, capture_output=True, text=True, env={**os.environ, 'PRIVATE_WORDS': word})
    r = store('film/x/d.npz'); assert r.returncode == 1 and 'private word: film/x/d.npz, inside it who.npy' in r.stderr, r.stderr; r = store('film/x/fine.npz'); assert not r.returncode, r.stderr; print('  the store for the scene data does not take a packed file with a private word either')

def test_public():
    """A made-up project full of private things. Every one of them must be named, also when it is staged only, or was taken out in a later commit."""
    mail = x('jane.sample', '@', 'somewhere.dev'); hexa = '0123456789abcdef' * 3; top = tempfile.mkdtemp(dir=os.environ['RUNNER_TEMP']); os.makedirs(top + '/tools'); os.makedirs(top + '/film/assets'); os.makedirs(top + '/film/x/data')
    shutil.copy(HERE + '/public_check.py', top + '/tools/'); open(top + '/film/assets/SOURCES.csv', 'w').write('file,source page,license,credit line' + chr(10) + 'x/data/tree_1..3.npy,own work,own work,' + chr(10))
    git = lambda *a: subprocess.run(['git', '-c', 'commit.gpgsign=false', *a], cwd=top, check=True, capture_output=True, text=True).stdout
    def put(f, v): open(top + '/' + f, 'wb').write(v if isinstance(v, bytes) else v.encode())
    def check(words='', **env): r = subprocess.run([sys.executable, 'tools/public_check.py'], cwd=top, capture_output=True, text=True, env={**{k: v for k, v in os.environ.items() if k != 'CI'}, 'PRIVATE_WORDS': words, **env}); assert not r.stderr, r.stderr; return r.returncode, r.stdout
    git('init', '-q'); git('config', 'user.name', 'One Petal'); git('config', 'user.email', x('123+someone', '@', 'users.noreply.github.com')); code, o = check(); assert code == 0, o
    put('film/x/data/tree_2.npy', b'\0' + x('hf', '_', 'agrutsrrpqrpqpoonnnmmllkkkjyzzyyxxwwvvuutt').encode() + b'\0'); put('good.py', x('q = a', '@', 'b.reshape(3)') + chr(10) + 'token = os.environ.get("TOKEN")' + chr(10)); git('add', '-A'); git('commit', '-qm', 'one'); code, o = check('Jane Sample'); assert code == 0 and '1 commits: 0 problems' in o, o
    jpeg, png, b = io.BytesIO(), io.BytesIO(), Image.new('RGB', (8, 8)); ex = Image.Exif(); ex[0x013b] = 'Jane Sample'; ex[0x8825] = {1: 'N', 2: (1., 2., 3.)}; b.save(jpeg, 'JPEG', exif=ex)
    webp, owner, gif, xmp, q = io.BytesIO(), io.BytesIO(), io.BytesIO(), io.BytesIO(), Image.Exif(); b.save(webp, 'WEBP', exif=ex); q[0x8769] = {0xa430: 'Quelmora Vint', 0xa431: '0123456'}; b.save(owner, 'JPEG', exif=q); b.save(gif, 'GIF', comment=('ask ' + mail).encode()); b.save(xmp, 'WEBP', xmp=b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><dc:creator>Quelmora Vint</dc:creator></x:xmpmeta>')
    from PIL import PngImagePlugin; info = PngImagePlugin.PngInfo(); info.add_text('Author', 'Jane Sample <%s>' % mail, zip=True); b.save(png, 'PNG', pnginfo=info)
    bad = {'a.txt': x('api_key = "sk', '_', hexa, '"'), 'b.txt': x('hf', '_', 'a1B2c3D4e5F6g7H8i9J0k1L2'), 'c.py': x('pass', 'word = "correct-horse-battery"'), 'd.env': x('AWS_SECRET', '_ACCESS_KEY=', hexa), 'e.txt': x('ey', 'JhbGciOiJIUzI1NiJ9', '.ey', 'Jzd'), 'f.md': mail, 'g.html': x('jan', '@', 'firma.de'),
           'h.txt': x('https://1drv', '.ms/x'), 'i.txt': x('https://a.share', 'point.com/x'), 'j.txt': x('https://www.drop', 'box.com/s/x'), 'k.txt': x('gh', 'p_', hexa), 'l.txt': x('/Users', '/jane/x'), 'm.py': '# ' + mail, 'n.jpg': jpeg.getvalue(), 'o.png': png.getvalue(), 'film/x/data/tree_9.csv.npy': 'x', 'p.bin': b'\0' * 99 + 'JANE sample'.encode() + b'\0' * 99,
           'q.bin': b'\0' * 99 + 'Jane Sample'.encode('utf-16-le') + b'\0' * 99, 'r.md': 'a \u2014 b', 'u.webp': webp.getvalue(), 'v.jpg': owner.getvalue(), 'w.gif': gif.getvalue(), 'x.webp': xmp.getvalue(), 'y.wav': x('RIFF', chr(56), chr(0) * 3, 'WAVELIST', chr(24), chr(0) * 3, 'INFOIART', chr(12), chr(0) * 3, 'Jane Sample', chr(0)).encode(), 't.bin': b'\0' * 99 + x('hf', '_', 'a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8').encode() + b'\0', 's.txt': ('Jane Sample was here').encode('utf-16')}
    for f, v in bad.items(): put(f, v)
    code, o = check('Jane Sample'); print('  planted %d files: %s' % (len(bad), o.strip().split(chr(10))[-1])); assert code == 1 and not [f for f in bad if not re.search('PROBLEM.*: ' + re.escape(f) + '$', o, re.M)], (o, [f for f in bad if f not in o])
    assert 'good.py' not in o and not re.search('PROBLEM.*tree_2', o) and 'personal data inside the picture (artist, place): n.jpg' in o and 'personal data inside the picture (text): o.png' in o and 'email: o.png' in o and hexa not in o, o
    for w in 'picture (artist, place): u.webp', 'picture (owner of the camera, number of the camera): v.jpg', 'email: w.gif', 'picture (text): w.gif', 'picture (author or place): x.webp', 'picture (artist or comment): y.wav': assert w + chr(10) in o, (w, o)
    git('add', '-A'); [os.remove(top + '/' + f) for f in bad]; put('a.txt', 'clean'); code, o = check('Jane Sample'); assert code == 1 and not [f for f in bad if 'PROBLEM' not in o or ': %s (staged' % f not in o], o
    git('commit', '-qm', 'two'); git('add', '-A'); git('commit', '-qm', 'three'); assert git('ls-files').split() == ['a.txt', 'film/assets/SOURCES.csv', 'film/x/data/tree_2.npy', 'good.py', 'tools/public_check.py']; code, o = check('Jane Sample'); assert code == 1 and not [f for f in bad if ': %s (in an earlier commit' % f not in o], o; print('  staged only, and taken out by a later commit: all named')
    git('checkout', '-q', '--orphan', 'fresh'); git('commit', '-qm', 'afresh'); [git('branch', '-D', q) for q in git('branch', '--format=%(refname:short)').split() if q != 'fresh']; code, o = check('Jane Sample'); assert code == 0, o
    git('commit', '-q', '--allow-empty', '-m', x('note for ', mail), '--author', x('Jane Sample <', mail, '>')); git('config', 'user.email', mail); code, o = check('Jane Sample'); assert o.count('not a noreply address') == 2 and 'private word: the author' in o and 'email: the text of commit' in o, o; assert 'the next commit' not in check(CI='true')[1]; print('  an author, a commit text and the next commit: all named')

def test_galaxies():
    """The new spiral and the twelve remote models have no photographic inputs. Mixed archives keep only the current numerical and planet data."""
    from pathlib import Path
    import zstandard
    folder = Path(kit.ROOT) / 'film' / 'cosmos'
    api = runpy.run_path(str(folder / 'blender' / 'pass_setup.py'))
    frames = list(kit.spec.frames('cosmos'))
    calls = list(api['batches'](frames))
    assert [f for batch in calls for f in batch] == frames
    for batch in calls:
        states = [any(api['requirements'](f)) for f in batch]
        assert len(set(states)) == 1 and (not states[0] or len(batch) <= 5)
    disc = [f for f in frames if api['requirements'](f)[0]]
    assert disc == list(range(1515, 1626))
    systems = [f for f in frames if api['requirements'](f)[2]]
    assert systems[-1] == 1629 and systems[0] < 1556
    header = (folder / 'src' / 'galaxy.h').read_text()
    assert 'systems.f16' in header and 'cloud.f32' in header
    assert not any(os.path.basename(f) in header for f in data.HISTORICAL_SKY)
    assert 'g[5]' not in header
    # A complete mock archive is checked as usual. No earlier disc or
    # telescope cutout may appear on disk, even from a mixed archive.
    with tempfile.TemporaryDirectory() as d:
        z = Path(d) / 'mixed.tar.zst'
        active = 'film/cosmos/data/sky.json'
        records = {}
        with z.open('wb') as dest, zstandard.ZstdCompressor().stream_writer(dest) as compressed, tarfile.open(fileobj=compressed, mode='w|') as source:
            for path in [active] + sorted(data.HISTORICAL_SKY):
                payload = path.encode()
                entry = tarfile.TarInfo(path)
                entry.size = len(payload)
                records[path] = dict(size=len(payload), sha256=hashlib.sha256(payload).hexdigest())
                source.addfile(entry, io.BytesIO(payload))
        part, = data.active_parts('cosmos', [dict(name='mixed', files=records)])
        assert list(part['files']) == [active] and len(records) == 7
        assert data.active_parts('cosmos', [dict(files={k: {} for k in data.HISTORICAL_SKY})]) == []
        original = data.full
        try:
            data.full = lambda f: str(Path(d) / f)
            data.unpack(z, part, 'cosmos')
            assert (Path(d) / active).read_text() == active
            assert all(not (Path(d) / k).exists() for k in data.HISTORICAL_SKY)
        finally:
            data.full = original

def test_credits():
    """The credits name a link for each license, mark what was adapted, leave out the voices when they are not heard, and hold no question to the owner and no note of the makers."""
    before = job.credits(earlier_galaxies=True)[0]
    current = job.credits()[0]
    for token in ('esahubble.org/images/', 'eso.org/public/images/', 'noirlab.edu/public/images/'):
        assert token in before and token not in current
    assert 'OpenStreetMap' in current
    for voices in False, True:
        text, short, doubts = job.credits(voices); assert ('ElevenLabs' in text) == ('ElevenLabs' in short) == voices and 'confirm' not in text + short, short
        for w in 'own work', 'none needed', 'Musopen', 'not heard', 'see the ', 'any more': assert w not in text + short, w
        for lic in 'CC BY 4.0', 'CC BY 3.0', 'ODbL': assert re.search('^%s, https://' % re.escape(lic), text, re.M) and lic + ', https://' in short
        assert not [l for b in text.split(chr(10) * 2) if b.startswith('CC BY') for l in b.split(chr(10))[1:] if l.strip() and 'changed' not in l and 'adapted' not in l]; print('  %s voices: %d letters in CREDITS.txt, %d in the clip, open questions: %d' % ('with' if voices else 'without', len(text), len(short), len(doubts)))

def test_request():
    """The file that starts a render by a push: good wishes come out complete, anything else ends with one sentence, and nobody can say there that GitHub Support has agreed."""
    import request as rq; assert rq.read('[{"section": "world", "range": "530-671", "step": 1}]') == [dict(section='world', range='530-671', step='1', size='960x540', quality='draft', keep='same')]
    for bad in '[]', '{}', '[1]', 'x', '[{"section": "sun"}]', '[{}]', '[{"section": "all", "support_agreed": true}]', '[{"section": "all", "full_size_film": true}]', '[{"section": "all", "range": "1-2; ls"}]', '[{"section": "all", "step": "0"}]', '[{"section": "all"}, {"section": "all"}, {"section": "all"}]':
        try: rq.read(bad)
        except (AssertionError, ValueError): continue
        raise AssertionError('let through: ' + bad)
    kit_inputs = set(re.findall(r'^      (\w+):$', open(kit.ROOT + '/.github/workflows/render.yml').read(), re.M)); assert {'section', 'range', 'step', 'size', 'quality', 'keep'} <= kit_inputs; rq.read(open(HERE + '/render_request.json').read()); print('  1 good and 11 bad ones, and the file in the folder')

def test_photos():
    """Every surface photo that the Great Wall and Giza read is on the list of downloads, in the size the code asks for."""
    code = ''.join(open(kit.ROOT + '/film/world/wg/%s.py' % f).read() for f in ('wall_land', 'giza_build')); size = re.search(r"def tex\(n, res='(\w+)'", open(kit.ROOT + '/film/world/wg/texprep.py').read())[1]
    used = set(re.findall(r"texprep\.to\('(\w+)'", code)) | {n for m in re.findall(r'for \w+, s in \((.*?)\): texprep\.add', code) for n in re.findall(r"\('\w+', '(\w+)'\)", m)}; have = {r['file'] for r in kit.rows('world')}
    miss = [f for n in sorted(used) for m in ('diff', 'disp') if (f := 'wall_giza/tex/%s_%s_%s.jpg' % (n, m, size)) not in have]; assert len(used) > 5 and not miss, miss; print('  %d photos in %s' % (len(used), size))

if __name__ == '__main__':
    if any(k in os.environ for k in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')): sys.exit('This test makes small Git folders of its own. Run it in the clone, without GIT_DIR, GIT_WORK_TREE and GIT_INDEX_FILE, or it would write into that repository.')
    with tempfile.TemporaryDirectory(prefix='test_kit_') as d:
        os.environ.update(ONE_PETAL_STORE=d + '/store', RUNNER_TEMP=d); [os.environ.pop(k, 0) for k in ('KEY', 'GITHUB_STEP_SUMMARY', 'ONE_PETAL_ROOT', 'ONE_PETAL_DATA')]
        for n in sys.argv[1:] or 'plan wave draft camera_keys flight camera_sizes frame native reuse flight_clip guard full render stop damage bytes empty scale hour public keys kinds packed voices talk ignore galaxies credits fonts sound master finish numbers request photos'.split(): print(n + ': ' + globals()['test_' + n].__doc__.strip(), flush=True); globals()['test_' + n]()
    print('all good')
