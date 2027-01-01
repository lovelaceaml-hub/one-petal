"""Build the external data snapshot from local catalogs and checked private references."""

import csv
import json
import os
from pathlib import Path

D = Path(os.environ['W']) / 'studio'
F = Path(os.environ['F'])
K = Path(os.environ['K'])


def read(x):
    return json.loads(x.read_text())


def table(x):
    return list(csv.DictReader(x.open(encoding='utf8', newline='')))


refs = read(D / 'material.json')
audit = read(D / 'updated.json')
base = 'https://github.com/lovelaceaml-hub/one-petal/blob/' + refs['root'] + '/'
registry = read(K / 'Finishing/One Petal - Design records.json')
characters = read(K / 'Finishing/One Petal - Cast and fleet.json')
evidence = read(K / 'Finishing/One Petal - Source checks.json')
chapters = read(F / 'docs/studio/scenes.json')
typ = read(F / 'docs/studio/type.json')
screen = typ['timeline_tracks']
urls = read(D.parent / 'tmp/review-links.json')


def private(k):
    return urls['verified:' + k]['url']


def shortlicense(s):
    for prefix, words in [
        ('CC0', 'CC0'),
        ('CC BY 3.0', 'CC BY 3.0'),
        ('CC BY 4.0', 'CC BY 4.0'),
        ('public domain', 'Public domain'),
        ('CC BY', 'Attribution'),
        ('ODbL and', 'ODbL + public domain'),
        ('ODbL', 'ODbL'),
        ('Free for', 'Source terms'),
        ('ElevenLabs', 'Provider terms'),
        ('Copernicus', 'Copernicus DEM'),
        ('open data', 'Open data with credit'),
    ]:
        if s.casefold().startswith(prefix.casefold()):
            return words
    return s


def shown(s, idx):
    if s.startswith('music/voice'):
        return 'Private voice recording group' if 'original' in s else 'Voice room response'
    if s.startswith('music/score'):
        return 'Score mix'
    if s.startswith('audio/reference/'):
        return 'Listening reference'
    if s.startswith('cosmos/data/sprites.f16'):
        return 'Legacy galaxy plate ' + s.split()[-1]
    if s.startswith('audio/'):
        return s[6:].split(' ')[0].rsplit('.', 1)[0].replace('_', ' ')
    if s.startswith('heart/harbor/models/'):
        return 'Harbor building ' + s.split('/')[-1]
    if s.startswith('heart/liberty/'):
        return 'Liberty model ' + s.split('/')[-1]
    x = s.removeprefix('../')
    x = x.split('/', 1)[-1]
    if x.startswith('data/'):
        x = x[5:]
    if x.startswith('tex/'):
        x = x[4:]
    x = x.split(' (')[0] if len(x) > 58 else x
    if x == 'matter.json':
        x = 'Molecular material / source ' + str(idx)
    if len(x) > 65:
        x = x.split(' ')[0] + ' group'
    return x.replace('file/', '')


sources = []
pkgs = []
for typ_, path, report, dest in [
    ('asset', 'film/assets/SOURCES.csv', 'sources', sources),
    ('pkg', 'tools/sources.csv', 'packages', pkgs),
]:
    rows = table(F / path)
    for a, e, proof in zip(audit[report], rows, evidence[report], strict=True):
        digest = a['sha256'] or ''
        assert digest == e['sha256'], (a['id'], a['line'])
        assert proof['id'] == a['id'] and proof['ledger_sha256'] == a['sha256']
        label = shown(e['file'], a['line']) if typ_ == 'asset' else e['file']
        if typ_ == 'asset' and e['file'].startswith('micro/matter.json (atoms of poplar'):
            label = 'Cellulose synthase and glucose strand'
        usage = a['use']
        if usage == 'Cataloged':
            usage = 'Check in source'
        if e['file'].startswith('polyhaven/potted_plant_02'):
            usage = 'Hidden in Morning'
        dest.append(
            [
                a['id'],
                a['group'].replace('_', ' • '),
                label,
                shortlicense(a['license']),
                usage,
                'Recorded' if digest else 'Unrecorded',
                'Line ' + str(a['line']),
                digest or None,
                base + path + '#L' + str(a['line']),
                proof['state'],
            ]
        )
    dest.sort(key=lambda r: (r[1].lower(), r[2].lower(), r[0]))
