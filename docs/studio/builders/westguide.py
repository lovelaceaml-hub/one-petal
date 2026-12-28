"""Make the private, illustrated editing guide from the two film masters.

Use a fresh guide stage, the private link map and the archived motion credit.
--test accepts stage pictures for layout. Publication always reads both masters.
"""
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path

import av
import cv2
import fitz
from PIL import Image

import book as b

TITLES = [
    'East to West', 'The petal leads', 'One surface becomes another',
    'Manhattan through glass', 'The Strip after dark', 'A screen inside the shot',
    'The first spiral', 'Arrivals in daylight', 'Contact and lettering',
    'Reopen the edit',
]
GROUPS = [
    [1627, 1822, 3731],
    [105, 196, 258, 397, 688, 766, 833, 946, 963],
    [1025, 1158, 1183, 1246, 1364, 1458],
    [1627, 1692, 1701, 1712],
    [1726, 1822, 1937],
    [2229, 2275, 2470],
    [2887, 2971, 3012, 3118, 3258, 3389],
    [3612, 3552, 3658, 3731],
    [3670, 3730, 3731, 3732],
    [1546, 1775, 3258, 3731],
]
NOW = {n for group in GROUPS for n in group}
THEN = {1627, 1726, 3612}
stage = b.here / 'illustrated'
source = {}


def pull(master, numbers, old):
    """Require the exact presentation instant. A nearest-key-frame sample can mask a jump."""
    with av.open(str(master)) as container:
        st, = container.streams.video
        if (st.codec_context.width, st.codec_context.height, st.frames, st.average_rate) != (1920, 1080, 3888, 24):
            raise ValueError('Unexpected master clock')
        st.codec_context.thread_count = 2
        for i in sorted(numbers):
            q = Fraction(i, 24) / st.time_base
            if q.denominator != 1:
                raise ValueError('Non-integral timestamp')
            container.seek(int(q), stream=st, backward=True)
            frame = next(f for f in container.decode(st) if f.pts >= q)
            if frame.pts != q:
                raise ValueError(f'Missing frame {i}')
            pic = frame.to_ndarray(format='bgr24', src_colorspace='ITU709')
            p = stage / (('then' if old else 'now') + f'{i:04}.png')
            if not cv2.imwrite(str(p), pic, [16, 2]):
                raise OSError(p.name)
            source[old, i] = p


def prepare(args):
    if not b.west:
        raise ValueError('Use the East to West records')
    stage.mkdir(exist_ok=True)
    if args.test:
        source.update({(False, i): b.hero(i) for i in NOW})
        source.update({(True, i): b.here/'west'/f'earlier{i}.png' for i in THEN})
    else:
        if not args.morning or not args.west or args.morning.samefile(args.west):
            raise ValueError('Supply the earlier and current masters')
        pull(args.morning, THEN, True)
        pull(args.west, NOW, False)
        for i in THEN:
            a, z = (cv2.imread(str(source[e, i])) for e in [True, False])
            if cv2.absdiff(a, z).max() < 10:
                raise ValueError('Identical editions')
    for k in ('westHome', 'westClips', 'westFinish', 'register', 'plan', 'lessons', 'wcredits'):
        if not b.links.get(k, '').startswith('https://'):
            raise ValueError(k)


def head(i, title, deck):
    b.doc.bookmarkPage('p' + str(i))
    b.doc.addOutlineEntry(TITLES[i-1], 'p' + str(i), level=0)
    b.box(0, 0, 960, 666, 'paper')
    b.lbl(40, 29, 'One Petal', size=9.2)
    b.lbl(149, 29, 'East to West     /     ' + TITLES[i - 1], 'quiet', 8.1)
    b.put(920, 29, '%02d  /  10' % i, 'Mono', 9.2, 'muted', align='right')
    b.rule(40, 41, 920)
    b.put(39, 80, title, 'Serif', 33, 'ink', limit=875)
    b.put(40, 105, deck, 'Body', 11.4, 'quiet', limit=877)


def foot(i, label, url):
    b.rule(40, 621, 920)
    b.link(40, 645, 'Contents' if i > 1 else 'Shot plan', 1 if i > 1 else 'plan')
    b.link(187, 645, label, url, limit=297)
    b.link(548, 645, 'Editing field guide', 'lessons')
    b.link(920, 645, 'Next page   ›' if i < 10 else 'Back to start', i+1 if i<10 else 1, 'right')
    b.doc.showPage()


