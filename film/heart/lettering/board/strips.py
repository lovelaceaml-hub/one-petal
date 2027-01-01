"""Render readable picture strips and native copy for the private document."""

import argparse
import io
import json
from pathlib import Path

import fitz
from PIL import Image
import math

import arrange
import pictures
from board import chapter, cues, records as load_records
from beats import SHOTS, DESIGNS
from fonts import install
from layout import Book, H, BRASS as MINT, LINEN, CLOUD, tc, canvas
from narrative import (
    BRIDGES,
    EYES,
    SEQUENCE,
    OVERVIEW,
    CHAPTERS,
    CHAPTER_ACTIONS,
    CHAPTER_FRAMES,
    PAUSES,
    QUIET,
    REFERENCE,
)

STRIP_WIDTH = 468
SCALE = 3
PITCH = 155
SHOT_W = 152
SHOT_H = 85.5
TOP = 3
COLUMN = 3
ROW = 112
PAPER = '#102631'
ICE = '#9AD8CD'
CORAL = '#FFAB95'


class Strip(Book):
    def __init__(self, frames, height):
        self.index = 1
        self.frames = Path(frames)
        self.stream = io.BytesIO()
        self.height = height
        self.audits = []
        self.exposures = []
        self.c = canvas.Canvas(
            self.stream,
            pagesize=(STRIP_WIDTH, height),
            invariant=True,
            initialFontName='J',
            initialFontSize=10,
        )
        self.c.translate(0, height - H)
        self.box(0, 0, STRIP_WIDTH, height, PAPER)

    def save(self, path):
        self.c.showPage()
        self.c.save()
        with fitz.open(stream=self.stream.getvalue(), filetype='pdf') as doc:
            px = doc[0].get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), alpha=False)
            if px.width != STRIP_WIDTH * SCALE or px.height != self.height * SCALE:
                raise ValueError('Check strip crop')
            Image.frombytes('RGB', (px.width, px.height), px.samples).save(
                path, 'JPEG', quality=90, subsampling=0, optimize=True
            )
            return dict(
                placements=self.exposures,
                image=path.name,
                width_pt=STRIP_WIDTH,
                height_pt=self.height,
                width_px=px.width,
                height_px=px.height,
                sha256=pictures.digest(path),
            )

    def triplet(self, times, labels, offset=0):
        for j, (frame, label) in enumerate(zip(times, labels)):
            x = COLUMN + j * PITCH
            y = TOP + offset
            self.pic(frame, x, y, SHOT_W)
            self.txt(x + 4, y + 100, label, 9.05, 'B', LINEN, limit=97)
            self.txt(x + 148, y + 100, tc(frame), 8.7, 'B', MINT, 'r', 45)

    def diagram(self, r):
        self.line(4, ROW - 1, 464, ROW - 1, '#4A6168', 0.5)
        arrange.draw(self, 3, 119, 214, 96, r)
        self.k(234, 133, 'Reading path', MINT, sz=8.5)
        self.para(234, 150, EYES[r['code']], 223, 10.1, 13.65, CLOUD, 4)
        items = [('Near form', '#83CBC9')]
        if r['code'] != 'OP36':
            items.append(('Petal', CORAL))
        items.append(('Lettering', LINEN))
        x = 234
        for text, color in items:
            x = self.txt(x, 209, text, 8.5, 'B', color) + 20
        self.txt(457, 209, r['code'], 8.45, 'B', CLOUD, 'r')

    def quiet(self, frames, labels):
        # A quiet shot gets two edge views and a larger uninterrupted middle image.
        for i, x, y, w in [(0, 3, 3, 152), (1, 158, 3, 307), (2, 3, 115, 152)]:
            self.pic(frames[i], x, y, w)
            baseline = y + w * 9 / 16 + (15 if i != 1 else 19)
            self.txt(
                x + 4,
                baseline,
                labels[i],
                9.1 if i != 1 else 11.6,
                'B',
                LINEN,
                limit=94 if i != 1 else 202,
            )
            self.txt(x + w - 4, baseline, tc(frames[i]), 8.7 if i != 1 else 9.4, 'B', MINT, 'r')
        self.k(162, 212, 'Hold on the picture', CLOUD, sz=8.35)
        self.line(329, 209, 458, 209, '#51767F', 0.55)

    def timing(self, records, voices):
        self.k(10, 16, 'Pause', CLOUD, sz=8.1)
        self.k(179, 16, 'Picture', ICE, sz=8.1)
        self.k(381, 16, 'Cue', CORAL, 'r', sz=8.1)
        self.k(457, 16, 'Length', CLOUD, 'r', sz=8.1)

        def limits(r):
            f = math.ceil(voices[r['code']] * 24 / 1000.0)
            return min(r['start'], f), max(r['stop'], f + 1), f

        # The spoken line can legitimately start before the picture exposure.
        unit = min(1.16, 132 / max(stop - start for start, stop, _ in map(limits, records)))
        for j, r in enumerate(records):
            k = r['code']
            y = 24 + j * 32
            if k in ('OP30', 'OP31'):
                self.box(2, y - 2, 463, 32, '#1C3A44')
            self.txt(10, y + 16, PAUSES[k], 9.8, 'B', ICE)
            self.pic(r['frames'][1], 37, y, 46)
            self.txt(91, y + 16, r['hero'], 9.3, 'B', LINEN, limit=83)
            voice = voices[k]
            self.txt(381, y + 16, f'{voice//60000}:{voice%60000/1000:06.3f}', 9.1, 'B', CORAL, 'r')
            self.txt(457, y + 16, f"{(r['stop']-r['start'])/24:.2f} s", 9.25, 'J', LINEN, 'r')
            start, stop, cue = limits(r)
            base = y + 13

            def x(frame):
                return 179 + (frame - start) * unit

            self.line(179, base, 311, base, '#51707A', 0.85)
            for n in range(1 + int(132 / (24 * unit))):
                xx = x(start + n * 24)
                self.line(xx, base - 3, xx, base + 3, '#83A2AE', 0.65)
            self.line(x(r['start']), base, x(r['stop']), base, ICE, 2)
            for f in r['frames']:
                self.dot(x(f), base, 3.5, PAPER)
                self.dot(x(f), base, 2.5, ICE)
            self.line(x(cue), base - 7, x(cue), base + 7, CORAL, 1.15)
            self.dot(x(cue), base - 7, 2.2, CORAL)


