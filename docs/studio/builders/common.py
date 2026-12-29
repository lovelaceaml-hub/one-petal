import hashlib
import json
from os import environ as e
from pathlib import Path

w, r, k = [Path(e[p]) for p in ('W', 'R', 'K')]
master, full, drive = [Path(e[p]) for p in ('M', 'V', 'G')]


def hashfile(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


chapter = 'Clips/07 - Come and see.mp4'
oldchecks = {v[66:]: v[:64] for v in (r / 'Finishing' / 'Checksums.txt').read_text().splitlines()}
prior = json.loads((r / 'Finishing/Verification.json').read_text())


def checked(p):
    assert hashfile(p) == oldchecks[p.relative_to(r).as_posix()], p.name
    return p


def alias(src, dest):
    checked(src)
    dest.parent.mkdir(exist_ok=True, parents=True)
    if not dest.exists():
        dest.hardlink_to(src)
    assert src.samefile(dest)


def prepare():
    for q, h in [
        (master, prior['master_sha256']),
        (full, prior['versions']['full']['sha256']),
        (drive, prior['versions']['drive']['sha256']),
    ]:
        checked(q)
        assert hashfile(q) == h, q.name
    for x in (
        'One Petal - Script.pdf',
        'One Petal - Script.txt',
        'Finishing/Narration timing.json',
        'Finishing/Spoken cues.csv',
        'Finishing/Harbor masks.zip',
        'Finishing/One Petal - Editing materials.zip',
    ):
        alias(r / x, k / x)
    for ext in ('srt', 'wav'):
        alias(r / f'One Petal - Revised.{ext}', k / f'One Petal - Morning.{ext}')
    for d, exclude in [('Clips', '07 - Come and see.mp4'), ('Stills', '12 - The blossom.png')]:
        for p in (r / d).iterdir():
            if p.name != exclude and p.is_file():
                alias(p, k / d / p.name)
    checked(r / chapter)
    checked(r / 'One Petal - Illustrated guide.pdf')
    checked(r / 'One Petal.md')
    checked(r / 'Finishing/Verification.json')
    from recut.deliver import audio_hash

    approved = audio_hash(master).decode()
    assert approved == audio_hash(k / 'One Petal - Morning.wav').decode()
    for p in [master, full, drive, r / chapter]:
        print('Source verified', p.name, flush=True)
    print('Approved WAV and source master match', flush=True)


if __name__ == '__main__':
    prepare()
