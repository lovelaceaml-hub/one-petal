"""Inspect luminance changes across an entire decode, including each reel join."""
import argparse
import csv
from pathlib import Path

import av
import cv2
import numpy as np

from recut.deliver import check, CUTS

# Zero-based still positions in the new edit. Adjacent samples around the
# camera transitions deliberately overlap the groups.
GROUPS={
    'bloom': (0,54,90,137,188,231,264,297,308,309,363,416,467,503,548,573),
    'land': (576,599,638,672,689,703,714,728,741,762,773,792,817,834,851,867),
    'desert-city': (820,838,848,852,858,864,870,876,882,888,894,900,906,912,918,924,930,941,951,966),
    'crossing': (973,991,1007,1008,1019,1031,1037,1043,1051,1058,1066,1072,1084,1096,1111,1123,1127,1128,1138,1152),
    'city': (1168,1185,1203,1224,1242,1261,1284,1309,1366,1415,1469,1494,1512,1526,1527,1531,1548,1572,1617,1640),
    'rise': (1652,1700,1737,1752,1764,1776,1788,1800,1812,1824,1840,1860,1884,1904,1934,1960,1992,2015,2016,2044),
    'stars': (2056,2072,2085,2097,2108,2118,2128,2136,2155,2168,2181,2204,2226,2245,2256,2272,2284,2296,2308,2321),
    'sphere': (2333,2352,2365,2379,2389,2404,2418,2434,2451,2468,2480,2490,2495,2496,2500,2509,2521,2530,2548,2562),
    'return': (2571,2586,2600,2614,2619,2626,2632,2639,2644,2650,2657,2663,2672,2682,2694,2709),
    'doors': (2664,2680,2698,2716,2734,2752,2764,2771,2776,2780,2784,2790,2800,2810,2820,2830,2846,2852,2868,2879),
}


def read(path, count, first=0):
    with av.open(str(path)) as source:
        video=source.streams.video[0]
        video.codec_context.thread_count=2
        n=0
        for frame in source.decode(video):
            if frame.pts!=n*1000 or frame.time_base*24000!=1 or frame.is_corrupt:
                raise ValueError(('picture clock',n))
            plane=frame.planes[0]
            dtype=np.uint16 if frame.format.name=='yuv420p10le' else np.uint8
            b=np.dtype(dtype).itemsize
            luma=np.frombuffer(plane,dtype).reshape(-1,plane.line_size//b)[:1080,:1920]
            # Work at the same video levels in both editions.
            y=cv2.resize(luma,(384,216),interpolation=cv2.INTER_AREA).astype('f')/b**2
            yield n+first,frame,y
            n+=1
        if n!=count:
            raise ValueError(('decoded count', n, count))


def sheet(output,frames,n=4):
    if not frames:return
    w,h=336,189
    buf=np.zeros((((len(frames)+n-1)//n)*h,w*n,3),np.uint8)
    for j,(i,q) in enumerate(sorted(frames.items())):
        a,b=divmod(j,n)
        pic=buf[a*h:a*h+h,b*w:b*w+w]
        pic[:]=q
        cv2.rectangle(pic,(0,0),(92,17),(8,8,8),-1)
        cv2.putText(pic,'%04d %6.2f'%(i,i/24),(3,13),cv2.FONT_HERSHEY_SIMPLEX,.415,
                    (198,222,255),1,cv2.LINE_AA)
    if not cv2.imwrite(str(output),buf,[cv2.IMWRITE_JPEG_QUALITY,96]):
        raise OSError('sheet')


def inspect(path,folder,start=0,end=CUTS[-1],view=False,silent=False):
    n=end-start
    packets=check(path,n,master=not view,silent=silent)
    folder.mkdir(exist_ok=True,parents=True)
    wanted=set().union(*GROUPS.values())
    pics={}
    previous=None
    rows=[]
    with (folder/'changes.csv').open('w',newline='') as f:
        csvout=csv.writer(f)
        csvout.writerow(['frame','seconds','mean','deviation','min','max','difference','change_99','moving_pixels'])
        for i,frame,y in read(path,n,start):
            if i in wanted:
                pics[i]=frame.reformat(width=336,height=189,format='bgr24',src_colorspace='ITU709',
                                       interpolation='AREA').to_ndarray().copy()
            if previous is None:previous=y
            diff=cv2.absdiff(previous,y)
            d=diff.mean().item()
            extreme=np.partition(diff.ravel(),int(.99*diff.size))[int(.99*diff.size)].item()
            motion=np.count_nonzero(diff>.5)
            rows.append((i,d,extreme,motion))
            csvout.writerow([i,round(i/24,4),round(float(y.mean()),4),round(float(y.std()),4),
                             float(y.min()),float(y.max()),round(d,5),extreme,motion])
            previous=y
            if (i-start+1)%240==0:print('decoded',i,flush=True)
    for name,seq in GROUPS.items():
        sheet(folder/(name+'.jpg'),{i:pics[i] for i in seq if i in pics})
    print('Decoded',len(rows),'in presentation order;',len(set(packets)),'unique packets')
    print('Identical small luma images', [r[0] for r in rows[1:] if r[1]==0][:24])
    print('Largest differences',[(i,round(m,2)) for i,m,_,_ in sorted(rows,key=lambda r:-r[1])[:12]])
    print('Join differences',[(i,round(m,3)) for i,m,_,_ in rows if i in CUTS or i in (2616,2640,2661)])
    print('Done',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--end',type=int,default=CUTS[-1])
    p.add_argument('--view',action='store_true')
    p.add_argument('--silent',action='store_true')
    inspect(**vars(p.parse_args()))