def concise(s):
    return {
        'Fill the frame with brick': 'Fill with brick',
        'Through the blossom': 'Past the blossom',
        'First stamens': 'Stamens',
        'Keep the iron in front': 'Iron in front',
        'Pass between the beams': 'Between beams',
        'Let the ripples fill the frame': 'Follow the ripples',
        'Skyline in the haze': 'Distant skyline',
        'Island takes shape': 'Find the island',
        'Cross the shoreline': 'Cross the shore',
        'Follow the ferry lights': 'Ferry lights',
        'The corner advances': 'Near the corner',
        'Water inside the glass': 'Water in the glass',
        'The rail dissolves': 'Rail dissolves',
        'The tower takes the lead': 'Tower appears',
        'Look past the roofline': 'Past the roofline',
        'Invitation begins': 'Invitation',
        'Return to the picture': 'Back to the screen',
        'Last view through glass': 'Through the glass',
        'Neighbourhood below': 'Roofs below',
        'Street lights recede': 'Lights recede',
        'The bright rim curves': 'A curved rim',
        'A bright curve appears': 'Trace the curve',
        'Centre enters from the right': 'Centre enters',
        'Hold one point of light': 'One point of light',
        'A web gathers': 'A web gathers',
        'Return to one point': 'Return to a point',
        'A complete bloom': 'In full bloom',
        'Reveal the entrance': 'Find the entrance',
        'Begin the descent': 'Begin to fall',
        'A passerby answers': 'A reply',
        'Turn toward the porch': 'Face the porch',
        'The bloom moves away': 'Blossom drifts',
        'The shadow meets the flower': 'First contact',
        'Let the frame fall quiet': 'Last hold',
        'The branch recedes': 'Branch recedes',
        'Glass comes into view': 'Glass appears',
        'The voice names it': 'Voice names it',
        'Read the peaks': 'See the peaks',
        'Stone fills the screen': 'Stone fills frame',
        'One loose edge': 'One loose edge',
    }.get(s, s)


