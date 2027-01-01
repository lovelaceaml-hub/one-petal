"""Reproject the two city meshes against the original Journey camera records."""
import csv
import ctypes as C
import functools
from pathlib import Path

import cv2
import numpy as np

W, H = 1920, 1080
EAST, WEST = 'east', 'west'

# Coordinates in each renderer's own local metres, evaluated at shutter centre.
ANCHORS = {
    EAST: {
        'liberty': (1.29, -6.63, 95.96),
        'spire': (2649.8, 2636., 544.88),
        'spire_roof': (2649.8, 2636., 414.),
        'window': (2432.10, 2589.05, 130.24),
        'shore': (2250., 2620., .5),
    },
    WEST: {
        'tower': (110., -8., 161.72),
        'tower_mid': (110., -8., 86.0),
        'tower_foot': (110., -8., 29.),
        'balloon': (72.2, -129., 40.),
        'wheel': (472., 568., 80.6),
        'dome': (1014.3, 958.4, 35.5),
    },
}


def ease(a, lo, hi):
    q = min(1., max(0., (a-lo)/(hi-lo)))
    return q * q * (3.-2.*q)


def lens(x, y, z, h, p, r, f, city):
    # The two native renderers store roll with opposite signs. The Strip
    # works in a local frame to keep millimetre detail around the lake.
    a, b, c = np.deg2rad([h, p, r if city == EAST else -r])
    right = np.array([np.cos(a), -np.sin(a), 0.])
    look = np.array([np.sin(a)*np.cos(b), np.cos(a)*np.cos(b), -np.sin(b)])
    up = np.cross(right, look)
    origin = np.array([x, y, z], dtype='f8')
    if city == WEST:
        origin -= np.array([5900., -3600., -80.])
    return np.r_[origin, right*np.cos(c)+up*np.sin(c), up*np.cos(c)-right*np.sin(c),
                 look, np.tan(np.deg2rad(.5*f))]


class Track:
    def __init__(self, camera):
        a = {EAST: {}, WEST: {}}
        labels = {'Liberty and Hudson': EAST, 'Boulevard and lake': WEST}
        keys = ('east_m', 'north_m', 'elevation_m', 'azimuth_deg', 'tilt_deg',
                'roll_deg', 'horizontal_fov_deg')
        with Path(camera).open(newline='') as h:
            for row in csv.DictReader(h):
                city, i = labels[row['subject']], int(row['frame'])
                values = [float(row[k]) for k in keys]
                if i in a[city] or not np.isfinite(values).all() or not 0. < values[-1] < 180.:
                    raise ValueError(f'Invalid camera {city} at {i}')
                a[city][i] = lens(*values, city)
        for city, lo, hi in [(EAST, 1296, 1724), (WEST, 1660, 2004)]:
            if sorted(a[city]) != list(range(lo, hi)):
                raise ValueError('Incomplete city camera table')
        self.a = a

    def at(self, city, i, delta=0.):
        if not delta:
            return self.a[city][i]
        # Four-sample interpolation continues smoothly at the record edges.
        start = max(min(self.a[city]), min(i-1, max(self.a[city])-3))
        d = delta + i - start
        weights = (-(d-1)*(d-2)*(d-3)/6., d*(d-2)*(d-3)/2.,
                   -d*(d-1)*(d-3)/2., d*(d-1)*(d-2)/6.)
        return sum(w*self.a[city][start+j] for j, w in enumerate(weights))

    @staticmethod
    def project(c, world):
        v = (np.array(world)-c[:3]) @ c[3:12].reshape(3, 3).T
        if v[-1] < .1:
            return None
        q = [960., 540.] + (np.array([960., -960.])/c[12])*v[:2]/v[-1]
        return np.round(q, 4).tolist()

    def anchors(self, i):
        names = {}
        for city, targets in ANCHORS.items():
            if i not in self.a[city]:
                continue
            c = self.at(city, i)
            for k, xyz in targets.items():
                q = self.project(c, xyz)
                if q is not None and -1800 < q[0] < 3700 and -1500 < q[1] < 2500:
                    names[k] = q
        return names


def native(lib):
    obj = C.CDLL(str(Path(lib).resolve()))
    I, P, F = C.c_int, C.c_void_p, C.c_float
    for name, args, out in [('new_grid', [I, I], P), ('free_grid', [P], None),
                            ('clear_grid', [P], None), ('draw', [P, I, P, I, P, I, P, F, F], None),
                            ('read_grid', [P, I, I, P], None)]:
        fn = getattr(obj, name)
        fn.argtypes = args
        fn.restype = out
    return obj


