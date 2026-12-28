"""Distance from the Strip shutter to the visible architecture, in metres.

Use the survey, trees, terrace and animated camera that made the plate.
This colour correction stays behind the petal and the near glass.
"""
import ctypes as C
from functools import lru_cache
import hashlib
from importlib.util import find_spec
import os
from pathlib import Path
import subprocess

import cv2
import numpy as np

from . import panes

WIDTH,HEIGHT = 640,360
_CODE = r'''
void addShell(const char* name, int id){
    // Read directly into Embree. Do not duplicate three million decorative faces.
    ifstream f(root+"/"+name,ios::binary | ios::ate);
    if(!f)throw runtime_error("Missing set");
    long len=f.tellg();
    if(len<1||len%sizeof(Tri))throw runtime_error("Malformed building stream");
    unsigned count=len/sizeof(Tri);
    f.seekg(0);
    auto shell=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
    auto p=(V*)rtcSetNewGeometryBuffer(shell,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,
                                       sizeof(V),count*3);
    auto idx=(unsigned*)rtcSetNewGeometryBuffer(shell,RTC_BUFFER_TYPE_INDEX,0,
                                               RTC_FORMAT_UINT3,3*sizeof(unsigned),count);
    if(!p||!idx)throw runtime_error("Surface allocation failed");
    vector<Tri> part(4096);
    for(unsigned start=0;start<count;start+=4096) {
        auto k=min(4096u,count-start);
        if(!f.read((char*)part.data(),k*sizeof(Tri)))throw runtime_error("Short set");
        for(unsigned i=0;i<k;i++)for(int j=0;j<3;j++){
            unsigned at=(start+i)*3+j;
            p[at]=part[i].p[j];idx[at]=at;
        }
    }
    rtcCommitGeometry(shell);
    rtcAttachGeometryByID(city,shell,id);
    rtcReleaseGeometry(shell);
}
static_assert(sizeof(Camera)==13*sizeof(float));
}
extern "C" int survey(const char* path) {
    try {
        root=path;
        dev=rtcNewDevice("threads=1,set_affinity=0");
        if(!dev)return -1;
        city=rtcNewScene(dev);
        rtcSetSceneFlags(city,RTC_SCENE_FLAG_COMPACT);
        trees=load<Tree>("trees.bin");
        addShell("mesh.bin",0);
        plant();
        addShell("detail3d.bin",int(trees.size())+1);
        rtcCommitScene(city);
        return rtcGetDeviceError(dev)==RTC_ERROR_NONE?0:-2;
    } catch(exception&e){fprintf(stderr,"%s\n",e.what());return -3;}
}
extern "C" int distanceField(float* output,int w,int h,const Camera* views,int count) {
    WIDTH=w;HEIGHT=h;
    constexpr float dx[4]={.375f,.875f,.125f,.625f};
    constexpr float dy[4]={.125f,.375f,.625f,.875f};
    for(int k=0;k<4;k++) {
        const Camera& c=views[min(count-1,((2*k+1)*count)/8)];
        for(int j=0;j<h;j++)for(int i=0;i<w;i++){
            V d=ray(c,i+dx[k],j+dy[k]);
            Hit hit;
            float range=intersect(city,c.p,d,6200.f,hit)?hit.depth:0.f;
            output[(k*h+j)*w+i]=range;
        }
    }
    return rtcGetDeviceError(dev)==RTC_ERROR_NONE?0:-1;
}
'''


