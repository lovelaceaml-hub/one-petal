"""Height of the ground, from the open Terrain Tiles on AWS (in the United States USGS 3DEP, public domain; elsewhere SRTM, GMTED2010 and others, see prep/downloads.csv).
Writes t/dem_L<k>.npy (float32 metres, a quarter of the level's size) for the shading of open ground, and data/relief.npy: levels 1 3 5 7 9, half metres above the church entrance, for the camera."""
import os,sys,time,urllib.request,concurrent.futures as cf,numpy as np,cv2; from geo import *; from scipy.ndimage import map_coordinates
U='https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'; D=DL+'dem/'; os.makedirs(D,exist_ok=True)
def tile(a):
    z,x,y=a; f=f'{D}{z}_{x}_{y}.png'
    if not os.path.exists(f):
        for i in range(5):
            try: b=urllib.request.urlopen(urllib.request.Request(U%(z,x%2**z,y),headers={'User-Agent':'terrain-prep/1.0'}),timeout=60).read(); open(f+'.t','wb').write(b); os.replace(f+'.t',f); break
            except Exception as e:
                if i==4: raise
                time.sleep(2**i)
    v=cv2.imread(f); return a,v[...,2]*256.+v[...,1]+v[...,0]/256.-32768
def dem_ll(lo,la,m):
    """metres at longitudes and latitudes, for a sample spacing of m metres"""
    z=int(np.clip(np.ceil(np.log2(156543.*.8/m)),3,14)); n=2**z*256; X=(lo+180)/360*n-.5; Y=(1-np.arcsinh(np.tan(np.radians(np.clip(la,-84,84))))/np.pi)/2*n-.5; x0,x1,y0,y1=[int(v)//256 for v in(X.min()-1,X.max()+2,Y.min()-1,Y.max()+2)]; T=[(z,x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]; G=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),np.float32)
    with cf.ThreadPoolExecutor(12) as p:
        for (q,x,y),v in p.map(tile,T): G[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=v
    return map_coordinates(G,[Y-y0*256,X-x0*256],order=1,mode='nearest',output=np.float32),z,len(T)
def dem(k,st=4):
    f=f'{TMP}dem_L{k}{"" if st==4 else "_"+str(st)}.npy'
    if os.path.exists(f): return np.load(f)
    X,Y=grid(k,st); lo,la=xy2ll(X,Y); lo=np.where(lo>90,lo-360,lo); v,z,n=dem_ll(lo,la,st*px(k)); np.save(f,v); print('level',k,'zoom',z,'tiles',n,'%.0f to %.0f m'%(v.min(),v.max()),flush=True); return v
if __name__=='__main__':
    o=[]; e0=None
    for k in range(0,11):
        v=dem(k); e0=float(v[v.shape[0]//2,v.shape[1]//2]) if e0 is None else e0
        if k in(1,3,5,7,9): o.append(np.clip((v-e0)*2,-32000,32000).astype(np.int16))
    np.save(DATA+'relief.npy',np.stack(o)); print('church at %.1f m'%e0,o[0].shape)
