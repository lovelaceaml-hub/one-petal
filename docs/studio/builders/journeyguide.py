"""Build the private, illustrated Journey field book from verified film clocks."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
from urllib.parse import urlparse
import json

import journeyatlas as b

txt,block,box,line,label,link,image=b.txt,b.block,b.box,b.line,b.label,b.link,b.image
W,H=b.W,b.H
b.COLORS.update(rust='A04327',sea='195957',smoke='455D60',fog='D6DDD4',light='F2EAE0',
                rose='F1C5BD',pine='185956',moon='F2D7B6')
ORDER=(1,2,15,3,4,5,16,17,6,18,7,19,20,8,9,21,10,11,22,13,12,14)
CHOICE={10:(0,1,3),11:(0,1,4),14:(0,2,3),15:(0,1,6),17:(0,1,2),
        18:(0,2,5),19:(1,2,3),20:(0,1,3),21:(1,2,3),22:(2,3,4)}
FAMILIES=('Looking closer', 'Following the light', 'From shore to street',
          'An open door', 'Coming home')
GROUPS=(1,1,1,2,2,2,3,3,3,3,3,3,3,4,4,4,4,5,5,5,5,5)
COMPARE=(
 ('New York Harbor','Look from the waterline up',(
   (1462,'A place to stand',
    'Trace the seawall around the pedestal. The granite base has to meet the fort before the copper folds and torch can read at this distance.',16),
   (1558,'Across the Hudson',
    'Follow the silhouette on both shores. Find the ferry berth north of the cove and the thin lights under the buildings. Check that they break with the waves.',17),
   (1643,'Windows inside a wall',
    'Look for a blue facet under the spire and a warmer curve next door. Dark groups of rooms let the atrium, street and small white ribs come forward.',17))),
 ('Las Vegas','Hold the line through the turn',(
   (1692,'Through the glass',
    'Ignore the skyline and look only at the pink edge. Track the cooler sky and warmer street as the focus passes through a real pane.',18),
   (1818,'A little time to look',
    'Follow the tower down through the terrace to the lake edge. Count the levels. Look for groups of unlit rooms and moving headlights below.',19),
   (1912,'Water falls again',
    'Trace a fountain arc. The falling water should separate into windblown spray before it disappears against the water. The base of the jet stays bright.',20))),
 ('The return','Find the pause before the reply',(
   (3258,'Words in light',
    'Watch the pale center behind the line. The soft field should let the letters stay readable as bright matter moves behind them.',21),
   (3633,'Wait for me',
    'Look beside the right aisle as the first pair start again on the left. A small turn and a held hand must register through the same optical softness.',22),
   (3731,'On the stone',
    'Find the contact shadow first. Let the last movement of the flower settle against it. Compare the sharp petals with the soft cars at the porch.',14))))
CHAPTERS=(
 ('One petal',0,630,'9.860','One petal',
  'Begin close enough to see the weave. Let the name of the place come after the flower.'),
 ('Mountains to seas',630,1278,'42.680','Cities',
  'Follow the stone, sand and tower. Hold the river until the surface can become the open sea.'),
 ('East to West',1278,1764,'67.805','From the east',
  'Leave the skyline legible. Give the turn in the sentence to the window and the first lights beyond it.'),
 ('Las Vegas',1764,2137,'75.875','Las Vegas',
  'Let the eye move from the near edge of the lake to the tower, then to the street below.'),
 ('One open door',2137,2520,'91.683','One open door',
  'Bring down the scale. The TV shows distant churches, but the small lit doorway holds the shot.'),
 ('Earth to the heart',2520,3402,'125.355','Holds you, too',
  'Use the pause after the last star. Keep the voice close as the image gets larger.'),
 ('Come and see',3402,3888,'153.630','First',
  'Hold the people in soft focus. Give the last word to the falling flower before the invitation.'))
BEATS=(('3587','2.46','04 opens a palm','Keep the shoulder relaxed.'),
       ('3602','3.09','Both feet settle','Plant before lifting the gaze.'),
       ('3609','3.37','05 answers','Keep the reply in motion.'),
       ('3633','4.37','11 waits on the right','Let the head lead the weight.'),
       ('3641','4.71','04 moves again','Keep the left pair moving.'),
       ('3654','5.27','12 responds','Delay the hand after the turn.'),
       ('3661','5.55','The pair heads in','Keep the two strides different.'),
       ('3731','8.44','The flower lands','Let the distant activity continue.'))


def stamp(frame):
    return f'{frame//1440:02d}:{frame//24%60:02d}.{frame%24:02d}'


def digest(path):
    with path.open('rb') as src:
        return file_digest(src,'sha256').hexdigest()


class Guide:
    def __init__(self,book,folder,links,out,proof=False):
        data=json.loads(book.read_text())
        self.root=folder
        self.rs={int(r['code'][2:]):r for r in data['designs']}
        self.l=json.loads(links.read_text())
        self.proof=proof
        self.checks=json.loads((folder/'images.json').read_text())
        if (self.checks['proof']!=proof or data['proof']!=proof or
                self.checks['book']!=digest(book) or set(self.rs)!=set(ORDER)):
            raise ValueError('Capture the same book, proof mode and revision')
        if not proof and self.checks['base']==self.checks['master']:
            raise ValueError('Comparisons require two editions')
        self.base=self.l['base'].rsplit('/blob/',1)[0]+'/blob/'+data['source_revision']+'/'
        self.revision=data['source_revision']
        if urlparse(self.base).hostname!='github.com' or not self.base.startswith('https://'):
            raise ValueError('Expected a pinned code location')
        self.seen=set()
        self.nav=set()
        self.n=0
        self.clock='LAYOUT ONLY   /   EARLIER PICTURE' if proof else 'JOURNEY     /     24 FPS'
        b.start(out,'One Petal   /   Journey   /   A film in 22 studies')
        b.doc.showOutline()

    def path(self,f,before=False):
        k=('before' if before else '')+f'{f:05d}.jpg'
        p=self.root/k
        if k not in self.seen and self.checks['frames'].get(k)!=digest(p):
            raise ValueError(('Mismatch',k))
        self.seen.add(k)
        return p

    def frame(self,f,x,y,w,before=False):
        image(self.path(f,before),x,y,w,w*9/16)

    def page(self,tag,title,section,night=False):
        self.n+=1
        doc=b.doc
        if tag in self.nav:
            raise ValueError(tag)
        self.nav.add(tag)
        doc.bookmarkPage(tag)
        doc.addOutlineEntry(f'{self.n:02d}   {title}',tag,0,closed=False)
        box(0,0,W,H,'navy' if night else 'paper')
        if self.n==1:
            return
        primary,accent,rule=('pale','orange','rule') if night else ('sea','rust','fog')
        label(38,31,'One Petal   /   '+section,primary,8.6,554)
        label(714,31,self.clock,accent,8,245)
        line(38,46,956,46,rule)
        line(38,664,956,664,rule)
        link(38,689,'Contents','#contents',90,primary,9.5)
        link(136,689,'Shot plan',self.l['plan'],128,primary,9.5)
        link(238,689,'Asset register',self.l['register'],126,primary,9.5)
        link(383,689,'Reference library',self.l['field'],145,primary,9.5)
        link(545,689,'Watch',self.l['film'],100,primary,9.5)
        link(633,689,'Sources','#library',118,primary,9.5)
        txt(956,690,f'{self.n:02d}   /   36','Clock',10,accent,94,'right')

    def end(self):
        b.doc.showPage()

    def cover(self):
        self.page('title','One Petal','',True)
        self.frame(3512,0,0,994)
        # A flat lower panel leaves the full blossom unobstructed.
        box(0,559,W,151,'navy')
        label(38,585,'One Petal    /    Journey','orange',9,390)
        txt(36,638,'A film in 22 studies','Serif',48,'paper',540)
        link(39,682,'Open the contents','#contents',168,'pale',11)
        link(209,682,'Watch the film',self.l['film'],169,'pale',11)
        block(607,589,'How a single petal travels from the hills of Pangyo to one door in Las Vegas. A guide to the camera moves, light, lettering and performances.',336,4,11.5,17,c='foam')
        label(607,675,self.clock,'rose',8.5,337)
        self.end()

    def contents(self):
        self.page('contents','Contents','Reading the film')
        txt(37,96,'Follow the flight','Serif',41,'ink')
        block(40,124,'Read in film order or open a study by its permanent code. The last two digits in 01:00.22 are frames. At 24 fps the next second starts after frame 23.',716,2,11.6,16,c='smoke')
        link(788,126,'03   Listen to the cut','#timing',175,'sea',10.5)
        link(788,148,'04   Real locations','#places',175,'sea',10.5)
        for col in range(2):
            x=38+col*476
            for i,h in enumerate(('ID','Study','Page')):
                label(x+(0,62,404)[i],179,h,'rust',8)
            for j,k in enumerate(ORDER[col*11:(col+1)*11]):
                y=208+32.5*j
                row=self.rs[k]
                line(x,y-19,x+441,y-19,'fog')
                tone={'new':'rust','revised':'sea','retained':'smoke'}[row['status']]
                txt(x,y,row['code'],'Clock',11,tone)
                link(x+62,y,row['title'],'#'+row['code'],332,'ink',10.7)
                txt(x+431,y,str(5+ORDER.index(k)).zfill(2),'Clock',10,'smoke',33,'right')
        for x,c,s in ((38,'rust','8 new studies'),(183,'sea','5 revised'),(306,'smoke','9 retained')):
            box(x,565,8,8,c)
            txt(x+15,573,s,'Bold',9.5,c)
        link(680,573,'35 + 36    Ideas for the next film','#reuse1',269,'sea',10)
        line(38,596,956,596,'fog')
        for x,key,title in ((38,'compare0','27    Matched views'),(228,'type','30    Lettering'),
                            (391,'action','31    Performance'),(571,'work','32    Rebuild'),
                            (732,'library','33    Sources'),(868,'finish','34    Checks')):
            link(x,627,title,'#'+key,171,'sea',10)
        self.end()


    def timing(self):
        self.page('timing','Listen to the cut','The edit',True)
        txt(37,94,'Listen to the cut','Serif',40,'paper')
        block(40,122,'Play the joined film once with sound. Then use the seven excerpts to inspect a single move. The clocks below mark the first picture. Word onsets are approximate seconds on the uncut soundtrack.',785,2,11.4,16)
        for x,s in ((38,'Start'),(149,'Chapter'),(345,'Cue in seconds'),(550,'Listen and look')):
            label(x,180,s,'orange',8.6)
        for j,(title,a,stop,sec,cue,note) in enumerate(CHAPTERS):
            y=211+j*48
            line(38,y-19,956,y-19)
            txt(38,y,stamp(a),'Clock',11,'paper',104)
            link(149,y,title,self.l.get(f'ch{j+1:02d}',self.l['chapters']),185,'paper',11.5)
            txt(345,y,sec,'Clock',10.7,'orange',65)
            txt(407,y,cue,'Italic',13.4,'paper',134)
            block(550,y,note,405,2,10.7,15)
        box(38,540,918,96,'17333D')
        label(54,566,'Across the water','orange',8.7)
        block(54,590,'Open water begins at 51.292 s. “Seas” starts at 51.888 s. Keep that breath and listen for a single ending to the word.',403,3,11,15.7)
        label(515,566,'Across the country','orange',8.7)
        block(515,590,'“From the east” ends near 68.975 s. Leave the glass crossing in the pause. “To the west” begins near 70.893 s as the Strip takes the frame.',407,3,11,15.7)
        self.end()

    def places(self):
        self.page('places','Real locations','Reference and scale')
        txt(37,95,'From a map to a moving shot','Serif',38,'ink')
        link(783,92,'Open the camera atlas',self.l['atlas'],171,'sea',10.8)
        data=(
          (1462,'Liberty Island',
           'Compare the outline of the fort, pedestal and pier from above. Use an oblique view to put the crown and torch at the correct scale. Look back across the island to establish the western shore.',
           [('Published map views','island'),('Sculpture reference','bronze'),('Island build','code:liberty/HANDOFF.md')]),
          (1643,'Lower Manhattan',
           'Read the ferry landing north of North Cove, then the masts, winter garden and tower profiles. Use the dark river to gauge height. Compare the near wall at an angle before tuning room lights.',
           [('Cove on Google Maps','cove'),('Marina reference','harbor'),('Waterfront build','code:harbor/HANDOFF.md')]),
          (1818,'Las Vegas Boulevard',
           'Check the relative positions of lake, tower, wheel and spherical display from the opposite bank. Use a lower balcony view for the underside of the tower, promenade and reflected street lamps.',
           [('Boulevard views','strip'),('Night lighting','lights'),('District build','code:strip/HANDOFF.md')]))
        for j,(frame,title,note,refs) in enumerate(data):
            x=38+311*j
            self.frame(frame,x,125,296)
            txt(x,323,title,'Serif',23,'ink',296)
            block(x,350,note,284,6,11,16,c='smoke')
            for k,(s,key) in enumerate(refs):
                url=(self.base+'film/heart/journey/'+key[5:]) if key.startswith('code:') else self.l[key]
                link(x,464+25*k,s,url,286,'sea',10.4)
        line(38,542,956,542,'fog')
        label(38,570,'How to use a reference','rust')
        block(38,595,'The map views establish relationships. The photographs help judge materials, atmosphere and light. The cities are interpretations built from geometry. A screen capture of the real place would break the moving perspective. Recheck the shoreline and floor heights after any lens change.',786,3,11.5,17,c='smoke')
        self.end()

    def plate(self,i,k):
        r=self.rs[k]
        key=r['code']
        self.page(key,key+'    '+r['title'],FAMILIES[GROUPS[i]-1])
        label(39,75,key+'     /     '+r['status'],'rust',9.2,270)
        txt(37,116,r['title'],'Serif',36,'ink',750)
        txt(956,111,r['at'],'Clock',13,'sea',126,'right')
        block(39,143,r['desc'],912,2,11.25,15,c='smoke')
        for j,p in enumerate(CHOICE.get(k,(0,1,2))):
            x=38+311*j
            f=r['frames'][p]
            self.frame(f,x,168,296)
            txt(x,354,stamp(f),'Clock',9.7,'rust',71)
            txt(x+72,354,r['labels'][p],'Bold',9.6,'ink',173)
            txt(x+296,354,f'{f:04d}','Clock',9.5,'smoke',45,'right')
        line(38,372,956,372,'fog')
        label(38,395,'Build in order','rust')
        y=419
        for a,step in enumerate(r['steps'],start=1):
            txt(38,y+1,f'{a:02d}','Clock',10.5,'rust')
            rows=block(69,y,step,432,3,10.6,14.65,c='ink')
            y+=14.65*rows+10
        label(526,395,'Settings','rust')
        n=block(526,419,r['settings'],424,4,10.55,14.65,c='ink')
        y2=419+n*14.65+13
        label(526,y2,'Check in motion','rust')
        n=block(526,y2+22,r['check'],424,4,10.55,14.65,c='ink')
        if y-23>558 or y2+22+(n-1)*14.65>558:
            raise ValueError(('Settings crowd the footer',key,y,y2,n))
        line(38,568,956,568,'fog')
        a=link(38,591,'Source',self.base+r['source'],110,'sea',10.35)
        if r.get('more'):
            a=link(a+19,591,'Method',self.base+r['more'],108,'sea',10.35)
        a=link(a+19,591,'Reuse this idea','#reuse'+str(1 if i<11 else 2),128,'sea',10.35)
        for s in r['related'].split(', '):
            a=link(a+16,591,s,'#'+s,58,'rust',9.9)
        for h,token in enumerate(r['techniques']):
            info=self.l['lessons'][token]
            y=619+h*24
            txt(38,y,token,'Clock',10.6,'rust')
            link(103,y,info['title'],info['url'],602,'sea',10.25)
            link(754,y,info['timing'],info['tutorial'],198,'sea',10.1)
        self.end()

    def paired(self,index,unit,title,rows):
        self.page('compare'+str(index),unit,'Matched views    /    '+unit,True)
        txt(38,91,title,'Serif',36,'paper',807)
        if index<2:
            link(857,89,'Next pair','#compare'+str(index+1),90,'pale',10.4)
        else:
            link(812,89,'Lettering notes','#type',138,'pale',10.4)
        for x,labeltext in ((38,'West    /    Previous film'),(371,'Journey    /    Matched frame'),(704,'Where to look')):
            label(x,122,labeltext,'orange',8.7,316)
        for j,(frame,sub,note,ref) in enumerate(rows):
            y=136+175*j
            # Same extraction and framing for both editions.
            for x,before in ((38,True),(371,False)):
                self.frame(frame,x,y,295,before)
            txt(704,y+20,stamp(frame)+f'   /   {frame}','Clock',10.2,'orange')
            txt(704,y+50,sub,'Serif',20,'paper',251)
            block(704,y+74,note,246,5,10.25,14.4)
            link(704,y+158,'Read study OP%02d'%ref,'#OP%02d'%ref,202,'pale',9.9)
        self.end()


    def typepage(self):
        self.page('type','Type, scale and color','Lettering')
        txt(37,94,'Keep the words still','Serif',39,'ink')
        link(775,91,'Full type specification',self.base+'docs/studio/TYPE.md',181,'sea',10.7)
        for j,(frame,name) in enumerate(((397,'Pangyo and scale'),(3258,'God is love.'),(3799,'Last invitation'))):
            x=38+j*311
            self.frame(frame,x,116,296)
            txt(x,304,stamp(frame),'Clock',9.7,'rust',75)
            txt(x+84,304,name,'Bold',10,'ink')
        rows=(
          ('Heart','Display Light','79','960 / 542','0.005','3221 to 3312 f','17 f  /  19 f'),
          ('Verse','Display Light','59','112 / 926','0','151.40 to 155.34 s','0.60  /  0.48 s'),
          ('Reference','Regular','35','114 / 989','0.036','151.40 to 155.34 s','0.60  /  0.48 s'),
          ('Invitation','Display Light','65','112 / 787','0','157.85 to 160.57 s','0.76  /  0.64 s'),
          ('Organization','Medium','45','113 / 873','0','155.85 to 160.57 s','0.81  /  0.64 s'),
          ('Detail','Regular','39','115 / 945','0.008','156.07 to 160.57 s','0.81  /  0.64 s'))
        xx=(38,188,340,399,522,645,829,966)
        for j,s in enumerate(('Element','Inter face','Px','X / baseline','Tracking','Window','Fade in / out')):
            label(xx[j],344,s,'rust',8.1,xx[j+1]-xx[j]-5)
        for i,row in enumerate(rows):
            y=371+i*25
            line(38,y-17,955,y-17,'fog')
            for j,s in enumerate(row):
                txt(xx[j],y,s,'Bold' if j==0 else 'Body' if j==1 else 'Clock',10.3,'ink',xx[j+1]-xx[j]-5)
        for x,heading,note in (
          (38,'Raster and color',
           'Use Inter 4.000. Track in em. Measure x and baseline from the upper left. Center the heart line and align the last five rows left. Render the masks at 4× and reduce with Lanczos before painting. The reference and invitation use honey RGB 255, 224, 183.'),
          (515,'Depth and time',
           'Paint foreground words after the lens blur. Keep the doorway sign inside the scene. Let reflected light cross the heart line once. The verse clears first, the organization and detail follow, and the invitation appears last. Subtitles remain optional.')):
            label(x,537,heading,'rust')
            block(x,562,note,437,5,10.6,15.2,c='smoke')
        self.end()

    def actors(self):
        self.page('action','Two greetings','Performance',True)
        txt(37,92,'Two greetings at the door','Serif',38,'paper')
        link(752,91,'Open the cast and camera notes',
             self.base+'film/heart/journey/arrivals/HANDOFF.md',204,'pale',10.4)
        for j,f in enumerate((3587,3633,3661)):
            x=38+j*311
            self.frame(f,x,111,296)
            txt(x,299,f'{f}    /    {stamp(f)}','Clock',10,'orange')
        for x,h in ((38,'Frame'),(110,'Local s'),(189,'Action'),(397,'Direction')):
            label(x,334,h,'orange',8.3)
        for j,row in enumerate(BEATS):
            y=364+j*34
            line(38,y-19,634,y-19)
            for i,x in enumerate((38,110,189,397)):
                txt(x,y,row[i],'Clock' if i<2 else 'Body',10.2,'paper',(66,73,202,238)[i])
        for v,h,note in (
          (334,'A separate clock',
           'Thirteen adults move at nominal rates from 1.51 to 2.03 steps per second. Four feet stay planted during the pauses. Seven people enter. Start at film frame 3528. Subtract 3527 to get the Blender frame.'),
          (466,'Read a gesture from far away',
           'Check the heel and toe on the surveyed slope, then the pelvis and shoulder. Let the glance lead the hand. Return to the soft lens before judging whether the gesture reads.')):
            label(671,v,h,'orange',8.5)
            block(671,v+25,note,280,7,10.7,15.6)
        link(671,619,'Study the movement',self.l['studies'],266,'pale',10.2)
        self.end()

    def workflow(self):
        self.page('work','Rebuild a shot','Production')
        txt(38,94,'Return to a shot','Serif',40,'ink')
        link(741,90,'Open commands and dependencies',self.base+'film/heart/journey/REOPEN.md',215,'sea',10.6)
        steps=(
         ('Identify the clock','Use the frame in the study. Check the 24 fps film against the West master before opening a scene. Work from the clean source and back up the shot record.','Register','register'),
         ('Restore a private stage','Separate source, runtime and output. Verify 112 selected entries across the four base packs. Check the scene files, then the source dependencies against their stored hashes.','Runtime','code:docs/studio/journey/RECOVERY.md'),
         ('Open the relevant set','Use archive 01 for Liberty and the cove, 02 for the lake, 03 for the arrivals. Retain West city and aerial sources, the Morning set and its optical layers where the shot calls for them.','Scene files','sources'),
         ('Change one feature','Move the camera or edit a material in the source it belongs to. The cast study records the performance. Carry pose changes into the movement code before a fresh bake.','Artist notes','code:film/heart/journey/README.md'),
         ('Light and trace','Rebuild the mesh and camera data. The harbor and boulevard use the staged Embree 4.4.0 renderer. Use Blender Cycles for the moving visitors, shadows and vehicle reflections.','Camera atlas','atlas'),
         ('Composite at the shutter','Match haze and spray to distance. Sample the light across the petal and place the windblown grains behind its edge. On the return, blend the people before the lens and paint the type last.','Layer order','code:film/heart/journey/EFFECTS.md'),
         ('Cut and listen','Print the smallest complete picture group that contains the change. Start several seconds before the boundary and watch past it with sound. Check the transition again with the dialogue off.','Motion studies','studies'),
         ('File a new edition','Compare the same frames, check sound and caption timing, and save the source revision, hashes, new settings and rationale. Keep the private evidence out of the code tree.','Studio workflow','code:docs/studio/WORKFLOW.md'))
        for i,(title,note,s,key) in enumerate(steps):
            j=i%4
            x=38+475*(i//4)
            y=146+129*j
            line(x,y-25,x+440,y-25,'fog')
            txt(x,y,f'0{i+1}','Clock',11,'rust')
            txt(x+39,y,title,'Serif',19,'ink',395)
            block(x+39,y+25,note,398,4,10.6,15,c='smoke')
            link(x+39,y+98,s,self.base+key[5:] if key.startswith('code:') else self.l[key],383,'sea',9.8)
        self.end()

    def library(self):
        self.page('library','Source shelf','Archive')
        txt(37,92,'Where the work lives','Serif',39,'ink')
        block(39,122,'Keep the media in the private library. The code and technical instructions are versioned separately. A study opens the exact code revision through its Source link.',838,2,11.5,17,c='smoke')
        rows=(
          ('Film and sound','Joined film, viewing copies, seven chapters, voice and music.',(
              ('Film','film'),('Chapters','chapters'),('Audio','sound'))),
          ('Production record','Current decisions, shot clocks, design IDs and evidence.',(
              ('Plan','plan'),('Register','register'),('Studio','studio'))),
          ('Artwork','Editable sets, camera transforms and movement records.',(
              ('Scenes','sources'),('Camera atlas','atlas'),('Studies','evidence'))),
          ('Recovery','Assembly, matched dependencies and checksums.',(
              ('Finishing','archive'),('Reopen','code:film/heart/journey/REOPEN.md'),('Setup','code:docs/studio/journey/RECOVERY.md'))),
          ('Earlier pictures','Archived cuts and ingredients for the current edit.',(
              ('West','west'),('Earlier cuts','earlier'),('Base method','materials'))),
          ('Use and credit','Check reuse terms before changing scope or distributing a film.',(
              ('Source list','code:film/assets/SOURCES.csv'),('Film credits','credits'),('Map terms','osm'))),
          ('Next project','Pick an idea and take the details you need into a new style.',(
              ('Field guide','field'),('Style','code:docs/studio/STYLE.md'),('Templates','templates'))))
        for i,(name,note,refs) in enumerate(rows):
            y=198+i*60
            line(38,y-21,956,y-21,'fog')
            txt(38,y,name,'Serif',17.7,'ink',190)
            block(243,y,note,311,2,10.2,14.2,c='smoke')
            for j,(s,key) in enumerate(refs):
                url=self.base+key[5:] if key.startswith('code:') else self.l[key]
                link((582,697,822)[j],y,s,url,(110,120,133)[j],'sea',9.65)
        label(38,614,'Code revision','rust',8.5)
        txt(166,614,self.revision,'Clock',10.3,'smoke',357)
        link(582,614,'Open this revision',self.base.replace('/blob/','/tree/').rstrip('/'),297,'sea',10)
        self.end()


    def finish(self):
        self.page('finish','Review the joined film','Checks',True)
        txt(38,95,'Does the journey hold together?','Serif',38,'paper')
        for j,(f,s) in enumerate(((766,'Stone to sand'),(1231,'River to sea'),(3731,'Flower to stone'))):
            x=38+j*311
            self.frame(f,x,115,296)
            txt(x,301,stamp(f),'Clock',10,'orange')
            txt(x+84,301,s,'Bold',10,'paper')
        checks=(
          ('At normal speed',
           'Watch all 162 seconds first. Can you find the torch, ferry and far bank before the turn? Let the curtain wall carry the new light. Pause only on a second pass. Compare the same shutter time against the earlier print.'),
          ('With the picture hidden',
           'Listen for “cities,” then one “seas.” Leave the space between east and west intact. Check that the TV contributes no competing voice. Notice how long the pause lasts between “holds you, too” and the line in the heart.'),
          ('Across the edit',
           'Check every boundary and any jump flagged by the motion report. Read all 3,888 timestamps and decode the full master. Compare the 2,196 retained picture packets, the 13 replacement groups and the original 48 kHz mix.'),
          ('For the audience',
           'Reopen the playback copy with captions off and on. Compare all 19 cues. Check the last invitation on a small display. Inspect the sharp blossom and soft background at both ends of the final shot. Verify the saved file against its digest.'))
        for j,(s,note) in enumerate(checks):
            x=38+(j%2)*475
            y=351+(j//2)*120
            label(x,y,s,'orange')
            block(x,y+25,note,437,5,10.7,15.3)
        line(38,582,956,582)
        for j,which in enumerate(('master','base')):
            txt(38,607+j*23,('Journey' if j==0 else 'West')+'   /   SHA-256','Bold',9.7,'pale')
            txt(164,607+j*23,self.checks[which],'Clock',9.2,'paper')
        link(736,608,'Use an idea again','#reuse1',194,'pale',10)
        link(736,631,'Go to the archive','#library',194,'pale',10)
        self.end()

    def reuse(self,j):
        self.page('reuse'+str(j+1),'Reuse studies '+str(j+1),'Next film    /    '+str(j+1)+' of 2')
        title=('Light, scale and distance','Water, words and company')[j]
        txt(37,93,title,'Serif',37,'ink')
        link(784,90,('Continue to part two','Return to part one')[j],
             '#reuse'+str(2-j),171,'sea',10.5)
        for x,s in ((38,'Study'),(116,'Why it works here'),(563,'What to take into another film')):
            label(x,126,s,'rust',8.5,390)
        for i,k in enumerate(ORDER[j*11:(j+1)*11]):
            r=self.rs[k]
            y=159+i*46
            line(38,y-19,956,y-19,'fog')
            link(38,y,r['code'],'#'+r['code'],53,'sea',10.8)
            block(116,y,r['why'],421,3,9.9,12.9,c='ink')
            block(563,y,r['use'],389,3,9.9,12.9,c='smoke')
        self.end()

    def write(self):
        self.l['osm']='https://www.openstreetmap.org/copyright'
        self.l['templates']=self.base.replace('/blob/','/tree/')+'docs/studio/templates'
        self.cover()
        self.contents()
        self.timing()
        self.places()
        for i,k in enumerate(ORDER):
            self.plate(i,k)
        for i,(unit,title,rows) in enumerate(COMPARE):
            self.paired(i,unit,title,rows)
        self.typepage()
        self.actors()
        self.workflow()
        self.library()
        self.finish()
        self.reuse(0)
        self.reuse(1)
        if self.n!=36:
            raise ValueError('Page count')
        b.doc.save()
        print(self.n,'pages,',len(self.seen),'distinct verified frames')


def build(book,folder,links,out,proof=False):
    if out.exists():
        raise FileExistsError(out.name)
    Guide(book,folder,links,out,proof).write()


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    for item in ('book','folder','links','out'):
        ap.add_argument(item,type=Path)
    ap.add_argument('--proof',action='store_true')
    build(**vars(ap.parse_args()))
