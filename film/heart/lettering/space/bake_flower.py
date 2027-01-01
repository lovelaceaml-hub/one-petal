"""Optional clean alpha bake, using the archived flower and the two cameras."""
from argparse import ArgumentParser
import ctypes as C
from io import BytesIO
from pathlib import Path
import time
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

import cv2
import numpy as np

from heart.fall import flight, render, bake
from recut.timing import source
from space import W, H, FLOWER_START, FLOWER_STOP


def model(archive):
    # The private archive remains in place. Only geometry, the pose, and
    # bending weights are needed to reconstruct the alpha channel.
    with ZipFile(archive) as z:
        with np.load(BytesIO(z.read('fall/model.npz'))) as m:
            xyz, mat = m['xyz'], m['mat']
            faces = np.ascontiguousarray(m['f'], 'i4')
        with np.load(BytesIO(z.read('fall/pose.npz'))) as p:
            pose = (p['M'], p['L'], p['C'])
    flight.support.cache_clear()
    flight.basis.cache_clear()
    # Prime the camera cache without expanding the archive on disk.
    with patch.object(flight.np, 'load', return_value={'xyz': xyz, 'mat': mat}):
        flight.support()
    with patch.object(flight, 'seed', return_value=pose):
        flight.basis()
    v = np.zeros((len(xyz), 18), 'f4')
    v[:, :3] = xyz
    v.view('i4')[:, 17] = mat
    petals = (mat < 5) | (mat >= 24)
    v[petals, 16] = bake.smooth(np.hypot(*xyz[petals,:2].T), 3.8, 15.)
    fine = np.isin(mat, [10,11,12,13,14])
    v[fine, 16] = bake.smooth(xyz[fine,2], .5, 5.)
    return v, faces


def api():
    lib = C.CDLL(str(Path(__file__).with_name('flower.so')))
    I,P = C.c_int, C.c_void_p
    lib.create.argtypes = [P,I,P,I,I]
    lib.create.restype = P
    lib.drop.argtypes = [P]
    lib.silhouette.argtypes = [P,I,I,P,P]
    lib.aperture.argtypes = [P,I,I,P,P,I,P,P]
    lib.drop.restype = lib.silhouette.restype = lib.aperture.restype = None
    return lib


def camera(i):
    # The macro rig follows the same projected origin as the original
    # close-up. Match the earlier lens while gliding over the open petals.
    p = flight.profile(i/24.)
    if i < flight.FIRST:
        t = source(i-912.)/24.
        p['aperture'] = p['focus']*(.42*(1.-flight.smooth(t,71.2,72.05)) +
                                   .03*(1.-flight.smooth(t,71.9,73.4)) + .017)
    return p


def estimate(lib, obj, i, samples):
    p = camera(i)
    n = len(samples[0])
    times = samples[0,:,2].astype(float)
    poses = np.stack([flight.packed(camera(i+(s-.5)*.5)) for s in times])
    # A 2x sampling stride is sufficient for the initial silhouette since
    # the search band includes both sides of all boundaries and gaps.
    preview = np.empty((H//2,W//2),'u1')
    lib.silhouette(obj,W//2,H//2,poses[n//2].ctypes.data,preview.ctypes.data)
    out = cv2.resize(preview,(W,H),interpolation=cv2.INTER_NEAREST)
    radius = int(np.ceil(np.interp(i,[3440,3450,3468,3494,3527,3537,3555,3610],
                                    [76,40,24,15,8,8,14,8])))
    side = 2*radius+1
    edge = cv2.morphologyEx(out,cv2.MORPH_GRADIENT,np.ones((side,side),'u1'))
    lib.aperture(obj,W,H,poses.ctypes.data,samples.ctypes.data,n,edge.ctypes.data,out.ctypes.data)
    if i < flight.FIRST:
        # The previous shot is a soft, flow-retimed plate with a slight
        # optical bloom. Match its defocus and image sampling at the cut.
        sigma = float(np.interp(i,[3440,3457,3475,3500,3528],[4.2,3.1,2.1,1.25,.70]))
        out = cv2.GaussianBlur(out,(0,0),sigma)
    center = (p['x']*W, p['y']*H, 14.5*W/p['width'])
    return out, center, np.count_nonzero(edge)


def main():
    args = ArgumentParser(description=__doc__)
    args.add_argument('archive', type=Path)
    args.add_argument('--frames', type=int, nargs='+')
    args.add_argument('--output', type=Path, default=Path('flower.zip'))
    a = args.parse_args()
    t0 = time.monotonic()
    lib = api()
    v, faces = model(a.archive)
    obj = lib.create(v.ctypes.data,len(v),faces.ctypes.data,len(faces),1)
    try:
        print('Geometry ready in %.2f s'%(time.monotonic()-t0),flush=True)
        path = np.zeros((FLOWER_STOP-FLOWER_START,3),'<f4')
        frames = a.frames or range(FLOWER_START,FLOWER_STOP)
        pending = a.output.with_suffix('.part')
        if a.output.exists():
            raise FileExistsError(a.output.name)
        with ZipFile(pending,'w') as z:
            for i in frames:
                if not FLOWER_START <= i < FLOWER_STOP:
                    raise ValueError('Frame outside the close-up and early fall')
                n = 48 if i >= flight.FIRST else 16
                start = time.monotonic()
                out, center, exact = estimate(lib,obj,i,render.sampler(n))
                path[i-FLOWER_START] = center
                ok,png = cv2.imencode('.png',out,[cv2.IMWRITE_PNG_COMPRESSION,4])
                if not ok:
                    raise ValueError('Could not encode alpha')
                z.writestr(ZipInfo('%05d.png'%i),png.tobytes())
                print('%d %d spp  %6d edges  %5d bytes  %.2f s' %
                      (i,n,exact,len(png),time.monotonic()-start),flush=True)
            z.writestr(ZipInfo('path.f32'),path.tobytes())
        pending.rename(a.output)
    finally:
        lib.drop(obj)


if __name__ == '__main__':
    main()
