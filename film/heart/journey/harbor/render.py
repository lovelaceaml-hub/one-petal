"""Render the Liberty to Battery Park City section of One Petal.

Use the West lens, original sky clock, city survey and motion blur. Assemble
a local variant of the ray renderer without touching either prior recipe.
"""
import argparse
from pathlib import Path
import os
import subprocess

from heart.harbor import port
from heart.west import harbor

HERE = Path(__file__).resolve().parent
HEART = HERE.parents[1]
WORK = port.W
DEFAULT = WORK / "nyc"


def setup(stage):
    film = stage / 'film'
    port.CACHE = film / 'world/pc/cache'
    return film / 'world/ext/embree'


def source(*, base_statue=False, base_city=False):
    """Inject changes only at checked seams. Fail loudly on source drift."""
    cpp = (HEART / 'harbor/bay.cpp').read_text()

    def replace(old, new):
        nonlocal cpp
        if cpp.count(old) != 1:
            raise RuntimeError(f"Cannot locate unique hook {old!r} in original bay.cpp")
        cpp = cpp.replace(old, new)

    headers = []
    shaders = []
    if not base_statue:
        headers.append('#include "../liberty/liberty.hpp"')
        shaders.append('if(key==2) shade=liberty_garden(p,d,dist,pixelWidth,a,r,reflected,n,shade);')
        replace('shade=sq(c);\n        skyfall=0.f;',
                'shade=liberty_detail(p,d,dist,pixelWidth,a,r,reflected,sq(c));\n'
                '        skyfall=0.f;')
    if not base_city:
        headers.append('#include "estuary.hpp"')
        shaders.append('if(key==4 && s.id[tri]==414) shade=patina::station(p,d,n,span,shade,s,tri,a);')
        replace('static Mesh sets[5]', 'static Mesh sets[6]')
        # Route both banks through one shader per hit. The historical
        # pass evaluated a daytime and a nighttime tower even at night.
        replace('skyfall=0.f;\n    }else{',
                'skyfall=0.f;\n    }else if(key==1 || key==5){\n'
                '        V n=s.n[tri]; if(dot(n,d)>0)n=-n;\n'
                '        shade=estuary(p,d,dist,pixelWidth,a,r,reflected,n);\n'
                '        skyfall=.16f;\n    }else{')
        replace('    c=manhattanSky(ray,e,c,a);',
                '    c=estuarySky(ray,e,manhattanSky(ray,e,c,a),a);')
        replace('static inline V manhattanSky(V,F,V,const State&);',
                'static inline V manhattanSky(V,F,V,const State&);\n'
                'static inline V estuarySky(V,F,V,const State&);')
        replace('if(key==1) {\n        F west=', 'if(key==1 || key==5) {\n        F west=')
        replace('if(key==1)air=', 'if(key==1 || key==5)air=')
        replace('F visibility=(key==1?a.city:a.open)', 'F visibility=((key==1 || key==5)?a.city:a.open)')
        replace('(key==1 && a.city<1.f)', '((key==1 || key==5) && a.city<1.f)')
        replace('F amount=key==1?a.city:a.open;', 'F amount=(key==1 || key==5)?a.city:a.open;')
        for kind in ('land','incoming'):
            replace(f'F {kind}=r.hit.geomID==1?a.city:a.open;',
                    f'F {kind}=(r.hit.geomID==1 || r.hit.geomID==5)?a.city:a.open;')
        replace('air=mix(air,V(33,45,65),west);',
                'air=mix(air,V(42,57,83)+V(21,9,3)*g((p.z-27.f)*.009f),west);')
        replace('1.f-expf(-.000029f*dist-sq(.000090f*dist))',
                '1.f-expf(-.000026f*dist-sq(.000095f*dist))')
        replace('shade=clip(shade,2600000.f);',
                'if(key==5 && p.x<1580.f){\n'
                '    F sunset=(1.f-a.night)*ramp(a.t,54.f,58.f);\n'
                '    F veil=g(p.z*.0125f);\n'
                '    F farbank=ramp(dist,1230.f,5900.f);\n'
                '    air=mix(air,V(209,119,108)+V(13,15,5)*veil,.72f*sunset);\n'
                '    F fall=1.f-expf(-dist*(.000084f+.000061f*veil)-sq(.000131f*dist));\n'
                '    fog=mix(fog,fall,.60f*sunset);\n'
                '    fog=min(.999f,fog+.26f*sunset*farbank*veil);\n'
                '}\n'
                'shade=clip(shade,2600000.f);')
        replace('V dir=reflect(d,n);', 'n=harborWind(p,d,n,footprint,a);\n    V dir=reflect(d,n);')
        replace('V(.866f,.779f,.681f)', 'V(1.10f,1.01f,.911f)')
        replace('out+=sq(V(112,146,160))*foam;', 'out+=sq(V(141,165,178))*foam;')
        replace('if(west>0)out=mix(out,clip(out,160000.f),west);',
                'out=harborWater(d,out,west,city);')
        # A resolved river hit needs only the secondary surface. A partial
        # introduction still needs both the surface and the morning sky.
        replace('V surface=sky(dir,a,false);','V surface; bool covered=false;')
        replace('surface=mix(surface,color,land);',
                'surface=land>=1.f?color:mix(sky(dir,a,false),color,land);\n'
                '            covered=true;')
        replace('    F murk=.08f*',
                '    if(!covered)surface=sky(dir,a,false);\n    F murk=.08f*')
        # Keep the glass' geometry and ray coverage. Evaluate an office only
        # if it is visible and trace the water in front of the west bank.
        replace('const RTCRayHit&r,V light,F &glass) {',
                'const RTCRayHit&r,F &glass) {\n'
                '    auto interior=[&]{return facade(p,d,dep,pixelWidth,a,r,false);};')
        replace('m.m[tri]!=8)return light;', 'm.m[tri]!=8)return interior();')
        replace('abs(dot(n,d))<.25f)return light;', 'abs(dot(n,d))<.25f)return interior();')
        replace('    V visible=facade(p,d,dep,pixelWidth,a,r,false);',
                '    if(a.t>68.1f && r.hit.geomID==1)\n'
                '                return curtain(d,p,dep,pixelWidth,a,r,glass);\n'
                '            V visible=facade(p,d,dep,pixelWidth,a,r,false);')
        replace('            if(a.t>68.1f && r.hit.geomID==1)\n'
                '                visible=curtain(d,p,dep,pixelWidth,a,r,visible,glass);\n','')
        replace('    V mirrored=sky(bounce,a,false);\n'
                '    if(intersect(p+n*.18f,bounce,4500.f,secondary,false)){\n'
                '        F range=secondary.ray.tfar;\n'
                '        mirrored=facade(p+n*.18f+bounce*range,bounce,range,pixelWidth,a,secondary,true);\n'
                '    }', '''    V mirrored;
    V eye=p+n*.18f;
    F sea=bounce.z<-.0001f?-eye.z/bounce.z:1.e9f;
    if(window<=0.f)mirrored=V(0);
    else if(intersect(eye,bounce,min(4500.f,sea),secondary,false)){
        F range=secondary.ray.tfar;
        mirrored=facade(eye+bounce*range,bounce,range,pixelWidth,a,secondary,true);
    }else if(sea<4500.f){
        mirrored=water(bounce,eye,sea,pixelWidth*1.32f,a);
        mirrored=mix(sq(V(35,46,77)),clip(mirrored,69000.f),.71f);
    }else mirrored=sky(bounce,a,false);''')
        replace('V inside=light*(lamp*(.24f+.13f*drift));',
                'V light=(focus<1.f || (lamp>0.f && window>0.f))?interior():V(0);\n'
                'V inside=light*(lamp*(.39f+.18f*drift));')
        replace('V sheen=mix(sq(V(20,26,36)),inside+reflected,window)+sq(lead)*frame;',
                'V sheen=harborPane(inside,reflected,window,frame,lead,cell,rx,ry,width);')
    if shaders:
        extra = ' || key==5' if not base_city else ''
        shaders.append(f'skyfall=(key==1{extra})?.16f:0;')
        replace('skyfall=key==1?.16f:0;', '\n        '.join(shaders))
    anchor = 'static inline V facade(V p'
    replace(anchor, '\n'.join(headers) + '\n' + anchor)
    return cpp


