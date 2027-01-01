"""Fetch and check the open model and walking study for this reel.

The renderer never needs a network connection. Only the actor department
uses these materials. Never bring a complete source mesh into the scene.
"""
import csv
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from . import HOME

ROOT = HOME/'patterns'
MANIFEST = Path(__file__).resolve().parents[2]/'assets'/'SOURCES.csv'


@lru_cache(None)
def sources():
    with MANIFEST.open() as f:
        return {row[0][8:]:row[4:6] for row in csv.reader(f) if row[0].startswith('arrival/')}


def checked(name):
    p = ROOT/name
    if not p.is_file():
        raise FileNotFoundError('Read heart.sunrise.HANDOFF and fetch '+name+' before rendering')
    if sha256(p.read_bytes()).hexdigest()!=sources()[name][1]:
        raise ValueError(name+' does not match the recorded digest')
    return p


def fetch():
    ROOT.mkdir(parents=True,exist_ok=True)
    for name,(url,digest) in sources().items():
        if not url and not (ROOT/name).exists():
            raise FileNotFoundError('Place the individual 100STYLE '+name+' in '+str(ROOT))
        if not (ROOT/name).exists():
            with urlopen(url,timeout=60) as f:
                data = f.read(8*1024*1024)
            if sha256(data).hexdigest()!=digest:
                raise ValueError('Check the source or fetch the file manually. '+name)
            (ROOT/name).write_bytes(data)
        checked(name)
        print('Checked',name)


if __name__=='__main__':
    fetch()
