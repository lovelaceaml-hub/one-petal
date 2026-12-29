"""Fast motion review of the new 3D meshes against the original Cycles depth.

For staging only. The film uses expose.py with the full Cycles set, motion
blur, shadows, interreflection and the West fixed-aperture finishing pass.
"""
import argparse
from pathlib import Path
import subprocess
from unittest.mock import patch

import cv2
import numpy as np

from heart import entrance
from heart.sunrise import HOME, arrivals
from heart.sunrise.lens import camera, film
from .performance import directed


def rehearsal(folder, start, stop, width):
    from heart.sunrise.set import VIEW, SUN
    depth = np.load(HOME/'originalGrounds.depth.npy', mmap_mode='r')
    with directed(), patch.object(entrance, 'CAMERA', VIEW), \
            patch.object(entrance, 'SUN', SUN), \
            patch.object(entrance, 'depth_pass', lambda _: depth), \
            patch.object(entrance.walking, 'geometry', arrivals.pose):
        stage = entrance.Scene(key='originalGrounds',folder=HOME)
        size = (width,width*9//16)
        stage.base = cv2.resize(stage.base,size,interpolation=cv2.INTER_AREA)
        stage.depth = cv2.resize(stage.depth,size,interpolation=cv2.INTER_NEAREST_EXACT)
        stage.camera[5,0] *= width/stage.w
        stage.w,stage.h = size
        for i in range(start,stop):
            rgb = stage.actors(i/24.-147.,ss=2)
            left,top,zoom = camera(i/24.)
            k = stage.w/(1920*zoom)
            m = np.array([[k,0,stage.w*left+(k-1)*.5],
                          [0,k,stage.h*top+(k-1)*.5+420*k]])
            view = cv2.warpAffine(rgb,m,(1920,660),
                                  flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR)
            picture = np.uint8(film(view)//257)
            if i in (3587,3609,3633,3654,3687):
                cv2.imwrite(str(folder/('acting-%d.png'%i)),picture)
            yield picture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--start',type=int,default=3564)
    parser.add_argument('--stop',type=int,default=3710)
    parser.add_argument('--width',type=int,default=1920)
    opt = parser.parse_args()
    if not 3535<=opt.start<opt.stop<=3888 or opt.width<640 or opt.width%16:
        parser.error('Choose an in-shot range and a width divisible by sixteen')
    opt.folder.mkdir(parents=True,exist_ok=True)
    movie = opt.folder/'Acting study.mp4'
    if movie.exists():
        raise FileExistsError(movie.name)
    cmd = ['ffmpeg','-n','-v','error','-nostdin','-threads','1','-f','rawvideo',
           '-s','1920x660','-pix_fmt','bgr24','-framerate','24','-i','pipe:0',
           '-filter_threads','1','-c:v','libx264','-preset','veryfast','-threads','1',
           '-crf','13','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for frame in rehearsal(opt.folder,opt.start,opt.stop,opt.width):
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Study encoding failed')


if __name__ == '__main__':
    main()