def make(args):
    def read(p):
        return json.loads(p.read_text())

    install(args.fonts)
    frames = read(args.frames / 'pictures.json')
    for i in pictures.read_clocks(args.shots):
        if pictures.digest(args.frames / f'{i}.jpg') != frames['frames'][str(i)]['sha256']:
            raise ValueError(f'Frame changed at {i}')
    records = load_records(args.shots)
    if frames.get('study', {}).get('shots_sha256', pictures.digest(args.shots)) != pictures.digest(
        args.shots
    ):
        raise ValueError('Refresh the checked planning samples from the selected shot register')
    if args.mode == 'plan' and not frames.get('restoration_sha256'):
        raise ValueError('Plan frames need the two clean plates')
    if args.mode == 'final' and frames.get('restoration_sha256'):
        raise ValueError('Use the final movie directly for final examples')
    voices = cues(args.srt)
    urls = read(args.links) if args.links else {}
    links = read(args.tutorials) if args.tutorials else {}
    pages = read(args.pages)['pages'] if args.pages else {}
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    manifest = dict(
        mode=args.mode,
        video_sha256=frames['sha256'],
        color_matrix='BT.709',
        restoration_sha256=frames.get('restoration_sha256'),
        shots_sha256=pictures.digest(args.shots),
        caption_sha256=pictures.digest(args.srt),
        clock='mm:ss.ff',
        fps=24,
        note=(
            (
                'These frames combine the checked production renders with the Journey original. Drawings show the five planned pauses.'
                if frames.get('study')
                else 'These Journey frames include the restored opening and departure. Drawings show the five planned pauses.'
            )
            if args.mode == 'plan'
            else 'The film frames show five pauses. The drawings isolate the foreground shapes and the path of the eye.'
        ),
        key='The clock starts at zero. Both displayed endpoints are included. In the drawings teal marks near forms, pink marks the petal and the arrow follows the eye.',
        pauses=5,
        title_count=6,
        face="Plus Jakarta Sans",
        weight=750,
        chapters=[],
        shots=[],
        lessons=[],
        images={},
    )
    for i, ((title, start, stop), (_, _, text), triplet, actions) in enumerate(
        zip(CHAPTERS, OVERVIEW, CHAPTER_FRAMES, CHAPTER_ACTIONS), 1
    ):
        code = 'ch' + str(i)
        # Use revised title clocks for the chapter examples when available.
        move = {277: 'OP24', 661: 'OP26', 1631: 'OP30', 1713: 'OP31', 3015: 'OP36'}
        triplet = [
            (
                records[move[t]]['frames'][1]
                if t in move and start <= records[move[t]]['frames'][1] < stop
                else t
            )
            for t in triplet
        ]
        strip = Strip(args.frames, ROW)
        strip.triplet(triplet, actions)
        image = strip.save(out / f'{code}.jpg')
        manifest['chapters'].append(
            dict(
                code=code,
                chapter=i,
                title=title,
                description=text,
                frames=triplet,
                labels=actions,
                start=start,
                stop=stop,
                range=[tc(start), tc(stop - 1)],
                alt=title + '. ' + text,
                url=urls.get(code),
                **image,
            )
        )
        manifest['images'][code] = image['image']
    for j, k in enumerate(SEQUENCE, 1):
        common = dict(code=k, order=j)
        if k in records:
            r = records[k]
            ch = chapter(r['frames'][1])
            strip = Strip(args.frames, ROW * 2)
            strip.triplet(r['frames'], r['labels'])
            strip.diagram(r)
            catalog = [k] + list(r['techniques'])
            details = dict(
                kind='title',
                pause=PAUSES[k],
                title=SHOTS[k][0],
                words=r['hero'],
                hero=r['hero'],
                frames=r['frames'],
                labels=r['labels'],
                camera=SHOTS[k][2],
                front=EYES[k],
                eye=EYES[k],
                start=r['start'],
                stop=r['stop'],
                range=[tc(r['start']), tc(r['stop'] - 1)],
                cue_ms=voices[k],
                alt=SHOTS[k][0] + '. ' + r['hero'] + '. ' + EYES[k],
            )
        elif k in QUIET:
            ts, labels, catalog = QUIET[k]
            title, intention, action, review = SHOTS[k]
            ch = chapter(ts[1])
            strip = Strip(args.frames, ROW * 2)
            strip.quiet(ts, labels)
            details = dict(
                kind='quiet',
                title=title,
                intention=intention,
                frames=ts,
                labels=labels,
                camera=action,
                review=review,
                range=[tc(ts[0]), tc(ts[-1])],
                alt=title + '. ' + action,
            )
        else:
            title, ch, intention, a, b, review, catalog = BRIDGES[k]
            strip = Strip(args.frames, ROW * 2)
            for n, (times, label, titles) in enumerate([a, b]):
                strip.triplet(times, [concise(t) for t in titles], ROW * n)
            ts = a[0] + b[0]
            details = dict(
                kind='continuity',
                title=title,
                frames=ts,
                labels=list(a[2]) + list(b[2]),
                rows=[a[1], b[1]],
                intention=intention,
                review=review,
                range=[tc(ts[0]), tc(ts[-1])],
                alt=title + '. ' + intention + ' ' + a[1] + ' to ' + b[1] + '.',
            )
        image = strip.save(out / f'{j:02d}-{k}.jpg')
        chapters = sorted({chapter(frame) for frame in details['frames']})
        manifest['shots'].append(
            dict(
                **common,
                chapter=ch,
                **details,
                **image,
                movies=[dict(chapter=n, url=urls.get('ch' + str(n))) for n in chapters],
                url=urls.get('ch' + str(ch)),
                catalog=catalog,
                pages=[pages.get(c) for c in catalog],
            )
        )
        manifest['images'][k] = image['image']
    manifest['tutorials'] = {code: links.get(code) for code in ('T08', 'T17', 'T18', 'T19')}
    for k, (item, at, observation) in REFERENCE.items():
        if item not in records[k]['techniques']:
            raise ValueError('Review the tutorial link for the revised treatment of ' + k)
        manifest['lessons'].append(
            dict(
                code=item,
                shot=k,
                at=at,
                lesson=observation,
                transfer=DESIGNS[k][0],
                url=links.get(item.split('.')[0]),
                image=manifest['images'][k],
            )
        )
    strip = Strip(args.frames, 216)
    strip.timing(list(records.values()), voices)
    image = strip.save(out / 'cue-sheet.jpg')
    note = 'The fourth pause joins two cities across one line. The coral cue marks the subtitle start, with a separate spoken cue for west.'
    workflow = [
        dict(
            kind='cues',
            title='Five pauses',
            description=note,
            alt='One petal, mountains, seas, east to west, then '
            + records['OP36']['hero']
            + '. '
            + note,
            codes=list(records),
            **image,
        )
    ]
    manifest['workflow'] = workflow
    temp = out / 'strips.part'
    temp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    temp.replace(out / 'strips.json')
    print(len(manifest['images']), 'strips and one cue chart at', STRIP_WIDTH, 'points', flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for label in ('shots', 'frames', 'srt', 'fonts', 'out'):
        p.add_argument('--' + label, type=Path, required=True)
    for label in ('links', 'tutorials', 'pages'):
        p.add_argument('--' + label, type=Path)
    p.add_argument('--mode', choices=('plan', 'final'), required=True)
    make(p.parse_args())


if __name__ == '__main__':
    main()
