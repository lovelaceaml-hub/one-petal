"""Compile the three components of the camera without changing the scene source."""
import sys,os,subprocess
from pathlib import Path
root=Path(os.environ.get('PETAL_FILM',Path(os.environ['F'])/'film'))
src=root/'cosmos/src'
for stem in ('spiral','color','volume'):
    subprocess.run(['g++','-I',src,'-std=c++17','-march=x86-64-v3','-mf16c','-O3','-ffast-math','-fno-finite-math-only','-fPIC','-shared','-o',stem+'.so',Path(__file__).with_name(stem+'.cpp')],check=True)
