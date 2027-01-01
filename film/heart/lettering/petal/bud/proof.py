"""Open a proof with the original film camera and a small piece of test type."""
from argparse import ArgumentParser
from pathlib import Path
import os
os.environ.setdefault('LP_NUM_THREADS','1')
import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator

from petal.sample import selected
from petal import foreground
from clean import restore
from comps.engine import Pose,shoot

if __package__:
    from .bud import flora
else:
    from bud import flora

cv2.setNumThreads(1)
SAMPLES=(277,281,284,287,291,295,299,303,306,309,313,316,319,322,325,328)
STUDY=PchipInterpolator(
    [275,283,292,302,312,322,331],
    [[953,577,148,-5],[972,545,140,-4.5],[1001,490,129,-3.2],
     [1045,431,119,-1.6],[1063,373,105,.7],[1042,324,94,2.4],[1003,293,87,3.8]])


def study(master,label,dest):
    samples=[]
    for i,raw in selected(master,SAMPLES):
        pic=restore(i,raw)
        petal=foreground(i,pic)
        plants=flora(i,pic)
        visible=(1.-petal)*(1.-plants)
        x,y,h,bank=STUDY(i)
        text=Pose(label,x,y,h,face='cloud',gap=.012,alpha=.96,bank=bank,
                  yaw=-8.+.17*(i-275),pitch=-4.,bow=.066,wrap=-.29,
                  focus=.9,depth=.9,phase=(i-302)/57.,polish=.57)
        layer,box=shoot(text)
        a=layer[:,:,3]
        count=float(a.sum())
        if count<=1:
            raise ValueError(('No lettering',i))
        hidden=float((a*(1.-visible)).sum())/count
        leaves=float((a*plants*(1.-petal)).sum())/count
        print(i,round(hidden,4),round(leaves,4),flush=True)
        image=pic.astype('f4')
        image += (layer[:, :, :3]-image*a[:, :, None])*visible[:, :, None]
        keep=(visible==0.)&(a>.16)
        if np.any(image[keep]!=pic[keep]):
            raise ValueError(('Opaque foreground damaged',i))
        view=np.uint8(np.clip(image,0,255))
        tile=cv2.resize(view,(560,315),interpolation=cv2.INTER_AREA)
        cv2.putText(tile,str(i),(10,23),0,.65,(15,4,25),3,cv2.LINE_AA)
        cv2.putText(tile,str(i),(10,23),0,.65,(245,238,245),1,cv2.LINE_AA)
        samples.append(tile)
    sheet=np.vstack([np.hstack(samples[j:j+2]) for j in range(0,len(samples),2)])
    if not cv2.imwrite(str(dest),sheet,[cv2.IMWRITE_JPEG_QUALITY,96]):
        raise OSError('Unable to save private test')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('master',type=Path)
    parser.add_argument('dest',type=Path)
    parser.add_argument('--label',default='OPEN LETTER')
    args=parser.parse_args()
    study(args.master,args.label,args.dest)
