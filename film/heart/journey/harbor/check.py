"""Verify harbor integration, motion samples and wall/CPU cost on demand."""
import argparse
from pathlib import Path
import resource
import time

import cv2
import numpy as np

from heart.journey.harbor import render
from heart.harbor import port
from heart.west import harbor


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('frames',nargs='*',default=['1462','1558','1643','1689'])
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--library',type=Path,default=render.DEFAULT/'harbor.so')
    cli.add_argument('--stage',type=Path,default=render.WORK/'stage')
    cli.add_argument('--garden',default='liberty/garden')
    cli.add_argument('--samples',type=int,default=3)
    cli.add_argument('--width',type=int,default=1920)
    cli.add_argument('--build',action='store_true')
    args = cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    harbor.check()
    lens = render.configure(stage=args.stage,library=args.library,garden=args.garden,
                            compile_lib=args.build)(1)
    try:
        for i in port.frame_list(args.frames):
            cpu,wall = time.process_time(),time.monotonic()
            image = lens.picture(i,args.width,args.samples)
            cpu,wall = time.process_time()-cpu,time.monotonic()-wall
            h,w,c = image.shape
            msamp = w*h*args.samples/1.e6
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
            print(f'frame={i} {w}x{h} spp={args.samples} CPU={cpu:.3f}s '
                  f'wall={wall:.3f}s CPU/Mray={cpu/msamp:.3f}s peak={peak:.1f}MiB',flush=True)
            assert (h,w,c)==(args.width*9//16,args.width,3+(i>=1660))
            if c==4:
                alpha = image[:,:,3]
                print('alpha',i,int(alpha.min()),round(float(alpha.mean()),4),int(alpha.max()),flush=True)
                if i>=1722:
                    assert alpha.min()==255
                if i==1660:
                    assert alpha.max()==0
                if not cv2.imwrite(str(args.out/f'{i:05d}_alpha.png'),alpha):
                    raise RuntimeError('Matte could not be saved')
            if not cv2.imwrite(str(args.out/f'{i:05d}.png'),image[:,:,:3][:,:,::-1]):
                raise RuntimeError('Review image could not be saved')
    finally:
        lens.close()


if __name__=='__main__':
    main()