def sample(j, passes):
    """Pair the near and far shutter halves with complementary offsets."""
    dx = ((j*5+2) % passes+.5)/passes - .5
    dy = ((j*(3 if passes % 3 else 7)+1) % passes+.5)/passes - .5
    if passes == 4:
        dx, dy = ((-1, 3), (3, 1), (-3, -1), (1, -3))[j]
        dx *= .125
        dy *= .125
    elif passes == 8:
        dx = ((3, 6, 1, 5, 2, 7, 0, 4)[j]-3.5)*.125
        dy = ((4, 0, 2, 7, 6, 5, 3, 1)[j]-3.5)*.125
    return (j+.5)/passes-.5, dx, dy


class Stage:
    def __init__(self, root, camera, lib, scale=1):
        if scale not in (1, 2, 3, 4):
            raise ValueError('Expected scale 1 to 4')
        self.root = Path(root)
        self.track = Track(camera)
        self.lib = native(lib)
        self.scale = scale
        self.grid = self.lib.new_grid(W*scale, H*scale)

    def close(self):
        self.lib.free_grid(self.grid)
        self.grid = None
        self.mesh.cache_clear()

    @functools.lru_cache(maxsize=21)
    def mesh(self, name):
        with np.load(self.root / (name+'.npz')) as d:
            v = np.ascontiguousarray(d['v'], dtype='f4')
            f = np.ascontiguousarray(d['f'], dtype='i4')
            if f.ndim != 2 or f.shape[1] != 3 or v.ndim != 2 or v.shape[1] != 3:
                raise ValueError(name)
            if f.min() < 0 or f.max() >= len(v) or not np.isfinite(v).all():
                raise ValueError(name)
            return v, f, d.get('motion')

    def draw(self, i, city, passes=4, *, ridge_only=False):
        if self.grid is None:
            raise RuntimeError('Closed city stage')
        t = i / 24
        if city == EAST:
            models = {'shore': 1, 'bank': 1, 'walls': 2, 'ferry': 3}
            if i < 1507:
                models.update(liberty=4, island=2)
            if i >= 1492:
                models.update(spire=5, window=6)
            shutter = (.34 + .06*ease(t, 61, 62.5) + .07*ease(t, 66.7, 69)
                       - .12*ease(t, 62.10, 64.) - .065*ease(t, 66.4, 68.9))
        elif city == WEST:
            models = {'hotels': 1, 'tower': 2, 'wheel': 3, 'dome': 4, 'balloon': 5, 'lake': 6}
            if ridge_only:
                models = {'ridge': 1}
            shutter = .47 + .071*ease(t, 79., 82.)
        else:
            raise ValueError(city)
        n = max(models.values())
        num = self.scale*self.scale*passes
        if not 0 < num <= 255:
            raise ValueError('Expected between 1 and 255 samples per pixel')
        layers = np.zeros((n, H, W), 'u1')
        for j in range(passes):
            phase, dx, dy = sample(j, passes)
            c = self.track.at(city, i, phase*shutter)
            self.lib.clear_grid(self.grid)
            for model, idx in models.items():
                v, f, m = self.mesh(model)
                if m is not None:
                    v = np.ascontiguousarray(v+m*(t+phase*shutter/24.-66.), dtype='f4')
                self.lib.draw(self.grid, idx, c.ctypes.data, len(v), v.ctypes.data,
                              len(f), f.ctypes.data, dx, dy)
            self.lib.read_grid(self.grid, self.scale, n, layers.ctypes.data)
        lut = np.minimum(255, np.rint(np.arange(256)*255./num)).astype('u1')

        def sumx(seq):
            first = layers[seq[0]-1].copy()
            for k in seq[1:]:
                if k <= n:
                    first += layers[k-1]
            return cv2.LUT(first, lut)

        if city == WEST:
            if ridge_only:
                return fill(sumx((1,)))
            return dict(metro=fill(sumx((1,))), tower=sumx((2,)), wheel=sumx((3,)),
                        dome=sumx((4,)), balloon=sumx((5,)), lake=sumx((6,)))
        ret = {'city': fill(sumx((1, 2, 3))), 'river': sumx(tuple(range(1, n+1)))}
        if i < 1507:
            ret['liberty'] = sumx((4,))
        if i >= 1492:
            ret.update(spire=sumx((5,)), window=sumx((6,)))
        return ret


def fill(mask):
    # Opaque ground continues down from the first roof cap in each column.
    # Preserve openings in the antennas, observation wheel and tower lattice.
    cut = mask > 127
    first = cut.argmax(0)
    first[~cut.any(0)] = H
    y = np.arange(H, dtype='i4').reshape(-1, 1)
    mask[y > first[None, :]] = 255
    return mask
