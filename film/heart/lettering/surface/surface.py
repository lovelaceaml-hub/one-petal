"""Type-to-water reflection for the native 24 fps film.

Feed only the projected lettering into this pass. Apply it to the original
plate before placing visible type, then restore the foreground petal.
"""
from functools import lru_cache

import cv2
import numpy as np

HEIGHT, WIDTH = 1080, 1920
_U = np.arange(WIDTH, dtype=np.float32)
_V = np.arange(HEIGHT, dtype=np.float32)[:, None]


def _ease(x):
    t = np.clip(x, 0., 1.)
    return t*t*(3.-2.*t)


def _soft(img, x, y):
    return cv2.GaussianBlur(img, (0, 0), x, sigmaY=y)


@lru_cache(maxsize=128)
def _horizon(i):
    from heart.harbor.nautical import lens
    from heart.measures import axes
    _, _, _, h, p, r, fov = lens(i / 24.)
    cam = axes(h,p,r)
    f = 960. / np.tan(np.radians(fov/2.))
    # The film's farthest surviving row of water lies 6.2 pixels below
    # the mathematical horizon. Match the same threshold as the dry land.
    return float(546.2 - f * cam[2, 2] / cam[1, 2]), float(cam[0, 2] / cam[1, 2])


def _city_axis(water, lake):
    # Track broad ground geometry rather than following the ferry silhouette.
    sampling = water[:, ::8]
    # The approved matte fades as we approach the facade. Estimate the
    # coast relative to the current peak to keep it tracked through the fade.
    wet = sampling > .35 * sampling.max()
    upper = np.argmax(wet, axis=0)
    x = _U[::8] - 960.
    use = wet.any(axis=0)
    if not use.any():
        return 1080., 0.
    x = x[use]
    y = upper[use]
    if lake:
        # Set the plane near the back edge. The irregular cove then
        # reveals the broken reflection only in its actual visible area.
        return float(np.percentile(y, 7)), .04
    slope = 0.
    if len(x) >= 30:
        dx = x-x.mean()
        slope = float(np.clip((dx @ (y-y.mean()))/(dx@dx), -.10, .10))
    return float(np.median(y-x*slope)), slope


def _response(gray):
    # Resolved ripples from the actual exposure preserve the shutter and
    # the movement of the underlying camera. Separate narrow capillaries,
    # broad reflected light and the faces of the larger crests.
    close = _soft(gray, 1.35, .60)
    broad = cv2.boxFilter(close, -1, (21,21))
    residual = close-broad
    grad = cv2.Sobel(close, cv2.CV_32F, 0, 1, scale=.125)
    cross = cv2.Sobel(close, cv2.CV_32F, 1, 0, scale=.125)
    return residual, grad, cross


def _ocean(crop, word, y, x, plane, slope, contact, gain):
    rng = _V[y:y+len(crop)] - plane
    yy = np.maximum(rng, 0.)
    # The distance to the reflected face grows more quickly toward the
    # camera. Use a sharp footprint at contact, then integrate unresolved
    # slopes with a second broader anisotropic filter at depth.
    walk = np.minimum(yy*(1./260.), 1.5)
    q = _ease((yy-8.)/202.)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    r, gy, gx = _response(gray)
    near = 1. - _ease(yy / 72.)
    ridge = np.tanh(r*(.112 + .131*near))
    north = np.tanh(gy*(.205 + .16*near))
    east = np.tanh(gx*.68)
    sway = np.tanh((cv2.boxFilter(gray,-1,(13,5)) -
                    cv2.boxFilter(gray,-1,(53,37)))*.064)
    foam = _ease(((r+gy)*(1.+.36*near)-2.)/18.)
    dep = .075 + .925*walk
    # Reflection across the banked line. These fields are pixel centres.
    sx = (_U[x:x+crop.shape[1]] + .5 + 2.*slope*yy +
          (8.+46.*dep)*(east*.68 + .44*north + .47*sway))
    sy = (plane - .51*rng - .0014*yy*yy + .5 +
          (8.+79.*dep)*(.64*north+.49*ridge+.26*sway))
    # Keep projected gaps between the letter feet and water, even in the
    # narrow unbroken strip immediately behind each first glint.
    ref = cv2.remap(_soft(word,1.2,1.45), sx*.25-.5, sy*.25-.5, cv2.INTER_LINEAR)
    broad = cv2.remap(_soft(word,4.5,8.5), sx*.25-.5, sy*.25-.5, cv2.INTER_LINEAR)
    ref += (broad-ref) * (.10+.69*q)[:,:,None]
    alpha = ref[:,:,3]
    rim = (.48 + .14*near + .30*ridge + .30*foam + .10*north)
    decay = (1. - _ease((yy-420.)/104.)) / (1.+(yy/189.)**2)
    # Suppress grid aliases near the last fine row of water.
    wet = _ease((rng+1.5)/5.5) * contact
    power = np.clip(rim, .038, 1.12) * decay * wet
    # Conserve the face color on the rippled plane but allow the original
    # sky to contribute. Extra glints catch sunlight on upward-facing peaks.
    contrast = ref[:,:,:3] - crop * alpha[:,:,None]
    tint = np.float32([.94,1.,1.06])
    scattered = (.52*contrast + (alpha*(11.+foam*47.))[:,:,None]*tint)
    crop += scattered * (power*gain)[:,:,None]


