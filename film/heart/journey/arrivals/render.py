"""Restartable Cycles production pass. Keep each sample group in its own process."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys

from heart.sunrise import HOME, density, inspect_motion

CORE = Path(__file__).resolve().parent
DEST = HOME/'company'
FIRST, END = 3535, 3888


def digest(filename):
    with filename.open('rb') as src:
        return file_digest(src, 'sha256').hexdigest()


def jobs(samples):
    # Produce priority frames, then a contiguous greeting and reply. The
    # first group spans 3573 through 3734, including the flower landing.
    order = [3633,3587,3609,3654,3687,3728,3731,3573,3734,3735,3743,
             3552,3572,3783,3784,3535,3551,3887,*range(3586,3667),*range(FIRST,END)]
    return [i for i in dict.fromkeys(order) if density(i)==samples]


def prepare():
    # Separate the revised pictures from the preserved package. Same
    # geometry, camera, sun, samples and seed as the archived empty set.
    DEST.mkdir(exist_ok=True)
    files = [CORE/'performance.py',CORE/'expose.py',HOME/'parked.json',HOME/'cars.npz']
    originals = [HOME/'members'/('empty-%02d.npy'%n) for n in (6,8,16)]
    fingerprint = {x.name:digest(x) for x in files+originals}
    manifest = DEST/'inputs.json'
    if manifest.is_file():
        if json.loads(manifest.read_text())!=fingerprint:
            raise ValueError('Input change, keep the previous pass and use a fresh work area')
    else:
        if any(DEST.glob('d*.npz')):
            raise ValueError('Unidentified prior exposures in destination')
        with manifest.open('x') as f:
            json.dump(fingerprint,f,indent=2)
    for source in originals:
        dest = DEST/source.name
        if not dest.exists():
            shutil.copyfile(source, dest)
        if digest(dest)!=fingerprint[source.name]:
            raise ValueError('Empty exposure differs from the original')
    for i in range(FIRST,END):
        if (DEST/('d%d.npz'%i)).is_file():
            inspect_motion.read_frame(DEST,i)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--threads',type=int,default=2)
    cli.add_argument('--prepare-only',action='store_true')
    args = cli.parse_args()
    if args.threads<1:
        cli.error('Use at least one render thread')
    prepare()
    plan = [jobs(n) for n in (16,8,6)]
    assert sorted(sum(plan,[]))==list(range(FIRST,END))
    for n,frames in zip((16,8,6),plan,strict=True):
        todo = [i for i in frames if not (DEST/('d%d.npz'%i)).exists()]
        print(n,'spp',len(todo),'remaining of',len(frames),flush=True)
        if args.prepare_only or not todo:
            continue
        subprocess.run([sys.executable,'-u','-m','heart.journey.arrivals.expose',
                        '--width','2048','--samples',str(n),'--threads',str(args.threads),
                        '--folder',DEST.name,'--frames',*map(str,todo)],check=True)
    if args.prepare_only:
        return
    results = inspect_motion.inspect(DEST)
    (DEST/'motion.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    print('Checked',len(results),'mattes and',len(results)-1,'pairs',flush=True)


if __name__ == '__main__':
    main()
