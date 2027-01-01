"""Stream the original 48-sample flower through the fixed West lens one plate at a time."""
import argparse
from contextlib import contextmanager
from hashlib import file_digest, sha256
import json
from pathlib import Path
import resource
from tempfile import TemporaryDirectory
from time import monotonic

import cv2
import numpy as np

from heart.fall import render, composite
from heart.sunrise import HOME, inspect_motion
from heart.sunrise.lens import lettering
from heart.west.ending import FixedLens
from recut.picture import writer
from recut.return_home import bloom

FIRST = composite.FIRST
END = composite.END
ROOT = HOME.parent


def checksums():
    sums = {}
    with (ROOT/'fall'/'checked.sha256').open() as source:
        for line in source:
            digest, filename = line.strip().split('  ',1)
            sums[filename] = digest
    if set(sums) != {'%05d.png'%i for i in range(FIRST,END)} or len(set(sums.values()))!=360:
        raise ValueError('Expected the 360 distinct original foreground digests')
    return sums


@contextmanager
def aperture(threads):
    lens = render.Renderer(1920,threads)
    try:
        yield lens
    finally:
        lens.close()


def plate(i, renderer, scratch, reference):
    name = '%05d.png'%i
    where = ROOT/'fall'/'plates'
    if not (where/name).is_file():
        where = scratch
        rgb,x,y = renderer.frame(i,48)
        foreground = render.toned(rgb,x,y,1920,1080,i)
        render.save(foreground,where,i)
    if sha256((where/name).read_bytes()).hexdigest() != reference[name]:
        raise ValueError('Foreground mismatch at %d'%i)
    return where


def pictures(indices, threads):
    # Use the existing composer, including its lamp overlap and invitation.
    # At most one new plate lives on disk. Each must match the retained
    # production SHA-256 before it can enter the encoder.
    lens = FixedLens(moving='company')
    reference = checksums()
    with aperture(threads) as renderer:
        for i in indices:
            if lens.iris(i/24.)!=8.55:
                raise ValueError('The West aperture changed')
            with TemporaryDirectory(dir=ROOT/'fall') as tmp:
                folder = plate(i,renderer,Path(tmp),reference)
                bg = lens.background(i)
                old = bloom(i-912) if i<=composite.LAST_OVERLAP else None
                img = composite.compose(i,bg,old,folder)
                shot = lettering(img,i)
                if shot.shape!=(1080,1920,3) or shot.dtype!=np.uint16:
                    raise ValueError('Invalid picture at %d'%i)
                yield i, np.ascontiguousarray(shot), reference['%05d.png'%i]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--frames',type=int,nargs='+',help='Export selected stills to a folder')
    p.add_argument('--range',dest='span',type=int,nargs=2,metavar=('START','STOP'),
                   help='Encode a short test on an explicit half-open interval')
    opt = p.parse_args()
    if opt.threads<1 or (opt.span and opt.frames):
        p.error('Choose positive threads and only one interval or still selection')
    dst = opt.destination
    if dst.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
        p.error('Use a private output outside the checkout')
    frames = opt.frames or range(*(opt.span or (FIRST,END)))
    if not frames or min(frames)<FIRST or max(frames)>=END:
        p.error('Use the 3528 to 3887 timeline')
    if opt.frames:
        dst.mkdir(exist_ok=True,parents=True)
        for i,pic,_ in pictures(frames,opt.threads):
            image = dst/('%05d.png'%i)
            if image.exists():
                raise FileExistsError(image.name)
            if not cv2.imwrite(str(image),pic,[cv2.IMWRITE_PNG_COMPRESSION,3]):
                raise OSError('Could not write still')
            print('Frame',i,'verified and composed',flush=True)
        return
    report = dst.with_suffix('.checks.json')
    if dst.suffix.lower()!='.mp4' or dst.exists() or report.exists():
        p.error('Choose an unused MP4 destination')
    if not opt.span:
        inspect_motion.inspect(HOME/'company')
    start = monotonic()
    rows = []
    with writer(dst,len(frames),opt.threads) as pipe:
        for i,pic,source in pictures(frames,opt.threads):
            rows.append(dict(frame=i,foreground_sha256=source,bgr48le_sha256=sha256(pic).hexdigest()))
            pipe.write(pic.tobytes())
            if len(rows)%12==0 or len(rows)==len(frames):
                print('Composed',len(rows),'of',len(frames),'elapsed %.1fs'%(monotonic()-start),
                      'peak %.1f MiB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.),
                      flush=True)
    with dst.open('rb') as fp:
        movie_hash=file_digest(fp,'sha256').hexdigest()
    with report.open('x') as out:
        json.dump(dict(width=1920,height=1080,fps=24,aperture_px=8.55,sha256=movie_hash,
                       foreground_samples=48,pictures=rows),out,indent=2)


if __name__ == '__main__':
    main()
