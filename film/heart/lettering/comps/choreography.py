"""Five visual phrases. The two earlier lower thirds are lifted separately."""
from dataclasses import dataclass
from math import atan, degrees
from scipy.interpolate import PchipInterpolator
import east
import west
import space
from east.ridge import quad
from west.skyline import city
from .engine import Pose, smooth, font

BRANCH = PchipInterpolator(
    (259, 271, 282, 292, 302, 312, 322, 336),
    [(1079, 584, 217, -3.5), (1114, 485, 178, -3.2), (1169, 401, 148, -2.5),
     (1201, 349, 129, -1.6), (1195, 339, 119, -.7), (1128, 315, 109, -.3),
     (979, 283, 97, .15), (858, 224, 72, .5)])


@dataclass(frozen=True)
class Cue:
    n: int
    word: Pose
    density: float
    corners: object = None


def fade(i, first, rise, fall, stop):
    return smooth(i, first, rise) * smooth(i, stop, fall)


def plane(text, x, y, cap, gap=.03, width=1., **kwargs):
    return Pose(text, x, y, cap, depth=.03, skew=width, polish=0., gap=gap,
                lag=0., turn=0., **kwargs)


def cues(i):
    if 269 <= i < 332:
        x, y, cap, bank = BRANCH(i)
        a = fade(i, 269, 286, 314, 332)
        rise = smooth(i, 263, 293)
        end = smooth(i, 315, 336)
        yield Cue(24, plane('ONE PETAL', x, y, cap, .065, .93, bank=bank,
                            focus=.72+3.*(1.-rise)+1.8*end, yaw=-6.+6.*rise),
                  .93*a)
    if 630 <= i < 696:
        # Use a separate optical transform to project the whole surface and
        # its interior texture through exactly the same four corners.
        yield Cue(26, plane('MOUNTAINS', 960., 680., 200., .035, .89, focus=.42),
                  .95*fade(i, 630, 650, 677, 696), quad(i, x=614., y=329., width=918., height=135.))
    if 1228 <= i < 1303:
        horizon = east.waterline(i, 960.)
        bank = degrees(atan((east.waterline(i, 1920.)-horizon)/960.))
        phase = (i-1224)/85.
        ebb = smooth(i, 1271, 1308)
        cap = 166.+27.*phase
        x = 1218.+47.*phase
        y = east.waterline(i, x)+cap*(.087+.48*ebb)
        yield Cue(29, plane('SEAS', x, y, cap, .085, .98, bank=bank,
                            focus=.80+1.20*ebb), .94*fade(i, 1228, 1244, 1273, 1303))
    if 1582 < i < 1668 or 1670 < i < 1749:
        x, y, cap, width, gap, a = city(i, west.anchors(i))
        eastern = i < 1668
        focus = (.60+smooth(i, 1648, 1668)*1.8 if eastern
                 else .66+2.2*smooth(i, 1708, 1670))
        yield Cue(30 if eastern else 31,
                  plane('EAST' if eastern else 'WEST', x, y, cap, gap, width,
                        focus=focus), .90*a)
    if 2960 <= i < 3065:
        x, y, _ = space.anchors(i)['core']
        cap = 190.-41.*((i-2960.)/105.)
        gap = .066
        pens, width = font(False).pens('YOU', gap)
        left, _, right, _ = font(False).data['bounds'][font(False).index['O']]
        origin = x + cap*(width*.5-pens[1]-(left+right)*.5)
        yield Cue(36, plane('YOU', origin, y+cap*.5, cap, gap, focus=.6), .86)
