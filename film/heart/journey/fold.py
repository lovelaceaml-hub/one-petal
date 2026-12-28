"""Re-expose the original bent petal in the moving light of both cities.

Compile a separate local Embree library. Do not replace the base library or
the stored exposure. The reference stays available for both joins and A/B.
"""
import argparse
import ctypes as C
import hashlib
import os
from pathlib import Path
import subprocess

import cv2
import numpy as np

from heart import route
from heart.air import trace, wind
from heart.west import harbor
from heart.journey.strip import camera

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ['ONE_PETAL_WORK'])
LIB = WORK / 'flight/fold.so'
CACHE = WORK / 'flight/fold'
START, END = 1296, 2004


def ensure(base,i,exposure):
    """Only reuse a fold when its incident light and file both match."""
    image=CACHE/f'{i:05d}.png'
    state=image.with_suffix('.light')
    h=hashlib.sha256()
    h.update(f'{i}/64'.encode())
    h.update(measure(base,i))
    if image.exists() or state.exists():
        if image.exists() and state.exists():
            h.update(image.read_bytes())
            if state.read_text().strip()==h.hexdigest():
                return
        raise ValueError(('Start a fresh fold cache for changed lighting',i))
    if exposure is None:
        raise ValueError(('Missing relit exposure',i))
    exposure.save(base,i)
    h.update(image.read_bytes())
    tmp=state.with_suffix('.light.tmp')
    tmp.write_text(h.hexdigest()+'\n')
    tmp.replace(state)


def build(stage):
    src = (HERE.parent/'air/veil.cpp').read_text()
    # 27 base floats then four RGB lobes, a diffuse term and strength.
    key = 'struct Light{V ambient,sky,ground;Lamp key,left,right;};'
    hook = '        return curve(energy);'
    if src.count(key)!=1 or src.count(hook)!=1:
        raise ValueError('Unexpected flight shader')
    src = src.replace(key,key[:-2]+'Spill view;};')
    src = src.replace('struct Light{',(HERE/'film_light.hpp').read_text()+'\nstruct Light{')
    src = src.replace(hook,'''        V incident=(alb+sub*.79f)*L.view.haze;
        for(const Lamp& beam:L.view.quadrant)
            incident=incident+grazing(normal,eye,beam,sub,alb,rim,depth,vein,fresnel);
        // Extra side light replaces some artificial fill. Keep the base dark
        // enough to see the ribs against a bright sky and strengthen the fold.
        float shell=.84f+.25f*depth-.27f*vein+.043f*rim;
        V lit=energy*(.775f*shell)+incident;
        return curve(mix(energy,lit,L.view.strength));''')
    embree = stage/'film/world/ext/embree'
    if not (embree/'lib').is_dir():
        raise ValueError('Stage the verified Embree runtime first')
    out = LIB.with_suffix('.tmp')
    subprocess.run(['g++','-x','c++','-','-std=c++17','-march=x86-64-v3','-O3',
                    '-ffast-math','-fno-finite-math-only','-fPIC','-shared','-Wall','-Wextra',
                    '-I'+str(embree/'include'),'-L'+str(embree/'lib'),'-lembree4','-ltbb',
                    '-lpthread','-Wl,-rpath,'+str(embree/'lib'),'-o',str(out)],
                   input=src, text=True, check=True)
    os.replace(out, LIB)


def path(t):
    """Maintain the measured screen size and the revised angle of view."""
    a=wind.path(t)
    if not 1490. <= t*24. < 1998.:
        return a
    if t*24.<=1660.:
        degrees=harbor.lens(t)[6]
    elif t*24.>=1722.:
        degrees=camera.pose(t)[6]
    else:
        f=route.smooth(t*24.,1660,1722)
        degrees=harbor.lens(t)[6]*(1.-f)+camera.pose(t)[6]*f
    focal=960./np.tan(np.deg2rad(degrees*.5))
    # Rejoin the incoming aerial with a stationary tangent in focal length.
    strength=1.-route.smooth(t*24.,1968,1997)
    a[2:4]*=1.+(focal/a[3]-1.)*strength
    return a


