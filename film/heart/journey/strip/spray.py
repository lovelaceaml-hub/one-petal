"""Optional light on the fine droplets carried downwind of the Strip fountains.

After building the Journey set, call apply(weather(background(i), i), i)
on the 8-bit BGR plate, before measuring the petal light and laying the
foreground. The plate is never changed in place. The isolated spray pass
uses the same nozzle positions, pressure, droplet clock and exposure as
the district. No city radiance is traced. Only visibility rays are cast.

Run python -m heart.journey.strip.spray to precompile and test the inputs.
The helper compiles into ONE_PETAL_WORK/strip/spray on the first use. Keep
the set, boulevard.cpp, mist.hpp and the staged Embree libraries available.
"""
import ctypes as C
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import subprocess

import cv2
import numpy as np

from heart.boulevard import district, lens
from heart.boulevard.geometry import ORIGIN
from . import camera
from .base import root


def _section(src, first, last):
    if src.count(first) != 1:
        raise ValueError(f'Check Strip shader section {first!r}')
    start = src.index(first)
    return src[start:src.index(last, start)]


def _source():
    # Share the exact survey, helpers, aperture and launch code. Extract
    # only the visible droplet positions. The city shader is not invoked.
    src = (root() / 'boulevard.cpp').read_text()
    jets = (root() / 'mist.hpp').read_text()
    lights = Path(__file__).with_name('lights.hpp').read_text()
    stream = _section(jets, '        for(int j=end;', '            float x,y,d;')
    if stream.count('--j){') != 1:
        raise ValueError('Expected one nozzle emission loop')
    # Sample one stable subset of the actual birth indices, extending it
    # backwards to allow for the delay between atomisation and visibility.
    stream = stream.replace('for(int j=end;j>end-life/spacing;--j){',
                            'for(int j=end-end%11;j>end-(life+1.16f)/spacing;j-=11){')
    stream = stream.replace('if(age<=0.f)continue;', _LATENCY)
    if _LATENCY not in stream:
        raise ValueError('Missing birth clock')
    return ''.join([
        _section(src, '// A local ray renderer', 'struct Texture{'),
        _section(src, 'enum Material{', 'void addDetails();'),
        _section(src, 'inline bool intersect(', 'inline float tintAmt('),
        _section(src, 'inline V ray(', 'inline V blurPath('),
        lights[lights.index('inline float flowAt('):],
        _section(jets, 'constexpr float poolZ=', 'struct Foam{'),
        _SETUP,
        _section(jets, '    float resolution=WIDTH', '        // Small underwater'),
        stream, _SUSPENSION,
    ])


_SETUP = r"""
// Only keep the immediate lake surround. The terrace and trees are
// occluders while distant buildings need no extra lighting.
void keep(const Tri* p,int n){
    for(int i=0;i<n;++i){
        auto& a=p[i];
        bool out=true;
        for(V v:a.p) if(v.x>-170.f&&v.x<54.f&&v.y>-193.f&&v.y<193.f&&v.z>-4.6f)
            out=false;
        if(!out)geo.push_back(a);
    }
}
constexpr int S=3,W=1920/S,H=1080/S;
constexpr int SIZE=W*H;
static_assert(sizeof(Camera)==13*sizeof(float));
}
extern "C" int survey(const char* path,const Tri* a,int n,const Tri* b,int m){
    try{
        root=path;keep(a,n);keep(b,m);
        for(auto t:load<Tree>("trees.bin")){
            if(t.p.x>-177.f&&t.p.x<53.f&&t.p.y>-193.f&&t.p.y<190.f)trees.push_back(t);
        }
        dev=rtcNewDevice("threads=1,set_affinity=0");
        if(!dev)return -1;
        city=rtcNewScene(dev);
        rtcReleaseGeometry(build(geo,city));plant();rtcCommitScene(city);
        return int(geo.size());
    }catch(exception&){return -2;}
}
extern "C" int scatter(float seconds,const Camera* c,int count,
                        const float *luma,float *out,float *surface){
    time_s=seconds;WIDTH=1920;HEIGHT=1080;NS=count;
    camera.assign(c,c+count);
    const auto& mid=camera[count/2];
    vector<float> depth(SIZE,-1.f);
    int visible=0;
    auto jets=bank();
"""