def build(embree, output, **kwargs):
    """Compile from stdin so the scratch folder needs just the shared library."""
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(f'.{os.getpid()}.so')
    libdir = embree / 'lib'
    args = ['g++', '-std=c++17', '-O3', '-fPIC', '-shared', '-march=x86-64-v3',
            '-ffast-math', '-fno-finite-math-only', '-Wall', '-DHARBOR_WEST',
            '-I', str(embree/'include'), '-I', str(HEART/'harbor'), '-I', str(HERE),
            '-x', 'c++', '-', '-o', str(temp), '-L', str(libdir), '-lembree4',
            '-ltbb', '-lpthread', f'-Wl,-rpath,{libdir}']
    subprocess.run(args, input=source(**kwargs), check=True, text=True)
    os.replace(temp, output)


class Journey(harbor.Hudson):
    """Match the West camera and use the original glass mask convention."""
    library = str(DEFAULT / 'harbor.so')
    meshes = ('liberty/journey', 'ny/city', 'liberty/garden', 'ny/ferry', 'ny/plaza', 'nyc/cove')


def configure(stage=WORK/'stage', library=DEFAULT/'harbor.so', *, compile_lib=False,
              base_statue=False, base_city=False, garden=None):
    embree = setup(Path(stage))
    library = Path(library).resolve()
    if garden is None:
        garden = 'ny/garden' if base_statue else 'liberty/garden'
    if compile_lib:
        build(embree, library, base_statue=base_statue, base_city=base_city)
    Journey.library = str(library)
    Journey.meshes = ('liberty/liberty' if base_statue else 'liberty/journey',
                      'ny/city', garden, 'ny/ferry', 'ny/plaza')
    if not base_city:
        Journey.meshes += ('nyc/cove',)
    return Journey


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frames', nargs='*', help='Frame numbers or Python start:stop:step')
    parser.add_argument('--width', type=int, default=1920)
    parser.add_argument('--samples', type=int, default=32)
    parser.add_argument('--threads', type=int, default=1)
    parser.add_argument('--stage', type=Path, default=WORK/'stage')
    parser.add_argument('--library', type=Path, default=DEFAULT/'harbor.so')
    parser.add_argument('--out', type=Path, default=DEFAULT/'prints')
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--base-statue', action='store_true')
    parser.add_argument('--base-city', action='store_true')
    parser.add_argument('--garden', help='Work-relative mesh stem, defaults to the selected statue garden')
    arg = parser.parse_args()
    harbor.check()
    renderer = configure(arg.stage, arg.library, compile_lib=arg.build,
                         base_statue=arg.base_statue, base_city=arg.base_city,
                         garden=arg.garden)
    if arg.frames:
        port.make(port.frame_list(arg.frames), arg.out, arg.width, arg.samples,
                  arg.threads, renderer=renderer)
