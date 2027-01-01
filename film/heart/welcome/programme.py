"""A silent in-world welcome reel. Use the same sign, lens and temple as the film."""
from functools import lru_cache
from pathlib import Path
import ast
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from recut.picture import Reader

ROOT = Path(__file__).resolve().parents[2]
W, H = 704, 256
CW, CH = 3.04, 3.04 * H / W
HEIGHT = 1.765


def curve(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def mix(a, b, w):
    return a + (b - a) * w


def mark():
    """The closed curves already used for the dimensional sign above the entrance."""
    tree = ast.parse((ROOT / 'vegas/hd/front.py').read_text())
    curves = next(ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign)
                  and any(getattr(key, 'id', '') == 'EMB' for key in node.targets))
    shape = np.zeros((552, 672), 'u1')
    cv2.fillPoly(shape, [np.int32(q)-[38, 67] for q in curves], 255, cv2.LINE_AA)
    return shape


def lettering():
    face = ImageFont.truetype(str(ROOT / 'assets/fonts/SourceSans3-Bold.ttf'), 220)
    word = 'Welcome'
    left, top, right, bottom = face.getbbox(word)
    shape = Image.new('L', (right-left+18, bottom-top+18))
    ImageDraw.Draw(shape).text((9-left, 9-top), word, fill=255, font=face)
    return np.asarray(shape)


@lru_cache(1)
def art():
    """Artwork at fixed physical sizes for the two halves of the display."""
    x = ((np.arange(W, dtype='f') + .5) / W)[None, :]
    z = ((np.arange(H, dtype='f') + .5) / H)[:, None]
    icon = np.zeros((H, W), 'f')
    title = np.zeros_like(icon)
    for canvas, glyph, center, width in (
            (icon, mark(), -.468, .56),
            (title, lettering(), .510, .790)):
        w = int(round(width * W / CW))
        h = int(round(glyph.shape[0] * w / glyph.shape[1]))
        u = round(.5 * W + center * W / CW - .5 * w)
        v = int((H - h) / 2)
        canvas[v:v+h, u:u+w] = cv2.resize(glyph, (w, h), interpolation=cv2.INTER_AREA) / 255.
    return x, z, icon, title


def unfurl(x, y, t):
    """Silk-like green leaf margins. Each softly lit edge dwindles to a point."""
    shade = .067 * np.sin(3.2 * x + 3.7 * y + .54 * t) + .014
    light = np.zeros_like(shade)
    for j in range(4):
        phase = j * .47
        s = x if j < 2 else 1 - x
        v = y if j < 2 else 1 - y
        root = .63 - .17 * (j % 2) + .066 * np.sin(t * .44 + j)
        arch = .35 * np.sin(3.2 * s - .5 + phase + t * .26)
        d = v + arch - root - 1.8 * s ** 2
        shade += (.13 + .1 * (j % 2)) * curve(d, -.03, .07)
        light += np.exp(-580 * d * d) * .055 + np.exp(-18500 * d * d) * .28
    center = np.exp(-3 * (x - .5) ** 2 - 1.9 * (y - .53) ** 2)
    wave = x + .28 * y
    sparkle = np.exp(-48 * (wave - .48 - .52 * np.cos(t * .54)) ** 2)
    c = np.empty((H, W, 3), 'f')
    c[..., 0] = 54 + 13 * center + 42 * shade + 65 * light + 10 * sparkle
    c[..., 1] = 86 + 56 * center + 127 * shade + 105 * light + 10 * sparkle
    c[..., 2] = 4 + 16 * center + 125 * shade + 230 * light + 11 * sparkle
    return c


class Programme:
    def __init__(self, path=None):
        self.path = path
        self.reader = None

    def close(self):
        if self.reader is not None:
            self.reader.close()
            self.reader = None

    def motion(self, index):
        if self.reader is None:
            self.reader = Reader(self.path or os.environ['DAY'])
        # The upper part of the original frame contains no scale bar or captions.
        # The framing holds a constant aspect throughout the shot.
        a = self.reader(index)[138:778, 80:1840]
        a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA).astype('f') / 257.
        l = a @ np.float32([.0722, .7152, .2126])
        tint = np.empty_like(a)
        tint[..., 0] = 29 + .594 * l
        tint[..., 1] = 61 + .738 * l
        tint[..., 2] = 1 + .595 * l
        return mix(tint, a, .29)

    def image(self, index):
        t = index / 24.
        x, y, emblem, word = art()
        backing = unfurl(x, y, t - 64.)
        # The entrance logo draws on first. The letters fit in the clear glass
        # on the right of the central metal upright, even as the camera drifts.
        ink = mix(emblem, word, curve(x, .49, .51))
        reveal = curve((t - 64.50) - x * .82 + .09 * (y - .5), .0, .42)
        sweep = np.exp(-55 * (x - .52*t + 33.64 + .11*y) ** 2)
        white = np.float32([232., 251., 241.]) + sweep[..., None] * 17
        ink = ink * reveal
        halo = cv2.GaussianBlur(ink, (0, 0), 6.)
        design = mix(backing, white, ink[..., None])
        design += (halo * .7 * (1 - ink))[..., None] * np.float32([59., 69., 65.])
        # Reveal a shot from the same film with an asymmetric green leaf sweep.
        # No matte black or cut between the two parts of the on-screen video.
        if 1588 <= index <= 1701:
            travel = x + .20 * (y - .5) ** 2
            enter = curve(index - 1589 - travel * 15, 0, 10)
            leave = curve(index - 1675 - travel * 14, 0, 10)
            alpha = enter * (1 - leave)
            if alpha.max() > 0:
                video = self.motion(index - 1588 + 356)
                edge = np.clip(8.2 * np.minimum(x, 1-x), 0, 1)
                video = mix(backing, video, (.68 + .32 * edge)[..., None])
                design = mix(design, video, alpha[..., None])
        return design
