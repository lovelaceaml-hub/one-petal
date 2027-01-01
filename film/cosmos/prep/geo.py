"""Shared geography for the cosmos part. Level k of the map stack has pixels of .25*2^k metres, 7680 x 4320 of them,
centred on the church entrance, up = compass bearing 35 (spec.up_bearing at the join). Azimuthal equidistant on WGS84.
Folders: ONE_PETAL_ROOT (project), ONE_PETAL_DATA (default <root>/data, the cosmos part keeps its files in film/cosmos/data), ONE_PETAL_WORK (downloads and half finished maps, default film/cosmos/build)."""
import os, sys, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.environ.get('ONE_PETAL_ROOT',os.path.abspath(os.path.join(HERE,'..','..','..'))); COS=os.path.join(ROOT,'film','cosmos'); sys.path.insert(0,os.path.join(ROOT,'film')); import spec
WORK=os.environ.get('ONE_PETAL_WORK',os.path.join(COS,'build')); DL=os.path.join(WORK,'dl','').rstrip('/')+'/'; TMP=os.path.join(WORK,'t','').rstrip('/')+'/'; DATA=os.path.join(os.environ['ONE_PETAL_DATA'],'cosmos','') if 'ONE_PETAL_DATA' in os.environ else COS+'/data/'
for d in (DL,TMP,DATA): os.makedirs(d,exist_ok=True)
la0,lo0=spec.CHURCH_LATLON; la0+=spec.CHURCH_ENTRANCE[1]/110950; lo0+=spec.CHURCH_ENTRANCE[0]/(111320*np.cos(np.radians(la0)))
b=np.radians(float(spec.up_bearing(60))); cb,sb=np.cos(b),np.sin(b)
_AE=f'+proj=aeqd +lat_0={la0:.9f} +lon_0={lo0:.9f} +datum=WGS84 +units=m'; _tr={}
def tr(a,b_):
    from pyproj import Transformer
    if (a,b_) not in _tr: _tr[a,b_]=Transformer.from_crs(a,b_,always_xy=True)
    return _tr[a,b_].transform
def en2xy(e,n): return e*cb-n*sb, e*sb+n*cb          # frame right, frame up
def xy2en(x,y): return x*cb+y*sb, -x*sb+y*cb
def ll2xy(lon,lat): return en2xy(*tr('EPSG:4326',_AE)(np.asarray(lon),np.asarray(lat)))
def xy2ll(x,y): return tr(_AE,'EPSG:4326')(*xy2en(np.asarray(x),np.asarray(y)))
def xy2merc(x,y): return tr(_AE,'EPSG:3857')(*xy2en(np.asarray(x),np.asarray(y)))
LW,LH=7680,4320
def px(k): return .25*2.0**k
def grid(k,step=1,y0=0,y1=LH):
    """x,y metres of every step-th pixel centre of level k"""
    p=px(k); x=(np.arange(0,LW,step)+.5*step-LW/2)*p; y=(LH/2-(np.arange(y0,y1,step)+.5*step))*p; return np.meshgrid(x,y)
def noise(x,y,cell,seed):
    """smooth 0..1 field used to give neighbourhoods their own kind of lamp"""
    g=np.random.default_rng(seed).random((512,512)); u,v=np.asarray(x)/cell+200,np.asarray(y)/cell+200; i,j=np.floor(u).astype(int),np.floor(v).astype(int); a,b_=u-i,v-j; a=a*a*(3-2*a); b_=b_*b_*(3-2*b_); i%=511;j%=511
    return (g[i,j]*(1-a)+g[i+1,j]*a)*(1-b_)+(g[i,j+1]*(1-a)+g[i+1,j+1]*a)*b_

# two orange roads cross here and would draw a sign on the ground from above: the lamps of one of the two are kept low, the other stays as it is. x0,y0,x1,y1 metres, half width, what is left
HUSH=[(1630,-1500,2075,-2125,95,.10)]
def hushat(x,y):
    f=np.ones(np.broadcast(x,y).shape,np.float32)
    for a,b,c,d,r,m in HUSH: t=np.clip(((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2),0,1); w=np.clip(2-2*np.hypot(x-a-t*(c-a),y-b-t*(d-b))/r,0,1); f*=(1-(1-m)*w*w*(3-2*w)).astype(np.float32)
    return f
def hush(k):
    f=np.ones((LH,LW),np.float32); p=px(k)
    for a,b,c,d,r,m in HUSH:
        x0,x1=[int(np.clip(v/p+LW/2,0,LW)) for v in(min(a,c)-r,max(a,c)+r)]; y0,y1=[int(np.clip(LH/2-v/p,0,LH)) for v in(max(b,d)+r,min(b,d)-r)]
        if x1>x0 and y1>y0: yy,xx=np.mgrid[y0:y1,x0:x1]; f[y0:y1,x0:x1]=hushat((xx+.5-LW/2)*p,(LH/2-yy-.5)*p)
    return f
