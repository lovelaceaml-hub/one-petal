"""Lift disintegrating type into a moving cloud of small illuminated grains.

The word has premultiplied BGR on a 0..255 scale and a linear 0..1 coverage
channel. Call once for a title, before foreground holdouts. Half-open box
coordinates use the projected em plane, including spaces if present.
"""
from functools import lru_cache
import math
from numbers import Integral

import cv2
import numpy as np
from numba import njit


# Profile, width of a normalized surface sample, letter centres and release
# beats measured from projected Plus Jakarta Sans at weight 750.
_STOCK = {
    'sand': (0, 1104, 50., [0.0838, 0.2348, 0.3753, 0.5159, 0.6583, 0.7912, 0.9266],
             [.628, .561, .513, .398, .311, .254, .203]),
    'wind': (1, 720, 29., [.1017, .3597, .6476, .8896], [.18, .30, .435, .54]),
    'star': (2, 675, 40., [.1279, .3638, .5949, .8688], [.236, .342, .421, .303]),
}
_H = 192
_N = 42_000


@lru_cache(maxsize=3)
def _film(kind):
    """Cache only dimensionless launch coordinates and a smooth timing field."""
    mode, width, _, centres, offsets = _STOCK[kind]
    gen = np.random.default_rng([13491, mode])
    f = np.float32
    def field(x, y):
        knots = gen.uniform(-1., 1., (y, x)).astype(f)
        return cv2.resize(knots, (width, _H), interpolation=cv2.INTER_CUBIC)
    y,x = np.ogrid[:_H,:width]
    u,v = (x+.5).astype(f)/width, (y+.5).astype(f)/_H
    base = np.interp(u, centres, offsets).astype(f)
    # A shallow front with larger turbulence lobes and a fine asymmetric edge.
    sweep = (.120 if mode != 2 else .187)*(v-.48)
    curl = np.sin(20*u + v*3.1)*.034 + np.sin(71*u - v*5.8)*.017
    large = field(15, 6)
    small = field(70, 15)
    t = base + sweep + curl + large*.051 + small*.038
    t += .028*field(width//4, _H//4) + .021*field(width, _H)
    # Sample all three wavelengths at the same enduring seed positions.
    pts = gen.random((_N, 14), dtype=f)
    sx,sy = pts[:,0,None]*width-.5, pts[:,1,None]*_H-.5
    def at(m):
        return cv2.remap(m,sx.reshape(-1,100),sy.reshape(-1,100),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).ravel()
    pts[:,11] = at(large)
    pts[:,12] = at(small)
    pts[:,13] = at(field(9, 5))
    return np.ascontiguousarray(np.clip(t,.088,.694),f), pts


@njit(cache=True, inline='always')
def _ramp(t):
    v = min(1.,max(0.,t))
    return v*v*(3.-2.*v)


@njit(cache=True)
def _dissolve(dst, surface, left, top, p, mode):
    # Fade the edges over a few frames. Add only a narrow raised lip in the
    # last instant before a stroke leaves its original plane.
    for iy in range(surface.shape[0]):
        y = top+iy
        for ix in range(surface.shape[1]):
            x = left+ix
            a = dst[y,x,3]
            if a<=0.:
                continue
            q = (p-surface[iy,ix]+.052)/.116
            if q<=0.:
                continue
            alpha = a*(1.-_ramp(q))
            rim = _ramp(q*3.25)*(.72 if mode!=2 else .55)
            for c in range(3):
                hi = 255. if mode==2 or c==2 else (215. if c==0 else 245.)
                col = min(255.,max(0.,dst[y,x,c]/a))
                dst[y,x,c] = alpha*(col+(hi-col)*rim)
            dst[y,x,3] = alpha


@njit(cache=True, inline='always')
def _splat(dst,x,y,ax,ay,r,h,a,b,g,z):
    """Compact C2 point spread. Axial stretch includes a fractional shutter."""
    rx = 2.43*(r*abs(ay)+h*abs(ax))
    ry = 2.43*(r*abs(ax)+h*abs(ay))
    x0,x1 = max(0,int(math.floor(x-rx))),min(dst.shape[1],int(math.ceil(x+rx))+1)
    y0,y1 = max(0,int(math.floor(y-ry))),min(dst.shape[0],int(math.ceil(y+ry))+1)
    across = 1./(5.90*r*r)
    along = 1./(5.90*h*h)
    for j in range(y0,y1):
        for k in range(x0,x1):
            u,v = (k-x)*ax+(j-y)*ay,(k-x)*ay-(j-y)*ax
            q = 1.-u*u*along-v*v*across
            if q<=0.:
                continue
            cov = a*q*q*q
            dst[j,k,0] += cov*(b-dst[j,k,0])
            dst[j,k,1] += cov*(g-dst[j,k,1])
            dst[j,k,2] += cov*(z-dst[j,k,2])
            dst[j,k,3] += cov*(1.-dst[j,k,3])


@njit(cache=True, inline='always')
def _pick(grid,ix,iy,u,v):
    z0 = grid[iy,ix]*(1.-u)+grid[iy,ix+1]*u
    z1 = grid[iy+1,ix]*(1.-u)+grid[iy+1,ix+1]*u
    return z0+(z1-z0)*v


@njit(cache=True)
def _loft(dst,surface,tex,soft,pts,mode,p,bx,by,w,h,span):
    H,W = surface.shape
    # Scaling preserves a light touch on smaller type. Clamping avoids
    # enormous footprints as the camera flies through a word.
    k = min(1.38,max(.53,math.sqrt(max(h,8.)/212.)))
    global_gate = 1.-_ramp((p-.78)/.214)
    for j in range(len(pts)):
        u,v,s,d,phase,lift,bright,track,heat,grain,spin,large,small,flow = pts[j]
        fx,fy = min(W-1.00001,max(0.,u*W-.5)),min(H-1.00001,max(0.,v*H-.5))
        x0,y0 = int(fx),int(fy)
        ux,uy = fx-x0,fy-y0
        start = _pick(surface,x0,y0,ux,uy)
        age = p-start+.019+(s-.5)*.061
        if age<=0. or age>.525:
            continue
        life = .210+.226*track+.067*lift
        t = age/life
        if t>=1.:
            continue
        cover = _pick(tex[:,:,3],x0,y0,ux,uy)
        if cover<=.014:
            continue
        # Subtractive contour bias. Edges with thin coverage shed first.
        fringe = max(.0, cover-_pick(soft,x0,y0,ux,uy))
        pop = min(1.,cover*(.48+.46*d+.23*small+.31*large)+.53*fringe)
        fade = _ramp(t/.157)*(1.-_ramp((t-.43)/.57))*global_gate
        if pop*fade<=.005:
            continue
        x,y = bx+u*w-.5,by+v*h-.5
        # Uniformly retimable path with a shallow acceleration off the face.
        phase0 = phase*6.2831853
        tip = math.sin(phase0+t*(4.7+spin))
        sw = math.sin(phase0+t*(5.65+spin))*.5 + .5*math.sin(17.*u+v*5.6+t*4.2)
        if mode==2:
            # Converging star traces inherit the same vanishing point as
            # the receding camera, with a small tangent component.
            cx,cy = .5*dst.shape[1]-x,.5*dst.shape[0]-y
            factor = .58+.365*d+.096*small
            dx = factor*cx+k*(44.*flow+32.*tip)
            dy = factor*cy+k*(65.*large+39.*sw+75.*(lift-.5))
            drift,rate = 1.20*t-.25*t*t,1.20-.50*t
        else:
            direction = 1. if mode==0 else -1.
            # Coherent gust and a trailing edge shifting with the frame.
            dx = direction*k*(168.+211.*d+68.*large+64.*flow+51.*small)
            dy = k*((-76. if mode==0 else -157.)+137.*flow+56.*large+
                    38.*small+201.*(lift-.5)+39.*tip)
            drift = t*(.44+.56*t)
            rate = .44+1.12*t
        x += dx*drift + k*22.*sw*t
        y += dy*drift + k*(66.*sw*t*(1.-t)+((67.*t*t) if mode==0 else 0.))
        if x< -42. or y< -42. or x>=dst.shape[1]+42. or y>=dst.shape[0]+42.:
            continue
        # A few near points soften and travel faster. A twisting facet can
        # catch a single glint at a well-defined phase, with no frame RNG.
        zplane = grain*grain
        size = k*(.63+.42*grain+.80*zplane*zplane)
        if mode==1: size *= .91
        if mode==2: size *= .77
        r = max(.59,size*(.84+.24*abs(tip)))
        vx,vy = dx*rate,dy*rate+(134.*t*k if mode==0 else 0.)
        speed = max(.001,math.sqrt(vx*vx+vy*vy))
        streak = speed*(.102 if mode!=2 else .19)/(span*life)
        long = math.sqrt((r*(1.05+.29*spin))**2+min(13.,streak)**2)
        spec = _ramp((tip-.775)/.225)*_ramp((bright-.50)/.45)
        opacity = min(.987,pop*fade*(.74+.36*zplane+.48*spec)*(r/long)**.53)
        if opacity<.006: continue
        srcB = _pick(tex[:,:,0],x0,y0,ux,uy)/cover
        srcG = _pick(tex[:,:,1],x0,y0,ux,uy)/cover
        srcR = _pick(tex[:,:,2],x0,y0,ux,uy)/cover
        if mode==0:
            # Ochre shadows and a very small number of blushed facets.
            warm = _ramp((heat-.46)*2.6)
            cb,cg,cr = 60.+83.*warm,112.+29.*warm,165.+74.*warm
        elif mode==1:
            cb,cg,cr = 178.+40.*heat,151.+75.*heat,244.
        else:
            cb,cg,cr = 245.-48.*heat,209.+39.*heat,185.+70.*heat
        coat = min(1.,.11+(.39+.61*_ramp(t*3.1))*(.47+.55*bright))
        light = .73+.33*heat+.13*tip+.55*spec if mode!=2 else .71+.30*bright+.31*spec
        b = min(255.,max(0.,((1.-coat)*srcB+coat*cb)*light))
        g = min(255.,max(0.,((1.-coat)*srcG+coat*cg)*light))
        z = min(255.,max(0.,((1.-coat)*srcR+coat*cr)*light))
        ax,ay = vx/speed,vy/speed
        if spec>.125:
            # A warm flash at breakaway and the paler highlights of distant
            # air, linked to the orientation of an individual flake.
            kspec = _ramp((spec-.125)/.875)
            b,g,z = b+(231.-b)*kspec,g+(251.-g)*kspec,z+(255.-z)*kspec
            if grain>.67:
                _splat(dst,x,y,ax,ay,r*2.66,long*2.35,opacity*kspec*.25,231.,245.,255.)
                if spec>.84 and grain>.94:
                    _splat(dst,x,y,1.,0.,r*.67,long*4.1,opacity*kspec*.48,219.,246.,255.)
                    _splat(dst,x,y,0.,1.,r*.48,long*2.05,opacity*kspec*.42,216.,238.,255.)
        _splat(dst,x,y,ax,ay,r,long,opacity,b,g,z)


def scatter(i,word,progress,kind,box=None,*,span=None):
    """Move the visible face into a coherent cloud. Consumes no frame history.

    Supply a continuous, half-open (x0, y0, x1, y1) box for title motion.
    Without a box the current frame's measured footprint is used. Give the
    duration in frames as span to match shutter blur to a retimed dissolve.
    """
    if not isinstance(i,Integral):
        raise TypeError('Use an integer frame on the film clock')
    if word.ndim!=3 or word.shape[2]!=4 or word.dtype.kind!='f':
        raise ValueError('Expected floating-point premultiplied BGRA')
    mode,width,default,_,_ = _STOCK[kind]
    p = float(progress)
    span = float(span if span is not None else default)
    if not math.isfinite(p) or not math.isfinite(span) or span<=0.:
        raise ValueError('Use a finite clock and positive shutter span')
    if p<=0.: return word.copy()
    if p>=.994: return np.zeros_like(word)
    if box is None:
        x,y,w,h = cv2.boundingRect(np.uint8(word[:,:,3]>.003))
        if not w or not h: return np.zeros_like(word)
        box = (x,y,x+w,y+h)
    bx,by,right,bottom = map(float,box)
    if not all(map(math.isfinite,box)) or right<=bx or bottom<=by:
        raise ValueError('The plane must have finite nonzero dimensions')
    w,h = right-bx,bottom-by
    # Inset samples refer to pixel centres in the source and destination.
    # Only the temporary normalized map and the visible crop are resampled.
    a,b = max(0,int(math.floor(bx))),max(0,int(math.floor(by)))
    c,d = min(word.shape[1],int(math.ceil(right))),min(word.shape[0],int(math.ceil(bottom)))
    if a>=c or b>=d: return np.zeros_like(word)
    raw = np.ascontiguousarray(word,np.float32)
    tex = cv2.warpAffine(raw,np.array([[w/width,0.,bx+.5*w/width-.5],
                                        [0.,h/_H,by+.5*h/_H-.5]],np.float64),
                         (width,_H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
    soft = cv2.GaussianBlur(tex[:,:,3],(0,0),3.65)
    timing,pts = _film(kind)
    onset = np.maximum(.06,timing-.087*np.maximum(0.,tex[:,:,3]-soft))
    if p<.782:
        plane = cv2.warpAffine(onset,np.array([[width/w,0.,(a+.5-bx)*width/w-.5],
                                              [0.,_H/h,(b+.5-by)*_H/h-.5]],np.float64),
                               (c-a,d-b),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,
                               borderMode=cv2.BORDER_REPLICATE)
        out = np.zeros_like(raw)
        out[b:d,a:c] = raw[b:d,a:c]
        _dissolve(out,plane,a,b,p,mode)
    else:
        out = np.zeros_like(raw)
    _loft(out,onset,tex,soft,pts,mode,p,bx,by,w,h,span)
    return out.astype(word.dtype,copy=False)
