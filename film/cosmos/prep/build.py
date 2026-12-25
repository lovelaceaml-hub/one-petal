"""Makes everything in film/cosmos/data from public sources, in the right order: python build.py
A step that finished is not done again; python build.py STEP does one step again, python build.py list names them.
Needs: numpy scipy numba opencv-python-headless pillow rasterio pyproj affine shapely duckdb h5py OpenEXR, g++ and FFTW (libfftw3-dev). About 10 GB of memory for the gravity runs, 5 GB for the rest, 25 GB of disk."""
import os,shutil,subprocess,sys,time
from geo import DATA,DL,TMP,WORK
H=os.path.dirname(os.path.abspath(__file__)); os.makedirs(DATA,exist_ok=True); os.makedirs(TMP,exist_ok=True); os.makedirs(DL,exist_ok=True); T=os.environ.get('NT') or str(os.cpu_count())
def py(*a): subprocess.run([sys.executable,*a],cwd=H,check=True,env=dict(os.environ,NT=T))
def web():
    pm=os.path.join(WORK,'pm'); subprocess.run([os.environ.get('CXX','g++'),'-O3','-mavx2','-mfma','-fopenmp','-std=c++17',H+'/pm.cpp','-o',pm,'-lfftw3f_omp','-lfftw3f','-lm'],check=True)
    for n,L,seed,steps in(('webB','500','21','44'),('webA','75','8','48')):
        if not os.path.exists(DATA+n+'.bin'): subprocess.run([pm,'384','640',L,seed,steps,DATA+n+'.bin',T],check=True)
STEPS=dict(
    sky=lambda:shutil.copy(H+'/sky.json',DATA+'sky.json'),
    fetch=lambda:py('fetch.py'),
    ground=lambda:py('fetch_ground.py','0','1','2','3','4','5','6','w5','w6','w7','w8'),
    lamps=lambda:py('lamps.py'),
    region=lambda:py('region.py'),
    city=lambda:[py('bake.py',str(k),str(k)) for k in range(12)],
    globe=lambda:[py('globe_maps.py','land','clouds','lights'),py('trim_far_side.py')],
    solar=lambda:py('solar.py'),
    stars=lambda:py('stars.py'),
    galaxy=lambda:[py(x) for x in('m83_align.py','milkyway.py','sunside.py','sprites.py','near.py')],
    web=web,
    places=lambda:[py('halos.py'),py('gals.py')])
if __name__=='__main__':
    a=sys.argv[1:]
    if a==['list']: print(*STEPS); sys.exit()
    for n in a or STEPS:
        m=os.path.join(WORK,'done_'+n)
        if not a and os.path.exists(m): continue
        t=time.time(); print('==',n,flush=True); STEPS[n](); open(m,'w').write('ok'); print('== %s %.0f s'%(n,time.time()-t),flush=True)
