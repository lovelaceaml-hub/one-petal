"""Re-light the original flight petal as the camera and sky change.

Two flexed shapes per exposure share the same topology, UV coordinates and
transmission masks as the Blender export. All source and lens units are mm.
"""
import argparse, ctypes as C, time
import numpy as np, cv2
from functools import lru_cache
from pathlib import Path
from scipy.interpolate import PchipInterpolator
from scipy.stats import qmc
from heart.air.wind import BASE, W,H,FIRST,END,pose,turn,path,smooth,track
from heart.harbor.port import frame_list

cv2.setNumThreads(1)
CACHE=BASE/'tissue'

# Direction in camera space, strength, RGB, then the sky, ground and fill.
KEY=[
 (27.75, -.48,.72,.53,1.24, 1,.93,.78,  .46,.58,.79, .31,.29,.22, .30,.31,.36),
 (29.6,  -.55,.61,.47,1.08, 1,.9,.75,   .50,.64,.89, .26,.29,.22, .27,.28,.34),
 (31.3,  -.64,.05,.84,1.18, 1,.85,.70,  .51,.57,.79, .36,.34,.31, .22,.23,.28),
 (32.6,  -.58,.08,.85,1.20, 1,.84,.59,  .49,.58,.77, .62,.49,.31, .36,.34,.31),
 (35.6,  -.48,.58,.30,1.28, 1,.81,.58,  .43,.57,.86, .66,.45,.29, .35,.34,.32),
 (38.5,  -.52,.48,.34,.97, 1,.78,.55,   .40,.55,.82, .49,.34,.20, .33,.34,.36),
 (39.27, -.55,.37,-.24,.46,1,.71,.48,   .33,.39,.52, .36,.21,.11, .26,.23,.22),
 (40.32, -.57,.09,-.84,1.09,1,.71,.38,  .56,.55,.58, .25,.21,.18, .31,.29,.26),
 (42.55, -.44,.04,-.90,.94,1,.64,.36,   .61,.57,.50, .27,.22,.19, .27,.26,.24),
 (45.55, -.48,-.18,-.89,.84,1,.69,.43,  .57,.53,.50, .21,.17,.16, .25,.24,.21),
 (46.20, -.42,-.10,-.87,.52,1,.70,.49,  .43,.43,.47, .19,.16,.16, .20,.21,.21),
 (46.76, -.32,.25,-.90,.89,1,.72,.48,   .58,.57,.54, .24,.20,.18, .25,.24,.25),
 (48.57, -.24,.76,-.16,.83,1,.72,.47,   .36,.45,.68, .15,.23,.31, .20,.21,.27),
 (49.80, -.20,.66,-.28,.77,1,.76,.52,   .44,.57,.79, .13,.22,.31, .21,.24,.28),
 (51.66, -.26,.06,-.96,1.35,1,.77,.42,  .63,.65,.73, .25,.33,.44, .34,.31,.29),
 (54.,   -.26,.04,-.97,1.37,1,.64,.34,  .65,.62,.73, .25,.31,.42, .37,.31,.32),
 (57.56, -.28,.02,-.96,1.04,1,.47,.27,  .55,.37,.59, .19,.18,.36, .33,.23,.27),
 (60.64, -.47,-.1,-.78,.78,1,.40,.18,   .32,.22,.43, .13,.11,.19, .22,.15,.19),
 (62.44, -.97,-.22,-.25,.52,1,.38,.16,  .19,.15,.31, .09,.07,.14, .16,.10,.13),
 (65.35, -.76,-.37,.16,.18,1,.44,.24,   .08,.11,.26, .06,.05,.12, .084,.066,.10),
 (67.47, .16,-.22,-.94,.25,1,.57,.34,   .059,.084,.19,.07,.056,.10,.067,.06,.079),
 (69.68, .25,.11,-.98,.32,1,.51,.29,    .16,.15,.23, .18,.09,.11, .15,.11,.14),
 (70.78, -.24,.07,-.96,.55,1,.55,.31,   .26,.21,.26, .27,.13,.17, .19,.14,.16),
 (72.5,  -.74,.1,-.56,.19,1,.35,.23,    .07,.09,.19, .11,.075,.12,.090,.073,.10),
 (76.,   -.76,-.05,-.41,.27,1,.68,.36,  .11,.12,.22, .10,.068,.13,.091,.068,.096),
 (79.3,  -.16,-.43,-.88,.28,1,.74,.47,  .14,.14,.22, .15,.10,.09, .14,.10,.093),
 (83.7,  .46,-.41,-.65,.27,1,.47,.23,   .10,.092,.20,.11,.06,.09, .10,.07,.10),
 (85.5,  -.46,.01,-.75,.31,1,.50,.29,   .10,.093,.21,.12,.07,.10, .13,.08,.12),
 (88.,   -.63,-.18,-.62,.32,1,.57,.36,  .12,.12,.22, .12,.09,.10, .16,.105,.139),
 (89.50, -.68,-.09,-.70,.32,1,.64,.42,  .13,.12,.21, .13,.09,.12, .17,.12,.14)]
