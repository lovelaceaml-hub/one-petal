// In-camera holdout for the flower. Ray lengths and lens offsets are millimetres.
#include <embree4/rtcore.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
namespace {
struct Point {
    float x,y,z;
    Point operator+(Point b)const{return {x+b.x,y+b.y,z+b.z};}
    Point operator-(Point b)const{return {x-b.x,y-b.y,z-b.z};}
    Point operator*(float t)const{return {x*t,y*t,z*t};}
};
struct Camera {
    Point origin,stepX,stepY,aim;
    float time,ix,iy;
};
struct Surface {
    RTCDevice device;
    RTCScene scene;
    Surface(){
        device=rtcNewDevice("threads=1,set_affinity=0");
        scene=rtcNewScene(device);
        rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_MEDIUM);
    }
    ~Surface(){rtcReleaseScene(scene);rtcReleaseDevice(device);}
    bool add(int count,int n,int nsteps,const Point* v,const uint32_t* f){
        auto mesh=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
        rtcSetGeometryTimeStepCount(mesh,nsteps);
        for (int i=0;i<nsteps;i++){
            auto dst=rtcSetNewGeometryBuffer(mesh,RTC_BUFFER_TYPE_VERTEX,i,RTC_FORMAT_FLOAT3,sizeof(Point),count);
            memcpy(dst,v+count*i,count*sizeof(Point));
        }
        auto dst=rtcSetNewGeometryBuffer(mesh,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,3*sizeof(uint32_t),n);
        memcpy(dst,f,n*3*sizeof(uint32_t));
        rtcCommitGeometry(mesh);
        rtcAttachGeometry(scene,mesh);
        rtcReleaseGeometry(mesh);
        return rtcGetDeviceError(device)==RTC_ERROR_NONE;
    }
    int visible(float x,float y,const Camera& cam)const{
        const Point &o=cam.origin;
        Point d=cam.aim+cam.stepX*(x+cam.ix)+cam.stepY*(y+cam.iy);
        RTCRay ray={o.x,o.y,o.z,1.e-7f,d.x,d.y,d.z,cam.time,1.e6f,~0u,0,0};
        rtcOccluded1(scene,&ray);
        return ray.tfar<0.f;
    }
};
}
extern "C" Surface* make_surface(){return new Surface;}
extern "C" void free_surface(Surface* s){delete s;}
extern "C" bool add_mesh(Surface* s,int count,int n,int steps,const Point* p,const uint32_t* f){
    return s->add(count,n,steps,p,f);
}
extern "C" bool build_scene(Surface* s){
    rtcCommitScene(s->scene);
    return rtcGetDeviceError(s->device)==RTC_ERROR_NONE;
}
// Scout a regular sub-grid. Sample the shutter, lens and pixel again at every
// silhouette tile and in its optical footprint. Two passes protect thin details.
extern "C" int expose(Surface* s,const Camera* cams,int n,int width,int height,
                      int tile,int margin,int factor,uint8_t* out){
    const int w=width/tile,h=height/tile;
    std::vector<uint8_t> scout(w*h),refine(w*h);
    int count=0;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        float u=(x+.5f)*tile,v=(y+.5f)*tile;
        int c=s->visible(u,v,cams[0]);
        scout[x+w*y]=c;
    }
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=x+y*w;
        if((x && scout[i]!=scout[i-1])||(y && scout[i]!=scout[i-w])){
            for(int t=std::max(0,y-margin);t<=std::min(h-1,y+margin);t++)
                for(int a=std::max(0,x-margin);a<=std::min(w-1,x+margin);a++)refine[a+t*w]=1;
        }
    }
    const int jump=tile/factor;
    const float half=.5f*factor;
    for(int ty=0;ty<h;ty++)for(int tx=0;tx<w;tx++){
        int a=tx+w*ty;
        if(!refine[a]){
            for(int j=0;j<jump;j++)memset(out+(ty*jump+j)*(width/factor)+tx*jump,255*scout[a],jump);
            continue;
        }
        count++;
        for(int j=0;j<jump;j++)for(int i=0;i<jump;i++){
            int u=tx*jump+i,v=ty*jump+j;
            int hits=0;
            int c=1+int((u*17u+v*29u)&3u)*n;
            for(int k=0;k<n;k++)hits+=s->visible(factor*u+half,factor*v+half,cams[c+k]);
            out[u+v*(width/factor)]=(255*hits+n/2)/n;
        }
    }
    return count;
}
