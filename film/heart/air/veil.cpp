// Exposure of the flying tissue on the travelling camera.
// Camera space in mm, front = -Z, world translation sampled through time.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <array>
#include <embree4/rtcore.h>
using namespace std;
namespace {
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
    V operator*(float k)const{return {x*k,y*k,z*k};}
    V operator-()const{return {-x,-y,-z};}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V unit()const{return *this*(1.f/sqrtf(max(dot(*this),1.e-20f)));}
};
struct Tri{int a,b,c;};
struct Cell {V reflect,transmit;float vein,cloud,edge,base,rim;};
struct Ray {float x,y,t,dx,dy;};
struct Lamp{V direction,energy;};
struct Light{V ambient,sky,ground;Lamp key,left,right;};
struct Camera{float cx,cy,distance,focal;V rot[3];};
struct Expose{V rgb;float alpha;};
static float clamp1(float k){return min(1.f,max(0.f,k));}
static float sq(float v){return v*v;}
template<typename T> inline T mix(T a,T b,float k){return a+(b-a)*k;}
struct Plate{
    RTCDevice dev;
    RTCScene scene;
    RTCGeometry geom;
    int n,m;
    const Tri*indices;
    const Cell* cells;
    vector<V> normals[2];
    V* points[2];
    Plate(int count,int faces,const Tri*ix,const Cell*lights):n(count),m(faces),indices(ix),cells(lights){
        dev=rtcNewDevice("threads=1,set_affinity=0");
        scene=rtcNewScene(dev);
        rtcSetSceneFlags(scene,RTC_SCENE_FLAG_DYNAMIC|RTC_SCENE_FLAG_COMPACT);
        rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_LOW);
        geom=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
        rtcSetGeometryTimeStepCount(geom,2);
        rtcSetGeometryBuildQuality(geom,RTC_BUILD_QUALITY_LOW);
        for(int q:{0,1}){
            points[q]=(V*)rtcSetNewGeometryBuffer(geom,RTC_BUFFER_TYPE_VERTEX,q,RTC_FORMAT_FLOAT3,sizeof(V),n);
            normals[q].resize(n);
        }
        rtcSetSharedGeometryBuffer(geom,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,ix,0,sizeof(Tri),m);
        rtcAttachGeometry(scene,geom);
    }
    ~Plate(){rtcReleaseGeometry(geom);rtcReleaseScene(scene);rtcReleaseDevice(dev);}
    void place(int q,const Camera&cam,const V*raw){
        auto&nn=normals[q];V* p=points[q];
        V origin{(cam.cx-960)*cam.distance/cam.focal,(540-cam.cy)*cam.distance/cam.focal,-cam.distance};
        for(int j=0;j<n;j++){
            V x=raw[j];
            p[j]=origin+V{cam.rot[0].dot(x),cam.rot[1].dot(x),cam.rot[2].dot(x)};
            nn[j]={};
        }
        for(int j=0;j<m;j++){
            Tri k=indices[j];V normal=(p[k.b]-p[k.a]).cross(p[k.c]-p[k.a]);
            for(int z:{k.a,k.b,k.c})nn[z]=nn[z]+normal;
        }
        for(V&v:nn)v=v.unit();
        rtcUpdateGeometryBuffer(geom,RTC_BUFFER_TYPE_VERTEX,q);
    }
    static inline V illumination(V n,V eye,V diffuse,V back,const Lamp&l,float relief,float fresnel){
        V dir=l.direction;
        float a=n.dot(dir);
        float f=max(0.f,a);
        float r=max(0.f,-a);
        V o=diffuse*(f+.041f)+back*(r+.023f);
        if(a>0){
            V h=(eye+dir).unit();
            float p=clamp1(n.dot(h));
            float lobe=sq(.04f)/(3.14159265f*sq(1.f-.9984f*sq(p))+.0007f);
            float glint=powf(p,36.f);
            float strength=(.045f+.15f*fresnel)*(.68f*glint+.039f*lobe)*relief;
            o=o+V{1.f,.962f,.88f}*strength;
        }
        return o*l.energy;
    }
    static inline V curve(V rgb){
        // The bloom film transform is applied to linear radiance in Python.
        return {max(0.f,rgb.x),max(0.f,rgb.y),max(0.f,rgb.z)};
    }
    V tissue(const RTCRayHit&r,const V&eye,const Light&L,float t){
        auto h=r.hit;
        Tri k=indices[h.primID];
        float u=h.u,v=h.v,w=1.-u-v;
        auto point=[&](int i){auto&n=normals[i];return n[k.a]*w+n[k.b]*u+n[k.c]*v;};
        V normal=mix(point(0),point(1),t).unit();
        if(normal.dot(eye)<0)normal=-normal;
        auto a=cells[k.a],b=cells[k.b],c=cells[k.c];
        V alb=a.reflect*w+b.reflect*u+c.reflect*v;
        V sub=a.transmit*w+b.transmit*u+c.transmit*v;
        float vein=a.vein*w+b.vein*u+c.vein*v;
        float depth=a.cloud*w+b.cloud*u+c.cloud*v;
        float edge=a.edge*w+b.edge*u+c.edge*v;
        float base=a.base*w+b.base*u+c.base*v;
        float relief=clamp1(.26f+depth*.91f);
        float rim=1.f-clamp1(5.85f*edge);
        float purple=.85f*rim+.5f*clamp1(1.f-base*3);
        float vessel=1.f-.235f*vein;
        alb=alb*V{.992f, .891f-.094f*purple,.976f-.022f*purple};
        sub=sub*V{1.f,.91f-.096f*purple,.955f-.019f*purple};
        float ct=clamp1(normal.dot(eye));
        float fresnel=sq(sq(1.f-ct));
        float up=.5f+.5f*normal.y;
        V zenith=mix(L.ground,L.sky,up);
        V nadir=mix(L.sky,L.ground,up);
        V energy=(alb+sub*.74f)*L.ambient+(alb*zenith+sub*nadir)*.61f;
        energy=energy+illumination(normal,eye,alb,sub,L.key,relief,fresnel);
        energy=energy+illumination(normal,eye,alb,sub,L.left,relief,fresnel);
        energy=energy+illumination(normal,eye,alb,sub,L.right,relief,fresnel);
        V shine=L.sky*.29f+L.ambient+L.key.energy*.235f+L.left.energy*.16f+L.right.energy*.16f;
        energy=energy*(vessel*(.868f+.152f*depth))+
               shine*((.028f+.29f*rim)*(.17f+.77f*fresnel));
        return curve(energy);
    }
    void expose(const Camera*cam,const V*shape,const Light&L,int left,int top,int size,int rays,const Ray*s,Expose*out){
        place(0,cam[0],shape);place(1,cam[1],shape+n);
        rtcCommitGeometry(geom);
        rtcCommitScene(scene);
        RTCIntersectArguments args;
        rtcInitIntersectArguments(&args);
        args.flags=RTC_RAY_QUERY_FLAG_COHERENT;
        const float density=1.f/rays;
        // Reject empty screen tiles from the projected bounds of all vertices.
        int stride=(size+7)/8;
        vector<int> low(stride,size),high(stride,-1);
        for(int t:{0,1}){
            for(int j=0;j<n;j++){
                V p=points[t][j];
                float x=960-left-cam[t].focal*p.x/p.z;
                float y=540-top+cam[t].focal*p.y/p.z;
                int k=int(y)/8;
                for(int a=max(0,k-3);a<min(k+4,stride);a++){
                    low[a]=min(low[a],int(x)-16);
                    high[a]=max(high[a],int(x)+16);
                }
            }
        }
        for(int y=0;y<size;y++)for(int x=max(0,low[y/8]);x<min(size,high[y/8]);x++){
            V light{};int count=0;
            for(int k=0;k<rays;k++){
                Ray a=s[k];float t=a.t;
                float f=mix(cam[0].focal,cam[1].focal,t),focus=mix(cam[0].distance,cam[1].distance,t);
                V o{a.dx,a.dy,0.f};
                V d=V{(x+left+a.x-960)/f-a.dx/focus,(540-y-top-a.y)/f-a.dy/focus,-1.f}.unit();
                RTCRayHit r;
                r.ray.org_x=o.x;r.ray.org_y=o.y;r.ray.org_z=o.z;
                r.ray.dir_x=d.x;r.ray.dir_y=d.y;r.ray.dir_z=d.z;
                r.ray.tnear=.1f;r.ray.tfar=1.e4f;r.ray.time=t;r.ray.mask=~0u;
                r.ray.id=0;r.ray.flags=0;
                r.hit.geomID=RTC_INVALID_GEOMETRY_ID;
                r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
                rtcIntersect1(scene,&r,&args);
                if(r.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
                    ++count;light=light+tissue(r,-d,L,t);
                }
            }
            if(count>0)out[y*size+x]={light*(1.f/count),count*density};
        }
    }
};
}
extern "C" {
void* setup(int n,int m,const Tri*f,const Cell*c){return new Plate(n,m,f,c);}
int expose(void*p,const Camera*a,const V*v,const Light*l,int x,int y,int w,int n,const Ray*r,Expose*dst){
    Plate*q=(Plate*)p;
    q->expose(a,v,*l,x,y,w,n,r,dst);
    return int(rtcGetDeviceError(q->dev));
}
void drop(void*p){delete (Plate*)p;}
}
