"""Continue the owner's private illustrated guide with material from Morning."""

import io
import json
import math
import os
import sys
from pathlib import Path

import cv2
import fitz
import numpy as np
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics as font
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

W = Path(os.environ['W'])
R = Path(os.environ['R'])
K = Path(os.environ['K'])
early = '--study' in sys.argv
preview = W / 'qa'
source = R / 'One Petal - Illustrated guide.pdf'
dst = (preview / 'study.pdf') if early else K / source.name
base = Path('/usr/share/fonts/truetype')
for name, path in [
    ('Body', 'noto/NotoSans-Regular.ttf'),
    ('Bold', 'noto/NotoSans-Bold.ttf'),
    ('Serif', 'liberation/LiberationSerif-Regular.ttf'),
    ('Code', 'dejavu/DejaVuSansMono.ttf'),
]:
    font.registerFont(TTFont(name, str(base / path)))
colors = dict(ink='#261c2a', quiet='#625564', accent='#8a354f', thin='#d9ccca', page='#fffbf6')


def rgb(name):
    return HexColor(colors[name])


def put(x, y, s, face='Body', pt=10.7, c='quiet', tracking=0, side='left', room=None):
    n = font.stringWidth(s, face, pt) + max(0, len(s) - 1) * tracking
    if room is not None:
        assert n <= room, (s, n, room)
    if side == 'right':
        x -= n
    if side == 'middle':
        x -= n * 0.5
    t = paper.beginText(x, 604 - y)
    t.setFont(face, pt)
    t.setFillColor(rgb(c))
    t.setCharSpace(tracking)
    t.textOut(s)
    paper.drawText(t)
    return n


def rule(x1, x2, y, c='thin', width=0.6):
    paper.setLineWidth(width)
    paper.setStrokeColor(rgb(c))
    paper.line(x1, 604 - y, x2, 604 - y)


def link(x, y, s, url, pt=9.5, align='left', maxw=None):
    n = put(x, y, s, 'Bold', pt, 'accent', 0, align, maxw)
    if align == 'right':
        x -= n
    if align == 'middle':
        x -= 0.5 * n
    rule(x, x + n, y + 2.3, 'accent', 0.46)
    if isinstance(url, int):
        internal.append((x, y - pt - 2, x + n, y + 4, url))
    else:
        paper.linkURL(url, (x - 1, 604 - y - 4, x + n + 1, 604 - y + pt + 1), relative=0, thickness=0)
    return x + n


def txt(x, y, body, w, pt=10.7, gap=15.4, space=60):
    lines = simpleSplit(body, 'Body', pt, w)
    assert len(lines) * gap <= space + 1, (lines, len(lines) * gap, space)
    for n, l in enumerate(lines):
        put(x, y + n * gap, l, 'Body', pt, room=w)
    return y + len(lines) * gap