_LATENCY = r"""
            if(age<=0.f)continue;
            // Smaller suspended drops persist briefly after the launch
            // stream has moved on. A fixed birth seed prevents flicker.
            float lagAir=.044f+.96f*sq(rnd(seed+907));
            age-=lagAir;
            if(age<=0.f)continue;
"""

_SUSPENSION = r"""
            // The source is a sample of the same water already in the
            // picture. A northwesterly drift detaches the finer droplets.
            float fall=smooth(.26f,.81f,t01);
            float lash=.58f+1.21f*rnd(seed+1541);
            float speed=5.64f+2.82f*noise(P.x*.12f+born*.21f,P.y*.075f,749);
            float mistAge=lagAir*(1.f+.31f*breakup);
            P.x-=mistAge*speed*lash;
            P.y+=mistAge*(2.31f+1.36f*sinf(.72f*born+.037f*P.x));
            P.z+=mistAge*(2.34f-1.03f*fall+1.93f*cosf(.35f*P.y+born));
            float x,y,d;
            if(!project(cam,P,x,y,d)||P.z<poolZ+.09f)continue;
            float scale=.5f*WIDTH/(cam.f*d);
            float r=(.48f+1.02f*mistAge+.071f*z+.51f*breakup)*scale/S;
            r=clamp(r,.87f,8.6f);
            x=x/S-.5f;y=y/S-.5f;
            int ix=clamp(int(x+.5f),0,W-1),iy=clamp(int(y+.5f),0,H-1);
            float light=smooth(.14f,.77f,luma[iy*W+ix]);
            float eddy=noise((P.x+3.4f*time_s)*.246f+P.z*.162f,
                             (P.y-1.7f*time_s)*.213f-P.z*.201f,569);
            float finer=noise((P.x+3.8f*time_s)*.76f-P.z*.29f,
                              (P.y-2.f*time_s)*.77f+P.z*.49f,815);
            float density=.21f+1.57f*eddy+.28f*finer;
            float emission=flow*tint*e.bore*(.52f+.49f*light);
            emission*=spacing*11.f*v*expn(z*(tall?.033f:.12f));
            emission*=density*(.59f+.59f*breakup)*(.92f-.55f*fall);
            emission*=tall?.55f:1.f;
            float amp=emission*sq(scale/S)*.159155f/sq(r);
            float radius=2.7f*r;
            if(amp<.00004f||x<-radius||y<-radius||x>W+radius||y>H+radius)continue;
            int a=max(0,int(ceilf(x-radius))),b=min(W-1,int(x+radius));
            int lo=max(0,int(ceilf(y-radius))),hi=min(H-1,int(y+radius));
            if(a>b||lo>hi)continue;
            ++visible;
            float kernel[52];
            float exponent=.5f/sq(r);
            for(int k=a;k<=b;k++)kernel[k-a]=expn(sq(x-k)*exponent);
            for(int h=lo;h<=hi;h++){
                float u=amp*expn(sq(y-h)*exponent);
                for(int k=a;k<=b;k++){
                    int at=h*W+k;
                    if(depth[at]<0){
                        V rayDir=ray(mid,(k+.5f)*S,(h+.5f)*S);
                        Hit hit;
                        bool seen=intersect(city,mid.p,rayDir,1800.f,hit);
                        depth[at]=seen?hit.depth:1900.f;
                        surface[at]=seen&&hit.kind==0&&int(geo[hit.id].kind)==WATER?1.f:0.f;
                    }
                    float vis=smooth(-1.4f,.3f,depth[at]-d);
                    if(!surface[at])vis*=.27f;
                    out[at]+=u*kernel[k-a]*vis;
                }
            }
        }
    }
    return visible;
}
"""


