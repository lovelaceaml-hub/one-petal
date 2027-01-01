"""Write silent, independent, lossless RGB-derived 10-bit frames and check the timed join."""
from pathlib import Path
import argparse,av
from itertools import chain
from flight_curve import FIRST,LAST
from recut.space.make_pass import render
from recut.space.join import join
def packets(path):
    with av.open(str(path)) as src:
        for packet in src.demux(video=0):
            if packet.size:yield bytes(packet)
def identical(parts,joined):
    """Stream compare every compressed frame. The join must only change the container."""
    expected=chain.from_iterable(packets(p) for p in parts)
    n=0
    for src,dst in zip(expected,packets(joined),strict=True):
        assert src==dst, FIRST+n
        n+=1
    assert n==LAST+1-FIRST
    print(n,'matched FFV1 packets')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    ap.add_argument('--join',type=Path,nargs='+')
    ap.add_argument('--start',type=int,default=FIRST)
    ap.add_argument('--end',type=int,default=LAST)
    ap.add_argument('--review',action='store_true')
    a=ap.parse_args()
    assert FIRST<=a.start<=a.end<=LAST
    if a.join:
        join(a.join,a.output)
        identical(a.join,a.output)
    else:render(a.output,range(a.start,a.end+1),review=a.review)
