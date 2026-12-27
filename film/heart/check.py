"""Check the Heart picture, its edit clock and its connections to Daylight.

Pass the movie and review folder as positional arguments. For a clip, set the
first and exclusive last picture in film time. All files stay private.
"""
from pathlib import Path
import argparse
import csv
import numpy as np
from heart import edit
from recut import review

# Sample the approach, both sides and the end of each transition.
GROUPS={
    'first':(0,84,161,254,296,308,309,318,346,370,415,467,490,536,588,644),
    'wall':(662,665,666,670,686,703,720,728,731,739,745,750,753,755,757,759),
    'paving':(756,759,762,765,768,771,774,777,780,786,793,799,808,828,847,857),
    'corner':(882,906,916,922,928,932,936,938,940,941,942,943,944,946,948,950),
    'reveal':(951,954,957,960,963,966,969,972,973,974,978,984,995,1024,1040,1067),
    'tower':(1072,1083,1090,1098,1101,1104,1107,1110,1114,1119,1125,1132,1137,1144,1150,1156),
    'seine':(1158,1160,1164,1168,1172,1176,1178,1182,1188,1194,1200,1206,1212,1219,1224,1230),
    'ocean':(1236,1245,1250,1256,1263,1275,1296,1316,1338,1350,1366,1376,1388,1400,1413,1422),
    'torch':(1432,1441,1454,1464,1474,1484,1494,1504,1512,1522,1530,1540,1550,1560,1570,1580),
    'city':(1584,1595,1602,1610,1622,1638,1653,1664,1675,1681,1685,1688,1690,1691,1692,1693),
    'reflection':(1656,1660,1664,1670,1676,1682,1688,1694,1700,1706,1710,1713,1716,1719,1722,1726),
    'boulevard':(1696,1704,1713,1728,1744,1760,1781,1792,1805,1818,1831,1845,1853,1868,1880,1897),
    'fountain':(1907,1912,1916,1925,1936,1948,1960,1974,1986,1990,1995,2000,2003,2004,2005,2012),
    'evening':(2020,2040,2070,2100,2124,2139,2147,2148,2153,2172,2190,2214,2232,2244,2249,2251),
    'welcome':(2254,2264,2280,2290,2307,2320,2333,2348,2369,2390,2418,2450,2465,2475,2490,2499),
    'rise':(2504,2520,2546,2572,2590,2616,2640,2662,2682,2700,2712,2723,2734,2735,2736,2737),
    'galaxy':(2745,2774,2790,2815,2840,2875,2890,2908,2920,2932,2944,2956,2968,2980,2992,3004),
    'heart':(3010,3030,3070,3110,3146,3182,3214,3232,3240,3244,3259,3273,3283,3296,3307,3320),
    'return':(3332,3350,3364,3388,3400,3407,3408,3409,3430,3455,3482,3502,3521,3527,3528,3529),
    'focus':(3533,3543,3553,3563,3578,3588,3598,3607,3617,3626,3636,3645,3655,3666,3677,3685),
    'landing':(3693,3702,3710,3719,3727,3731,3736,3740,3754,3767,3785,3809,3827,3854,3872,3887),
}

def cadence(folder):
    with (folder/'changes.csv').open() as f:
        rows=list(csv.DictReader(f))
    motion=np.array([float(r['difference']) for r in rows])
    light=np.array([float(r['mean']) for r in rows])
    frames=np.array([int(r['frame']) for r in rows])
    if not np.all(np.isfinite(motion+light)) or not np.all(np.diff(frames)==1):
        raise ValueError('Invalid decoded sample')
    duplicates=frames[1:][motion[1:]==0.]
    if len(duplicates):
        raise ValueError(('Repeated luma samples',duplicates[:20].tolist()))
    if len(rows)<11:return
    # Compare each step with its local neighborhood. This flags a sudden
    # stop, a velocity spike or a single flash for inspection, even a
    # relatively dim one that would not reach the global bright limit.
    dt,dl=np.diff(light),np.diff(light,2)
    med=np.median(np.lib.stride_tricks.sliding_window_view(motion,11),axis=-1)
    m=motion[5:-5]
    index=frames[5:-5]
    low=index[(med>1.65)&(m<.20*med)]
    high=index[m>np.maximum(2.6*med,med+3.)]
    flash=frames[1:-1][(np.abs(dl)>7.)&(dt[:-1]*dt[1:]<0.)]
    for name,items in [('stops',low),('jumps',high),('flashes',flash)]:
        print(name,len(items),items[:20].tolist(),flush=True)
    print('luma range',float(light.min()),float(light.max()))

def inspect(path,folder,start=0,end=3888,view=False,silent=False):
    if not 0<=start<end<=3888:raise ValueError('Edit interval')
    old=review.GROUPS,review.CUTS
    try:
        review.GROUPS=GROUPS
        review.CUTS=edit.CUTS
        review.inspect(path,folder,start,end,view=view,silent=silent)
    finally:
        review.GROUPS,review.CUTS=old
    cadence(folder)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--end',type=int,default=3888)
    p.add_argument('--view',action='store_true')
    p.add_argument('--silent',action='store_true')
    inspect(**vars(p.parse_args()))
