"""Makes everything in film/cosmos/data from public sources, in the right order: python build.py
A step that finished is not done again; python build.py STEP does one step again, python build.py list names them.
Needs: numpy scipy numba opencv-python-headless pillow rasterio pyproj affine shapely duckdb h5py OpenEXR laspy[lazrs], g++ and FFTW (libfftw3-dev). About 10 GB of memory for the gravity runs, 5 GB for the rest, 32 GB of disk. The gravity run of the wide box (webB) takes about an hour on four processors. The small box (webA) clumps far more and slows down as it goes: steps 9 to 25 of its 64 took 13 minutes on two, the rest was not timed; allow a few hours. pm saves every 8 steps and goes on from there. The webA.bin in use comes from an earlier, coarser run, so a new one also needs the steps after it (halos.py, gals.py)."""
import os,shutil,subprocess,sys,time
from geo import DATA,DL,TMP,WORK
H=os.path.dirname(os.path.abspath(__file__)); os.makedirs(DATA,exist_ok=True); os.makedirs(TMP,exist_ok=True); os.makedirs(DL,exist_ok=True); T=os.environ.get('NT') or str(os.cpu_count())
def py(*a): subprocess.run([sys.executable,*a],cwd=H,check=True,env=dict(os.environ,NT=T))
def web():
    pm=os.path.join(WORK,'pm'); subprocess.run([os.environ.get('CXX','g++'),'-O3','-mavx2','-mfma','-fopenmp','-std=c++17',H+'/pm.cpp','-o',pm,'-lfftw3f_omp','-lfftw3f','-lm'],check=True)
    for n,L,seed,steps in(('webB','500','21','64'),('webA','75','8','64')):
        if not os.path.exists(DATA+n+'.bin'): subprocess.run([pm,'384','640',L,seed,steps,DATA+n+'.bin',T],check=True)
def rm(n):
    if os.path.exists(DATA+n): os.remove(DATA+n)
STEPS=dict(
    sky=lambda:shutil.copy(H+'/sky.json',DATA+'sky.json'),
    fetch=lambda:py('fetch.py'),
    ground=lambda:py('fetch_ground.py','0','1','2','3','4','5','6','w5','w6','w7','w8'),
    relief=lambda:py('relief.py'),                              # height of the land, 16 m to 4 km
    lidar=lambda:py('lidar.py','0','1','2','3','4'),            # roofs, trees and kerbs from the 2022 survey, 2.4 GB read, only what is needed is kept
    lamps=lambda:py('lamps.py'),
    photo=lambda:py('photo.py','sharp','register','match'),     # the city as an astronaut saw it: every lamp takes its strength and colour from there
    region=lambda:py('region.py'),
    # each level takes its middle from the finer one before it. The first round of 0, 1, 2 measures how strong the photograph is, level 5 needs that number, and the second round fits 1 to 4 to level 5
    city=lambda:[py('-c','import bake; bake.albedo(9)'),rm('night_L5.npy'),py('near_city.py','cars','0','1','2'),py('wide_city.py','5'),py('near_city.py','1','2','3','4'),py('wide_city.py',*'6 7 8 9 10 11'.split())],
    globe=lambda:[py('globe_maps.py','land','clouds','lights'),py('trim_far_side.py'),py('globe_height.py')],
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
