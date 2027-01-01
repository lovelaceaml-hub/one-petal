"""Make a private, data-only companion to the checked studio builders."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import cv2
import fitz
import numpy as np

W, F, K = [Path(os.environ[q]).resolve() for q in ('W', 'F', 'K')]
if not __debug__:
    raise RuntimeError('Run with assertions enabled')
if any(f == F or F in f.parents for f in (W, K)):
    raise ValueError('Private data needs a separate directory')
if len(sys.argv) > 1:
    raise ValueError('The package command accepts only the completed film and guide inputs')
root = K / 'Finishing'
builder = F / 'docs/studio/builders'
final = root / 'Studio inputs.zip'
outroot = W / 'tmp' / 'checked-bundle'
if outroot.exists():
    raise FileExistsError('Choose a fresh private directory for the restore test')
if final.exists():
    raise FileExistsError('Keep the earlier bundle. Choose a fresh output')
material = json.loads((W / 'studio/material.json').read_text())
links = json.loads((W / 'tmp/review-links.json').read_text())
assert re.fullmatch('[0-9a-f]{40}', material['root'])
all_written = {}


def approved_url(address):
    from urllib.parse import urlsplit

    split = urlsplit(address)
    return (
        split.scheme == 'https'
        and split.hostname in ('docs.google.com', 'drive.google.com', 'github.com')
        and not split.username
        and not split.password
        and not any(x in split.query.lower() for x in ['token=', 'secret=', 'key='])
    )


def sha(data):
    return hashlib.sha256(data).hexdigest()


def item(key, payload):
    assert key not in all_written
    if isinstance(payload, bytes):
        all_written[key] = payload
    elif isinstance(payload, Path):
        all_written[key] = payload.read_bytes()
    else:
        all_written[key] = json.dumps(payload, ensure_ascii=False, indent=2).encode() + b'\n'


keys = 'suncredits sunarrive sunpack9 sunbefore sunwalk sunrig sunsetrecords styleraw plan lessons studio sun evidence'.split()
keys += 'sunverify sunguide sunclip sunfilm sunflower stylepdf sunsetread'.split()
records = {}
for key in keys:
    name = 'verified:' + key
    obj = links[name]
    assert approved_url(obj['url']) and (
        'hash' not in obj or (obj['hash'] and obj['private'] and obj['folder'])
    ), key
    records[name] = {'url': obj['url']}
item('tmp/review-links.json', records)
item('motion-credit.json', W / 'motion-credit.json')
manual = json.load(open(W / 'manual-paths.json'))
manual = {k: manual[k] for k in 'arrival clip flower plan play walk'.split()}
assert all(map(approved_url, manual.values()))
item('manual-paths.json', manual)
item('studio/material.json', material)
for i in (3612, 3639, 3678):
    item('qa/coatClear%d.png' % i, W / ('qa/coatClear%d.png' % i))
for i in (3603, 3639, 3693):
    item('qa/gate-%d.jpg' % i, W / ('qa/gate-%d.jpg' % i))
for tag in ['verse-now', 'verse-previous']:
    s = 'studio/samples/' + tag + '.png'
    item(s, W / s)
item('qa/3552.png', W / 'qa/3552.png')
for i in [3528, 3612, 3644, 3670, 3708, 3731, 3883]:
    s = 'studio/samples/m%d.png' % i
    item(s, W / s)
for source in (
    'One Petal - Source checks.json',
    'One Petal - Cast and fleet.json',
    'One Petal - Design records.json',
    'Spoken cues.csv',
):
    item('review/Finishing/' + source, root / source)
for source in ('10b - On the way in.png', '11 - Morning arrivals.png'):
    item('review/Stills/' + source, K / 'Stills' / source)
intro = f"""One Petal | Studio inputs
Morning, 28 December 2026. Keep with the private project in Media Production.

For viewing open the film. For reference use Current in the Studio register.
For a new design open Visual recipes, choose an OP example and follow its
T codes in the Editing Field Guide. Keep retired work on the History tab.
Code and recovery instructions at the handoff revision
https://github.com/lovelaceaml-hub/one-petal/tree/{material['root']}/docs/studio/builders

Rebuild the two illustrated guides and the studio register