designs = [
    [q['code'], q['title'], q['at'], ', '.join(q['ids']), q['check'], 'Recipe', base + q['source']]
    for q in registry['designs']
]
shots = []
for i, s in enumerate(chapters['scenes']):
    path = (F / 'docs/studio' / s['handoffs'][0].split('#')[0]).resolve().relative_to(F)
    shots.append(
        [
            f'S{i + 1:02}',
            s['title'],
            s['start'],
            s['end'],
            None,
            s['transition'],
            'Source',
            base + path.as_posix(),
        ]
    )
looks = [
    [v['id'].replace('_', ' '), v['start'], v['end'], v['visual'], v['overlap_note']]
    for v in chapters['visual_ranges']
]
casts = []
for row in characters['people']:
    c = row['wardrobe']
    casts.append(
        [
            row['id'],
            ('Left' if row['side'] < 0 else 'Right'),
            row['height'],
            row['stride'],
            row['beat'],
            row['cue'],
            row['hold'],
            '#' + c[0].upper(),
            ('#' + c[1].upper() if c[1] else 'Suit'),
            row['groom_seed'],
            row['vertices'],
            row['triangles'],
        ]
    )
cars = [
    [
        v['id'],
        v['row'],
        v['profile'].capitalize(),
        '#' + v['paint_srgb'],
        v['size_factor'],
        v['x_m'],
        v['y_m'],
        v['yaw_rad'],
    ]
    for v in characters['vehicles']
]
fleet = [
    [
        k.capitalize(),
        d['length'],
        d['width'],
        d['height'],
        d['wheelbase'],
        d['track'],
        d['tyre'],
        'Yes' if d['rails'] else 'No',
        None,
    ]
    for k, d in characters['profiles'].items()
]
time = table(K / 'Finishing/Spoken cues.csv')
cues = []
for q in time:
    cue, start, end, lo, hi = list(q.values())
    frames = int(lo)
    idx = next(i for i, x in enumerate(chapters['scenes'], 1) if x['start'] <= frames < x['end'])
    cues.append([cue, float(start), float(end), int(lo), int(hi), f'S{idx:02}', None])
faces = {'light': 'Inter Display Light', 'regular': 'Inter Regular', 'medium': 'Inter Medium'}
types = [
    ['Opening', 'Inter Display Light', 76, 960, 896.4, 0, 'Center', '0.20 to 3.60 s', 'Original'],
    ['Temple', 'Inter Medium', 48, 144, 894, 0, 'Left', '14.68 to 19.12 s', 'Daylight'],
    ['Temple rule', 'Inter Medium', 37, 144, 1004, 0.062, 'Left', 'Tracked width', 'Daylight'],
    ['Departure', 'Inter Display Light', 81, 960, 893, 0, 'Center', '20.04 to 23.46 s', 'Daylight'],
    [
        'Evening invitation',
        'Inter Display Light',
        84,
        960,
        588.6,
        0,
        'Center',
        '2318 to 2446 f',
        'Inherited',
    ],
    ['Evening detail', 'Inter Regular', 44, 960, 1020.6, 0.01, 'Center', '2349 to 2446 f', 'Inherited'],
    ['Measurement', 'Inter Medium', 40, 144, 1023.84, 0.06, 'Left', 'Scale-driven', 'Multiple'],
]
for name, row in zip(
    ['Heart', 'Verse', 'Verse reference', 'Invitation', 'Organization', 'Card detail'],
    [screen['cosmic_overlay'], *typ['foreground_presets']['current_ending']['rows'].values()],
):
    g = row['alpha_gate']
    types.append(
        [
            name,
            faces[row['face']],
            row['size_px'],
            row['x_px'],
            row['baseline_y_px'],
            row['tracking'],
            row['align'].title(),
            '%.2f to %.2f s' % (g['start_s'], g['end_s']),
            'Heart' if name == 'Heart' else 'Morning',
        ]
    )
