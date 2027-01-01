"""A setting sun aimed through the moving harbour camera. BGR 16-bit at 24 fps."""

from pathlib import Path

import numpy as np

from heart.harbor.nautical import lens
from heart.invitation import matte
from heart.measures import axes
from recut.look import smooth


def sun(t):
    """Project direction and horizon separately, including the bank of the lens."""
    _, _, _, yaw, tilt, roll, field = lens(t)
    rotation = axes(yaw, tilt, roll)
    f = 960 / np.tan(np.deg2rad(field / 2))
    azimuth = np.deg2rad(-48.4 - 2.8 * smooth(t, 50.45, 60.8))
    elevation = np.deg2rad(3.46 - 5.82 * smooth(t, 51.5, 61.24))

    def project(h):
        u, v, z = rotation @ (np.sin(azimuth)*np.cos(h), np.cos(azimuth)*np.cos(h), np.sin(h))
        return np.array([960., 540.]) + np.array([u, -v]) * (f / -z)

    sx, sy = project(elevation)
    hx, hy = project(0.)
    radius = np.linalg.norm(project(elevation + .0174) - (sx, sy))
    return sx, sy, hx, hy, np.tan(np.deg2rad(roll)), radius


def sunset(frame, i, masks):
    """Preserve wave detail, reflected light and the petal's own silhouette."""
    t = i / 24
    mix = smooth(t, 51.05, 53.5) * (1 - smooth(t, 57.55, 59.12))
    if not mix:
        return frame
    sx, sy, hx, hy, bank, radius = sun(t)
    # Evaluate a compact lens response near the source. Fade the edges
    # analytically so the crop never cuts a moving glow.
    left, right = max(0, int(hx)-730), min(1920, int(hx)+730)
    top, bottom = max(0, int(hy)-650), min(1080, int(hy)+570)
    region = np.s_[top:bottom, left:right]
    raw = frame[region].astype('f') / 65535
    y, x = np.ogrid[top:bottom, left:right]
    x = x.astype('f') + .5
    y = y.astype('f') + .5
    dx = x - np.float32(sx)
    dy = y - np.float32(sy)
    sky = np.float32(hy) + (x - np.float32(hx)) * np.float32(bank) - y
    horizon = np.clip(.50 + sky * .34, 0, 1)
    rho = np.hypot(dx, dy * np.float32(1.045 + .055 * smooth(t, 54, 57)))
    width = np.float32(radius)
    disc = np.clip(.5 + (width - rho) / 3.8, 0, 1)
    disc = (disc * disc * (3 - 2 * disc)) * horizon
    # Ease the clipped yellow glare toward amber. Let the brightest reflected
    # waves retain a narrow line of light below the limb.
    area = np.exp(-np.square(dx/312.) - np.square(dy/183.))
    fall = np.clip((690 - np.abs(dx)) / 145, 0, 1)
    fall = fall * fall * (3 - 2 * fall)
    # Only the smooth edge of this wide field can reach the crop.
    area *= fall
    bright = np.clip((raw[:, :, 1] - .32) * 1.6, 0, 1)
    dusk = np.float32(smooth(t, 52.8, 57.3))
    density = area * bright * (.66 + .34 * horizon) * (.80 + .20 * dusk)
    light = raw * (1 - density[..., None] * np.float32([.47, .21, .019]))
    # The residual aureole and thin rim approach the new disc continuously.
    bloom = np.exp(-np.square(rho / (width * 2.75)))
    rim = np.exp(-np.abs(rho - width) / 5.7)
    pulse = np.float32(1 - smooth(t, 56.6, 58.32))
    haze = (.32 * bloom + .16 * rim) * (.55 + .45 * horizon) * pulse
    light += (1 - light) * haze[..., None] * np.float32([.59, .96, 1.0])
    peak = np.float32([.93, .997, 1.]) - dusk * np.float32([.16, .008, 0.])
    horizon_tint = np.clip(1 - sky / (width * 1.4), 0, 1)
    source = peak - horizon_tint[..., None] * np.float32([.13, .045, .004])
    light += disc[..., None] * (source - light)
    x0, y0, alpha = matte(Path(masks), i, .91)
    size = alpha.shape[0]
    gate = np.ones(sky.shape, 'f')
    xa, xb = max(left, x0), min(right, x0+size)
    ya, yb = max(top, y0), min(bottom, y0+size)
    if xb > xa and yb > ya:
        gate[ya-top:yb-top, xa-left:xb-left] -= alpha[ya-y0:yb-y0, xa-x0:xb-x0]
    out = frame.copy()
    out[region] = np.uint16(np.clip((raw + (light-raw)*(gate*mix)[..., None])*65535 + .5, 0, 65535))
    return out

REELS = ((1200, 1296), (1296, 1368), (1368, 1536))


def render(source, masks, folder, first, threads=1):
    """Write one independent reel and fail on any missing petal coverage."""
    from recut import deliver
    from recut.picture import Reader, writer
    end = dict(REELS)[first]
    destination = folder / f'{first}-{end}.mp4'
    if destination.exists() or threads < 1:
        raise ValueError('Use a new output and one or more threads')
    reader = Reader(source)
    try:
        with writer(destination, end-first, threads) as pipe:
            for i in range(first, end):
                image = sunset(reader(i), i, masks)
                pipe.write(np.ascontiguousarray(image))
                if i % 24 == 0:
                    print(i, end-1, flush=True)
        deliver.check(destination, end-first, silent=True)
    finally:
        reader.close()


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'masks', 'folder'):
        cli.add_argument(name, type=Path)
    cli.add_argument('first', type=int, choices=dict(REELS))
    cli.add_argument('--threads', type=int, default=1)
    render(**vars(cli.parse_args()))
