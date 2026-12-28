"""Write or verify the eight Morning set archives and three baked blossom inputs.

Each archive stands alone with its own list of SHA-256 checksums. All
generated files and data stay in a private folder outside the repository.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

import numpy as np
from . import density

BOUNDARIES = (3535, 3594, 3653, 3712, 3771, 3830, 3888)
HASHES = 'SHA256.txt'
PARTS = ('01 - Church and parked cars', '02 - Lighting and opening')
BAKES = (('09 - Blossom model', ('model.npz','pose.npz')),
         ('10 - Petal material', ('vertex.npy','lamp.npy')),
         ('11 - Stone ledge', ('stone.npy',)))


def content():
    yield PARTS[0], ['daylight/'+f for f in (
        'originalGrounds.npy','originalGrounds.depth.npy','cars.npz','parked.json')], True
    references = ['daylight/members/empty-%02d.npy'%n for n in (6,8,16)]
    sources = ['source/layers/ending/%05d.png'%i for i in range(1760,1770)]
    yield PARTS[1], references + sources + ['fall/checked.sha256'], True
    for i,(a,b) in enumerate(zip(BOUNDARIES,BOUNDARIES[1:]),3):
        yield ('%02d - Arrivals %d to %d'%(i,a,b-1),
               ['daylight/members/d%d.npz'%j for j in range(a,b)], False)
    for title,files in BAKES:
        yield title, ['fall/'+name for name in files], True


def archive(path, names, source, compress):
    if path.exists():
        raise FileExistsError(path)
    tmp = path.with_suffix('.partial')
    with ZipFile(tmp, 'x', compression=ZIP_DEFLATED if compress else ZIP_STORED,
                 compresslevel=1 if compress else None) as z:
        manifest = []
        for name in names:
            f = source/name
            if not f.resolve().is_relative_to(source.resolve()):
                raise ValueError('Input leaves work folder')
            if name.startswith('daylight/members/d'):
                with np.load(f, allow_pickle=False) as data:
                    if int(data['spp']) != density(int(f.stem[1:])):
                        raise ValueError('Wrong exposure density at '+name)
            raw = f.read_bytes()
            z.writestr(name, raw)
            manifest.append(sha256(raw).hexdigest()+'  '+name+'\n')
        z.writestr(HASHES, ''.join(manifest))
    examine(tmp, names, compare=source)
    tmp.rename(path)


def examine(path, names, compare=None, restore=None):
    """Verify the exact expected file set before writing any of its bytes."""
    with ZipFile(path) as z:
        if z.namelist() != [*names,HASHES]:
            raise ValueError('Unexpected or repeated entry in '+path.name)
        if any(info.file_size > 128*1024**2 for info in z.infolist()):
            raise ValueError('Check archive member size')
        lines = z.read(HASHES).decode('utf8').splitlines()
        for entry,name in zip(lines,names,strict=True):
            actual = sha256(z.read(name)).hexdigest()
            if entry != actual+'  '+name:
                raise ValueError('Content mismatch '+name)
            if compare and sha256((compare/name).read_bytes()).hexdigest() != actual:
                raise ValueError('Source mismatch '+name)
        if restore:
            for name in names:
                target = restore/name
                if not target.resolve().is_relative_to(restore.resolve()):
                    raise ValueError('Target leaves work folder')
                target.parent.mkdir(exist_ok=True, parents=True)
                with target.open('xb') as f:
                    f.write(z.read(name))


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('operation', choices=['create','check','restore'])
    cli.add_argument('packages', type=Path)
    cli.add_argument('--root', type=Path, help='Private input, comparison or empty output folder')
    cli.add_argument('--part', type=int, choices=range(1,12), nargs='+')
    args = cli.parse_args()
    if args.operation != 'check' and args.root is None:
        cli.error('Choose the private root')
    repo = Path(__file__).resolve().parents[3]
    if any(p and p.resolve().is_relative_to(repo) for p in (args.packages,args.root)):
        cli.error('Use folders outside the checkout')
    selected = [(args.packages/(title+'.zip'),names,compressed)
                for i,(title,names,compressed) in enumerate(content(),1)
                if not args.part or i in args.part]
    if args.operation == 'restore':
        if args.root.exists() and any(args.root.iterdir()):
            cli.error('Choose an empty output')
        for path,names,_ in selected:
            examine(path,names)
    elif args.operation == 'create':
        args.packages.mkdir(exist_ok=True, parents=True)
        if any(p.exists() or p.with_suffix('.partial').exists() for p,_,_ in selected):
            cli.error('Use a new folder or select only the missing parts')
    for path,names,compressed in selected:
        if args.operation == 'create':
            archive(path,names,args.root,compressed)
        elif args.operation == 'restore':
            examine(path,names,restore=args.root)
        else:
            examine(path,names,compare=args.root)
        print(path.name,len(names),'verified',path.stat().st_size,'bytes',flush=True)


if __name__ == '__main__':
    main()
