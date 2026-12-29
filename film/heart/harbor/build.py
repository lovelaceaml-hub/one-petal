"""Assemble the local harbor set from verified geometry in a single CPU process."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'

import argparse
from pathlib import Path
import numpy as np

from mesh import Mesh
from data import default_work, maps
from towers import towers
from blocks import infill
from coast import ground, roads, lawns, trees
from waterfront import decorate
from islands import treelines
from bridge import bridge


def build(work,output):
    work.mkdir(parents=True,exist_ok=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    data=maps(work)
    out=Mesh()
    areas,labels=towers(out,work)
    print('Landmarks',len(areas),out.stats(),flush=True)
    lots,tags=infill(out,data,areas)
    print('Districts',out.stats(),flush=True)
    coast=ground(out,data,work)
    grass=lawns(out,coast)
    roads(out,data,coast)
    trees(out,data,areas+lots,grass)
    treelines(out,data,areas+lots,coast)
    print('Streets, trees and islands',out.stats(),flush=True)
    decorate(out)
    bridge(out)
    print('Complete vertices and faces',out.stats(),flush=True)
    out.save(output)
    np.savetxt(work/'layout.csv',np.asarray(labels+tags),delimiter=',',
               header='id,east,north,roof_or_tip',comments='',
               fmt=['%d','%.2f','%.2f','%.2f'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--work',type=Path,default=default_work())
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    build(args.work,args.output or args.work/'city.npz')
