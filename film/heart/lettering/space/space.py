"""Foreground light, the physical globe, and an optional blossom holdout.

Use the zero-based, 24 Hz film clock. Supply the unlettered 1080p BGR image.
A result of one keeps that part of the plate fully in front of the text.
"""
from functools import lru_cache
import os
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np

import spec
from recut.timing import source
from heart.journey.spiral import track

W, H = 1920, 1080
CENTER = W/2, H/2
_U = np.arange(W, dtype=np.float32)[None, :] + .5
_V = np.arange(H, dtype=np.float32)[:, None] + .5
R_EARTH = 6_371_000.
FOV = 2*np.tan(np.deg2rad(float(spec.hfov(54.5))/2))
FLOWER_START, FLOWER_STOP = 3440, 3610


def _smooth(x, low, high):
    t = np.clip((x-low)/(high-low), 0., 1.)
    return t*t*(3.-2.*t)


def _phase(i, low, high):
    t = min(1., max(0., (i-low)/(high-low)))
    return t*t*(3.-2.*t)


def _radius(i):
    # Tangents to a sphere at camera altitude h, from cosmos/src/globe.h
    # in the recut's actual retimed camera, with its 720-frame shift.
    width = float(spec.W_large(source(i-720)/24.))
    altitude = width/FOV
    return float((W/FOV)*R_EARTH / np.sqrt(altitude*(altitude+2.*R_EARTH)))


def _core(i):
    x, y, distance = track(i)
    # Radius enclosing the same area as the bright central bar (luma 205).
    # Its visible width contracts more slowly than the geometric scale.
    r = 99.8*(49.78/distance)**.54
    return float(x), float(y), float(r)


def _file():
    return Path(os.environ.get('ONE_PETAL_FLOWER', Path(__file__).with_name('flower.zip')))


@lru_cache(2)
def _flower_path(filename):
    with ZipFile(filename) as z:
        return np.frombuffer(z.read('path.f32'), '<f4').reshape(FLOWER_STOP-FLOWER_START,3)


def anchors(i):
    """Centres in pixels. Earth radius is physical, core and bloom radii optical."""
    empty = (*CENTER, 0.)
    flower = empty
    if FLOWER_START <= i < FLOWER_STOP and _file().is_file():
        flower = tuple(map(float, _flower_path(_file())[i-FLOWER_START]))
    return {'center': CENTER,
            'earth': (*CENTER, _radius(i)) if 2520 <= i < 2673 else empty,
            'core': _core(i) if 2895 <= i < 3096 else empty,
            'flower': flower}


@lru_cache(1)
def _radial():
    return np.sqrt((_U-CENTER[0])**2+(_V-CENTER[1])**2)


def _luma(bgr):
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32, copy=False)


def _star_layer(y):
    # Treat only local light above the cloud field as near to the lens.
    # Stronger, better-resolved stars have a larger foreground fraction.
    # No procedural frame noise. The actual trails determine time and angle.
    low = cv2.GaussianBlur(y, (13, 13), 2.2)
    contrast = cv2.subtract(y, low)
    fine = _smooth(contrast, 16., 90.)*_smooth(y, 53., 206.)
    point = _smooth(y, 155., 248.)*_smooth(contrast, 8., 31.)
    solid = cv2.max(fine, point)
    # A narrow glow allows the streaks to retain their projected thickness.
    return cv2.addWeighted(solid, .73, cv2.GaussianBlur(solid, (5,5), .93), .27, 0.)


def _planet(i, y):
    r = _radius(i)
    if r > 1140.:
        return np.ones((H,W), np.float32)
    # Preserve the dark limb with geometry, including patches as dark as sky.
    # Raise the hold on the sunlit edge by a few pixels to carry the airglow.
    d = _radial()-np.float32(r)
    feather = max(1.35, .0028*r)
    atmosphere = max(5., .021*r)
    terrestrial = 1.-_smooth(d, -feather, feather+.003*r)
    air = _smooth(y, 13., 129.)*(1.-_smooth(d, 0., atmosphere))
    return cv2.max(terrestrial, air)*_phase(i,2673,2660)


def _spiral(i, y):
    x,y0,r = _core(i)
    # Concentrate occlusion around the moving bar. Track the blue arms and
    # the luminous centre independently so they don't read as a flat disk.
    # Luminance and local texture come from the matching rendered frame.
    dx,dy = _U-np.float32(x),_V-np.float32(y0)
    axis = np.sqrt(((dx-dy)*.565)**2+((dx+dy)*.877)**2)/np.float32(r)
    center = (1.-_smooth(axis, .60, 1.79))*_smooth(y,134.,224.)
    arms = _smooth(y,123.,212.)*(1.-_smooth(axis,1.35,4.8))*.29
    core = cv2.max(arms,center)
    return cv2.GaussianBlur(core,(5,5),.8)*(_phase(i,2895,2940)*_phase(i,3096,3058))


def _flower(i):
    with ZipFile(_file()) as z:
        code = np.frombuffer(z.read('%05d.png'%i), np.uint8)
    layer = cv2.imdecode(code, cv2.IMREAD_GRAYSCALE)
    if layer is None or layer.shape!=(H,W):
        raise ValueError('Unexpected blossom alpha dimensions')
    if i < 3540:
        # The older, flow-retimed macro lens carries a slightly broader
        # bright rim than the geometric silhouette. Match that exposure,
        # then remove the correction as the physical fall takes over.
        blend = _phase(i,3540,3525)*(.82+.38*_phase(i,3445,3477))
        expanded = cv2.dilate(layer, np.ones((3,3),np.uint8))
        if blend > 1.:
            rim = cv2.dilate(layer,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
            layer = cv2.addWeighted(expanded,2.-blend,rim,blend-1.,0.)
        else:
            layer = cv2.addWeighted(layer,1.-blend,expanded,blend,0.)
    return layer.astype(np.float32)*(1./255.)


def foreground(i, bgr):
    """Return a float32 foreground matte, shape (1080, 1920), range [0, 1].

    The lens sees ground only at the beginning of the Earth shot. To place
    type over those textures, composite that front plane without this mask.
    """
    if bgr.shape != (H,W,3) or bgr.dtype not in (np.uint8,np.float32):
        raise ValueError('Expected 1920 by 1080 BGR in 0 to 255 display codes')
    if 2520 <= i < 2673:
        return _planet(i,_luma(bgr))
    if 2673 <= i < 3096:
        luma = _luma(bgr)
        stars = _star_layer(luma)
        if i >= 2895:
            stars = cv2.max(stars, _spiral(i,luma))
        return stars*_phase(i,3096,3072)
    if FLOWER_START <= i < FLOWER_STOP:
        return _flower(i)
    return np.zeros((H,W), np.float32)
