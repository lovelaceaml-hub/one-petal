import urllib.request,urllib.parse,json,sys; from common import *; from concurrent.futures import ThreadPoolExecutor
def get(svc,ext,x0,y0,x1,y1,w,h,out):
    bb=f'{lo0+x0/kx},{la0+y0/ky},{lo0+x1/kx},{la0+y1/ky}'; q=dict(bbox=bb,bboxSR=4326,imageSR=4326,size=f'{w},{h}',f='image',**ext)
    for k in range(4):
        try:
            b=urllib.request.urlopen(svc+'/exportImage?'+urllib.parse.urlencode(q),timeout=200).read()
            if len(b)>20000: open(S+out,'wb').write(b); print(out,len(b),flush=True); return
            print(out,b[:200])
        except Exception as e: print(out,e,flush=True)
E3='https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer'; N='https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer'
J=[]
J+=[(N,dict(format='jpgpng',bandIds='0,1,2'),-54000+i*22500,-30000+j*25000,-31500+i*22500,-5000+j*25000,1500,1350,f'mn_{i}_{j}.jpg') for i in range(4) for j in range(4)]
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda a:get(*a),J))
