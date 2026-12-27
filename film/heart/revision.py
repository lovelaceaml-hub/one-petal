"""Rebuild or verify the three picture changes against the previous Invitation.

All film files stay outside the checkout. The original master carries final
lossless audio. Run from the staging directory described in docs/SHOT-NOTES.md.
"""
import argparse
import hashlib
import os
import tempfile
from pathlib import Path

from heart.harbor.sunset import REELS
from heart.welcome import replace
from recut import deliver


def parts(root):
    for folder, ranges in (
        ('harbor', REELS),
        ('church', ((replace.START, replace.SPLIT), (replace.SPLIT, replace.STOP))),
        ('scale/reels', ((2736, 3408),)),
    ):
        for a, b in ranges:
            yield a, b, root / folder / f'{a}-{b}.mp4'


def porch(daylight, clip, root, threads):
    """Use the ten-second plate at its first picture behind the wide entrance."""
    if threads < 1 or not clip.is_file():
        raise ValueError('Supply the prepared display movie and a positive thread count')
    deliver.check(daylight, 2880)
    out = root / 'church'
    out.mkdir(parents=True, exist_ok=False)
    replace.render(daylight, clip, 0, threads, out, background=True)


def verify(master, root, movie):
    changes = list(parts(root))
    replace.verify(master, changes, movie)
    before, after = (deliver.packets(p, replace.COUNT) for p in (master, movie))
    for a, b in ((0, 1200), (1536, 2148), (2520, 2819), (3107, replace.COUNT)):
        if before[a:b] != after[a:b]:
            raise ValueError(f'Compressed pictures changed in protected range {a} to {b}')
    if len(set(after)) != replace.COUNT:
        raise ValueError('Repeated compressed picture')
    print(sum(x == y for x, y in zip(before, after)), 'identical compressed pictures')
    with movie.open('rb') as stream:
        print('Master SHA-256', hashlib.file_digest(stream, 'sha256').hexdigest())


def join(master, root, movie):
    if movie.exists() or movie.suffix.lower() != '.mp4':
        raise ValueError('Choose a new MP4 path')
    changes = list(parts(root))
    for _, _, path in changes:
        if not path.is_file():
            raise FileNotFoundError(path)
    movie.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=movie.parent) as folder:
        candidate = Path(folder) / 'movie.mp4'
        replace.splice_reels(master, changes, candidate)
        verify(master, root, candidate)
        os.link(candidate, movie)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(required=True)
    render = actions.add_parser('porch')
    for name in ('daylight', 'clip', 'root'):
        render.add_argument(name, type=Path)
    render.add_argument('--threads', type=int, default=2)
    render.set_defaults(run=porch)
    for fn in (join, verify):
        action = actions.add_parser(fn.__name__)
        for name in ('master', 'root', 'movie'):
            action.add_argument(name, type=Path)
        action.set_defaults(run=fn)
    kwargs = vars(parser.parse_args())
    kwargs.pop('run')(**kwargs)
