"""Inspect the stationary blossom pass against the cut in a private contact sheet."""
import argparse
from pathlib import Path
import av
import cv2
import numpy as np

if __package__:
    from .opening import _frame
else:
    from opening import _frame

cv2.setNumThreads(1)


def frames(movie, selected):
    with av.open(str(movie)) as m:
        stream = m.streams.video[0]
        stream.codec_context.thread_count = 1
        m.seek(int((min(selected)-1)/24/stream.time_base), stream=stream)
        for frame in m.decode(stream):
            i = round(24*frame.pts*stream.time_base)
            if i in selected:
                yield i, frame.reformat(format='bgr24', src_colorspace='ITU709').to_ndarray()
            if i >= max(selected):
                return


def check(args):
    with np.load(args.data, allow_pickle=False) as z:
        cache = dict(z)
    sel = [251, 253, 255, 258, 260, 265, 268, 269, 270, 274,
           278, 281, 286, 290, 298, 304, 310, 316, 320, 328]
    sheet = []
    for i, frame in frames(args.movie, sel):
        alpha = _frame(cache, i)
        shadow = alpha[:, :, None]
        overlay = np.array([16., 160., 225.], np.float32)*.4
        img = np.uint8(np.clip(frame*(.66+.34*shadow)+overlay*(1-shadow), 0, 255))
        img[(alpha > .26) & (alpha < .72)] = [150, 238, 23]
        img = cv2.resize(img, (368, 207), interpolation=cv2.INTER_AREA)
        cv2.putText(img, str(i), (4, 20), 0, .6, (32, 35, 122), 2, cv2.LINE_AA)
        sheet.append(img)
    if len(sheet) != len(sel):
        raise ValueError('Missing frames in the opening')
    pixels = np.vstack([np.hstack(sheet[t:t+4]) for t in range(0, len(sheet), 4)])
    if not cv2.imwrite(str(args.output), pixels):
        raise OSError('Could not save private comparison sheet')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    for k in ('movie', 'data', 'output'):
        cli.add_argument(k, type=Path)
    check(cli.parse_args())
