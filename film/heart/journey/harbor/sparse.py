"""Sample native-pitch 1080p rays across a frame without making a full plate.

For timing only. Tile boundaries are discontinuous, so measure the C++ pass
before applying optical diffusion or bloom. Never use this binary for film.
"""
from pathlib import Path
import argparse
import time

import numpy as np

from heart.journey.harbor import render
from heart.harbor import port


def build(stage,lib):
    """Sample the central 64 by 36 pixels of each of 4 by 4 regions."""
    original = render.source
    def stencil(**opts):
        text = original(**opts)
        for old,new in (
            ('F pix=c.width*2/width;', 'F pix=c.width*2/1920;'),
            ('x+.5f-width*.5f+jx','(x/64)*480+208+(x%64)+.5f-960+jx'),
            ('height*.5f-y-.5f-jy','540-((y/36)*270+117+(y%36))-.5f-jy')):
            if text.count(old)!=1:
                raise ValueError('Review projection hooks in bay.cpp')
            text = text.replace(old,new)
        return text
    render.source=stencil
    try:
        return render.configure(stage,lib,compile_lib=True)
    finally:
        render.source=original


def speed(frames,stage,out,samples):
    out.mkdir(parents=True,exist_ok=True)
    lens=build(stage,out/'timing_only.so')(1)
    try:
        for i in frames:
            # Match Hudson.linear motion. Time only the primary render.
            t=i/24.
            lens.v[:] = lens.home+lens.speed*(t-66.)
            lens.lib.moveBoat(lens.speed.ctypes.data,t)
            start=time.process_time()
            src=port.Lens.linear(lens,i,256,samples)
            cpu=time.process_time()-start
            assert np.isfinite(src).all()
            rays=256*144*samples
            print(f'frame={i} spp={samples} cpu={cpu:.3f} CPU/Mray={cpu*1.e6/rays:.3f} '
                  f'projected_full_cpu={cpu*1920*1080/(256*144):.1f}', flush=True)
    finally:
        lens.close()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('frames',nargs='+')
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--stage',type=Path,default=render.WORK/'stage')
    cli.add_argument('--samples',type=int,default=48)
    args=cli.parse_args()
    speed(port.frame_list(args.frames),args.stage,args.out,args.samples)