@lru_cache(1)
def _kernel():
    src = _source()
    embree = Path(district.__file__).resolve().parents[2] / 'world/ext/embree'
    key = hashlib.sha256((src + str(embree)).encode()).hexdigest()[:16]
    work = root() / 'spray'
    work.mkdir(exist_ok=True)
    lib = work / f'spray-{key}.so'
    if not lib.exists():
        tmp = lib.with_suffix(f'.{os.getpid()}.tmp')
        subprocess.run(['g++', '-x', 'c++', '-', '-std=c++17', '-march=x86-64-v3', '-O3',
                        '-ffast-math', '-fno-finite-math-only', '-fPIC', '-shared',
                        '-DSTRIP_WEST', '-I'+str(embree/'include'), '-L'+str(embree/'lib'),
                        '-lembree4', '-ltbb', '-lpthread', '-Wl,-rpath,'+str(embree/'lib'),
                        '-o', str(tmp)], input=src, text=True, check=True)
        os.replace(tmp, lib)
    fn = C.CDLL(str(lib))
    buf = np.ctypeslib.ndpointer(dtype=np.float32, flags=('C_CONTIGUOUS',))
    fn.survey.argtypes = [C.c_char_p, buf, C.c_int, buf, C.c_int]
    fn.survey.restype = fn.scatter.restype = C.c_int
    fn.scatter.argtypes = [C.c_float, buf, C.c_int, buf, buf, buf]
    mesh = root() / 'mesh'
    a, b = [np.memmap(mesh / name, '<f4', 'r').reshape(-1, 23)
            for name in ('mesh.bin', 'detail3d.bin')]
    count = fn.survey(str(mesh).encode(), a, len(a), b, len(b))
    if count <= 0:
        raise ValueError(f'Could not read the lake geometry ({count})')
    return fn


def _field(screen, i):
    t = i / 24.
    samples = 48 if i < 1860 else 64
    shutter = .47 + .071 * float(lens.smooth((t-79.) / 3.))
    times = t + ((np.arange(samples)+.5)/samples-.5)*shutter/24.
    cams = np.float32([lens.frame(camera.pose(x)) for x in times])
    cams[:, :3] -= ORIGIN
    small = cv2.resize(screen, (640, 360), interpolation=cv2.INTER_AREA)
    light = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype('f4') / 255.
    light = cv2.GaussianBlur(light, (0, 0), 1.65)
    air = np.zeros_like(light)
    water = np.zeros_like(light)
    count = _kernel().scatter(t, cams, len(cams), light, air, water)
    if count < 0 or not np.isfinite(air).all():
        raise ValueError(f'Invalid spray at frame {i}')
    return air, water


def apply(screen, i, amount=1.):
    """Return a plate for the petal exposure. Use amount=0 to bypass."""
    gate = float(lens.smooth((i-1724)/31.) * lens.smooth((1961-i)/30.)) * amount
    if gate <= 0:
        return screen
    if screen.dtype != np.uint8 or screen.ndim != 3 or screen.shape[2] != 3:
        raise ValueError('Fountain spray requires an ungraded 8-bit BGR plate')
    if not 0. <= amount <= 1.:
        raise ValueError('Use a spray amount between zero and one')
    air, _ = _field(screen, i)
    # A low diffuser weight keeps the far-bank edge soft at shutter speed.
    air = .83*air + .17*cv2.GaussianBlur(air, (0, 0), 2.65)
    alpha = .287 * (1. - np.exp(-1.37*air)) * gate
    h, w = screen.shape[:2]
    if (w, h) != (1920, 1080):
        alpha = cv2.resize(alpha, (w, h), interpolation=cv2.INTER_LINEAR)
    y, x = np.nonzero(alpha > .0003)
    if not len(y):
        return screen
    result = screen.copy()
    x0, y0 = max(0, x.min()-4), max(0, y.min()-4)
    x1, y1 = min(alpha.shape[1], x.max()+5), min(alpha.shape[0], y.max()+5)
    scale = 3 if (w,h) == (1920,1080) else 1
    rows = slice(y0*scale, y1*scale)
    cols = slice(x0*scale, x1*scale)
    part = result[rows, cols]
    if part.size:
        fog = cv2.resize(alpha[y0:y1, x0:x1], (part.shape[1], part.shape[0]),
                         interpolation=cv2.INTER_LINEAR)
        blend = fog[:, :, None]*np.float32([.685, .935, 1.])
        part[:] = np.uint8(part + (np.float32(255.) - part)*blend + .5)
    return result


if __name__ == '__main__':
    cv2.setNumThreads(1)
    _kernel()
    print('Fountain survey ready')
