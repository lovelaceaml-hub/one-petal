"""Save 16-bit RGB stills directly from the finished camera at master resolution."""
import argparse
from pathlib import Path
import cv2
import numpy as np
from recut.picture import frames

PLATES=[
    (416, 'Temple'), (797, 'Giza'), (954, 'Paris'), (1068, 'Sea'),
    (1289, 'Strip'), (2155, 'Galaxy'), (2602, 'Blossom'), (2684, 'Daylight')
]

def save(dest, numbers):
    dest.mkdir(parents=True, exist_ok=True)
    for slot in numbers:
        index,title=PLATES[slot-1]
        name=dest/('%02d - %s.png'%(slot,title))
        if slot==8:
            # Same shutter as the last shot, before the title is typeset.
            from recut.morning import Morning
            i, q=index, Morning().picture(index)
        else:
            i, q=next(frames(index,index+1))
        if i!=index or q.shape!=(1080,1920,3) or q.dtype!=np.uint16:
            raise ValueError('resolution or timing')
        if not cv2.imwrite(str(name),q,[cv2.IMWRITE_PNG_COMPRESSION,4]):
            raise OSError('write failed')
        if not np.array_equal(q,cv2.imread(str(name),-1)):
            raise ValueError('PNG check failed')
        print(i,title,name.stat().st_size,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dest',type=Path)
    cli.add_argument('numbers',type=int,nargs='*',default=list(range(1,len(PLATES)+1)))
    args=cli.parse_args()
    save(args.dest,args.numbers)