def measure(base,i,amount=1.):
    """A broad, continuous estimate of illumination, not a reflection texture."""
    cx,cy,_=wind.pose(i/24.)
    # The lobe widths are considerably larger than office windows or street
    # lamps. Preserve the view's soft changes of temperature through turns.
    small=cv2.resize(base,(120,68),interpolation=cv2.INTER_AREA)
    light=(np.float32(small[:,:,::-1])/255.)**2.2
    lum=light@np.float32([.21,.72,.07])
    yy,xx=np.mgrid[:68,:120].astype('f4')
    xx=(xx+.5)/120.-cx
    yy=cy-(yy+.5)/68.
    v=np.minimum(1.,np.maximum(0.,(lum-.025)*3.9))
    evening=route.smooth(i,1432,1520)
    reflection=route.gate(i,1656,1738,32,26)
    water=route.gate(i,1860,1968,28,32)
    fields=[]
    for ax,ay in [(-1,1),(1,1),(-1,-1),(1,-1)]:
        sx,sy=.104,.134
        center=(xx/sx-ax*.98)**2+(yy/sy-ay*.91)**2
        g=np.exp(-.5*center)
        # Colored moving light. Integrate in linear space before taking
        # the soft shoulder. Flat noon skies should not whiten the entire bud.
        flux=(light*(g*(1.+v*.66))[...,None]).sum((0,1))/g.sum()
        rgb=np.minimum(1.1,flux/(.56+flux*.6))
        energy=rgb*(.098+.36*evening+.125*reflection+.08*water)
        beam=trace.norm([.84*ax,.74*ay,-.75])
        fields.extend([*beam,*energy])
    # Ambient energy from the rest of the view. Keep a trace of cool fill
    # below the brightest pink as the reflected city comes into focus.
    avg=light.mean((0,1))
    dusk=route.gate(i,1368,1570,62,69)
    haze=avg*.048+np.array([.014,.012,.019])*evening
    haze+=np.array([.047,.002,.006])*dusk
    gate=amount*route.gate(i,1296,1997,43,44)
    return np.ascontiguousarray([*trace.illumination(i/24.),*fields,*haze,gate],dtype='f4')


class Flight(trace.Exposure):
    def __init__(self):
        # Load the new library with the original mesh. Keep the base ABI
        # except for the extra trailing light array supplied below.
        with np.load(wind.BASE/'hero.npz') as src:
            self.xyz,self.ix,self.cell=(src[k] for k in ('xyz','f','surface'))
        self.light=C.CDLL(str(LIB))
        I,P=C.c_int,C.c_void_p
        self.light.setup.restype=P
        self.light.setup.argtypes=[I,I,P,P]
        self.light.expose.restype=I
        self.light.expose.argtypes=[P,P,P,P,I,I,I,I,P,P]
        self.light.drop.argtypes=[P]
        self.light.drop.restype=None
        self.obj=self.light.setup(len(self.xyz),len(self.ix),self.ix.ctypes.data,self.cell.ctypes.data)
        if not self.obj:
            raise RuntimeError('Lens setup failed')

    def trace(self,base,i,samples=64,amount=1.):
        if not START<=i<END or base.shape!=(1080,1920,3):
            raise ValueError('An ungraded city exposure is required')
        t=i/24.
        x,y,w=trace.box(i)
        lamp=measure(base,i,amount)
        if lamp.shape!=(55,) or not np.isfinite(lamp).all():
            raise ValueError('Invalid illumination')
        span=.385+.052*route.smooth(t,57.,63.)
        times=t+np.array([-1,1])*span/48.
        cameras=np.ascontiguousarray([path(s) for s in times],dtype='f4')
        coords=np.ascontiguousarray([trace.skin(self.xyz,wind.turn(s)/24) for s in times],dtype='f4')
        surface=np.zeros((w,w,4),'f4')
        rays=trace.rays(samples)
        err=self.light.expose(self.obj,cameras.ctypes.data,coords.ctypes.data,lamp.ctypes.data,
                              x,y,w,samples,rays.ctypes.data,surface.ctypes.data)
        if err or not np.isfinite(surface).all():
            raise ValueError(('Invalid exposure',i,err))
        a=surface[:,:,3]
        alpha=.60*a+.40*cv2.GaussianBlur(a,(0,0),.84)
        y0,x0=np.nonzero(alpha>.0019)
        x1,x2,y1,y2=x0.min()-1,x0.max()+2,y0.min()-1,y0.max()+2
        if min(x1,y1)<0 or max(x2,y2)>w:
            raise ValueError(('Clipped tissue',i))
        rgb=cv2.GaussianBlur(surface[:,:,:3]*a[:,:,None],(0,0),.49)
        rgb/=np.maximum(cv2.GaussianBlur(a,(0,0),.49),.0005)[:,:,None]
        out=np.zeros_like(surface)
        out[y1:y2,x1:x2,:3]=trace.print_light(rgb[y1:y2,x1:x2])
        out[:,:,3]=alpha
        return np.uint8(np.clip(out*255.+.5,0,255))[:,:,[2,1,0,3]]

    def save(self,base,i,folder=CACHE,**kwargs):
        folder.mkdir(parents=True,exist_ok=True)
        target=folder/f'{i:05d}.png'
        if target.exists():
            raise FileExistsError(target.name)
        buf=self.trace(base,i,**kwargs)
        temp=target.with_suffix('.tmp.png')
        if not cv2.imwrite(str(temp),buf,[cv2.IMWRITE_PNG_COMPRESSION,2]):
            raise RuntimeError(target.name)
        temp.replace(target)
        return buf


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',type=Path,default=WORK/'stage')
    args=p.parse_args()
    build(args.stage)
