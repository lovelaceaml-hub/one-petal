"""Write the view-depth buffers for finding the same points in nearby exposures."""
from pathlib import Path
import argparse, os, subprocess
import numpy as np
from heart.measures import camera
from heart.pathtrace import ROOT

WORK=Path(os.environ['ONE_PETAL_WORK'])/'road'
LIMITS={'wall':(666,779),'giza':(756,1007),'paris':(940,1179)}
W=1920
H=1080
def values(section,f):
    origin,q,width=camera(section,f/24.)
    return np.r_[np.tan(np.deg2rad(width/2)),origin,q.ravel()]
def bins(section,thread_count,start=None,end=None):
    a,b=LIMITS[section]
    folder=WORK/section
    folder.mkdir(parents=True,exist_ok=True)
    request=folder/'raylist'
    pc=section=='paris'
    area='pc' if pc else 'wg'
    file=ROOT/'world'/area/'cache'/('paris/scene.txt' if pc else 'full/scene_'+section+'.txt')
    with request.open('w') as handle:
        print(W,H,file=handle)
        for i in range(start or a,end or b):
            p=folder/('%05d.z'%i)
            if p.exists() and p.stat().st_size==2*W*H:continue
            print(i,p,*values(section,i),file=handle)
    subprocess.run([WORK/('depth-'+area),file,request,str(thread_count)],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('name',nargs='+',choices=list(LIMITS))
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--first',type=int)
    p.add_argument('--last',type=int)
    a=p.parse_args()
    for section in a.name:
        bins(section,a.threads,a.first,a.last)
