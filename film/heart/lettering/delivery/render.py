"""Validated, resumable silent replacement groups for the Journey master."""
from contextlib import contextmanager
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess as sp
from tempfile import TemporaryDirectory
import time

import av

from heart.journey.release import COUNT, boundaries, replace, sha
from recut import deliver, picture
from recut.deliver import require
from .pixels import print_frame

JOURNEY = 'db88caf75ea00659db3ea100e01fb01318ac0419f5fec223ea5bb07dff0cd634'
VERSION = 'one-petal-lettering-v2'


def interval(span):
    if (not isinstance(span, (tuple, list)) or len(span) != 2 or
            any(type(i) is not int for i in span) or not 0 <= span[0] < span[1] <= COUNT):
        raise ValueError('Expected a [first, stop] frame pair inside the film')
    return tuple(span)


def read_plan(data):
    """Merge overlapping and touching exposure ranges on the film clock."""
    require(isinstance(data, dict) and isinstance(data.get('ranges'), list)
            and data['ranges'], 'Supply nonempty ranges in the edit plan')
    revision = data.get('revision')
    require(isinstance(revision, str) and re.fullmatch('[a-zA-Z0-9_.-]{1,96}', revision),
            'Supply a short revision key in the edit plan')
    spans = []
    for a, b in sorted(interval(r) for r in data['ranges']):
        if spans and a <= spans[-1][1]:
            a, b = spans[-1][0], max(spans.pop()[1], b)
        spans.append([a, b])
    return {'revision': revision, 'ranges': spans}


def timeline(master):
    """Prove each sync sample starts a closed group at the expected PTS."""
    require(sha(master) == JOURNEY, 'Supply the original joined Journey HEVC and ALAC master')
    with av.open(str(master)) as src:
        v, a = src.streams
        require(v.time_base == Fraction(1, 24000) and v.frames == COUNT and
                v.codec_context.name == 'hevc' and v.codec_context.pix_fmt == 'yuv420p10le'
                and a.codec_context.name == 'alac', 'Unexpected stream layout')
        starts = [i for i, packet in enumerate(src.demux(v)) if packet.is_keyframe]
        config = replace.parameter_sets(v)
    require(starts[0] == 0 and starts[-1] < COUNT, 'Incomplete keyframe clock')
    groups = tuple(zip(starts, starts[1:] + [COUNT]))
    boundaries(master, groups)
    return groups, config


def cuts(plan, groups):
    wanted = set(i for a, b in plan['ranges'] for i in range(a, b))
    selected = [(a, b, [i for i in range(a, b) if i in wanted])
                for a, b in groups if any(i in wanted for i in range(a, b))]
    require([i for _, _, active in selected for i in active] == sorted(wanted),
            'Requested pictures are not covered exactly once')
    return selected


def scan(master, plan):
    groups, _ = timeline(master)
    selected = cuts(plan, groups)
    total = sum(b - a for a, b, _ in selected)
    note = dict(plan=plan, source=JOURNEY, total_groups=len(groups),
                selected_groups=len(selected), frames=COUNT,
                requested=sum(len(active) for _, _, active in selected),
                encoded_at_most=total, retained_at_least=COUNT - total,
                groups=[[a, b] for a, b, _ in selected])
    print(json.dumps(note, indent=2))
    return note


@contextmanager
def writer(path, threads, crf=12):
    """Use Journey's x265 parameters but preserve native left-sited chroma."""
    opts = picture.parameters(threads)
    require(crf in (9, 12), 'Supported HEVC settings are CRF 9 and 12')
    opts[opts.index('-crf') + 1] = str(crf)
    cmd = [*deliver.FFMPEG, '-filter_threads', '1', '-threads', '1',
           '-f', 'rawvideo', '-pixel_format', 'yuv420p10le', '-video_size', '1920x1080',
           '-framerate', '24', '-color_range', 'tv', '-colorspace', 'bt709',
           '-color_trc', 'bt709', '-color_primaries', 'bt709',
           '-i', 'pipe:0', '-an', *opts[opts.index('-c:v'):], str(path)]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    try:
        with proc.stdin:
            yield proc.stdin
    finally:
        status = proc.wait()
    require(status == 0, 'Silent replacement encoder failed')


def read_group(master, first, stop):
    with av.open(str(master)) as src:
        v = src.streams.video[0]
        v.codec_context.thread_count = 1
        src.seek(first * 1000, stream=v, backward=True)
        decoded = src.decode(v)
        for i in range(first, stop):
            frame = next(decoded, None)
            require(frame is not None and frame.time_base == Fraction(1, 24000)
                    and frame.pts == i * 1000, f'Unexpected source image at {i}')
            yield i, frame


def packet_digest(checks):
    require(bool(checks), 'Empty packet group')
    return sha256('\n'.join(checks).encode('ascii')).hexdigest()


def directory(cache, first, stop):
    return cache / f'{first:04d}-{stop:04d}'


