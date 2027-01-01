"""Rebuild the first flower holdout with the shot's lens and Blender forms.

Use the Blender Python environment with film/bloom before film in PYTHONPATH.
Run separately from the compositor so it owns the original scene module names.
"""
import argparse
import ctypes as ct
import os
from functools import lru_cache
from pathlib import Path
import time

import bpy
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import qmc

import bloom
import flight
import flora
import near
import ptex
from recut.timing import source

PTR = ct.c_void_p
INT = ct.c_int
HERE = Path(__file__).resolve().parent
W, H = 1920, 1080
FIRST, RELEASE, STOP = 225, 270, 346
TISSUE = 240

def lens_api():
    lib=ct.CDLL(str(Path(os.environ.get('ONE_PETAL_LENS',HERE/'lens.so')).resolve()))
    for name,r,args in [
        ('make_surface',PTR,[]),('free_surface',None,[PTR]),
        ('add_mesh',ct.c_bool,[PTR,INT,INT,INT,PTR,PTR]),
        ('build_scene',ct.c_bool,[PTR]),
        ('expose',INT,[PTR,PTR,INT,INT,INT,INT,INT,INT,PTR])]:
        call=getattr(lib,name)
        call.argtypes=args
        call.restype=r
    return lib

class Lens:
    def __init__(self,api):
        self.api=api
        self.s=self.api.make_surface()
        if not self.s:
            raise RuntimeError('No Embree surface')

    def mesh(self,verts,quads):
        verts=np.ascontiguousarray(verts, dtype='f4').reshape(-1,verts.shape[-2],3)
        tris=np.ascontiguousarray(quads[:,(0,1,2,0,2,3)],dtype='u4').reshape(-1,3)
        if tris.max()>=verts.shape[1] or not np.isfinite(verts).all():
            raise ValueError('Bad mesh')
        if not self.api.add_mesh(self.s,verts.shape[1],len(tris),len(verts),
                                 verts.ctypes.data,tris.ctypes.data):
            raise RuntimeError('Embree mesh creation failed')

    def commit(self):
        if not self.api.build_scene(self.s):
            raise RuntimeError('Embree build failed')

    def expose(self,samples,step,margin,tile=6):
        out=np.empty((H//step,W//step),'u1')
        if (samples.ndim!=2 or samples.shape[1]!=15 or not samples.flags.c_contiguous
                or samples.dtype!=np.float32 or len(samples)<5 or (len(samples)-1)%4
                or W%tile or H%tile or tile%step or margin<1):
            raise ValueError('Check the lens samples and tile dimensions')
        self.api.expose(self.s,samples.ctypes.data,(len(samples)-1)//4,
                        W,H,tile,margin,step,out.ctypes.data)
        return out

    def close(self):
        if self.s:
            self.api.free_surface(self.s)
            self.s=None

def blossom():
    """Stem, cup, centre and four remaining petals in the actual flower frame."""
    rot,pos=near.hero_pose()
    flora.POLLEN[1]=False
    flora.anthers.cache_clear()
    mesh=flora.Mesh()
    flora.flower(mesh,0,hero=True,hi=2,skip=(0,),ns=[180]*5)
    flower=mesh.pack()
    yield flower['V']@rot.T+1000*pos, flower['F']
    # Advance the seed past the bud scales, exactly as in near.build.
    rng=np.random.default_rng(12)
    flora.scales(flora.Mesh(),rng,1)
    axis=rot[:,2]
    node=pos-.0302*axis+near.w(.001,-.0035,-.002)
    tip=(pos-axis*.0074-node)*1000
    m=flora.Mesh()
    flora.stalk(m,tip,flora.norm(axis+near.w(.15,.25,.1)),rng,2,axis=axis)
    stalk=m.pack()
    yield stalk['V']+1000*node,stalk['F']

@lru_cache(4)
def anchored(frame):
    """Use the flower lens up to the moment the separate flight layer starts."""
    t=frame/24
    pos,rot=flight.world(t,bloom.lens(frame))
    return flight.body(t,TISSUE)@rot.T+1000*pos

def first_petal(lens,i):
    base=anchored(i)
    verts=np.stack((base*.75+anchored(i-1)*.25,base,base*.75+anchored(i+1)*.25))
    lens.mesh(verts,flight.forms(TISSUE)[0]['F'])

@lru_cache(6)
def camera(frame):
    p,r,u,f,angle,focus,aperture=bloom.pose(frame/24.)
    scale=2000*focus*np.tan(np.deg2rad(angle)/2)/W
    return np.stack(((p-bloom.P0)*1000, r*scale, -u*scale, f*(1000*focus),
                     r*(500*aperture),u*(500*aperture)))

def sampled_lens(i,n,step):
    # A deterministic low-discrepancy disk, shutter and pixel sequence, with
    # the same four patterns in every exposure to avoid wandering noise.
    if n<1 or n&(n-1): raise ValueError('Use power of two sample counts')
    rays=qmc.Sobol(5,seed=731,scramble=True).random_base2(int(np.log2(n))+2)
    if len(rays)!=4*n: raise ValueError('Use power of two sample counts')
    rays=np.vstack(([.5,.5,.5,0,0],rays))
    time=rays[:,0]
    clock=source(i)+.5*(time-.5)
    j=np.floor(clock).astype(int)
    k=(clock-j)[:,None,None]
    data={f:camera(f) for f in range(j.min(),j.max()+2)}
    p,dx,dy,forward,right,up=(
        np.stack([data[f] for f in j])*(1-k)+np.stack([data[f+1] for f in j])*k
    ).transpose(1,0,2)
    phi=rays[:,4:5]*(2*np.pi)
    offset=(np.cos(phi)*right+np.sin(phi)*up)*np.sqrt(rays[:,3:4])
    aim=forward-offset-dx*(W*.5)-dy*(H*.5)
    return np.ascontiguousarray(np.column_stack((p+offset,dx,dy,aim,time,(rays[:,1:3]-.5)*step)),dtype='f4')

def bake(args):
    ptex.CACHE=str(args.cache)
    if not (args.cache/'relief_00.png').is_file():
        raise FileNotFoundError('Missing hero relief_00.png')
    # The four surrounding petals retain modeled fold and edge relief.
    # Fine relief between internal veins cancels out of their outer silhouette.
    for i in range(1,10):
        ptex._RL[i]=np.full((2,2),.5,np.float32)
    api=lens_api()
    fixed=list(blossom())
    shared=Lens(api)
    for v,q in fixed:shared.mesh(v,q)
    shared.commit()
    records={}
    t0=time.monotonic()
    for i in args.frames:
        if not FIRST<=i<STOP:raise ValueError('Opening frame outside shot')
        if i<246: continue
        lens=shared
        if i<RELEASE:
            lens=Lens(api)
            for v,q in fixed:lens.mesh(v,q)
            first_petal(lens,i)
            lens.commit()
        # Use a denser scout lattice as the departing blossom shrinks.
        step=args.step if i<309 else 1
        n=args.samples
        tile=6 if i<296 else 3 if i<309 else 2 if i<326 else 1
        if tile%step:tile=4
        a=lens.expose(sampled_lens(i,n,step),step,7 if i<279 else 4,tile)
        if lens is not shared:lens.close()
        blur=1.4 if i<270 else 1.2 if i<286 else .85 if i<305 else .72
        alpha=gaussian_filter(a.astype('f4'),blur/step,mode='nearest')
        area=alpha.sum()/255*step**2
        if alpha.min()>254.9: continue
        y,x=np.where(alpha>=.5)
        if not len(x):
            records[f'z{i}']=np.array([0],dtype='u1')
            continue
        x0,y0=max(0,int(x.min())-5),max(0,int(y.min())-5)
        x1,y1=min(W//step,int(x.max())+6),min(H//step,int(y.max())+6)
        records[f'b{i}']=np.array([x0,y0,step],dtype='i2')
        records[f'a{i}']=np.uint8(np.rint(alpha[y0:y1,x0:x1]))
        print(i,round(float(area)),[x0*step,y0*step,x1*step,y1*step],round(time.monotonic()-t0,1),flush=True)
    shared.close()
    records['clock']=np.asarray(args.frames,dtype='i2')
    with args.output.open('xb') as handle:np.savez_compressed(handle,**records)
    print(args.output.name,args.output.stat().st_size,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('cache',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--frames',type=lambda s:list(map(int,s.split(','))),default=list(range(FIRST,STOP)))
    cli.add_argument('--samples',type=int,default=64)
    cli.add_argument('--step',type=int,default=1,choices=(1,2))
    bake(cli.parse_args())
