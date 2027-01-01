"""Flatten static snapshots of the two variable outlines and recover spacing.

Units are nominal cap heights. The display origin is the printed pen position.
Use the original OFL sources in a separate private working directory.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from string import ascii_uppercase, ascii_lowercase
import hashlib
import math

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
import numpy as np
from PIL import ImageFont, features
from shapely import LineString, orient_polygons, set_precision, union_all
from shapely.ops import polygonize


@dataclass(frozen=True)
class Face:
    key: str
    name: str
    ttf: str
    weight: int
    cap: int
    characters: str
    sha256: str
    license: str
    license_sha256: str


PUNCT = " .,\u0027\u2019"
FACES = (
    Face("main", "Plus Jakarta Sans", "PlusJakartaSans[wght].ttf", 750, 745,
         ascii_uppercase + PUNCT,
         "89b3fb38aa0d275d7a731d0d817a4f1622b316b4d7fbdedcf02ee9099ff68bc8",
         "OFL-PlusJakartaSans.txt",
         "995c7199cab65954f545996326755daee7b63cc6b42b06c13da1f9502ab08a99"),
    Face("italic", "Libre Baskerville Italic", "LibreBaskerville-Italic[wght].ttf", 400, 770,
         ascii_uppercase + ascii_lowercase + PUNCT,
         "223959683dc73ec4437bd61fabaa4b3f22209e22855ffd3aee36ba61a5116e97",
         "OFL-LibreBaskerville.txt",
         "3624eddd4c8f8a908130a417ae7cd089c9da69899c4e0ca1a5217d0a6fae16fd"),
)

CURVE_ERROR = 0.00019
GRID = 0.000001


class Pen(BasePen):
    """Sample original quadratic Beziers to a bounded chord error."""
    def __init__(self, glyphs, cap):
        super().__init__(glyphs)
        self.cap = cap
        self.contours = []
        self.current = []

    def _moveTo(self, p):
        self.current = []
        self._lineTo(p)

    def _lineTo(self, p):
        v = (p[0] / self.cap, p[1] / self.cap)
        if not self.current or math.dist(v, self.current[-1]) > 1e-8:
            self.current.append(v)

    def _qCurveToOne(self, p1, p2):
        p0 = self._getCurrentPoint()
        bound = math.hypot(p0[0]-2*p1[0]+p2[0], p0[1]-2*p1[1]+p2[1]) / (4*self.cap)
        n = max(1, int(math.ceil(math.sqrt(bound/CURVE_ERROR))))
        for j in range(1, n+1):
            t = j/n
            u = 1-t
            self._lineTo((p0[0]*u*u + 2*p1[0]*u*t + p2[0]*t*t,
                          p0[1]*u*u + 2*p1[1]*u*t + p2[1]*t*t))

    def _curveToOne(self, *points):
        raise ValueError('Expected a quadratic TrueType outline')

    def _closePath(self):
        if self.current and self.current[0] == self.current[-1]:
            self.current.pop()
        if len(self.current) >= 3:
            self.contours.append(self.current)
        self.current = []

    def _endPath(self):
        raise ValueError('Unclosed contour')


def winding(lines, x, y):
    total = 0
    for ring in lines:
        for j, (bx,by) in enumerate(ring):
            ax,ay = ring[j-1]
            if ay <= y < by or by <= y < ay:
                if ax + (y-ay) * (bx-ax)/(by-ay) > x:
                    total += 1 if by > ay else -1
    return total


def snapshot(source, face):
    src = Path(source)/face.ttf
    for path,digest in [(src,face.sha256),(Path(source)/face.license,face.license_sha256)]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Source mismatch in {path.name}')
    font = TTFont(src)
    if (font['head'].unitsPerEm != 1000 or font['OS/2'].sCapHeight != face.cap
            or [a.axisTag for a in font['fvar'].axes] != ['wght']):
        raise ValueError('Unexpected font metrics')
    glyphs = font.getGlyphSet(location={'wght':face.weight})
    shapes, advances = [],[]
    for ch in face.characters:
        item = glyphs[font.getBestCmap()[ord(ch)]]
        pen = Pen(glyphs, face.cap)
        item.draw(pen)
        lines = union_all([LineString(c + [c[0]]) for c in pen.contours])
        components = [p for p in polygonize(lines)
                      if winding(pen.contours,*p.representative_point().coords[0]) != 0]
        shape = orient_polygons(set_precision(union_all(components), GRID))
        if not shape.is_valid or shape.is_empty != (ch == ' '):
            raise ValueError(f'Invalid contour for {face.key} U+{ord(ch):04X}')
        shapes.append(shape)
        advances.append(item.width/face.cap)
    if not features.check('raqm'):
        raise RuntimeError('Kerning extraction needs Pillow with libraqm')
    pf = ImageFont.truetype(str(src), size=8000, layout_engine=ImageFont.Layout.RAQM)
    pf.set_variation_by_axes([face.weight])

    def length(word):
        return pf.getlength(word,features=['-liga','-clig','-calt','-dlig','-hlig'])/(8*face.cap)

    adv = np.array([length(c) for c in face.characters])
    if np.max(np.abs(adv-advances)) > 0.001:
        raise ValueError('Shaping and outline advance disagree')
    kern = np.array([[length(a+b)-adv[i]-adv[j] for j,b in enumerate(face.characters)]
                     for i,a in enumerate(face.characters)])
    kern[np.abs(kern)<1e-8] = 0
    if np.max(np.abs(kern)) > 0.28:
        raise ValueError('Check pair shaping')
    return shapes,adv,kern
