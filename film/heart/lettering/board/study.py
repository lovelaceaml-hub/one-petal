"""Build planning strips from checked production groups before the finished movie exists.

Use a separate cache. Only the selected frames get copied from the rendered
windows. Quiet, untouched stills remain linked to their clean source cache.
"""

import argparse
import json
import os
from fractions import Fraction
from pathlib import Path

import av
from board import records
from narrative import QUIET
from pictures import digest, read_clocks


def read(path):
    return json.loads(path.read_text())


def require(ok, error):
    if not ok:
        raise ValueError(error)


def build(args):
    base = read(args.frames / 'pictures.json')
    timeline = read(args.plan)
    shots = records(args.shots)
    effects = sorted([(v['start'], v['stop']) for v in shots.values()])
    windows = sorted(effects + [(6, 86), (482, 563)])
    require(base.get('restoration_sha256'), 'Start with clean Journey samples')
    require(timeline['source'] == base['sha256'], 'Wrong Journey movie')
    require(timeline['plan']['ranges'] == [list(p) for p in windows], 'Unexpected title or repair range')
    require(args.out.resolve() != args.frames.resolve(), 'Use a separate study cache')
    revision = timeline['plan']['revision']
    active = {i for a, b in windows for i in range(a, b)}
    letters = {i for a, b in effects for i in range(a, b)}
    quiet = {i for f, _, _ in QUIET.values() for i in f}
    clocks = set(read_clocks(args.shots))
    require(not (quiet & letters), 'A quiet shot overlaps a current title')
    seen, changed = set(), set()
    selected = []
    for first, stop in timeline['groups']:
        key = f'{first:04}-{stop:04}'
        folder = args.groups / key
        note = folder / 'checks.json'
        path = folder / 'picture.mp4'
        row = read(note)
        require(
            row['renderer'] == 'comps:composite' and row['revision'] == revision,
            'Wrong renderer or version in ' + key,
        )
        require(
            row['source'] == base['sha256'] and row['first'] == first and row['stop'] == stop,
            'Wrong source or bounds in ' + key,
        )
        require(
            row['active'] == [n for n in range(first, stop) if n in active],
            'Unexpected active range in ' + key,
        )
        require(
            [r['frame'] for r in row['pictures']] == list(range(first, stop)),
            'Wrong per-frame ledger in ' + key,
        )
        require(row['sha256'] == digest(path), 'Rendered group changed at ' + key)
        require(not seen.intersection(row['active']), 'Overlapping frame groups at ' + key)
        seen.update(row['active'])
        changed.update(r['frame'] for r in row['pictures'] if any(r['changed']))
        needed = sorted(clocks.intersection(row['active']))
        if needed:
            selected.append((key, first, stop, path, needed, row['sha256']))
    require(
        active == seen and changed <= active,
        'The verified groups must cover exactly the intended changes',
    )
    required = {i for r in shots.values() for i in r['frames']}
    require(required <= changed, 'An example fell on an empty title')
    require(not (quiet & changed & letters), 'Additional lettering on a quiet shot')
    require((quiet & active) <= changed, 'A quiet scene was not restored')
    args.out.mkdir(parents=True, exist_ok=True)
    width = base['width']
    result = {k: v for k, v in base.items() if k != 'frames'}
    result['frames'] = {}
    result['study'] = dict(
        revision=revision,
        plan_sha256=digest(args.plan),
        shots_sha256=digest(args.shots),
        samples=sorted(required),
        quiet=sorted(quiet),
        restored=sorted(quiet & changed),
        groups={},
    )
    manifest = args.out / 'pictures.json'
    previous = read(manifest) if manifest.is_file() else {}
    for i in sorted(clocks):
        name = str(i)
        src = args.frames / f'{i}.jpg'
        dst = args.out / f'{i}.jpg'
        info = base['frames'][name]
        require(digest(src) == info['sha256'], 'Clean source changed at ' + name)
        if i in active:
            continue
        if not dst.exists() or digest(dst) != info['sha256']:
            part = dst.with_suffix('.part')
            os.link(src, part)
            part.replace(dst)
        result['frames'][name] = info
    for key, first, stop, path, needed, stamp in selected:
        result['study']['groups'][key] = stamp
        ready = previous.get('study', {}).get('groups', {}).get(key) == stamp
        if ready:
            for i in needed:
                pic = args.out / f'{i}.jpg'
                if not pic.is_file() or previous['frames'].get(str(i), {}).get('sha256') != digest(pic):
                    ready = False
                    break
        if ready:
            for i in needed:
                result['frames'][str(i)] = previous['frames'][str(i)]
            continue
        with av.open(str(path)) as movie:
            st = movie.streams.video[0]
            st.codec_context.thread_count = 1
            require(
                (st.frames, st.average_rate, st.codec_context.width, st.codec_context.height)
                == (stop - first, 24, 1920, 1080),
                'Wrong group format',
            )
            for k, frame in enumerate(movie.decode(st)):
                i = k + first
                require(Fraction(frame.pts) * frame.time_base * 24 == k, 'Local picture clock mismatch')
                if i not in needed:
                    continue
                pic = frame.reformat(
                    width=width,
                    height=9 * width // 16,
                    format='rgb24',
                    src_colorspace='ITU709',
                    interpolation='AREA',
                ).to_image()
                dst = args.out / f'{i}.jpg'
                part = dst.with_suffix('.part')
                pic.save(part, 'JPEG', quality=93, subsampling=0)
                part.replace(dst)
                result['frames'][str(i)] = dict(
                    base['frames'][str(i)], sha256=digest(dst), group=key, local_frame=k
                )
                if i == needed[-1]:
                    break
    require(set(map(int, result['frames'])) == clocks, 'Missing sample')
    part = manifest.with_suffix('.part')
    part.write_text(json.dumps(result, indent=2) + '\n')
    part.replace(manifest)
    print(
        f'{len(selected)} groups sampled, {len(required)} title samples, {len(quiet)} quiet samples, {len(quiet & changed)} repaired'
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('frames', 'plan', 'groups', 'shots', 'out'):
        parser.add_argument('--' + field, required=True, type=Path)
    build(parser.parse_args())
