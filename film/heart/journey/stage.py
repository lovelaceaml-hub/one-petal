"""Recover the limited Journey overlays from checked, local scene-data packs.

Keep the read-only pack directory, disposable stage and working tree separate.
Use a copy of the approved revision without Git metadata. Does not download,
run scripts from the archives or replace any file. Requires zstandard.
"""
import argparse
from hashlib import file_digest
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import json
import os
import shutil
import tarfile

from heart.journey.sources import checked
from heart.west.inputs import STAGED

MANIFESTS = {
    'world.fe28c4d9.json':'19e7058ee7fd53917ed31c31ff9be40316b5f6e545162050fef57e54f1f1df96',
    'bloom.5f8c1911.json':'dc19a145eba70bf01099db112868b5b4f25cf7b9df61fc41848fb8e2d46d83f2',
    'vegas.565d2b6f.json':'68de5331284c9df23b2ebbfb6f5674fd7300f3661189282aa9860e6fb8b6e71f',
}
EXPECTED = {
    'world-d0fd7279308b4e89.tar.zst':36,
    'world-ca997eb92241d77a.tar.zst':2,
    'bloom-4b0979f8066934e8.tar.zst':4,
    'vegas-9f5fea675eb2b98b.tar.zst':70,
}


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def select(indices):
    found = set()
    selected = {}
    for filename,wanted in MANIFESTS.items():
        listing = indices/filename
        checked(digest(listing)==wanted,'Unexpected index '+filename)
        data = json.loads(listing.read_text())
        for part in data['parts']:
            label = part['name']
            if label not in EXPECTED:
                continue
            files = {n:m for n,m in part['files'].items() if data['pack']=='vegas'
                     or n in STAGED or n.startswith('film/world/ext/embree/')}
            checked(len(files)==EXPECTED[label] and label not in selected,'Unexpected package list')
            for n,entry in files.items():
                checked(n.startswith('film/') and '..' not in PurePosixPath(n).parts,'Expected film path')
                if 'link' in entry:
                    target=entry['link']
                    checked(target==Path(target).name and target not in ('','..','.'),'Invalid link')
                    checked(str(Path(n).parent/target) in files,'Unexpected link target')
            checked(not found.intersection(files),'Duplicate package member')
            found.update(files)
            selected[label] = (part,files)
    checked(set(selected)==set(EXPECTED) and found.issuperset(STAGED),'Missing scene data')
    return selected


def secure(stage, member):
    dst = stage/member
    checked(dst.parent.resolve().is_relative_to(stage.resolve()),'Destination leaves stage')
    return dst


def inspect(stage, files, allow_missing=False):
    missing = {}
    for member,info in files.items():
        dst=secure(stage,member)
        if not os.path.lexists(dst) and allow_missing:
            missing[member]=info
        elif 'link' in info:
            checked(dst.is_symlink() and os.readlink(dst)==info['link']
                    and dst.resolve().is_relative_to(stage.resolve()),'Different link '+member)
        else:
            checked(dst.is_file() and not dst.is_symlink() and dst.stat().st_size==info['size']
                    and digest(dst)==info['sha256'],'Missing or different file '+member)
    return missing


def install(stage,path,part,keys):
    """Only install expected members, and only after checking their contents."""
    import zstandard
    checked(path.stat().st_size==part['size'] and digest(path)==part['sha256'],
            'Different archive '+path.name)
    seen=set()
    with TemporaryDirectory(dir=stage) as temp:
        with path.open('rb') as raw, zstandard.ZstdDecompressor().stream_reader(raw) as z, \
                tarfile.open(fileobj=z,mode='r|') as tar:
            for entry in tar:
                n=entry.name
                if n not in keys:
                    continue
                checked(n not in seen,'Repeated member')
                seen.add(n)
                info=keys[n]
                if 'link' in info:
                    checked(entry.issym() and entry.linkname==info['link'],'Unexpected shared library')
                    continue
                checked(entry.isfile() and entry.size==info['size'],'Unexpected file kind or size')
                dst=secure(Path(temp),n)
                dst.parent.mkdir(parents=True,exist_ok=True)
                with dst.open('xb') as out,tar.extractfile(entry) as src:
                    shutil.copyfileobj(src,out)
                checked(digest(dst)==info['sha256'],'Member digest '+n)
        checked(seen==set(keys),'Incomplete package')
        for n,info in sorted(keys.items(),key=lambda item:'link' in item[1]):
            dst=secure(stage,n)
            dst.parent.mkdir(parents=True,exist_ok=True)
            if 'link' in info:
                dst.symlink_to(info['link'])
            else:
                dst.hardlink_to(Path(temp)/n)


def run(stage,indices,source=None):
    checked((stage/'film/heart').is_dir() and not (stage/'.git').exists(),
            'Make a separate private stage without Git metadata')
    table=select(indices)
    if source:
        checked(not source.resolve().is_relative_to(stage.resolve()),'Keep the archive separate')
        for name,(part,files) in table.items():
            missing=inspect(stage,files,allow_missing=True)
            if missing:
                install(stage,source/name,part,missing)
    for name,(_,files) in table.items():
        inspect(stage,files)
        print('Checked',name,len(files))
    print('Total',sum(EXPECTED.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stage',type=Path)
    cli.add_argument('indices',type=Path)
    cli.add_argument('--source',type=Path,help='Restore missing members from this pack directory')
    run(**vars(cli.parse_args()))
