"""Local ridge review. Run from the project Python environment."""
from argparse import ArgumentParser
from pathlib import Path

import av
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from east.check_east import plates
if __package__:
    from .ridge import ridge, quad, _smooth
else:
    from ridge import ridge, quad, _smooth


def word(font_path):
    font = ImageFont.truetype(str(font_path), 480)
    font.set_variation_by_axes([750])
    h = -font.getbbox('H', anchor='ls')[1]
    sheet = Image.new('L', (4200, 520))
    draw = ImageDraw.Draw(sheet)
    x = 12.
    text = 'MOUNTAINS'
    for j, c in enumerate(text):
        draw.text((x, h+19), c, font=font, anchor='ls', fill=255)
        adv = font.getlength(c)
        if j+1 < len(text):
            adv = font.getlength(c+text[j+1])-font.getlength(text[j+1])
        x += adv + .035*h
    x0, _, x1, _ = sheet.getbbox()
    corners = [[x0, 19], [x1, 19], [x1, h+19], [x0, h+19]]
    return np.asarray(sheet, dtype=np.float32)[:, :x1+8]/255., np.float32(corners)


def check(movie, font_path, review=None):
    cv2.setNumThreads(1)
    face, bounds = word(font_path)
    errors, coverage, approach = [], [], []
    frames = 0
    if review:
        output = av.open(str(review), 'w')
        stream = output.add_stream('libx264', rate=24)
        codec = stream.cctx if hasattr(stream, 'cctx') else stream.codec_context
        codec.width, codec.height = 1280, 720
        codec.pix_fmt = 'yuv420p'
        codec.options = dict(crf='18', preset='veryfast', threads='1')
    for i, pic in plates(movie, 622, 721):
        m = ridge(i, pic)
        assert m.shape == (1080, 1920) and m.dtype == np.float32 and 0 <= m.min() <= m.max() <= 1
        frames += 1
        x = np.arange(120, 768, 3, dtype=np.int32)
        y = np.argmax(m[:, x] > .5, axis=0)
        stripe = pic[y[None, :]+np.arange(-20, 21)[:, None], x, 1]
        level = (np.median(stripe[:7], axis=0)+np.median(stripe[-7:], axis=0))*.5
        errors.extend(abs(np.argmax(stripe < level, axis=0)-20))
        transform = cv2.getPerspectiveTransform(bounds, quad(i))
        alpha = cv2.warpPerspective(face, transform, (1920, 1080))
        if 643 <= i <= 670:
            n, labels, areas, center = cv2.connectedComponentsWithStats(np.uint8(alpha > .5))
            assert n == 10
            a = np.bincount(labels.ravel(), weights=m.ravel()) / areas[:, 4]
            coverage.append(a[np.argsort(center[1:, 0])+1])
            approach.append(float((alpha*m).sum()/alpha.sum()))
        if review:
            # The test uses a simple cool face, no type effects or new texture.
            # Ramp with the original opening fog. Let it clear as the top crops.
            a = float(_smooth((i-622.)/20.) * _smooth((697.-i)/15.))
            mask = alpha*(1.-m)*a
            ink = np.array([75., 62., 47.], dtype=np.float32)
            pixels = pic + mask[..., None]*(ink-pic)
            sample = cv2.resize(pixels, (1280, 720), interpolation=cv2.INTER_AREA)
            frame = av.VideoFrame.from_ndarray(np.uint8(sample+.5), format='bgr24')
            for packet in stream.encode(frame):
                output.mux(packet)
    if review:
        for packet in stream.encode():
            output.mux(packet)
        output.close()
    assert frames == 99
    coverage = np.array(coverage)
    print('Frames', frames, 'Canopy samples', len(errors),
          'Within 1 px', np.mean(np.asarray(errors) <= 1))
    print('Minimum and maximum glyph coverage', coverage.min(), coverage.max())
    print('Per-letter occlusion at frame 661', np.round(coverage[18]*100., 2))
    print('Total word occlusion', min(approach), max(approach))
    print('Largest successive change in occlusion', max(abs(np.diff(approach))))


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('movie', type=Path)
    p.add_argument('font', type=Path)
    p.add_argument('--review', type=Path)
    args = p.parse_args()
    check(args.movie, args.font, args.review)
