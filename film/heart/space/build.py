"""Build a local lens. All compiled files go into the scratch directory."""
import os,subprocess,sys
from pathlib import Path
src=Path(__file__).resolve().parent
film=src.parents[1]
for stem in sys.argv[1:] or ('spiral','color','volume','matter'):
    assert stem in ('spiral','color','volume','matter')
    source=src/(stem+'.cpp')
    if stem in {'volume','color'}:source=film/'recut/space'/(stem+'.cpp')
    dest=Path(stem+'.so')
    cmd=['g++','-I',film/'cosmos/src','-std=c++17','-march=x86-64-v3','-mf16c','-O3',
         '-ffast-math','-fno-finite-math-only','-fPIC','-shared','-o',dest.with_suffix('.build'),source]
    subprocess.run(cmd,check=True)
    os.replace(dest.with_suffix('.build'),dest)
