"""Measure the light on the travelling petal from this revision's native frames.

The 48 by 27 angular samples are lighting data. The pictures stay full size.
The exact 1080p colour at every input pixel contributes in linear light. A single
worker reads one archive at a time. All petal workers use the same checked
table. No pictures, voice recordings or private paths enter the source tree.
"""
import collections
import functools
import io
import os
import pathlib
import sys
import tarfile
import tempfile

import kit
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from assemble import petal_flight as track, petal_light as light

spec = kit.spec
SIZE = '1920x1080'
WIDTH, HEIGHT = map(int, SIZE.split('x'))
CELL = HEIGHT // light.MH
assert WIDTH == CELL * light.MW and HEIGHT == CELL * light.MH
FIRST, LAST = 306, 1046
FRAMES = np.arange(FIRST, LAST + 1)
JOIN = {('bloom', 'world'), ('world', 'vegas')}


def ingredients():
    """Use exactly the same joins as the film. Ignore unused handles."""
    a, b = [(lo*spec.FPS, hi*spec.FPS) for left, right, lo, hi in spec.FADES
            if (left, right) in JOIN]
    enter = spec.smooth(FRAMES, *a)
    leave = spec.smooth(FRAMES, *b)
    return dict(bloom=1-enter, world=enter-leave, vegas=leave)


@functools.lru_cache(1)
def palette():
    """Invert the film curve once for every possible colour of a source PNG."""
    lut = np.empty((256, 256, 256, 3), np.float32)
    rgb = np.empty((256, 256, 3))
    rgb[..., 1], rgb[..., 2] = np.mgrid[:256, :256]/255
    for r in range(256):
        rgb[..., 0] = r/255
        lut[r] = light.unfilm(rgb)
    return lut


def irradiance(pixels):
    """40 by 40 native samples per cell. Work in strips to bound memory."""
    if pixels.shape != (HEIGHT, WIDTH, 3) or pixels.dtype != np.uint8:
        raise ValueError('Expected native RGB pixels')
    lut = palette()
    result = np.empty((light.MH, light.MW, 3), np.float32)
    for i, rows in enumerate(np.split(pixels, light.MH)):
        rgb = lut[rows[..., 0], rows[..., 1], rows[..., 2]]
        result[i] = rgb.reshape(CELL, light.MW, CELL, 3).mean(axis=(0, 2), dtype=np.float64)
    return result


def source(section, frames):
    """Yield only the newest completely stored member for each matching frame."""
    store = kit.frame_store(SIZE, 'final', section)
    have = kit.finished(store.list(), section, 'same')
    need = collections.defaultdict(set)
    for f in frames:
        if f not in have:
            raise ValueError('Missing matching native frame %s %d' % (section, f))
        need[have[f]].add(f)
    for name, wanted in need.items():
        with tempfile.TemporaryDirectory(dir=os.environ.get('RUNNER_TEMP')) as d:
            p = store.get(name, d)
            with tarfile.open(p, 'r:') as archive:
                for f in sorted(wanted):
                    member = archive.getmember('%05d.png' % f)
                    if not member.isfile() or not 0 < member.size <= 50_000_000:
                        raise ValueError('Invalid native frame %d' % f)
                    raw = io.BytesIO(archive.extractfile(member).read())
                    with Image.open(raw) as im:
                        if im.format != 'PNG' or im.size != (WIDTH, HEIGHT) or im.mode not in ('RGB', 'RGBA'):
                            raise ValueError('Incorrect native frame %d' % f)
                        im.verify()
                    with Image.open(raw) as im:
                        yield f, np.asarray(im.convert('RGB'))
        print('Metered %s %d to %d' % (section, min(wanted), max(wanted)), flush=True)


def original_axes(field, t):
    """The table's angles are in the unturned camera. The petal shader
    applies the actual turn once, when looking up the scene illumination."""
    h = np.tan(np.radians(float(spec.hfov(t)))/2)
    y, x = np.mgrid[:light.MH, :light.MW]
    x = (2*(x+.5)/light.MW-1)*h
    y = (2*(y+.5)/light.MH-1)*h*9/16
    rays = np.stack([x, y, np.ones_like(x)], -1) @ track.turned(track.state(t))
    u, v = rays[..., 0]/rays[..., 2], rays[..., 1]/rays[..., 2]
    return light._pick(field, .5+u/(2*h), .5+v*8/(9*h))


