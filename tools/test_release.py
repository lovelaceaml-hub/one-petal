"""The blossom casts a shadow before the separate petal layer exists.
Run with the bloom packages installed, before building any scene data."""
from pathlib import Path
import sys
import numpy as np

film = Path(__file__).resolve().parents[1] / 'film'
sys.path[:0] = [str(film / 'bloom'), str(film)]
import bloom, flight, near, spec


def check():
    first = int(flight.STIR * spec.FPS) - 1
    assert flight.track.place(first / spec.FPS) is None
    # Also check times inside the shutter and the first fully free pose.
    for f in np.arange(first, 307, .25):
        t = f / spec.FPS
        cam = bloom.lens(f)
        a, M = flight.world(t, cam)
        assert np.isfinite(a).all() and np.isfinite(M).all()
        p, right, up, front, hf = cam
        axes = np.stack([right, up, -front], axis=1)
        assert np.allclose(M, axes @ np.array(flight.orient(t).to_matrix()))
        if t < flight.T0:
            assert np.array_equal(a, np.zeros(3))
        if t <= flight.RISE[0]:
            # The petal slides along the flower, independent of the lens.
            other, _ = flight.world(t, (p + front, *cam[1:]))
            assert np.array_equal(a, other)
        if t >= flight.T0:
            # The old projection exists from release on and must not change.
            tip = np.cos(flight.TIP) * near.RT + np.sin(flight.TIP) * near.UP
            held = (tip * .0056 + near.NN * .0011) * spec.smooth(t, *flight.SLIDE)
            free = p + axes @ flight.view(t, hf)
            k = spec.smooth(t, *flight.RISE)
            assert np.allclose(a, held * (1 - k) + free * k, rtol=0, atol=1e-10)
    print('Checked the attached shadow, slide, release and free flight.')


if __name__ == '__main__':
    check()
