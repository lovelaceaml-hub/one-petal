"""Patch the revised master at the last independent reel, then verify the join."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from heart.welcome.replace import splice_reels,verify
from heart.fall.composite import FIRST,END
from recut.picture import writer
from .lens import Lens


def assemble(previous,out,threads=3):
    if out.exists():
        raise FileExistsError('Preserve earlier releases. Choose a new output.')
    if not previous.is_file():
        raise FileNotFoundError('Supply the private revised master with lossless sound.')
    out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as path:
        work = Path(path)
        reels = [(FIRST,END,work/'morning.mp4')]
        lens = Lens()
        with writer(reels[0][2],END-FIRST,threads) as stream:
            for i in range(FIRST,END):
                picture = lens.picture(i)
                stream.write(np.ascontiguousarray(picture).tobytes())
                if i%24==23:
                    print(i+1-FIRST,'of',END-FIRST,'frames',flush=True)
        result = work/'review.mp4'
        splice_reels(previous,reels,result)
        verify(previous,reels,result)
        # Do not overwrite another editor's export while verifying the join.
        out.hardlink_to(result)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('previous',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--threads',type=int,default=3)
    args = cli.parse_args()
    assemble(args.previous,args.output,args.threads)
