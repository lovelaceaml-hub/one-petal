"""A private design supplement. Screen grabs are linked to their film frame number."""

import io
import json
import os
import sys
from pathlib import Path

import cv2
import fitz
import numpy as np
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

cv2.setNumThreads(1)
W = Path(os.environ['W'])
K = Path(os.environ['K'])
F = Path(os.environ['F'])
here = W / 'studio'
sample = here / 'samples'
detail = W / 'qa'
test = '--test' in sys.argv
target = (here / 'test.pdf') if test else K / 'One Petal - Visual recipes.pdf'
links = {
    k.split(':')[1]: v.get('url')
    for k, v in json.load(open(W / 'tmp/review-links.json')).items()
    if k.startswith('verified:')
}
credit = json.loads((W / 'motion-credit.json').read_text())
book = json.load(open(K / 'Finishing/One Petal - Design records.json'))
records = book['designs']
west = book['profile'] == 'one-petal.realistic-3d.west.1'
edition = 'East to West' if west else 'Morning'
repo = 'https://github.com/lovelaceaml-hub/one-petal/blob/' + book['source_revision'] + '/'
for role, filename in [
    ('Body', 'noto/NotoSans-Regular.ttf'),
    ('Bold', 'noto/NotoSans-Bold.ttf'),
    ('Serif', 'liberation/LiberationSerif-Regular.ttf'),
    ('Italic', 'liberation/LiberationSerif-Italic.ttf'),
    ('Mono', 'dejavu/DejaVuSansMono.ttf'),
]:
    fm.registerFont(TTFont(role, '/usr/share/fonts/truetype/' + filename))
palette = dict(
    ink='2C1D2B',
    accent='913950',
    wine='632B3C',
    quiet='605563',
    paper='FFFBF7',
    line='DDCECC',
    cloud='F3EAE6',
    muted='766972',
    pale='F4D7D4',
    white='FFFFFF',
)


def color(k):
    return HexColor('#' + palette.get(k, k))


w, h = 960, 666


def new_document(path, title):
    global doc
    doc = canvas.Canvas(str(path), pagesize=(w, h), pageCompression=1, invariant=1)
    doc.setTitle(title)
    doc.setAuthor('One Petal Studio')
    doc.setSubject(f'A working reference for the {edition} edit, 28 December 2026')
    return doc


counters = []
allurls = set()


def put(x, y, words, face='Body', pt=11, tint='ink', track=0, align='left', limit=None):
    width = fm.stringWidth(words, face, pt) + max(0, len(words) - 1) * track
    if limit and width > limit + 0.1:
        raise ValueError((words, width, limit))
    if align == 'right':
        x -= width
    if align == 'center':
        x -= width * 0.5
    if not (0 <= x and x + width <= w + 0.1 and 0 <= y < h):
        raise ValueError(('position', x, y, width, words))
    tx = doc.beginText(x, h - y)
    tx.setFont(face, pt)
    tx.setCharSpace(track)
    tx.setFillColor(color(tint))
    tx.textOut(words)
    doc.drawText(tx)
    return width


def lbl(x, y, t, c='accent', size=8.6):
    return put(x, y, t.upper(), 'Bold', size, c, 1.03)


def rule(x, y, X, Y=None, c='line', t=0.7):
    doc.setStrokeColor(color(c))
    doc.setLineWidth(t)
    doc.line(x, h - y, X, h - (y if Y is None else Y))


def box(x, y, dx, dy, c):
    doc.setFillColor(color(c))
    doc.rect(x, h - y - dy, dx, dy, fill=1, stroke=0)


def para(x, y, words, width, maxlines=4, face='Body', pt=11.2, lead=15.7, tint='quiet'):
    lines = simpleSplit(words, face, pt, width)
    if len(lines) > maxlines:
        raise ValueError(('overflow', len(lines), maxlines, words))
    for j, l in enumerate(lines):
        put(x, y + j * lead, l, face, pt, tint, limit=width)
    return len(lines)


