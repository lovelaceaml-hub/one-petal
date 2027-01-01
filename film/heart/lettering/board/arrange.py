"""Diagram a screen plane with its near mask, type, and reading path."""

import math
from layout import H, NAVY, ROSE, hex


def tower(b, x, y, w, h, color):
    # negative space is left open between the supports
    for pts in [
        [(0, 1), (0.26, 0.55), (0.42, 0), (0.49, 0), (0.36, 0.6), (0.23, 1)],
        [(1, 1), (0.74, 0.55), (0.58, 0), (0.51, 0), (0.64, 0.6), (0.77, 1)],
    ]:
        b.poly([(x + w * (a - 0.5), y + h * c) for a, c in pts], color)
    for o, s in [(0.49, 0.54), (0.70, 0.73)]:
        b.box(x - w * s / 2, y + o * h, w * s, 0.058 * h, color)
    for j in range(5):
        b.line(
            x - 0.055 * w - 0.035 * w * j,
            y + h * 0.095 * j,
            x + 0.065 * w + 0.035 * w * (j + 1),
            y + h * 0.095 * (j + 1),
            color,
            0.75,
        )
        b.line(
            x + 0.055 * w + 0.035 * w * j,
            y + h * 0.095 * j,
            x - 0.065 * w - 0.035 * w * (j + 1),
            y + h * 0.095 * (j + 1),
            color,
            0.75,
        )


def arrow(b, x1, y1, x2, y2, co=ROSE, scale=1):
    t = math.atan2(y2 - y1, x2 - x1)
    b.line(x1, y1, x2, y2, co, scale)
    for a in (t - 2.56, t + 2.56):
        b.line(x2, y2, x2 + 5.2 * scale * math.cos(a), y2 + 5.2 * scale * math.sin(a), co, scale)


# The diagrams compress the perspective into a single screen plane. Coordinates
# are in a 300 by 135 study window, independent of the projected 1920 px image.
FRONT = '#5B9292'
PATH = '#B9EEE1'
SHADE = '#254450'
ICE = '#90B4B8'
CORAL = '#FFA49B'
PRIMARY = '#FAF6EF'


def ray(b, p):
    a, b0, c = p
    b.c.setDash(2, 2)
    b.line(*a, *b0, PATH, 1)
    b.c.setDash()
    arrow(b, *b0, *c, PATH, 1.35)
    b.dot(*a, 2.0, PATH)


def skyline(b, x, y, p):
    for a, h, w in p:
        b.box(x + a, y - h, w, h, FRONT)


def ellipse(b, x, y, w, h, ink, sw=0.85):
    b.c.setLineWidth(sw)
    b.c.setStrokeColor(hex(ink))
    b.c.ellipse(x - w, H - y - h, x + w, H - y + h, fill=0, stroke=1)


def place(b, x, y, w, h):
    b.box(x, y, w, h, NAVY)
    b.c.saveState()
    clip = b.c.beginPath()
    clip.rect(x, H - y - h, w, h)
    b.c.clipPath(clip, stroke=0)
    b.c.translate(x, H - y)
    b.c.scale(w / 300, h / 135)
    b.c.translate(0, -H)
    b.c.setLineWidth(1.0)


