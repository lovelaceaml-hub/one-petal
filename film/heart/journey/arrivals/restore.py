"""Recover the original set and flower, optionally adding the revised motion."""
import argparse
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from heart.sunrise import HOME, packs, reference


def index(path):
    checks = {}
    for row in path.read_text().splitlines():
        if not row.strip():
            continue
        key,name = row.split('  ',1)
        if len(key)!=64 or name in checks:
            raise ValueError('Invalid source manifest')
        checks[name] = key
    return checks


def checked(path, digest):
    with path.open('rb') as f:
        if file_digest(f,'sha256').hexdigest()!=digest:
            raise ValueError('Archive checksum mismatch in '+path.name)
    return path


def load_cast(archive, root):
    # Read only the files recorded for the shot. Honor both the archive
    # manifest and the independent source ledger checked into the film.
    expected = {'daylight/patterns/'+name:record[1]
                for name,record in reference.sources().items()}
    with ZipFile(archive) as z:
        inner = dict(row.split('  ',1)[::-1] for row in z.read('SHA256.txt').decode().splitlines())
        if len(expected)!=14 or inner!=expected:
            raise ValueError('Cast ledger differs from source pack')
        for name, digest in expected.items():
            if z.getinfo(name).file_size>8*1024**2:
                raise ValueError('Unexpected model source size')
            raw = z.read(name)
            if sha256(raw).hexdigest()!=digest:
                raise ValueError('Model source digest mismatch')
            if root is not None:
                dst = root/name
                if not dst.resolve().is_relative_to(root.resolve()):
                    raise ValueError('Invalid source path')
                dst.parent.mkdir(exist_ok=True,parents=True)
                with dst.open('xb') as out:
                    out.write(raw)


def recover(finishing, motion, root):
    source = index(finishing/'Checksums.txt')

    def original(name):
        return checked(finishing/name,source['Finishing/'+name])

    original('Studio inputs.zip')
    load_cast(original('Walking motion and model sources.zip'),root)
    batches = list(packs.content())
    for n in (1,2,9,10,11):
        title,files,_ = batches[n-1]
        packs.examine(original('Morning set/'+title+'.zip'),files,restore=root)
        print('Checked',title,flush=True)
    if motion is None:
        return
    signatures = index(motion/'Motion checksums.txt')
    # Move recovered individual frames out of the old relative directory.
    # The archived relative names remain compatible with the Morning tools.
    company = None
    if root is not None:
        company = root/'daylight/company'
        company.mkdir()
        for n in (6,8,16):
            source = root/'daylight/members'/('empty-%02d.npy'%n)
            (company/source.name).hardlink_to(source)
    for title,files,_ in batches[2:8]:
        filename = title+'.zip'
        item = checked(motion/filename,signatures[filename])
        if root is None:
            packs.examine(item,files)
        else:
            with TemporaryDirectory(dir=root) as temp:
                packs.examine(item,files,restore=Path(temp))
                for name in files:
                    (company/Path(name).name).hardlink_to(Path(temp)/name)
        print('Checked revised',title,flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('finishing',type=Path)
    cli.add_argument('--motion',type=Path)
    cli.add_argument('--check-only',action='store_true')
    opt = cli.parse_args()
    root = None if opt.check_only else HOME.parent
    if root is not None:
        if root.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
            cli.error('Use a private directory outside the checkout')
        root.mkdir(exist_ok=True,parents=True)
        if any(root.iterdir()):
            cli.error('Use a fresh private directory for recovery')
    recover(opt.finishing,opt.motion,root)


if __name__=='__main__':
    main()