links = {
    'Source code': base + 'docs/studio/README.md',
    'Shot plan': refs['plan'],
    'Studio folder': refs['studio'],
    'Field guide': refs['lessons'],
    'Visual profile': base + 'docs/studio/STYLE.md',
    'Type guide': base + 'docs/studio/TYPE.md',
    'Set recovery': base + 'docs/studio/SETUP.md',
    'Watch': private('sun'),
    'Ending': private('sunwalk'),
    'Designs': private('styleraw'),
    'Study': private('sunbefore'),
    'Release notes': base + 'docs/studio/CHANGES.md',
    'Film files': private('sun'),
    'Record changes': base + 'docs/studio/WORKFLOW.md',
}
for label, key in [('Render notes', 'renderreport'), ('Frame times', 'measurements')]:
    if 'verified:' + key in urls:
        links[label] = private(key)
files = list(refs['files'])


def addition(kind, title, txt, key):
    if 'verified:' + key in urls:
        files.insert(0, [kind, title, txt, private(key)])


for spec in [
    (
        'Verification',
        'Source checks',
        'Match by stable ID. See matching copies, file groups and remaining gaps.',
        'evidence',
    ),
    (
        'Reference',
        'Studio inputs',
        'Rebuild the guides and the register. Keep this private link map with the editing materials.',
        'studioinputs',
    ),
    (
        'Recovery',
        'Set checksums',
        'Verify all eleven parts before restoring the set or the prepared blossom.',
        'sunsetread',
    ),
    (
        'Verification',
        'Movie checks',
        'Checksums, timing, stream continuity and picture comparisons.',
        'sunverify',
    ),
    (
        'Reference',
        'Illustrated shot notes',
        'Seven pages of film frames, including the landing and gesture study.',
        'sunguide',
    ),
    (
        'Reference',
        'Visual recipes',
        'Eighteen pages with 14 examples, source and measurement records.',
        'stylepdf',
    ),
    (
        'Pictures',
        'Last hold',
        'Clean flower and ledge at frame 3883, five frames before the end.',
        'sunflower',
    ),
    (
        'Review',
        'Come and see',
        '20.25 seconds with sound, from the last light to the final hold.',
        'sunclip',
    ),
    ('Review', 'Morning film', 'Current 162-second 1080p viewing copy.', 'sunfilm'),
]:
    addition(*spec)
for label, key in [('Watch', 'sunfilm'), ('Ending', 'sunclip'), ('Designs', 'stylepdf')]:
    if 'verified:' + key in urls:
        links[label] = private(key)
result = dict(
    designs=designs,
    shots=shots,
    looks=looks,
    cast=casts,
    cars=cars,
    fleet=fleet,
    sound=cues,
    type=types,
    sources=sources,
    packages=pkgs,
    files=files,
    history=refs['priors'],
    urls=links,
    reference=refs['root'],
    bases=base,
    extra={
        'input': private('sunsetrecords'),
        'roles': private('sunrig'),
        'walk': private('sunbefore'),
        'schema': private('styleraw'),
        'sound': next(q[-1] for q in refs['files'] if q[1] == 'Spoken landmarks'),
    },
)
(D / 'data.json').write_text(json.dumps(result, ensure_ascii=False))
print({k: len(v) for k, v in result.items() if type(v) == list})
print(max(len(s[2]) for s in sources), max(len(s[3]) for s in sources), max(len(s[5]) for s in shots))
