"""Save the private guide inputs and prove that the two books can be remade."""
from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

import cv2
import fitz
import numpy as np

KEYS = ('plan lessons sunbefore sunwalk sunpack9 suncredits sunrig '
        'westHome westClips westFinish register wcredits wdesign wcue w01 w03 w04 '
        'wreflect wparis w05 w06 w07 wlanding').split()
DESIGNS = 'One Petal - Design records.json'
BUILDER = Path(__file__).resolve().parent
NAMES = ('One Petal - Visual recipes.pdf','One Petal - Illustrated guide.pdf')


def require(test, problem):
    if not test:
        raise ValueError(problem)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_link(value):
    link = urlsplit(value)
    require(link.scheme=='https' and link.hostname in ('docs.google.com','drive.google.com')
            and not link.username and not link.password
            and not any(q in link.query.lower() for q in ['token=', 'secret=', 'key=']), 'Private link')
    return {'url':value}


def pdfmatch(x, y):
    with fitz.open(x) as a, fitz.open(y) as b:
        require(len(a)==len(b) and a.get_toc()==b.get_toc(), 'Page count or bookmarks')
        for i,(l,r) in enumerate(zip(a,b),1):
            require(l.get_text()==r.get_text(), f'Changed wording at page {i}')
            require(l.get_pixmap().digest==r.get_pixmap().digest, f'Changed pixels at page {i}')
            def links(page):
                return [(v.get('uri'),v.get('page'),tuple(v['from'])) for v in page.get_links()]
            require(links(l)==links(r), f'Changed destinations at page {i}')
        print('Matched text, pictures, links, bookmarks on',len(a),'pages',flush=True)


def add_inputs(work, dest, source):
    info = json.loads((dest/'Finishing'/DESIGNS).read_text())
    require(info['profile']=='one-petal.realistic-3d.west.1' and len(info['designs'])==14, 'Edition')
    links = json.loads((work/'tmp/review-links.json').read_text())
    records = {'verified:'+k:checked_link(links['verified:'+k]['url']) for k in KEYS}
    samples = work/'studio/samples'
    assets = {'tmp/review-links.json':json.dumps(records,indent=2).encode(),
              'motion-credit.json':(work/'motion-credit.json').read_bytes(),
              'review/Finishing/'+DESIGNS:(dest/'Finishing'/DESIGNS).read_bytes(),
              'review/Finishing/City frame times.csv':(dest/'Finishing/City frame times.csv').read_bytes()}
    frames = {3612}
    for record in info['designs']:
        for frame in record['frames']:
            if record['code'] in ('OP11','OP13'):
                name = (f'coatClear{frame}.png' if record['code']=='OP11' else f'gate-{frame}.jpg')
                assets['qa/'+name] = (work/'qa'/name).read_bytes()
            elif frame>=3528 or 1464<=frame<2004:
                frames.add(frame)
    for frame in sorted(frames):
        name = ('m' if frame>=3528 else '') + f'{frame:04d}.png'
        p = samples/name
        if frame==1937:
            require((work/'studio/west/1937.digest').read_text().strip()==digest(p.read_bytes()),
                    'Unconfirmed lake exposure')
        a = cv2.imread(str(p),-1)
        require(a.shape==(1080,1920,3) and a.dtype==np.uint16,'Unexpected plate')
        # Preserve the exact 8-bit conversion used by book.picture before resizing.
        ok,payload = cv2.imencode('.png',np.uint8((a.astype(np.uint32)+128)//257),[16,3])
        require(ok, 'PNG conversion')
        assets['studio/samples/'+name] = payload.tobytes()
    for name in ('verse-previous.png','verse-now.png'):
        assets['studio/samples/'+name] = (samples/name).read_bytes()
    notes = f"""One Petal | East to West | Private guide recovery

Use this package with both film masters. It stores no movie, voice or music.
Keep it private. The visual studies preserve the approved motion attribution.
Check the whole ZIP and each SHA256.txt entry before use.

Use the checked guide code at revision {source}.
The visual direction is pinned to {info['source_revision']}.
Follow docs/studio/builders/README.md and docs/studio/SETUP.md.
Set the usual F and PYTHONPATH for the checked source. Set W to a fresh,
extracted copy of this folder, K to W/review and M to the West master.
Set MORNING_MASTER to the preceding film master and ONE_PETAL_LENS to west.

1. Check SHA256.txt inside W. Restore previous and current masters. Set the
   environment above and point b to the checked docs/studio/builders directory.
2. Run python "$b/fetch_frames.py" $(python "$b/example_frames.py").
   Existing studio/samples inputs are already in the book's 8-bit color space.
3. Run python "$b/book.py".
4. Run python "$b/westguide.py" --morning "$MORNING_MASTER" --west "$M".
5. Read review, then compare the books to the saved copies. For the editable
   register use the live private workbook's Current, Files and History tabs.

The 604 city timing observations include 64 overlapping views and six borrowed
frames. Sample counts are from the production settings. Do not bill by their sum.
Use original 16-bit stills or the camera and scene packages for film edits.
Use these smaller book images only when reissuing the reference publications.
"""
    assets['Read me.txt']=notes.encode()
    for name,buf in assets.items():
        if name.endswith(('.txt','.csv','.json')):
            require(os.fsencode(work) not in buf and os.fsencode(dest) not in buf,'Local path')
    assets['SHA256.txt']=''.join(digest(v)+'  '+k+'\n' for k,v in sorted(assets.items())).encode()
    return assets


def rebuild(work, dest, morning, west, source):
    require(re.fullmatch('[a-f0-9]{40}',source),'Supply the full checked builder revision')
    root = BUILDER.parents[2]
    for p in (work,dest,west,morning):
        require(not p.resolve().is_relative_to(root), 'Use private folders outside the checkout')
    final=dest/'Finishing/West studio inputs.zip'
    if final.exists():
        raise FileExistsError('Use a fresh destination')
    with tempfile.TemporaryDirectory(dir=work) as td:
        d = Path(td)
        payload = add_inputs(work,dest,source)
        archive = d/'checked.zip'
        with ZipFile(archive,'x',compression=ZIP_DEFLATED,compresslevel=2) as z:
            for name,data in sorted(payload.items()):
                z.writestr(name,data)
        with ZipFile(archive) as z:
            require(len(payload)==len(z.namelist()) and set(z.namelist())==set(payload),'Member list')
            require(z.testzip() is None,'ZIP member data')
            for name,data in payload.items():
                require(z.read(name)==data,'ZIP data mismatch')
            z.extractall(d)
        del payload
        require(archive.stat().st_size<100*1024**2,'Check package size')
        for line in (d/'SHA256.txt').read_text().splitlines():
            expected,name=line.split('  ',1)
            require(digest((d/name).read_bytes())==expected, 'Internal digest')
        env = dict(os.environ,W=str(d),F=str(root),K=str(d/'review'),M=str(west),ONE_PETAL_LENS='west')
        def run(name, *args):
            return subprocess.check_output([sys.executable,str(BUILDER/name),*args],env=env,text=True)
        run('fetch_frames.py',*run('example_frames.py').split())
        run('book.py')
        run('westguide.py','--morning',str(morning),'--west',str(west))
        for name in NAMES:
            pdfmatch(d/'review'/name,dest/name)
        os.link(archive,final)
    print('Rebuilt both guides',final.stat().st_size,flush=True)


if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    for param in ('work','dest','morning','west'):
        a.add_argument(param,type=Path)
    a.add_argument('source')
    args=a.parse_args()
    cv2.setNumThreads(1)
    rebuild(**vars(args))
