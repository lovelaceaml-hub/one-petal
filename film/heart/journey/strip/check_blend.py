"""Compare the saved Blender camera with the film lens at every frame."""
from pathlib import Path
import bpy
import numpy as np


def check():
    scene = bpy.context.scene
    camera = scene.camera
    lens = np.load(Path(bpy.data.filepath).parent / 'camera.npy')
    if len(lens) != scene.frame_end - scene.frame_start + 1:
        raise ValueError('Camera range differs from film range')
    maxima = []
    for frame, row in enumerate(lens, scene.frame_start):
        scene.frame_set(frame)
        matrix = np.asarray(camera.matrix_world)
        position = matrix[:3, 3]
        axes = matrix[:3, :3].T.copy()
        axes[-1] *= -1
        scale = camera.data.sensor_width / (2 * camera.data.lens)
        maxima.append((np.abs(position - row[:3]).max(),
                       np.abs(axes - row[3:12].reshape(3, 3)).max(),
                       abs(float(scale) - row[12])))
    maximum = np.max(maxima, axis=0)
    print('Maximum absolute errors for survey position, axes and lens', maximum)
    if not np.all(maximum < np.asarray([.0001, .00001, .00001])):
        raise ValueError('Saved camera does not match the film lens')


if __name__ == '__main__':
    check()
