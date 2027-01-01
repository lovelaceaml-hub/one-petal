"""Illustrated blocking record. Private inputs have no default location."""
from argparse import ArgumentParser
from pathlib import Path
import json
from PIL import Image

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont

W,H=994,710
COLORS=dict(ink='102631',navy='0D202A',sky='ACC8C6',paper='FAF6EF',pale='BBD8D4',
            orange='FFA574',muted='89A7AC',rule='38535D',foam='DDE6DE',white='FFFFFF')
FACES=[('Serif','liberation/LiberationSerif-Regular'),('Italic','liberation/LiberationSerif-Italic'),
       ('Body','noto/NotoSans-Regular'),('Bold','noto/NotoSans-Bold'),
       ('Clock','dejavu/DejaVuSansMono')]
for name,file in FACES:
    fonts.registerFont(TTFont(name,'/usr/share/fonts/truetype/'+file+'.ttf'))


def color(c):
    return HexColor('#'+COLORS.get(c,c))


def txt(x,y,s,f='Body',pt=11,c='paper',limit=1000,edge='left',tracking=0):
    length=fonts.stringWidth(s,f,pt)+tracking*max(0,len(s)-1)
    if edge=='right':
        x-=length
    if edge=='center':
        x-=length/2
    if length>limit+.01 or x<-.1 or x+length>W+.2 or not 0<y<H:
        raise ValueError((x,y,round(length,1),limit,s))
    t=doc.beginText(x,H-y)
    t.setFont(f,pt)
    t.setFillColor(color(c))
    t.setCharSpace(tracking)
    t.textOut(s)
    t.setCharSpace(0)
    doc.drawText(t)
    return length


def block(x,y,label,w,lines,pt=11,leading=16,f='Body',c='foam'):
    text=[]
    line=''
    for word in label.split():
        s=(line+' '+word).strip()
        if fonts.stringWidth(s,f,pt)>w:
            text.append(line)
            line=word
        else:
            line=s
    text.append(line)
    if len(text)>lines:
        raise ValueError(('Too many lines',len(text),lines,label))
    for i,s in enumerate(text):
        txt(x,y+i*leading,s,f,pt,c,w)
    return len(text)


def box(x,y,w,h,c):
    doc.setFillColor(color(c))
    doc.rect(x,H-y-h,w,h,fill=1,stroke=0)


def line(x1,y1,x2,y2,c='rule',weight=.6):
    doc.setLineWidth(weight)
    doc.setStrokeColor(color(c))
    doc.line(x1,H-y1,x2,H-y2)


def label(x,y,t,c='orange',pt=9.0,w=300):
    return txt(x,y,t.upper(),'Bold',pt,c,w,tracking=1.08)


def link(x,y,s,url,w=240,c='pale',pt=10.1):
    length=txt(x,y,s,'Bold',pt,c,w)
    line(x,y+3.3,x+length,y+3.3,c,.42)
    if url.startswith('https://'):
        doc.linkURL(url,(x,H-y-6,x+length,H-y+pt+2),relative=0,thickness=0)
    elif url.startswith('#'):
        doc.linkRect('',url[1:],(x,H-y-6,x+length,H-y+pt+2),relative=0,thickness=0)
    else:
        raise ValueError('Expected a link')
    return x+length


def image(path,x,y,w,h):
    with Image.open(path) as im:
        if abs(im.width/im.height-w/h)>.012:
            raise ValueError((path.name,im.size,w,h))
    doc.drawImage(str(path),x,H-y-h,w,h)


def mark(x,y,frame,dx,dy):
    # Offset labels follow the frame numbers in the measured path record.
    x1=x+dx
    y1=y+dy
    line(x,y,x1,y1,'orange',.80)
    doc.setFillColor(color('navy'))
    doc.roundRect(x1-20.5,H-y1-8.5,41,17,3.4,stroke=0,fill=1)
    txt(x1,y1+3.4,str(frame),'Clock',10.0,'orange',edge='center')