data=np.array(KEY)
shape=PchipInterpolator(data[:,0],data[:,1:],axis=0)
def norm(a):
    return np.array(a)/np.linalg.norm(a)
def illumination(t):
    a=shape(t)
    left,right=0.,0.
    city=smooth(t,60.5,65.)*(1-smooth(t,82.0,84.25))
    neon=smooth(t,66.8,68.7)*(1-smooth(t,81.23,83.45))
    lamp=smooth(t,84.3,87.8)
    def wave(k):return .52+.23*np.sin(1.9*t*k+k)+.13*np.sin(3.9*t*k)+.095*np.sin(7.2*t*k)
    left=(.089+.086*wave(.84))*city+(.111+.29*wave(1.28))*neon+.13*lamp
    right=(.057+.077*wave(.52))*city+(.13+.24*wave(1.14))*neon+.16*lamp
    dusk=smooth(t,53.,59.)*(1-smooth(t,62.1,65.))
    lift=1.-.23*(1.-smooth(t,29.,32.))-.12*smooth(t,86.8,89.45)
    return np.float32(np.r_[a[-3:]*lift,a[7:13]*lift,norm(a[:3]),a[3]*a[4:7]*lift,
                       norm([-.85,-.14,.27]),np.array([1.,.36+.29*wave(.6),.54])*left+np.array([.42,.15,.089])*dusk,
                       norm([.92,.1,.34]),np.array([.31,.61+.21*wave(.81),1.])*right+np.array([.042,.10,.24])*dusk])
@lru_cache(None)
def rays(n):
    if n<4 or n&(n-1):raise ValueError('power of two samples required')
    a=qmc.Sobol(5,seed=5874).random_base2(int(np.log2(n)))
    u=np.sqrt(a[:,3])*1.06
    chi=2*np.pi*a[:,4]
    a[:,3]=u*np.cos(chi)
    a[:,4]=u*np.sin(chi)
    return np.ascontiguousarray(a,'f4')
def box(i):
    x,y,w=pose(i/24.)
    side=int(np.ceil((w*W*1.77+28.)/2.))*2
    return round(x*W-side/2),round(y*H-side/2),side

@lru_cache(None)
def response():
    # Use the same film shoulder and color transform as the original lens.
    import importlib.util
    spec=importlib.util.spec_from_file_location('film_response',Path(__file__).parents[2]/'bloom/film.py')
    film=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    return film.film
def print_light(arr):
    c=response()(arr,.42)
    return np.float32(c)

def unit(a):
    return a/np.maximum(1.e-15,np.linalg.norm(a,axis=1,keepdims=True))
