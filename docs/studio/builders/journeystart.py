"""One page for the private Journey folder. Use the same frames as the guide."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re
from urllib.parse import urlparse

import journeyatlas as page

CHAPTERS=(
    ('00:00.00','One petal'),
    ('00:26.06','Mountains to seas'),
    ('00:53.06','East to West'),
    ('01:13.12','Las Vegas'),
    ('01:29.01','One open door'),
    ('01:45.00','Earth to the heart'),
    ('02:21.18','Come and see'),
)
THUMBS=((319,'The first turn'),(1462,'Liberty Island'),(1818,'On the Strip'),(3258,'God is love.'))


def index(frames,addresses,output,proof=False):
    if output.exists() or output.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError('Use a fresh private output')
    refs=json.loads(addresses.read_text())
    report=json.loads((frames/'images.json').read_text())
    if (report['proof']!=proof or (not proof and report['base']==report['master'])
            or not re.fullmatch('[0-9a-f]{64}',report['master'])):
        raise ValueError('Use the joined master for release')
    def still(i):
        src=frames/f'{i:05d}.jpg'
        if sha256(src.read_bytes()).hexdigest()!=report['frames'][src.name]:
            raise ValueError(('Changed image',i))
        return src
    def link(x,y,title,key,width,shade='sea',pt=10.5):
        if not proof and key not in refs:
            raise ValueError(('Missing address',key))
        url=refs.get(key,refs['plan'])
        u=urlparse(url)
        if (u.scheme!='https' or u.hostname not in ('drive.google.com','docs.google.com')
                or u.username or u.password):
            raise ValueError('Use private library addresses')
        if not proof and (key=='film' or key.startswith('ch') or key=='guide') and '/file/d/' not in u.path:
            raise ValueError(('Use direct file',key))
        return page.link(x,y,title,url,width,shade,pt)
    page.COLORS.update(cream='FAF6EE',sea='16545A',tea='9B472F',rule2='D5D6CB',grey='486369')
    page.start(output,'One Petal   /   Journey')
    page.doc.bookmarkPage('home')
    page.doc.addOutlineEntry('One Petal','home')
    page.box(0,0,994,710,'cream')
    page.box(0,0,994,272,'navy')
    # The flower rests in light to the right of the opening name.
    page.image(still(3512),510,0,484,272.25)
    page.label(42,42,'One Petal    /    Journey' if not proof else 'Layout study    /    Earlier picture','orange',9.1,427)
    page.txt(39,128,'One Petal','Serif',72,'paper',432)
    page.txt(43,165,'“One petal, on its way to you.”','Serif',21,'paper',425)
    page.txt(43,197,'2 min 42 sec     /     1920 × 1080     /     24 fps','Body',11.2,'pale',435)
    link(43,239,'Play the film','film',151,'paper',14.7)
    link(195,239,'Read the script','script',144,'pale',11.3)
    link(349,239,'Film credits','credits',112,'pale',11.3)
    page.label(42,308,'Chapters with sound','tea',9.2,352)
    page.label(393,308,'Behind the pictures','tea',9.2,366)
    for j,(clock,title) in enumerate(CHAPTERS):
        y=344+40*j
        page.txt(42,y,clock,'Clock',11,'grey',96)
        link(144,y,title,f'ch{j+1:02d}',190,'ink',11.6)
        if j<6:
            page.line(42,y+16,337,y+16,'rule2')
    page.txt(42,618,'The last two digits count frames.','Body',10.1,'grey',290)
    page.txt(42,634,'Each second has 24 frames, from 00 to 23.','Body',10.1,'grey',290)
    page.line(363,309,363,634,'rule2')
    for j,(i,caption) in enumerate(THUMBS):
        x=393+141*j
        page.image(still(i),x,327,135,75.9375)
        page.txt(x,420,caption,'Body',10.4,'ink',134)
    for j,(heading,cards) in enumerate((
        ('Study the edit',(('22 illustrated studies','guide'),('Camera atlas','atlas'),('Motion tests','studies'),('Gallery','gallery'))),
        ('Plan another film',(('Shot plan','plan'),('Technique library','field'),('Studio register','register'),('Earlier edition','west'))),
        ('Open the sources',(('3D scenes','sources'),('Arrival motion','people'),('Sound and captions','sound'),('Finishing files','archive'))))):
        x=393+192*j
        page.txt(x,475,heading,'Serif',18.2,'ink',177)
        for k,(label,key) in enumerate(cards):
            link(x,507+k*29,label,key,173)
    page.txt(393,635,'For the best picture, download the screening copy before watching.','Body',10.4,'grey',538)
    page.line(42,658,951,658,'rule2')
    page.label(42,684,'Private studio copy','grey',8,228)
    page.txt(393,684,'Created using Blender','Body',10.5,'grey',177)
    link(585,684,'Master archive','masterparts',152,'sea',10.1)
    link(777,684,'Open the folder','folder',153,'sea',10.1)
    page.doc.showPage()
    page.doc.save()


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for field in ('frames','addresses','output'):
        p.add_argument(field,type=Path)
    p.add_argument('--proof',action='store_true')
    index(**vars(p.parse_args()))
