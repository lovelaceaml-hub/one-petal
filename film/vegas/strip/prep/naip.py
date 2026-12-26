# air photograph with infrared, 0.6 m, from the public NAIP archive
import os; WORK=os.environ.get('ONE_PETAL_WORK','work')+'/'
import json,urllib.request,math,sys,numpy as np,rasterio
from rasterio.warp import reproject,Resampling
from rasterio.transform import Affine
from concurrent.futures import ProcessPoolExecutor
S=WORK
la0,lo0=36.14498,-115.23897; kx=111320*math.cos(math.radians(la0)); ky=110950
x0,y0,x1,y1,m=-3500,-7000,9200,3500,.6; W,H=int((x1-x0)/m),int((y1-y0)/m)
J=lambda u,d=None: json.load(urllib.request.urlopen(urllib.request.Request(u,data=d,headers={'Content-Type':'application/json'}),timeout=60))
def one(a):
    href,j0,j1=a; T=Affine(m/kx,0,lo0+x0/kx,0,-m/ky,la0+(y1-j0*m)/ky); out=np.zeros((4,j1-j0,W),'u1')
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY=5,GDAL_CACHEMAX=256,GDAL_HTTP_MULTIRANGE='YES',GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES'), rasterio.open(href) as s:
        reproject(rasterio.band(s,[1,2,3,4]),out,dst_transform=T,dst_crs='EPSG:4269',src_nodata=None,resampling=Resampling.cubic)
    return j0,out
if __name__=='__main__':
    tok=J('https://planetarycomputer.microsoft.com/api/sas/v1/token/naip')['token']
    bb=[lo0+x0/kx,la0+y0/ky,lo0+x1/kx,la0+y1/ky]
    q=J('https://planetarycomputer.microsoft.com/api/stac/v1/search',json.dumps(dict(collections=['naip'],bbox=bb,datetime='2024-01-01/2024-12-31',limit=30)).encode())['features']
    for f in q: print(f['id'],f['properties']['datetime'],flush=True)
    big=np.lib.format.open_memmap(S+'naip06.npy','w+','u1',(4,H,W)); n=1460
    with ProcessPoolExecutor(6) as ex:
        for j0,o in ex.map(one,[(f['assets']['image']['href']+'?'+tok,j,min(j+n,H)) for f in q for j in range(0,H,n)]):
            v=o.sum(0)>0; b=big[:,j0:j0+o.shape[1]]; k=v&(b.sum(0)==0); b[:,k]=o[:,k]
    print('hole',float((big[:, ::20, ::20].sum(0)==0).mean()))
