"""Test strips of type under native blossoms and the flying hero.

Use only as a private calibration still. The letters deliberately cross the
foreground and span nearly the full height of the petal in several shots.
"""
from argparse import ArgumentParser
from pathlib import Path
import cv2
import numpy as np
from PIL import ImageFont,Image,ImageDraw
if __package__:
    from .sample import selected
    from .petal import foreground, crop
else:
    from sample import selected
    from petal import foreground, crop


def trial(font_dir, movie, out):
    main=ImageFont.truetype(str(font_dir/'PlusJakartaSans[wght].ttf'),size=276)
    main.set_variation_by_axes([750])
    # A repeating sample of diagonals, bowls and counters avoids cue text.
    frames=[(274,'AOMOX'),(283,'AOMOX'),(300,'AOMOX'),(407,'AVOX'),
            (515,'AMX'),(651,'AIVOMNOXA'),(827,'AVOMIAX'),(1021,'AOMOX'),
            (1239,'AVOX'),(1620,'AVOX'),(1723,'AVOX'),(2193,'AVOX')]
    sheet=[]
    for (i,pic),(_,word) in zip(selected(movie,[i for i,w in frames]),frames):
        plate=Image.new('L',(1920,1080))
        draw=ImageDraw.Draw(plate)
        x,y,a=crop(i)
        cx=x+a.shape[1]//2
        cy=y+a.shape[0]//2
        draw.text((cx+15,cy+10),word,255,font=main,anchor='mm')
        mask=np.asarray(plate,dtype='f4')/255.
        hold=foreground(i,pic)
        ink=mask*(1-hold)
        tone=(50,31,49) if i<621 or 780<=i<1400 else (220,238,246)
        raw=pic*(1.-ink[...,None])+np.array(tone)*ink[...,None]
        view=np.uint8(np.clip(np.rint(raw),0,255))
        # Opaque foreground must remain untouched even under a bright stroke.
        solid=(hold>=1.) & (mask>=1.)
        if not solid.any() or not ink.any() or not np.array_equal(view[solid],pic[solid]):
            raise ValueError(('Foreground or lettering not preserved',i))
        w,h=(960,652) if i<=285 else (464,315)
        tx=max(0,min(1920-w,cx-w//2))
        ty=max(0,min(1080-h,cy-h//2))
        cut=cv2.resize(view[ty:ty+h,tx:tx+w],(315,214),interpolation=cv2.INTER_AREA)
        cv2.putText(cut,str(i),(6,18),cv2.FONT_HERSHEY_SIMPLEX,.46,(7,5,9),3,cv2.LINE_AA)
        cv2.putText(cut,str(i),(6,18),cv2.FONT_HERSHEY_SIMPLEX,.46,(255,254,252),1,cv2.LINE_AA)
        sheet.append(cut)
        print(i,int(solid.sum()),int((mask*(1.-hold)).sum()),round(float((mask*hold).sum()/mask.sum()),3),flush=True)
    table=np.vstack([np.hstack(sheet[i:i+3])for i in range(0,len(sheet),3)])
    if not cv2.imwrite(str(out),table,[cv2.IMWRITE_JPEG_QUALITY,97]):
        raise OSError('Could not write private test sheet')


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('fonts',type=Path)
    args.add_argument('movie',type=Path)
    args.add_argument('out',type=Path)
    c=args.parse_args()
    trial(c.fonts,c.movie,c.out)
