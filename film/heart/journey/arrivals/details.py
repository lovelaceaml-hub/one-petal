"""Show one true Cycles performance with and without its depth filter.

These moving strips are for timing and footwork review. No subject, card or
closing mix is added. Rebuild from the archived motion once the set is restored.
"""
import argparse
from pathlib import Path
from subprocess import Popen, PIPE, run
from tempfile import TemporaryDirectory
import os

import cv2
import numpy as np

from heart.sunrise.lens import camera,film
from heart.west.ending import FixedLens
from heart.sunrise import HOME,inspect_motion

WIDTH, HEIGHT = 1440, 348
TOPY = 545
ROWS = 464
CROP = (1920, ROWS)


def projection(pic,place,blur=True):
    left,top,zoom=place
    h,w=pic.shape[:2]
    k=w/(1920*zoom)
    m=np.float64([[k,0,w*left+(k-1)*.5],[0,k,h*top+(k-1)*.5+k*TOPY]])
    if blur and k>1.47:
        pic=cv2.GaussianBlur(pic,(5,5),.34*k)
    return cv2.warpAffine(pic,m,CROP,flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)


def strip(panel,y,img):
    panel[y:y+HEIGHT]=cv2.resize(np.uint8(img//257),(WIDTH,HEIGHT),interpolation=cv2.INTER_AREA)


def compare(lens,i):
    q=camera(i/24)
    dif,mask=lens.walkers(i)
    direct=film(projection(lens.plate,q)+projection(dif,q))
    blurred=lens.background(i)[TOPY:TOPY+ROWS]
    assert lens.iris(i/24)==8.55 and mask.max()>0 and direct.shape==blurred.shape
    panel=np.full((810,WIDTH,3),[27,20,16],dtype='u1')
    strip(panel,53,direct)
    strip(panel,450,blurred)
    for x,y,t,shade in [(24,34,'ONE PETAL    /    ARRIVALS         +         Lighting and footwork',236),
                        (24,432,'Camera background         /         8.55 px fixed aperture',222),
                        (1060,34,f'FRAME   {i}        /        {(i-3528)/24:05.2f} s',207)]:
        cv2.putText(panel,t,(x,y),cv2.FONT_HERSHEY_SIMPLEX,.70,(shade,shade,shade),1,cv2.LINE_AA)
    return panel


def write(dest,first,stop):
    if not 3535<=first<stop<=3888 or dest.suffix!='.mp4' or dest.exists():
        raise ValueError('Use an empty destination and a complete shot interval')
    if dest.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
        raise ValueError('Use a private output outside the checkout')
    dest.parent.mkdir(parents=True,exist_ok=True)
    lens=FixedLens(moving='company')
    with TemporaryDirectory(dir=dest.parent) as tmp:
        p=Path(tmp)/'inspect.mp4'
        cmd=['ffmpeg','-nostdin','-v','error','-filter_threads','1','-f','rawvideo',
             '-pix_fmt','bgr24','-s','1440x810','-r','24','-i','-','-an','-frames:v',str(stop-first),
             '-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709',
             '-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','fast',
             '-threads','1','-crf','15','-movflags','+faststart',str(p)]
        with Popen(cmd,stdin=PIPE) as encoder:
            for i in range(first,stop):
                inspect_motion.read_frame(HOME/'company',i)
                encoder.stdin.write(memoryview(compare(lens,i)))
                if (i-first)%24==0:
                    print('Checked',i,flush=True)
        if encoder.returncode:
            raise ValueError('Encoding error')
        info=run(['ffprobe','-v','error','-select_streams','v:0','-count_frames',
                  '-show_entries','stream=nb_read_frames','-of','default=nk=1:nw=1',str(p)],
                  check=True,capture_output=True)
        if int(info.stdout)!=stop-first:
            raise ValueError('Decoded the wrong number of pictures')
        os.link(p,dest)
        print('Motion detail',first,stop,'pictures',stop-first)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dest',type=Path)
    cli.add_argument('first',type=int)
    cli.add_argument('stop',type=int)
    write(**vars(cli.parse_args()))
