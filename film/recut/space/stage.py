"""Read only the numerical views and catalogues needed for the slow camera."""
import argparse,hashlib,json,os,shutil,subprocess,tarfile
from pathlib import Path
VIEWS={
    'cosmos.f91e2cb4.01618-01657.1.993.40.158167040.tar':'9fdf02db7c0da3c1df0a6529ebfb3ee8794b3fbff1254b0421442e70af25219a',
    'cosmos.f91e2cb4.01658-01697.1.454.40.106792960.tar':'4ae15a2aa02c1cde4c31028b59958f0870686fba81e3bd76f9f1b58a6f47402d',
    'cosmos.f91e2cb4.01698-01717.1.24.20.34437120.tar':'b17393ff4267f69d41eee5616d6848ef86fd612d98dd1fc498d8d2708a26971f',
}
NEED={'gals.f32','stars.npy'}
def digest(f):
    with f.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
def checked(path,expected):
    if not path.is_file() or digest(path)!=expected:raise ValueError('Need the original '+path.name)
def inputs(root,assets):
    data=Path('structures');data.mkdir(exist_ok=True)
    shots=Path('numeric');shots.mkdir(exist_ok=True)
    for part in json.loads((root/'tools/cosmos.pack.json').read_text())['parts']:
        files={path:info for path,info in part['files'].items() if path in {'film/cosmos/data/'+n for n in NEED}}
        if not files:continue
        archive=assets/part['name']
        checked(archive,part['sha256'])
        for path,info in files.items():
            f=data/Path(path).name
            with f.open('wb') as output:subprocess.run(['tar','--zstd','-xOf',archive,path],stdout=output,check=True)
            checked(f,info['sha256'])
    if not all((data/n).exists() for n in NEED):raise ValueError('The catalogue is incomplete')
    for name,sha in VIEWS.items():
        path=assets/name
        checked(path,sha)
        with tarfile.open(path) as tf:
            for item in tf:
                key=Path(item.name)
                if not item.isfile() or key.suffix!='.png' or not key.stem.isdigit():continue
                i=int(key.stem)
                # The old imagery is excluded. Only the simulation remains by this point.
                if 1630<=i<=1707:
                    with tf.extractfile(item) as src,(shots/('%05d.png'%i)).open('wb') as dst:shutil.copyfileobj(src,dst)
    if not all((shots/('%05d.png'%i)).exists() for i in range(1630,1708)):raise ValueError('Incomplete light cone')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('assets',type=Path)
    a=ap.parse_args()
    inputs(Path(os.environ['F']),a.assets)
