"""Compile a separate ray tracer variant with first-class Blender surfaces.

Adapters live under the private work path. Legacy camera, shading and meshes
remain reproducible from their existing modules without switches here.
"""
from pathlib import Path
from subprocess import run
from .base import root
from heart.boulevard import district


def adapted(path, changes):
    src=path.read_text()
    for old,new in changes:
        if src.count(old)!=1:
            raise RuntimeError(f'Update adapter for {path.name} at {old!r}')
        src=src.replace(old,new)
    return src


def build():
    work=root()
    here=Path(__file__).resolve().parent
    film=Path(district.__file__).resolve().parents[2]
    boulevard=film/'heart'/'boulevard'
    lib=film/'world'/'ext'/'embree'
    work.mkdir(exist_ok=True,parents=True)
    water=adapted(boulevard/'water.hpp',[
        ('lift=.55f+.36f*pulse;', 'lift=.43f+.39f*pulse;'),
        ('const float tint=.84f+.23f*tile(id,45,44);','const float tint=.61f+.64f*tile(id,45,44);'),
        ('float capacity=e.height*(.972f+.058f*tile(id,1,31));',
         'float capacity=e.height*(.878f+.246f*tile(id,1,31));'),
        ('float glow=(.35f+.15f*sq(sinf(.65f*time_s+e.phase)))*fade;',
         'float glow=(.22f+.16f*sq(sinf(.65f*time_s+e.phase)))*fade*flowAt(e.mode,e.phase,time_s-76.f,id);'),
        ('float radius=.047f+.038f*age+.12f*breakup;',
         'float radius=(.048f+.053f*age+.206f*breakup)*(.65f+.83f*tile(id,534,7));'),
        ('float launch=sqrtf(19.62f*capacity*lift);',
         '''if(e.mode==0){
                float low=.5f+.5f*sinf(t*1.6f-e.phase*.71f);
                if(e.beat>0)lift*=.69f+.17f*low;
                spin*=.89f+.25f*low;
            }
            float pressure=flowAt(e.mode,e.phase,t,id);
            flow*=pressure;
            lift*=.39f+.61f*pressure;
            if(e.mode==2){
                tilt+=.21f*sinf(3.f*e.phase-.56f*t);
                lift*=.86f+.45f*sinf(e.phase*5.f-1.14f*t);
                spin+=.087f*sinf(t*.83f+e.phase*2.f);
            }
            float launch=sqrtf(19.62f*capacity*lift);'''),
        ('lift=.75f+.105f*wave+.085f*cosf(.84f*t);',
         'lift=.54f+.146f*wave+.113f*cosf(.84f*t);'),
        ('float breakup=smooth(.17f,.61f,main);','float breakup=smooth(.084f,.56f,main);'),
        ('mist>.817f','mist>.652f'),
        ('float jitter=.0012f+.0116f*breakup+(spray?.029f:.0f);',
         'float jitter=.0043f+.034f*breakup+(spray?.067f:.0f);'),
        ('scatter*=tall?(1.f+.338f*breakup):.942f;',
         'scatter*=tall?(1.55f+1.53f*breakup):(1.65f+1.22f*breakup);'),
        ('P.x-=.062f*sq(age);','P.x-=(.129f+.056f*sinf(born*1.6f))*sq(age);'),
        ('float opacity=1.f-.68f*t01;',
         'float opacity=(1.f-.84f*t01)*(.52f+1.15f*expn(t01*4.22f));'),
        ('float energy=flow*opacity*tint*(.75f+.96f*source)*fade*fog;',
         '''float energy=flow*opacity*tint*(.57f+1.39f*source)*fade*fog;
            if(!tall)energy*=.28f+.46f*sqrtf(source)+.72f*expn(2.6f*t01);
            if(tall)energy*=.62f+.49f*expn(1.6f*t01);'''),
        ('float source=expn(z*.33f);','float source=expn(z*.72f);'),
        ('float cloud=.47f+z*.024f+.22f*age;','float cloud=.53f+z*.054f+.35f*age;'),
        ('(tall?.067f:.054f)+.247f*source','(tall?.343f:.241f)+.316f*source'),
        ('base*.114f,2','base*.165f,2'),
        ('V(.528f,.375f,.148f)','V(.663f,.492f,.274f)'),
        ('V(.292f,.284f,.225f),air*.52f','V(.372f,.348f,.298f),air*.64f'),
        ('V(1.81f,1.7f,1.23f),foam','V(1.86f,1.65f,1.119f),foam'),
        ('V(1.06f,.955f,.579f)*(air*.316f+.76f*foam*air)',
         'V(1.41f,1.21f,.689f)*(air*.298f+1.64f*foam*air)'),
    ])
    (work/'mist.hpp').write_text(water)
    cpp=adapted(boulevard/'terrace.cpp',[
        ('void photons(){','void addDetails();\nvoid photons(){'),
        ('float alpha=.030f+.018f*noise(x*.22f,y*.113f);',
         'float alpha=.019f+.020f*noise(x*.22f,y*.113f);'),
        ('lamps=load<Lamp>("lights.bin");','lamps=load<Lamp>("lights.bin");\n    addDetails();'),
        ('#include "../west/neon.hpp"', '#include "../west/neon.hpp"\n#include "lights.hpp"'),
        ('#include "water.hpp"', '#include "mist.hpp"'),
        ('return nightSky(d,hue*(.88f+.169f*cloud));',
         'return valleyAir(nightSky(d,hue*(.88f+.169f*cloud)),d,92100.f,true);'),
        ('return cityAir(c,mix(c,haze,1.f-trans),t,d);',
         'return valleyAir(cityAir(c,mix(c,haze,1.f-trans),t,d),d,t,false);'),
        ('return promenadeWater(col,reflection,f,p,d,base);',
         'return ripples(promenadeWater(col,reflection,f,p,d,base),reflection,p,f);'),
        ('return veil(frontage(uv,n,d,p,t,delta),dist,d);',
         'return veil(litWall(uv,n,d,p,t,delta,pass),dist,d);'),
        ('col=afterdark(col,p,n,d,uv,t,dist,delta,pass);',
         '''if(int(t.kind)==WALL) col=mix(litWall(uv,n,d,p,t,delta,pass),col,morning());
    else col=surfaceLight(afterdark(col,p,n,d,uv,t,dist,delta,pass),p,n,d,t,pass);'''),
        ('adjust=.188f;', 'adjust=.292f;'),
        ('if(abs(p.x-33.f)<29.f)adjust=.318f;',
         '''if(abs(p.x-33.f)<29.f)adjust=radius<.78f?.956f:.491f;
    else if(p.y>196.f&&p.y<1230.f)adjust*=1.31f;'''),
        ('cars(cars_,count);expose();','trafficPools(cars_,count);cars(cars_,count);expose();'),
    ])
    (work/'boulevard.cpp').write_text(cpp)
    out=work/'boulevard.so'
    run(['g++','-std=c++17','-O3','-march=x86-64-v3','-ffast-math','-fno-finite-math-only',
         '-fno-math-errno','-ffp-contract=fast','-fpic','-shared','-DSTRIP_WEST',
         str(work/'boulevard.cpp'),'-I'+str(boulevard),'-I'+str(here),'-I'+str(lib/'include'),
         '-L'+str(lib/'lib'),'-Wl,-rpath,'+str(lib/'lib'),'-lembree4','-ltbb','-lpthread',
         '-o',str(out.with_suffix('.part.so'))],check=True)
    out.with_suffix('.part.so').replace(out)


if __name__=='__main__':
    build()
