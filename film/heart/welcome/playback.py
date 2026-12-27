"""Play a local movie inside the dusk display. No soundtrack or network input."""

import math
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from .programme import H, W, curve

ON, OFF, RATE = 1543, 1779, 24
# The second and third panels share a clear pane. Three texels to the
# right accounts for the small sideways drift of the camera on approach.
WIDTH, HEIGHT = 416, 234
LEFT, TOP = (W - WIDTH) // 2 + 3, (H - HEIGHT) // 2
IMAGE = np.s_[TOP : TOP + HEIGHT, LEFT : LEFT + WIDTH]


def decode(path, offset, *, count=OFF-ON, width=WIDTH, height=HEIGHT):
    if not math.isfinite(offset) or offset < 0:
        raise ValueError('Start time must be a finite, nonnegative number of seconds.')
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError('Supply the local video file.')
    # Fit the display aspect, including non-square input pixels. Keep all
    # four edges. The sampler follows presentation time even for VFR input.
    filters = (
        'setpts=PTS-STARTPTS,fps=24:start_time=0,'
        f"scale=w='min({width},{height}*dar)':h='min({height},{width}/dar)'"
        ':flags=lanczos+accurate_rnd+full_chroma_int,setsar=1,'
        f'format=bgr24,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black'
    )
    cmd = [
        'ffmpeg',
        '-nostdin',
        '-loglevel',
        'error',
        '-xerror',
        '-threads',
        '1',
        '-filter_threads',
        '1',
        '-protocol_whitelist',
        'file,pipe',
        '-ss',
        str(offset),
        '-i',
        str(path),
        '-map',
        '0:V:0',
        '-an',
        '-sn',
        '-dn',
        '-vf',
        filters,
        '-frames:v',
        str(count),
        '-threads:v',
        '1',
        '-pix_fmt',
        'bgr24',
        '-f',
        'rawvideo',
        'pipe:1',
    ]
    try:
        data = subprocess.check_output(cmd, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError:
        raise ValueError('Could not decode the local picture stream.') from None
    if len(data) != count * height * width * 3:
        raise ValueError(f'Need at least {count} pictures at {RATE} fps from this offset.')
    return np.frombuffer(data, 'u1').reshape(count, height, width, 3)


@lru_cache(2)
def surround(left=LEFT, top=TOP, width=WIDTH, height=HEIGHT):
    """Deep green edge lighting and two fine satin rails on the wide panel."""
    y, x = np.ogrid[:H, :W]
    x = (x.astype('f') + 0.5 - left - width/2) / width
    y = (y.astype('f') + 0.5 - top - height/2) / H
    depth = np.maximum(np.abs(x) - 0.5, np.abs(y) - height / (2 * H))
    edge = np.exp(-np.maximum(0, depth) * 11.0)
    lobe = np.exp(-2.3 * y**2) * (0.37 + 0.63 * edge)
    lacquer = np.float32([32, 76, 5]) * (0.54 + 0.65 * lobe[..., None])
    lacquer += np.float32([32, 55, 10]) * edge[..., None]
    rail = np.exp(-(((depth - 0.018) / 0.00185) ** 2))
    lacquer += np.float32([53, 67, 54]) * rail[..., None]
    lacquer *= (0.18 + 0.82 * curve(depth, 0.002, 0.012))[..., None]
    return lacquer, (0.19 * edge * curve(depth, 0.006, 0.033))[..., None]


class Movie:
    """One bounded video cache for both chronological and random frame access."""
    first, count = ON, OFF-ON
    left, top, width, height = LEFT, TOP, WIDTH, HEIGHT

    def __init__(self, path, offset=0.0):
        self.pictures = decode(path, float(offset), count=self.count,
                               width=self.width, height=self.height)

    def image(self, index):
        photo = self.pictures[max(0, min(self.count - 1, index - self.first))]
        frame, falloff = surround(self.left, self.top, self.width, self.height)
        # The diffuser borrows colour only from the moving image.
        glow = cv2.resize(photo, (5, 3), interpolation=cv2.INTER_AREA).astype('f')
        panel = frame + falloff * cv2.resize(glow, (W, H), interpolation=cv2.INTER_CUBIC)
        panel[self.top:self.top+self.height, self.left:self.left+self.width] = photo
        return panel

    def close(self):
        self.pictures = None


class Background(Movie):
    """Ten seconds in the original wide view, between the two window posts.

    Set the smaller image slightly left and lower to clear both uprights on
    approach. All four corners stay in view until the last picture passes.
    """
    first, count = 1512, 10 * RATE
    width, height = 384, 216
    left, top = (W-width)//2 - 12, (H-height)//2 + 7

    def image(self, index):
        # Lower the display brightness so the wall lettering and the petal
        # remain the two brightest cues. Hold a little reflected room light.
        panel = super().image(index)
        return panel * .72 + np.float32([4., 4., 3.])
