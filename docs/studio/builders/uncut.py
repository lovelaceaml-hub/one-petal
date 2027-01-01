import subprocess as sp
import sys
from unittest.mock import patch

import cv2
import numpy as np
from heart.sunrise import lens as source
from heart.sunrise.lens import HOME, Lens, aperture

folder = HOME.parent / 'qa'
first, until = map(int, sys.argv[1:3])
q = Lens()


def sensor(rgb, depth, radius, cast):
    return aperture(rgb, 0.74)


if sys.argv[3] == 'stills':
    with patch.object(source, 'stop', sensor):
        for i in range(first, until, 18):
            if (q.actions / f'd{i:04d}.npz').is_file():
                frame = q.background(i)
                cv2.imwrite(str(folder / f'gate-{i}.jpg'), np.uint8(frame / 257 + 0.5), [1, 98])
    sys.exit(0)
assert all((q.actions / f'd{i:04d}.npz').is_file() for i in range(first, until))
name = folder / f'cast-{first}-{until}.mp4'
r = sp.Popen(
    [
        'ffmpeg',
        '-nostdin',
        '-hide_banner',
        '-loglevel',
        'error',
        '-n',
        '-filter_threads',
        '1',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'bgr48le',
        '-s',
        '1920x1080',
        '-r',
        '24',
        '-i',
        '-',
        '-vf',
        'scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
        '-c:v',
        'libx264',
        '-threads:v',
        '2',
        '-tune',
        'film',
        '-crf',
        '13',
        '-preset',
        'fast',
        '-g',
        '48',
        '-color_range',
        'tv',
        '-color_primaries',
        'bt709',
        '-color_trc',
        'bt709',
        '-colorspace',
        'bt709',
        '-video_track_timescale',
        '24000',
        '-movflags',
        '+faststart',
        str(name),
    ],
    stdin=sp.PIPE,
)
with patch.object(source, 'stop', sensor):
    for i in range(first, until):
        r.stdin.write(q.background(i).tobytes())
r.stdin.close()
assert r.wait() == 0
print('Closed', name.name, until - first, 'frames')
