"""Add the last gravity simulation to the catalogues staged by the Daylight camera."""
import argparse,json,subprocess
from pathlib import Path
from recut.space.stage import checked
def stage(archive):
    table=Path(__file__).resolve().parents[3]/'tools/cosmos.pack.json'
    member='film/cosmos/data/webB.bin'
    info=next(a for a in json.loads(table.read_text())['parts'] if member in a['files'])
    path=archive/info['name']
    checked(path,info['sha256'])
    dst=Path('structures')/Path(member).name
    dst.parent.mkdir(exist_ok=True,parents=True)
    with dst.with_suffix('.tmp').open('wb') as out:
        subprocess.run(['tar','--zstd','-xOf',path,member],stdout=out,check=True)
    checked(dst.with_suffix('.tmp'),info['files'][member]['sha256'])
    dst.with_suffix('.tmp').replace(dst)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('archive',type=Path)
    stage(ap.parse_args().archive)
