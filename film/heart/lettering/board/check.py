"""Check picture clocks, per-image identity and internal consistency in both native tabs."""

import argparse
from fractions import Fraction
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from board import records
from native import validate_arrays
from narrative import BRIDGES, CHAPTERS, PAUSES, QUIET, SEQUENCE
from pictures import digest, read_clocks


def require(ok, note):
    if not ok:
        raise ValueError(note)


def read(path):
    return json.loads(path.read_text())


def verify_source(frames, movie, shots, state):
    if movie:
        require(state['sha256'] == digest(movie), 'Wrong input master')
    for frame in read_clocks(shots):
        d = state['frames'][str(frame)]
        require(digest(frames / f'{frame}.jpg') == d['sha256'], f'Stale frame {frame}')
        require(Fraction(d['clock']) * d['pts'] * 24 == frame, f'Wrong PTS at {frame}')


def verify_strips(base, frames, state, shots):
    manifest = read(base / 'strips.json')
    require(manifest['video_sha256'] == state['sha256'], 'Different film in strips')
    require(manifest['shots_sha256'] == digest(shots), 'Different shot register')
    require(
        manifest['face'] == 'Plus Jakarta Sans' and manifest['weight'] == 750, 'Wrong active typeface'
    )
    require(manifest['pauses'] == 5 and manifest['title_count'] == 6, 'Wrong title count')
    require([r['code'] for r in manifest['shots']] == SEQUENCE, 'Unexpected story order')
    require(len(manifest['chapters']) == len(CHAPTERS), 'Missing chapter')
    require(len(manifest['lessons']) == 6 and len(manifest['workflow']) == 1, 'Missing cue chart')
    current = records(shots)
    rows = manifest['shots']
    require(
        {r['code'] for r in rows if r['kind'] == 'title'} == set(PAUSES), 'Check the six titled views'
    )
    require(
        {r['code'] for r in rows if r['kind'] == 'quiet'} == set(QUIET), 'Check the eight wordless views'
    )
    require({r['code'] for r in rows if r['kind'] == 'continuity'} == set(BRIDGES), 'Check the joins')
    for r in rows:
        code = r['code']
        if code in current:
            require(
                r['frames'] == current[code]['frames'] and r['hero'] == current[code]['hero'],
                'Clock or lettering mismatch in ' + code,
            )
            require(r['pause'] == PAUSES[code], 'Check the shared city pause')
    active = {i for r in current.values() for i in range(r['start'], r['stop'])}
    quiet = {i for r in rows if r['kind'] == 'quiet' for i in r['frames']}
    require(not quiet.intersection(active), 'Quiet scene falls inside a title exposure')
    require(manifest['color_matrix'] == 'BT.709', 'Confirm source colour treatment')
    for entry in manifest['lessons']:
        require(entry['code'] in current[entry['shot']]['techniques'], 'Outdated lesson for title')
    checked = tiles = 0
    max_error = 0
    for r in manifest['chapters'] + rows + manifest['workflow']:
        job = base / r['image']
        require(digest(job) == r['sha256'], 'Wrong image for ' + r['image'])
        require(bool(r['alt'].strip()), 'Missing image description')
        with Image.open(job) as image:
            w, h = image.size
            require((w, h) == (r['width_pt'] * 3, r['height_pt'] * 3), 'Wrong inline size')
            require(w == 1404 and h <= 672, 'Check document width or height')
            if 'frames' in r:
                want = sorted(r['frames'])
                shown = sorted(v[1] for v in r['placements'])
                require(
                    shown == want and len(want) == (6 if r['code'] in BRIDGES else 3),
                    'Wrong film samples',
                )
                require(manifest['images'][r['code']] == r['image'], 'Wrong image index')
            for _, frame, x, y, width, height in r['placements']:
                left, top = round(x * 3), round(y * 3)
                a, b = round(width * 3), round(height * 3 + 0.01)
                tile = image.crop((left, top, left + a, top + b))
                require(0 <= left <= w - a and 0 <= top <= h - b, 'Tile exceeds the strip')
                with Image.open(frames / f'{frame}.jpg') as expected:
                    goal = expected.resize(tile.size, Image.Resampling.LANCZOS)
                delta = ImageStat.Stat(ImageChops.difference(goal, tile)).mean
                max_error = max(max_error, *delta)
                require(max(delta) < 10.0, 'Check the image order at ' + str(frame))
                tiles += 1
            checked += 1
    return dict(
        strips=checked,
        tiles=tiles,
        quiet_samples=len(quiet),
        selected_title_samples=sum(len(v['frames']) for v in current.values()),
        maximum_tile_channel_error=round(max_error, 3),
        mode=manifest['mode'],
    )


def verify_tabs(base, strips):
    counts = {}
    images = set()
    for name, count in [('storyboard', len(SEQUENCE)), ('lettering', len(PAUSES) + 1)]:
        rows = read(base / (name + '.json'))
        validate_arrays(rows, count)
        text = ' '.join(p[0] for p in rows if p[1] != 'image')
        for retired in (
            'Italic',
            'Baskerville',
            'bevel',
            'fourteen',
            'OP23',
            'OP25',
            'OP27',
            'OP28',
            'OP32',
            'OP33',
            'OP34',
            'OP35',
        ):
            require(retired.lower() not in text.lower(), 'An archived design remains in ' + name)
        count_links = 0
        for p in rows:
            if p[1] == 'image':
                path = Path(p[0])
                require(path not in images, 'Duplicate visual in native pages')
                images.add(path)
                with Image.open(path) as f:
                    require(
                        abs(f.width / f.height - p[2]['width'] / p[2]['height']) < 0.002,
                        'Distorted inline image',
                    )
                    f.verify()
            else:
                count_links += len(p[2])
        counts[name] = dict(pages=count, paragraphs=len(rows), links=count_links)
    require(len(images) == len(SEQUENCE) + len(PAUSES) + 1, 'Missing illustrations')
    for r in read(strips / 'strips.json')['shots']:
        require((strips / r['image']).resolve() in images, 'Missing storyboard shot ' + r['code'])
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('frames', 'shots', 'strips'):
        p.add_argument('--' + key, required=True, type=Path)
    for key in ('movie', 'tabs', 'report'):
        p.add_argument('--' + key, type=Path)
    args = p.parse_args()
    state = read(args.frames / 'pictures.json')
    verify_source(args.frames, args.movie, args.shots, state)
    result = dict(video_sha256=state['sha256'], shots_sha256=digest(args.shots))
    result['document'] = verify_strips(args.strips, args.frames, state, args.shots)
    if args.tabs:
        result['tabs'] = verify_tabs(args.tabs, args.strips)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if isinstance(v, dict)}, indent=2))


if __name__ == '__main__':
    main()
