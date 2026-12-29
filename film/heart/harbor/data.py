"""Fetch only the public model bytes and the numeric map fields in the manifests."""
import csv
import hashlib
import json
import os
from pathlib import Path
import zipfile
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
ORIGIN=np.array([-74.04454794,40.68926391])
FACTOR=np.array([84500.,111060.])
REGISTRY='https://immersivemap.dev/api/models/files/'
MAP_SHA='1f111564552fefd440ef23ce7ddbaf3fa0e6c75b5b5b6a6182a2b1741e921cbe'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def rows(file):
    with (HERE/file).open(newline='') as stream:
        return list(csv.DictReader(stream))


def coords(p):
    return (np.asarray(p)-ORIGIN)*FACTOR


def read_shape(record):
    source=sh.from_geojson(json.dumps(record['the_geom']))
    return sh.transform(source,coords)


def download(url,size):
    import requests
    with requests.get(url,timeout=90,stream=True) as response:
        if response.status_code!=200:
            raise OSError('Public source returned HTTP '+str(response.status_code))
        return response.raw.read(size+1,decode_content=True)


def verified(path,expected,source,size=12_000_000):
    b=path.read_bytes() if path.is_file() else source()
    if len(b)>size or digest(b)!=expected:
        raise ValueError(f'Checksum failed for {path.name}. Restore the approved source snapshot.')
    if not path.is_file():
        path.parent.mkdir(exist_ok=True,parents=True)
        tmp=path.with_suffix('.partial')
        tmp.write_bytes(b)
        tmp.replace(path)
    return b


def maps(work):
    # A snapshot of the city's changing data lives with the private set.
    # Extract only the nine known filenames, each checked independently.
    archive=work/'maps.zip'
    if archive.is_file() and digest(archive.read_bytes())!=MAP_SHA:
        raise ValueError('Unexpected map capture')
    out={}
    for row in rows('maps.csv'):
        k=int(row['id'])
        path=work/'data'/f'{k:03d}.json'

        def fetch():
            if archive.is_file():
                with zipfile.ZipFile(archive) as z:
                    return z.read(path.name)
            return download(row['url'],12_000_000)
        out[k]=json.loads(verified(path,row['sha256'],fetch))
    return out


def glb(buf):
    """Read the position streams of these particular unindexed CC0 meshes."""
    stop=20+int.from_bytes(buf[12:16],'little')
    h=json.loads(buf[20:stop])
    assert len(h['meshes'])==len(h['nodes'])==1
    for primitive in h['meshes'][0]['primitives']:
        attr=h['accessors'][primitive['attributes']['POSITION']]
        view=h['bufferViews'][attr['bufferView']]
        assert 'indices' not in primitive and attr['type']=='VEC3' and attr['componentType']==5126
        assert view.get('byteStride',12)==12
        offset=stop+8+view.get('byteOffset',0)+attr.get('byteOffset',0)
        v=np.frombuffer(buf,'<f4',attr['count']*3,offset).reshape(-1,3,3)
        # East, up and south become east, north and up.
        p=v[:,:,[0,2,1]]*np.float32([1,-1,1])
        mat=h['materials'][primitive['material']]
        rgb=np.array(mat['pbrMetallicRoughness']['baseColorFactor'][:3])*255.
        yield p,mat['name'],rgb


def landmarks(work):
    for row in rows('meshes.csv'):
        k=int(row['id'])
        path=work/'models'/f'{k:03d}.glb'
        sha,size=row['sha256'],int(row['bytes'])
        buf=verified(path,sha,lambda:download(REGISTRY+sha+'.glb',size),size)
        yield k,float(row['east']),float(row['north']),list(glb(buf))


def default_work():
    return Path(os.getenv('ONE_PETAL_WORK','.'))/'ny'