1. Verify the ZIP against the release inventory. Unzip into an empty
private directory W and run sha256sum --quiet --check SHA256.txt there.
2. Set K to W/review. Copy studio/samples/m3883.png to
review/Stills/12 - The blossom.png. Both use the same 16-bit picture. Use the approved
previous release for R. The earlier master and six-page illustrated guide
remain the sources for the unchanged part of the film. K is a work copy.
3. Follow the linked builder instructions. You need the early frame
extractor, both PDF builders, the studio audit export, data preparation and
the spreadsheet builder. The supplied late frames and studies let you skip
Blender, lensed stills, garment crops, gate studies, type comparison and
the separate source evidence scan. Do not reuse those frames after changing
the shot. This package is read-only reference data, with no renderer.
4. Review private locations in studio/material.json, tmp/review-links.json
and manual-paths.json. Check owner and access at the destination before any
update. Append the archive's own private URL in tmp/review-links.json as
the url field of verified:studioinputs to include it on the Files sheet.
The workbook and plan links must remain live when updating.
5. The private records identify files by code. For a new edition update the
production settings first. Record evidence and give the new design an ID.
Version the assets. Retain the old edition and the credit notices. Keep
these maps, the media and credit data out of all source repositories.

One Petal was created using Blender. Motion credits follow.
"""
creator = json.loads((W / 'motion-credit.json').read_text())
intro += '100STYLE Dataset by ' + creator['creator'] + '\n' + creator['source'] + '\n'
intro += (
    'Neutral_FW adapted and retimed, CC BY 4.0 International.\nhttps://creativecommons.org/licenses/by/4.0/\n'
)
intro += 'MakeHuman bases and targets, CC0. See Production notes and sources.txt.\n'
item('Read me.txt', intro.encode())
assert all(x.endswith(('.csv', '.png', '.jpg', '.txt', '.json')) for x in all_written)
for name, raw in all_written.items():
    if name.endswith(('.txt', '.csv', '.json')):
        assert os.fsencode(W) not in raw and os.fsencode(K) not in raw
        assert not re.search(rb'[A-Za-z0-9+._%-]+@[A-Za-z0-9.-]+[.][a-zA-Z]{2,}', raw)
        assert not re.search(rb'(?i)(?:access_token|refresh_token|api_key|client_secret)[=:]', raw)
with ZipFile(final, 'x', ZIP_DEFLATED, compresslevel=2) as z:
    for key, b in all_written.items():
        z.writestr(key, b)
    z.writestr('SHA256.txt', ''.join(sha(b) + '  ' + key + '\n' for key, b in all_written.items()))
print('Private study data', final.stat().st_size, len(all_written), 'items plus hashes', flush=True)
assert final.stat().st_size < 104857600
outroot.mkdir(parents=True, exist_ok=False)
with ZipFile(final) as z:
    assert z.namelist() == list(all_written) + ['SHA256.txt']
    for line in z.read('SHA256.txt').decode().splitlines():
        digest, name = line.split('  ', 1)
        data = z.read(name)
        assert name in all_written and digest == sha(data) == sha(all_written[name])
        path = outroot / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
all_written.clear()
env = {**os.environ, 'W': str(outroot), 'K': str(outroot / 'review')}
last = outroot / 'studio/samples/m3883.png'
still = K / 'Stills/12 - The blossom.png'
a, b = (cv2.imread(str(f), -1) for f in (last, still))
assert a is not None and a.shape == (1080, 1920, 3) and a.dtype == np.uint16 and np.array_equal(a, b)
shutil.copy2(last, outroot / 'review/Stills/12 - The blossom.png')


def build(name, *args):
    return subprocess.check_output([sys.executable, str(builder / name), *args], env=env, cwd=F, text=True)


audit = outroot / 'studio/updated.json'
build('../audit.py', '--export', audit)
assert json.loads(audit.read_text()) == json.loads((W / 'studio/updated.json').read_text())
samples = build('example_frames.py').split()
build('fetch_frames.py', *samples)
print(len(samples), 'exact frames from the previous master', flush=True)
print(build('book.py').splitlines()[-1], flush=True)
print(build('manual.py').splitlines()[-1], flush=True)
print(build('prepare.py').splitlines()[0], flush=True)
restored = json.loads((outroot / 'studio/data.json').read_text())
assert len(restored['files']) == len(material['files']) + 8
assert all(
    restored['urls'][key] == records['verified:' + tag]['url']
    for key, tag in [('Watch', 'sunfilm'), ('Ending', 'sunclip'), ('Designs', 'stylepdf')]
)


def pdfcheck(x, y):
    with fitz.open(x) as a, fitz.open(y) as b:
        assert a.get_toc() == b.get_toc() and len(a) == len(b)
        for left, right in zip(a, b):
            assert left.get_text() == right.get_text()
            assert left.get_pixmap().digest == right.get_pixmap().digest
            assert [(v.get('uri'), v.get('page')) for v in left.get_links()] == [
                (v.get('uri'), v.get('page')) for v in right.get_links()
            ]
        print('Reproduced', len(a), 'pages, text, destinations and pixels', flush=True)


for p in ('One Petal - Visual recipes.pdf', 'One Petal - Illustrated guide.pdf'):
    pdfcheck(outroot / 'review' / p, K / p)
print('Rebuilt guide inputs checked', flush=True)