def check_note(note, plan, span):
    a, b, active = span
    require(note.get('format') == VERSION and note.get('source') == JOURNEY
            and note.get('revision') == plan['revision']
            and [note.get('first'), note.get('stop'), note.get('active')] == [a, b, active],
            f'Cached group {a} is for another release or range. Use a new cache')
    rows = note['pictures']
    require([r['frame'] for r in rows] == list(range(a, b)), 'Incomplete picture record')
    require(len({r['yuv_sha256'] for r in rows}) == len(rows),
            f'Unexpected duplicate raw picture in group {a}')
    for r in rows:
        counts = r['changed']
        require(len(counts) == 3 and all(type(c) is int and 0 <= c <= top
                for c, top in zip(counts, (2073600, 518400, 518400))), 'Invalid sample count')
        require(r['frame'] in active or not any(counts), 'Changed an unrequested picture')
    require(bool(note['sha256']) == any(any(r['changed']) for r in rows),
            'Changed picture and group records disagree')


def cached(cache, plan, span):
    first, stop, active = span
    root = directory(cache, first, stop)
    note = json.loads((root / 'checks.json').read_text())
    check_note(note, plan, span)
    if note['sha256']:
        require(sha(root / 'picture.mp4') == note['sha256'], f'Altered group {first}')
    return note


def emit(master, plan, cache, span, config, compositor, renderer, mode, threads, crf):
    first, stop, active = span
    dest = directory(cache, first, stop)
    start = time.monotonic()
    rows = []
    with TemporaryDirectory(dir=cache, prefix=f'.{first:04d}-') as tmp:
        folder = Path(tmp) / 'ready'
        folder.mkdir()
        path = Path(tmp) / 'picture.mp4'
        with writer(path, threads, crf) as pipe:
            for i, frame in read_group(master, first, stop):
                yuv, changed = print_frame(frame, i, compositor if i in active else None, mode)
                pipe.write(memoryview(yuv))
                rows.append(dict(frame=i, changed=list(changed), yuv_sha256=sha256(yuv).hexdigest()))
        effective = sum(any(r['changed']) for r in rows)
        data = {}
        if effective:
            checks = deliver.check(path, stop - first, silent=True)
            with av.open(str(path)) as clip:
                v, = clip.streams
                require(replace.parameter_sets(v) == config, 'HEVC headers differ from Journey')
                require(sum(1 for _ in replace.packets(clip, v, first, stop-first)) == stop-first,
                        'Incomplete packet group')
            data = dict(sha256=sha(path), bytes=path.stat().st_size,
                        packet_digest=packet_digest(checks))
            path.rename(folder / 'picture.mp4')
        else:
            data = dict(sha256=None, bytes=0, packet_digest=None)
        note = dict(format=VERSION, source=JOURNEY, revision=plan['revision'],
                    first=first, stop=stop, active=active, renderer=renderer, mode=mode, crf=crf,
                    seconds=round(time.monotonic() - start, 3), threads=threads,
                    pictures=rows, **data)
        check_note(note, plan, span)
        (folder / 'checks.json').write_text(json.dumps(note, indent=2) + '\n')
        # Each target is a nonempty directory. Renaming another nonempty
        # directory onto it fails, even if workers raced on the same group.
        folder.rename(dest)
    return note


def render(master, plan, cache, renderer, mode='u8', threads=2, window=None, starts=None, crf=12):
    groups, config = timeline(master)
    require(crf in (9, 12), 'Supported HEVC settings are CRF 9 and 12')
    work = cuts(plan, groups)
    if starts is not None:
        require(set(starts) <= {a for a, _, _ in work}, 'Start does not select a scheduled group')
        work = [row for row in work if row[0] in starts]
    if window is not None:
        lo, hi = interval(window)
        work = [row for row in work if row[0] < hi and row[1] > lo]
    require(work and threads > 0, 'Choose a nonempty batch and at least one thread')
    cache.mkdir(exist_ok=True, parents=True)
    mod, sep, name = renderer.partition(':')
    require(sep and name.isidentifier() and all(s.isidentifier() for s in mod.split('.')),
            'Use module:function for the compositor')
    compositor = None
    for span in work:
        a, b, active = span
        already = directory(cache, a, b).exists()
        if already:
            note = cached(cache, plan, span)
            require((renderer, mode, crf) == (note['renderer'], note['mode'], note.get('crf', 12)),
                    'Cached compositor or CRF differs. Use a new cache')
        else:
            if compositor is None:
                compositor = getattr(import_module(mod), name)
            note = emit(master, plan, cache, span, config, compositor, renderer, mode, threads, crf)
        print(json.dumps(dict(first=a, stop=b, cached=already, active=len(active), crf=crf,
                              changed=sum(any(r['changed']) for r in note['pictures']),
                              bytes=note['bytes'], seconds=note['seconds'])), flush=True)
