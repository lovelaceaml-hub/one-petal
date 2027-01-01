"""Render the second entrance camera in the original Blender set."""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

hd = Path(__file__).resolve().parents[2] / 'vegas' / 'hd'
sys.path[:0] = [str(hd), str(hd.parent), str(hd.parent.parent)]
import bpy
import front
import mats
import OpenEXR
import scene as S
import shot
from geo import EX, EY

cv2.setNumThreads(1)


def stage(threads):
    print('Compiling entrance', flush=True)
    S.LAMPS.clear()
    orig = front.frame

    def clear(m, x0, x1, z0, z1, y, bars=(), *args, **kw):
        if x0 < -1.7 and x1 < 1.9 and z1 > 2.3 and len(bars) == 3 and abs(bars[1]) < 0.01:
            bars = [bars[0], bars[2]]
        return orig(m, x0, x1, z0, z1, y, bars, *args, **kw)

    front.frame = clear
    par = S.reset(threads)
    S.world()
    S.camera()
    par['moving'] = True
    mt = mats.make(bpy, par)
    S.more_mats(mt, par)
    try:
        col, _mesh, _inf = S.church(mt, par)
    finally:
        front.frame = orig
    # A wide matte ground bounce outside the lower edge of the frame.
    z = S.M('court', 'court')
    z.rbox(-26.0, 26.0, -42.0, -0.24, -0.05, 0.015, r=0.0)
    t = mats.T(bpy, 'court')
    m = t.out(t.bsdf((0.069, 0.073, 0.084), 0.85))
    mt['court'] = m
    z.mat = 'court'
    S.put({'court': z}, mt, col)
    S.quiet()
    tm = 49.50
    S.night(0.0)
    S.light(shot.amb(tm), shot.warm(tm), shot.street(tm), shot.pools(tm), 0.0)
    print('Built', len(bpy.data.objects), 'objects', flush=True)


def render(file):
    # These intrinsics are shared with close.py. The metered depth zero is 15.5 m.
    name = 'negative'
    w, spp, view, center, d, xx, eye = 2784, 17, 7.54, 2.145, 15.50, -0.28, 0.1
    # Frontal camera, entrance front coordinates track all other frames.
    h = w * 9 // 16
    c = {
        'pos': np.array([EX + xx, EY - d, eye]),
        'h': 360.0,
        'p': 0.0,
        'r': 0.0,
        's': (center - eye) / (view * h / w),
        'sx': -xx / view,
        'hfov': np.degrees(2 * np.arctan(0.5 * view / d)),
    }
    S.pose(c, w, h, None)
    S.cy.adaptive_min_samples = min(10, spp)
    S.cy.adaptive_threshold = 0.012
    S.cy.use_denoising = False
    S.cy.max_bounces = 5
    S.cy.diffuse_bounces = 2
    S.cy.glossy_bounces = 3
    S.sc.view_layers[0].use_pass_z = True
    r = S.sc.render
    r.image_settings.exr_codec = 'ZIP'
    S.cy.samples = spp
    S.cy.seed = 253
    r.resolution_x = w
    r.resolution_y = h
    r.resolution_percentage = 100
    r.use_motion_blur = False
    r.filepath = str(file / (name + '.exr'))
    print('Starting', w, h, spp, flush=True)
    bpy.ops.render.render(write_still=True)
    x = S.rdexr(r.filepath)
    rgb = S.denoise(x, 3)
    img = S.film(S.glare(rgb, w))
    rgb16 = np.uint16(np.clip(img[..., ::-1], 0, 1) * 65535 + 0.5)
    src = OpenEXR.File(r.filepath, separate_channels=True)
    z = next(
        c.pixels
        for part in src.parts
        for k, c in part.channels.items()
        if k.endswith('.Depth.Z') and 'Denoising' not in k
    )
    metric = np.uint16(np.clip((z - 14.5) * 10000 + 0.5, 0, 65535))
    for stem, plane in [('negative', rgb16), ('depth', metric)]:
        if not cv2.imwrite(str(file / (stem + '.png')), plane):
            raise OSError(f'Cannot save {stem}')
    print('Read', x.shape, 'complete', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path)
    cli.add_argument('--threads', type=int, default=3)
    args = cli.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    if any((args.folder / n).exists() for n in ('negative.exr', 'negative.png', 'depth.png')):
        raise FileExistsError('Use an empty directory for a new Cycles render.')
    stage(args.threads)
    render(args.folder)