def frame(x, y, width, i, caption, old=False, crop=None):
    height = width * 9 / 16 if crop is None else crop
    b.picture(x, y, width, height, source[old, i], px=2.6)
    b.put(x, y+height+15, f'{i:04}', 'Mono', 9.5, 'accent')
    b.put(x+34, y+height+15, caption, 'Bold', 9.5, 'ink', limit=width-34)
    return y+height+15


def strip(y, line, size=156):
    for col, (i, label) in enumerate(line):
        frame(40+299*col, y, 282, i, label, crop=size)


def note(x, y, width, label, copy, rows=4):
    b.lbl(x, y, label)
    n = b.para(x, y+21, copy, width, rows, pt=11.1, lead=15.25)
    return y+22+(n-1)*15.25


def pair(i, left, right):
    frame(40, 126, 430, i, left, old=True)
    frame(490, 126, 430, i, right)


def cover():
    b.doc.bookmarkPage('p1')
    b.doc.addOutlineEntry(TITLES[0], 'p1', level=0)
    b.box(0, 0, 960, 666, 'paper')
    b.picture(0, 0, 960, 287, source[False, 1627], pan=.47, px=2)
    b.lbl(40, 319, 'One Petal     /     Illustrated editing guide')
    b.put(38, 378, 'East to West', 'Serif', 54)
    b.para(40, 408, 'Follow one petal from a single cell to the night skyline, through a window and home. Each example pairs a frame with a decision you can reuse.', 423, 4, pt=13, lead=18.4)
    b.picture(40, 478, 190, 107, source[False, 1822])
    b.picture(241, 478, 190, 107, source[False, 3731])
    b.rule(485, 314, 485, 589)
    b.lbl(518, 319, 'Jump to a sequence')
    for j, title in enumerate(TITLES[1:], 2):
        y = 352+(j-2)*29
        b.put(518, y, f'{j:02d}', 'Mono', 9, 'muted')
        b.link(552, y, title, j, pt=11)
    b.put(40, 604, '1920 × 1080     /     24 fps     /     02:42     /     Zero-based frames', 'Mono', 9, 'quiet')
    foot(1, 'Open the film folder', 'westHome')


def path():
    head(2, 'Keep one subject in view', 'The scale changes from cells to buildings. The pink surface gives the eye something familiar to follow.')
    # A filmstrip at three scales, with the procedure immediately beside each row.
    rows = [
        ([(105,'Granules'),(196,'Cell walls'),(258,'Petal veins')], '01  /  Scale',
         'Carry the pink through each change of scale. Check how the ridges light up as the lens pulls back. Preserve the direction of the light at the cut.'),
        ([(397,'Pangyo'),(688,'Wall path'),(766,'Warm stone')], '02  /  Direction',
         'Use the temple frontage to set the scale. Bank above the Wall, then tip down until the paving fills the frame. Keep the petal moving along the path.'),
        ([(833,'Giza'),(946,'Near edge'),(963,'Paris opens')], '03  /  Occlusion',
         'Overlap paving and sand at 756 to 776. Let the near face of the pyramid hide the distant buildings. Reveal the tower from behind the stone edge.'),
    ]
    for j,(examples, label, copy) in enumerate(rows):
        y=134+161*j
        for col, (i, cap) in enumerate(examples):
            frame(40+194*col, y, 184, i, cap)
        note(637, y+12, 281, label, copy, 6)
        if j<2:
            b.rule(40, y+141, 920)
    foot(2, 'Watch the opening', 'w01')


def water():
    head(3, 'Let the water make the cut', 'Follow the reflection down to the Seine. Wait for open water before the word “seas”.')
    strip(125, [(1025, 'Paris on “cities”'), (1158, 'Find the river'), (1183, 'Follow the glint')])
    strip(332, [(1246, 'A clear horizon'), (1364, 'Liberty Island'), (1458, 'Pass the statue')])
    note(40, 537, 423, 'Listen  /  42.678 s and 51.888 s',
         'Say “cities” over the tower. The conjunction starts a little before the sea cue. Leave the open horizon in view through the end of the word at 52.639 s.')
    note(490, 537, 430, 'Check the horizon',
         'Ease the sunset from 51.05 to 59.12 s. Keep the sun on the same side of the petal. Watch the shift from river texture to ocean swell at normal speed.')
    foot(3, 'Watch Paris to open water', 'wparis')


