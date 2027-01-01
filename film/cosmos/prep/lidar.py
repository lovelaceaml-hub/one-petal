"""The measured surface round the church from the 2022 USGS survey of Clark County (public domain), read from the open point tree on AWS (entwine format).
About 60 laser points on every square metre, so roofs, kerbs, parked cars and every tree crown have their true shape, and the strength of the echo draws road paint and roof edges without any sunlight in them.
python lidar.py 0 1   writes t/lid_L<k>.npz for level k of the map stack: top (highest point, cm), gnd (bare ground, cm), ref (echo strength), veg (share of split echoes), n"""
import sys,os,io,json,time,urllib.request as ur,numpy as np,numba as nb,shapely; from concurrent.futures import ThreadPoolExecutor
from geo import *; import laspy
URL='https://s3-us-west-2.amazonaws.com/usgs-lidar-public/NV_ClarkCo_2_B22/'
def get(p,n=6):
    for i in range(n):
        try: return ur.urlopen(URL+p,timeout=90).read()
        except Exception as e: err=e; time.sleep(1+2*i)
    raise err
def poly2(k):
    """frame metres from web map metres: a cubic fitted over the frame, right to a millimetre"""
    from pyproj import Transformer; h=np.array([LW,LH])*px(k)/2+40; g=np.linspace(-1,1,25); X,Y=[a.ravel() for a in np.meshgrid(g*h[0],g*h[1])]; mx,my=xy2merc(X,Y); c=(mx.mean(),my.mean()); s=np.ptp(mx)/2; u,v=(mx-c[0])/s,(my-c[1])/s; A=np.stack([u**i*v**j for i in range(4) for j in range(4-i)],1); P=np.linalg.lstsq(A,np.stack([X,Y],1),rcond=None)[0]; print('fit error m',abs(A@P-np.stack([X,Y],1)).max()); return c,s,P,shapely.convex_hull(shapely.multipoints(np.stack([mx,my],1)))
@nb.njit(fastmath=True)
def put(mx,my,z,I,nr,cl,cx,cy,s,P,p,top,gnd,ref,n,veg):
    R,C=top.shape
    for i in range(len(mx)):
        if cl[i]==7 or cl[i]==18: continue
        u=(mx[i]-cx)/s; v=(my[i]-cy)/s; x=0.; y=0.; q=0; a=1.
        for e in range(4):
            b=a
            for f in range(4-e): x+=P[q,0]*b; y+=P[q,1]*b; q+=1; b*=v
            a*=u
        c=int(np.floor(x/p+C/2)); r=int(np.floor(R/2-y/p))
        if r<0 or c<0 or r>=R or c>=C: continue
        Z=int(round(z[i]*100))
        if Z>top[r,c]: top[r,c]=Z
        if cl[i]==2 and Z<gnd[r,c]: gnd[r,c]=Z
        n[r,c]+=1; ref[r,c]+=I[i]
        if nr[i]>1: veg[r,c]+=1
def level(k,depth):
    t0=time.time(); f=f'{TMP}lid_L{k}.npz'; e=json.loads(get('ept.json')); b=e['bounds']; c,s,P,G=poly2(k); p=px(k); todo=['0-0-0-0']; H={}; J=[]
    def cell(q): d,x,y,z=q; S=(b[3]-b[0])/2**d; return shapely.box(b[0]+x*S,b[1]+y*S,b[0]+(x+1)*S,b[1]+(y+1)*S)
    G_=G; shapely.prepare(G_); stack=[(0,0,0,0)]; H.update(json.loads(get('ept-hierarchy/0-0-0-0.json')))
    while stack:
        q=stack.pop(); key='%d-%d-%d-%d'%q; n=H.get(key)
        if n is None or not shapely.intersects(G_,cell(q)): continue
        if n==-1: H.update(json.loads(get(f'ept-hierarchy/{key}.json'))); n=H[key]
        if n: J.append((key,n))
        if q[0]<depth: stack+=[(q[0]+1,2*q[1]+i,2*q[2]+j,2*q[3]+m) for i in(0,1) for j in(0,1) for m in(0,1)]
    print('level',k,'pieces',len(J),'points %.0f M'%(sum(n for _,n in J)/1e6),'%.0f s'%(time.time()-t0),flush=True)
    top=np.full((LH,LW),-32000,np.int32); gnd=np.full((LH,LW),999999,np.int32); ref=np.zeros((LH,LW),np.float32); n=np.zeros((LH,LW),np.uint16); veg=np.zeros((LH,LW),np.uint16); got=0
    with ThreadPoolExecutor(6) as ex:
        for i in range(0,len(J),24):
            for (key,m),d in zip(J[i:i+24],ex.map(lambda a:get(f'ept-data/{a[0]}.laz'),J[i:i+24])):
                got+=len(d); L=laspy.read(io.BytesIO(d)); put(np.asarray(L.x),np.asarray(L.y),np.asarray(L.z),np.asarray(L.intensity).astype(np.float32),np.asarray(L.number_of_returns),np.asarray(L.classification),c[0],c[1],s,P,p,top,gnd,ref,n,veg)
            if i%240==0: print(i,'%.0f MB %.0f s'%(got/1e6,time.time()-t0),flush=True)
    ref/=np.maximum(n,1); np.savez(f,top=top,gnd=gnd,ref=np.clip(ref/8,0,8191).astype(np.uint16) if ref.max()>8191*2 else ref.astype(np.uint16),veg=(255*veg/np.maximum(n,1)).astype(np.uint8),n=np.minimum(n,255).astype(np.uint8)); print('saved',f,'empty %.3f'%(n==0).mean(),'points in a pixel',n.mean(),'z',np.percentile(top[n>0],[1,50,99]),'ref',np.percentile(ref[n>0],[1,50,99]),'%.0f s'%(time.time()-t0),flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]: k=int(a); level(k,{0:13,1:11,2:10,3:9,4:8}[k])
