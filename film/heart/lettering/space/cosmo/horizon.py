"""A narrow dawn inside the letters. All stellar detail comes from the film."""
from functools import lru_cache
import os
from pathlib import Path

import cv2 as cv
import numpy as np


def ramp(v,a,b):
    q = np.clip((v-a)/(b-a),0.,1.)
    return q*q*(3.-2.*q)


@lru_cache(1)
def _textures(name):
    with np.load(name,allow_pickle=False) as archive:
        dots=archive['dots'].astype('f')
        warm=archive['warm'].astype('f')
        gas=archive['gas'].astype('f')
    # Resolve the shoulder of each original emitter, preserve warm stars.
    pin=1.-np.exp(-dots*.029)
    halo=cv.GaussianBlur(pin,(9,9),1.46)
    return cv.merge((pin,warm/255.,halo)), gas


def _sources():
    return _textures(os.environ.get('ONE_PETAL_HORIZON',
                                    str(Path(__file__).with_name('horizon.npz'))))


def _sample(source, x, y):
    return cv.remap(source,np.float32(x),np.float32(y),cv.INTER_LINEAR,
                    borderMode=cv.BORDER_REFLECT_101)


def _face(i, plate, box, rect, phase):
    # Continuous coordinates in a fixed local sky. The camera sees a small
    # parallax between a far dust lane and resolved pinpoints in front.
    left,top,right,bottom = map(float,box)
    width,cap=max(8.,right-left),max(8.,bottom-top)
    l,t,r,b=rect
    xx=np.arange(l,r,dtype='f')[None,:]+.5
    yy=np.arange(t,b,dtype='f')[:,None]+.5
    u,v=(xx-left)/width,(yy-top)/cap
    dx,dy=xx-(left+right)*.5,yy-(top+bottom)*.5
    phase=float(phase)
    elapsed=phase-.5
    uv=(u-.61+.12*elapsed)
    # The horizon brightens off centre and rolls slightly down to the left.
    arc=.89+.35*uv*uv-.095*uv-.11*elapsed
    height=v-arc
    slope=ramp(v+.03*u,.01,1.20)
    dawn=(.72*np.exp(-np.maximum(-height,0.)*3.5)+.29*slope)
    rise=.66+.34*np.exp(-((u-.73+.12*elapsed)*2.31)**2)
    light=np.clip(dawn*rise,0.,1.)
    if 2895 <= i < 3096:
        light*=.41+.59*ramp(u,.07,.57)
    rgb=np.float32([89.,49.,23.]) + light[...,None]*np.float32([165.,197.,214.])
    rgb+=slope[...,None]*np.float32([19.,17.,7.])
    # Rotate an extract of the real outer spiral into a diagonal ribbon.
    sky,cloud=_sources()
    qx,qy=np.broadcast_arrays(332.+457.*(v-.43)+148.*(u-.5)+37.*elapsed,
                              457.+723.*(u-.5)-90.*(v-.43)+43.*elapsed)
    mist=_sample(cloud,qx,qy)
    veil=np.exp(-((v-.50+.35*(u-.5)+.075*elapsed)*3.8)**2)
    scatter=veil*(1.-.75*light)
    glow=(mist-np.float32([57.,47.,49.]))*np.float32([.80,.73,.73])
    rgb+=np.maximum(glow,-8)*scatter[...,None]
    # Two sizes of point samples, with slow perspective and no per-frame noise.
    k=.955-.073*elapsed
    x,y=np.broadcast_arrays(915.+dx*k-5.*elapsed,443.+dy*k-4.*elapsed)
    points=_sample(sky,x,y)
    distant=_sample(sky,1281.+(y-443.)*1.46+7.*elapsed,533.+(x-915.)*1.46)
    fg=points[:,:,0]
    natural=.88+.12*np.sin((xx+yy*.77)*.091+8.*phase)
    warm=np.minimum(1.,4.2*points[:,:,1])
    stars=(fg*1.17+points[:,:,2]*.92+distant[:,:,0]*.69)*natural
    stars*=1.+.28*veil
    colour=np.float32([255.,245.,232.])+warm[...,None]*np.float32([-42.,2.,23.])
    rgb+=np.minimum(1.,stars)[...,None]*(colour-rgb)
    # The brightest live rays are uninterrupted. Fainter ones cross the
    # horizon as small positive changes in exposure, never dirty cutouts.
    luma=cv.cvtColor(plate,cv.COLOR_BGR2GRAY).astype('f')
    detail=np.maximum(0.,luma-cv.GaussianBlur(luma,(11,11),2.))
    filaments=(.44*ramp(detail,6.,70.)+.56*ramp(detail,40.,117.))
    rgb+=filaments[...,None]*(np.float32([255.,252.,242.])-rgb)
    if 2895 <= i < 3096:
        # On the bright spiral the deep sky needs real density. Re-admit
        # local points of light, with the hot nucleus read through the O.
        dark=np.float32([.84,.75,.69])
        rgb*=dark+(1.-dark)*ramp(v,.42,.82)[...,None]
        mask=ramp(detail,6.,72.)*ramp(luma,121.,218.)
        rgb+=mask[...,None]*np.maximum(0.,plate-rgb)
    else:
        rgb=np.maximum(rgb,plate)
    return np.minimum(rgb,255.).astype('f',copy=False),stars,veil


