"""A three-shot contact sheet using identical timecodes in both editions."""
from argparse import ArgumentParser
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from recut import look
from recut.picture import Reader

STUDIES=((1462,'Liberty Island','Crown, flame and the far shore'),
         (1643,'Lower Manhattan','The ferry terminal, copper roofs and glass atrium'),
         (1818,'The Strip','Different jet heights, terrace lights and a slower bank'))


def sheet(previous,folder,out):
    fonts=look.FILM/'assets/fonts'
    font=lambda role,px:ImageFont.truetype(str(fonts/look.FONTS[role]),px)
    canvas=Image.new('RGB',(1920,2056),'#0c1119')
    pen=ImageDraw.Draw(canvas)
    def write(x,y,s,size,role='regular',fill='#f8f5ef',anchor='ls'):
        pen.text((x,y),s,font=font(role,size),anchor=anchor,fill=fill)
    write(54,80,'One Petal',64,'light')
    write(361,77,'JOURNEY    /    PICTURE STUDIES',21,'medium','#e7b4ac')
    write(1865,77,'24 fps     /     matched frames',23,'regular','#c0c8d3','rs')
    write(54,145,'East to West',30)
    write(966,145,'Journey',30,'medium','#f2beb7')
    source=Reader(previous)
    try:
        for n,(i,label,detail) in enumerate(STUDIES):
            old=source(i)
            new=cv2.imread(str(folder/f'r{i}.png'))
            if new is None or new.shape!=old.shape:
                raise ValueError('Missing full frame')
            y=167+611*n
            for x,pic in ((54,np.uint8(old//257)),(966,new)):
                im=Image.fromarray(cv2.cvtColor(pic,cv2.COLOR_BGR2RGB))
                canvas.paste(im.resize((900,506),Image.Resampling.LANCZOS),(x,y))
            write(54,y+55+506,label,35,'light')
            write(966,y+53+506,detail,24,'regular','#e2e5e9')
            write(900,y+53+506,f'{i//1440:02d}:{i//24%60:02d}:{i%24:02d}   /   {i}',22,'regular','#e7b4ac','rs')
    finally:source.close()
    pen.line((54,1987,1866,1987),fill='#36414d',width=1)
    write(54,2025,'Production study     /     Same timecodes, revised light and composition',21,'regular','#b8c4d1')
    write(1866,2025,'01   /   01',21,'medium','#b8c4d1','rs')
    out.parent.mkdir(parents=True,exist_ok=True)
    canvas.save(str(out),quality=95,subsampling=0)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for key in ('previous','folder','out'):
        parser.add_argument(key,type=Path)
    sheet(**vars(parser.parse_args()))
