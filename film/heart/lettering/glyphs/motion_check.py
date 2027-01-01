"""Project all 96 demonstration poses and check the two exchanges in Blender."""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
import json
import math
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np


def motion(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),use_scripts=False)
    scene = bpy.data.scenes['01   East to west']
    if (scene.frame_start,scene.frame_end,scene.render.fps)!=(1,96,24):
        raise ValueError('Unexpected study timing')
    words = {w['copy']:w for w in scene.objects if w.type=='EMPTY' and w.get('copy')}
    if set(words) != {'from the','EAST','to the','WEST'}:
        raise ValueError('Incomplete study')
    poses = {}
    overlap = []
    worst_roll = 0.
    whole = {a:[] for a in words}
    for i in range(1,97):
        scene.frame_set(i)
        camera = scene.camera
        right = camera.matrix_world.to_3x3() @ Vector((1.,0.,0.))
        roll = math.degrees(math.atan2(right.y,right.x))
        worst_roll = max(worst_roll,abs(roll))
        if abs(roll)>1:
            raise ValueError(f'Unintended roll at {i}')
        visible = set()
        positions = {}
        for word,parent in words.items():
            pts = [world_to_camera_view(scene,camera,gl.matrix_world @ Vector(corner))
                   for gl in parent.children for corner in gl.bound_box]
            x,y,z = np.array(pts).T
            if not np.isfinite(pts).all() or z.min()<camera.data.clip_start or z.max()>camera.data.clip_end:
                raise ValueError(f'Depth clipping at frame {i}')
            if x.max()>0. and x.min()<1. and y.max()>0. and y.min()<1.:
                visible.add(word)
            if x.min()>=0. and x.max()<=1. and y.min()>=0. and y.max()<=1.:
                whole[word].append(i)
            positions[word] = [round(float(a),5) for a in (x.min(),y.min(),x.max(),y.max())]
        if not visible.intersection({'EAST','WEST'}):
            raise ValueError('Lost both display lines')
        if {'EAST','WEST'}<=visible:
            overlap.append(i)
        poses[i] = positions
    if 27 not in whole['from the'] or 27 not in whole['EAST'] or 74 not in whole['to the'] or 74 not in whole['WEST']:
        raise ValueError('Clipped anchor pose')
    if len(overlap)<8:
        raise ValueError('Check overlap')
    return dict(frames=len(poses),maximum_roll_degrees=worst_roll,
                extents='Projected glyph bounding boxes. Depth checked at each corner. No visibility test for other geometry.',
                fully_framed={word:len(frames) for word,frames in whole.items()},
                both_major_extents_in_frame=overlap,
                primary_holds={str(i):poses[i] for i in (27,49,74)})


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('blend',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    details = motion(args.blend)
    with args.output.open('x',encoding='utf-8') as handle:
        json.dump(details,handle,indent=2)
        handle.write('\n')
    print(details['frames'],'poses.',len(details['both_major_extents_in_frame']),'shared frames.')