def _clock(i):
    return (i-2960)/105. if 2895 <= i < 3096 else (i-2740)/89.


def placement(i):
    """Pilots use the rush centre or the registered spiral nucleus."""
    phase=_clock(i)
    if 2895 <= i < 3096:
        from heart.journey.spiral import track
        x,y,_=track(i)
        cx,cy=float(x)+6.,float(y)-3.
        cap=187.-41.*phase
        width=cap*(1380./462.)
    else:
        cx,cy=960.,541.-8.*phase
        cap=93.+17.*phase+6.*phase**2
        width=cap*(3820./461.)
    return (cx-width*.5,cy-cap*.5,cx+width*.5,cy+cap*.5),phase


def field(i,pic,box=None,phase=None):
    """Return a full, unpremultiplied float32 BGR face in 0 to 255 display codes.

    Box is (left, top, right, bottom) of the complete word in 1080p pixels.
    Pixels beyond a small margin around the word keep their original values.
    A phase from zero to one permits reuse at a different point in the film.
    """
    if box is None:
        box=placement(i)[0]
    if phase is None:
        phase=_clock(i)
    x0,y0,x1,y1=map(float,box)
    l=max(0,int(x0)-16)
    r=min(pic.shape[1],int(x1)+17)
    t=max(0,int(y0)-16)
    b=min(pic.shape[0],int(y1)+17)
    result=pic.astype('f',copy=True)
    if r>l and b>t:
        result[t:b,l:r]=_face(i,pic[t:b,l:r],box,(l,t,r,b),phase)[0]
    return result


def expose(i,pic,alpha,box,phase=None,strength=.87):
    """Composite upright type with a single soft reveal driven by the cluster.

    Alpha is a clean 0 to 1 glyph coverage. The returned BGR frame is in float.
    """
    if phase is None:
        phase=_clock(i)
    out=pic.astype('f',copy=True)
    if phase<=0 or phase>=1:
        return out
    x0,y0,x1,y1=map(float,box)
    if x1 <= x0 or y1 <= y0:
        return out
    l=max(0,int(x0)-42)
    r=min(pic.shape[1],int(x1)+43)
    t=max(0,int(y0)-42)
    b=min(pic.shape[0],int(y1)+43)
    if r<=l or b<=t:
        return out
    stage=out[t:b,l:r]
    ink,pin,veil=_face(i,stage,box,(l,t,r,b),phase)
    x=np.arange(l,r,dtype='f')[None,:]+.5
    y=np.arange(t,b,dtype='f')[:,None]+.5
    u,v=(x-x0)/(x1-x0),(y-y0)/(y1-y0)
    distance=np.sqrt((u-.54)**2+.014*(v-.57)**2)
    lift=np.minimum(1.,pin*.62+.13*veil)
    arrive=ramp(phase+.067*lift-.33*distance,.017,.233)
    leave=1.-ramp(phase-.064*lift+.22*distance,.735,1.)
    # Fade at both ends even on letters where a luminous star arrives early.
    envelope=min(1.,max(0.,min(phase/.099,(1.-phase)/.12)))
    a=np.clip(alpha[t:b,l:r]*strength*envelope*arrive*leave,0.,1.)
    glow=cv.GaussianBlur(a*(.23+.77*ink[:,:,1]/255.),(0,0),4.2)
    stage+=a[...,None]*(ink-stage)
    stage+=glow[...,None]*np.float32([10.,6.,2.])*(1.-stage/255.)
    return out
