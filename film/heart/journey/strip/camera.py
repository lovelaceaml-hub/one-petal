"""Leave the glass on the West lens, float across the lake and catch the old climb."""
import numpy as np
from scipy.interpolate import CubicSpline

from heart.boulevard import lens, verify
from heart.west import strip as west
from .base import root

# A short shoulder on the original camera protects the shutter at frame 1712.
START = 1712.5 / 24
END = 82.47
# Seconds, east, north, altitude in survey metres, azimuth, elevation, roll,
# then horizontal field of view in degrees. Fastest steering is over open water.
KEYS = np.array([
    (72.60, 5842.4, -3830.6,  60.1,  21.10, 16.49,  .31, 81.7),
    (73.95, 5846.8, -3825.2,  48.1,  18.60, 15.51,  .03, 82.6),
    (75.20, 5851.8, -3819.0,  36.3,  15.63, 14.24,  -.8, 85.0),
    (76.30, 5857.0, -3813.0,  25.1,  12.91, 13.01, -1.7, 87.6),
    (76.92, 5861.9, -3808.2,  18.7,  10.14, 12.14, -2.3, 88.7),
    (77.56, 5869.6, -3797.1,  11.9,   1.77, 11.11, -2.7, 87.0),
    (78.30, 5884.8, -3772.1,   6.8, -14.11, 10.02, -2.3, 81.8),
    (79.40, 5903.1, -3714.3,  -7.3, -38.84,  9.43, -1.9, 76.8),
    (79.86, 5911.8, -3686.1,  -9.8, -49.08,  9.55, -1.2, 75.6),
    (80.66, 5924.1, -3639.2,  -1.6, -61.30, 10.17,   .5, 75.1),
    (81.15, 5928.9, -3616.1,  14.0, -63.71, 10.98,  1.8, 74.8),
    (81.95, 5922.0, -3595.0,  90.0, -53.20, 11.96, 3.44, 72.0),
])
rows = np.vstack([np.r_[START, west.curve(START)], KEYS,
                  np.r_[END, west.curve(END)]])
crane = CubicSpline(rows[:, 0], rows[:, 1:],
                    bc_type=((1, west.curve(START, 1)), (1, west.curve(END, 1))))


def curve(t, nu=0):
    return (crane if START < t < END else west.curve)(t, nu)


def pose(t):
    return curve(t) if t < lens.meet else lens.zdelta(t)


def install():
    lens.cur, lens.pose = curve, pose


def export():
    """Put an editable frame-for-frame version of the shutter centre in Blender."""
    from heart.boulevard.geometry import ORIGIN
    install()
    verify.geometry()
    for t in [START, END]:
        for nu in (0, 1):
            np.testing.assert_allclose(west.curve(t, nu), crane(t, nu), atol=1e-6)
    samples = np.array([lens.camera(f / 24.) for f in range(lens.FIRST, lens.END)])
    samples[:, :3] -= ORIGIN
    root().mkdir(parents=True, exist_ok=True)
    np.save(root() / 'camera.npy', samples)


if __name__ == '__main__':
    export()
