// The tide in New York Harbor. Render in ENU metres with a moving shutter.
// Sky, water, fog and lights stay in linear exposure until the lens pass.
#include <embree4/rtcore.h>
#include <cmath>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <atomic>
#include <thread>
#include <cstring>
#include "windows.h"
using namespace std;
using F=float;
using U=uint32_t;
using B=uint8_t;
struct V {
    F x,y,z;
    V(F v=0):x(v),y(v),z(v){}
    V(F x,F y,F z):x(x),y(y),z(z){}
    V operator-()const{return V(-x,-y,-z);}
    V operator+(V p)const{return V(x+p.x,y+p.y,z+p.z);}
    V operator-(V p)const{return V(x-p.x,y-p.y,z-p.z);}
    V operator*(V p)const{return V(x*p.x,y*p.y,z*p.z);}
    V operator/(V p)const{return V(x/p.x,y/p.y,z/p.z);}
    void operator+=(V p){*this=*this+p;}
};
struct C {B x,y,z; operator V()const{return V(x,y,z);} };
struct I {int a,b,c;};
struct UV {F u,v;};
struct W {F x,y;};
constexpr F pi=3.14159265359f;
constexpr F degree=pi/180.f;
inline F sq(F a){return a*a;}
inline V sq(V a){return a*a;}
inline F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V unit(V a){return a*(1.f/sqrtf(max(dot(a,a),1e-20f)));}
inline F sat(F x){return max(0.f,min(1.f,x));}
inline F ramp(F x,F a,F b){F t=sat((x-a)/(b-a));return t*t*(3-2*t);}
inline F mix(F a,F b,F t){return a+t*(b-a);}
inline V mix(V a,V b,F t){return a+(b-a)*t;}
inline F rnd(U u){return petal_ny::rooms::rnd(u);}
inline F gray(V a){return a.x*.246f+a.y*.664f+a.z*.09f;}
inline F g(F x){return x>3.6f||x< -3.6f?0:expf(-x*x);}
inline V clip(V v,F hi){return V(min(v.x,hi),min(v.y,hi),min(v.z,hi));}
inline V reflect(V d,V n){return d-n*(2*dot(n,d));}
inline V from(V a,V b,V c,F u,F v){return a+(b-a)*u+(c-a)*v;}
static RTCDevice device;
static RTCScene world;
struct Mesh {
    const V *v,*n;
    const I *f;
    const B *m,*glow,*ao;
    const C *rgb;
    const unsigned short *id;
    const UV *uv;
};
static Mesh sets[5];
static const V *skies[2];
static const W *waves[7];
static const F *noise;
static F su[2];
static int sw,sh;
static F se0,se1;
extern "C" void harbor(int threads,const V *a,const V *b,int w,int h,F low,F high,F first,F second,
                const W*field,const F*seeds){
    char spec[64];
    snprintf(spec,sizeof(spec),"threads=%d,set_affinity=0",threads);
    device=rtcNewDevice(spec);
    world=rtcNewScene(device);
    rtcSetSceneFlags(world,RTC_SCENE_FLAG_COMPACT);
    rtcSetSceneBuildQuality(world,RTC_BUILD_QUALITY_MEDIUM);
    skies[0]=a;skies[1]=b;sw=w;sh=h;se0=low;se1=high;su[0]=first;su[1]=second;
    for(int k=0;k<7;k++)waves[k]=field+size_t(512)*512*k;
    noise=seeds;
}
extern "C" void model(int key,int nv,int nf,const V *v,const I *f,const V *n,const B *m,const B *glow,
                const C *rgb,const unsigned short *id,const UV*uv,const B*ao){
    sets[key]={v,n,f,m,glow,ao,rgb,id,uv};
    RTCGeometry geo=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetSharedGeometryBuffer(geo,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,v,0,sizeof(V),nv);
    rtcSetSharedGeometryBuffer(geo,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(I),nf);
    rtcCommitGeometry(geo);
    rtcAttachGeometryByID(world,geo,key);
    rtcReleaseGeometry(geo);
}
#ifdef HARBOR_WEST
// The shuttle translates along the channel. The wake below uses the same vector.
static V shuttle;
extern "C" void moveBoat(const V* speed,F time){
    shuttle=*speed;
    RTCGeometry geo=rtcGetGeometry(world,3);
    rtcSetGeometryBuildQuality(geo,RTC_BUILD_QUALITY_REFIT);
    rtcUpdateGeometryBuffer(geo,RTC_BUFFER_TYPE_VERTEX,0);
    rtcCommitGeometry(geo);
    rtcCommitScene(world);
}
#endif
extern "C" int commit(){
    rtcCommitScene(world);
    return int(rtcGetDeviceError(device));
}
extern "C" void drop(){
    rtcReleaseScene(world);
    rtcReleaseDevice(device);
}
template<class T> static inline V sample(const T* a,int w,int h,F x,F y,bool wrap){
    y=min(max(y,0.f),h-1.001f);
    int j=int(y);F b=y-j;
    if(wrap){
        x-=floorf(x/w)*w;
        if(x>=w)x=0;
    }else x=min(max(x,0.f),w-1.001f);
    int i=int(x);F u=x-i;
    int l=i+1==w?0:i+1;
    auto line=a+size_t(j)*w;
    return mix(mix(line[i],line[l],u),mix(line[w+i],line[w+l],u),b);
}
static inline V cloud(int ix,F az,F el){
    F x=sw*(.5f+su[ix]+az/(2*pi))-.5f;
    F y=sh*(se1-el)/(se1-se0)-.5f;
    return sample(skies[ix],sw,sh,x,y,true);
}
static inline F haze_noise(F x,F y){
    F xx=floorf(x),yy=floorf(y);
    int i=(int(xx)&511),j=(int(yy)&511);
    x-=xx;y-=yy;
    int l=(i+1)&511,m=((j+1)&511)<<9;
    return mix(mix(noise[(j<<9)+i],noise[(j<<9)+l],x),
               mix(noise[m+i],noise[m+l],x),y);
}
struct State {
    F t,night,dusk,lights,sea,open,sky_angle,sky_el,sunland,city;
    V sun,zenith,horizon,rim,haze;
};
static State state(F t){
    State a{};
    a.t=t;
    a.night=ramp(t,59.59f,65.44f);
    a.dusk=ramp(t,50.45f,60.8f);
    a.lights=ramp(t,55.52f,63.98f);
    a.sea=ramp(t,48.6f,51.42f);
    a.open=ramp(t,53.7f,57.29f);
    a.city=ramp(t,54.5f,58.75f);
    a.sky_angle=(-48.4f-2.8f*a.dusk)*degree;
    a.sky_el=(3.46f-5.82f*ramp(t,51.5f,61.24f)-4.9f*a.night)*degree;
    a.sun=V(sinf(a.sky_angle)*cosf(a.sky_el),cosf(a.sky_angle)*cosf(a.sky_el),sinf(a.sky_el));
    a.sunland=1-ramp(a.sky_el,-.012f,.005f);
    a.zenith=mix(mix(V(83,135,166),V(45,54,110),a.dusk),V(10,14,38),a.night);
    a.horizon=mix(mix(V(244,196,145),V(254,128,98),a.dusk),V(59,63,112),a.night);
    a.rim=mix(mix(V(250,219,188),V(255,137,95),a.dusk),V(127,103,134),a.night);
    a.haze=mix(mix(V(232,174,139),V(191,118,118),a.dusk),V(47,57,105),a.night);
    return a;
}
#ifdef HARBOR_WEST
static inline V manhattanSky(V,F,V,const State&);
#endif
static inline V sky(V ray,const State&a,bool disc=true){
    F h=asinf(max(-1.f,min(1.f,ray.z)));
    F az=atan2f(ray.x,ray.y)-a.sky_angle;
    F forward=max(0.f,dot(ray,a.sun));
    F radial=max(0.f,1-forward);
    F theta=sqrtf(2*radial);
    F e=max(0.f,h);
    F gold=g(theta*2.19f);
    F p=expf(-e*7.4f);
    F b=expf(-e*3.0f);
    F warmth=1.f-a.night;
    V high=mix(a.zenith,mix(V(152,164,191),V(92,71,131),a.dusk)*(1.f-.53f*a.night),b*.81f);
    V line=mix(mix(V(195,182,184),V(209,121,129),a.dusk),V(45,58,105),a.night);
    line=mix(line,a.horizon,.36f+.64f*gold);
    V c=mix(high,line,p);
    V ca=cloud(0,az,h+.012f*a.dusk);
    V cb=cloud(1,az+.069f,h+.028f);
    F l=gray(ca);
    F m=gray(cb);
    F detail=.55f*(l/(l+.75f)-.5f)+.45f*(m/(m+1.25f)-.48f);
    F stripe=(l/(l+1.35f)-.46f)*.64f+(m/(m+2.2f)-.38f)*.48f;
    F sunfade=1-ramp(h,.63f,.86f);
    F diffuse=(.86f-.43f*a.night)*sunfade;
    V tint=mix(V(252,223,182),V(252,121,116),a.dusk);
    c=c*(1.f+diffuse*(.87f*detail+.36f*stripe));
    c+=tint*(expf(-e*4.1f)*max(0.f,stripe)*(.45f+.29f*gold)*warmth*sunfade);
    c+=V(28,9,1)*(gold*p*warmth);
    c+=V(44,21,7)*(g(theta*6.f)*warmth);
    c+=V(76,47,21)*(g(theta*22.f)*warmth*(1.f-a.sunland*.89f));
    c+=V(82,47,24)*(g(theta*86.f)*warmth);
    if(disc && forward>.99979f) {
        F disk=(1.f-ramp(theta,.0068f,.00748f))*ramp(h,-.0013f,.0009f);
        c+=V(1280,1033,790)*(disk*(.9f-.55f*a.dusk));
    }
    if(a.night>.01f && h>.03f){
        F X=az*411.f,Y=e*411.f;
        int ix=int(floorf(X)),iy=int(floorf(Y));
        U s=U(ix)*0x9e3779b9u+U(iy)*0x85ebca77u;
        F star=rnd(s);
        if(star>.991f){
            F x=X-ix-.5f,y=Y-iy-.5f;
            F r=5.7f+3*rnd(s+203);
            c+=V(117,115,125)*(a.night*ramp(e,.036f,.28f)*g(x*r)*g(y*r)*(.31f+.69f*rnd(s+9)));
        }
    }
#ifdef HARBOR_WEST
    c=manhattanSky(ray,e,c,a);
#endif
    if(h<-.001f)c=mix(c,a.haze,.72f*ramp(-h,0,.13f));
    return sq(c);
}
static inline bool intersect(V o,V d,F maxd,RTCRayHit&r,bool coherent=true) {
    r.ray.org_x=o.x;r.ray.org_y=o.y;r.ray.org_z=o.z;
    r.ray.dir_x=d.x;r.ray.dir_y=d.y;r.ray.dir_z=d.z;
    r.ray.tnear=.087f;r.ray.tfar=maxd;
    r.ray.time=0;r.ray.mask=~0u;r.ray.id=0;r.ray.flags=0;
    r.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
    RTCIntersectArguments context;
    rtcInitIntersectArguments(&context);
    context.flags=coherent?RTC_RAY_QUERY_FLAG_COHERENT:RTC_RAY_QUERY_FLAG_INCOHERENT;
    rtcIntersect1(world,&r,&context);
    return r.hit.geomID!=RTC_INVALID_GEOMETRY_ID;
}
#ifdef HARBOR_WEST
#include "../west/uptown.hpp"
#endif
static inline V facade(V p,V d,F dist,F pixelWidth,const State&a,const RTCRayHit&r,bool reflected){
    int key=r.hit.geomID;
    int tri=r.hit.primID;
    auto&s=sets[key];
    F u=r.hit.u,v=r.hit.v,w=1-u-v;
    I face=s.f[tri];
    int material=s.m[tri];
    F span=pixelWidth*dist;
    V shade(0);
    V air=a.haze;
    F skyfall=0.f;
    if(key==0){
        V n=unit(from(s.n[face.a],s.n[face.b],s.n[face.c],u,v));
        V tint=from(s.rgb[face.a],s.rgb[face.b],s.rgb[face.c],u,v)/200.f;
        F vis=(w*s.ao[face.a]+u*s.ao[face.b]+v*s.ao[face.c])*(1.f/255.f);
        F lamp=(w*s.glow[face.a]+u*s.glow[face.b]+v*s.glow[face.c])*(1.f/255.f);
        F wrap=max(0.f,.39f+.61f*n.z);
        F sun=max(0.f,dot(n,a.sun));
        F raking=powf(max(0.f,dot(n,unit(a.sun-d))),13.f);
        F edge=1.f-abs(dot(n,d));
        F metal=(material==0 || material==8)?1.f:0.f;
        V base[]={{90,153,137},{255,202,89},{179,155,134},{203,185,159},
                  {156,129,112},{50,58,66},{75,117,132},{58,71,79},{54,116,112}};
        V violet=mix(V(.82f,.92f,1.06f),V(.31f,.395f,.61f),a.lights);
        V light=violet*((.67f+.32f*wrap)*(.39f+.61f*vis));
        light+=V(1,.55f,.33f)*(sun*(.66f-.39f*a.dusk)*(1.f-a.night));
        V illumination=metal>.5f?V(.83f,1.037f,.94f):V(1.16f,.99f,.77f);
        light+=illumination*((.16f+.96f*a.lights)*lamp*(.76f+.24f*vis));
        V c=base[material]*tint*light;
        c+=V(255,168,85)*((.11f+.39f*metal)*raking*(1.f-a.night)*vis);
        c+=V(119,149,175)*(edge*edge*(.12f+.21f*metal)*vis);
        if(material==1)c=base[1]*(V(1.06f,.94f,.81f)+V(.84f,.62f,.31f)*lamp)+V(205,112,65)*raking;
        shade=sq(c);
        skyfall=0.f;
    }else{
        V n=s.n[tri];
        if(dot(n,d)>0)n=-n;
        F lambert=sat(dot(n,a.sun));
        F stable=.79f+.21f*rnd(s.id[tri]*8021u+23u);
        F local=material==10?.74f:1.f;
        F baseAmbient=(.48f+.46f*sat(.49f+.51f*n.z))*(1.f-.58f*a.lights);
        F light=s.glow[tri]*(1.f/255.f);
        V env=mix(V(.85f,.90f,1.08f),V(.58f,.83f,1.25f),a.lights);
        V paint=s.rgb[tri];
        V c=paint*env*(baseAmbient*stable*local);
        c+=paint*V(1,.61f,.39f)*(lambert*.68f*(1.f-a.lights));
        if(key==2 && material==2){
            F row=floorf(p.z/.52f);
            F pos=(p.y*.79f+p.x*.62f)*.79f+row*.5f;
            F crack=.75f+.25f*ramp(abs(pos-roundf(pos))+.007f,.004f,.035f);
            c=c*(crack*(.86f+.28f*rnd(int(floorf(pos))*887u+int(row)*701u)));
        }
        if(material>=5 && material<=8){
            F loss=max(.3f,-dot(n,d));
            UV s0=s.uv[face.a],s1=s.uv[face.b],s2=s.uv[face.c];
            F col=s0.u*w+s1.u*u+s2.u*v,flr=s0.v*w+s1.v*u+s2.v*v;
            auto room=petal_ny::window(material,s.id[tri],s.glow[tri],col,flr,span/loss);
            V ray=reflect(d,n);
            F nl=1.f-loss;
            F skyline=.48f+.52f*sat(.5f+ray.z*4.f);
            F facadeSky=powf(max(0.f,dot(ray,a.sun)),4.f);
            V skyTint=mix(V(89,124,177),V(39,75,138),a.night);
            skyTint=mix(skyTint,mix(V(232,130,114),V(112,112,177),a.night),facadeSky);
            if(s.id[tri]==28){
                V skycol=sky(ray,a,false);
                skyTint=V(sqrtf(skycol.x),sqrtf(skycol.y),sqrtf(skycol.z))*V(.91f,1.1f,1.34f);
                skyline+=.24f;
            }
            F blind=.89f+.11f*rnd(U(int(floorf(flr)))*2111u+s.id[tri]*139u);
            V glass=skyTint*((.57f+.34f*nl+.06f*stable)*skyline*blind);
            glass+=paint*(.09f+.07f*nl);
            c=mix(c,glass,room.cover);
            V roomLamp=mix(V(155,199,252),V(255,175,83),room.warm);
            F intensity=.64f+.84f*rnd(101u*s.id[tri]);
            if(s.id[tri]==28)intensity=1.5f;
            F boost=room.light*(.025f+.98f*a.lights)*intensity;
            shade=sq(c)+sq(roomLamp)*boost;
        }else if(material>=11){
            F strength=material==11?2.18f:(material==12?2.36f:1.11f);
            F adjust=material==13?1.f:1.f+.13f*sq(min(span,2.f));
            shade=sq(paint)*((.11f*baseAmbient+light*strength*(.10f+a.lights))*adjust);
        }else shade=sq(c);
        if(key==1 && s.id[tri]==28 && p.z>420) {
            F marker=ramp(p.z,420,429)*(.65f+.35f*ramp(p.z,460,537));
            shade+=sq(V(78,111,155))*(a.lights*marker);
            if(material==12)shade+=sq(V(510,95,51))*(a.lights*(.6f+.38f*cosf(a.t*4.3f)));
        }
#ifdef HARBOR_WEST
        F west=ramp(a.t,62.10f,64.23f);
        if(west>0 && (key==1 || key==3 || key==4)) {
            U id=s.id[tri];
            V revised;
            if(material>=5 && material<=8){
                UV s0=s.uv[face.a],s1=s.uv[face.b],s2=s.uv[face.c];
                F col=s0.u*w+s1.u*u+s2.u*v,flr=s0.v*w+s1.v*u+s2.v*v;
                revised=suite(p,d,n,paint,col,flr,span,pixelWidth,id,material,light,reflected);
            } else revised=detail(p,d,n,id,material,paint,light,span,shade);
            if(key==3) {
                if(material<11)
                    revised+=sq(paint*V(.40f,.39f,.37f))*(.78f+.26f*n.z);
                else if(material==13) revised=shade*1.65f;
            }
            shade=mix(shade,lantern(p,d,n,id,material,revised,span,a.t),west);
        }
#endif
        skyfall=key==1?.16f:0;
    }
    F reach=1-ramp(dist,3100,15400);
    F fog=1-expf(-dist*mix(.000258f,.000085f,a.night)-sq(dist*.000061f));
    if(key==0 || key==2)fog*=.81f;
    if(a.open<1.f){
        F visibility=(key==1?a.city:a.open)*(.76f+.24f*reach);
        fog=1-(1-fog)*visibility;
    }
    air=mix(air,a.rim,.17f*(1.-a.night));
    if(key==1)air=mix(air,V(20,27,68),.54f*a.night);
#ifdef HARBOR_WEST
    if(key==1) {
        F west=ramp(a.t,62.10f,64.23f);
        air=mix(air,V(33,45,65),west);
        // Reduce the luminous haze in the near half of the skyline.
        fog=mix(fog,1.f-expf(-.000029f*dist-sq(.000090f*dist)),west);
        shade=clip(shade,2600000.f);
    }
#endif
    V skyLight=sq(air);
    if(!reflected && (a.open<1.f || (key==1 && a.city<1.f))) {
        F amount=key==1?a.city:a.open;
        V behind=sky(d,a);
        shade=mix(behind,shade,amount);
        fog*=amount;
        skyLight=mix(behind,skyLight,amount);
    }
    return mix(shade,skyLight,sat(fog+skyfall*sat(fog-.2f)));
}