def maps():
    field = np.zeros((len(FRAMES), light.MH, light.MW, 3), np.float32)
    partial = {}
    seen = np.zeros(len(FRAMES))
    for section, weights in ingredients().items():
        for f, pixels in source(section, FRAMES[weights > 0]):
            i = f-FIRST
            k = weights[i]
            seen[i] += k
            if k < 1:
                # Only the overlap is held in memory, at most ten frames.
                # Match the compositor's gamma-aware dissolve before metering.
                z = (pixels.astype(np.float32)/255)**2.2*k
                if f not in partial:
                    partial[f] = z.astype(np.float32)
                    continue
                pixels = np.rint(255*np.maximum(partial.pop(f)+z, 0)**(1/2.2)).clip(0, 255).astype('u1')
            field[i] = original_axes(irradiance(pixels), f/spec.FPS)
    if partial or not np.allclose(seen, 1) or not np.all(np.isfinite(field)) or np.any(field.max((1, 2, 3)) <= 0):
        raise ValueError('Incomplete native light pass')
    return gaussian_filter1d(field, 1.5, axis=0, mode='nearest')


def table(field):
    # The scene's direct sun and tower occlusion are independent of its
    # reflected light. Use the tested directions and the filmed cloud timing.
    reference = np.load(os.path.join(kit.ROOT, 'film', 'assemble', 'petal_light.npy'), allow_pickle=False)
    if not np.array_equal(reference['frame'], np.arange(530, 818)):
        raise ValueError('Expected the wall to canyon light clock')
    result = reference[np.clip(FRAMES-530, 0, len(reference)-1)].copy()
    result['frame'] = FRAMES
    result['light'] = field
    early = FRAMES < 530
    result['cloud'][early] *= spec.smooth(FRAMES[early], 499, 530)
    result['sunc'][early] *= spec.smooth(FRAMES[early], 508, 530)[:, None]
    # The broad glow is measured on the western horizon, seen from the
    # camera. Nearby coloured signs still have their own lights in the scene.
    for i in np.where(FRAMES >= 805)[0]:
        f = FRAMES[i]
        row = result[i]
        band = field[i, 6:15].astype(float)
        weight = (band @ light.LUM)**1.55
        x = np.average(np.linspace(-1, 1, light.MW), weights=weight.sum(0)+1.e-6)
        colour = np.average(band.reshape(-1, 3), axis=0, weights=weight.ravel()+1.e-6)
        strength = float(np.clip(.22+1.55*(colour @ light.LUM), .24, .83))
        d = np.array([x*1.45, .3, -1.])
        k = float(spec.smooth(f, 805, 836))
        row['sun'] = spec.mix(row['sun'], d/np.linalg.norm(d), k)
        row['sun'] /= np.linalg.norm(row['sun'])
        row['ang'] = spec.mix(row['ang'], .61, k)
        row['sunc'] = spec.mix(row['sunc'], colour*strength/max(1.e-6, colour.max()), k)
        row['free'] = spec.mix(row['free'], 1., k)
        row['cloud'] *= 1-k
    if not all(np.isfinite(result[n]).all() for n in result.dtype.names):
        raise ValueError('Non-finite scene light')
    return result


def metered(store, name, root):
    """A retry must light every petal from the very same bytes. The key
    includes the cameras, the lighting code and the three background keys."""
    if name not in store.list():
        dest = root/name
        np.save(dest, table(maps()), allow_pickle=False)
        store.put(str(dest))
        return kit.sha(dest)
    dest = store.get(name, root)
    digest = kit.sha(dest)
    if not store.dir:
        expected = store.gh('api', store.files[name][2], '--jq', '.digest').strip()
        if expected != 'sha256:' + digest:
            raise ValueError('Saved native light checksum mismatch')
    data = np.load(dest, allow_pickle=False)
    if (data.dtype != light.ROW or not np.array_equal(data['frame'], FRAMES)
            or np.any(data['light'].max(axis=(1, 2, 3)) <= 0)
            or not all(np.isfinite(data[k]).all() for k in data.dtype.names)):
        raise ValueError('Incomplete native light table')
    print('Reusing the verified native light table from the matching scene test')
    return digest


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('make', 'get'):
        raise SystemExit('native_light.py make|get')
    if os.environ.get('NATIVE_REVIEW') != 'true':
        raise SystemExit('Native camera pass required')
    if os.environ.get('SIZE') != SIZE:
        raise SystemExit('Expected the selected 1080p review size')
    name = 'light-%s.npy' % kit.key('petal')
    root = pathlib.Path(os.environ['RUNNER_TEMP'])
    store = kit.Store(kit.DATA_TAG)
    if sys.argv[1] == 'make':
        digest = metered(store, name, root)
        with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
            stream.write('light_sha=%s\n' % digest)
    else:
        dest = store.get(name, root)
        if kit.sha(dest) != os.environ['LIGHT_SHA']:
            raise ValueError('Native light checksum mismatch')
        with open(os.environ['GITHUB_ENV'], 'a') as stream:
            stream.write('ONE_PETAL_LIGHT=%s\n' % dest)
    print('Native light pass checked for %d frames' % len(FRAMES))


if __name__ == '__main__':
    main()
