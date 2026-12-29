"""Check type passing behind the rooftop. The type is a staging test only."""
from argparse import ArgumentParser
from pathlib import Path
import json
import cv2
import numpy as np
from PIL import Image, ImageFont, ImageDraw
from scipy.interpolate import PchipInterpolator

if __package__:
    from .bake import frames
    from .door import foreground, church
else:
    from bake import frames
    from door import foreground, church

POSITIONS = PchipInterpolator(
    [2133,2170,2193,2204,2212,2220,2228,2238,2243],
    [[950,280,92],[965,302,119],[976,336,145],[980,369,158],
     [978,407,170],[968,456,184],[961,537,198],[959,600,207],[959,607,210]])
SHEET = (2151,2193,2204,2208,2212,2216,2220,2224,
         2226,2228,2230,2232,2234,2236,2238,2242)


def test_shape(font, label):
    imp = ImageFont.truetype(str(font),size=260)
    imp.set_variation_by_axes([730])
    image = Image.new('L',(1500,500))
    draw = ImageDraw.Draw(image)
    draw.text((750,250),label,fill=255,font=imp,anchor='mm')
    a = np.asarray(image)
    y,x = np.where(a)
    if not len(x) or min(x)<1 or max(x)>=1499:
        raise ValueError('Use a short sample')
    return a[min(y):max(y)+1,min(x):max(x)+1]


def trial(c):
    a = test_shape(c.font,c.label)
    sheet = []
    areas = {}
    for i,p in frames(c.master):
        x,y,h = POSITIONS(i)
        w = a.shape[1]/a.shape[0]*h
        transform = np.float32([[w/a.shape[1],0,x-w/2],[0,h/a.shape[0],y-h/2]])
        mat = cv2.warpAffine(a,transform,(1920,1080))
        j = foreground(i,p)
        m = church(i)
        keep = mat*(1.-j)/255.
        areas[i] = [round(float((mat*v).sum()/mat.sum()),6) for v in (j,m)]
        if np.any(keep[m==1.]>0):
            raise ValueError(('Leak through opaque wall',i))
        if i in SHEET:
            view = p*(1.-keep[...,None])+np.array([227.,246.,255.],'f4')*keep[...,None]
            q = cv2.resize(np.uint8(view)[145:820,350:1570],(565,312),interpolation=cv2.INTER_AREA)
            cv2.putText(q,str(i),(5,19),0,.6,(0,0,0),3,cv2.LINE_AA)
            cv2.putText(q,str(i),(5,19),0,.6,(255,255,255),1,cv2.LINE_AA)
            sheet.append(q)
    if len(sheet)!=len(SHEET):
        raise ValueError('Missing frames')
    out = np.vstack([np.hstack(sheet[i:i+2]) for i in range(0,len(sheet),2)])
    if not cv2.imwrite(str(c.sheet),out):
        raise OSError('Could not write proof')
    print(json.dumps(areas,indent=2))


if __name__=='__main__':
    args = ArgumentParser(description=__doc__)
    args.add_argument('master',type=Path)
    args.add_argument('font',type=Path)
    args.add_argument('sheet',type=Path)
    args.add_argument('--label',default='BOOX')
    trial(args.parse_args())