def draw(b, x, y, w, h, r):
    place(b, x, y, w, h)
    n = int(r['code'][2:])

    def type_at(s, x=150, y=85, size=63, mw=251, ink=PRIMARY):
        b.txt(x, y, s, size, 'B', ink, 'c', mw, record=False)

    def dotfield(s=15):
        for i in range(s):
            b.dot((73 * i + 22) % 300, (157 * i + 13) % 135, 1.0 + i % 3 * 0.35, SHADE)

    t = r['hero']
    if n == 24:
        dotfield()
        type_at(t, x=183, y=51, mw=211)
        for i in range(5):
            th = math.radians(72 * i)
            b.petal(93 + 24 * math.sin(th), 82 - 24 * math.cos(th), 23, FRONT, -72 * i)
        b.dot(93, 82, 7, ICE)
        b.line(137, 114, 134, 47, FRONT, 2.5)
        b.petal(134, 45, 7, ICE, -21)
        ray(b, [(245, 66), (150, 82), (79, 115)])
        b.petal(148, 86, 14, CORAL, 37)
    if n == 26:
        b.poly([(0, 25), (78, 13), (153, 31), (239, 14), (300, 26), (300, 135), (0, 135)], SHADE)
        b.c.saveState()
        b.c.translate(95, H - 60)
        b.c.rotate(7.4)
        b.c.translate(-95, -H + 60)
        type_at(t, 102, 59, mw=187)
        b.c.restoreState()
        b.poly(
            [
                (0, 71),
                (41, 66),
                (98, 57),
                (155, 53),
                (194, 46),
                (210, 50),
                (255, 50),
                (276, 22),
                (300, 0),
                (300, 135),
                (0, 135),
            ],
            FRONT,
        )
        b.poly(
            [
                (102, 135),
                (143, 100),
                (187, 85),
                (218, 74),
                (216, 61),
                (240, 59),
                (231, 85),
                (213, 93),
                (160, 109),
                (151, 135),
            ],
            '#367072',
        )
        b.box(211, 25, 34, 42, FRONT)
        b.poly([(205, 27), (227, 17), (250, 27)], ICE)
        b.box(224, 42, 7, 14, NAVY)
        ray(b, [(87, 118), (123, 78), (200, 46)])
        b.petal(124, 80, 11, CORAL, 7)
    if n == 29:
        b.dot(58, 46, 14, FRONT)
        for j in range(12):
            b.line(39 + j * 1.6, 86 + 4 * j, 77 - 1.3 * j, 86 + 4 * j, PATH, 0.9)
        type_at(t, 194, 75, 53, 151)
        for j in range(8):
            for l in range(6):
                xx = 86 + 31 * l + 5 * math.sin(l * 4 + j * 3)
                b.line(
                    xx,
                    85 + 5 * j,
                    xx + 26 - 2 * j,
                    85 + 5 * j,
                    ICE if j < 3 else '#698E97',
                    2.75 - 0.25 * j,
                )
        b.line(0, 73, 300, 73, ICE, 2.1)
        ray(b, [(214, 53), (198, 88), (159, 115)])
        b.petal(163, 109, 11, CORAL, -22)
    if n == 30:
        type_at(t, 146, 80, 82, 262)
        skyline(
            b,
            0,
            135,
            [
                (0, 36, 17),
                (19, 51, 17),
                (37, 62, 30),
                (70, 47, 7),
                (80, 24, 28),
                (109, 57, 29),
                (141, 72, 8),
                (182, 64, 22),
                (209, 42, 10),
                (224, 59, 16),
                (242, 72, 19),
                (262, 44, 15),
                (278, 26, 12),
                (291, 55, 12),
            ],
        )
        b.poly([(145, 134), (153, 44), (163, 44), (174, 134)], FRONT)
        b.line(158, 19, 158, 47, ICE, 1.8)
        ray(b, [(103, 93), (94, 52), (119, 25)])
        b.petal(94, 52, 12, CORAL, -2)
    if n == 31:
        for j in range(7):
            b.line(10 + 39 * j, 0, 22 + 39 * j, 135, SHADE, 3)
        for j in range(4):
            b.line(0, 26 + 36 * j, 300, 20 + 36 * j, SHADE, 3)
        type_at(t, 164, 63, 61, 212)
        ellipse(b, 174, 76, 21, 32, FRONT, 1.4)
        tower(b, 190, 45, 63, 94, FRONT)
        ellipse(b, 244, 66, 21, 21, FRONT, 2.1)
        b.line(66, 0, 79, 135, FRONT, 2.75)
        ray(b, [(227, 46), (168, 79), (106, 105)])
        b.petal(111, 105, 10, CORAL, -14)
    if n == 36:
        dotfield(23)
        type_at(t, 147, 92, 77, 239)
        for d in [0, math.pi]:
            for k in range(94):
                ang = d - 0.098 * k
                dx, dy = math.cos(ang), math.sin(ang)
                b.dot(148 + 0.58 * k * dx, 69 + 0.48 * k * dy, 1.4 - k * 0.007, FRONT)
        b.dot(148, 69, 6.4, PATH)
        ray(b, [(29, 93), (83, 103), (147, 74)])
    b.c.restoreState()
