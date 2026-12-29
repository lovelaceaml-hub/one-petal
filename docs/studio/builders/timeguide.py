"""Reissue the private timing guide from the CSV and matching stills."""

import csv
import os
import statistics
from decimal import Decimal as N, ROUND_HALF_UP
from pathlib import Path

import fitz
from book import W, h, w, box, detail, lbl, link, links, new_document, para, picture, put, rule, sample
from heart.sunrise import density

out = Path(os.environ['TIME_RECORDS'])
target = out / 'One Petal - Morning render notes.pdf'
if target.exists():
    raise FileExistsError('Retain the verified guide and use a fresh folder')
doc = new_document(target, 'One Petal | Morning render notes')
data = list(csv.DictReader((out / 'One Petal - Exposure times.csv').open()))
ts = {int(r['film_frame_0']): N(r['elapsed_seconds']) for r in data}
assert len(data) == 353 and sorted(ts) == list(range(3535, 3888)) and sum(ts.values()) == N('10611.60')
for r in data:
    f = int(r['film_frame_0'])
    assert r['asset_revision'] == '259bb410affb6fe216bc00963fe3251fd4e012b3'
    assert f - 3527 == int(r['fitting_room_frame_1'])
    assert int(r['sample_count']) == density(f)
    assert r['timecode_24fps'] == '00:%02d:%02d:%02d' % (f // 1440, f // 24 % 60, f % 24)
    assert 0 <= N(r['fraction_rgb_samples_changed_over_0.01']) <= N('.26')
    assert int(r['visitor_matte_pixels']) > 1200 and ts[f] > 0
root = links['studioDoc'].replace('/tree/', '/blob/')


def start(p, title):
    box(0, 0, w, h, 'paper')
    doc.bookmarkPage('p' + str(p))
    doc.addOutlineEntry(title, 'p' + str(p), level=0, closed=False)
    lbl(40, 29, 'One Petal', size=9.2)
    put(128, 29, '/', 'Body', 9, 'muted')
    lbl(146, 29, 'Morning    /    28 Dec 2026    /    Production record', 'quiet', 8.5)
    put(920, 29, '%02d  /  02' % p, 'Mono', 9, 'muted', align='right')
    rule(40, 42, 920)
    put(40, 87, title, 'Serif', 36)


def close(p):
    rule(40, 624, 920)
    link(40, 648, 'Studio register', 'assetbook')
    link(192, 648, 'Timings by frame', 'measurements')
    link(362, 648, 'Setup and restore', root + '/SETUP.md')
    link(529, 648, 'Film checks', 'sunverify')
    link(663, 648, 'Ending with sound', 'sunclip')
    link(920, 648, 'Edit routes' if p == 1 else 'Measured times', 2 if p == 1 else 1, align='right')
    doc.showPage()


start(1, 'How long the walkers took to render')
put(
    40,
    111,
    'A measured baseline for the 15-second ending. The times include clothing, shadows and reflections as the people move.',
    'Body',
    11.2,
    'quiet',
)
picture(40, 132, 419, 235.69, sample / 'm3604.png')
put(40, 387, 'Frame 3604    /    2:30.17    /    16 samples per pixel', 'Mono', 9, 'quiet')
lbl(491, 147, 'Total time inside 353 moving exposures')
put(488, 195, '2 h  56 m  52 s', 'Serif', 41, 'wine')
para(
    491,
    217,
    'The individual frame timers add up to 10,611.60 seconds. This excludes set construction, tests, the flower, encoding and upload. Use this figure only for the moving layer.',
    418,
    4,
    pt=11.6,
    lead=16.7,
)
rule(491, 275, 920)
lbl(491, 295, 'Machine and shot')
para(
    491,
    317,
    'Blender 5.3.1, Cycles CPU, four threads, 16 GiB available to the job. Each moving exposure used a 2,048 px wide frame and a matching empty exposure. The clean set is 3,200 × 1,800 at 64 samples. Delivery is 1,920 × 1,080 at 24 fps.',
    422,
    5,
    pt=11.6,
    lead=16.4,
)
box(40, 409, 880, 27, 'cloud')
for x, t in [
    (51, 'Samples'),
    (146, 'Film frames, inclusive'),
    (425, 'Count'),
    (513, 'Median'),
    (631, 'Observed range'),
    (813, 'Sum'),
]:
    lbl(x, 427, t, 'wine', 8)
for j, (n, span) in enumerate(
    [(6, '3535 to 3551, 3784 to 3887'), (8, '3552 to 3572, 3735 to 3783'), (16, '3573 to 3734')]
):
    vals = [ts[int(r['film_frame_0'])] for r in data if int(r['sample_count']) == n]
    m = statistics.median(vals).quantize(N('.01'), rounding=ROUND_HALF_UP)
    y = 455 + j * 29
    for x, t in [
        (51, str(n)),
        (146, span),
        (425, str(len(vals))),
        (513, f'{m:.2f} s'),
        (631, f'{min(vals):.2f} to {max(vals):.2f} s'),
        (813, f'{sum(vals):,.2f} s'),
    ]:
        put(x, y, t, 'Mono', 10.7)
    rule(40, y + 10, 920)
lbl(40, 548, 'Estimate one change')
para(
    40,
    571,
    'For a one-second gesture inside frames 3573 to 3734, start with 24 × 39.825 seconds, or about 16 minutes of moving frames. Add setup, neighboring motion and checks separately. Test three frames on the new host first. Frames 3528 to 3534 use the opening layers and have no moving exposure.',
    863,
    3,
    pt=11.6,
    lead=16.9,
)
close(1)
start(2, 'Choose what to rebuild')
put(
    40,
    111,
    'Use the smallest change that preserves the shot. These three examples use the same camera, scene and film clock.',
    'Body',
    11.2,
    'quiet',
)
for x, i, caption in [
    (40, 3552, 'Reveal    /    3552'),
    (338, 3644, 'Exchange    /    3644'),
    (636, 3883, 'Rest    /    3883'),
]:
    picture(x, 132, 284, 159.75, detail / '3552.png' if i == 3552 else sample / f'm{i}.png')
    put(x, 311, caption, 'Mono', 9.6, 'quiet')
d = [
    (
        '01',
        'Blur, grade or type',
        'Restore the eleven set archives. Regenerate the foreground from its baked inputs if needed. Change the lens or lettering, then check frames 3612, 3644, 3670 and 3887 at delivery size. The verse and citation baselines are 926 and 989 px.',
        'Restore steps',
        root + '/SETUP.md#short-restore-with-the-baked-flower',
    ),
    (
        '02',
        'A gesture or walk',
        'Open the fitting room. Subtract 3527 from the zero-based film frame to find its Blender frame. Adjust the production motion, check the soles and the neighboring people, then render the affected exposures with the same empty pass and shutter.',
        'Study the rigs',
        'sunrig',
    ),
    (
        '03',
        'Cars or viewpoint',
        'Use a fresh work folder. Rebuild the clean set and depth, then every matching empty and occupied pass. Check access aisles, wall alignment and feet. A new viewpoint also needs a new foreground contact and framing test.',
        'Set and motion',
        root + '/SETUP.md#route-b-rebuild-the-set-and-movement',
    ),
]
for j, (num, title, body, where, url) in enumerate(d):
    y = 334 + j * 77
    rule(40, y, 920)
    lbl(40, y + 24, num)
    put(77, y + 25, title, 'Serif', 18.5)
    link(77, y + 48, where, url, pt=9.4)
    para(285, y + 21, body, 623, 4, pt=10.75, lead=14.8)
box(40, 570, 880, 43, 'cloud')
put(51, 587, 'Recovery check', 'Bold', 10, 'wine')
para(
    160,
    586,
    'Compare the earlier 3,528 master pictures and the 48 kHz mix. Reopen the assembled film. For a changed picture, start a new check record and keep Morning available for rollback.',
    744,
    2,
    pt=10.2,
    lead=14.4,
)
close(2)
doc.save()
with fitz.open(target) as pdf:
    assert len(pdf) == 2 and len(pdf.get_toc()) == 2
    assert '39.83 s' in pdf[0].get_text() and '989 px' in pdf[1].get_text()
    assert sum(len(p.get_links()) for p in pdf) == 15
    for j, p in enumerate(pdf):
        for a in p.get_links():
            assert a.get('uri', '').startswith('https://') or pdf.xref_get_key(a['xref'], 'Dest') == (
                'array',
                f'[{pdf.page_xref(1 - j)} 0 R/Fit]',
            )
        p.get_pixmap(matrix=fitz.Matrix(0.8, 0.8)).save(W / f'tmp/timing{j}.png')
    print('Checked', target.name, len(pdf), target.stat().st_size)
