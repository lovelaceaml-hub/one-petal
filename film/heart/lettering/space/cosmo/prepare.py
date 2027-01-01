"""Bake two small private texture sources from this edition's own stars."""
from pathlib import Path
from argparse import ArgumentParser

import av
import cv2 as cv
import numpy as np


def extract(master,destination):
    cv.setNumThreads(1)
    with av.open(master) as movie:
        stream = movie.streams.video[0]
        stream.codec_context.thread_count = 1
        if stream.average_rate != 24 or stream.frames != 3888:
            raise ValueError('Use the 24 Hz, 162 second cut')
        def frame(i):
            pts = round(i/24/stream.time_base)
            movie.seek(pts, stream=stream)
            f = next(x for x in movie.decode(stream) if x.pts >= pts)
            assert f.pts == pts
            rgb = f.reformat(format='bgr48le', src_colorspace='ITU709',
                             interpolation='BICUBIC').to_ndarray()
            return cv.convertScaleAbs(rgb, alpha=1./257.)
        star = frame(2745)
        gas = frame(2910)
    # Select the outer arm only. No title, scale, bright core or external image.
    gas = gas[:958,240:1110]
    luma = cv.cvtColor(star, cv.COLOR_BGR2GRAY)
    # Raw pinpricks and the chroma of the brightest stars.
    dots = cv.subtract(luma,8)
    dots[dots<3] = 0
    warm = cv.subtract(star[:,:,2],star[:,:,0])
    warm[dots<16] = 0
    with destination.open('xb') as f:
        np.savez_compressed(f, dots=dots, warm=warm, gas=gas)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('master',type=Path)
    p.add_argument('destination',type=Path)
    args = p.parse_args()
    extract(args.master,args.destination)
