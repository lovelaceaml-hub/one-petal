"""Cut West directly into a checked Morning master, preserving retained packets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

import numpy as np
from heart.welcome import replace
from recut import deliver, picture

CUTS = (1464, 1536, 1692, 1908, 2004)
COUNT = 3888
PICTURES = tuple(zip(CUTS, CUTS[1:]))
REPLACED = (*PICTURES, (3528, COUNT))


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def path_for(folder, start):
    return folder / ('ending.mp4' if start == 3528 else f'{start:04d}.mp4')


def render(folder, start, threads):
    from heart.west.city import travel
    end = dict(PICTURES)[start]
    path = path_for(folder, start)
    if path.exists():
        raise FileExistsError('Supply a new reel path')
    with picture.writer(path, end - start, threads) as pipe:
        for j, (i, img) in enumerate(travel(start, end)):
            if i != start+j or img.dtype != np.uint16 or img.shape != (1080, 1920, 3):
                raise ValueError(f'Unexpected output at frame {i}')
            pipe.write(np.ascontiguousarray(img))
            if j % 24 == 0 or i == end-1:
                print('Frame', i, 'of', end-1, flush=True)
    deliver.check(path, end-start, silent=True)
    print('Checked', end-start, 'frames', sha(path), flush=True)


def assemble(folder, master, mix, output):
    if output.exists():
        raise FileExistsError('Use a new master path')
    parts = [(a, b, path_for(folder, a)) for a, b in REPLACED]
    track = deliver.info(mix)
    if len(track) != 1 or track[0]['codec_name'] != 'pcm_s24le':
        raise ValueError('Supply the checked 24-bit PCM mix')
    original = deliver.check(master, COUNT)
    for a, b, path in parts:
        deliver.check(path, b-a, silent=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as work:
        join = Path(work) / 'join.mp4'
        final = Path(work) / 'film.mp4'
        replace.splice_reels(master, parts, join, extra_cuts=(CUTS[0],))
        replace.verify(master, parts, join)
        sp.run([*deliver.FFMPEG, '-i', str(join), '-i', str(mix), '-map', '0:v:0',
                '-map', '1:a:0', '-c:v', 'copy', '-tag:v', 'hvc1', '-c:a', 'alac',
                '-sample_fmt', 's32p', *deliver.TAIL, str(final)], check=True)
        picture_hashes = deliver.check(final, COUNT)
        if picture_hashes != deliver.check(join, COUNT):
            raise ValueError('Video changed during audio mux')
        if deliver.audio_hash(final) != deliver.audio_hash(mix):
            raise ValueError('Master audio differs from the supplied mix')
        retained = [i for i in range(COUNT) if not any(a <= i < b for a, b in REPLACED)]
        if any(original[i] != picture_hashes[i] for i in retained):
            raise ValueError('An unselected picture changed')
        event = dict(source=sha(master), master=sha(final), mix=sha(mix),
                     frames=COUNT, ranges=REPLACED, retained=len(retained),
                     replaced=COUNT-len(retained), reels={a:sha(p) for a,b,p in parts},
                     pcm=deliver.audio_hash(final).decode('ascii'),
                     checked='Every packet, decoded pictures and decoded 24-bit sound')
        os.link(final, output)
        print(json.dumps(event, indent=2), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path)
    sub = cli.add_subparsers(dest='task', required=True)
    reel = sub.add_parser('reel')
    reel.add_argument('start', type=int, choices=dict(PICTURES))
    reel.add_argument('--threads', type=int, default=2)
    join = sub.add_parser('assemble')
    for key in ('master', 'mix', 'output'):
        join.add_argument(key, type=Path)
    options = vars(cli.parse_args())
    (render if options.pop('task') == 'reel' else assemble)(**options)
