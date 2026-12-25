"""The camera stays above Las Vegas, so the far side of the Earth is never in the picture.
Clears it (more than 98 degrees away) in the largest level of the two big globe maps, which saves disk space and a third of the download."""
import numpy as np,os,subprocess; from geo import DATA,spec
W,H=21600,10800; la0,lo0=np.radians(spec.CHURCH_LATLON); lon=(np.arange(W)+.5)/W*2*np.pi-np.pi
for n,c in(('land.bin',3),('cloud.bin',2)):
    p=DATA+n; m=np.memmap(p,np.uint8,'r+',shape=(H,W,c))
    for y in range(H):
        la=np.pi/2-(y+.5)/H*np.pi; far=np.sin(la)*np.sin(la0)+np.cos(la)*np.cos(la0)*np.cos(lon-lo0)<np.cos(np.radians(98))
        if m[y][far].any(): m[y,far]=0
    m.flush(); del m; subprocess.run(['fallocate','--dig-holes',p]); print(n,os.path.getsize(p)>>20,'MB, on disk',os.stat(p).st_blocks>>11)