@lru_cache(1)
def kernel():
    src=(panes.root()/'boulevard.cpp').read_text()
    body=''.join((panes._section(src,'// A local ray renderer','struct Texture{'),
                  panes._section(src,'enum Material{','void addDetails();'),
                  panes._section(src,'inline bool intersect(','inline float tintAmt('),
                  panes._section(src,'inline V ray(','inline V blurPath('), _CODE))
    embree=Path(find_spec('heart.boulevard.district').origin).resolve().parents[2]/'world/ext/embree'
    cache=panes.root()/'range'
    cache.mkdir(exist_ok=True)
    lib=cache/(hashlib.sha256((str(embree)+body).encode()).hexdigest()[:24]+'.so')
    if not lib.exists():
        tmp=lib.with_suffix(f'.{os.getpid()}.tmp')
        subprocess.run(['g++','-x','c++','-','-std=c++17','-march=x86-64-v3','-O3',
                        '-fPIC','-shared','-I'+str(embree/'include'),'-L'+str(embree/'lib'),
                        '-lembree4','-ltbb','-lpthread','-Wl,-rpath,'+str(embree/'lib'),
                        '-o',str(tmp)],input=body,text=True,check=True)
        os.replace(tmp,lib)
    api=C.CDLL(str(lib))
    f32=np.ctypeslib.ndpointer(dtype=np.float32,flags=('C_CONTIGUOUS',))
    api.distanceField.argtypes=[f32,C.c_int,C.c_int,f32,C.c_int]
    api.survey.argtypes=[C.c_char_p]
    if api.survey(str(panes.root()/'mesh').encode()):
        raise RuntimeError('Cannot read the Strip distance survey')
    return api


def metres(i):
    if not 1660<=i<2004:
        raise ValueError('Choose a surveyed view')
    poses=np.ascontiguousarray(panes._shutter(i),dtype=np.float32)
    field=np.empty((4,HEIGHT,WIDTH),dtype=np.float32)
    if kernel().distanceField(field,WIDTH,HEIGHT,poses,len(poses)):
        raise RuntimeError('Distance query failed')
    return field

def weight(field):
    """Use the visible surface at each ray. A miss is the original sky."""
    if field.ndim!=3 or field.shape[0]!=4 or not np.isfinite(field).all():
        raise ValueError('Expected four finite depth samples')
    t=np.clip((field-300.)/330.,0.,1.)
    roll=t*t*(3.-2.*t)
    far=np.clip((field-1180.)/2870.,0.,1.)
    # The valley already has extinction in the base shader.
    return np.float32((roll*(1.-.49*far*far*(3.-2.*far))).mean(axis=0))


def apply(screen,i,strength=1.,field=None):
    """Separate planes before applying specular lake spray and petal light."""
    if not 0.<=strength<=1.:
        raise ValueError('Atmosphere should be in [0,1]')
    mix=strength*panes._ease((i-1660)/35.)*panes._ease((1961-i)/33.)
    if mix==0.:
        return screen
    if screen.shape!=(1080,1920,3) or screen.dtype!=np.uint8:
        raise ValueError('Supply a 1080p BGR exposure')
    alpha=weight(metres(i) if field is None else field)
    if alpha.shape!=(HEIGHT,WIDTH):
        raise ValueError('Unexpected distance buffer size')
    # Integrate at visibility resolution before filtering. Carry the mask at
    # the same shutter as the geometry. No moving mask around the petal.
    plate=cv2.resize(screen,(WIDTH,HEIGHT),interpolation=cv2.INTER_AREA)
    col=plate.astype('f4')/255.
    b,g,r=cv2.split(col)
    y=.21*r+.72*g+.07*b
    saturated=np.minimum(r,b)-g
    purple=np.clip(saturated*5.,0.,1.)
    bright=np.clip((y-.12)*2.4,0.,1.)
    delta=(y[...,None]-col)*(.17+.25*purple)[...,None]
    delta-=col*(.035+.118*bright+.15*purple)[...,None]
    delta+=np.float32([.056,.035,.019])*(1.-np.minimum(1.,y*2.6))[...,None]
    delta*=alpha[...,None]*(255.*mix)
    shift=cv2.resize(cv2.GaussianBlur(delta,(3,3),.52),(1920,1080),interpolation=cv2.INTER_LINEAR)
    return cv2.add(screen,shift,dtype=cv2.CV_8U)
