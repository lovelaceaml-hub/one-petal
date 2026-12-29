"""Write two arrays of paragraphs for a private native storyboard and lettering guide."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import ImageReader

from beats import SHOTS, DESIGNS, TRANSITIONS
from fonts import install
from layout import BRASS, CLOUD, LINEN, H, tc
from narrative import CHAPTERS, PAUSES, SEQUENCE, REFERENCE
from pictures import digest
from strips import Strip

DISPLAY_WIDTH = 438
STATUS = {'plan': 'Planning study', 'final': 'Light'}
HOME = 'One Petal'
STYLES = {'kicker', 'title', 'lede', 'h1', 'h2', 'body', 'meta', 'label', 'nav', 'image'}


def read(path):
    return json.loads(path.read_text())


def store(path, content):
    path.parent.mkdir(exist_ok=True, parents=True)
    dest = path.with_suffix('.part')
    dest.write_text(json.dumps(content, indent=2, ensure_ascii=False) + '\n')
    dest.replace(path)


def caption_clock(ms):
    return f'{ms//60000}:{(ms%60000)/1000:06.3f}'


def doc_image(path, alt, width=DISPLAY_WIDTH):
    with Image.open(path) as img:
        h = round(width * img.height / img.width, 2)
        img.verify()
    return [str(path.resolve()), 'image', dict(width=width, height=h, alt=alt[:220])]


def validate_arrays(items, count):
    for p in items:
        if len(p) not in (3, 4) or p[1] not in STYLES:
            raise ValueError('Incorrect native paragraph format')
        if not p[0] or any(c in p[0] for c in ('\n', '\u2014', '\u2013', chr(59))):
            raise ValueError('Invalid native text')
        if p[1] == 'image':
            if not Path(p[0]).is_absolute() or not p[2]['alt']:
                raise ValueError('Missing local image or description')
            if p[2]['height'] > 242 or p[2]['width'] != DISPLAY_WIDTH:
                raise ValueError('Image exceeds document column')
        else:
            for phrase, url in p[2].items():
                if p[0].count(phrase) != 1:
                    raise ValueError('Unclear link target for ' + phrase)
                u = urlsplit(url)
                if u.scheme != 'https' or u.hostname not in (
                    'docs.google.com',
                    'drive.google.com',
                    'www.youtube.com',
                    'youtube.com',
                ):
                    raise ValueError('Untrusted source for ' + phrase)
        if len(p) == 4 and (p[3] is not True or p[1] != 'kicker'):
            raise ValueError('Page break must come before a kicker')
    pages = 1 + sum(len(i) == 4 for i in items)
    if pages != count or sum(i[1] == 'image' for i in items) != pages:
        raise ValueError('Check page count and illustrations')
    seen_image = False
    for item in items:
        if len(item) == 4:
            if not seen_image:
                raise ValueError('A page has no picture')
            seen_image = False
        elif item[1] == 'image':
            if seen_image:
                raise ValueError('Duplicate picture on page')
            seen_image = True


def paragraph(text, style='body', links=None, new=False):
    p = [' '.join(text.split()), style, links or {}]
    if new:
        p.append(True)
    return p


def line(pairs, style='nav'):
    return paragraph('    /    '.join(s for s, url in pairs), style, {s: url for s, url in pairs if url})


def clip_links(r, u):
    movies = r.get('movies') or [dict(chapter=r['chapter'], url=r['url'])]
    playback = [
        ('Play chapter ' + str(m['chapter']).zfill(2), m['url'] or u.get('ch' + str(m['chapter'])))
        for m in movies
    ]
    if not all(url for _, url in playback):
        raise ValueError('Need chapter playback URLs at ' + r['code'])
    return playback


def chapter_title(r):
    ch = r['chapter']
    return f'{ch:02d}   /   ' + CHAPTERS[ch - 1][0]


def storyboard(rows, u, assets):
    pages = []
    if [r['code'] for r in rows['shots']] != SEQUENCE:
        raise ValueError('Unexpected storyboard order')
    for pos, r in enumerate(rows['shots'], 1):
        k = r['code']
        first = pos == 1
        title = r['kind'] == 'title'
        scene = r['kind'] != 'continuity'
        if scene:
            name, why, action, review = SHOTS[k]
        else:
            name, why = r['title'], r['intention']
            desc = TRANSITIONS[k]
            review = r['review']
        a, z = r['range']
        frames = r['frames']
        pages.append(
            paragraph(
                f'SHOT {pos:02d} OF {len(SEQUENCE)}    /    CHAPTER ' + chapter_title(r),
                'kicker',
                new=not first,
            )
        )
        if first:
            pages.append(paragraph('Storyboard', 'title'))
        pages.append(paragraph(name, 'h1'))
        pages.append(paragraph(why, 'lede'))
        pages.append(doc_image(assets / r['image'], r['alt']))
        prep = 'Pause ' + PAUSES[k] if title else 'Pictures'
        pages.append(
            paragraph(
                f'{prep}    {a} to {z}    /    '
                + (
                    'Minutes, seconds and frames at 24 fps'
                    if first
                    else 'Samples from frame ' + str(frames[0]) + ' to ' + str(frames[-1])
                ),
                'meta',
            )
        )
        if scene:
            pages.append(paragraph('Follow the camera', 'h2'))
            pages.append(paragraph(action))
        else:
            pages.append(paragraph(r['rows'][0] + '   /   ' + r['rows'][1], 'h2'))
            pages.extend(paragraph(s) for s in desc)
        pages.append(paragraph('Watch with sound', 'h2'))
        pages.append(paragraph(review))
        if first:
            pages.append(paragraph(rows['note'], 'meta'))
        extra = [('Lettering', u['type'])] if title else [('Scene recipes', u['design'])]
        pages.append(line(clip_links(r, u) + extra + [(HOME, u['home'])]))
    validate_arrays(pages, len(SEQUENCE))
    return pages


def specimen(r, out, assets):
    # A flat, editable type specimen for the plan. No old footage is passed off
    # as a finished title. Final lettering pages use only the catalog filmstrip.
    k = r['code']
    strip = Strip(out, 112)
    light = k in ('OP26', 'OP30', 'OP31', 'OP36')
    paper = '#F3F0E9' if light else '#102631'
    ink = '#234352' if light else '#D0E8E3'
    strip.box(0, 0, 309, 112, paper)
    strip.k(10, 16, 'Texture study', ink, sz=8.15)
    strip.line(309, 0, 309, 112, '#49656C', 0.65)
    strip.k(323, 19, 'Picture beats', BRASS, sz=8.15)
    for j, (s, t) in enumerate(zip(('Enter', 'Read', 'Leave'), r['frames'])):
        strip.txt(323, 42 + 24 * j, s, 9.6, 'B', CLOUD)
        strip.txt(454, 42 + 24 * j, tc(t), 10, 'B', LINEN, 'r')
    size = min(79.0, 286 / stringWidth(r['hero'], 'B', 1))
    word = r['hero']
    x = 154.5 - stringWidth(word, 'B', size) / 2
    baseline = 64 + size * 0.36
    # Actual middle frame, clipped to the proposed one-line letter shapes.
    # The specimen is isolated from the movie to distinguish it from a render.
    with Image.open(assets / r['image']) as ref:
        tile = ref.crop((474, 9, 930, 265))
    c = strip.c
    c.saveState()
    t = c.beginText(x, H - baseline)
    t.setFont('B', size)
    t.setTextRenderMode(7)
    t.textOut(word)
    c.drawText(t)
    c.drawImage(ImageReader(tile), 0, H - 151, 309, 173.8125)
    c.restoreState()
    return strip.save(out / f'{k}-type.jpg')


def find_example(rows, base, r, d, cat, out, assets):
    k = r['code']
    if rows['mode'] == 'final':
        if d.get('image_status') != 'ready' or not d.get('image'):
            raise ValueError('The finished title is missing from the catalog at ' + k)
        if r['hero'] != d['hero'] or d.get('accent'):
            raise ValueError('The catalog must show the current single line at ' + k)
        if (r['start'], r['stop']) != (d['start'], d['stop']):
            raise ValueError('Check catalog exposure interval at ' + k)
        if r['frames'] != d['frames']:
            raise ValueError('Use the same three clocks in both tabs at ' + k)
        source = d.get('visual_record', {}).get('source_sha256')
        if source != rows['video_sha256']:
            raise ValueError('Mismatched catalog and storyboard movie at ' + k)
        samples = cat.get('samples', {})
        if any(samples.get(str(i), {}).get('frame') != i for i in r['frames']):
            raise ValueError('Missing frame evidence for ' + k)
        path = base / d['image']
        image = cat['images'][d['image']]
        if image.get('kind') != 'film' or digest(path) != image['sha256']:
            raise ValueError('Wrong catalog picture at ' + k)
        return doc_image(path, r['alt'])
    proof = specimen(r, out, assets)
    return doc_image(
        out / proof['image'],
        'A sample from the middle frame fills the letters of '
        + r['words']
        + '. The clocks mark the entry, read and release.',
    )


def cue_page(rows, u, assets):
    r = rows['workflow'][0]
    return [
        paragraph('ONE PETAL   /   LETTERING', 'kicker'),
        paragraph('Five pauses', 'title'),
        paragraph(
            'The blossom carries the title. A ridge and the open sea carry the next two words. One thought crosses two cities. The last word waits for the galaxy.',
            'lede',
        ),
        doc_image(assets / r['image'], r['alt']),
        paragraph('One pause crosses two cities', 'h2'),
        paragraph(
            'Read 04a and 04b together. EAST leaves Manhattan as WEST emerges through the glass. Keep the pink petal in sight. The Strip then has room to breathe.'
        ),
        paragraph('Read the cue chart', 'h2'),
        paragraph(
            'The mint line shows how long the lettering appears. A tick is one second. The three dots match the pictures on the storyboard. Coral marks the start of the spoken line, with a separate cue for “west”.'
        ),
        paragraph(
            'Set the six titles in Plus Jakarta Sans 750. Fill the letters with moving detail from each shot. Let a foreground edge cross a stroke when it helps show depth.',
            'label',
        ),
        paragraph(
            'Film clocks show minutes, seconds and frames at 24 fps. Cue times use milliseconds. Select a T code to open the tutorial, then seek to the time beside it.',
            'meta',
        ),
        paragraph(
            (
                'The isolated letters show texture studies. Picture times follow the current shot register.'
                if rows['mode'] == 'plan'
                else 'The examples come from the finished film. Each has its own approach, clearest reading and release.'
            ),
            'meta',
        ),
        line(
            [
                ('Storyboard', u['board']),
                ('Tutorials in practice', u['study']),
                ('Production', u['notes']),
            ]
        ),
    ]


def lettering(rows, u, assets, cat, base, out):
    chosen = [r for r in rows['shots'] if r['kind'] == 'title']
    if [r['code'] for r in chosen] != list(PAUSES):
        raise ValueError('The storyboard does not match the five pauses')
    pages = cue_page(rows, u, assets)
    for r in chosen:
        k = r['code']
        design = cat.get('designs', {}).get(k, {})
        sample = find_example(rows, base, r, design, cat, out, assets)
        item, time, lesson = REFERENCE[k]
        parent = item.split('.')[0]
        tutorial = rows['tutorials'].get(parent) or cat['sources'][parent]['url']
        why, steps, check, reuse = DESIGNS[k]
        a, z = r['range']
        pause = (
            '04   /   Manhattan' if k == 'OP30' else '04   /   Las Vegas' if k == 'OP31' else PAUSES[k]
        )
        timing = 'Spoken cue' if k == 'OP31' else 'Line starts'
        pages.extend(
            [
                paragraph(f"PAUSE {pause}   /   {k}   /   {STATUS[rows['mode']]}", 'kicker', new=True),
                paragraph(r['hero'], 'h1'),
                paragraph(why, 'lede'),
                sample,
                paragraph(
                    f"Picture {a} to {z}   /   {timing} at {caption_clock(r['cue_ms'])}   /   {r['stop']-r['start']} frames",
                    'meta',
                ),
                paragraph('Set the movement', 'h2'),
            ]
        )
        for j, text in enumerate(steps, 1):
            pages.append(paragraph(f'{j}.   ' + text))
        pages.extend(
            [
                paragraph('What to watch for', 'h2'),
                paragraph(check),
                paragraph('In the reference', 'h2'),
                paragraph(f'{item} at {time}   /   ' + lesson, 'body', {item: tutorial}),
                paragraph(reuse, 'label'),
                line(
                    clip_links(r, u)
                    + [('Tutorials in practice', u['study']), ('Storyboard', u['board'])]
                ),
            ]
        )
    validate_arrays(pages, 1 + len(PAUSES))
    return pages


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('strips', 'links', 'fonts', 'out'):
        p.add_argument('--' + key, required=True, type=Path)
    p.add_argument('--catalog', type=Path)
    a = p.parse_args()
    install(a.fonts)
    a.out.mkdir(parents=True, exist_ok=True)
    rows = read(a.strips)
    links = read(a.links)
    cat = read(a.catalog) if a.catalog else {}
    if rows['mode'] == 'final':
        if cat.get('status') != 'Light' or set(cat.get('active', [])) != set(PAUSES):
            raise ValueError('Supply the catalog filmstrips for all six finished titles')
        if cat.get('film_sha256') != rows['video_sha256']:
            raise ValueError('The catalog and storyboard must use the same master')
    base = a.strips.parent
    for r in rows['chapters'] + rows['shots'] + rows['workflow']:
        if digest(base / r['image']) != r['sha256']:
            raise ValueError('Rebuild the native strips')
    one = storyboard(rows, links, base)
    two = lettering(rows, links, base, cat, a.catalog.parent if a.catalog else base, a.out)
    for k, obj in [('storyboard', one), ('lettering', two)]:
        store(a.out / (k + '.json'), obj)
        print(k, len(obj), 'paragraphs,', sum(p[1] == 'image' for p in obj), 'illustrated pages')
    print('Mode', rows['mode'])


if __name__ == '__main__':
    main()