def glass():
    head(4, 'Cross the country through a window', 'The new reading leaves a pause over the glass. Two cities share the same foreground petal for the crossing.')
    pair(1627, 'Morning    /    Before the change', 'West    /    Lower Manhattan at the first word')
    strip(407, [(1692,'Hold the near plane'), (1701,'Begin “to the west”'), (1712,'Let the rails soften')], 112)
    b.para(40, 566, 'Start “From the east” at 67.805 s. Bring in the far city through the window masks at frame 1660. Keep the warm room lights and cool skyline distinct.', 426, 3)
    b.para(490, 566, 'Place “to the west” at 70.893 s. Ease the extra near blur to 68 px by frame 1715. Reduce the near coverage with its light. Both final masks should be clear.', 426, 3)
    foot(4, 'Watch the change with sound', 'wreflect')


def strip_scene():
    head(5, 'Recognize the Strip by its silhouette', 'Read the lake, iron tower, balloon, wheel and luminous sphere before the camera turns toward the fountains.')
    pair(1726, 'Morning    /    Previous framing', 'West    /    The view opens onto the lake')
    frame(40, 408, 269, 1822, 'The spoken name')
    frame(322, 408, 269, 1937, 'Bank over the water')
    note(611, 424, 304, 'Framing and speed',
         'Hold the tower and balloon together for 5.42 s. Leave the tower clear when the city name begins at 75.875 s. The petal should lead the turn over the jets.',5)
    b.para(611, 528, 'Ease in the sky grade from 1937 to 1974. Match speed and position at 83.25 s. Watch the sky across frames 2003 and 2004.',304,4)
    foot(5, 'Open the Strip chapter' if 'w04' in b.links else 'Open the chapters', 'w04' if 'w04' in b.links else 'westClips')


def church():
    head(6, 'Let the television stay in the room', 'The exterior footage plays on the television as the camera passes. A separate voice track carries the invitation.')
    frame(40, 130, 534, 2275, 'A moving image behind the glass')
    note(599, 148, 317, 'Set the screen in space',
         'Use the 3.04 m panel, 1.47 m behind the glass. Project the prepared church exteriors onto the panel at 384 × 216. The camera sees a screen about 205 pixels wide at its largest.', 6)
    note(599, 271, 317, 'Keep the side window quiet',
         'Retain the fluted wall, posts and room lighting. Remove the print, its mount and its shadow. Check the pane as the camera glides by. Keep the green surround in the room.', 6)
    b.link(599, 414, 'Read the projection steps', b.repo+'film/heart/welcome/HANDOFF.md')
    frame(40, 466, 224, 2229, 'Before playback', crop=112)
    frame(276, 466, 224, 2470, 'Last exterior', crop=112)
    note(525, 487, 389, 'Clock  /  10 seconds',
         'Use frames 2232 through 2471. Start at zero in the prepared silent WE DO montage. Hold the first and last images on the handles. Check the master for one continuous mix.', 5)
    foot(6, 'Watch the church approach', 'w05')


def space():
    head(7, 'Slow the first reveal', 'The key motion is the moment the spiral first fits inside the frame. Keep the lens moving as the scale changes.')
    strip(126, [(2887,'Inside the disk'),(2971,'Read the spiral'),(3012,'Ease away')])
    strip(329, [(3118,'Follow the filament'),(3258,'Hold the heart'),(3389,'Carry one point of light')])
    note(40, 536, 424, 'Motion  /  2826 to 3086',
         'Ease the logarithm of the field width. Match speed and acceleration at both ends. The measured peak fell from 20.13 to 14.25 pixels per frame.',4)
    note(490, 536, 425, 'Light and type',
         'Use Blender star positions and gas at different depths. Shape the outer field into a heart. Set “God is love” in Inter Display Light at 79 px on the 542 px baseline.',4)
    foot(7, 'Watch the spiral and heart', 'w06')


def arrivals():
    head(8, 'Hold the background soft throughout', 'Compare the same roofline, doorway and white car at frame 3612. The flower stays on a separate sharp layer.')
    pair(3612, 'Morning    /    The scene came into focus', 'West    /    The church stays behind the flower')
    strip(411, [(3552,'First daylight'),(3658,'Movement at the entrance'),(3731,'The ledge')],109)
    b.para(40, 564, 'Keep the nominal blur radius at 8.55 output pixels for all 360 frames. Apply the depth factors after the camera move. Leave the blossom and lettering outside the filter.',425,4)
    b.para(490, 564, 'The lot has 84 occupied spaces, with access aisles left clear. Stagger 13 walking paths and vary their starts. Check the coat edges and highlights before adding blur.',425,4)
    foot(8, 'Watch the entire daylight shot', 'wlanding')