def jpg(img, w=None):
    if img.dtype == np.uint16:
        img = np.uint8((img.astype('u4') + 128) // 257)
    if w is not None and w < img.shape[1]:
        img = cv2.resize(img, (w, round(img.shape[0] * w / img.shape[1])), interpolation=cv2.INTER_AREA)
    return cv2.imencode('.jpg', img, [1, 96])[1].tobytes()


def read(p):
    img = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    assert img is not None
    return img


def image_file(x, y, w, h, p, uri, pan=0.50):
    img = read(p)
    iw, ih = img.shape[1], img.shape[0]
    scale = max(w / iw, h / ih)
    dx = (iw * scale - w) / 2
    dy = (ih * scale - h) * pan
    paper.saveState()
    region = paper.beginPath()
    region.rect(x, 604 - y - h, w, h)
    paper.clipPath(region, stroke=0, fill=0)
    paper.drawImage(
        ImageReader(io.BytesIO(jpg(img, math.ceil(w * 3.3)))),
        x - dx,
        604 - y - ih * scale + dy,
        iw * scale,
        ih * scale,
    )
    paper.restoreState()
    if uri:
        paper.linkURL(uri, (x, 604 - y - h, x + w, 604 - y), relative=0, thickness=0)


def page7():
    global paper
    memory = io.BytesIO()
    paper = canvas.Canvas(memory, pagesize=(900, 604), pageCompression=1)
    paper.setFillColor(rgb('page'))
    paper.rect(0, 0, 900, 604, stroke=0, fill=1)
    put(38, 30, 'ONE PETAL', 'Bold', 8.8, 'accent', 1.03)
    put(144, 30, 'MORNING ARRIVALS     /     2:29 TO 2:35', 'Bold', 8.3, 'quiet', 1.03)
    put(862, 30, '07  /  07', 'Code', 8.8, side='right')
    rule(38, 862, 43)
    put(38, 82, 'Give each person a reason to move', 'Serif', 33.5, 'ink')
    put(
        39,
        104,
        'Watch the pair on the right. A glance leads the turn. A hand opens, then drops as the two continue toward the door.',
        'Body',
        11,
        room=824,
    )
    shots = [
        (3612, 'Approach', '2:30 + 12f'),
        (3639, 'Turn', '2:31 + 15f'),
        (3678, 'Continue', '2:33 + 06f'),
    ]
    for j, (idx, name, time) in enumerate(shots):
        px = 38 + j * 278
        image_file(px, 125, 268, 173, preview / f'coatClear{idx}.png', urls['walk'], pan=0.51)
        put(px, 314, name, 'Bold', 9.5)
        put(px + 268, 314, time, 'Code', 9.0, side='right')
    put(
        38,
        332,
        'Details of the Blender render before lens blur. In the film, the flower stays sharp.',
        'Body',
        9.3,
    )
    image_file(38, 348, 320, 180, K / 'Stills/11 - Morning arrivals.png', urls['arrival'])
    put(382, 363, 'Begin with the feet', 'Serif', 20.7, 'ink')
    txt(
        382,
        383,
        'Set the footsteps first. Keep each planted shoe still while weight moves over it. Give the walkers different stride lengths and starting beats. In the pair above, the person in front glances back without breaking stride.',
        480,
        10.5,
        14.5,
        59,
    )
    put(382, 444, 'Check the whole frame', 'Serif', 20.7, 'ink')
    txt(
        382,
        464,
        'Match the angle of the shadows to the cars. Check that feet disappear behind a car only when they pass behind it. Soften the background after these checks. Watch at normal speed with the verse visible.',
        480,
        10.5,
        14.5,
        59,
    )
    end = link(382, 519, 'Walking motion by ' + credit['creator'], urls['motion'], 8.9)
    end = link(end + 14, 519, 'CC BY 4.0', urls['license'], 8.9)
    end = link(end + 14, 519, 'MakeHuman anatomy', urls['base'], 8.9)
    link(end + 14, 519, 'CC0', urls['cc0'], 8.9)
    put(
        382,
        536,
        '100STYLE, Neutral_FW. Upper-body motion retimed and combined with new steps and gestures.',
        'Body',
        8.65,
        room=480,
    )
    rule(38, 862, 555)
    link(38, 579, 'Watch the arrivals', urls['walk'])
    link(450, 579, 'Back to the landing', 5, align='middle')
    link(862, 579, 'Open the working plan', urls['plan'], align='right')
    paper.showPage()
    paper.save()
    return memory.getvalue()


def front(d):
    # Preserve page 1 typography and tile links. Re-space the contents list.
    page = d[0]
    (ref,) = page.get_contents()
    data = d.xref_stream(ref)
    data = data.replace(b'Follow the petal through five', b'Follow the petal through six')
    lines = data.splitlines(keepends=True)
    ext = []
    for k, y in enumerate((287, 259, 231, 203, 175)):
        for i, line in enumerate(lines):
            old = f' {y} Tm'.encode()
            if old in line and b' Tj' in line:
                assert b'517 ' in line or b'548 ' in line or b'838.' in line
                lines[i] = line.replace(old, f' {291 - 24 * k} Tm'.encode())
                if k == 4:
                    ext.append(
                        line.replace(old, b' 171 Tm')
                        .replace(b'(06)', b'(07)')
                        .replace(b'(The last landing)', b'(Morning arrivals)')
                        .replace(b'(2:22)', b'(2:29)')
                    )
    assert len(ext) == 3
    d.update_stream(ref, b''.join(lines + ext))
    for i in range(6):
        l = fitz.Rect(514, 299 + i * 24, 864, 319 + i * 24)
        old = page.get_links()[i + 1] if i < 5 else None
        if old:
            assert str(old['page']) == str(i + 2)
            d.xref_set_key(old['xref'], 'Rect', f'[514 {604 - int(l.y1)} 864 {604 - int(l.y0)}]')
        else:
            page.insert_link(
                dict(kind=fitz.LINK_GOTO, page=6, from_=l, to=fitz.Point(0, 0)) | {'from': l}
            )


def update(d):
    for i in range(1, 6):
        p = d[i]
        (ref,) = p.get_contents()
        s = d.xref_stream(ref)
        assert s.count(b'  /  06) Tj') == 1
        s = s.replace(b'  /  06) Tj', b'  /  07) Tj')
        if i == 5:
            for prior, after in [
                ('Choose when the church is clear', 'Keep the flower in focus'),
                (
                    'Bring the entrance and full parking lot into focus as the blossom drifts',
                    'Wait until the flower clears the sign. Let the church and two rows of',
                ),
                (
                    'down. Stagger the arrivals at the doors. Let them stay soft when the',
                    'parked cars come into view. Keep the walkers gently out of focus,',
                ),
                (
                    'focus returns to the flower.',
                    'then soften the background further as the flower descends.',
                ),
            ]:
                assert prior.encode() in s
                assert font.stringWidth(after, 'Body', 10.7) <= 359
                s = s.replace(prior.encode(), after.encode())
            s += b'\nBT 1 0 0 1 503 223 Tm .541176 .207843 .309804 rg 0 Tc /F2+0 9.6 Tf 11.52 TL (See the walk before lens blur on page 7) Tj ET\n.541176 .207843 .309804 RG .46 w n 503 220.7 m 694 220.7 l S\n'
        d.update_stream(ref, s)
    page = d[5]
    page.insert_link(
        {
            'kind': fitz.LINK_GOTO,
            'from': fitz.Rect(502, 370, 699, 385),
            'page': 6,
            'to': fitz.Point(0, 0),
        }
    )
    # Update the three images at and after the first changed frame.
    if early:
        inputs = [
            preview / 'stagingA' / '3555.jpg',
            K / 'Stills/10b - On the way in.png',
            preview / 'stagingA' / '3879.jpg',
        ]
    else:
        inputs = [
            preview / '3552.png',
            K / 'Stills/10b - On the way in.png',
            K / 'Stills/12 - The blossom.png',
        ]
    for xr, w, p in zip((86, 88, 90), (580, 580, 1276), inputs):
        page.replace_image(xr, stream=jpg(read(p), w))


urls = json.loads((W / 'manual-paths.json').read_text())
credit = json.loads((W / 'motion-credit.json').read_text())
urls.update(
    motion=credit['source'],
    license='https://creativecommons.org/licenses/by/4.0/',
    base='https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.md',
    cc0='https://creativecommons.org/publicdomain/zero/1.0/',
)
internal = []
with fitz.open(source) as d:
    toc = d.get_toc()
    # Identify existing links by their role on the verified six-page edition.
    assert len(d) == 6 and len(d[0].get_links()) == 10 and len(d[5].get_links()) == 11
    previous = {
        d[0].get_links()[0]['uri']: 'play',
        d[5].get_links()[0]['uri']: 'clip',
        d[5].get_links()[4]['uri']: 'flower',
    }
    assert len(previous) == 3 and all(urls[key] != old for old, key in previous.items())
    assert d[0].get_links()[6]['uri'] in previous
    for i in (0, 5):
        p = d[i]
        for lnk in p.get_links():
            uri = lnk.get('uri', '')
            key = previous.get(uri)
            if key:
                assert lnk['xref'] > 0, lnk
                d.xref_set_key(lnk['xref'], 'A/URI', fitz.get_pdf_str(urls[key]))
    with fitz.open(stream=page7(), filetype='pdf') as sheet:
        d.insert_pdf(sheet)
    for x, y, w, h, idx in internal:
        d[6].insert_link(
            {'kind': fitz.LINK_GOTO, 'from': fitz.Rect(x, y, w, h), 'page': idx, 'to': fitz.Point(0, 0)}
        )
    front(d)
    update(d)
    d.set_toc(toc + [[1, 'Give each person a reason to move', 7]])
    d.set_metadata(
        dict(
            title='One Petal | Illustrated shot guide',
            subject='The journey and the morning arrivals',
            author='One Petal',
        )
    )
    d.save(dst, deflate=True, garbage=4)
with fitz.open(dst) as d:
    assert len(d) == len(d.get_toc()) == 7
    for i in [0, 5, 6]:
        p = d[i]
        p.get_pixmap(matrix=fitz.Matrix(0.95, 0.95)).save(preview / f'page{i + 1}.png')
        print(
            i + 1,
            len(p.get_links()),
            len(p.get_images()),
            len(p.get_text()),
            [(a['page'], round(a['from'].y0)) for a in p.get_links() if 'page' in a],
        )
        if i > 0:
            assert '  /  07' in p.get_text()
    for i in range(1, 6):
        assert '  /  07' in d[i].get_text()
    links = [a.get('uri', '') for p in d for a in p.get_links()]
    assert not set(previous).intersection(links)
    for k in ['play', 'clip', 'arrival', 'flower', 'walk', 'plan', 'base', 'motion', 'cc0', 'license']:
        assert urls[k] in links, k
    print('checked', dst.name, dst.stat().st_size)
