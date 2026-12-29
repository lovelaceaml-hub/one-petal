"""Capture, verify or unpack the compact city measurements in private storage."""
import argparse
import hashlib
from pathlib import Path
import zipfile

MESHES = (
    'balloon', 'bank', 'dome', 'ferry', 'hotels', 'island', 'lake', 'liberty',
    'ridge', 'shore', 'spire', 'tower', 'walls', 'wheel', 'window',
)
PANES = range(1660, 1724)
SOURCES = [f'sources/{key}.npz' for key in MESHES] + ['sources/lens.npy']
GLASS = [f'panes/pane{i}.png' for i in PANES]
CAMERA = 'City cameras.csv'
CREDITS = 'Journey sources.txt'
NOTE = 'README.txt'
MANIFEST = 'SHA256SUMS'
FILES = SOURCES + GLASS + [CAMERA, CREDITS, NOTE]
BODY = """ONE PETAL    /    CITY MATTE RECOVERY    /    PRIVATE

These are reduced geometry and visibility data from Journey. The 15 meshes
retain vertices, triangle indices and, for the ferry, per-vertex motion.
Surfaces were selected, transformed and regrouped for visibility. No
materials, color plates, voices or soundtrack are required here.
The lens array is a reference for the original Strip projection.
The pane images are the original office glass alpha planes at frames
1660 through 1723 before the focus pull. The camera table is the complete
Journey city record at 24 fps. File names use zero-based film frames.

Keep Journey sources.txt with this package. It contains the film source
and license notices. Keep the original private city and scene archives
for camera redesigns and material edits.

Read film/heart/lettering/west/README.md for software, verification,
rebuild and usage. Confirm the outer archive checksum against your private
delivery record first. Use rebuild/archive.py extract to unpack to a new
private directory. Keep this archive and all unpacked content outside Git.
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with Path(path).open('rb') as h:
        return hashlib.file_digest(h, 'sha256').hexdigest()


def check(archive, destination=None):
    # Only accept the exact set of fixed local file names. Never use
    # arbitrary member paths from a recovery package for extraction.
    with zipfile.ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(FILES + [MANIFEST]):
            raise ValueError('Unexpected entries in the geometry package')
        if sum(p.file_size for p in z.infolist()) > 96 << 20:
            raise ValueError('Geometry package exceeds the compact format')
        expected = ''.join(f'{digest(z.read(name))}  {name}\n' for name in FILES)
        if z.read(MANIFEST) != expected.encode('ascii'):
            raise ValueError('Recovery hashes differ')
        if destination is not None:
            destination = Path(destination)
            destination.mkdir(mode=0o700, parents=True, exist_ok=False)
            for name in FILES + [MANIFEST]:
                local = destination / name
                local.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with local.open('xb') as output:
                    output.write(z.read(name))
    print(f'Verified {len(FILES)} files, {archive.stat().st_size} bytes, SHA-256 {file_sha(archive)}')


def capture(sources, panes, camera, credits, archive):
    paths = {p: sources / Path(p).name for p in SOURCES}
    paths.update({p: panes / Path(p).name for p in GLASS})
    paths.update({CAMERA: camera, CREDITS: credits})
    if any(not p.is_file() for p in paths.values()):
        raise ValueError('Missing input for geometry package')
    with zipfile.ZipFile(archive, 'x') as z:
        def save(name, raw):
            info = zipfile.ZipInfo(name, (2026, 12, 29, 0, 0, 0))
            info.external_attr = 0o600 << 16
            z.writestr(info, raw, compress_type=zipfile.ZIP_STORED)

        sums = []
        for name in FILES:
            raw = BODY.encode('utf-8') if name == NOTE else paths[name].read_bytes()
            sums.append(f'{digest(raw)}  {name}\n')
            save(name, raw)
        save(MANIFEST, ''.join(sums).encode('ascii'))
    check(archive)


def glass(prints, panes):
    """Keep the final alpha of each original Journey glazing print."""
    import cv2
    import numpy as np

    cv2.setNumThreads(1)
    panes.mkdir(mode=0o700, parents=True, exist_ok=False)
    for i in PANES:
        img = cv2.imread(str(prints / f'{i:05d}.png'), cv2.IMREAD_UNCHANGED)
        if img is None or img.shape != (1080, 1920, 4) or img.dtype != np.uint8:
            raise ValueError(f'Expected a full size RGBA print at {i}')
        out = panes / f'pane{i}.png'
        if not cv2.imwrite(str(out), img[:, :, 3], [cv2.IMWRITE_PNG_COMPRESSION, 2]):
            raise OSError(f'Could not write pane {i}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    children = parser.add_subparsers(dest='command', required=True)
    for name, args, fn in (
        ('capture', ['sources', 'panes', 'camera', 'credits', 'archive'], capture),
        ('check', ['archive'], check),
        ('extract', ['archive', 'destination'], check),
        ('glass', ['prints', 'panes'], glass),
    ):
        child = children.add_parser(name)
        for key in args:
            child.add_argument(key, type=Path)
        child.set_defaults(run=fn)
    args = vars(parser.parse_args())
    args.pop('command')
    args.pop('run')(**args)


if __name__ == '__main__':
    main()
