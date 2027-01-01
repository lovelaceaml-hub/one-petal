# stream EPT nodes, rasterise to a 1 m grid (or finer): highest first return, lowest ground, class counts
import os; WORK=os.environ.get('ONE_PETAL_WORK','work')+'/'
import json,urllib.request,math,sys,io,os,time,numpy as np,laspy
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
S=WORK
B='https://usgs-lidar-public.s3.amazonaws.com/NV_ClarkCo_2_B22/'
x0,y0,x1,y1,m,D0,D1=[float(v) for v in sys.argv[1:8]]; out=sys.argv[8]
R=6378137.; la0,lo0=36.14498,-115.23897; kx=111320*math.cos(math.radians(la0)); ky=110950
hj=json.load(open(S+'hier.json')); b=hj['bounds']; W=int((x1-x0)/m); H=int((y1-y0)/m)
mx=lambda lo:math.radians(lo)*R; my=lambda la:math.log(math.tan(math.pi/4+math.radians(la)/2))*R
A=(mx(lo0+x0/kx),my(la0+y0/ky),mx(lo0+x1/kx),my(la0+y1/ky))
def ok(k):
    d,x,y,z=map(int,k.split('-')); s=(b[3]-b[0])/2**d; X=b[0]+x*s; Y=b[1]+y*s; return D0<=d<=D1 and X<A[2] and X+s>A[0] and Y<A[3] and Y+s>A[1]
def get(k):
    for i in range(6):
        try: return urllib.request.urlopen(B+'ept-data/'+k+'.laz',timeout=40).read()
        except Exception: time.sleep(.5*2**i)
    return None
def work(ks):
    res=[]; nb=0; miss=0
    with ThreadPoolExecutor(12) as ex:
        for buf in ex.map(get,ks):
            if buf is None: miss+=1; continue
            nb+=len(buf); L=laspy.read(io.BytesIO(buf)); X,Y=np.asarray(L.x),np.asarray(L.y)
            lon=np.degrees(X/R); lat=np.degrees(2*np.arctan(np.exp(Y/R))-math.pi/2)
            i=np.floor(((lon-lo0)*kx-x0)/m).astype(int); j=np.floor((y1-(lat-la0)*ky)/m).astype(int); c=np.asarray(L.classification); z=np.asarray(L.z)
            g=(i>=0)&(i<W)&(j>=0)&(j<H); 
            res.append((j[g].astype('i8')*W+i[g],(z[g]*100).astype('i4'),c[g].astype('u1'),np.asarray(L.number_of_returns)[g].astype('u1')))
    if not res: return None,nb,miss
    return [np.concatenate(q) for q in zip(*res)],nb,miss
if __name__=='__main__':
    ks=sorted((k for k in hj['H'] if ok(k)),key=lambda k:(int(k.split('-')[2]),k)); print(len(ks),'nodes',W,H,flush=True); t=time.time()
    top=np.full(W*H,-32000,'i4'); gr=np.full(W*H,2**30,'i4'); tn=np.full(W*H,-32000,'i4'); vc=np.zeros(W*H,'u1'); hist=np.zeros(256,'i8'); tot=0; ms=0
    ch=[ks[i:i+48] for i in range(0,len(ks),48)]
    with ProcessPoolExecutor(4) as ex:
        for n,(r,nb,mi) in enumerate(ex.map(work,ch)):
            tot+=nb; ms+=mi
            if r:
                q,z,c,rn=r; hist+=np.bincount(c,minlength=256); noi=(c==7)|(c==18)
                f=c==2; np.maximum.at(top,q[~noi],z[~noi]); np.maximum.at(tn,q[noi],z[noi]); np.minimum.at(gr,q[f],z[f]); v=rn>1; np.add.at(vc,q[v],1)
            if n%10==0: print(n,len(ch),'%.0f MB %.0f s'%(tot/1e6,time.time()-t),flush=True)
    print('missing',ms,{i:int(h) for i,h in enumerate(hist) if h}); np.savez(out,top=top.reshape(H,W),g=gr.reshape(H,W),v=vc.reshape(H,W),tn=tn.reshape(H,W),box=[x0,y0,x1,y1,m])
