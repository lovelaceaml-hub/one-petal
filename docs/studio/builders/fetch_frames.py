"""Recover the review pictures from the approved master by exact presentation time."""

import os
import sys
from fractions import Fraction
from pathlib import Path

import av
import cv2
from PIL import Image, ImageDraw, ImageFont

os.environ['OPENBLAS_NUM_THREADS'] = '1'
base = Path(os.environ['W']) / 'studio'
root = base / 'samples'
root.mkdir(exist_ok=True)
request = list(map(int, sys.argv[1:]))
source = Path(os.environ['M'])
with av.open(str(source)) as container:
    st = container.streams.video[0]
    st.codec_context.thread_count = 2
    paths = {}
    for i in sorted(set(request)):
        target = root / f'{i:04}.png'
        if target.is_file():
            continue
        pts = int(Fraction(i, 24) / st.time_base)
        container.seek(pts, stream=st, backward=True, any_frame=False)
        frame = next(p for p in container.decode(st) if p.pts >= pts)
        assert frame.pts * st.time_base == Fraction(i, 24)
        pic = frame.to_ndarray(format='bgr24', src_colorspace='ITU709')
        assert pic.shape == (1080, 1920, 3)
        assert cv2.imwrite(str(target), pic, [16, 2])
        print(i, flush=True)
m = 6
n = (len(request) + m - 1) // m
sheet = Image.new('RGB', (m * 184, n * 126), '#14141D')
p = ImageDraw.Draw(sheet)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 12)
for j, i in enumerate(request):
    a = Image.open(root / f'{i:04}.png').resize((182, 102), Image.Resampling.LANCZOS)
    x = (j % m) * 184
    y = (j // m) * 126
    sheet.paste(a, (x, y))
    p.text((x + 4, y + 103), str(i), font=f, fill='white')
sheet.save(base / 'grid.jpg', quality=93)
