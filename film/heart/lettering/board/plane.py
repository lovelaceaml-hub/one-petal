"""Draw the sightlines on the Paris approach with the petal and tower kept in front."""

from pathlib import Path
from reportlab.pdfbase.pdfmetrics import stringWidth
from layout import BRASS, LINEN, NAVY, tc
from strips import Strip
from fonts import install
from pictures import digest
import argparse, json

IVORY = '#FFFDF5'
AMBER = '#B3EBDD'
ROSE = '#FBB0A9'
GLASS = '#B3EBDD'


def stroke(q, x1, y1, x2, y2, tone, width=0.7, dots=()):
    c = q.c
    c.saveState()
    if dots:
        c.setDash(*dots)
    q.line(x1, y1, x2, y2, NAVY, width + 1.04)
    q.line(x1, y1, x2, y2, tone, width)
    c.restoreState()


def marker(q, s, x, y, points, ink=AMBER):
    w = stringWidth(s, 'B', 10) + 14
    h = 17
    for a, b in zip(points, points[1:]):
        stroke(q, *a, *b, ink)
    q.dot(*points[-1], 3.15, NAVY)
    q.dot(*points[-1], 1.95, ink)
    q.box(x, y, w, h, NAVY)
    q.txt(x + 7, y + 12, s, 10, 'B', ink)
    return w


def build(a):
    f = 1029
    data = json.loads((a.frames / 'pictures.json').read_text())
    picture = a.frames / f'{f}.jpg'
    if not picture.is_file() or digest(picture) != data['frames'][str(f)]['sha256']:
        raise ValueError('Need the Paris reference frame')
    install(a.fonts)
    q = Strip(a.frames, 292)
    q.pic(f, 0, 0, 468)
    x, y = 23.4, 13.16
    for x0, y0, x1, y1 in [
        (x, y, 468 - x, y),
        (468 - x, y, 468 - x, 263.25 - y),
        (468 - x, 263.25 - y, x, 263.25 - y),
        (x, 263.25 - y, x, y),
    ]:
        stroke(q, x0, y0, x1, y1, IVORY, 0.54, ([2.6, 3.5], 0))
    for sx, dx in [(x, 1), (468 - x, -1)]:
        for sy, dy in [(y, 1), (263.25 - y, -1)]:
            stroke(q, sx, sy, sx + dx * 9, sy, IVORY)
            stroke(q, sx, sy, sx, sy + dy * 9, IVORY)
    stroke(q, 24, 193, 254, 193, GLASS, 0.85, ([5, 3], 0))
    stroke(q, 337, 193, 444, 193, GLASS, 0.85, ([5, 3], 0))
    q.c.saveState()
    q.c.setFillAlpha(0.48)
    q.box(47, 215, 374, 31, NAVY)
    q.c.restoreState()
    stroke(q, 47, 215, 421, 215, AMBER, 0.65)
    stroke(q, 47, 246, 421, 246, AMBER, 0.65)
    marker(q, 'Open sky', 37, 30, [(92, 46), (120, 61), (149, 84)], GLASS)
    marker(q, 'Near ironwork', 342, 31, [(362, 48), (327, 56), (296, 69)], AMBER)
    marker(q, 'Petal', 95, 148, [(128, 156), (154, 156), (184, 136)], ROSE)
    marker(q, 'Skyline', 357, 161, [(373, 177), (373, 184), (353, 193)], GLASS)
    marker(q, '5% guide', 368, 91, [(417, 99), (435, 99), (444.6, 110)], LINEN)
    q.txt(234, 234, 'Keep this area free for optional captions', 10.2, 'B', LINEN, 'c')
    q.k(
        12,
        281,
        'Paris  /  Hold on the picture  /  ' + ('Layout study' if a.mode == 'plan' else 'Light'),
        BRASS,
        sz=8.5,
    )
    q.txt(456, 281, tc(f) + '   /   f' + str(f), 9.65, 'B', LINEN, 'r')
    a.out.mkdir(exist_ok=True, parents=True)
    meta = q.save(a.out / 'paris-layout.jpg')
    meta.update(
        alt='The Paris frame marks the tower, open sky, petal, skyline and optional captions. The voice names the cities as the petal approaches the ironwork.',
        mode=a.mode,
        frame=f,
        clock=tc(f),
        video_sha256=data['sha256'],
    )
    (a.out / 'paris-layout.json').write_text(json.dumps(meta, indent=2) + '\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('frames', 'fonts', 'out'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--mode', choices=['plan', 'final'], required=True)
    build(p.parse_args())