inline W slope(const W*wave,F x,F y) {
    int ix=int(floorf(x)),iy=int(floorf(y));
    F u=x-ix,v=y-iy;
    int i=ix&511,j=(ix+1)&511;
    int m=(iy&511)<<9,n=((iy+1)&511)<<9;
    W a=wave[m+i],b=wave[m+j],c=wave[n+i],d=wave[n+j];
    return {mix(mix(a.x,b.x,u),mix(c.x,d.x,u),v),mix(mix(a.y,b.y,u),mix(c.y,d.y,u),v)};
}
inline V swell(V hit,const State&a,F footprint,F depression){
    F tiltX=0.f,tiltY=0.f;
    constexpr F inv[]={.73f,1.87f,4.53f,13.9f,38.1f,107.f,277.f};
    constexpr F dx[]={-5.96f,-1.35f,-2.20f,-.91f,-1.2f,-.33f,-.31f};
    constexpr F dy[]={1.52f,3.36f,.78f,1.17f,-.26f,.46f,.17f};
    constexpr F height[]={.038f,.032f,.031f,.026f,.023f,.017f,.012f};
    F t=a.t-50.f;
    F wind=(.24f+.76f*a.sea)*(1.f-.5f*a.open);
    F scale=wind*(.59f+.41f*sat(depression*6.f));
    F w=1.f;
    for(int k=0;k<7;k++){
        F lod=footprint*inv[k]*.122f;
        if(lod>1.2f)break;
        F s=height[k]*scale*ramp(lod,1.2f,.13f)*w;
        W q=slope(waves[k],(hit.x+dx[k]*t)*inv[k],(hit.y+dy[k]*t)*inv[k]);
        tiltX+=s*q.x;
        tiltY+=s*q.y;
        if(k==1)w=1.f+.46f*sat(1.6f*abs(q.x));
    }
    return unit(V(tiltX,tiltY,1.));
}
struct Camera{F t;V origin,right,up,back;F width;};
static inline V water(V d,V eye,F distance,F pixelWidth,const State&a){
    V p=eye+d*distance;
    F depression=max(.001f,-d.z);
    F pixel=pixelWidth*distance;
    F footprint=pixel*sqrtf(1.f/depression);
    V n=swell(p,a,footprint,depression);
#ifdef HARBOR_WEST
    F west=ramp(a.t,62.14f,64.27f);
    F foam=0.f;
    if(west>0) {
        F wind=.77f+.22f*sat(-d.z*5.f);
        // Distant wave trains are broad and directional while the fine
        // normals still separate glints in the middle distance.
        W ocean=slope(waves[0],(p.x-1.63f*a.t)*.252f,(p.y-.556f*a.t)*.41f);
        V broad=V(.0045f*ocean.x,.0024f*ocean.y,0);
        n=unit(mix(n,V(n.x*.67f,n.y*.66f,1.f)+broad*wind,west));
        V delta=p-V(1800,2140,0)-shuttle*(a.t-66.f);
        if(abs(delta.x)<78.f && abs(delta.y)<196.f) {
            F tail=-dot(delta,shuttle)/8.7f;
            F side=abs(dot(delta,V(-shuttle.y,shuttle.x,0)))/8.7f;
            F lobe=side-3.62f-(tail+10.f)*.218f;
            F chop=haze_noise(p.x*.48f+.52f*a.t,p.y*.41f-.63f*a.t);
            F fade=ramp(tail,-11,-5)*ramp(tail,146,18);
            F edge=g(lobe/(1.23f+.026f*abs(tail)));
            F froth=g(side/(2.2f+tail*.048f))*ramp(tail,9,17);
            foam=fade*sat((.72f*edge+.87f*froth)*(.44f+.43f*chop));
            F rings=fade*g(lobe*.094f)*sinf(2.9f*lobe+.46f*chop)*.063f;
            n=unit(n+V(rings,rings*.47f+foam*.089f,0));
        }
    }
#endif
    V dir=reflect(d,n);
    dir.z=abs(dir.z);
    F nz=sat(-dot(d,n));
    F fresnel=.028f+.945f*sq(sq(1-nz))*(1-nz);

    V surface=sky(dir,a,false);
    bool city=false;
    if(a.open>.002f && dir.z<.822f){
        RTCRayHit r;
        if(intersect(p+V(0,0,.018f),dir,12500.f,r,false)){
            V color=facade(p+dir*r.ray.tfar,dir,r.ray.tfar,pixelWidth*1.41f,a,r,true);
            F land=r.hit.geomID==1?a.city:a.open;
            surface=mix(surface,color,land);
            city=land>.66f;
        }
    }
    F murk=.08f*haze_noise(p.x*.32f+a.t,p.y*.24f);
    V deep=mix(V(6,23,32),V(9,43,61),a.sea);
    deep=mix(deep,V(6,17,36),a.dusk);
    deep=mix(deep,V(5,10,21),a.night)*(1.f+murk+(n.x+n.y)*1.4f);
#ifdef HARBOR_WEST
    if(city)surface=surface*mix(V(1),V(.866f,.779f,.681f),ramp(a.t,62.1f,64.2f));
#endif
    V out=sq(deep)+surface*V(.76f,.87f,.98f)*((.98f+.18f*a.night)*fresnel);
    F sunterm=1.f-a.sunland;
    if(!city && sunterm>0.f){
        // Analytic integration of unresolved wavelets over the reflected sun.
        F phi2=max(0.f,2.f*(1.f-dot(dir,a.sun)));
        F spread=.010f+.012f*ramp(footprint,.2f,2.0f)+.016f*ramp(footprint,2.0f,44.0f);
        F bright=expf(-phi2/sq(spread));
        F halo=expf(-phi2/.0059f);
        F k=bright*sq(.011f/spread)*3.98f+halo*.13f;
        out+=V(580000,305000,136000)*(k*sunterm*(.27f+.73f*fresnel));
    }
    // The harbor wind settles in the channel. Reflected lights break
    // into patches at grazing angles instead of drawing screen-space lines.
    F s=distance*mix(.000164f,.000076f,a.night);
    F fog=1.f-expf(-s*(1.f+.73f*(1.f-a.open)));
    V tide=mix(a.rim,a.haze,.63f);
    out=mix(out,sq(tide),fog*.66f);
#ifdef HARBOR_WEST
    out+=sq(V(112,146,160))*foam;
    if(west>0)out=mix(out,clip(out,160000.f),west);
#endif
    if(depression>=.005f)return out;
    V nearLine=sky(V(d.x,d.y,.001f),a,false);
    out=mix(out,nearLine,ramp(depression,.005f,.00073f)*.97f);
    return out;
}
// The final reflection is attached to the glass in the surveyed mesh.
// Real rails, slab edges and other buildings cross in front of the other
// city. Pass only the exposed glass area through to the optical composite.
static inline V curtain(V d,V p,F dep,F pixelWidth,const State&a,
                         const RTCRayHit&r,V light,F &glass) {
    const Mesh& m=sets[1]; U tri=r.hit.primID;
    if(m.id[tri]!=106 || m.m[tri]!=8)return light;
    V n(-.9594715f,.2818057f,0.f),rgt(-.2818057f,-.9594715f,0.f);
    V q=p-V(2432.10f,2589.05f,130.24f);
    if(abs(dot(n,q))>.05f || abs(dot(n,d))<.25f)return light;
    F u=dot(q,rgt)-.276f, v=q.z;
    int bay=int(roundf(u/2.270f)),floor=int(roundf(v/3.80f));
    F facing=sat(-dot(n,d));
    F rx=u-bay*2.270f,ry=v-floor*3.80f;
    F sx=1.135f-abs(rx),sy=1.90f-abs(ry);
    F width=max(.001f,.5f*pixelWidth*dep/facing);
    F seam=min(sx-.097f,sy-.270f);
    F window=ramp(seam,-width,width);
    F frame=ramp(seam+.021f,-width,width)-window;
    U cell=U(bay+221)*98321u+U(floor+147)*140009u;
    F focus=ramp(a.t,68.1f,69.52f);
    F drift=2.f*rnd(cell)-1.f;
    V ripple=rgt*(.00094f*drift+.0015f*rx*ry);
    V bounce=reflect(d,unit(n+ripple));
    RTCRayHit secondary;
    V mirrored=sky(bounce,a,false);
    if(intersect(p+n*.18f,bounce,4500.f,secondary,false)){
        F range=secondary.ray.tfar;
        mirrored=facade(p+n*.18f+bounce*range,bounce,range,pixelWidth,a,secondary,true);
    }
    F second=ramp(a.t,69.15f,71.58f);
    F adjacent=ramp(a.t,70.32f,71.58f);
    F fade=second*mix(.83f+.165f*rnd(cell*11u),1.f,adjacent);
    glass=window*fade;
    F lamp=1.f-ramp(a.t,69.4f,70.85f);
    V lead=mix(V(31,39,59),V(155,140,108),sat(.34f+.48f*ry+.27f*rx));
    V inside=light*(lamp*(.24f+.13f*drift));
    V reflected=mirrored*(.56f+.076f*drift)*V(.83f,.94f,1.04f)+sq(V(15,25,42));
    V sheen=mix(sq(V(20,26,36)),inside+reflected,window)+sq(lead)*frame;
    return mix(light,sheen,focus);
}
static inline V trace(const Camera&c,const State&a,V d,F pixelWidth,F &glass) {
    V o=c.origin;
    F tWater=d.z<-.0001f?-o.z/d.z:1.e9f;
    F far=min(18900.f,tWater);
    if(a.open>.00002f){
        RTCRayHit r;
        if(intersect(o,d,far,r)){
            F dep=r.ray.tfar;
            V p=o+d*dep;
            F incoming=r.hit.geomID==1?a.city:a.open;
            V visible=facade(p,d,dep,pixelWidth,a,r,false);
            if(incoming<1.f && tWater<14000.f){
                V sea=water(d,o,tWater,pixelWidth,a);
                V cloud=sky(d,a);
                visible+=(sea-cloud)*(1.f-incoming);
                visible=V(max(0.f,visible.x),max(0.f,visible.y),max(0.f,visible.z));
            }
            if(a.t>68.1f && r.hit.geomID==1)
                visible=curtain(d,p,dep,pixelWidth,a,r,visible,glass);
            return visible;
        }
    }
    if(tWater<80000.f) {
#ifdef HARBOR_WEST
        if(a.t>=62.10f)glass=-1.f;
#endif
        return water(d,o,tWater,pixelWidth,a);
    }
    return sky(d,a);
}
extern "C" void expose(int width,int height,int ns,int threads,const Camera *cams,F*dst){
    vector<State> states;
    for(int k=0;k<ns;k++)states.push_back(state(cams[k].t));
    atomic<int> queue(0);
    auto render=[&]{
        for(;;){
            int y=queue++;
            if(y>=height)return;
            for(int x=0;x<width;x++){
                V light=0;
                F weight=0;
                for(int k=0;k<ns;k++){
                    const Camera&c=cams[k];
                    F jx=ns==1?0:(k+.5f)/ns-.5f;
                    F jy=ns==1?0:((k*(ns==5?3:ns==7?3:ns==3?2:ns-1))%ns+.5f)/ns-.5f;
                    // Stratified aperture and shutter times.
                    if(ns==4){
                        constexpr F xx[]={-.125f,.375f,-.375f,.125f};
                        constexpr F yy[]={.375f,.125f,-.125f,-.375f};
                        jx=xx[k];jy=yy[k];
                    }else if(ns==8){
                        // One sample per row, column and time slot. The shutter
                        // permutation decouples glass mullions from the pan.
                        constexpr int xx[]={3,6,1,5,2,7,0,4};
                        constexpr int yy[]={4,0,2,7,6,5,3,1};
                        jx=(xx[k]-3.5f)*.125f;
                        jy=(yy[k]-3.5f)*.125f;
                    }
#ifdef HARBOR_WEST
                    if(ns>8){
                        // Coprime permutations distribute the moving shutter over
                        // two dimensions without the diagonal of (k, -k).
                        const int ix=ns==16?5:ns==24?7:ns==32?13:ns==48?17:5;
                        const int iy=ns==16?7:ns==24?11:ns==32?7:ns==48?13:7;
                        jx=(((k*ix+2)%ns)+.5f)/ns-.5f;
                        jy=(((k*iy+5)%ns)+.5f)/ns-.5f;
                    }
#endif
                    F pix=c.width*2/width;
                    V d=unit(c.right*((x+.5f-width*.5f+jx)*pix)+c.up*((height*.5f-y-.5f-jy)*pix)-c.back);
                    F m=0;
                    light+=trace(c,states[k],d,pix,m);
                    weight+=m;
                }
                F *v=dst+(size_t(y)*width+x)*4;
                v[0]=light.x/ns;v[1]=light.y/ns;v[2]=light.z/ns;v[3]=weight/ns;
            }
        }
    };
    vector<thread> pool;
    for(int j=1;j<threads;j++)pool.emplace_back(render);
    render();
    for(auto&th:pool)th.join();
}
