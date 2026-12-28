"""Save or verify only the reusable city inputs. Keep the archive private."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import platform
from zipfile import ZipFile, ZipInfo, ZIP_STORED, ZIP_DEFLATED

CITY = '18a29f2c3c1e4d120404c89323628aba87c8042355c3d87cbe0ff55aee8e69af'
MAPS = '1f111564552fefd440ef23ce7ddbaf3fa0e6c75b5b5b6a6182a2b1741e921cbe'
META = 'West input record.json'
NOTE = 'Read me.txt'
CREDIT = 'Harbor notes and sources.txt'
PRIMARY = ('ny/city.npz', 'ny/plaza.npz', 'ny/ferry.npz', 'ny/garden.npz',
           'ny/island.npy', 'ny/layout.csv', 'ny/maps.zip', 'liberty/liberty.npz',
           'flight/hero.npz', CREDIT)
STAGED = ('film/world/pc/cache/sky_belfast_sunset.npz',
          'film/world/pc/cache/sky_industrial_sunset_02.npz',
          'film/bloom/cache/cell_tile_aux_s.png', 'film/bloom/cache/cell_tile_nor.png',
          'film/bloom/cache/relief_00.png', 'film/bloom/cache/vein2_00.png',
          *('film/assets/polyhaven/'+k+'/Diffuse.jpg' for k in
            ('asphalt_04', 'asphalt_floor', 'concrete_floor_worn_001')))
LAYER = tuple('source/layers/vegas/%05d.png'%i for i in range(865,885))
TISSUE = tuple('flight/tissue/%05d.png'%i for i in range(1450,2005))
CATEGORIES = {'city': (*PRIMARY, *TISSUE), 'aerial': LAYER}
RENDER = ('detail.bin', 'lightmap.bin', 'lights.bin', 'median.bin', 'mesh.bin',
          'render.bin', 'rough.bin', 'stone.bin', 'terrain.bin', 'traffic.npz',
          *('tree%d.bin'%j for j in range(7)), 'trees.bin', 'wide.bin')
README = """One Petal    /    East to West    /    Private working materials

Verify this archive against Checksums.txt, then run the West input checker.
Use a clean, private ONE_PETAL_WORK directory for restoration. Files are
relative to that directory. Check both archive copies before extraction.

City holds the exact prepared harbor meshes, their attribution, the map
snapshot and the Blender petal export with 555 cropped RGBA foregrounds.
The 540 frames used in this cut start at 1464 and end at 2003. The extra
pictures are handles. Use the separate original Harbor archive for the
numbered source models and both Liberty inputs. Keep its credits with all
copies. Never add stock imagery, advertising or property names.

Aerial holds 20 original 1080p exposure plates. Use them for the last
part of the turn over the lake. Preserve the first frame of the existing
church approach and the flight clock at the join.

The metadata identifies nine restored sky and material inputs and the
digests of 19 derived geometry and lighting buffers. Restore the nine
inputs from the original world, bloom and Strip packs into a private film
tree. Rebuild the buffers with heart.west.architecture, then use the
check command with --stage and --work to compare the local results.
Archive content is data only. Keep the private production notes and
source ledger with it. Use film/heart/west/README.md at the recorded
source revision for the render and join commands.
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hashes(root, names):
    out = {}
    for key in names:
        path = root/key
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('Unexpected input path')
        with path.open('rb') as f:
            out[key] = hashlib.file_digest(f, 'sha256').hexdigest()
    return out


def write(z, name, data, compress=False):
    item = ZipInfo(name, date_time=(1980,1,1,0,0,0))
    item.external_attr = 0o600 << 16
    z.writestr(item, data, compress_type=ZIP_DEFLATED if compress else ZIP_STORED,
               compresslevel=1 if compress else None)


def build(kind, work, stage, target, revision):
    import cv2
    import numpy as np
    import scipy
    import shapely
    if len(revision)!=40 or any(c not in '0123456789abcdef' for c in revision):
        raise ValueError('Pin the checked render source')
    versions = dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                    geos=shapely.geos_version_string, shapely=shapely.__version__, opencv=cv2.__version__)
    files = hashes(work, CATEGORIES[kind])
    if kind == 'city' and (files['ny/city.npz']!=CITY or files['ny/maps.zip']!=MAPS):
        raise ValueError('Different city or map release')
    info = dict(edition='East to West', kind=kind, git=revision, python=versions,
                static_triangles=3383059, light_samples=117452, trees=12318,
                staged=hashes(stage, STAGED), generated=hashes(work/'boulevard/west',RENDER),
                included=files)
    with ZipFile(target, 'x') as z:
        for name in files:
            write(z,name,(work/name).read_bytes(),name in PRIMARY)
        write(z,NOTE,README.encode(),True)
        write(z,META,(json.dumps(info,indent=2,sort_keys=True)+chr(10)).encode(),True)
        sums = ''.join(f'{digest(z.read(name))}  {name}' + chr(10) for name in z.namelist())
        write(z,'SHA256.txt',sums.encode(),True)
    verify(target,work,stage)


def verify(target, work=None, stage=None):
    with ZipFile(target) as z:
        names = z.namelist()
        info = json.loads(z.read(META))
        included = CATEGORIES[info['kind']]
        if names!=[*included, NOTE, META, 'SHA256.txt']:
            raise ValueError('Unexpected archive members or order')
        if z.read(NOTE)!=README.encode() or info['edition']!='East to West':
            raise ValueError('Different archive edition')
        if sum(q.file_size for q in z.infolist()) > 120*1024**2:
            raise ValueError('Unexpected archive expansion')
        actual = {name:digest(z.read(name)) for name in names[:-1]}
        sums = ''.join(f'{value}  {name}'+chr(10) for name,value in actual.items())
        if sums.encode()!=z.read('SHA256.txt'):
            raise ValueError('Internal digest mismatch')
        if info['included']!={name:actual[name] for name in included}:
            raise ValueError('Inputs differ from manifest')
        if info['kind']=='city' and (actual['ny/city.npz']!=CITY or actual['ny/maps.zip']!=MAPS):
            raise ValueError('Unrecognized city')
        if stage is not None and hashes(stage,STAGED)!=info['staged']:
            raise ValueError('Staged references differ')
        if work is not None:
            if hashes(work/'boulevard/west',RENDER)!=info['generated']:
                raise ValueError('Derived geometry differs')
            if hashes(work,included)!=info['included']:
                raise ValueError('Restored inputs differ')
    print(info['kind'], 'verified',len(included),'inputs',target.stat().st_size,'bytes')


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(required=True, dest='action')
    new = sub.add_parser('build')
    new.add_argument('kind',choices=tuple(CATEGORIES))
    new.add_argument('work',type=Path)
    new.add_argument('stage',type=Path)
    new.add_argument('target',type=Path)
    new.add_argument('revision')
    test = sub.add_parser('check')
    test.add_argument('target',type=Path)
    test.add_argument('--work',type=Path)
    test.add_argument('--stage',type=Path)
    args=vars(cli.parse_args())
    (build if args.pop('action')=='build' else verify)(**args)