NOTES={
    'Hudson':dict(
        name='One turn, two shores',section='New York Harbor',
        text='The lens passes east of Liberty Island. As the statue leaves on the left, the river carries the eye toward Lower Manhattan.',
        mapnotes=[('JERSEY CITY',.24,.10),('LOWER MANHATTAN',.824,.323),
                  ('LIBERTY ISLAND',.20,.658),('GOVERNORS ISLAND',.78,.817)],
        shifts=[(36,-13),(-46,15),(-43,-8),(-25,-31),(30,-30)],
        above='Follow the orange line from the bottom. The sightline swings right as the camera passes the island. The skyline becomes legible before the voice names either direction.',
        examples=[(1416,'Approach from the Atlantic'),(1558,'Look across the Hudson')],
        refs=[('Lower Manhattan map','cove'),('West bank of Manhattan','coast'),
              ('City footprints','https://data.cityofnewyork.us/d/5zhs-2jue')]),
    'Liberty':dict(
        name='Catch the returning strings',section='Liberty Island',
        text='Trace the rock wall, the permanent docks and the star of Fort Wood. The gold at the top of the figure becomes a brief point of light.',
        mapnotes=[('VISITOR LANDING',.15,.267),('SERVICE DOCK',.798,.20),('FORT WOOD',.26,.50)],
        shifts=[(33,10),(45,16),(47,-10)],
        above='At frame 1462 the string phrase returns. Anchor the glint to the evaluated gold faces. The camera keeps rising as it turns, with room above the flame.',
        examples=[(1462,'Gold against the dusk'),(1492,'The statue moves to the left')],
        refs=[('Published satellite view','island'),
              ('Park service diagram','https://www.nps.gov/articles/000/stli-liberty-island-650003.htm'),
              ('Torch lighting','https://www.nps.gov/stli/learn/news/new-led-lighting-system-will-illuminate-statue-of-liberty-july-7.htm')]),
    'Manhattan':dict(
        name='Follow the reflection',section='North Cove',
        text='The ferry landing sits north of the marina. Rising toward the office glazing brings the opposite shore back into the frame as a reflection.',
        mapnotes=[('HUDSON RIVER',.272,.21),('NORTH COVE',.508,.56),('BATTERY PARK CITY',.727,.815)],
        shifts=[(-28,31),(-24,-29),(12,-35)],
        above='Watch one reflection grow until it fills the shot. Its light crosses into the next city while the same petal stays in front of both views.',
        examples=[(1643,'Copper roofs and cool glass'),(1692,'A new city in the window')],
        refs=[('Marina aerial','harbor'),('Ferry landing','https://www.nywaterway.com/worldfinancialcenterterminal.aspx'),
              ('Street and shore map','cove')]),
    'Boulevard':dict(
        name='Let the lake carry the turn',section='Las Vegas Boulevard',
        text='The replica tower and the fountains hold the view through the spoken place name. The camera then banks toward the water before climbing.',
        mapnotes=[('PROMENADE',.182,.632),('LAKE',.454,.40),('REPLICA TOWER',.798,.449)],
        shifts=[(-59,7),(48,-11),(43,14),(50,-17)],
        above='The camera positions at 1704 and 1818 are close in plan. The lens descends and turns between them. The deeper turn comes after the name, over the lake.',
        examples=[(1818,'The long view up the Strip'),(1912,'Crossing the lit jets')],
        refs=[('Strip map','strip'),('Twilight from a terrace','lights'),
              ('Tower and roof details','https://www.paulreiffer.com/2018/09/las-vegas-capturing-the-strip-in-ultra-hd/')]),
}


def page(n,key,data,folder,screen,refs,proof):
    r=NOTES[key]
    doc.bookmarkPage(key)
    doc.addOutlineEntry(r['section'],key)
    box(0,0,W,H,'navy')
    label(36,31,'One Petal    /    Journey')
    label(285,31,'Camera atlas     /     '+r['section'],'sky',8.9,448)
    txt(958,31,'%02d    /    04'%n,'Clock',10.5,'sky',edge='right')
    line(36,45,958,45)
    txt(35,86,r['name'],'Serif',36,'paper',535)
    block(596,66,r['text'],362,3,10.5,14.5)
    x,y=36,119
    w,h=527,527/1.10
    image(folder/(key+'.png'),x,y,w,h)
    for tx,px,py in r['mapnotes']:
        width=fonts.stringWidth(tx,'Bold',8.1)+.81*(len(tx)-1)
        mid=x+px*w
        top=y+py*h
        box(mid-width*.5-5,top-9,width+10,14,'navy')
        txt(mid,top+1.1,tx,'Bold',8.1,'sky',edge='center',tracking=.81)
    for info,(dx,dy) in zip(data['marks'],r['shifts'],strict=True):
        xx,yy=info['pixels']
        mark(x+xx*w/data['size'][0],y+yy*h/data['size'][1],info['frame'],dx,dy)
    # Even in an oblique photographed view these axes are those of the model.
    box(47,130,22,45,'navy')
    txt(58,143,'N','Bold',9.3,'paper',edge='center')
    line(58,150,58,169,'paper',1)
    line(58,150,54,156,'paper',1)
    line(58,150,62,156,'paper',1)
    bar=data['bar_m']*data['scale']*w/data['size'][0]
    box(49,565,bar+57,19,'navy')
    line(56,574,56+bar,574,'paper',1.3)
    for a in (56,56+bar):
        line(a,571,a,577,'paper',1.05)
    txt(63+bar,577,str(data['bar_m'])+' m','Clock',9.2,'paper')
    for j,(i,note) in enumerate(r['examples']):
        yy=119+j*252
        image(screen/('%05d.jpg'%i),596,yy,362,362*9/16)
        txt(596,yy+222,f'{i:04d}   {i//1440:02d}:{i//24%60:02d}.{i%24:02d}','Clock',10.4,'orange')
        txt(958,yy+222,note,'Bold',10.4,'paper',246,'right')
    block(36,619,r['above'],528,3,10.6,14.8)
    label(596,619,'Visual references','sky',8.15)
    xx=596
    for j,(t,k) in enumerate(r['refs']):
        xx=link(xx,639 if j<2 else 657,t,refs.get(k,k),w=194,pt=9.65)+19
        if j==1:
            xx=596
    line(36,671,958,671)
    txt(36,692,'Line = camera path     /     Arcs = angle of view     /     Numbers = film frames     /     24 fps',
        'Body',9.0,'sky',501)
    link(596,692,'Map credits',refs['credits'],94,pt=8.9)
    link(685,692,'Shot plan',refs['plan'],90,pt=8.9)
    txt(958,692,'Production study' if proof else 'Master frames','Italic',12,'paper',154,'right')
    doc.showPage()