def touch(x, y, X, Y, link):
    rect = (x, h - Y, X, h - y)
    if isinstance(link, int):
        doc.linkRect('', f'p{link}', rect, relative=0, thickness=0)
    else:
        if link in links:
            link = links[link]
        if not link or not link.startswith('https://'):
            raise ValueError(('link', link))
        doc.linkURL(link, rect, relative=0, thickness=0)
        allurls.add(link)


def link(x, y, words, url, align='left', pt=9.5, limit=400):
    n = put(x, y, words, 'Bold', pt, 'accent', align=align, limit=limit)
    a = x - n if align == 'right' else x
    rule(a, y + 2.3, a + n, c='accent', t=0.45)
    touch(a, y - pt - 1, a + n, y + 4, url)
    return n


def picture(x, y, dx, dy, path, px=2.35, pan=0.5, contain=False):
    arr = cv2.imread(str(path), -1)
    if arr is None:
        raise ValueError(('image', path.name))
    if arr.dtype == np.uint16:
        arr = np.uint8((arr.astype(np.uint32) + 128) // 257)
    iy, ix = arr.shape[:2]
    factor = (min if contain else max)(dx / ix, dy / iy)
    X = dx - ix * factor
    Y = dy - iy * factor
    scale = min(1, px * dx / ix)
    if scale < 1:
        arr = cv2.resize(
            arr, (max(1, round(ix * scale)), max(1, round(iy * scale))), interpolation=cv2.INTER_AREA
        )
    jp = cv2.imencode('.jpg', arr[:, :, :3], [1, 96])[1]
    doc.saveState()
    clip = doc.beginPath()
    clip.rect(x, h - y - dy, dx, dy)
    doc.clipPath(clip, stroke=0, fill=0)
    doc.drawImage(
        ImageReader(io.BytesIO(jp.tobytes())),
        x + X / 2,
        h - y - dy + Y * (1 - pan),
        ix * factor,
        iy * factor,
    )
    doc.restoreState()


def header(i, section):
    box(0, 0, w, h, 'paper')
    doc.bookmarkPage('p' + str(i))
    doc.addOutlineEntry(section, 'p' + str(i), level=0, closed=False)
    lbl(40, 29, 'One Petal', size=9.2)
    put(128, 29, '/', 'Body', 9, 'muted')
    lbl(
        146,
        29,
        section if i in [1, 16, 17, 18] else 'Design notebook    /    ' + records[i - 2]['code'],
        'quiet',
        8.5,
    )
    put(920, 29, '%02d  /  18' % i, 'Mono', 9, 'muted', align='right')
    rule(40, 42, 920)


def foot(i):
    rule(40, 624, 920)
    if i == 1:
        link(40, 648, 'Shot plan', 'plan')
    else:
        link(40, 648, 'Contents', 1)
    if i != 1:
        link(132, 648, 'Shot plan', 'plan')
    if i >= 2 and i <= 15:
        r = records[i - 2]
        link(231, 648, 'Source and settings', repo + r['source'])
        link(395, 648, 'Field guide   ' + ', '.join(r['ids']), 'lessons')
        if i == 12:
            link(658, 648, 'Study the walk', 'sunbefore')
        elif i == 13:
            link(658, 648, 'With sound', 'sunwalk')
        elif i == 14:
            link(658, 648, 'Study the lot', 'sunbefore')
        elif i == 15:
            link(658, 648, 'Blossom model', 'sunpack9')
        else:
            link(658, 648, 'Scene guide', repo + 'docs/studio/SCENES.md')
    else:
        link(231, 648, 'Studio workflow', repo + 'docs/studio/WORKFLOW.md')
        link(395, 648, 'Editing Field Guide', 'lessons')
        link(658, 648, 'Source catalog', repo + 'film/assets/SOURCES.csv')
    link(920, 648, 'Next page   ›' if i < 18 else 'Back to start', i + 1 if i < 18 else 1, 'right')
    doc.showPage()


def hero(i):
    if i == 3883 and test and not (sample / 'm3883.png').exists():
        return sample / 'm3732.png'
    return sample / (('m' if i >= 3528 else '') + f'{i:04d}.png')


def cover():
    header(1, 'Studio reference    /    28 December 2026')
    picture(453, 61, 467, 262.69, hero(3612), 3.3)
    put(40, 116, 'One Petal', 'Serif', 55)
    put(41, 160, 'Visual recipes', 'Italic', 36, 'accent')
    para(
        42,
        198,
        'How the film moves from microscopic detail to a glowing heart, then back to the people at the church.',
        360,
        3,
        pt=13.3,
        lead=18.2,
    )
    lbl(42, 275, f'{edition}     /     24 fps     /     1920 × 1080', 'quiet', 8.8)
    para(
        42,
        298,
        'Open a chapter below. Frame numbers start at zero. Use the T codes to find the original lesson in the Editing Field Guide.',
        375,
        3,
        pt=10.3,
        lead=14.5,
    )
    rule(40, 344, 920)
    lbl(40, 367, 'The journey')
    lbl(495, 367, 'The return')
    for i, r in enumerate(records):
        x = 40 if i < 7 else 495
        y = 391 + 25.2 * (i % 7)
        put(x, y, r['code'], 'Mono', 10, 'accent')
        put(x + 41, y, r['title'], 'Body', 11.4, 'ink', limit=316)
        put(x + 417, y, r['at'], 'Mono', 9.1, 'quiet', align='right')
        touch(x, y - 13, x + 419, y + 5, 2 + i)
    rule(40, 566, 920)
    for x, page, label in [
        (40, 16, 'Typography study'),
        (303, 17, 'Materials and focus'),
        (590, 18, 'Restore, credits and reuse'),
    ]:
        put(x, 597, '%02d' % page, 'Mono', 10, 'muted')
        link(x + 26, 597, label, page, pt=10.8)
    foot(1)


def page(n, r):
    header(n, r['title'])
    title = r['title']
    put(40, 84, title, 'Serif', 31.4, 'ink', limit=848)
    para(41, 110, r['desc'], 855, 2, pt=12, lead=16.1)
    for j, (frame, caption) in enumerate(zip(r['frames'], r['labels'])):
        x = 40 + 297 * j
        p = hero(frame)
        if r['code'] == 'OP11':
            p = detail / f'coatClear{frame}.png'
        if r['code'] == 'OP13':
            p = detail / f'gate-{frame}.jpg'
        picture(x, 147, 286, 160.875, p, px=2.7, contain=(r['code'] == 'OP11'))
        put(x, 325, f'{frame:04d}', 'Mono', 9.1, 'accent')
        put(x + 32, 325, caption, 'Bold', 9.4, 'quiet', limit=246)
    rule(40, 342, 920)
    lbl(40, 364, 'Recreate the shot')
    lbl(548, 364, 'Settings to keep')
    rule(525, 359, 525, 553)
    for j, step in enumerate(r['steps']):
        y = 389 + 56.8 * j
        put(40, y, '%02d' % (j + 1), 'Mono', 10, 'accent')
        para(67, y, step, 434, 3, pt=11.25, lead=15.7)
    para(548, 389, r['settings'], 365, 4, pt=11.1, lead=15.7)
    lbl(548, 461, 'Check in motion')
    para(548, 485, r['check'], 363, 4, pt=11.1, lead=15.6)
    rule(40, 554, 920)
    para(40, 577, r['why'], 460, 3, face='Italic', pt=13.05, lead=16.1, tint='wine')
    para(548, 577, r['use'], 367, 3, pt=10.3, lead=14.3)
    if r['code'] in ['OP11', 'OP13']:
        put(920, 81, 'BEFORE DEPTH BLUR', 'Bold', 8.3, 'accent', track=0.66, align='right')
    foot(n)


def typepage():
    header(16, 'Typography study')
    put(40, 85, 'Make room for the last step', 'Serif', 33)
    para(
        40,
        112,
        'The same picture at frame 3670 with two type settings. Only the verse and its reference move. The final invitation keeps its original placement.',
        878,
        2,
        pt=11.6,
    )
    for x, version, caption in [
        (40, 'previous', 'Earlier baselines    /    876 and 944 px'),
        (488, 'now', f'{edition} baselines    /    926 and 989 px'),
    ]:
        picture(x, 148, 432, 141.05, sample / ('verse-' + version + '.png'), 2.75)
        put(x, 308, caption, 'Bold', 10, 'accent')
    rule(40, 326, 920)
    lbl(40, 351, 'Layer')
    lbl(213, 351, 'Family and weight')
    lbl(417, 351, 'Size')
    lbl(481, 351, 'X  /  Y')
    lbl(596, 351, 'Track')
    lbl(683, 351, 'Entry to exit, seconds')
    data = json.load(open(F / 'docs/studio/type.json'))
    q = data['foreground_presets']['current_ending']['rows']
    values = [data['timeline_tracks']['cosmic_overlay']] + list(q.values())
    for j, (name, r) in enumerate(
        zip(['Heart', 'Verse', 'Verse reference', 'Invitation', 'Organization', 'Address'], values)
    ):
        g = r['alpha_gate']
        y = 377 + 24 * j
        face = {'light': 'Inter Display Light', 'regular': 'Inter Regular', 'medium': 'Inter Medium'}[
            r['face']
        ]
        for pos, value in [
            (40, name),
            (213, face),
            (417, str(r['size_px']) + ' px'),
            (481, '%d / %d' % (r['x_px'], r['baseline_y_px'])),
            (596, '%.3f' % r['tracking']),
            (683, '%.2f   to   %.2f' % (g['start_s'], g['end_s'])),
        ]:
            put(pos, y, value, 'Body' if pos < 417 else 'Mono', 10.9 if pos < 417 else 10.4, 'ink')
        rule(40, y + 8, 920, t=0.4)
    para(
        40,
        538,
        'Use screen pixels from the top-left corner. Y is the baseline. Track is in em. The heart is centered, all ending rows align left.',
        415,
        4,
        pt=10.9,
    )
    para(
        488,
        538,
        'Render the letter mask at 4× and reduce with Lanczos. Add ink last so the depth of field never blurs it. Verify against the full-size master.',
        426,
        4,
        pt=10.9,
    )
    link(
        40,
        600,
        'Opening titles, scale marks and the evening invitation',
        repo + 'docs/studio/TYPE.md',
        pt=10.4,
    )
    link(488, 600, 'Complete tokens, timing and shadows', repo + 'docs/studio/type.json', pt=10.4)
    foot(16)


def style():
    header(17, 'Materials and focus')
    put(40, 85, 'Keep real surfaces in the light', 'Serif', 33)
    para(
        40,
        112,
        'The material inputs at left become the softly lit picture at right. A painted swatch is only the beginning of the surface.',
        880,
        2,
        pt=11.7,
    )
    picture(472, 136, 448, 252, hero(3670))
    lbl(40, 154, 'Garment colors    /    sRGB inputs')
    for i, v in enumerate(['273A50', 'E9E0CE', 'AB6D68', '464B57', 'ADB0A1']):
        x = 40 + i * 82
        box(x, 170, 73, 47, v)
        put(x, 233, '#' + v, 'Mono', 9, 'quiet')
    lbl(40, 266, 'Surface                    roughness           detail')
    entries = [
        ('Tailoring', '0.692', 'Rest-space weave'),
        ('Complexion', '0.486', 'Light through skin'),
        ('Hair', '0.458', 'Separate groom'),
        ('Clear coat', '0.067', 'Car paint, IOR 1.56'),
        ('Rubber', '0.640', 'Tire texture'),
    ]
    for j, (a, b, c) in enumerate(entries):
        y = 289 + 21 * j
        put(40, y, a, 'Body', 10.8)
        put(171, y, b, 'Mono', 10.5)
        put(281, y, c, 'Body', 10.5, 'quiet')
        rule(40, y + 6, 441, t=0.36)
    rule(40, 409, 920)
    lbl(40, 434, 'Background softness    /    147 to 162 seconds')
    x0 = 70
    x1 = 484
    y0 = 575
    span = 111
    for j in [0, 5, 10, 15, 20]:
        yp = y0 - span * j / 20
        rule(x0, yp, x1, t=0.35)
        put(x0 - 8, yp + 3, str(j), 'Mono', 8, 'quiet', align='right')
    for j in [147, 150, 153, 156, 159, 162]:
        xp = x0 + (x1 - x0) * (j - 147) / 15.0
        put(xp, y0 + 16, str(j) + 's', 'Mono', 8.3, 'quiet', align='center')
    from heart.sunrise.lens import focus

    def curve(fn, tint):
        path = doc.beginPath()
        for j, t in enumerate(np.linspace(147, 162, 361)):
            xy = x0 + (x1 - x0) * j / 360, h - y0 + span * fn(t) / 20.0
            (path.moveTo if j == 0 else path.lineTo)(*xy)
        doc.setLineWidth(1.9)
        doc.setStrokeColor(color(tint))
        doc.drawPath(path, fill=0, stroke=1)

    current = focus
    if west:
        from heart.west.ending import FixedLens

        curve(focus, 'line')
        current = FixedLens.iris
    curve(current, 'accent')
    for t, label, Y in [(150.48, 'Arrivals', 516 if west else 532),
                        (155.44, 'Touchdown', 516 if west else 492)]:
        xp = x0 + (x1 - x0) * (t - 147) / 15.0
        yp = y0 - span * current(t) / 20.0
        doc.setFillColor(color('accent'))
        doc.circle(xp, h - yp, 3, fill=1, stroke=0)
        put(xp + 5, Y, label, 'Bold', 8.5, 'accent')
    lbl(548, 434, 'What to preserve')
    para(
        548,
        458,
        'The rose line holds at 8.55 output pixels for the whole scene. The pale curve shows the earlier focus change. The lens still separates the near cars from the church.'
        if west else 'The curve is the base blur control in output pixels. Lower means clearer. The camera holds 3.21 px through the greeting. Near and far surfaces use different apertures.',
        369,
        5,
        pt=11.1,
        lead=15.7,
    )
    para(
        548,
        534,
        'The flower stays on its own sharp plate. Check the shadows, the car glass and the shoulders before applying the lens.',
        369,
        4,
        pt=11.1,
        lead=15.7,
    )
    link(548, 598, 'Open the optical recipe', repo + ('film/heart/west/ending.py' if west else 'film/heart/sunrise/lens.py'), pt=10.2)
    foot(17)


def end():
    header(18, 'Restore, credits and reuse')
    put(40, 85, 'Pick the smallest edit that works', 'Serif', 33)
    para(
        40,
        112,
        'East to West replaces frames 1464 to 2003 and 3528 to 3887. The new voice sits between 65.68 and 73.90 seconds. Work on a copy and keep the Morning master.'
        if west else 'The first 147 seconds belong to the revised Invitation. The new Morning picture begins at frame 3528. Work on a copy and leave the previous master intact.',
        872,
        2,
        pt=11.6,
    )
    entries = [
        (
            '01',
            'Use an existing shot',
            'Use the matching master and clip. Open the shot plan for the timing, the scene map for the source clock and the studio register for files. Identify both untouched neighbors.',
            'Production notes',
            'suncredits',
        ),
        (
            '02',
            'Change the lens or type',
            'Recover 01 to 08 for the background and motion. Parts 09 to 11 preserve flower geometry, surface material and stone. Retrace the flower at 48 samples and check the hashes.',
            'Restore instructions',
            repo + 'docs/studio/SETUP.md',
        ),
        (
            '03',
            'Change the performance',
            'Use the private Blender file to study all 13 rigs. Match its frame 1 to film frame 3528. Revise the production movement, check the shoes and render each sample density with its matching reference.',
            'Blender study',
            'sunrig',
        ),
        (
            '04',
            'Start another style',
            'Copy the blank profile. Pick the traits to carry forward. Test a wide shot, a readable middle and a quiet close. Save the approved differences under a new version and archive the previous one.',
            'Blank profile',
            repo + 'docs/studio/templates/style.json',
        ),
    ]
    for j, (num, title, body, cta, url) in enumerate(entries):
        x = 40 + 450 * (j % 2)
        y = 154 + 127 * (j // 2)
        rule(x, y, x + 430)
        put(x, y + 25, num, 'Mono', 10, 'accent')
        put(x + 30, y + 25, title, 'Bold', 12.1)
        para(x, y + 46, body, 425, 4, pt=10.6, lead=14.2)
        link(x, y + 109, cta, url)
    rule(40, 410, 920)
    lbl(40, 437, 'Source credits')
    para(
        40,
        465,
        'Walking motion adapted from the 100STYLE Dataset by '
        + credit['creator']
        + ', Neutral_FW. Retimed for individual walks and combined with new poses, steps, turns and gestures. Licensed under CC BY 4.0.',
        416,
        5,
        pt=10.9,
        lead=15.3,
    )
    link(40, 548, '100STYLE Dataset', credit['source'])
    link(189, 548, 'CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/')
    link(294, 548, 'Source DOI', 'https://doi.org/10.5281/zenodo.8127870')
    para(
        490,
        465,
        'Head and hand bases and twelve shape inputs from MakeHuman, CC0. Inter faces use the SIL Open Font License. The supplied TV footage and approved voices stay in the private film package.',
        426,
        5,
        pt=10.9,
        lead=15.3,
    )
    link(
        490,
        548,
        'MakeHuman license',
        'https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md',
    )
    link(647, 548, 'Inter license', repo + 'film/assets/fonts/OFL-Inter.txt')
    rule(40, 574, 920)
    para(
        40,
        598,
        f'Created using Blender.   •   One Petal, {edition} edit   •   Private production reference   •   Code '
        + book['source_revision'][:9],
        870,
        1,
        pt=10.1,
        tint='muted',
    )
    foot(18)


if __name__ == '__main__':
    new_document(target, 'One Petal | Visual recipes')
    cover()
    for i, r in enumerate(records, 2):
        page(i, r)
    typepage()
    style()
    end()
    doc.save()
    preview = here / ('draft' if test else 'print')
    preview.mkdir(exist_ok=True)
    d = fitz.open(target)
    assert d.page_count == 18 and len(d.get_toc()) == 18
    alllinks = []
    tiled = Image.new('RGB', (3 * 321, 6 * 226), '#CEC2C0')
    for i, p in enumerate(d, 1):
        l = p.get_links()
        alllinks += l
        assert len(l) >= 5 and ('%02d  /  18' % i) in p.get_text(), (i, len(l), p.get_text()[:120])
        for linkinfo in l:
            if linkinfo['kind'] == fitz.LINK_URI:
                assert linkinfo['uri'].startswith('https://')
            if linkinfo['kind'] == fitz.LINK_GOTO:
                assert 0 <= linkinfo['page'] < len(d)
        pix = p.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)
        pix.save(preview / ('%02d.png' % i))
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        im.thumbnail((318, 222), Image.Resampling.LANCZOS)
        tiled.paste(im, (321 * ((i - 1) % 3), 226 * ((i - 1) // 3)))
    tiled.save(preview / 'grid.jpg', quality=94)
    print(
        'Pages, all links and destinations verified, bytes',
        len(d),
        len(alllinks),
        len(allurls),
        target.stat().st_size,
    )
