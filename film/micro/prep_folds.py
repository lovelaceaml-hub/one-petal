"""Writes folds.png once (gray 128 is the middle of the slope, the tiles stand one under the other): the wrinkles of the cuticle on twelve petal cells, grown and not drawn.
A stiff skin on a soft swelling cell buckles at one wavelength. The same equation (Swift and Hohenberg, with a pull along the cell that is strong at
its ends and weak in its middle) gives folds that run side by side, kink, fork, stop, and turn into a maze mid cell, as on real cherry petals.
Each tile is 72 x 36 micrometres, wraps at its edges, one cell in its middle, long axis along x. Values: -1 valley to 1 crest."""
import os, sys, numpy as np
from PIL import Image
from scipy.fft import rfft2, irfft2, rfftfreq, fftfreq
from scipy.ndimage import gaussian_filter as G, map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__)); LX, LY, NX, NY, PITCH, N = 72., 36., 768, 384, 1.06, 12
def noise(r, sx, sy, n=(NY, NX)): q = G(r.standard_normal(n).astype(np.float32), (sy * NY / LY, sx * NX / LX), mode='wrap'); return q / q.std()
def grow(seed, maze, tilt, fan, steps=520, dt=.35):
    r = np.random.default_rng(seed); x = (np.arange(NX) + .5) / NX * LX - LX / 2; y = (np.arange(NY) + .5) / NY * LY - LY / 2; X, Y = np.meshgrid(x, y)
    kx, ky = np.meshgrid(2 * np.pi * rfftfreq(NX, LX / NX), 2 * np.pi * fftfreq(NY, LY / NY)); k0 = 2 * np.pi / PITCH; K2 = (kx * kx + ky * ky) / k0 ** 2; W = 2 * np.pi / LX, 2 * np.pi / LY
    th = tilt + fan * np.sin(X * W[0]) * np.sin(Y * W[1]) + .16 * noise(r, 5., 3.) + .10 * noise(r, 1.6, 1.0)                      # the direction of the folds, turning a little from place to place
    mid = np.exp(-((X - r.uniform(-7, 7)) / r.uniform(9, 15)) ** 2 - ((Y - r.uniform(-2, 2)) / r.uniform(5, 8)) ** 2); a = np.clip(.50 + .12 * noise(r, 6, 3) - .9 * maze * mid, .0, .8)
    c, s = np.cos(th), np.sin(th); u = .25 * noise(r, .35, .16)
    ik = 1j * kx / k0, 1j * ky / k0
    for n in range(steps):
        # the cell first swells, then settles: the folds were made for a wider skin and must bend sideways
        if n in (0, steps // 2): q = 1 if n else .70; lin = .30 - (1 - K2 / q ** 2) ** 2 * (1 if n else 1.4); E = 1 / (1 - dt * np.maximum(lin, -40))
        U = rfft2(u, workers=2); ux, uy = irfft2(U * ik[0], (NY, NX), workers=2), irfft2(U * ik[1], (NY, NX), workers=2); f = (a if n < steps // 2 else a * .45) * (c * ux + s * uy); R = rfft2(.22 * u * u - u ** 3 + ((.03 if n < steps * .3 else .10 if n < steps * .55 else 0) * r.standard_normal(u.shape)), workers=2) + rfft2(f * c, workers=2) * ik[0] + rfft2(f * s, workers=2) * ik[1]
        u = irfft2((U + dt * R) * E, (NY, NX), workers=2).astype(np.float32)
    return u, X, Y, r, mid
def tile(i):
    r = np.random.default_rng(900 + i); u, X, Y, r2, mid = grow(40 + i, [.0, .53, .30, .55, .15, .56, .45, .05, .54, .35, .56, .2][i], r.uniform(-.22, .22), r.uniform(-.25, .25))
    # the kinks: a fold cannot shorten, so it bends to and fro every two or three micrometres
    k = .13 + .15 * mid; w = k * noise(r2, .60, .75) + .5 * k * noise(r2, .32, .40); v = .8 * k * noise(r2, .55, .7); u = map_coordinates(u, [(Y + w + LY / 2) * NY / LY - .5, (X + v + LX / 2) * NX / LX - .5], order=3, mode='grid-wrap'); return np.clip(u / np.percentile(np.abs(u), 97), -1.25, 1.25)
if __name__ == '__main__':
    T = np.stack([tile(i) for i in range(int(sys.argv[2]) if len(sys.argv) > 2 else N)]); Image.fromarray((np.round(T / 1.25 * 127) + 128).astype(np.uint8).reshape(-1, NX)).save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'folds.png'), optimize=True)