def ramp(r,a,b):
    u=np.clip((r-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)

def skin(vertices,t):
    """Fair the small area where the ripple's angle is undefined.

    The approved bend is affine in sheet depth. Moving a point 1 mm in
    depth gives the direction of the normal after the bend, independent
    of the surface ripple. Rebuild the smooth sheet from these directions
    only at the claw. Leave the motion solver and contact grid alone.
    """
    out=track.PM.bend(vertices,t)
    if track.PM.at('ripple',t)==0: return out
    radius=np.hypot(vertices[:,0]+7.,vertices[:,1])
    inside=radius<1.90
    if not np.any(inside): return out
    x,y,z=vertices[inside].astype(float).T
    def normal(points):
        upper=points.copy()
        upper[:,2]+=1.
        return track.PM.bend(upper,t)-track.PM.bend(points,t)
    # Integrate the long curve at the same stations as the original bend.
    stations=np.linspace(-1.35*track.PM.L,1.35*track.PM.L,400)
    h=stations[1]-stations[0]
    N=normal(np.column_stack((stations,0*stations,0*stations)))
    tangent=unit(np.column_stack((N[:,2],0*stations,-N[:,0])))
    arc=np.cumsum(tangent,axis=0)*h
    center=np.column_stack([np.interp(x,stations,c)-np.interp(0.,stations,c) for c in arc.T])
    # Across the claw the sheet has constant cupping curvature. The
    # difference of normals divided by curvature is the chord of that arc.
    pair=normal(np.array([[-7.,0.,0.],[-7.,1.,0.]]))
    angle=np.arctan2(-pair[:,1],np.hypot(pair[:,0],pair[:,2]))
    curvature=angle[1]-angle[0]
    if abs(curvature)<1.e-9: raise ValueError('Degenerate petal curvature')
    base=normal(np.column_stack((x,0*x,0*x)))
    face=track.PM.bend(np.column_stack((x,y,z+1.)),t)-out[inside]
    smooth=center+(base-face)/curvature+z[:,None]*face
    out[inside]+=(smooth-out[inside])*(1-ramp(radius[inside],.60,1.90))[:,None]
    return out

class Exposure:
    def __init__(self):
        M=np.load(BASE/'hero.npz')
        self.xyz=M['xyz']
        self.ix=M['f']
        self.cell=M['surface']
        self.light=C.CDLL(str(BASE/'air.so'))
        I,P=C.c_int,C.c_void_p
        self.light.setup.restype=P
        self.light.setup.argtypes=[I,I,P,P]
        self.light.expose.restype=I
        self.light.expose.argtypes=[P,P,P,P,I,I,I,I,P,P]
        self.light.drop.argtypes=[P]
        self.light.drop.restype=None
        assert self.cell.shape==(len(self.xyz),11)
        self.obj=self.light.setup(len(self.xyz),len(self.ix),self.ix.ctypes.data,self.cell.ctypes.data)
    def close(self):
        self.light.drop(self.obj)
    def frame(self,i,samples=16):
        t=i/24.
        x,y,w=box(i)
        lamp=illumination(t)
        assert lamp.shape==(27,)
        length=.385+.052*smooth(t,57.,63.)
        times=t+np.array([-1,1])*length/48
        camera=np.ascontiguousarray([path(s) for s in times],dtype='f4')
        assert camera.shape==(2,13)
        coords=np.ascontiguousarray([skin(self.xyz,turn(s)/24) for s in times],dtype='f4')
        surface=np.zeros((w,w,4),'f4')
        err=self.light.expose(self.obj,camera.ctypes.data,coords.ctypes.data,lamp.ctypes.data,
             x,y,w,samples,rays(samples).ctypes.data,surface.ctypes.data)
        if err:raise RuntimeError(('flight',i,err))
        a=surface[:,:,3]
        before=cv2.GaussianBlur(a,(0,0),.84)
        # Keep hard contours, soften noise in defocused and moving edges.
        alpha=.60*a+.40*before
        if np.max(alpha[[0,-1]])>.04 or np.max(alpha[:,[0,-1]])>.04:raise ValueError(('clipped petal',i))
        y0,x0=np.nonzero(alpha>.0019)
        x1,x2=int(x0.min())-1,int(x0.max())+2
        y1,y2=int(y0.min())-1,int(y0.max())+2
        if x1<0 or y1<0 or x2>w or y2>w:raise ValueError(('edge',i))
        rgb=surface[:,:,:3]*a[:,:,None]
        rgb=cv2.GaussianBlur(rgb,(0,0),.49)/np.maximum(cv2.GaussianBlur(a,(0,0),.49),.0005)[:,:,None]
        col=print_light(rgb[y1:y2,x1:x2])
        out=np.zeros_like(surface)
        out[y1:y2,x1:x2,:3]=col
        out[:,:,3]=alpha
        return np.uint8(np.clip(out*255.+.5,0,255))[:,:,[2,1,0,3]]
def render(ids,folder,spp):
    folder.mkdir(parents=True,exist_ok=True)
    lens=Exposure()
    try:
        for i in ids:
            if not FIRST<=i<=END:raise ValueError(i)
            name=folder/('%05d.png'%i)
            if name.exists():continue
            t0=time.monotonic();cpu=time.process_time()
            out=lens.frame(i,spp)
            temp=name.with_suffix('.tmp.png')
            if not cv2.imwrite(str(temp),out,[cv2.IMWRITE_PNG_COMPRESSION,2]):raise RuntimeError(name)
            temp.replace(name)
            mask=out[:,:,3]>127
            print(i,len(out),mask.sum(),np.round(out[mask,:3].mean(0)).astype(int),
                'wall %.3f cpu %.3f'%(time.monotonic()-t0,time.process_time()-cpu),flush=True)
    finally:lens.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('frames',nargs='+')
    p.add_argument('--out',type=Path,default=CACHE)
    p.add_argument('--samples',type=int,default=16)
    args=p.parse_args()
    render(frame_list(args.frames),args.out,args.samples)
