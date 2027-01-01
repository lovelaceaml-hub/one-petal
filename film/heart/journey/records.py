"""Export the lens, casting and cut records into a fresh private directory.

Times are measured from the first picture. Stops exclude the numbered frame.
Survey axes are local to each city. Never join the two sets of coordinates
as a single world-space curve. The foreground shares the projected shot.
"""
from argparse import ArgumentParser
import csv
from contextlib import contextmanager
import json
from pathlib import Path

import numpy as np
from heart.journey import fold, pollen, release
from heart.journey.playback import CHAPTERS, STUDIES
from heart.journey.strip import camera
from heart.journey.sources import ROOT, checked
from heart.west import harbor


@contextmanager
def writer(folder, title, columns):
    path = folder/(title+'.csv')
    with path.open('x', encoding='utf-8', newline='') as raw:
        out = csv.writer(raw)
        out.writerow(columns)
        yield out
    with path.open(newline='',encoding='utf-8') as src:
        rows = list(csv.reader(src))
    checked(len(rows)>1 and all(len(r)==len(columns) for r in rows), title+' shape')
    print(title, len(rows)-1)


def cameras(folder):
    columns = ('frame','time_s','subject','east_m','north_m','elevation_m','azimuth_deg',
               'tilt_deg','roll_deg','horizontal_fov_deg','petal_x_px','petal_y_px',
               'petal_distance_mm','petal_lens_px')
    with writer(folder,'City cameras',columns) as out:
        n = 0
        for i in range(fold.START,fold.END):
            t = i/24
            foreground = fold.path(t)[:4]
            for name,start,end,lens in (
                ('Liberty and Hudson',1296,1724,harbor.lens),
                ('Boulevard and lake',1660,2004,camera.pose),
            ):
                if start<=i<end:
                    v = np.r_[lens(t),foreground]
                    checked(np.isfinite(v).all() and min(foreground[2:])>0,'Invalid camera')
                    out.writerow([i,round(t,8),name,*np.round(v,6)])
                    n+=1
        checked(n==772,'Expected both views in the 64-frame overlap')


def light(folder):
    # The camera faces negative Z. Positions are in mm, velocity in mm/frame.
    # Keep all 3 axes of both velocities and of the time-dependent turn term.
    columns = ('release','birth_frame','lifetime_frames','vertex','start_x_mm','start_y_mm',
               'start_z_mm','drift_x','drift_y','drift_z','target_x','target_y','target_z',
               'turn_x','turn_y','turn_z','drag','rate','phase','radius_mm','warmth','gain')
    grains = pollen.grains()
    checked(len(grains)==109 and pollen.SEED==60821,'Review the emission plan')
    with writer(folder,'Light on the petal',columns) as out:
        for j,g in enumerate(grains,1):
            v = np.r_[g.origin,g.drift,g.target,g.turn,g.drag,g.rate,g.phase,g.radius,g.warmth,g.gain]
            checked(np.isfinite(v).all() and g.origin[2]<0,'Invalid light')
            out.writerow([j,g.birth,g.lifetime,g.vertex,*v])


def edit(folder):
    notes=json.loads((ROOT/'docs/studio/journey/decisions.json').read_text())
    checked(notes['edit']['spans']==[list(g) for g in release.REELS],'Review picture changes')
    checked(sum(b-a for a,b in release.REELS)==1692,'Review the group coverage')
    index=[i for a,b,_ in CHAPTERS.values() for i in range(a,b)]
    checked(index==list(range(3888)),'Chapter timing changed')
    cols = ('group','use','first_frame','exclusive_stop','start_s','end_s','frames',
            'start_sample','stop_sample')
    sets = [('picture',[(a,b,i) for i,(a,b) in enumerate(release.REELS,1)]),
            ('chapter',CHAPTERS.values()),('motion study',STUDIES.values())]
    with writer(folder,'Edit and delivery',cols) as out:
        for kind,rows in sets:
            for a,b,t in rows:
                out.writerow([kind,t,a,b,round(a/24,8),round(b/24,8),b-a,a*2000,b*2000])


def people(folder, register):
    data=json.loads(register.read_text())
    checked(data['edition']=='Journey' and data['rate']==24 and (data['start'],data['stop'])==(3528,3888),
            'Check the performance register')
    checked(len(data['people'])==13 and len(data['vehicles'])==84,'Cast count')
    cols = ('id','index','height','stride','beat','lead','cue','hold','swing','stoop','turn',
            'lift_adjustment_m','groom_seed','clock_offsets_s','waypoints')
    with writer(folder,'Arrivals',(*cols,*data['wardrobe_fields'])) as out:
        for actor in data['people']:
            values=[json.dumps(actor[x],separators=(',',':')) if isinstance(actor[x],list)
                    else actor[x] for x in cols]
            out.writerow([*values,*actor['wardrobe']])
    cols=('id','row','profile','x_m','y_m','yaw_rad','size_factor','paint_srgb')
    with writer(folder,'Parked vehicles',cols) as out:
        for item in data['vehicles']:
            out.writerow([item[x] for x in cols])
    with writer(folder,'Performance beats',('action','time_in_shot_s','time_in_film_s','nearest_frame')) as out:
        for t,action in data['beats_s']:
            out.writerow([action,t,round(t+147,4),3528+round(t*24)])


def save(folder,register):
    checked(not folder.resolve().is_relative_to(ROOT),'Keep the export outside the checkout')
    folder.mkdir(parents=True,exist_ok=False)
    cameras(folder)
    light(folder)
    edit(folder)
    people(folder,register)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('register',type=Path)
    args=parser.parse_args()
    save(args.folder,args.register)
