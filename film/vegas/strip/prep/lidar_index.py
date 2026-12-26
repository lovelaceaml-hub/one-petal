# list EPT nodes that touch the area, down to a depth
import os; WORK=os.environ.get('ONE_PETAL_WORK','work')+'/'
import json,urllib.request,math,sys
from concurrent.futures import ThreadPoolExecutor
B='https://usgs-lidar-public.s3.amazonaws.com/NV_ClarkCo_2_B22/'
j=json.load(urllib.request.urlopen(B+'ept.json')); b=j['bounds']; print([ (d['name'],d['type'],d['size'],d.get('scale')) for d in j['schema']])
R=6378137.; mx=lambda lo:math.radians(lo)*R; my=lambda la:math.log(math.tan(math.pi/4+math.radians(la)/2))*R
la0,lo0=36.14498,-115.23897; kx=111320*math.cos(math.radians(la0)); ky=110950
def box(x0,y0,x1,y1): return mx(lo0+x0/kx),my(la0+y0/ky),mx(lo0+x1/kx),my(la0+y1/ky)
A=box(-3500,-7000,9200,3500); H={}
def touch(k,A):
    d,x,y,z=map(int,k.split('-')); s=(b[3]-b[0])/2**d; X=b[0]+x*s; Y=b[1]+y*s; return X<A[2] and X+s>A[0] and Y<A[3] and Y+s>A[1]
def load(k):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(B+'ept-hierarchy/'+k+'.json',timeout=30))
        except Exception as e: pass
    print('fail',k); return {}
todo=['0-0-0-0']
with ThreadPoolExecutor(32) as ex:
    while todo:
        nx=[]
        for q in ex.map(load,todo):
            for k,n in q.items():
                if not touch(k,A) or int(k.split('-')[0])>12: continue
                if n==-1: nx.append(k)
                else: H[k]=n
        todo=nx; print(len(todo),len(H),flush=True)
json.dump(dict(bounds=b,H=H),open(WORK+'hier.json','w'))
from collections import Counter
c=Counter(); m=Counter()
for k,n in H.items(): c[int(k.split('-')[0])]+=n; m[int(k.split('-')[0])]+=1
print({d:(m[d],round(c[d]/1e6,1)) for d in sorted(c)})
