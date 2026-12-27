"""Export stills from the 16-bit compositor before video compression."""
from pathlib import Path
import argparse
import numpy as np
import cv2
from heart import edit
from heart.reproject import required

PICKS={
    1:(465,'Temple'),
    2:(852,'Giza'),
    3:(1024,'Paris'),
    4:(1260,'Across the Atlantic'),
    5:(1400,'Liberty Island at twilight'),
    6:(1638,'Manhattan'),
    7:(1812,'Las Vegas Boulevard'),
    8:(2328,'Welcome'),
    9:(2988,'The galaxy'),
   10:(3259,'God is love'),
   11:(3677,'Morning at the church'),
   12:(3887,'The blossom'),
}

def save(folder,key):
    i,name=PICKS[key]
    for section,start,end in (('wall',666,777),('giza',757,974),('paris',932,1178)):
        if start<=i<end:
            for path in required(section,max(i,940) if section=='paris' else i,outer=True):
                if not path.is_file():
                    raise FileNotFoundError(path)
    frame=list(edit.frames(i,i+1))
    assert len(frame)==1 and frame[0][0]==i
    image=frame[0][1]
    assert image.shape==(1080,1920,3) and image.dtype==np.uint16
    folder.mkdir(exist_ok=True,parents=True)
    out=folder/('%02d - %s.png'%(key,name))
    tmp=folder/('.%02d.tmp.png'%key)
    if not cv2.imwrite(str(tmp),image,[cv2.IMWRITE_PNG_COMPRESSION,3]):
        raise OSError('PNG output failed')
    q=cv2.imread(str(tmp),cv2.IMREAD_UNCHANGED)
    if not np.array_equal(image,q):raise ValueError('PNG mismatch')
    tmp.replace(out)
    print(key,i,name,out.stat().st_size,flush=True)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('numbers',nargs='*',type=int)
    args=p.parse_args()
    for k in args.numbers or PICKS:
        save(args.folder,k)
