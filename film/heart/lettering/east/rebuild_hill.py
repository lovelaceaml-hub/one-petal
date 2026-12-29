"""Recreate the sparse control table using the original Wall stage.

Run with the film source tree on PYTHONPATH. Print to a fresh file and
compare with hill.py. No media, online requests or background worker.
"""
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

from heart.measures import camera, geo
from recut.timing import source
from world import path

# Half-size points on master frame 666. The third value is the distance on
# the local y axis in metres. These are sparse controls on sheets of foliage.
# Optical matching on the prominent rocks and the crest set their depths.
NEAR = [
    (-330, 910, 122), (-120, 780, 133), (24, 691, 142), (126, 618, 149),
    (226, 560, 150), (299, 490, 158), (367, 423, 165), (420, 382, 168),
    (445, 342, 171), (469, 322, 175), (495, 313, 180), (512, 293, 184),
    (526, 275, 188), (521, 246, 226), (508, 228, 280), (514, 210, 328),
    (526, 184, 388), (539, 172, 422), (552, 165, 471), (566, 150, 581),
    (578, 135, 583), (585, 122, 596), (594, 102, 609), (596, 90, 630),
    (602, 79, 638), (620, 70, 586), (634, 60, 552), (659, 42, 514),
    (679, 27, 456), (713, 21, 456), (732, 8, 459), (768, 14, 460),
    (802, 19, 462), (836, 37, 466), (883, 56, 491), (956, 42, 486),
    (1010, 42, 473),
]
CREST = [
    (-110, 192, 1900), (0, 177, 1880), (42, 183, 1865), (91, 173, 1840),
    (135, 174, 1800), (168, 167, 1710), (207, 172, 1470), (225, 164, 1380),
    (272, 154, 1340), (293, 158, 1310), (330, 154, 1220), (360, 150, 1110),
    (377, 142, 1110), (397, 146, 960), (431, 136, 950), (470, 137, 950),
    (496, 133, 941), (516, 128, 898), (560, 108, 801), (596, 90, 630),
]
# Walk elevation recovered by intersecting the visible left coping with the
# plan at several camera positions. Values exclude the 1.49 m cap height.
WALK = [
    (360, 122), (392, 129), (408, 134), (423, 137.13), (430.9, 138.24),
    (437.9, 139.64), (445, 141.31), (449.5, 142.55), (453.5, 143.78),
    (457, 144.96), (460, 145.8), (465, 146.81), (469, 147.51),
    (475, 148.32), (479, 148.77), (482, 149.05), (486, 149.31),
    (491, 149.48), (494, 149.48), (499.8, 149.31),
]
# Distance along the rising path and observed top row at frame 666.
TAIL = [
    (510, 439), (517, 425), (525, 406), (535, 379), (545, 356),
    (555, 317), (565, 287), (575, 268), (585, 261), (595, 258),
    (605, 254), (615, 251), (625, 244), (635, 230), (645, 213),
    (655, 194), (665, 173), (675, 154), (685, 135), (695, 120),
    (705, 100), (715, 90), (725, 83), (735, 71), (742, 68),
]


def early_camera():
    samples = []
    for i in [*range(600, 661, 4), 662, 664, 665]:
        eye, r, _ = path.camera(source(i)/24.)
        v = (eye + path.ORG) @ path.A_WALL.T - [0., 0., path.R]
        r = r @ path.A_WALL.T
        angles = np.degrees([np.arctan2(-r[2, 0], -r[2, 1]),
                             np.arcsin(r[2, 2]), np.arctan2(r[0, 2], r[1, 2])])
        samples.append([i, *v[1:], *angles])
    return np.array(samples)


def at_frame():
    eye, rotation, field = camera('wall', 666/24.)
    return eye, rotation, 960./np.tan(np.radians(field/2.))


def unproject(markers):
    eye, r, f = at_frame()
    a = np.array(markers)
    xy = (a[:, :2]*2. - [960., 540.])*[1., -1.]
    ray = np.column_stack([xy, -np.ones(len(a))*f]) @ r
    return eye + ray*((a[:, 2] - eye[1])/ray[:, 1])[:, None]


def wall_plan():
    data = Path(path.__file__).with_name('wg')/'data_wall_line.json'
    line = np.asarray(json.loads(data.read_text())['line'])
    s = np.r_[0., np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    k = np.arange(0., s[-1], 10.)
    p = np.stack([gaussian_filter1d(np.interp(k, s, v), 1.2)
                  for v in line.T], -1)[::-1]
    origin = int(np.argmin(np.abs(k[::-1]-5820.)))
    direction = p[origin+60] - p[origin]
    a = np.arctan2(*direction) - np.radians(5.)
    basis = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    points = (p-p[origin]) @ basis + [72., -20.]
    keep = ((points[:, 1] > -260.) & (points[:, 1] < 2600.) &
            (np.arange(len(p)) > origin-40))
    points = points[keep]
    dist = np.r_[0., np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    q = np.arange(0., dist[-1], .5)
    centers = np.stack([gaussian_filter1d(np.interp(q, dist, v), 14.)
                        for v in points.T], -1)
    t = np.gradient(centers, axis=0)
    return centers, t/np.linalg.norm(t, axis=1, keepdims=True)


def tail_elevation(plan, s, y):
    eye, r, f = at_frame()
    def screen_row(z):
        _, v, depth = r @ (geo(*plan[s*2], z)[0]-eye)
        return 540. + f*v/depth
    y0 = screen_row(154.)
    return 154. + 10.*(y-y0)/(screen_row(164.)-y0)


def dump(name, data, places=5):
    print(name+' = np.array([')
    for row in data:
        parts = [f'{v:.{places}f}'.rstrip('0').rstrip('.') for v in row]
        print('    ['+', '.join(parts)+'],')
    print('])', end='\n' if name == '_LOOKOUTS' else '\n\n')


if __name__ == '__main__':
    print('"""Sparse camera and topographic controls, in stage metres."""')
    print('import numpy as np\n')
    dump('_EARLY', early_camera())
    center, tangent = wall_plan()
    far = [(s, tail_elevation(center, s, y)) for s, y in TAIL]
    for name, values, s in [('_WALK', WALK, np.arange(368, 501, 4)),
                             ('_TAIL', far, np.arange(510, 743, 6))]:
        z = CubicSpline(*np.asarray(values).T)(s)
        dump(name, np.column_stack([s, center[2*s], z, tangent[2*s]]))
    dump('_NEAR', unproject(NEAR), 3)
    dump('_CREST', unproject(CREST), 3)
    towers = np.array([742, 883, 1040, 1331])
    dump('_LOOKOUTS', np.column_stack([center[2*towers], tangent[2*towers]]))
