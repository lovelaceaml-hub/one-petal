// A local ray renderer for the 3D boulevard. Lengths in metres, HDR scene light.
#include <embree4/rtcore.h>
#include <algorithm>
#include <cstring>
#include <string>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <array>
#include <thread>
#include <atomic>
#include <cmath>
#include <fstream>
#include <chrono>
#include <cstdint>
using namespace std;

namespace {
constexpr float PI=3.14159265f;
template<class T> T sq(T a){return a*a;}
inline float sat(float x){return clamp(x,0.f,1.f);}
inline float fract(float x){return x-floorf(x);}
inline float smooth(float a,float b,float x){float z=sat((x-a)/(b-a));return z*z*(3-2*z);}
inline float pulse(float a,float b,float f){return 1.f-smooth(a,b,fabsf(f));}
inline float tri(float x){return abs(fract(x)-.5f)*2.f;}
inline float stepfield(float x,float delta,float blur){
    return smooth(delta-blur,delta+blur,x)*smooth(1.f-delta+blur,1.f-delta-blur,x);
}
inline float expn(float x){return expf(-x);}
inline float gauss(float x){return expn(x*x);}
inline float inv2(float x){return 1.f/(1.f+x*x);}
struct V{
    float x,y,z;
    V()=default;
    V(float q):x(q),y(q),z(q){}
    V(float a,float b,float c):x(a),y(b),z(c){}
    float operator[](int j)const{return (&x)[j];}
    V operator+(V q) const{return V(x+q.x,y+q.y,z+q.z);}
    V operator-(V q) const{return V(x-q.x,y-q.y,z-q.z);}
    V operator*(V q) const{return V(x*q.x,y*q.y,z*q.z);}
    V operator*(float q) const{return V(x*q,y*q,z*q);}
    V operator/(float q) const{return (*this)*(1.f/q);}
    V operator/(V q)const{return {x/q.x,y/q.y,z/q.z};}
    V operator-()const{return {-x,-y,-z};}
    void operator+=(V q){*this=*this+q;}
    void operator*=(V q){*this=*this*q;}
    void operator*=(float q){*this=*this*q;}
};
inline V operator*(float k,V v){return v*k;}
inline V operator+(float k,V v){return v+V(k);}
inline V mix(V a,V b,float s){return a+(b-a)*s;}
inline float mix(float a,float b,float s){return a+(b-a)*s;}
inline V minv(V a,float b){return {min(a.x,b),min(a.y,b),min(a.z,b)};}
inline V maxv(V a,float b){return {max(a.x,b),max(a.y,b),max(a.z,b)};}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-b.x*a.y};}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float length(V p){return sqrtf(dot(p,p));}
inline V norm(V p){return p/max(length(p),1e-9f);}
inline float lum(V p){return dot(p,{.26f,.67f,.07f});}
inline float mx(V p){return max(p.x,max(p.y,p.z));}
struct UV{
    float u,v;
    UV operator+(UV b)const{return {u+b.u,v+b.v};}
    UV operator*(float a)const{return {a*u,a*v};}
};
inline uint32_t hash32(uint32_t h){
    h^=h>>16;
    h*=0x7feb352dU;
    h^=h>>15;
    h*=0x846ca68bU;
    h^=h>>16;
    return h;
}
inline float rnd(uint32_t n){return (hash32(n)>>8)*(1.f/16777216.f);}
inline float tile(int x,int y,uint32_t s){return rnd(uint32_t(x)*36969u+uint32_t(y)*1111771u+s);}
inline float noise(float x,float y,int s=1){
    float xx=floorf(x),yy=floorf(y);
    float z=x-xx,t=y-yy;
    z=z*z*(3-2*z);
    t=t*t*(3-2*t);
    int a=int(xx),b=int(yy);
    return mix(mix(tile(a,b,s),tile(a+1,b,s),z),mix(tile(a,b+1,s),tile(a+1,b+1,s),z),t);
}

V ivory{1,.765f,.47f},gold{1,.426f,.12f},pale{1,.884f,.71f},pink{1,.043f,.19f},
  cyan{.073f,.68f,1.f},skyblue{.214f,.43f,1.f};