def sources(refs):
    doc.bookmarkPage('references')
    doc.addOutlineEntry('Reading the plans','references')
    box(0,0,W,H,'navy')
    label(36,31,'One Petal    /    Journey')
    label(285,31,'Camera atlas    /    Sources and method','sky',8.9,470)
    txt(958,31,'KEY','Clock',10.5,'sky',edge='right')
    line(36,45,958,45)
    txt(35,94,'How to read a camera plan','Serif',37)
    block(38,130,'Start with a frame number. Find the dot on the line, read the angle of view, then follow the move in the cut. The path marks the lens. The petal has its own position and wind.',745,3,14,20,'Body')
    columns=[
        (38,'The line',[
            'Each line uses one sampled camera center per picture. A dot marks a selected frame. The fan shows the horizontal angle centered on the view direction. Its length is for reading the drawing.',
            'North is up in each local metric survey. The ground plans use the actual scene meshes. Lighter surfaces generally sit higher. The water and boulevard are identified by material.',
            'The plots omit moving people, the petal, traffic, the ferry and spray. Elevation bins simplify the rooflines. Check exact clearances on the full model.']),
        (354,'The overlap',[
            'From 1660 through 1723, both cities have camera entries. Project them independently. The window mixes the views. The foreground stays continuous.',
            'Read time as minutes, seconds and frames at 24 fps. The last two digits run from 00 to 23. A frame advances the sound by exactly 2,000 stereo sample positions.',
            'Consult City cameras.csv for position, look direction, roll, horizontal field of view, projected petal center and its lens. Each city has its own origin and elevation reference.']),
        (670,'The models',[
            'The harbor combines municipal survey data, 153 CC0 models from ImmersiveMap and new Blender geometry. The west bank uses OpenFreeMap, © OpenMapTiles and © OpenStreetMap contributors under ODbL 1.0.',
            'The Strip uses Overture outlines, USGS elevation data, the original district and the new terraces. Interior lights and secondary details are artistic reconstructions.',
            'Published Google Maps views, an online map and photos guided the proportions. The plans are drawn from model geometry. Keep the source record and license notices with each export.'])]
    for x,t,paragraphs in columns:
        txt(x,224,t,'Serif',26,'orange')
        line(x,241,x+280,241)
        yy=269
        for p in paragraphs:
            yy+=block(x,yy,p,276,7,11.5,17,'Body')*17+18
        if yy>616:
            raise ValueError(('Height',yy))
    line(36,606,958,606)
    for i,(t,k) in enumerate([('Harbor geometry','nyc'),('OpenStreetMap license','osm'),
                               ('Strip survey and materials','assets'),('Camera records','cameras'),
                               ('Rebuild the set','reopen'),('Production register','register')]):
        link((38,354,670)[i%3],632+25*(i//3),t,refs[k],273,pt=10.4)
    line(36,671,958,671)
    for x,k in zip((38,251,465,688),NOTES):
        link(x,692,NOTES[k]['section'],'#'+k,201,pt=9)
    doc.showPage()


def start(path, title):
    global doc
    doc=canvas.Canvas(str(path),pagesize=(W,H),pageCompression=1,invariant=1)
    doc.setAuthor('One Petal')
    doc.setTitle(title)
    doc.setSubject('Journey   /   1920 × 1080   /   24 fps')
    doc.setCreator('One Petal Studio')


def build(folder,screen,links,out,proof=False):
    if out.exists():
        raise FileExistsError(out.name)
    notes=json.loads((folder/'paths.json').read_text())
    refs=json.loads(links.read_text())
    refs.update(credits='#references',osm='https://www.openstreetmap.org/copyright')
    start(out,'One Petal  |  Camera atlas')
    for n,(key,values) in enumerate(notes.items(),start=1):
        page(n,key,values,folder,screen,refs,proof)
    sources(refs)
    doc.save()


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    for name in ('folder','screen','links','out'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--proof',action='store_true',help='Label unfinished shots as studies')
    build(**vars(ap.parse_args()))
