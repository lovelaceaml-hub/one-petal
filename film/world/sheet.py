"""Tile frames into one contact sheet. sheet.py DIR OUT.jpg cols width f0 f1 step"""
import sys, os
from PIL import Image, ImageDraw
d, o, c, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); r = range(*map(int, sys.argv[5:8])) if len(sys.argv) > 5 else range(530, 820)
F = [f for f in r if os.path.exists('%s/%05d.png' % (d, f))]; h = w*9//16; im = Image.new('RGB', (c*(w+3), -(-len(F)//c)*(h+3)))
for i, f in enumerate(F):
    q = Image.open('%s/%05d.png' % (d, f)).resize((w, h), Image.LANCZOS); g = ImageDraw.Draw(q); g.text((3, 2), '%d %.2f' % (f, f/24), fill=(255, 255, 0)); im.paste(q, (i % c*(w+3), i//c*(h+3)))
im.save(o, quality=90); print(o, len(F), F[:1], F[-1:])
