"""Shape-only Lower Hudson survey for the missing western shore.

Retain public numeric outlines, elevations, bridge paths and ferry geometry only.
OpenFreeMap, © OpenMapTiles, © OpenStreetMap contributors (ODbL 1.0).
"""
from pathlib import Path
import gzip
import hashlib
import json
import os
import subprocess
import zipfile

import mapbox_vector_tile
import numpy as np
import shapely as sh
from shapely.geometry import shape

# A named tile release and explicit footprint allow reproducing the small
# extract without keeping an unfiltered directory of source layers.
TILES = "https://tiles.openfreemap.org/planet/20261220_080001_pt/14/{}/{}.pbf"
OUT = Path(os.environ['ONE_PETAL_WORK']) / 'nyc' / 'survey.zip'
Z = 16384
BASE = np.array([-74.04454794, 40.68926391])
UNITS = np.array([84500., 111060.])


def project(xy, x, y, scale):
    tx, ty = ((xy/scale+[x,y])/Z).T
    lon = tx*360-180
    lat = np.degrees(np.arctan(np.sinh(np.pi*(1-2*ty))))
    return (np.stack((lon,lat),axis=1)-BASE)*UNITS


def tiles():
    for i in range(4819,4823):
        for j in range(6158,6163):
            yield i,j
    for j in [6159,6160]:
        yield 4823,j


def layer(tile, key, x, y):
    rows = tile.get(key)
    if rows is None:
        return
    extent = rows['extent']
    bounds = sh.box(0,0,extent,extent)
    for record in rows['features']:
        geometry = shape(record['geometry'])
        if not geometry.is_valid:
            geometry = sh.make_valid(geometry)
        if key == 'water':
            geometry = geometry.intersection(bounds)
        if geometry.is_empty:
            continue
        world = sh.transform(geometry, lambda xy: project(xy,x,y,extent))
        yield world, record['properties']


def fetch():
    # Save only approved shapes from the tile stream. No names, labels,
    # text, other layers or full tiles enter the model or its backup.
    chunks = []
    metadata = []
    for x,y in tiles():
        buf = subprocess.check_output(['curl','-fsSL','--compressed','--retry','2',
                                       '--max-time','25',TILES.format(x,y)])
        if buf[:2] == b'\x1f\x8b':
            buf = gzip.decompress(buf)
        digest = hashlib.sha256(buf).hexdigest()
        metadata.append(f'{x},{y},{digest}')
        tile = mapbox_vector_tile.decode(buf, default_options={'y_coord_down':True})
        records = []
        for k in ('water', 'building', 'transportation', 'landcover'):
            for geometry, props in layer(tile,k,x,y):
                mode, bottom, top = '', 0, 0
                if k == 'building':
                    if props.get('hide_3d') or geometry.area < 38:
                        continue
                    bottom = props.get('render_min_height',0)
                    top = props.get('render_height',0)
                    mode = 'building'
                elif k == 'transportation':
                    if (x in (4821,4822) and y in (6160,6161) and
                            props.get('class') in ('service','path','minor','tertiary')):
                        mode = 'park_path' if props.get('class')=='path' else 'park_road'
                    elif props.get('brunnel') == 'bridge' and props.get('class') in (
                            'motorway', 'trunk', 'primary','rail','secondary'):
                        mode = 'bridge'
                    elif props.get('class') == 'pier':
                        mode = 'pier'
                    else:
                        continue
                elif k == 'landcover':
                    if props.get('class') == 'wood':
                        mode = 'wood'
                    elif x in (4821,4822) and y in (6160,6161) and props.get('class')=='grass':
                        mode = 'grass'
                    else:
                        continue
                else:
                    mode = 'water'
                geom = sh.set_precision(geometry, .02)
                if not geom.is_empty:
                    records.append([mode,bottom,top,sh.to_wkb(geom,hex=True)])
        print(x,y,len(records),flush=True)
        chunks.append([x,y,records])
    result = json.dumps(chunks,separators=(',',':')).encode('ascii')
    print('Shape digest',hashlib.sha256(result).hexdigest())
    OUT.parent.mkdir(parents=True,exist_ok=True)
    temp = OUT.with_suffix('.partial')
    with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
        for key, buf in [('shapes.json', result),('tiles.csv','x,y,sha256\n'+'\n'.join(metadata)+'\n'),
                        ('attribution.txt',__doc__+'\n'+TILES+'\nhttps://www.openstreetmap.org/copyright\n')]:
            info = zipfile.ZipInfo(key,date_time=(2026,12,20,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info,buf)
    temp.replace(OUT)


if __name__ == '__main__':
    fetch()
