"""How the land tilts, for the whole visible half of the Earth: data/slope.bin, east and north slope of the ground at half the size of land.bin, from the open Terrain Tiles on AWS (zoom 6, about 2 km)."""
import numpy as np,cv2,concurrent.futures as cf; from geo import *; from relief import tile; from globe_maps import pyr
from scipy.ndimage import map_coordinates
WW,HH=21600,10800
def main():
    z=6; n=2**z; la0,lo0=spec.CHURCH_LATLON; T=[]
    for y in range(n):
        for x in range(n):
            ok=False
            for a in(0,.5,1):
                for b in(0,.5,1):
                    lo=np.radians((x+a)/n*360-180-lo0); la=np.arctan(np.sinh(np.pi*(1-2*(y+b)/n))); ok|=np.sin(la)*np.sin(np.radians(la0))+np.cos(la)*np.cos(np.radians(la0))*np.cos(lo)>.05
            if ok: T.append((z,x,y))
    G=np.zeros((n*256,n*256),np.float32); print('tiles',len(T),flush=True)
    with cf.ThreadPoolExecutor(16) as p:
        for (q,x,y),v in p.map(tile,T): G[y*256:y*256+256,x*256:x*256+256]=np.maximum(v,0)
    N=n*256; lo=(np.arange(WW)+.5)/WW; la=90-(np.arange(HH)+.5)*180/HH; Y=(1-np.arcsinh(np.tan(np.radians(np.clip(la,-85,85))))/np.pi)/2*N-.5; X=lo*N-.5; g=cv2.remap(G,np.repeat(X[None].astype(np.float32),2,0),np.repeat(Y[:2,None].astype(np.float32),WW,1),cv2.INTER_LINEAR); Z=np.empty((HH,WW),np.float32); del g
    for r in range(0,HH,600): Z[r:r+600]=cv2.remap(G,np.repeat(X[None].astype(np.float32),600,0),np.repeat(Y[r:r+600,None].astype(np.float32),WW,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    del G; st=np.pi*6371000/HH; c=np.maximum(np.cos(np.radians(la)),.08)[:,None].astype(np.float32); e=(np.roll(Z,-1,1)-np.roll(Z,1,1))/(2*st*c); s=np.zeros_like(Z); s[1:-1]=(Z[:-2]-Z[2:])/(2*st); k=lambda v:np.clip(np.sign(v)*np.sqrt(np.abs(v)/.5)*127+128,1,255).astype(np.uint8); o=np.stack([k(e),k(s)],-1); lo2,la2=np.radians((np.arange(WW)+.5)*360/WW-180-lo0),np.radians(la)
    for r in range(0,HH,600): v=np.sin(la2[r:r+600,None])*np.sin(np.radians(la0))+np.cos(la2[r:r+600,None])*np.cos(np.radians(la0))*np.cos(lo2)[None]; o[r:r+600][v<.0]=128
    o=((o[::2,::2].astype(np.uint16)+o[1::2,::2]+o[::2,1::2]+o[1::2,1::2]+2)//4).astype(np.uint8); pyr('slope.bin',o); cv2.imwrite(TMP+'slope_check.png',o[2400:3400,3000:4600,0])
main()
