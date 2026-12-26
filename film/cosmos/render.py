"""One Petal, cosmos part. render.py --start F0 --end F1 --step K --size WxH --out DIR [--quality draft|final]   (global frames at 24 fps, end exclusive)"""
import argparse, glob, os, sys, json, subprocess, threading, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE)); import spec
from PIL import Image
from pathlib import Path
import tempfile
sys.path.insert(0,HERE)
from blender import pass_setup
DATA=os.path.join(os.environ['ONE_PETAL_DATA'],'cosmos') if 'ONE_PETAL_DATA' in os.environ else HERE+'/data'
def build():
    """compiles for any x86-64 with AVX2, never for this machine alone, so every machine makes the same picture"""
    exe=HERE+'/cosmos'; src=glob.glob(HERE+'/src/*')
    if not os.path.exists(exe) or os.path.getmtime(exe)<max(map(os.path.getmtime,src)):
        tmp=f'{exe}.{os.getpid()}'; subprocess.run([os.environ.get('CXX','g++'),'-O3','-mavx2','-mfma','-mf16c','-mtune=generic','-ffast-math','-fno-finite-math-only','-std=c++17','-pthread','-w',HERE+'/src/main.cpp','-o',tmp],check=True); os.replace(tmp,exe)
    j=json.load(open(DATA+'/sky.json')); e=np.array(j['earth_from_sun']); sun=-e/np.linalg.norm(e); L=[sun,j['moon_from_earth'],*j['gal'],*(j['local'][k] for k in('m31','m33','lmc','smc'))]
    rows=[' '.join('%.12g'%x for x in v) for v in L]+[' '.join('%.12g'%x for x in [p['a'],p['e'],*p['P'],*p['Q'],*p['pos']]) for p in j['planets'].values()]
    return exe,rows
def main():
    a=argparse.ArgumentParser(); f0=spec.frames('cosmos')
    a.add_argument('--start',type=int,default=f0[0]); a.add_argument('--end',type=int,default=f0[-1]+1); a.add_argument('--step',type=int,default=1); a.add_argument('--size',default='640x360'); a.add_argument('--out',required=True); a.add_argument('--threads',type=int,default=2); a.add_argument('--quality',choices=['draft','final'],default='final'); a.add_argument('--verbose',action='store_true'); a.add_argument('--list',default=''); a.add_argument('--force',action='store_true'); a=a.parse_args()
    w,h=map(int,a.size.lower().split('x')); os.makedirs(a.out,exist_ok=True); fs=[f for f in (list(map(int,a.list.split(','))) if a.list else range(a.start,a.end,a.step)) if a.force or not os.path.exists(f'{a.out}/{f:05d}.png')]
    if not fs: return
    with tempfile.TemporaryDirectory(prefix='cycles-',dir=a.out) as scratch:
        root=Path(scratch).resolve()
        for batch in pass_setup.batches(fs):
            pass_setup.prepare(batch,root,w,h,a.threads,a.quality=='final')
            expose(a,batch,w,h,root)
            for f in batch:
                (root/('disc-%05d.f16'%f)).unlink(missing_ok=True)

def expose(a,fs,w,h,root):
    # draft renders at the asked size; final renders at twice the size each way and averages four samples into every pixel: single lamps stay apart and the web loses its grain
    k=2 if a.quality=='final' else 1; rw,rh=w*k,h*k
    exe,rows=build(); la=spec.CHURCH_LATLON[0]+spec.CHURCH_ENTRANCE[1]/110950; lo=spec.CHURCH_LATLON[1]+spec.CHURCH_ENTRANCE[0]/(111320*np.cos(np.radians(la)))
    head=[la,lo,*spec.C['night'],*spec.C['street'],*spec.C['glow'],spec.SPHERE_D,12/1920,np.tan(np.radians(float(spec.hfov(54.5))/2))]
    d=.5/spec.FPS; W=lambda t:spec.SPHERE_D/float(spec.sphere_frac(t)); lines=rows+[' '.join('%.12g'%x for x in head)]+[f'{f} {f/spec.FPS:.6f} {W(f/spec.FPS):.12g} {W(f/spec.FPS-d):.12g} {W(f/spec.FPS+d):.12g} {float(spec.sphere_frac(f/spec.FPS)):.12g}' for f in fs]
    p=subprocess.Popen([exe,DATA,str(rw),str(rh),str(a.threads),'x'+('v' if a.verbose else '')+('d' if a.quality=='draft' else '')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=dict(os.environ,ONE_PETAL_GALAXIES=str(root)))
    threading.Thread(target=lambda:(p.stdin.write(('\n'.join(lines)+'\n').encode()),p.stdin.close()),daemon=True).start()
    for f in fs:
        b=p.stdout.read(rw*rh*3)
        if len(b)<rw*rh*3: sys.exit(f'renderer stopped at frame {f}, code {p.wait()}')
        im=np.frombuffer(b,np.uint8).reshape(rh,rw,3)
        if k>1:                                              # a new small dither after averaging, so dark gradients never show steps
            z=im.astype(np.uint16); z=z[::2]+z[1::2]; z=z[:,::2]+z[:,1::2]; im=np.minimum((z*64+np.random.default_rng(f).integers(0,256,z.shape,np.uint16))>>8,255).astype(np.uint8)
        im=Image.fromarray(im)
        t=f'{a.out}/.{f:05d}.{os.getpid()}.png'; im.save(t,compress_level=3); os.replace(t,f'{a.out}/{f:05d}.png')
    if p.wait():raise RuntimeError("The lens did not finish")
if __name__=='__main__': main()
