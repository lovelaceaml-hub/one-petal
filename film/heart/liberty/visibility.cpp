// Local, cosine-weighted sky visibility. The radius varies so that fine folded
// copper does not darken as much as the bottoms of deep gaps in the pedestal.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <embree4/rtcore.h>

struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator*(float s)const{return {x*s,y*s,z*s};}
};
static V cross(V a,V b){
    return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
static V unit(V a) {
    return a*(1.f/std::sqrt(a.x*a.x+a.y*a.y+a.z*a.z));
}
static uint32_t scramble(uint32_t s) {
    s^=s>>16; s*=0x7feb352du; s^=s>>15; s*=0x846ca68bu; return s^(s>>16);
}
static float rand1(uint32_t x) {return (scramble(x)>>8)*(1.f/16777216.f);}

extern "C" int bake(int nv,int nf,int samples,const V* v,const int* f,const V* n,uint8_t* ao) {
    if (samples<1 || nf<1 || nv<1) return 1;
    RTCDevice device=rtcNewDevice("threads=1");
    if(!device) return 2;
    RTCScene sc=rtcNewScene(device);
    RTCGeometry g=rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
    // Embree reads a vector at each position. Keep room after the final Z.
    std::vector<V> vertices(v,v+nv);
    vertices.emplace_back();
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,vertices.data(),0,sizeof(V),nv);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(int)*3,nf);
    rtcCommitGeometry(g); rtcAttachGeometry(sc,g); rtcReleaseGeometry(g);
    rtcCommitScene(sc);
    int status=rtcGetDeviceError(device);
    if(!status) {
        std::vector<V> rays;
        for(int i=0;i<samples;i++){
            float r2=(i+.5f)/samples,r=std::sqrt(r2);
            double a=i*2.399963229728653;
            rays.push_back({r*float(std::cos(a)),r*float(std::sin(a)),std::sqrt(1.f-r2)});
        }
        for(int i=0;i<nv;i++){
            V a=n[i], t=unit(cross((std::abs(a.z)>.90f ? V{1,0,0} : V{0,0,1}),a)), b=cross(a,t);
            uint32_t seed=scramble(i+1543u);
            float phi=rand1(seed)*6.283185307f, c=std::cos(phi), s=std::sin(phi);
            V u=t*c+b*s, w=b*c+t*(-s), o=v[i]+a*.004f;
            int clear=0;
            RTCRay ray{};
            ray.org_x=o.x; ray.org_y=o.y; ray.org_z=o.z;
            ray.tnear=.004f; ray.mask=~0u;
            for(auto r:rays) {
                V d=(u*r.x+w*r.y)+a*r.z;
                ray.dir_x=d.x; ray.dir_y=d.y; ray.dir_z=d.z;
                float k=rand1(++seed);
                ray.tfar=.18f+k*k*(o.z>0 ? 10.f : 19.f);
                rtcOccluded1(sc,&ray);
                clear+=ray.tfar>=0;
            }
            ao[i]=uint8_t((255*clear+samples/2)/samples);
        }
        status=rtcGetDeviceError(device);
    }
    rtcReleaseScene(sc);
    rtcReleaseDevice(device);
    return status;
}

