"""Build and render twelve original, spatially distinct galaxies for remote clusters."""

import argparse
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler

from galaxies import bulge, galaxy, render, setup

SHAPES = ["spiral"] * 4 + ["irregular"] * 4 + ["elliptical"] * 2 + ["dwarf"] * 2
TILTS = [0.15, 0.61, 0.94, 1.25, 0.46, 0.22, 0.86, 0.13, 0.40, 0.80, 0.12, 0.42]


def model(scene, i):
    kind, tilt = SHAPES[i], TILTS[i]
    root, parts = galaxy(scene, 31 + i * 5, kind, "%s %02d" % (kind, i), transform=np.eye(3))
    root.rotation_euler = Euler((tilt, 0.03, (i * 0.31) % 6.25))
    if kind == "dwarf":
        root.scale = (1.02, 0.67, 0.58)
    if kind == "spiral":
        bulge(parts, root)
    return root, parts


def atlas(directory, threads=4, gallery=False):
    directory.mkdir(exist_ok=True, parents=True)
    scene = setup(samples=5)
    scene.name = "One Petal • Galaxy collection"
    scene.render.threads = threads
    scene.camera.animation_data_clear()
    scene.camera.location = (0.0, 0.0, 40.0)
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 38
    scene.render.resolution_x = scene.render.resolution_y = 512
    for i in range(len(SHAPES)):
        layer = directory / ("group%02d.exr" % i)
        if not gallery and layer.exists():
            continue
        root, parts = model(scene, i)
        if gallery:
            root.location = ((i % 4 - 1.5) * 38, (1 - i // 4) * 38, 0.0)
        else:
            render(scene, 1560, layer)
            parts.hide_render = True
    if gallery:
        scene.camera.data.ortho_scale = 152
        scene.render.resolution_x, scene.render.resolution_y = 1440, 1080
        scene.frame_start = scene.frame_end = 1560
        scene.frame_set(1560)
        scene.render.filepath = "//Frames/"
        scene["About"] = "The twelve original models used to populate distant clusters in One Petal."
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.overlay.show_overlays = False
        out = directory / "Distant galaxies.blend"
        if out.exists():
            raise FileExistsError(out)
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, check_existing=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("threads", type=int, nargs="?", default=4)
    p.add_argument("--gallery", action="store_true", help="Save an editable 4 by 3 array of the actual 3D models")
    a = p.parse_args()
    atlas(a.directory, a.threads, a.gallery)
