"""Private in-motion check. Always supply the matching unlettered master."""
import csv
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np

import av
import space


def read(frames,src):
    with av.open(src) as movie:
        stream = movie.streams.video[0]
        stream.codec_context.thread_count = 1
        if stream.average_rate != 24 or stream.frames != 3888:
            raise ValueError('Expected the 24 Hz, 162 second edit')
        movie.seek(round(frames.start/24/stream.time_base),stream=stream)
        iterator = movie.decode(stream)
        for i in frames:
            timestamp = round(i/24/stream.time_base)
            frame = next(f for f in iterator if f.pts >= timestamp)
            assert timestamp == frame.pts
            yield i,frame.to_ndarray(format='bgr24')


def verify(src, dest, blossom):
    cv2.setNumThreads(1)
    spans = [(2588,2667),(2758,2824),(2960,3054)]
    if blossom:
        with ZipFile(space._file()) as z:
            assert z.testzip() is None
            assert set(z.namelist()) == {'path.f32'} | {
                '%05d.png'%i for i in range(space.FLOWER_START,space.FLOWER_STOP)}
        spans.append((space.FLOWER_START,space.FLOWER_STOP))
    rows = []
    for a,b in spans:
        last = None
        for i,plate in read(range(a,b),src):
            x,y,r = space.anchors(i)['core' if i >= 2895 and i < 3096 else
                                     ('flower' if i >= space.FLOWER_START else 'earth')]
            mask = space.foreground(i, plate)
            assert mask.shape == (1080,1920) and mask.dtype == np.float32
            assert mask.min() >= 0. and mask.max() <= 1.000001 and np.isfinite(mask).all()
            if 2588 <= i < 2660:
                assert float(mask[540,960]) > .999
                assert last is None or last.mean() >= mask.mean()
            if 2960 <= i < 3054:
                assert mask[round(y),round(x)] > .99
            if i >= space.FLOWER_START:
                assert r > 0 and 0 < x < 1920 and 0 < y < 1080
                assert .025 < float(mask.mean()) < 1.
            diff = float(cv2.absdiff(mask,last).mean()) if last is not None else 0.
            rows.append([i, x,y,r,float(mask.mean()),diff,float((mask > .85).mean())])
            last = mask
        assert rows[-1][0] == b-1
        span = np.asarray(rows[-(b-a):])
        print('%d to %d   %.6f to %.6f   largest adjacent delta %.6f' %
              (a,b-1,span[:,4].min(),span[:,4].max(),span[:,5].max()),flush=True)
    assert len(rows)==sum(b-a for a,b in spans)
    with dest.open('x',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['frame','x','y','r','mean_alpha','mean_advance','solid_fraction'])
        writer.writerows(rows)


if __name__ == '__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('source',type=Path)
    args.add_argument('output',type=Path)
    args.add_argument('--blossom',action='store_true')
    a=args.parse_args()
    verify(a.source,a.output,a.blossom)
