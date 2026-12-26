#!/usr/bin/env python3
"""One Petal, sections "bloom" (8.9 to 22.9 s) and "ending" (70.9 to 78.75 s).
render.py --start F0 --end F1 --step K --size 640x360 --out DIR [--section bloom|ending] [--quality draft|final] [--threads N] [--spp N] [--list f,f,f]
--shutter 0 gives a still without motion blur (default .5, half the frame time). --crop x,y,w,h (fractions) renders a part of the picture for a close look."""
import sys,os,math,time,argparse
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)]
ap=argparse.ArgumentParser()
ap.add_argument('--start',type=int); ap.add_argument('--end',type=int); ap.add_argument('--step',type=int,default=1); ap.add_argument('--size',default='640x360'); ap.add_argument('--out',required=True)
ap.add_argument('--section',choices=['bloom','ending']); ap.add_argument('--threads',type=int,default=2); ap.add_argument('--spp',type=int,default=0); ap.add_argument('--list'); ap.add_argument('--force',action='store_true')
ap.add_argument('--quality',choices=['draft','final'],default='final'); ap.add_argument('--shutter',type=float,default=.5); ap.add_argument('--crop',type=lambda q:[float(x) for x in q.split(',')]); ap.add_argument('--save-blend'); a=ap.parse_args()
os.environ.setdefault('OMP_NUM_THREADS',str(a.threads)); os.environ['NUMBA_NUM_THREADS']=str(a.threads); os.environ.setdefault('NUMBA_CACHE_DIR',os.path.join(HERE,'__pycache__'))
import numpy as np, spec
RW,RH=map(int,a.size.split('x')); a.crop=a.crop and [round(v*n)/n for v,n in zip(a.crop,(RW,RH,RW,RH))]; FR=[int(x) for x in a.list.split(',')] if a.list else list(range(a.start,a.end,a.step))
SPLIT=spec.fr(spec.SECTIONS['ending'][0])-24
if a.section is None: a.section='ending' if FR and FR[0]>=SPLIT else 'bloom'
FR=[f for f in FR if f in spec.frames(a.section)]
os.makedirs(a.out,exist_ok=True); path=lambda f:os.path.join(a.out,'%05d.png'%f)
if not a.force: FR=[f for f in FR if not os.path.exists(path(f))]
if not FR: print('nothing to do'); sys.exit()
ZONES=(246,306)                                         # the same two frames as in bloom.py: there the scene is built anew for the next range of scales
if a.section=='bloom':
    G=[g for g in ([f for f in FR if lo<=f<hi] for lo,hi in zip((0,)+ZONES,ZONES+(10**6,))) if g]
    if len(G)>1: # each part in its own process, so the memory of one scene is given back before the next one is built
        import subprocess
        av=sys.argv[1:]; i=0; keep=[]
        while i<len(av):
            n=av[i].split('=')[0]; two='=' not in av[i]
            if n in ('--start','--end','--step','--list','--section'): i+=1+two
            else: keep.append(av[i]); i+=1
        for g in G:
            r=subprocess.call([sys.executable,os.path.abspath(__file__),*keep,'--section','bloom','--list',','.join(map(str,g))])
            if r: sys.exit(r)
        sys.exit()
from PIL import Image
def save(f,im):
    t=path(f)+'.tmp'; Image.fromarray(im).save(t,'PNG',compress_level=3); os.replace(t,path(f))
def rss(): return int(open('/proc/self/statm').read().split()[1])*os.sysconf('SC_PAGE_SIZE')/2**30
def trim(): # hand memory freed after the build back to the system
    import gc,ctypes; gc.collect()
    try: ctypes.CDLL('libc.so.6').malloc_trim(0)
    except OSError: pass
sec=__import__(a.section)
if a.section=='bloom' and os.path.isdir(os.path.join(HERE,'temple')): import temple; temple.attach(sec)                      # the temple and the departure live in their own folder
t0=time.time(); S=sec.Section(a,RW,RH,FR); r0=rss(); trim(); print('build %.1f s, memory %.2f to %.2f GB'%(time.time()-t0,r0,rss()),flush=True); ts=[]; cs=[]
if a.save_blend: S.save(a.save_blend)
for f in FR:
    t=time.time(); c=time.process_time(); save(f,S.frame(f)); ts.append(time.time()-t); cs.append(time.process_time()-c); print('frame %d wall %.2f s cpu %.2f s'%(f,ts[-1],cs[-1]),flush=True)
import resource; print('mean wall %.2f s, median wall %.2f s, median cpu %.2f s over %d frames, peak RSS %.2f GB'%(np.mean(ts),np.median(ts),np.median(cs),len(ts),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1048576))
sys.stdout.flush(); os._exit(0)
