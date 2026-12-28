"""Collect Journey sources, visual references and inherited credits privately."""
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile
import json
import re

from heart.journey.sources import CREDIT, PACKS, MASTER, MIX, ROOT, digest, recover

# A link destination can contain parentheses in an image title.
HREF = re.compile(r'\[([^\[\]\n]+)\]\((https://(?:[^\s()]|\([^\s()]*\))+)\)')
WEST_NOTES = '4c9f5c6efa779271f64252ced3d71ccce33b2d41df37e324dd62e463de7141d8'
LOOKS = {
    'island': 'Liberty Island, landing and seawall',
    'bronze': 'Figure, drapery and colour of the metal',
    'cove': 'Lower Manhattan, north and south coves',
    'harbor': 'North Cove and the edge of the river',
    'coast': 'Battery Park City, heights and orientation',
    'strip': 'The Las Vegas lake, streets and buildings',
    'lights': 'Distribution of the light across the lake',
}
UNITS = {
    'liberty': 'Liberty Island and the statue',
    'harbor': 'The two banks of the Hudson',
    'strip': 'The boulevard and the lake',
}
COVER = """ONE PETAL    /    JOURNEY
Film credits and sources    •    Private studio copy

Created using Blender.

Picture     1920 × 1080    •    24 frames a second    •    02:42
Sound       48 kHz stereo    •    24-bit source mix
Edition     Journey, from East to West

The flower folds as it crosses the water. A glint on the raised torch gives
way to the last light in the office windows. Across the glass, that light
finds the fountains. At the end, one person waits for another to catch up.

Picture and sound

01    Keep the original film clock. Preserve the opening, the temple, the
      route through China, Egypt, France and the sea. The faint grains
      leave the moving flower edge and drift with the wind. Read the
      detailed timing and wind settings in the studies and shot records.

02    New York. The posed figure adapts the credited bronze in the New
      York Harbor section below. Further changes include the face, hair,
      robe, crown glass, lattice and copper finish. The fort, stairs and
      terraces use the credited base with new stonework and gallery.
      The island, two riverbanks, ferry terminal and city lights combine
      measured geometry with reconstruction for the film.

03    Las Vegas. The surveyed district has additional modeled terraces,
      bridges, light fittings and glazing. The fountains, mist, reflections,
      vehicle lighting and room patterns are animated or shaded in 3D.
      Follow the matched turn from the lake to the preserved aerial.

04    At the church, the television uses the supplied WE DO exterior
      shots in the room. The film retains its own mix. Those pictures
      remain subject to their original rights. Keep the film private.

05    The galaxy and heart use the existing computed star and matter
      fields and Blender lighting. No telescope photograph supplies
      the galaxies. Earlier astronomy and map notices below include
      materials for Earth, the Moon, other bodies and earlier editions.
      Light moves across the stationary line in the heart.

06    The return uses the original church, vehicle layout, day lighting
      and flower. Thirteen independently timed figures use the credited
      body and motion inputs. The new pauses, glances, greetings and
      foot placements are part of this performance. The background
      stays soft through contact. The flower and lettering stay clear.

07    The approved East to West stereo recording and its captions are
      retained. The two parts of the directional line begin at 67.805
      and 70.893 seconds. The mix, source recordings and other media
      stay in the private library. Retain the existing usage notices.

Blender and Cycles supply scenes, geometry and rendered layers. The city
passes also use a custom renderer with Intel Embree. The film combines
these layers with simulated water, light and the original moving foreground.
Scene detail, distance, lighting and activity are artistic interpretations.

Reference views

Use the views to check silhouettes, positions, perspective and lighting.
The production review used published Google Maps satellite views, a
Google-hosted map of Manhattan and additional photographs. Live Google
Maps navigation was unavailable. Direct Maps links are for later inspection.
No reference screenshot or photograph is projected into the new city
shots. Geometry inputs and the earlier film have their own notices below.
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def references(links):
    found=set()
    def add(label, url):
        parsed=urlparse(url)
        require(parsed.scheme=='https' and parsed.netloc and not parsed.username,
                'Non-public address in references')
        require(not parsed.hostname.endswith(('googleusercontent.com','googleapis.com'))
                and parsed.hostname not in ('docs.google.com','drive.google.com'),
                'Use only public visual references')
        require(url.count('(')==url.count(')') and not re.search(r'\s',url),
                'Truncated or invalid reference')
        if parsed.hostname=='commons.wikimedia.org' and '/wiki/File' in parsed.path:
            require(parsed.path.lower().endswith(('.jpg','.jpeg','.webp','.png','.tif','.svg')),
                    'Incomplete Commons image title')
        if url in found:
            return []
        found.add(url)
        return ['',label.strip().capitalize() if label.islower() else label.strip(),url]
    result=[]
    for k,name in LOOKS.items():
        result.extend(add(name,links[k]))
    for unit,title in UNITS.items():
        content=(ROOT/'film/heart/journey'/unit/'HANDOFF.md').read_text()
        result+=['','',title]
        matches=HREF.findall(content)
        require(len(matches)==content.count('](https://'),'Inspect complex link destination')
        for name,url in matches:
            result.extend(add(name,url))
    require(len(found)>=28,'Reference list incomplete')
    return result,len(found)


def collect(west,scenes,links,output):
    require(not output.resolve().is_relative_to(ROOT),'Keep the ledger outside the checkout')
    require(output.suffix=='.txt','Use a plain text output')
    old=west/'Finishing/Production notes and sources.txt'
    require(digest(old)==WEST_NOTES,'Check earlier credit file')
    require(digest(west/'One Petal - West Master.mp4')==MASTER,'Check earlier master')
    require(digest(west/'One Petal - West.wav')==MIX,'Check earlier mix')
    recover(scenes)
    body=old.read_text()
    extra,count=references(json.loads(links.read_text()))
    data=[COVER.rstrip(),*extra,'','','Editable scenes    /    Additional notices']
    for group,(name,_) in PACKS.items():
        with ZipFile(scenes/name) as z:
            data+=['',Path(name).stem,'',z.read(CREDIT).decode().rstrip()]
            if group=='harbor':
                source=z.read('Harbor notes and sources.txt').decode().split('## New York Harbor',1)[1]
                require(source.strip() in body,'Harbor notices are missing')
    data+=['','','ARCHIVE    /    EAST TO WEST AND EARLIER EDITIONS','',
           'Original credits, sources and production notes follow in their existing',
           'wording. Dates, version names and earlier shot settings belong to those',
           'editions. Retain these notices with any copies or adaptations.',
           '',body.rstrip()]
    payload=('\n'.join(data)+'\n').encode()
    require(payload.endswith(old.read_bytes().rstrip()+b'\n'),'Archived notice differs')
    with output.open('xb') as file:
        file.write(payload)
    require(output.read_bytes()==payload,'Readback mismatch')
    print('Checked',count,'reference addresses, three scene notices and earlier credits')
    print('SHA-256',digest(output))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for arg in ('west','scenes','links','output'):
        cli.add_argument(arg,type=Path)
    collect(**vars(cli.parse_args()))
