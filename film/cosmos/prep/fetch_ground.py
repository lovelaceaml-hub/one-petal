"""Ground colour for the map stack. Levels 0..4: USDA NAIP 2024, 0.6 m, 4 bands (public domain) read from the Planetary Computer copy.
Levels 5..11: USGS National Map imagery tiles (public domain). Writes t/alb_L<k>.npy, uint8, rows x columns x bands."""
import sys,json,os,time,io,urllib.request as ur,numpy as np
from concurrent.futures import ThreadPoolExecutor
from geo import *; from geo import _AE
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MULTIRANGE='YES',GDAL_HTTP_MAX_RETRY='6',GDAL_HTTP_RETRY_DELAY='2',GDAL_CACHEMAX='300')
import rasterio; from rasterio.warp import reproject,Resampling; from affine import Affine
def J(x): return json.load(ur.urlopen(x,timeout=90))
def naip(k):
    p=px(k); f=f'{TMP}alb_L{k}.npy'
    if os.path.exists(f): return
    X,Y=np.meshgrid(np.linspace(-1,1,21)*LW/2*p,np.linspace(-1,1,21)*LH/2*p); lo,la=xy2ll(X,Y); bb=f'{lo.min()},{la.min()},{lo.max()},{la.max()}'
    items={}
    for y in('2024','2022'):
        u=f'https://planetarycomputer.microsoft.com/api/stac/v1/search?collections=naip&bbox={bb}&limit=250&datetime={y}-01-01/{y}-12-31'
        while u:
            d=J(u)
            for i in d['features']: 
                q=i['id'].split('_060_')[0].split('_030_')[0].replace('nv_','').replace('ca_','').replace('az_',''); items.setdefault(q,i)
            u=next((l['href'] for l in d['links'] if l['rel']=='next'),None) if len(d['features'])>=250 else None
    tok=J('https://planetarycomputer.microsoft.com/api/sas/v1/token/naip')['token']; out=np.zeros((4,LH,LW),np.uint8); print(k,len(items),'photos',flush=True)
    T=Affine(cb,sb,0,-sb,cb,0,0,0,1)*Affine(p,0,-LW/2*p,0,-p,LH/2*p)       # column,row to metres east,north
    import threading; L=threading.Lock()
    def one(i):
        g=np.array(i['geometry']['coordinates'][0]); x,y=ll2xy(g[:,0],g[:,1]); c0,c1=int(max(0,x.min()/p+LW/2-3)),int(min(LW,x.max()/p+LW/2+3)); r0,r1=int(max(0,LH/2-y.max()/p-3)),int(min(LH,LH/2-y.min()/p+3))
        if c1<=c0 or r1<=r0: return
        h='/vsicurl/'+i['assets']['image']['href']+'?'+tok; res=i['properties'].get('gsd',.6); ov=int(np.floor(np.log2(max(1,p/res)+1e-6)))-1
        for a in range(4):
            try:
                with rasterio.open(h,**({'overview_level':ov} if ov>=0 else {})) as r:
                    o=np.zeros((4,r1-r0,c1-c0),np.uint8); reproject(rasterio.band(r,[1,2,3,4]),o,dst_transform=T*Affine.translation(c0,r0),dst_crs=_AE,resampling=Resampling.cubic,src_nodata=None,num_threads=1,init_dest_nodata=True)
                with L: s=out[:,r0:r1,c0:c1]; m=(s.max(0)==0)&(o.max(0)>0); s[:,m]=o[:,m]
                return
            except Exception as e: err=e; time.sleep(2)
        print('failed',i['id'],err,flush=True)
    with ThreadPoolExecutor(6) as ex: list(ex.map(one,items.values()))
    np.save(f,np.moveaxis(out,0,-1)); print('L',k,'empty',(out.max(0)==0).mean(),flush=True)
def usgs(k):
    from PIL import Image; from scipy.ndimage import map_coordinates; f=f'{TMP}alb_L{k}.npy'; p=px(k); z=19-k; 
    if os.path.exists(f): return
    M=20037508.342789244; q=2*M/256/2**z; X,Y=grid(k,16); mx,my=xy2merc(X,Y); fx,fy=(mx+M)/q,(M-my)/q; x0,x1,y0,y1=int(fx.min()//256),int(fx.max()//256)+1,int(fy.min()//256),int(fy.max()//256)+1; big=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256,3),np.uint8); print(k,'z',z,big.shape,flush=True)
    def t(a):
        x,y=a
        for i in range(5):
            try: big[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=np.asarray(Image.open(io.BytesIO(ur.urlopen(f'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x%2**z}',timeout=40).read())).convert('RGB')); return
            except Exception as e: err=e; time.sleep(1)
        print('miss',a,err)
    with ThreadPoolExecutor(12) as ex: list(ex.map(t,[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]))
    out=np.zeros((LH,LW,3),np.uint8)
    for a in range(0,LH,240):
        X,Y=grid(k,1,a,a+240); mx,my=xy2merc(X,Y); c=[(M-my)/q-y0*256-.5,(mx+M)/q-x0*256-.5]
        for b_ in range(3): out[a:a+240,:,b_]=map_coordinates(big[...,b_],c,order=1,mode='nearest')
    np.save(f,out); print('L',k,'done',flush=True)
def gibs(k,layer,time_,ext,name,z=None,bands=3):
    """NASA GIBS tiles (public domain): Landsat WELD true colour and the 30 m man-made surface map"""
    from PIL import Image; from scipy.ndimage import map_coordinates; f=f'{TMP}{name}_L{k}.npy'; p=px(k); z=z or 19-k
    if os.path.exists(f): return
    M=20037508.342789244; q=2*M/256/2**z; X,Y=grid(k,16); mx,my=xy2merc(X,Y); fx,fy=(mx+M)/q,(M-my)/q; x0,x1,y0,y1=int(fx.min()//256),int(fx.max()//256)+1,int(fy.min()//256),int(fy.max()//256)+1; big=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256,bands),np.uint8); miss=[0]
    def t(a):
        x,y=a
        for i in range(4):
            try: big[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=np.asarray(Image.open(io.BytesIO(ur.urlopen(f'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/{time_}GoogleMapsCompatible_Level12/{z}/{y}/{x%2**z}.{ext}',timeout=40).read())).convert('RGB' if bands==3 else 'RGBA'))[...,:bands]; return
            except Exception as e: time.sleep(1)
        miss[0]+=1
    with ThreadPoolExecutor(12) as ex: list(ex.map(t,[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]))
    out=np.zeros((LH,LW,bands),np.uint8)
    for a in range(0,LH,240):
        X,Y=grid(k,1,a,a+240); mx,my=xy2merc(X,Y); c=[(M-my)/q-y0*256-.5,(mx+M)/q-x0*256-.5]
        for b_ in range(bands): out[a:a+240,:,b_]=map_coordinates(big[...,b_],c,order=1,mode='nearest')
    np.save(f,out); print(name,'L',k,'z',z,big.shape,'missing tiles',miss[0],flush=True)
if __name__=='__main__':
  for a in sys.argv[1:]:
    t0=time.time()
    if a[0]=='w': gibs(int(a[1:]),'Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual','2000-12-01/','jpg','weld',min(12,19-int(a[1:])))
    elif a[0]=='m': gibs(int(a[1:]),'Landsat_Global_Man-made_Impervious_Surface','','png','imp',min(12,19-int(a[1:])),4)
    else: k=int(a); (naip if k<5 else usgs)(k)
    print(a,'%.0f s'%(time.time()-t0),flush=True)
