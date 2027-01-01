"""Rebuild only the close twig and flower groups from the existing rig."""
from pathlib import Path
from functools import lru_cache
from argparse import ArgumentParser
from unittest.mock import patch
import time

import bpy
import numpy as np
from scipy.ndimage import gaussian_filter
import bloom
import near
import ptex
import flora as F
import cherry as CH
from opening.bake import Lens, lens_api, sampled_lens

def include(m,wood):
    if wood:
        return np.isin(m,[F.CAL,F.SEP,F.PED,F.SCA,F.INN,F.LEAF])
    return (m!=F.HAI)&(m!=F.POL)


def near_forms(wood=False):
    """Use original cluster placements and twig mesh, omitting the primary."""
    F.POLLEN[1] = False
    F.anthers.cache_clear()
    for i in range(F.NP):
        ptex._RL[i] = np.full((2,2),.5,'f4')
    original = F.flower
    caught = {}
    def flower(*a,**kw):
        if not kw.get('hero'):
            original(*a,**kw)
    def extract(p, name, mats, scale=.001, **kw):
        if name in ('hero_umbel','hero_twig','hero_twig_low'):
            d = p.pack() if isinstance(p,F.Mesh) else p
            valid = include(d['M'],wood) if name=='hero_umbel' else slice(None)
            caught[name] = (d['V']*np.float32(scale*1000.),d['F'][valid])
        return name
    with patch.object(F,'flower',flower),patch.object(F,'to_blender',extract),patch.object(near,'link',lambda *args: None):
        nr = near.build(None,[],None,nh=(48,48),nc=56,hi=2)
    v,q = caught['hero_umbel']
    caught['hero_umbel'] = v+1000*nr['node'], q
    return nr,caught

def branches(nr,lo,hi,detail,wood=False):
    """Reproduce the scatter draws from grove.build through near_twig."""
    rng = np.random.default_rng(77)
    # The bridge consumes one probability draw for every candidate and
    # a vector for each accepted spur before near_twig is scattered.
    for _ in range(5,39):
        if rng.random()<.22:
            rng.normal(0.,1.,3)
    P = np.array([a for a,b in nr['umbels']])
    O = np.array([b for a,b in nr['umbels']])
    k = np.linalg.norm(P,axis=1)<.34
    assert (P[k]@near.NN<-.03).all()
    Q = F.norm(O[k])
    tilt = np.digitize(-Q[:,2],(-.38,.36))
    turns = CH.frames(Q,rng,True)
    scales = rng.uniform(.9,1.10,len(Q))
    kinds = 3*rng.integers(0,2,len(Q))+tilt
    P = P[k]
    F.POLLEN[0] = .3
    F.anthers.cache_clear()
    @lru_cache(None)
    def model(s):
        m = F.umbel(int(s),1,detail,None,False,nst=30,tilt=F.TILT[s%3])
        return m['V'],m['F'][include(m['M'],wood)]
    for i in range(len(Q)):
        j = int(np.flatnonzero(k)[i])
        if not lo<=j<=hi:
            continue
        v,t = model(kinds[i])
        yield v@turns[i].T*scales[i]+P[i]*1e3,t


def compute(args):
    a = time.monotonic()
    nr,parts = near_forms(args.wood)
    b = lens_api()
    lens = Lens(b)
    try:
        for name,(v,t) in parts.items():
            if name=='hero_twig_low':
                continue
            lens.mesh(v,t)
        print('local',round(time.monotonic()-a,1),flush=True)
        for v,t in branches(nr,args.lo,args.hi,args.detail,args.wood):
            lens.mesh(v,t)
        lens.commit()
        print('scatter',round(time.monotonic()-a,1),flush=True)
        records={}
        for i in args.frames:
            step=2 if i<310 else 1
            tile=4 if i<304 else 2
            margin=10 if i<286 else 8 if i<305 else 6
            m=lens.expose(sampled_lens(i,args.samples,step),step,margin,tile)
            f=gaussian_filter(m.astype('f4'),max(.68, np.interp(i,[275,288,301,313,331],[2.4,1.98,1.72,1.15,.85])/step),mode='nearest')
            y,x=np.nonzero(f>.49)
            x0,y0=max(0,int(x.min())-3),max(0,int(y.min())-3)
            x1,y1=min(1920//step,int(x.max())+4),min(1080//step,int(y.max())+4)
            records[f'a{i}']=np.uint8(np.clip(np.rint(f[y0:y1,x0:x1]),0,255))
            records[f'b{i}']=np.int16([x0,y0,step])
            print(i,round(float(f.sum()/255*step**2)),round(time.monotonic()-a,2),flush=True)
    finally:
        lens.close()
    with args.out.open('xb') as f:
        np.savez_compressed(f,**records)
    print(args.out.name,args.out.stat().st_size,flush=True)

if __name__=='__main__':
    c=ArgumentParser()
    c.add_argument('out',type=Path)
    c.add_argument('--frames',nargs='+',type=int,default=list(range(275,332)))
    c.add_argument('--samples',type=int,default=128)
    c.add_argument('--lo',type=int,default=12)
    c.add_argument('--hi',type=int,default=25)
    c.add_argument('--wood',action='store_true')
    c.add_argument('--detail',type=int,default=24)
    compute(c.parse_args())
