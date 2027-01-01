"""Reconstruct the outer portions of the flight with the original Blender rig.

Run under Blender Python with film/bloom then film on PYTHONPATH. The earlier
camera used integer exposures through 308, then a retimed flight. We follow
the model at that subframe, with the original shutter and optical centre.
"""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import time

import bpy
import bloom
import flight
import numpy as np
import ptex
from recut import timing
from scipy.ndimage import gaussian_filter
from scipy.stats import qmc
import spec

from opening.bake import lens_api, Lens
from travel import add


WIDTH, HEIGHT = 1920, 1080
SUBDIVISIONS = 192
FRAMES = [*range(270,680), *range(2135,2251)]


def clock(i):
    if i < 309:
        return float(i)
    return timing.source(i if i<680 else i-720)


def place(frame):
    t = frame / 24.
    hf = float(spec.hfov(min(t, 44.6)))
    angle, sx, sy = flight.lens(t,hf)
    focal = 960./np.tan(np.deg2rad(angle)*.5)
    if t < flight.RISE[1]:
        p,r,u,f,angle = bloom.lens(frame)
        centre,q = flight.world(t,(p,r,u,f,angle))
        axes = np.stack((r,u,-f))
        eye, turn = axes @ (centre-p), axes @ q
    else:
        eye, turn = flight.view(t,hf), np.asarray(flight.orient(t).to_matrix())
    return eye * 1000, turn, focal, sx, sy


@lru_cache(8)
def vertex(frame):
    eye,turn,*_ = place(frame)
    return flight.body(frame/24.,SUBDIVISIONS) @ turn.T + eye


def samples(frame, n, x, y, shift):
    """Shutter is half a source frame, aperture width in millimetres."""
    t = frame/24.
    eye, _, focal, sx, sy = place(frame)
    focus = -eye[2]
    aperture = 1.6+1.2*float(spec.smooth(t,11.5,12.4))
    if frame < 282:
        k = float(spec.smooth(t,flight.T0,flight.RISE[1]))
        aperture = (1.-k)*min(bloom.pose(t)[6]*1000.,3.5)+k*aperture
    rays = qmc.Sobol(5,seed=1832,scramble=True).random_base2(int(np.log2(n))+2)
    if len(rays)!=4*n:
        raise ValueError('Use power of two sample count')
    a = np.vstack(([.5,.5,.5,0.,0.],rays))
    cat = np.zeros((len(a),15),'f4')
    cat[:,0] = .5*aperture*np.sqrt(a[:,3])*np.cos(2*np.pi*a[:,4])
    cat[:,1] = .5*aperture*np.sqrt(a[:,3])*np.sin(2*np.pi*a[:,4])
    cat[:,3] = focus/focal
    cat[:,7] = -focus/focal
    cat[:,9] = (x-960.-sx*WIDTH-shift)*focus/focal-cat[:,0]
    cat[:,10] = (540.+sy*HEIGHT-y+shift)*focus/focal-cat[:,1]
    cat[:,11] = -focus
    cat[:,12] = a[:,0]
    cat[:,13:] = a[:,1:3]-.5
    return cat


def cast(i,api,count):
    f = clock(i)
    centre = vertex(f)
    if i<=308:
        left = .75*centre+.25*vertex(f-1)
        right = .75*centre+.25*vertex(f+1)
    else:
        left, right = vertex(f-.25), vertex(f+.25)
    vertices = np.stack((left,centre,right))
    _,_,focal,sx,sy = place(f)
    px = vertices[:,:,0]/-vertices[:,:,2]*focal+960.+sx*WIDTH
    py = -vertices[:,:,1]/-vertices[:,:,2]*focal+540.+sy*HEIGHT
    x,y = int(px.min())-25, int(py.min())-25
    w,h = int(np.ceil((px.max()-x+25)/4))*4, int(np.ceil((py.max()-y+25)/4))*4
    lens = Lens(api)
    try:
        lens.mesh(vertices,flight.forms(SUBDIVISIONS)[0]['F'])
        lens.commit()
        # Original full-picture recut uses cv2.warpAffine on cropped petal
        # images. The adjustment is zero on the pre-recut opening.
        shift = 0. if i<=308 else .12
        q = samples(f,count,x,y,shift)
        matte = np.empty((h,w),'u1')
        lens.api.expose(lens.s,q.ctypes.data,count,w,h,4 if i<311 else 2,
                        6 if i<311 else 5,1,matte.ctypes.data)
    finally:
        lens.close()
    if not np.any(matte):
        raise ValueError(('Lost foreground',i))
    if np.any(matte[[0,-1],:]) or np.any(matte[:,[0,-1]]):
        raise ValueError(('Crop too small',i))
    alpha = gaussian_filter(matte.astype('f4'),.67)
    return x,y,np.uint8(np.clip(np.rint(alpha),0,255))


def capture(cache,out,frames,count):
    ptex.CACHE = str(cache)
    if not (cache/'relief_00.png').is_file():
        raise FileNotFoundError('Missing original relief_00.png')
    api = lens_api()
    start = time.monotonic()
    with ZipFile(out,'x',compression=ZIP_DEFLATED) as result:
        for j,i in enumerate(frames):
            x,y,matte = cast(i,api,count)
            add(result,i,x,y,matte)
            if j%36 == 0:
                print(i,x,y,matte.shape,round(matte.sum()/255.),round(time.monotonic()-start,2),flush=True)
    with ZipFile(out) as z:
        if z.testzip() is not None or len(z.namelist()) != len(frames):
            raise ValueError('Incomplete exposure archive')
    with out.open('rb') as f:
        print('accepted', len(frames), out.stat().st_size,hashlib.file_digest(f,'sha256').hexdigest())


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--samples',type=int,default=64)
    p.add_argument('--frames',nargs='+',type=int,default=FRAMES)
    args=p.parse_args()
    capture(args.cache,args.output,args.frames,args.samples)
