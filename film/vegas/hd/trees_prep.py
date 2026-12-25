"""Trees within 640 m: height from USGS lidar, green from USDA NAIP near infrared (both public domain). -> data/trees_640m.npz
Only needed to make that file again: python trees_prep.py"""
import json, os, urllib.request, numpy as np, rasterio, math
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from scipy.ndimage import *
H=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(H,'..','data','')
la,lo=36.14498,-115.23897; crs='+proj=aeqd +lat_0=%.5f +lon_0=%.5f +datum=WGS84 +units=m'%(la,lo)
def tok(u): return json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?href='+u))['href']
R=1000.; m=.5; n=int(2*R/m); d=R/111000.; dx=d/math.cos(math.radians(la)); f=os.path.join(H,'cache','ndvi.npy')
try: nd=np.load(f)
except OSError:
    q={"collections":["naip"],"bbox":[lo-dx,la-d,lo+dx,la+d],"datetime":"2024-01-01/2024-12-31","limit":20}
    r=json.load(urllib.request.urlopen(urllib.request.Request('https://planetarycomputer.microsoft.com/api/stac/v1/search',json.dumps(q).encode(),{'Content-Type':'application/json'})))
    nd=np.full((n,n),np.nan,'f4'); tr=from_origin(-R,R,m,m)
    for i in r['features']:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MAX_RETRY='5',GDAL_HTTP_RETRY_DELAY='2'):
            with rasterio.open(tok(i['assets']['image']['href'])) as s, WarpedVRT(s,crs=crs,transform=tr,width=n,height=n,resampling=Resampling.bilinear) as v: a=v.read([1,4]).astype('f4')
        k=(a.sum(0)>0)&np.isnan(nd); nd[k]=((a[1]-a[0])/np.maximum(a[1]+a[0],1))[k]; print(i['id'],k.mean(),flush=True)
    np.save(f,nd)
z=np.load(D+'map_to_plan.npz'); Rm,t=z['R'],z['t']; hf=640.
X,Y=np.meshgrid((np.arange(2560)+.5)*.5-hf,hf-(np.arange(2560)+.5)*.5); p=(np.stack([X.ravel(),Y.ravel()],1)-t)@Rm; u=(p[:,0]+R)/m-.5; v=(R-p[:,1])/m-.5; ndp=map_coordinates(np.nan_to_num(nd),[v,u],order=1).reshape(X.shape)
L=np.load(D+'lidar_half_metre.npz'); top=L['top'].astype('f4')/100; g=L['g'].astype('f4')/100; bad=top<-300; i=distance_transform_edt(bad,return_distances=False,return_indices=True); top=top[tuple(i)]; bg=g<-300; w=(~bg).astype('f4'); G0=gaussian_filter(np.where(bg,0,g),10)/np.maximum(gaussian_filter(w,10),1e-4); G1=gaussian_filter(np.where(bg,0,g),60)/np.maximum(gaussian_filter(w,60),1e-6); G=np.where(gaussian_filter(w,10)<1e-3,G1,G0)
h=top-G; rough=np.abs(top-median_filter(top,5)); rg=gaussian_filter(rough,1.6)
nds=gaussian_filter(ndp,1.)
# distance of each height from the best plane through its 5 by 5 surroundings: roofs lie flat on it, crowns do not
k=np.arange(-2,3); kx=np.tile(k,(5,1)); q=np.nan_to_num(top); mu=uniform_filter(q,5); sx=convolve(q,kx[:, ::-1]/50.); sy=convolve(q,kx.T[::-1]/50.); m2=uniform_filter(q*q,5); res=np.sqrt(np.maximum(m2-mu*mu-2.*(sx*sx+sy*sy),0)); rm=median_filter(res,7)
veg=(h>1.8)&((rm>.42)|((rm>.24)&(nds>.05))); veg=binary_opening(veg,iterations=2); lone=(h>6)&(median_filter(top,11)-G<3)&(rm>.2); veg|=binary_dilation(lone,iterations=2)&(h>2.); veg=binary_closing(veg,iterations=2)&(h>1.2)
flat=binary_opening((h>2.2)&(rm<.2),iterations=3); lb,nb=label(flat); sz=np.bincount(lb.ravel()); ok=sz*.25>60; ok[0]=False; bld=binary_fill_holes(binary_closing(ok[lb],iterations=4)); veg&=~(binary_dilation(bld,iterations=3)&(nds<.16)); veg&=~binary_erosion(bld,iterations=3); veg=binary_opening(veg,iterations=1)
print('veg share',veg.mean(),'ndvi',np.percentile(ndp,[5,50,95]))
hs=gaussian_filter(np.where(veg,h,0),1.4); pk=(maximum_filter(hs,7)==hs)&(hs>1.6)&veg; from skimage.segmentation import watershed
mk,cnt=label(pk); lab=watershed(-hs,mk,mask=binary_dilation(veg,iterations=1)); ar=np.bincount(lab.ravel(),minlength=cnt+1)[1:]*.25; ij=np.array(center_of_mass(pk,mk,np.arange(1,cnt+1))).reshape(-1,2); hh=maximum(np.where(veg,h,0),lab,np.arange(1,cnt+1)); nn=mean(ndp,lab,np.arange(1,cnt+1)); T=np.stack([(ij[:,1]+.5)*.5-hf,hf-(ij[:,0]+.5)*.5,hh,np.sqrt(ar/np.pi),nn],1).astype('f4'); print(len(T),np.percentile(T[:,2],[5,50,95,99.5]),np.percentile(T[:,3],[5,50,95]))
np.savez_compressed(D+'trees_640m.npz',trees=T,mask=np.packbits(binary_dilation(veg,iterations=2)))