// A ring of small groups of uplights along the ramparts. The long throw lamps
// above the pedestrian promenade separate the face from the robe at dusk.
// These are staging positions, not the actual lighting contractor's survey.
static float dot(V a,V b) {return a.x*b.x+a.y*b.y+a.z*b.z;}
struct Light {
    V origin, axis;
    float width, power, minz, maxz;
};
extern "C" int flood(int nv,int nf,const V* v,const int* f,const V* n,float* energy) {
    if (nf<1 || nv<1) return 1;
    RTCDevice device=rtcNewDevice("threads=1");
    if(!device) return 2;
    RTCScene sc=rtcNewScene(device);
    RTCGeometry g=rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
    std::vector<V> vertices(v,v+nv);
    vertices.emplace_back();
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,vertices.data(),0,sizeof(V),nv);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(int)*3,nf);
    rtcCommitGeometry(g); rtcAttachGeometry(sc,g); rtcReleaseGeometry(g);
    rtcCommitScene(sc);
    int status=rtcGetDeviceError(device);
    if(!status) {
        std::vector<Light> lamps;
        auto spot=[&](V p,V focus,float beam,float power,float minz,float maxz) {
            V aim=focus+p*(-1.f);
            lamps.push_back({p,unit(aim),1.f/(1.f-std::cos(beam*.01745329252f)),
                             power*dot(aim,aim),minz,maxz});
        };
        auto add=[&](float degrees,float radius,float z,V focus,float beam,float power) {
            float a=degrees*.01745329252f;
            V p={radius*std::sin(a),-radius*std::cos(a),z};
            spot(p,focus,beam,power,-47.f,47.f);
        };
        const float stations[] = {-164.f,-136.f,-105.f,-76.f,-43.f,-1.5f,41.f,74.f,104.f,134.f,165.f};
        for (float a:stations) {
            float key=(a<0 ? 1.06f:.83f)*(std::abs(a)<62 ? 1.22f:.80f);
            for (float offset:{-2.3f,0.f,2.3f}) {
                float angle=a+offset;
                add(angle,43.f,-34.35f,{0,0,10},13.1f,.188f*key);
                add(angle,43.f,-34.30f,{0,0,-14},13.5f,.099f*key);
                add(angle,63.f,-42.3f,{0,0,31},7.9f,.149f*key);
            }
        }
        // Longer, tightly focused fills provide legibility on the cheek and hand.
        for(float a:{-12.f,-9.f,-7.f,23.f,26.f,29.f}) {
            add(a,83.f,-41.8f,{1.25f,-2.56f,31.5f},4.2f,a<0?.225f:.153f);
            add(a,69.f,-39.f,{-3.46f,-6.31f,39.4f},5.6f,.166f);
        }
        // The gold leaf is lit by compact lamps aimed in from the gallery.
        for (int i=0;i<12;i++) {
            float a=(i+.25f)*6.283185307f/12;
            V p={-3.46f+1.43f*std::sin(a),-6.31f-1.43f*std::cos(a),43.44f};
            spot(p,{-3.83f,-6.28f,44.87f},27.f,.55f,42.5f,47.f);
        }
        // Low spill on the corner steps and the folded copper at the feet.
        for (int i=0;i<4;i++) {
            float a=i*1.570796327f;
            V d={std::sin(a),-std::cos(a),0}, t={-d.y,d.x,0};
            for (float x:{-5.f,-1.7f,1.7f,5.f}) {
                V p=d*7.68f+t*x+V{0,0,-3.63f};
                spot(p,d*6.30f+t*x+V{0,0,-1.92f},37.f,.135f,-4.72f,1.2f);
                spot(p,d*3.71f+t*(x*.87f)+V{0,0,1.81f},30.f,.070f,-1.6f,11.f);
            }
        }
        // Faint pools on the fort wall from lamps on the promenade.
        for (int i=0;i<11;i++) {
            float a=(i+.37f)*6.283185307f/11;
            V d={std::sin(a),-std::cos(a),0};
            spot(d*59.f+V{0,0,-44.67f},d*41.f+V{0,0,-39.f},29.f,.041f,-47.f,-28.f);
        }
        for(int i=0;i<nv;i++) {
            V a=n[i],o=v[i]+a*.0035f;
            RTCRay ray{};
            ray.org_x=o.x;ray.org_y=o.y;ray.org_z=o.z;
            ray.tnear=.003f;ray.mask=~0u;
            float light=0.f;
            for(const auto& l:lamps) {
                if (o.z<l.minz || o.z>l.maxz) continue;
                V d=l.origin+o*(-1.f);
                float inv=1.f/dot(d,d);
                float cs=dot(d,a);
                if(cs<=0.f)continue;
                d=d*std::sqrt(inv);
                float angle=std::max(0.f,1.f+dot(d,l.axis))*l.width;
                if(angle>6.0f)continue;
                float w=std::exp(-angle)*l.power*inv*cs*std::sqrt(inv);
                if(w<.00024f)continue;
                ray.dir_x=d.x;ray.dir_y=d.y;ray.dir_z=d.z;
                ray.tfar=1.f/std::sqrt(inv)-.01f;
                rtcOccluded1(sc,&ray);
                if(ray.tfar>=0.f)light+=w;
            }
            energy[i]=light;
        }
        status=rtcGetDeviceError(device);
    }
    rtcReleaseScene(sc);
    rtcReleaseDevice(device);
    return status;
}