V palette[]={ivory,gold,pale,{.46f,.77f,1.},pink,{.08f,.65f,.56f},skyblue,{.65f,.325f,.843f}};
const V offset{5900.f,-3600.f,-80.f};
string root;
template<class T> vector<T> load(string n){
    ifstream f(root+"/"+n,ios::binary|ios::ate);
    if(!f)throw runtime_error("Missing "+n);
    long len=f.tellg();
    if(len%sizeof(T))throw runtime_error("Invalid extent for "+n);
    vector<T> q(len/sizeof(T));
    f.seekg(0);f.read((char*)q.data(),len);
    if(!f)throw runtime_error("Incomplete "+n);
    return q;
}
struct Texture{
    int w,h;
    vector<unsigned char> a;
    void read(string name,int W,int H){
        w=W;h=H;a=load<unsigned char>(name+".bin");
        if(a.size()!=size_t(w)*h*3)throw runtime_error("Bad RGB size "+name);
    }
    inline V get(int i)const{
        auto p=&a[i*3];
        return V(p[0],p[1],p[2])*(1.f/255);
    }
    inline V at(float x,float y)const{
        x=clamp(x-.5f,0.f,float(w-1)-.001f);y=clamp(y-.5f,0.f,float(h-1)-.001f);
        int ix=int(x),iy=int(y),i=iy*w+ix;
        if(ix>=w-1||iy>=h-1)return get(i);
        return mix(mix(get(i),get(i+1),x-ix),mix(get(i+w),get(i+1+w),x-ix),y-iy);
    }
};
Texture terrain,detail,wide,illum;
vector<unsigned char> paving,rough,render;
inline float gritAt(const vector<unsigned char>& material,float x,float y){
    unsigned u=(unsigned)floorf(fract(x/7.1f)*1536);
    unsigned v=(unsigned)floorf(fract(y/7.1f)*1536);
    return material[min(1535u,u)+1536*min(1535u,v)]*(1.f/255);
}
inline float asphalt(float x,float y){
    return .51f*gritAt(paving,x,y)+.49f*gritAt(rough,.77f*x-.38f*y,.38f*x+.77f*y);
}
inline float texture(V p,V n){
    float x=p.x*n.y-p.y*n.x,y=p.z;
    if(abs(n.z)>.80f){x=p.x;y=p.y;}
    return .89f+1.49f*(gritAt(render,x,y)-.332f)+.185f*gritAt(rough,.45f*x,.42f*y);
}
inline V estimate(V p){
    return illum.at((p.x+9400)*.3333333f,(7100-p.y)*.3333333f)*4.f;
}
inline V terrainAt(V p){
    if(p.x>-280.f&&p.x<280.f&&p.y>-600.f&&p.y<225.f)
        return detail.at((p.x+280.f)/.6f,(200.f-p.y)/.6f);
    if(p.x>-1600.f&&p.x<1800.f&&p.y>-3000.f&&p.y<4400.f)
        return terrain.at((p.x+1600.f)*.83353f,(4400.f-p.y)*.83325f);
    return wide.at((p.x+9400.f)*.30f,(7100.f-p.y)*.30f);
}
enum Material{STONE,WALL,ROOF,GROUND,WATER,LEAF,BARK,STEEL,GLOW,GLASS,ENAMEL,ROAD,MARK,MARBLE,CURTAIN,DECO,CEILING,TILE,SHRUB,CAR,GLAZING,CROWN,COPPER};
struct Tri{
    V p[3];UV uv[3];float kind;V color;float k,h,s,z;
};
static_assert(sizeof(Tri)==23*sizeof(float));
struct Lamp{V p,color;float power,spread;};
struct Tree{V p,size;float kind,a;};
struct Limb{V p[3];float leaf;};
struct Camera{
    V p,right,up,view;
    float f;
};
struct Hit{
    V n;
    float depth;
    uint32_t id,tree,kind;
    float u,v;
};
struct Car{V p;float angle,scale,variant,direction,seed;};
int NT,WIDTH,HEIGHT,NS;
float time_s,frame_area,aspect;
vector<Tri> geo,vehicles;
vector<Lamp> lamps;
vector<Tree> trees;
vector<Limb> treelib[7];
vector<Car> lane;
vector<float> depths;
vector<V> film;
vector<Camera> camera;
RTCDevice dev;
RTCScene city,forest[7],traffic;
RTCGeometry moving;
void fail(void*,RTCError e,const char*q){fprintf(stderr,"tracing city %d %s\n",e,q);}
template<class T> RTCGeometry build(vector<T>&m,RTCScene scene,bool fast=false){
    auto g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
    if(fast)rtcSetGeometryBuildQuality(g,RTC_BUILD_QUALITY_REFIT);
    auto v=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,sizeof(V),m.size()*3);
    auto index=(unsigned*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,3*sizeof(unsigned),m.size());
    for(size_t i=0;i<m.size();i++)for(int j=0;j<3;j++){v[3*i+j]=m[i].p[j];index[3*i+j]=3*i+j;}
    rtcCommitGeometry(g);rtcAttachGeometryByID(scene,g,0);
    return g;
}
void plant(){
    for(int j=0;j<7;j++){
        treelib[j]=load<Limb>("tree"+to_string(j)+".bin");
        forest[j]=rtcNewScene(dev);
        rtcReleaseGeometry(build(treelib[j],forest[j]));
        rtcCommitScene(forest[j]);
    }
    for(unsigned i=0;i<trees.size();i++){
        auto&t=trees[i];
        auto g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_INSTANCE);
        rtcSetGeometryInstancedScene(g,forest[int(t.kind)]);
        float a=cosf(t.a),b=sinf(t.a);
        float A[]={a*t.size.x,b*t.size.x,0,-b*t.size.y,a*t.size.y,0,0,0,t.size.z,t.p.x,t.p.y,t.p.z};
        rtcSetGeometryTransform(g,0,RTC_FORMAT_FLOAT3X4_COLUMN_MAJOR,A);
        rtcCommitGeometry(g);rtcAttachGeometryByID(city,g,i+1);rtcReleaseGeometry(g);
    }
}
void photons(){
    geo=load<Tri>("mesh.bin");
    lamps=load<Lamp>("lights.bin");
    trees=load<Tree>("trees.bin");
    paving=load<unsigned char>("stone.bin");
    rough=load<unsigned char>("rough.bin");render=load<unsigned char>("render.bin");
    if(paving.size()!=1536*1536||rough.size()!=paving.size()||render.size()!=paving.size())throw runtime_error("Bad paving size");
    terrain.read("terrain",2834,6166);detail.read("detail",1000,1400);
    wide.read("wide",3810,3150);illum.read("lightmap",4234,3500);
    string s="threads="+to_string(NT)+",set_affinity=0";
    dev=rtcNewDevice(s.c_str());
    rtcSetDeviceErrorFunction(dev,fail,nullptr);
    city=rtcNewScene(dev);
    rtcSetSceneFlags(city,RTC_SCENE_FLAG_COMPACT);
    rtcReleaseGeometry(build(geo,city));
    plant();
    rtcCommitScene(city);
    traffic=rtcNewScene(dev);
    rtcSetSceneFlags(traffic,RTC_SCENE_FLAG_DYNAMIC);
    rtcSetSceneBuildQuality(traffic,RTC_BUILD_QUALITY_LOW);
    moving=nullptr;
}
inline bool intersect(RTCScene set,V p,V d,float tmax,Hit&q,bool car=false){
    RTCRayHit r;
    r.ray={p.x,p.y,p.z,.012f,d.x,d.y,d.z,0,tmax,~0u,0,0};
    r.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(set,&r);
    if(r.hit.geomID==RTC_INVALID_GEOMETRY_ID)return false;
    q.n=norm({r.hit.Ng_x,r.hit.Ng_y,r.hit.Ng_z});
    q.depth=r.ray.tfar;
    q.id=r.hit.primID;
    q.tree=r.hit.instID[0];
    q.kind=car?2:(q.tree==RTC_INVALID_GEOMETRY_ID?0:1);
    q.u=r.hit.u;q.v=r.hit.v;
    return true;
}
inline bool blocked(V p,V d,float limit){
    RTCRay r={p.x,p.y,p.z,.02f,d.x,d.y,d.z,0,limit,~0u,0,0};
    rtcOccluded1(city,&r);
    return r.tfar<0;
}
inline float tintAmt(float t,float start,float finish){return smooth(start,finish,t);}
#ifdef STRIP_WEST
inline V trace(V,V,float&,float,int);
#include "../west/neon.hpp"
#endif
inline V sky(V d){
    float k=smooth(74.1f,82.75f,time_s);
    float y=max(.0f,d.z+.009f);
    float band=expn(y*8.2f),low=expn(y*17.5f);
    V dark=mix({.0125f,.0215f,.058f},{.043f,.083f,.149f},k);
    V dusk=mix({.075f,.094f,.191f},{.169f,.215f,.280f},k);
    V sand=mix({.27f,.118f,.046f},{.85f,.442f,.231f},k);
    float west=sat((.23f-d.x)*.86f);
    V hue=dark+(dusk-dark)*band+(sand-dusk)*low*(.55f+.48f*west);
    float s=atan2f(d.x,d.y);
    float bend=.24f*noise(s*5.9f,y*6.7f,602);
    float cloud=.66f*noise(s*8.f,y*33.f+bend,100)+.29f*noise(s*15.f,y*82.f+bend*3.f,53)
               +.25f*noise(s*21.f,y*138.f+bend*4.6f,475)+.16f*noise(s*42.f,y*300.f,40);
    hue+=V(.0022f,.0015f,.0088f)*sq(cloud)*(.79f+.21f*d.x);
    hue+=V(.080f,.034f,.010f)*west*k*gauss((y-.10f)*6.25f);
    hue+=V(.30f,.139f,.048f)*west*gauss((y-.015f)*13.f)*(.32f+.61f*k);
#ifdef STRIP_WEST
    return nightSky(d,hue*(.88f+.169f*cloud));
#else
    return hue*(.88f+.169f*cloud);
#endif
}
inline V veil(V c,float t,V d){
    if(t<12.f)return c;
    float trans=expn(.000116f*t);
    float k=smooth(72.f,82.8f,time_s);
    V haze=mix({.029f,.048f,.089f},{.062f,.072f,.091f},k);
    haze+=V(.115f,.045f,.017f)*(expn(14.f*abs(d.z))*.25f*k);
    if(t>4400.f)haze=mix(haze,V(.039f,.045f,.065f),smooth(4400,16500,t));
#ifdef STRIP_WEST
    return cityAir(c,mix(c,haze,1.f-trans),t,d);
#else
    return mix(c,haze,1.f-trans);
#endif
}
inline V hashlight(int u,int v,int seed,float x,float y,float edge){
    float w=tile(u,v,seed);
    if(w<.50f)return V(.0f);
    float amt=w>.96f?.47f:mix(.012f,.33f,sq((w-.48f)*1.9f));
    float mask=.78f+.25f*x-.36f*sat((y-.55f)*2.f);
    V color=palette[(hash32(u*97631u+v*413u+seed)%64)%9==8?3:0];
    color=mix(color,{1.f,.406f,.15f},tile(u,v,seed+9)*.62f);
    float curtains=mix(.96f,.32f,smooth(w-.84f-edge,w-.81f+edge,x-.5f));
    float valley=gauss((y-.74f)*6.1f)*(.2f+.95f*tile(u,v,seed+129));
    return color*(amt*mask*curtains+valley*amt);
}
inline V facing(UV uv,V n,V d,V p,const Tri&t,float delta){
    int k=int(t.k),seed=int(t.s);
    float h=uv.v;
    float side=.73f+.24f*abs(n.x)-.105f*n.y;
    float flood=(.74f+.26f*(1.f-abs(n.x)))*expn(max(0.f,h-5.f)*.0135f);
    float A=tile(seed,20,11);
    if(k==-1)return t.color*(.072f+.092f*side);
    bool palace=p.x<-17.f&&p.x>-510.f&&p.y>-138.f&&p.y<615.f;
    if(palace&&t.h>63.f)k=1;
    float U=uv.u/(k==1?4.2f:k==2?3.1f:k==3?4.5f:k==0?3.6f:3.2f);
    float H=(h-.42f)/(k==1?3.16f:k==3?3.37f:k==0?3.75f:3.12f);
    int iu=int(floorf(U));int iz=int(floorf(H));
    float u=fract(U),z=fract(H);
    float edge=min(.13f,delta*.125f+.005f);
    float fx=stepfield(u,k==1?.188f:k==0?.146f:k==4?.123f:.035f,edge);
    float fy=stepfield(z,k==0?.21f:k==1?.184f:k==3?.122f:.062f,edge);
    float glass=fx*fy,bright=tile(iu,iz,seed+234);
    V reflcol=mix({.004f,.012f,.023f},{.027f,.061f,.123f},sat((.5f+d.z)*1.6f));
    float beam=.08f+.68f*sat(n.y)*sat(-d.x)+.15f*sat(-n.y)*sat(d.z);
    float fill=0.0f;
    if(k==2||k==3){
        float strip=.55f+.45f*tri(iz/3.f-.17f);
        reflcol*=.7f+.63f*strip;
        reflcol+=V(.11f,.05f,.055f)*gauss((d.z-.053f)*7.f)*(.51f+.49f*tile(iu,17,seed));
        reflcol+=.025f*palette[seed%7]*beam;
    }
    if(k==1)fill=(.59f+.26f*tri(uv.u/17.f))*flood*(.33f+.55f*A);
    if(k==0)fill=(.38f+.42f*tri(uv.u/14.f))*flood*.49f;
    if(k==4)fill=flood*.58f;
    V stone=t.color*(V(.048f,.072f,.136f)*side+palette[(k==1?0:seed%7)]*fill);
    stone*=.83f+.17f*smooth(0.f,.121f,tri(U));
    stone*=.84f+.16f*smooth(t.h-1.f,t.h-.15f,h);
    stone*=.90f+.13f*tile(iu,iz,seed+9222);
    if(k==2||k==3)stone*=1.34f;
    V room=hashlight(iu,iz,seed,u,z,edge);
    V mask=mix(reflcol,room+reflcol*.34f,sat((mx(room)-.005f)*167.f));
    if(k==2&&tri(H)>.79f)mask*=.50f;
    if(k==4&&tri(U/4.)>.85f)glass*=.33f;
    V col=mix(stone,mask,glass);
    float beam_y=max(0.f,h-t.z);
    col+=gold*(gauss((t.h-h-.8f)*1.87f)*.25f);
    if(k==1||k==4||k==0){
        float strip=gauss((beam_y-1.f)*.74f);
        float wat=gauss((t.h-h-2.35f)*.43f);
        col+=palette[k==1?0:seed%7]*(.105f*flood*sq(tri(U/7.f))+.16f*wat+.24f*strip);
    }else{
        float lamp=gauss((h-t.h+.99f)*2.f);
        col+=palette[seed%7]*(lamp*(.35f+.88f*tri(U/4.f)));
    }
    // Slab balconies on the newer glass towers lining the south approach.
    if(t.h>53.f&&p.y< -180.f&&p.x>-200.f&&p.x<243.f){
        float joint=smooth(.033f,.003f,min(u,1.f-u));
        float seam=smooth(.055f,.014f,min(z,1.f-z));
        float glow=gauss((z-.86f)*13.f);
        float belt=gauss((z-.19f)*9.f);
        float grid=.15f+.85f*tile(iu,iz,seed+87);
        V edgeTint=p.x<0?V(.094f,.33f,.403f):V(.21f,.13f,.39f);
        V pane=col*(.85f-.34f*joint)+edgeTint*.046f;
        pane+=V(.095f,.081f,.101f)*(seam+joint*.215f);
        pane+=edgeTint*(glow*(.18f+.10f*grid)+belt*.15f);
        if(p.x<0&&iz%5==1)pane+=edgeTint*(.107f*glow);
        col=pane;
    }
    // A west-facing limestone wing with continuous recessed blue bays.
    if(t.h>72.f&&p.y>38.f&&p.y<134.f&&p.x>103.f&&p.x<250.f){
        float hall=stepfield(u,.089f,edge)*stepfield(z,.144f,edge);
        float course=.73f+.22f*tri(uv.u/14.6f)+.24f*gauss((h-75.f)*.86f);
        V trim=V(.43f,.29f,.174f)*course*(.83f+.16f*side);
        V inner=V(.014f,.024f,.052f)*(.45f+.8f*bright)+room*1.28f;
        col=mix(trim,inner,hall);
        col+=V(1.f,.49f,.16f)*(.29f*gauss((h-76.1f)*1.54f)+.19f*gauss((h-14.f)*1.52f));
    }
    // Warm rooms, shaded soffits and metal frames behind the shallow
    // projecting balconies. The near face needs the same scale as the street.
    if(p.x>54.f&&p.x<172.f&&p.y< -143.f&&p.y> -416.f&&t.h<48.f&&t.h>12.f){
        float hall=stepfield(u,.084f,edge)*stepfield(z,.154f,edge);
        float bottom=smooth(.86f,.45f,z);
        float slat=.36f+.58f*stepfield(fract(u*3.f),.046f,min(.15f,edge*3.f));
        float panel=tile(iu,iz,seed+411);
        V steel=V(.047f,.051f,.092f)+V(.116f,.064f,.046f)*sq(tri(U*.231f));
        V pane=(V(.016f,.027f,.071f)+room*.81f+V(.061f,.044f,.029f)*panel)
               *slat*(.54f+.46f*bottom);
        V sill=V(.337f,.243f,.149f)*gauss((z-.112f)*10.f);
        V light=V(.31f,.08f,.34f)*gauss((t.h-h-.37f)*1.38f);
        col=mix(steel,pane,hall)+sill+light;
    }
    if(k==0&&t.h>7.f&&h<6.f&&h>.4f&&uv.u>0.f)
        col=mix(col,palette[(seed+iu/2)%7]*(.081f+.276f*bright),glass*.76f);
    if(palace){
        // A secondary resort at the north of the basin. Horizontal limestone
        // courses, narrow amber-lit colonnades and a recessed blue glass wall.
        V bronze(.895f,.693f,.461f);
        float sx=.78f-.32f*n.y+.13f*n.x;
        if(t.h>40.f){
            float edgeU=stepfield(u,.164f,edge);
            float edgeH=stepfield(z,.22f,edge);
            float lintel=gauss((t.h-h-8.73f)*1.13f)+gauss((t.h-h-.64f)*2.8f)*1.87f;
            float dap=.62f+.42f*expn((t.h-h)*.027f);
            float power=.19f+.31f*(1.f-tri(U))*.46f+.19f*tri(U/5.f)*dap;
            V pillar=bronze*(power*.93f+lintel*.91f)*sx;
            float wall=1.f-edgeU*edgeH;
            V gl=V(.018f,.031f,.046f)*(.75f+.50f*abs(n.x))+room*1.42f;
            col=mix(gl,pillar,wall);
            col+=bronze*((.13f+.15f*tri(U))*tri(U*1.5f)*flood+.24f*gauss((t.h-h-7.8f)*.43f));
            if(h>t.h-8.f)col*=.76f+tri(U*1.5f)*.20f;
        }else{
            float bays=tile(iu/3,22,seed);
            float lamp=gauss((t.h-h-.62f)*2.7f);
            float lum=.047f+.358f*sq(tri(U/4.f))*flood;
            V wall=bronze*((.74f+sx*.36f)*lum*(.43f+.50f*bays)+lamp*.331f);
            V gl=mix(V(.011f,.023f,.041f),V(.36f,.182f,.074f),bright);
            col=mix(wall,gl,glass*.77f);
            col+=gold*(.058f+sq(tri(U))*lamp);
        }
    }
    if(k==2&&!palace){
        // Reflected light on dark glass is strongest at grazing angles.
        float mu=sat(-dot(d,n));
        V rim(mix(V(.104f,.125f,.188f),V(.025f,.034f,.050f),mu));
        col=mix(col,rim,.52f)*(.53f+.31f*tri(U/3.f))+.73f*room*glass;
        col+=gold*gauss((t.h-h-.77f)*2.6f)*.41f;
    }
    return col;
}
inline V hotel(UV uv,V p,V d,const Tri&t,float delta){
    // The pilasters are separate solids. Here are recessed window panes,
    // dark curtains, cornice bounces and the warm pool of the uplights.
    float u=uv.u/3.23f,v=(uv.v-23.06f)/3.39f;
    int x=int(floorf(u));int y=int(floorf(v));
    float f=fract(u),g=fract(v);
    float edge=min(.15f,.006f+delta*.21f);
    float w=stepfield(f,.167f,edge)*stepfield(g,.144f,edge);
    float a=tri(u);
    V albedo=t.color*(.93f+.11f*tile(x,y,778));
    float bleed=gauss((p.z-33.f)*.04f)+gauss((p.z-111.f)*.06f);
    float fill=(.24f+.36f*(1.-a*a))*(.86f+.22f*cosf(uv.u*.53f))*(.71f+.37f*bleed);
    V stone=albedo*(.065f+ivory*fill);
    stone*=.65f+.35f*smooth(.003f,.17f,g);
    stone+=V(.225f,.1f,.045f)*gauss((p.z-111)*.104f);
    stone+=V(.156f,.071f,.038f)*gauss((p.z-32)*.102f);
    V glass=V(.028f,.043f,.055f)*(1.f-.58f*d.z);
    glass+=hashlight(x,y,117,f,g,edge)*1.32f;
    glass*=.59f+.41f*smooth(.011f,.24f,g);
    glass*=1.f-.39f*gauss((f-.455f)*15.f);
    return mix(stone,glass,w);
}
inline V trace(V p,V d,float&dist, float cone,int pass=0);
inline V lake(V p,V d){
    float tm=time_s;
    float x=p.x+.47f*tm,y=p.y-.23f*tm;
    float alpha=.030f+.018f*noise(x*.22f,y*.113f);
    float u=.6f*noise(y*.82f,x*5.13f)+.31f*noise(y*2.3f+p.x*.34f,x*11.1f,22)+.09f*noise(y*31.1f,x*19.11f,71);
    float v=.6f*noise(y*1.61f,x*.83f,93)+.26f*noise(y*9.3f+p.x*.23f,x*.33f,105)+.14f*noise(y*18.5f+p.y*.5f,x*4.53f,58);
    V n=norm({alpha*(u-.5f)*2.7f,alpha*(v-.5f)*2.53f,1.});
    V ray=d-n*(2.f*dot(n,d));
    ray.z=max(.008f,ray.z);
    float tmp;
    V reflection=trace(p+V(0,0,.13f),ray,tmp,.0017f,1);
    float f=.049f+.826f*sq(sq(1.-abs(dot(d,n))));
    float base=(.39f+.34f*noise(.17f*x,.15f*y)+.12f*noise(x*.6f,y*.37f))*(.73f+u*.51f);
    V col=V(.0017f,.058f,.064f)*base+minv(reflection,2.2f)*(f*.91f+.132f);
    col+=V(.012f,.088f,.114f)*gauss((p.x+44.f)*.13f)*(.44f+.45f*noise(x,y));
#ifdef STRIP_WEST
    return promenadeWater(col,reflection,f,p,d,base);
#else
    return col;
#endif
}
inline V groundshade(V p,V n,float dist){
    if(dist>18000.f)return V(.019f,.025f,.042f)*(.63f+.41f*abs(n.z));
    V albedo=terrainAt(p);
    float g=lum(albedo),green=min(albedo.y,albedo.z)-albedo.x;
    V light=estimate(p);
    V q=mix(g,albedo,.41f);
    V f{.028f,.046f,.083f};
    float amp=smooth(1120.f,1980.f,dist)*smooth(13500.f,6700.f,dist);
    V col=q*q*(f+mix(ivory*lum(light),light,.9f)*.49f);
    col+=V(.0037f,.0106f,.018f);
    col+=V(.005f,.119f,.179f)*smooth(.13f,.31f,green);
    col*=.83f+.17f*n.z;
    if(dist>1100.f){
        float jitter=tile(int(floorf(p.x*.135f)),int(floorf(p.y*.125f)),7347);
        col+=amp*gold*(.011f+.053f*jitter)*(.66f+1.f*g)*smooth(9000.f,3200.f,dist);
    }
    return col;
}
inline V lanes(V p,V d,float dist){
    V light=estimate(p);
    float grit=asphalt(p.x,p.y);
    float b=noise(p.x*.128f,p.y*.123f,205);
    V base=V(.023f,.030f,.044f)*(.56f+.96f*grit)+(.64f+.93f*b)*V(.032f,.025f,.018f)*light;
    float q=abs(p.x-(34.f+.006f*p.y));
    float streak=.18f+.74f*noise(p.x*2.88f,p.y*.13f,1);
    float a=.69f+.31f*tri(p.x*.256f);
    float fade=smooth(.06f,.21f,-d.z)*smooth(.87f,.21f,-d.z);
    base+=gold*gauss((q-22.f)*.49f)*streak*.133f;
    base+=V(.032f,.022f,.014f)*gauss((q-9.2f)*.17f);
    base*=.83f+.09f*tri(q*.274f)+.13f*noise(p.x*.026f,p.y*.007f,391);
    // Street lamps at the edges and tyre-darkened lines inside each lane.
    float edge=gauss((q-19.9f)*.188f);
    float pool=gauss((fract((p.y+500.-(p.x>34?7.9f:-7.9f))/25.f+.5f)-.5f)*5.35f);
    base+=V(.112f,.082f,.042f)*pool*edge;
    base*=1.f-.21f*gauss((tri((q-4.55f)/3.63f)-.47f)*4.48f);
    float bleed=gauss((q-13.f)*.136f);
    base+=p.x>34.f?V(.048f,.002f,.001f)*bleed*streak:V(.028f,.033f,.041f)*bleed*streak;
    if(dist<280.f) {
        V R=d;R.z=-d.z;
        R.x+=.141f*(grit-.51f);
        R.y+=.171f*(noise(p.x*11.f,p.y*.961f)-.54f);
        float dz;
        V sample=trace(p+V(0,0,.134f),R,dz,.0039f,2);
        base+=minv(sample,1.4f)*(.043f+.096f*fade*streak)*a*smooth(280.f,228.f,dist);
    }
    return base;
}
inline V trace(V p,V d,float&dist,float cone,int pass){
    Hit hit;
    bool got=intersect(city,p,d,92000.f,hit);
    if(!pass&&moving){
        Hit car;
        if(intersect(traffic,p,d,got?min(hit.depth,1250.f):1250.f,car,true)){hit=car;got=true;}
    }
    if(!got){
        dist=92001.f;
        return sky(d);
    }
    dist=hit.depth;
    V n=hit.n;
    if(dot(d,n)>0.f)n=-n;
    p+=d*dist;
    float delta=clamp(cone*dist,.001f,6.f);
    V col;
    if(hit.kind==1){
        Tree tr=trees[hit.tree-1];
        const Limb&item=treelib[int(tr.kind)][hit.id];
        float h=sat((p.z-tr.p.z)/tr.size.z),light=tile(hit.id,hit.tree,12);
        float street=smooth(62.f,8.f,abs(p.x-33.f));
        float rim=smooth(.48f,.07f,abs(n.z));
        float step=tr.kind<3?.047f:.091f;
        V soft=mix(V(.006f,.013f,.011f),V(.038f,.077f,.041f),light);
        if(item.leaf<.5f){
            soft=mix(V(.042f,.024f,.012f),V(.14f,.065f,.014f),light);
            if(street>.01f)soft+=gold*sq(tri(h*26.f))*(1.4f*expn(h*3.45f)*street);
        }
        V reflected=estimate(p)*.07f;
        col=soft*(.416f+step+rim*.20f+reflected+street*(2.12f-h));
        if(item.leaf>.5f)col+=V(.12f,.091f,.031f)*sq(h)*sq(light)*street;
#ifdef STRIP_WEST
        col=mix(col*V(.268f,.227f,.169f),col,morning());
#endif
        return veil(col,dist,d);
    }
    const Tri&t=hit.kind==2?vehicles[hit.id]:geo[hit.id];
    UV uv=t.uv[0]*(1.f-hit.u-hit.v)+t.uv[1]*hit.u+t.uv[2]*hit.v;
    float u=uv.u;
    float bounce=.091f+.038f*n.x+.023f*n.z;
    float warm=.86f+.11f*n.x-.105f*n.y;
    float up=sat(.52f+.48f*n.z);
    switch((int)t.kind){
        case GROUND:col=groundshade(p,n,dist);break;
        case ROAD:col=pass?V(.024f,.031f,.047f):lanes(p,d,dist);break;
        case WATER:col=pass?V(.018f,.082f,.101f):lake(p,d);break;
        case MARK:col=t.color*(.14f+.077f*estimate(p));break;
        case STONE:col=t.color*(bounce+V(.072f,.052f,.036f));break;
        case WALL:
#ifdef STRIP_WEST
            if(time_s<=78.18f)return veil(frontage(uv,n,d,p,t,delta),dist,d);
#endif
            col=facing(uv,n,d,p,t,delta);break;
        case CURTAIN:col=hotel(uv,p,d,t,delta)*texture(p,n);break;
        case ROOF:{
            float grain=tile((int)floorf(p.x*2.f),(int)floorf(p.y*2.f),641);
            col=mix(sq(terrainAt(p)),t.color,.43f)*V(.096f,.112f,.15f)*(.73f+.23f*grain);
            if(t.h<27)col+=estimate(p)*V(.028f,.015f,.012f);
            break;}
        case STEEL:{
            float spec=gauss((dot(n,d)+.38f)*5.4f);
            col=t.color*(V(.098f,.132f,.163f)*up+.051f*estimate(p)+spec*.18f);
            if(dist<118.f){
                col+=ivory*(gauss((p.z-19.f)*.111f)*.051f);
                col*=texture(p,n);
            }
            break;}
        case GLOW:{
            col=t.color;
            // The water on the two terraces picks up moving lines of light.
            if(p.x>80.f && p.y< -160.f && abs(n.z)>.99f && t.color.z==.42f){
                float p0=noise(p.x*1.41f+.91f*time_s,p.y*.73f,840);
                float p1=noise(p.x*.84f,p.y*3.4f+.68f*time_s,649);
                float stripe=gauss((p0-p1)*8.f);
                float light=.086f+.44f*p0+.24f*p1+.19f*stripe;
                float x=(p.x-(p.y< -235.f?98.f:122.f))*.037f;
                col=col*light+V(.11f,.061f,.014f)*stripe*gauss(x*4.f);
            }
            break;}
        case GLASS:col=t.color*(.43f+.19f*abs(d.z));break;
        case ENAMEL:{
            // Rich, translucent cobalt glass with light fading between ribs.
            float side=abs(dot(d,n));
            float fluting=sq(cosf(uv.u*3.14159265f));
            float rim=1.f-side;
            float bright=(.57f+.50f*fluting)*(.83f+.17f*side);
            col=t.color*bright+V(.044f,.084f,.13f)*sq(rim);
            break;}
        case CROWN:{
            float a=tri(uv.u/3.75f);
            float b=tri(uv.v/6.45f);
            float opening=stepfield(fract(uv.u/3.75f),.189f,.031f)*smooth(.91f,.64f,b+sq(a)*.46f);
            V arch=V(.021f,.027f,.044f)+gold*(.114f*tile(int(uv.u/3.75f),int(uv.v/6.45f),543));
            float fall=.36f+.41f*sq(a)+.25f*gauss((p.z-31.f)*.062f)+.28f*gauss((p.z-114.f)*.093f);
            V back=t.color*ivory*fall*warm*texture(p,n);
            back*=.73f+.31f*smooth(1.f,.61f,b);
            col=mix(back,arch,opening);
            break;}
        case MARBLE:{
            float z=sat(.74f-.18f*n.y+.082f*noise(p.x*2.f+p.y,p.z*2.f));
            float q=p.z>20?.40f:.21f;
            col=t.color*(V(.061f,.067f,.074f)+ivory*z*q)*texture(p,n);
            break;}
        case COPPER:{
            col=t.color*(V(.14f,.118f,.110f)*warm+V(.049f,.052f,.073f)*abs(n.z))*texture(p,n);
            col*=1.f-.19f*gauss((tri(p.y*.17f)-.57f)*8.f);
            break;}
        case DECO:{
            float a=fract(uv.u*.232f),b=fract(uv.v*.23f);
            float recess=stepfield(a,.073f,.02f)*stepfield(b,.101f,.03f);
            int room=int(floorf(uv.u*.232f));
            float shutter=tile(room,int(uv.v*.23f),241);
            float rise=gauss((b-.78f)*5.5f);
            V light=palette[(room/2+(int)t.z*3)%7];
            V copper(.42f,.215f,.09f);
            V glass=V(.007f,.018f,.041f);
            glass+=mix(copper,light,.19f)*(.15f+.57f*sq(shutter))*(rise+.29f);
            glass+=light*(.04f*tri(uv.u*1.42f));
            glass*=.66f+.29f*abs(n.x)+.17f*b+.12f*tri(u*.032f);
            if(pass==0&&dist<117.f){
                float dz;
                V R=d-n*(2.f*dot(d,n));
                float warp=(noise(uv.u*.55f,uv.v*.54f)-.5f)*.11f;
                R+=V(-n.y*warp,n.x*warp,.63f*warp);
                V reflected=trace(p+n*.14f,norm(R),dz,.0019f,2);
                glass+=minv(reflected,1.3f)*(.15f+.37f*sq(1.f+dot(d,n)));
            }
            float lit=gauss((b-.14f)*3.9f)*rise+gauss((a-.1f)*4.76f);
            V surround=ivory*(.052f+.069f*lit+.049f*sq(tri(uv.u*.088f)))+V(.005f,.017f,.029f);
            col=mix(surround,glass,recess);
            break;}
        case SHRUB:col=t.color*(.18f+.22f*noise(p.x*2.f,p.y*3.f)+.07f*up);break;
        case CAR:{
            float f=sat(1.f+dot(n,d));
            col=t.color*(V(.073f,.083f,.119f)+ivory*.21f*up+estimate(p)*.085f);
            col+=V(.067f,.079f,.103f)*sq(f);
            break;}
        case GLAZING:col=t.color*(.35f+.65f*abs(n.z)+.21f*estimate(p));break;
        default:col=t.color*bounce;
    }
#ifdef STRIP_WEST
    col=afterdark(col,p,n,d,uv,t,dist,delta,pass);
#endif
    return veil(col,dist,d);
}
void layer(V p,V d,V h,V z,float kind,V color){
    Tri t{};
    t.kind=kind;t.color=color;
    t.p[0]=p;t.p[1]=d;t.p[2]=h;vehicles.push_back(t);
    t.p[1]=h;t.p[2]=z;vehicles.push_back(t);
}
vector<Lamp> motion;
void cars(Car* src,int count){
    vehicles.clear();motion.clear();
    for(int i=0;i<count;i++){
        auto&a=src[i];
        V p=a.p-offset;
        V forward{cosf(a.angle),sinf(a.angle),0};
        V side{-forward.y,forward.x,0};
        auto P=[&](float x,float y,float z){return p+(forward*x+side*y+V(0,0,z))*a.scale;};
        float seed=a.seed;
        int style=int(a.variant);
        V paint=style==0?V(.81f,.79f,.727f):style==1?V(.172f,.235f,.354f):style==2?V(.50f,.43f,.374f):
                style==3?V(.66f,.086f,.071f):style==4?V(.078f,.09f,.13f):V(.519f,.566f,.659f);
        bool high=seed>.62f;
        float height=high?1.71f:1.43f;
        array<V,4> low={P(-2.17f,-.81f,.12f),P(-2.17f,.81f,.12f),P(2.22f,.81f,.12f),P(2.22f,-.81f,.12f)};
        array<V,4> waist={P(-2.24f,-.871f,.876f),P(-2.24f,.871f,.876f),P(2.19f,.855f,.73f),P(2.19f,-.855f,.73f)};
        array<V,4> glass={P(high?-2.11f:-1.81f,-.812f,.914f),P(high?-2.11f:-1.81f,.812f,.914f),
                          P(1.29f,.804f,.852f),P(1.29f,-.804f,.852f)};
        array<V,4> roof={P(high?-1.94f:-1.29f,-.71f,height),P(high?-1.94f:-1.29f,.71f,height),
                          P(.43f,.69f,height),P(.43f,-.69f,height)};
        for(int j=0;j<4;j++){
            int k=(j+1)%4;
            layer(low[j],low[k],waist[k],waist[j],CAR,paint);
            layer(waist[j],waist[k],glass[k],glass[j],CAR,paint);
            layer(glass[j],glass[k],roof[k],roof[j],GLAZING,{.024f,.039f,.066f});
        }
        layer(roof[0],roof[1],roof[2],roof[3],CAR,paint);
        if(seed<.44f)layer(P(-1.12f,-.61f,height+.016f),P(-1.12f,.61f,height+.016f),
              P(.28f,.61f,height+.016f),P(.28f,-.61f,height+.016f),GLAZING,{.033f,.043f,.059f});

        V headlights=seed>.44f?V(.78f,.89f,1.f):V(1.f,.794f,.539f);
        V red{1.f,.021f,.009f};
        for(int sign:{-1,1}){
            V front=P(2.265f,sign*.654f,.715f);
            V tail=P(-2.28f,sign*.661f,.793f);
            V towards=norm(camera[NS/2].p-p);
            float sideView=dot(towards,forward);
            if(sideView>-.020f)motion.push_back({front,headlights,(1.31f+1.4f*seed)*sat(.26f+sideView*1.3f),.66f});
            if(sideView<.023f)motion.push_back({tail,red,(.57f+.67f*seed)*sat(.19f-sideView*1.21f),.59f});
            for(int k:{-1,1}){
                V o=k>0?front:tail;
                V f=o-side*.19f-V(0,0,.052f),e=o+side*.19f-V(0,0,.052f);
                layer(f,e,e+V(0,0,.110f),f+V(0,0,.110f),GLOW,(k>0?headlights:red)*2.f);
            }
            for(float axle:{-1.45f,1.43f}){
                V o=P(axle,sign*.87f,.32f),b=o-forward*.29f-V(0,0,.29f),e=o+forward*.29f-V(0,0,.29f);
                layer(b,e,e+V(0,0,.51f),b+V(0,0,.51f),GLAZING,V(.013f));
            }
        }
    }
    if(!moving){
        moving=build(vehicles,traffic,true);
    }else{
        auto v=(V*)rtcGetGeometryBufferData(moving,RTC_BUFFER_TYPE_VERTEX,0);
        for(size_t i=0;i<vehicles.size();i++)for(int j=0;j<3;j++)v[3*i+j]=vehicles[i].p[j];
        rtcUpdateGeometryBuffer(moving,RTC_BUFFER_TYPE_VERTEX,0);
        rtcCommitGeometry(moving);
    }
    rtcCommitScene(traffic);
}
template<class F> void tiles(F run,int H){
    atomic<int> row(0);
    auto worker=[&](){
        for(;;){int y=row.fetch_add(4);if(y>=H)break;run(y,min(y+4,H));}
    };
    vector<thread> group;
    for(int i=1;i<NT;i++)group.emplace_back(worker);
    worker();
    for(auto&j:group)j.join();
}
inline V ray(const Camera&cam,float x,float y){
    return norm(cam.view+cam.right*((x*2-WIDTH)*(cam.f/WIDTH))+cam.up*((HEIGHT-2*y)*(cam.f/WIDTH)));
}
inline bool project(const Camera&cam,V p,float&x,float&y,float&depth){
    V v=p-cam.p;
    float d=dot(v,cam.view);
    if(d<=.07f)return false;
    float f=WIDTH*.5f/(d*cam.f);
    x=WIDTH*.5f+f*dot(v,cam.right);
    y=HEIGHT*.5f-f*dot(v,cam.up);
    depth=length(v);
    return x>=-60&&y>=-60&&x<WIDTH+60&&y<HEIGHT+60;
}
inline V blurPath(const Camera&start,const Camera&end,V p,float&x,float&y){
    V delta=p-start.p;
    V endDelta=p-end.p;
    float fa=WIDTH*.5f/(start.f*max(dot(delta,start.view),.1f));
    float fb=WIDTH*.5f/(end.f*max(dot(endDelta,end.view),.1f));
    x=fb*dot(endDelta,end.right)-fa*dot(delta,start.right);
    y=fa*dot(delta,start.up)-fb*dot(endDelta,end.up);
    return delta;
}
inline V sample(const vector<V>&picture,float x,float y){
    x=clamp(x,.0f,WIDTH-1.001f);
    y=clamp(y,.0f,HEIGHT-1.001f);
    int ix=int(x),iy=int(y),id=iy*WIDTH+ix;
    float u=x-ix,v=y-iy;
    return mix(mix(picture[id],picture[id+1],u),mix(picture[id+WIDTH],picture[id+WIDTH+1],u),v);
}
void reconstruct(){
    // Resolve between shutter strata in the direction of 3D motion. This
    // keeps rapidly moving bulbs and parapets continuous without smearing
    // them across their edges. In-focus regions receive a much smaller filter.
    if(NS<2)return;
    vector<V> resolved(film.size());
    auto rows=[&](int y0,int y1){
        for(int j=y0;j<y1;j++)for(int i=0;i<WIDTH;i++){
            int id=j*WIDTH+i;
            const Camera&mid=camera[NS/2];
            V p=mid.p+ray(mid,i+.5f,j+.5f)*depths[id];
            float x,y;
            blurPath(camera.front(),camera.back(),p,x,y);
            float len=hypotf(x,y);
            float span=.35f*len/(NS-1);
            float amt=smooth(.066f,.51f,span);
            if(amt<.005f){resolved[id]=film[id];continue;}
            float scale=min(2.83f,span)/max(len,.001f);
            x*=scale;y*=scale;
            V q=film[id]*.46f;
            q+=(sample(film,i-x,j-y)+sample(film,i+x,j+y))*.197f;
            q+=(sample(film,i-2*x,j-2*y)+sample(film,i+2*x,j+2*y))*.073f;
            resolved[id]=mix(film[id],q,amt);
        }
    };
    tiles(rows,HEIGHT);
    film.swap(resolved);
}
void expose(){
    auto rows=[&](int y0,int y1){
        for(int j=y0;j<y1;j++)for(int i=0;i<WIDTH;i++){
            V sum=0;
            float r=1e8f;
            int film_index=j*WIDTH+i;
            for(int k=0;k<NS;k++){
                const auto&c=camera[k];
                // A rotated low-discrepancy pixel aperture and the same
                // ray time for colour and the geometric depth sample.
                uint32_t seed=hash32(film_index+3748u*k);
                float x=i+fract(rnd(film_index)+k*.75487766f),y=j+fract(rnd(film_index+21673)+k*.5698403f);
                float d;
                V dir=ray(c,x,y);
                V origin=c.p;
                if(NS>=3){
                    float t=(rnd(seed)-.5f)*.963f;
                    float step=t/(NS-1.f);
                    origin+=(camera.back().p-camera.front().p)*step;
                    dir=norm(dir+(ray(camera.back(),x,y)-ray(camera.front(),x,y))*step);
                }
                V q=trace(origin,dir,d,2.f*c.f/WIDTH);
                sum+=q;
                r=min(d,r);
            }
            film[film_index]=sum/NS;
            depths[film_index]=r;
        }
    };
    tiles(rows,HEIGHT);
}
void point(V p,V q,V col,float power,float width,float radius=1.f){
    float x,y,dist,xf,yf,dummy,xe,ye;
    if(!project(camera[NS/2],p,x,y,dist))return;
    if(!project(camera.front(),p,xf,yf,dummy))return;
    if(!project(camera.back(),q,xe,ye,dummy))return;
    float f=WIDTH/(2*camera[NS/2].f*dist);
    int ix=int(floorf(x)),iy=int(floorf(y));
    float vis=1.f;
    if(ix>=0&&ix<WIDTH&&iy>=0&&iy<HEIGHT){
        float depth=depths[iy*WIDTH+ix];
        float bias=.03f*dist+1.f;
        if(dist>depth+bias){
            int oks=0;
            for(int i:{-1,1})for(int j:{-1,1})
                if(dist<depths[clamp(iy+j,0,HEIGHT-1)*WIDTH+clamp(ix+i,0,WIDTH-1)]+bias)++oks;
            vis=oks*.25f;
            if(vis<.01f)return;
        }
    }
    float target=WIDTH/1920.f;
    float flux=(.84f*sat(38.f/(dist+11.f))+.115f*sat(540.f/(dist+38.f))+.003f)*target*target;
    if(radius<.78f)flux*=.81f*smooth(1075.f,384.f,dist);
    else if(dist>4100.f)flux*=.66f;
    float diag=fmaxf(.48f,.75f*target);
    float sig=diag*width;
    sig=max(.44f,sqrtf(sig*sig+.0072f*sq(f*radius)));
    sig=min(5.5f,sig);
    float len=hypotf(xe-xf,ye-yf);
    int n=clamp(int(ceilf(len/(sig*1.55f))),1,34);
#ifdef STRIP_WEST
    float adjust=dist<1350.f?.69f:.52f;
    if(abs(p.x-110.f)<42.f&&abs(p.y+8.f)<42.f&&p.z>11.f){
        adjust=.188f;
        col=V(.95f,.662f,.513f);
    }
    if(p.x>355.f&&p.x<600.f&&p.y>440.f&&p.y<691.f&&p.z>42.f)col=V(.79f,.86f,1.f);
    if(abs(p.x-33.f)<29.f)adjust=.318f;
    power*=mix(adjust,1.f,morning());
#endif
    float scale=vis*power*flux*6.09f/(sig*sig*n);
    if(scale<.00075f)return;
    int sp=int(ceilf(sig*2.7f));
    for(int i=0;i<n;i++){
        float t=(i+.5f)/n,cx=mix(xf,xe,t),cy=mix(yf,ye,t);
        for(int j=max(0,int(cy)-sp);j<=min(HEIGHT-1,int(cy)+sp);j++){
            for(int k=max(0,int(cx)-sp);k<=min(WIDTH-1,int(cx)+sp);k++){
                int px=j*WIDTH+k;
                float dx=k+.5f-cx,dy=j+.5f-cy;
                float a=expn(.5f*(dx*dx+dy*dy)/(sig*sig));
                film[px]+=col*(scale*a);
            }
        }
    }
}
#include "water.hpp"
void sparkle(Lamp* remote,int count){
    for(auto&l:lamps)point(l.p,l.p,l.color,l.power,l.spread);
    for(auto&l:motion)point(l.p,l.p,l.color,l.power,l.spread,.62f);
    for(int j=0;j<count;j++){Lamp l=remote[j];point(l.p-offset,l.p-offset,l.color,l.power,l.spread);}
}
}
extern "C" int init(const char* dir,int threads){
    try{root=dir;NT=threads;photons();return int(geo.size());}
    catch(exception&e){fprintf(stderr,"%s\n",e.what());return -1;}
}
extern "C" int picture(float time,int w,int h,int ns,Camera*c,Car* cars_,int count,
                       Lamp* remote,int nr,V* out,float* z){
    try{
        time_s=time;WIDTH=w;HEIGHT=h;NS=ns;
        frame_area=w*h;aspect=w/(float)h;
        camera.assign(c,c+ns);for(auto&item:camera)item.p=item.p-offset;
        film.resize(w*h);depths.resize(w*h);
        cars(cars_,count);expose();sparkle(remote,nr);water();reconstruct();
        memcpy(out,film.data(),film.size()*sizeof(V));
        memcpy(z,depths.data(),depths.size()*sizeof(float));
        return 1;
    }catch(exception&e){fprintf(stderr,"%s\n",e.what());return 0;}
}
