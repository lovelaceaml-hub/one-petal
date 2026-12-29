"""Cut a silent ten-second introduction from the project's own rendered scenes."""

import argparse
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from heart.last import Morning
from PIL import Image, ImageDraw, ImageFont
from recut import deliver
from recut.look import LINES, WD

from .programme import ROOT, curve, mark, mix

W, H, COUNT = 960, 540, 240
cv2.setNumThreads(1)


@lru_cache(1)
def title():
    """Use the name from the approved end card and the same entrance mark."""
    first, part, second = LINES['name'].rpartition(' Church ')
    assert first and part and second
    second = part.lstrip() + second
    # Double sampling protects the finer stems after both reductions.
    face = ROOT / 'assets/fonts'
    img = Image.new('L', (W * 2, H * 2))
    draw = ImageDraw.Draw(img)
    for line, baseline, size, filename in (
        (first.upper(), 302, 42, 'Inter-Medium.otf'),
        (second, 405, 115, 'SourceSans3-Bold.ttf'),
    ):
        font = ImageFont.truetype(str(face / filename), 2 * size)
        assert font.getlength(line) < 2 * (W - 48)
        draw.text((W, 2 * baseline), line, anchor='ms', fill=255, font=font)
    alpha = np.array(img)
    symbol = cv2.resize(mark(), (376, 308), interpolation=cv2.INTER_AREA)
    alpha[153:461, W - 188 : W + 188] = symbol
    return cv2.resize(alpha, (W, H), interpolation=cv2.INTER_AREA).astype('f') / 255.0


@lru_cache(1)
def surface():
    x, y = np.meshgrid((np.arange(W, dtype='f') + 0.5) / W, (np.arange(H, dtype='f') + 0.5) / H)
    return x, y


def signature(i):
    """Quiet, moving green silk behind the two lines of lettering."""
    x, y = surface()
    t = (i - 150) / 90.0
    lift = 0.31 - 0.38 * x + 0.09 * np.sin(5.2 * x + 1.28 * t)
    band = 0.71 - 0.41 * x + 0.115 * np.cos(4.0 * x - 0.76 * t)
    c = np.float32([47.0, 151.0, 22.0]) - np.float32([10.0, 84.0, 20.0]) * y[..., None]
    center = np.exp(-((x - 0.44 - 0.12 * t) ** 2 + (y - 0.21) ** 2) * 3.3)
    c += center[..., None] * np.float32([17.0, 25.0, 0.0])
    for d in (y - lift, y - band - 0.16, y - band - 0.29):
        edge = np.exp(-75.0 * d * d) * curve(d, -0.013, 0.04)
        c += edge[..., None] * np.float32([9.0, 20.0, 6.0])
        c += np.exp(-24000 * d * d)[..., None] * np.float32([12.0, 23.0, 18.0])
    ink = title()
    shadow = cv2.GaussianBlur(ink, (0, 0), 6.0)
    c *= (1 - 0.47 * shadow)[..., None]
    return mix(c, np.float32([241.0, 255.0, 255.0]), ink[..., None])


def temple(i):
    """Clean moving background, before the travelling layer and scale bar."""
    p = WD / 'source/layers/bloom' / f'{321 + i:05d}.png'
    plate = cv2.imread(str(p), cv2.IMREAD_COLOR)
    if plate is None or plate.shape != (1080, 1920, 3):
        raise ValueError('Missing full-size blossom and temple pictures')
    small = cv2.resize(plate, (W, H), interpolation=cv2.INTER_AREA).astype('f')
    return (small - 110.0) * np.float32([1.047, 1.066, 1.056]) + np.float32([109.0, 114.0, 116.0])


def gathering(scene, i):
    """Change the coverage to follow a wave and the second person's reply."""
    t = (i - 76) / 24.0
    clock = 1.65 + t
    # Expose the original animated geometry at the same shutter times as
    # the morning film, this time focused on the people in the near aisle.
    dt = 0.14434 / 24.0
    a = scene.scene.actors(clock - dt)
    b = scene.scene.actors(clock + dt)
    p = cv2.addWeighted(a, 0.5, b, 0.5, 0.0)
    h, w = p.shape[:2]
    # Frame the nearer group. A slight travelling crop moves with the pair.
    u = float(curve(t, -0.25, 4.2))
    width = w * (0.275 - 0.066 * u)
    center = np.array([w * (0.363 - 0.010 * u), h * (0.592 + 0.008 * u)])
    s = width / W
    mat = np.float32([[s, 0, center[0] - s * W / 2], [0, s, center[1] - s * H / 2]])

    def sample(q):
        return cv2.warpAffine(q, mat, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)

    rgb = scene.grade(sample(p), sample(scene.glow))
    arr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR).astype('f') / 257.0
    mask = curve(surface()[1], 0.42, 0.76)[..., None]
    sharp = cv2.GaussianBlur(arr, (0, 0), 0.62)
    soft = cv2.GaussianBlur(arr, (0, 0), 2.30)
    return mix(soft, sharp, mask) * np.float32([0.965, 1.0, 1.025])


def picture(i, scene):
    transition = float(curve(i, 76, 91))
    closing = float(curve(i, 149, 166))
    if i >= 166:
        return signature(i)
    a = temple(i) if i < 91 else None
    if i <= 76:
        return a
    live = gathering(scene, i)
    if i < 91:
        live = mix(a, live, transition)
    if i > 149:
        live = mix(live, signature(i), closing)
    return live


def create(path):
    scene = Morning()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.work.mp4')
    cmd = [
        *deliver.FFMPEG,
        '-filter_threads',
        '1',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'bgr24',
        '-s',
        f'{W}x{H}',
        '-framerate',
        '24',
        '-i',
        'pipe:0',
        '-an',
        '-vf',
        'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
        '-c:v',
        'libx264',
        '-preset',
        'medium',
        '-crf',
        '12',
        '-threads',
        '2',
        '-color_primaries',
        'bt709',
        '-color_trc',
        'bt709',
        '-colorspace',
        'bt709',
        *deliver.TAIL,
        str(tmp),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        try:
            for i in range(COUNT):
                q = picture(i, scene)
                assert q.shape == (H, W, 3) and np.isfinite(q).all()
                pipe.stdin.write(np.uint8(np.clip(q + 0.5, 0, 255)).tobytes())
        finally:
            pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError('Introduction encode failed')
    (stream,) = deliver.info(tmp)
    assert stream['codec_type'] == 'video' and int(stream['nb_frames']) == COUNT
    assert stream['avg_frame_rate'] == '24/1'
    assert len(set(deliver.packets(tmp, COUNT))) == COUNT
    tmp.replace(path)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    create(cli.parse_args().output)
