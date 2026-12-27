"""Depth-aware camera reconstruction between native survey renders.

view(section, i) returns one mutable, contiguous 1920 by 1080 BGR picture.
The caller owns the transitions, petal, text, grade and film clock.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from bisect import bisect_left
from contextlib import suppress
import ctypes as ct
import os
import subprocess
import tempfile
import fcntl
import time

import cv2
import numpy as np

from heart.measures import camera
from heart.ranges import LIMITS, WORK, W, H

B = WORK.parent
CACHE = B / 'reproj'
CADENCE = {
    'wall': (*range(666,729,3), *range(729,753,2), *range(753,779,2), 778),
    'giza': (*range(756,798,2), *range(798,846,3), *range(846,894,3),
             *range(894,930,2), *range(930,955), *range(955,1006,2), 1006),
    'paris': tuple(sorted((*range(940,1179,2), *range(1079,1127,2)))),
}
NATIVE = {'wall':12., 'giza':12., 'paris':156.}
SHUTTER = {'wall':128., 'giza':128., 'paris':156.}
MAX_STROKE = 21.
COVERAGE = ('absent', 'both', 'one', 'additional', 'consensus',
            'spatial', 'edge', 'native')


def plate(section, i):
    directory = B/'source/layers/seine' if section=='paris' else WORK/'plates'/section
    return directory/('%05d.png'%i)


def depth(section, i):
    return WORK/section/('%05d.z'%i)


def bracket(section, i):
    """Use the actual camera schedule, including its short single-frame runs."""
    a, b = LIMITS[section]
    if not isinstance(i, (int, np.integer)) or not a<=i<b:
        raise ValueError('Frame outside '+section+' '+str((a, b)))
    seq = CADENCE[section]
    j = bisect_left(seq, i)
    if seq[j]==i or plate(section, i).is_file():
        return (int(i),)
    return seq[j-1:j+1]


def required(section, i, *, outer=False):
    """Needed inputs. Pass outer=True to include all optional occlusion views."""
    source = bracket(section, i)
    result = [plate(section, n) for n in source]
    if len(source)==2 or section!='paris':
        result += [depth(section, n) for n in sorted({i,*source})]
    if outer and len(source)==2:
        for n in _other(section, source, available=False):
            result.extend([plate(section,n),depth(section,n)])
    return tuple(result)


def _other(section, anchors, *, available=True):
    """Outer views are only consulted at occlusions."""
    a, b = anchors
    seq = CADENCE[section]
    j, k = bisect_left(seq, a)-1, bisect_left(seq, b+1)
    for p in (j,k):
        if not 0<=p<len(seq):continue
        n=seq[p]
        if not available or (plate(section,n).is_file() and depth(section,n).is_file()):
            yield n


@lru_cache(6)
def _png(p, stamp):
    a = cv2.imread(str(p), cv2.IMREAD_COLOR)
    if a is None or a.shape!=(H,W,3) or a.dtype!=np.uint8:
        raise ValueError('Invalid full-resolution picture '+p.name)
    return a


@lru_cache(8)
def _z(p, stamp):
    if p.stat().st_size!=W*H*2:raise ValueError('Incomplete depth '+p.name)
    return np.fromfile(p, '<u2').reshape(H,W)


def _read(p, loader):
    # The ray writer commits the completed file with an atomic rename.
    st=p.stat()
    return loader(p, (st.st_ino,st.st_size,st.st_mtime_ns))


@lru_cache(80)
def _pose(section, frame):
    point, rows, hfov = camera(section, frame/24.)
    basis = rows * np.array([[1.],[-1.],[-1.]])
    return point, basis, W*.5/np.tan(np.deg2rad(hfov*.5))


def transfer(section, a, b):
    """Homogeneous transfer of a pixel from camera a into b.

    Multiply by (x - cx, y - cy, 1, 1/Z). The first two rows already
    include the receiving lens. Depth zero is reserved for an infinite ray.
    """
    x, p, f = _pose(section, a)
    y, q, g = _pose(section, b)
    change = (q@p.T)*np.array([1/f,1/f,1.])
    return (np.column_stack((change, q@(x-y)))*np.array([[g],[g],[1.]])).astype('f')


@lru_cache(1)
def build():
    """Compile once into private scratch. Multiple compositors may start together."""
    source = Path(__file__).resolve().with_suffix('.cpp')
    flags = ['-std=c++17','-O3','-march=x86-64-v3','-ffast-math','-fno-finite-math-only',
             '-fPIC','-shared']
    token = sha256(source.read_bytes()+' '.join(flags).encode()).hexdigest()[:18]
    CACHE.mkdir(mode=0o700,exist_ok=True,parents=True)
    target = CACHE/('lens-'+token+'.so')
    with (CACHE/'build.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not target.is_file():
            fp, name = tempfile.mkstemp(prefix='.lens-',dir=CACHE)
            os.close(fp)
            try:
                subprocess.run(['g++',*flags,str(source),'-o',name],check=True,
                               env=dict(os.environ,TMPDIR=str(CACHE)))
                os.replace(name,target)
            finally:
                with suppress(FileNotFoundError):os.unlink(name)
    api=ct.CDLL(str(target))
    P,I,F=ct.c_void_p,ct.c_int,ct.c_float
    api.reconstruct.argtypes=[I,I,P,P,P,P,P,I,F,I,P,F,P,P,P]
    api.reconstruct.restype=I
    return api


def _render(section, i, anchors, shutter, auxiliary, maps):
    frames=list(anchors)
    native=len(frames)==1
    if native:
        if frames[0]!=i:raise ValueError('Native exposure must match the target')
    elif len(frames)!=2 or not frames[0]<i<frames[1]:
        raise ValueError('Expected the two frames bracketing the target')
    if not native and auxiliary:frames.extend(_other(section, anchors))
    images=[_read(plate(section,k),_png) for k in frames]
    angle = SHUTTER[section] if shutter is None else float(shutter)
    if not 0.<=angle<=360.:raise ValueError('Invalid shutter angle')
    # Independent finite exposures add in variance. Paris already has a
    # full 156 degree exposure on every source, including the tower arch.
    half=.5*np.sqrt(max(0.,angle*angle-NATIVE[section]**2))/360.
    stroke=None
    if native and half==0.:
        return images[0].copy(), (np.full((H,W),7,'u1') if maps else None), None, frames
    z=_read(depth(section,i),_z)
    depths=[z] if native else [_read(depth(section,k),_z) for k in frames]
    matrices=np.stack([transfer(section,i,k) for k in frames])
    phase=0. if native else (i-frames[0])/(frames[1]-frames[0])
    rays=fore=None
    if half>0.:
        rays=np.stack([transfer(section,i+dt,i) for dt in (-half,half)])
        if maps:stroke=np.empty((H,W),'f')
    # The nearest foreground in the half-shutter footprint. Without an
    # additional shutter, only the two-pixel skyline fringe needs a lookup.
    raw=z.copy()
    raw[raw==0]=65535
    radius=max(2,int(np.ceil(MAX_STROKE/2))) if half>0. else 2
    fore=cv2.erode(raw,np.ones((2*radius+1,2*radius+1),'u1'))
    pixels,kind=_kernel(z,fore,images,depths,matrices,phase,section=='paris',rays,stroke)
    return pixels,kind,stroke,frames


def _kernel(z, fore, images, depths, matrices, phase, long_shutter, rays, stroke):
    """Internal bridge. Arrays are contiguous, native-endian and held until return."""
    def ptr(a):
        return None if a is None else a.ctypes.data
    def table(a):
        return (ct.c_void_p*len(a))(*(ptr(v) for v in a))
    h,w=z.shape
    pixels=np.empty_like(images[0])
    kind=np.empty((h,w),'u1')
    status=build().reconstruct(w,h,ptr(z),ptr(fore),table(images),table(depths),
                     ptr(matrices),len(images),phase,int(long_shutter),
                     ptr(rays),MAX_STROKE,ptr(pixels),ptr(kind),ptr(stroke))
    if status:
        raise RuntimeError('Camera kernel failed '+str(status))
    return pixels,kind


def view(section, i):
    """Render one absolute picture. The returned BGR array is safe to edit."""
    return _render(section,i,bracket(section,i),None,True,False)[0]


def probe(section, i, *, anchors=None, shutter=None, auxiliary=True, maps=False):
    """Force a pair for a held-out comparison or measure standard coverage."""
    standard=bracket(section,i)
    t=time.perf_counter()
    cpu=time.process_time()
    image,kind,stroke,used=_render(section,i,standard if anchors is None else tuple(anchors),
                                   shutter,auxiliary,True)
    stats={'frame':int(i),'section':section,'sources':used,
           'cpu':round(time.process_time()-cpu,4),'wall':round(time.perf_counter()-t,4)}
    counts=np.bincount(kind.ravel(),minlength=len(COVERAGE))
    stats['counts']=dict(zip(COVERAGE,map(int,counts)))
    if stroke is not None:
        stats['shutter_p50_p90_max']=np.percentile(stroke,[50,90,100]).round(3).tolist()
    if maps:
        stats['selection']=kind
        stats['length']=stroke
    return image,stats


def clear():
    """Release cached input buffers after the last section."""
    _pose.cache_clear()
    _png.cache_clear()
    _z.cache_clear()