def _city(crop, word, y, x, plane, contact, gain, lake):
    # A high or distant emitter appears mainly as columns of irradiance,
    # not a reversed readable title. Integrate the projected letter height.
    yy = np.maximum(0., _V[y:y+len(crop)]-plane)
    scale = 296. if lake else 235.
    d = np.minimum(yy/scale, 1.6)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    r, gy, gx = _response(gray)
    crest = np.tanh(.5*r + .48*gy)
    ripple = np.tanh(.71*gx)
    source = cv2.reduce(word[:,:,:3],0,cv2.REDUCE_SUM,dtype=cv2.CV_32F)
    source *= 4./(174. if lake else 298.)
    source = _soft(source, 3.6 if lake else 5.9, .5)
    # A slight divergence matches the camera's widening view of the water.
    px = _U[x:x+crop.shape[1]] + .5
    drift = (px-960.)*d*(.094 if lake else .032)
    sx = px - drift + (9.+26.*d)*(.54*crest + .62*ripple)
    source = cv2.remap(source,sx*.25-.5,np.zeros_like(sx),cv2.INTER_LINEAR)
    envelope = _ease((yy+6.)/47.) / (1.+d*d*1.36)
    visible = 1.-_ease((gray-(43. if lake else 58.))/(70. if lake else 60.))
    # The darkest open water takes the softest color. Preserve the jets,
    # existing pools of illumination and the boat wake as dominant sources.
    strength = (.54 + .38*crest + .10*ripple)
    opacity = ((.125 if lake else .108) * gain * strength *
               envelope * contact * visible)
    crop += source * opacity[:,:,None]


def reflect(i, bgr, word, axis, kind, amount=1., water=None):
    """Return a new float32 BGR plate, display values 0..255, no visible text.

    i is a zero-based master frame. bgr is native 1920 by 1080. word is
    premultiplied float32 BGRA with BGR in 0..255 and opacity in 0..1. axis
    is the y pixel of the reflection line at x=960 or None for automatic.
    kind is 'sea', 'hudson' or 'lake'. A supplied float32 HxW water mask
    uses one for allowed water. Both cities need an explicit mask.
    """
    if bgr.shape != (HEIGHT, WIDTH, 3) or word.shape != (HEIGHT, WIDTH, 4):
        raise ValueError('Expected native BGR plate and projected BGRA type')
    if kind not in ('sea', 'hudson', 'lake'):
        raise ValueError("Expected 'sea', 'hudson' or 'lake'")
    if water is not None and water.shape != (HEIGHT, WIDTH):
        raise ValueError('Expected native 2D water mask')
    if axis is not None and not np.isfinite(axis):
        raise ValueError('Expected a finite reflection line or None')
    if not np.isfinite(amount) or amount < 0.:
        raise ValueError('Expected a nonnegative finite intensity')
    out = np.array(bgr, dtype=np.float32, copy=True, order='C')
    sea = kind == 'sea'
    if amount == 0. or (not sea and water is None):
        return out
    # The quarter resolution optical footprint integrates the projected
    # source once. All wave modulation and permission tests stay native.
    source = cv2.resize(word, (480, 270), interpolation=cv2.INTER_AREA)
    x, _, w, _ = cv2.boundingRect(np.uint8(source[:,:,3] > .0001))
    if not w:
        return out
    if sea:
        centre, slope = _horizon(i)
        if axis is None:
            axis = centre
    else:
        centre, slope = _city_axis(water, kind=='lake')
        if axis is None:
            axis = centre
    pad = 268 if kind == 'lake' else 208
    x0 = max(0, x*4-pad)
    x1 = min(WIDTH, (x+w)*4+pad)
    y0 = max(0, int(axis - abs(slope)*960.) - 24)
    y1 = min(HEIGHT, int(axis + abs(slope)*960.) + (545 if sea else HEIGHT))
    if x0 >= x1 or y0 >= y1:
        return out
    roi = out[y0:y1,x0:x1,:]
    bank = slope * (_U[x0:x1]-960.)
    plane = float(axis) + bank
    if water is None:
        permission = _ease((_V[y0:y1]-(centre+bank))/4.8 + .5)
    else:
        permission = water[y0:y1,x0:x1]
        if not np.any(permission):
            return out
    if sea:
        _ocean(roi, source, y0, x0, plane, slope, permission, float(amount))
    else:
        _city(roi, source, y0, x0, plane, permission, float(amount), kind == 'lake')
    np.clip(roi, 0., 255., out=roi)
    return out
