"""Vector page furniture for the illustrated flight board."""

from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from reportlab import rl_config

rl_config.useA85 = 0

W, H = 994, 710
L = 37
NAVY = '#102631'
INK = '#132D38'
SLATE = '#435D64'
TEAL = '#146366'
LIGHT = '#E7EAE4'
LINEN = '#FAF6EF'
WHITE = '#FFFDF9'
PINK = '#DC8C85'
ROSE = '#A44D45'
BRASS = '#ABE3D5'
HAIR = '#D6DDD6'
CLOUD = '#DFE9E7'


def tc(i):
    return f'{i//1440:02d}:{(i//24)%60:02d}.{i%24:02d}'


def hex(c):
    return HexColor(c)


class Book:
    def box(self, x, y, w, h, color):
        self.c.setFillColor(hex(color))
        self.c.rect(x, H - y - h, w, h, fill=1, stroke=0)

    def line(self, x1, y1, x2, y2, color=HAIR, w=0.65):
        self.c.setLineWidth(w)
        self.c.setStrokeColor(hex(color))
        self.c.line(x1, H - y1, x2, H - y2)

    def poly(self, p, color, stroke=None, width=1):
        q = self.c.beginPath()
        q.moveTo(p[0][0], H - p[0][1])
        for x, y in p[1:]:
            q.lineTo(x, H - y)
        q.close()
        self.c.setFillColor(hex(color))
        if stroke:
            self.c.setStrokeColor(hex(stroke))
        self.c.setLineWidth(width)
        self.c.drawPath(q, fill=1, stroke=bool(stroke))

    def dot(self, x, y, r, color):
        self.c.setFillColor(hex(color))
        self.c.circle(x, H - y, r, stroke=0, fill=1)

    def petal(self, x, y, r, color, angle=0):
        c = self.c
        c.saveState()
        c.translate(x, H - y)
        c.rotate(angle)
        c.scale(r, r)
        p = c.beginPath()
        p.moveTo(0, -1)
        p.curveTo(-0.38, -0.46, -1.15, 0.2, -0.76, 0.81)
        p.curveTo(-0.56, 1.1, -0.15, 1.02, 0, 0.84)
        p.curveTo(0.54, 1.26, 1.1, 0.86, 0.78, 0.19)
        p.curveTo(0.65, -0.15, 0.52, -0.67, 0, -1)
        c.setFillColor(hex(color))
        c.drawPath(p, fill=1, stroke=0)
        c.restoreState()

    def txt(self, x, y, s, size=11, face='J', color=INK, align='l', limit=None, tracking=0, record=True):
        s = str(s)
        s = s.replace('\u2013', ' to ').replace('\u2014', ', ').replace('\u00a0', ' ')
        w = stringWidth(s, face, size) + (len(s) - 1) * tracking
        if limit and w > limit:
            ratio = limit / w
            size *= ratio
            tracking *= ratio
            w = limit
        if align == 'r':
            x -= w
        if align == 'c':
            x -= w / 2
        if record:
            if x < -0.1 or x + w > W + 0.1 or y < 0 or y > H or size < 7.95:
                raise ValueError((self.index, x, y, w, size, s))
            self.audits.append([self.index, round(x, 2), round(y, 2), round(w, 2), round(size, 2), s])
        t = self.c.beginText(x, H - y)
        t.setFont(face, size)
        t.setCharSpace(tracking)
        t.setFillColor(hex(color))
        t.textOut(s)
        t.setCharSpace(0)
        self.c.drawText(t)
        return x + w

    def k(self, x, y, s, color=TEAL, align='l', limit=None, sz=8.7):
        return self.txt(x, y, str(s).upper(), sz, 'B', color, align, limit, 1.30)

    def para(self, x, y, s, limit, size=11.6, lead=16.8, color=INK, lines=None, face='J'):
        block = []
        for words in s.strip().split('\n'):
            line = ''
            for w in words.split(' '):
                trial = (line + ' ' + w).strip()
                if stringWidth(trial, face, size) > limit:
                    if not line:
                        raise ValueError((limit, w))
                    block.append(line)
                    line = w
                else:
                    line = trial
            if line:
                block.append(line)
        if lines and lines < len(block):
            raise ValueError((self.index, lines, block))
        for t in block:
            self.txt(x, y, t, size, face, color)
            y += lead
        return y

    def pic(self, i, x, y, w, h=None):
        h = h if h else w / 16 * 9
        if x < 0 or x + w > W + 0.1 or y < 0 or y + h > H + 0.1:
            raise ValueError((x, y, w, h))
        self.c.saveState()
        clip = self.c.beginPath()
        clip.rect(x, H - y - h, w, h)
        self.c.clipPath(clip, stroke=0)
        a = max(w, h * 16 / 9)
        b = a * 9 / 16
        self.c.drawImage(
            str(self.frames / f'{i}.jpg'), x - (a - w) / 2, H - y - h - (b - h) / 2, a, b, mask=None
        )
        self.c.restoreState()
        self.exposures.append([self.index, i, round(x, 2), round(y, 2), round(w, 2), round(h, 2)])
