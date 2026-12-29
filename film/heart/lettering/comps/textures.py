"""Recover two stationary surfaces from the actual scene backgrounds."""
from argparse import ArgumentParser
from pathlib import Path
import av
import numpy as np
import cv2 as cv


def extract(master, destination):
    with av.open(str(master)) as movie:
        stream = movie.streams.video[0]
        stream.codec_context.thread_count = 1
        if stream.average_rate != 24 or stream.frames != 3888:
            raise ValueError('Use the 24 fps Journey master')

        def frame(i):
            pts = round(i / 24 / stream.time_base)
            movie.seek(pts, stream=stream)
            f = next(x for x in movie.decode(stream) if x.pts >= pts)
            assert f.pts == pts
            a = f.reformat(format='bgr48le', src_colorspace='ITU709',
                           interpolation='BICUBIC').to_ndarray()
            return cv.convertScaleAbs(a, alpha=1. / 257.)

        tissue = frame(260)[32:555, 515:1320]
        # Rows are entirely on the camera-left slope, clear of petal and wall.
        trees = frame(661)[395:725, 8:711]
        with destination.open('xb') as file:
            np.savez_compressed(file, tissue=tissue, trees=trees)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('master', type=Path)
    p.add_argument('destination', type=Path)
    args = p.parse_args()
    extract(args.master, args.destination)