def typepage():
    head(9, 'Let the flower come to rest', 'Give the shadow, the first contact and the quiet hold separate beats. Keep the type anchored to the picture.')
    frame(40, 130, 469, 3670, 'The verse in motion')
    note(537, 146, 372, 'Verse  /  151.40 to 155.34 s',
         'Start the verse 112 pixels from the left on the 926 px baseline. Set it at 59 px. The reference starts at 114 on the 989 px baseline, at 35 px with 0.036 em tracking.',5)
    note(537, 255, 372, 'Invitation  /  from 155.85 s',
         'Fade out the verse before contact. Bring in the invitation row from 157.85 s. Reset subtitle playback to off before judging the letterforms. Check again with captions enabled.',5)
    b.link(537, 389, 'Open all type settings', b.repo+'docs/studio/type.json')
    strip(438, [(3730,'Check the shadow'), (3731,'Check contact'), (3732,'Check for a slide')],139)
    foot(9, 'Watch the closing chapter', 'w07')


def resume():
    head(10, 'Reopen a shot without rebuilding the film', 'Keep this edition intact. Work in a new folder and store changed settings with the pictures they produced.')
    items = [
        (1546,'01   /   Read the plan',
         'Find the OP shot code and its linked lesson. Compare the old and current frames. Record one thing to change and one thing that must stay fixed.', [('Shot plan','plan'),('Asset register','register')]),
        (1775,'02   /   Recover the inputs',
         'Check the files against the private checksum list. Use city inputs for geometry and foregrounds, aerial inputs for the turn. Keep the original sea and voice tracks.', [('Finishing folder','westFinish'),('Source credits','wcredits')]),
        (3258,'03   /   Save a distinct style',
         'Copy the profile before changing it. Keep camera speed, palette, light, letter spacing and sound cues together. Test a wide view, a medium view and a close view.', [('Design records','wdesign'),('Studio directions',b.repo+'docs/studio/README.md')]),
        (3731,'04   /   Prove the edit',
         'Inspect the joins at speed. Check sync, title edges and motion on both sides of the change. Keep previous versions available. Record new approvals and credits.', [('Film folder','westHome'),('Spoken cues','wcue')]),
    ]
    for j,(f, title, copy, links) in enumerate(items):
        y=130+122*j
        b.picture(40,y,178,100,source[False,f])
        note(242, y+13, 649, title, copy, 3)
        b.link(242, y+88, *links[0], limit=183)
        b.link(446, y+88, *links[1], limit=260)
        if j<3:
            b.rule(40, y+111, 920)
    foot(10, 'Watch the chapters', 'westClips')


def check(path):
    tiles=Image.new('RGB',(5*289,2*203),'#D9CAC7')
    with fitz.open(path) as pdf:
        assert len(pdf)==len(TITLES) and [v[1] for v in pdf.get_toc()]==TITLES
        urls=set()
        total=0
        for i,p in enumerate(pdf):
            assert p.get_images()
            assert p.get_links()
            for link in p.get_links():
                total+=1
                if link['kind']==fitz.LINK_URI:
                    assert link['uri'].startswith('https://')
                    urls.add(link['uri'])
                elif link['kind']==fitz.LINK_GOTO:
                    assert 0<=link['page']<len(pdf)
                else:
                    assert link['kind']==fitz.LINK_NAMED and link.get('view')=='Fit'
                    assert 1<=int(link['page'])<=len(pdf)
            for w in p.get_text('words'):
                assert -1<=w[0]<=w[2]<=961 and -1<=w[1]<=w[3]<=667
            pix=p.get_pixmap()
            pix.save(stage/f'proof{i+1:02d}.png')
            tile=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
            tile.thumbnail((287,201),Image.Resampling.LANCZOS)
            tiles.paste(tile,((i%5)*289,(i//5)*203))
        assert urls==b.allurls
    tiles.save(stage/'layout.jpg',quality=94)
    print('Pages, destinations, links, bytes',len(TITLES),len(urls),total,path.stat().st_size)


if __name__ == '__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--test',action='store_true')
    cli.add_argument('--morning',type=Path)
    cli.add_argument('--west',type=Path)
    args=cli.parse_args()
    prepare(args)
    dest=stage/'layout.pdf' if args.test else b.K/'One Petal - Illustrated guide.pdf'
    if dest.exists() and not args.test:
        raise FileExistsError('Choose a fresh destination')
    b.new_document(dest, 'One Petal | East to West | Illustrated editing guide')
    for make in (cover, path, water, glass, strip_scene, church, space, arrivals, typepage, resume):
        make()
    b.doc.save()
    check(dest)
